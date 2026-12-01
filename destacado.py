"""Inicio › lo primero que se ve: «La línea del día», lo que mejor muestra para qué sirve ScoreLine.

  · La línea del día: de todas las líneas que DraftKings publica para la NBA (puntos, rebotes, asistencias, triples y
    P+R+A de cada jugador, y puntos de cada equipo), la que más valor tiene: la cumplió al menos el 70 % de sus últimos
    10 partidos, va en racha y la cuota paga más de lo que debería. Se dibuja con esos 10 partidos como barras y la línea
    de la casa punteada encima: se ve al instante que la supera una y otra vez. Debajo, otras dos líneas fuertes.
  · A un lado, las pruebas: cuánto acertó ScoreLine esta semana y el equipo con la racha más larga.
  · «Ver todas las líneas de hoy» abre Rachas › NBA con ese análisis ya hecho; «Pregúntale a ScoreLine AI» abre el chat.

El cálculo lee muchos datos (marcadores, líneas de la casa y el registro de cada jugador), así que se hace en un hilo
aparte, compartido por todos los usuarios, y se renueva cada TTL_SEG; mientras tanto la página no espera: muestra un
esqueleto y se completa sola. Si no hay líneas (días sin NBA o la casa aún no publica), el lugar lo toma la racha más
larga de la NBA.
"""
from __future__ import annotations

import logging
import threading
import time
from html import escape as _esc

import streamlit as st

TTL_SEG = 15 * 60
N = 10
MIN_PCT = 0.7
MIN_RACHA = 2
MERCADOS_JUG = ("PTS", "REB", "AST", "3PM", "PRA")
_K_BUSQUEDA = "anba_busqueda"

_estado = {"t": 0.0, "datos": None, "calculando": False}
_lock = threading.Lock()
log = logging.getLogger(__name__)


# ================================================================ elección (pura: se prueba)
def candidatas(opciones: list[dict], min_pct: float = MIN_PCT, min_racha: int = MIN_RACHA) -> list[dict]:
    """Las líneas que vale la pena mostrar: con cuota, al menos min_pct de aciertos, en racha y con valor esperado a
    favor. Primero la de más valor; a igual valor, la de más aciertos. Un solo mercado por jugador o equipo."""
    buenas = [o for o in opciones
              if o.get("cuota") and o["ap"].get("ve") is not None and o["ap"]["ve"] > 0
              and o["ev"]["hits"] / o["ev"]["n"] >= min_pct and o["ev"]["racha"] >= min_racha]
    buenas.sort(key=lambda o: (-o["ap"]["ve"], -o["ev"]["hits"] / o["ev"]["n"], -o["ev"]["racha"]))
    vistos, out = set(), []
    for o in buenas:
        quien = o.get("pid") or o.get("nombre")
        if quien not in vistos:
            vistos.add(quien)
            out.append(o)
    return out


def resumen(o: dict, mercado: str, clave: str) -> dict:
    """Lo que se dibuja de una línea (sin los partidos completos: solo sus valores)."""
    ev, ap = o["ev"], o["ap"]
    return {"nombre": o["nombre"], "sub": o["sub"], "fecha": o["fecha_txt"], "img": o["img"], "foto": mercado == "jugador",
            "texto": o["texto"].split(": ", 1)[-1].capitalize(),   # «Más de 30,5 puntos» (el nombre va aparte)
            "linea": o["linea"], "cuota": o["cuota"], "casa": o["casa"], "hits": ev["hits"], "n": ev["n"],
            "racha": ev["racha"], "ve": ap["ve"], "prob": ap["prob"], "vals": [float(v) for v in ev["vals"]],
            "oks": list(ev["oks"]),
            "busqueda": ({"quien": "jugadores", "clave": clave, "sentido": "mas", "n": N} if mercado == "jugador"
                         else {"quien": "equipos", "mercado": clave, "n": N})}


def calcular() -> dict:
    """{"top": [hasta 3 líneas], "hora"}: lee las líneas de DraftKings y el historial de cada uno (analizar_nba)."""
    import analizar_nba as an
    terminados, proximos = an.partidos_nba()
    lineas = an._lineas(proximos)
    opciones: list[tuple[dict, str, str]] = []
    ids = sorted({pid for c in MERCADOS_JUG for pid in an.jugadores_con_linea(c, proximos, lineas)})
    if ids:
        filas, info = an.registros(ids), an._info_jugadores()
        for c in MERCADOS_JUG:
            for o in an.opciones_jugadores(c, "mas", proximos, lineas, info, filas, N):
                o["ap"] = an.apuesta(o)
                opciones.append((o, "jugador", c))
    for o in an.opciones_equipos("eq_mas", an.series(terminados), proximos, lineas, N):
        o["ap"] = an.apuesta(o)
        opciones.append((o, "equipo", "eq_mas"))
    tipo = {id(o): (m, c) for o, m, c in opciones}
    elegidas = candidatas([o for o, _m, _c in opciones])
    return {"top": [resumen(o, *tipo[id(o)]) for o in elegidas[:3]], "hora": time.time()}


# ================================================================ cálculo en segundo plano
def _calcular_en_hilo() -> None:
    try:
        datos = calcular()
    except Exception:  # noqa: BLE001
        log.exception("línea del día")
        datos = None
    with _lock:
        if datos is not None or _estado["datos"] is None:
            _estado["datos"] = datos if datos is not None else {"top": [], "hora": time.time()}
        _estado["t"] = time.time()
        _estado["calculando"] = False


def obtener() -> tuple[dict | None, bool]:
    """(lo último calculado, ¿se está calculando?). Si está viejo o no hay nada, lanza el cálculo en un hilo y vuelve
    al instante: la página no espera."""
    with _lock:
        if time.time() - _estado["t"] > TTL_SEG and not _estado["calculando"]:
            _estado["calculando"] = True
            hilo = threading.Thread(target=_calcular_en_hilo, name="sl-linea-del-dia", daemon=True)
            try:   # el hilo usa las mismas cachés de Streamlit que la página
                from streamlit.runtime.scriptrunner import add_script_run_ctx, get_script_run_ctx
                add_script_run_ctx(hilo, get_script_run_ctx())
            except Exception:  # noqa: BLE001
                pass
            hilo.start()
        return _estado["datos"], _estado["calculando"]


# ================================================================ dibujo
def _n(x: float, dec: int = 1) -> str:
    return f"{round(x, dec):g}".replace(".", ",")


def barras_html(vals: list[float], oks: list[bool], linea: float) -> str:
    """Los últimos partidos como barras (alto = lo que hizo) con la línea de la casa punteada: las que la superan se
    encienden. Escala desde 0 hasta el mayor valor (o la línea, si es mayor)."""
    tope = max([linea, *vals]) * 1.08 or 1
    barras = "".join(
        f'<span class="dz-b{" si" if ok else ""}" style="--h:{max(4, round(100 * v / tope))}%" '
        f'title="{_n(v, 0)}"><i></i><em>{_n(v, 0)}</em></span>' for v, ok in zip(vals, oks))
    return (f'<div class="dz-chart" role="img" aria-label="Sus últimos {len(vals)} partidos frente a la línea de {_n(linea)}">'
            f'<span class="dz-ln" style="--l:{round(100 * linea / tope)}%"><b>{_n(linea)}</b></span>{barras}</div>')


def _foto(d: dict, clase: str = "dz-foto") -> str:
    if not d.get("img"):
        return ""
    return f'<img class="{clase}{" es-escudo" if not d["foto"] else ""}" src="{_esc(d["img"], quote=True)}" alt="" loading="lazy">'


def principal_html(d: dict) -> str:
    ve = round(100 * d["ve"])
    pct = round(100 * d["hits"] / d["n"])
    return (
        '<div class="dz-top"><span class="dz-et">La línea del día</span>'
        f'<span class="dz-cuando">NBA · {_esc(d["fecha"])}</span></div>'
        f'<div class="dz-quien">{_foto(d)}<div><b>{_esc(d["nombre"])}</b><small>{_esc(d["sub"])}</small></div></div>'
        f'<div class="dz-linea">{_esc(d["texto"])}</div>'
        f'<div class="dz-datos"><span><b>{pct}%</b> la cumplió · {d["hits"]} de sus últimos {d["n"]}</span>'
        f'<span><b>{d["racha"]}</b> seguidos</span>'
        f'<span>Cuota <b>{_n(d["cuota"], 2)}</b> en {_esc(d["casa"])}</span>'
        f'<span class="dz-valor">Valor <b>+{ve}%</b></span></div>'
        + barras_html(d["vals"], d["oks"], d["linea"]))


def otras_html(lista: list[dict]) -> str:
    if not lista:
        return ""
    filas = "".join(
        f'<div class="dz-otra">{_foto(d, "dz-mini")}<span class="dz-otra-t"><b>{_esc(d["nombre"])}</b>'
        f'<small>{_esc(d["texto"])}</small></span><span class="dz-otra-d"><b>{round(100 * d["hits"] / d["n"])}%</b>'
        f'<small>cuota {_n(d["cuota"], 2)}</small></span></div>' for d in lista)
    return f'<div class="dz-otras"><span class="dz-et2">También hoy</span>{filas}</div>'


def esqueleto_html() -> str:
    return ('<div class="dz-top"><span class="dz-et">La línea del día</span></div>'
            '<div class="dz-cargando"><b>Buscando la línea con más valor de hoy…</b>'
            '<span>Revisamos las líneas de la casa y los últimos partidos de cada jugador.</span></div>'
            '<div class="dz-chart es-esqueleto" aria-hidden="true">' + "<span class='dz-b'><i></i></span>" * 10 + "</div>")


def racha_html(r: dict | None) -> str:
    if not r or r["racha"] <= 0:
        return ""
    return (f'<div class="dz-prueba"><span class="dz-et2">Racha más larga de la NBA</span>'
            f'<div class="dz-racha">{_foto({"img": r["img"], "foto": False}, "dz-mini")}<b>{_esc(r["nombre"])}</b></div>'
            f'<p><b>{r["racha"]} victorias seguidas</b> · {r["gan"]}-{r["per"]} en la temporada</p></div>')


def acierto_html(r: dict | None) -> str:
    if not r or not r.get("total"):
        return ""
    pct = round(100 * r["cumplidos"] / r["total"])
    return (f'<div class="dz-prueba"><span class="dz-et2">Así acierta ScoreLine</span>'
            f'<div class="dz-acierto"><b>{pct}%</b><span>{r["cumplidos"]} de {r["total"]} pronósticos cumplidos esta semana</span></div>'
            f'<i class="dz-pista"><i style="width:{pct}%"></i></i></div>')


def simulaciones_html() -> str:
    return ('<div class="dz-prueba"><span class="dz-et2">Simulaciones IA</span>'
            '<p>El pronóstico de cada partido NBA de hoy y mañana, con la simulación de jugadores y rotaciones.</p></div>')


def sin_lineas_html(r: dict | None) -> str:
    """Sin líneas de la casa: la racha más larga ocupa el lugar principal."""
    if not r or r["racha"] <= 0:
        return ('<div class="dz-top"><span class="dz-et">Hoy en ScoreLine</span></div>'
                '<div class="dz-linea">Encuentra quién llega en racha</div>'
                '<p class="dz-texto">Elige un deporte y un mercado: te mostramos quién lo cumple partido tras partido y si '
                'la cuota de la casa lo paga bien.</p>')
    return ('<div class="dz-top"><span class="dz-et">La racha del día</span><span class="dz-cuando">NBA</span></div>'
            f'<div class="dz-quien">{_foto({"img": r["img"], "foto": False})}<div><b>{_esc(r["nombre"])}</b>'
            f'<small>{r["gan"]}-{r["per"]} en la temporada</small></div></div>'
            f'<div class="dz-linea">{r["racha"]} victorias seguidas</div>'
            '<p class="dz-texto">Las líneas de la casa para hoy todavía no están publicadas. Mientras tanto, mira quién más '
            'llega en racha.</p>')


# ================================================================ página
def _ver_lineas(busqueda: dict, seccion_rachas: str) -> None:
    st.session_state[_K_BUSQUEDA] = dict(busqueda)
    st.session_state["rch_ultimo"] = "NBA"
    st.session_state["seccion"] = seccion_rachas


def _ir(seccion: str) -> None:
    st.session_state["seccion"] = seccion


def _abrir_ia() -> None:
    st.session_state["_sl_ai_drawer_open"] = True


def _racha_mas_larga() -> dict | None:
    try:
        import lideres
        equipos = lideres.rachas_equipos(lideres._js_nba_posiciones())
        return equipos[0] if equipos else None
    except Exception:  # noqa: BLE001
        return None


def _rendimiento() -> dict | None:
    try:
        import pronosticos
        return pronosticos.datos_rendimiento()
    except Exception:  # noqa: BLE001
        return None


def render(seccion_rachas: str, seccion_simulaciones: str) -> None:
    """El bloque de arriba de Inicio. Las secciones son las claves de app.py (Rachas y Simulaciones IA)."""
    st.markdown(CSS, unsafe_allow_html=True)
    datos, _calculando = obtener()
    if datos is None:   # mientras se calcula, solo este bloque se vuelve a dibujar cada pocos segundos hasta tener la línea
        st.fragment(run_every=4)(_bloque)(seccion_rachas, seccion_simulaciones)
    else:
        _bloque(seccion_rachas, seccion_simulaciones)


def _boton(texto: str, clave: str, accion, *args, **kw) -> None:
    """Botón que cambia de sección o abre el chat: vuelve a ejecutar la app entera (dentro del fragmento de espera, un
    botón con on_click solo volvería a dibujar el fragmento y no se movería de Inicio)."""
    if st.button(texto, key=clave, **kw):
        accion(*args)
        st.rerun(scope="app")


def _bloque(seccion_rachas: str, seccion_simulaciones: str) -> None:
    datos, calculando = obtener()
    top = (datos or {}).get("top") or []
    racha = _racha_mas_larga()
    with st.container(key="dz_caja"):
        izq, der = st.columns([1.75, 1], gap="medium")
        with izq, st.container(key="dz_hero"):
            if top:
                st.markdown(principal_html(top[0]) + otras_html(top[1:]), unsafe_allow_html=True)
                with st.container(key="dz_acciones", horizontal=True, gap="small"):
                    _boton("Ver todas las líneas de hoy", "dz_ver", _ver_lineas, top[0]["busqueda"], seccion_rachas,
                           type="primary", icon=":material/insights:")
                    _boton("Pregúntale a ScoreLine AI", "dz_ia", _abrir_ia, icon=":material/forum:")
            elif datos is None:
                st.markdown(esqueleto_html(), unsafe_allow_html=True)
            else:
                st.markdown(sin_lineas_html(racha), unsafe_allow_html=True)
                with st.container(key="dz_acciones", horizontal=True, gap="small"):
                    _boton("Ver las rachas", "dz_rachas", _ir, seccion_rachas, type="primary",
                           icon=":material/local_fire_department:")
                    _boton("Pregúntale a ScoreLine AI", "dz_ia", _abrir_ia, icon=":material/forum:")
        with der, st.container(key="dz_pruebas"):
            st.markdown(acierto_html(_rendimiento()) + (racha_html(racha) if top else "") + simulaciones_html(),
                        unsafe_allow_html=True)
            _boton("Ver las simulaciones", "dz_sim", _ir, seccion_simulaciones, icon=":material/auto_awesome:",
                   use_container_width=True)


CSS = """<style>
/* «La línea del día» (destacado.py): la línea grande, sus últimos partidos como barras con la línea de la casa
   punteada, y las pruebas al lado. Colores del tema (--sl-*): sirve en claro y en oscuro. */
html body .stApp .st-key-dz_caja { margin: 4px 0 18px; }
html body .stApp :is(.st-key-dz_hero, .st-key-dz_pruebas) { height: 100%; background: var(--sl-surface); border: 1px solid var(--sl-border);
  border-radius: 18px; gap: 14px !important; }
html body .stApp .st-key-dz_hero { padding: 22px 24px 20px !important; }
html body .stApp .st-key-dz_pruebas { padding: 18px 20px !important; }
html body .stApp :is(.st-key-dz_hero, .st-key-dz_pruebas) [data-testid="stMarkdownContainer"] { margin-bottom: 0 !important; }
html body .dz-top { display: flex; align-items: baseline; justify-content: space-between; gap: 12px; }
html body .dz-et { font-size: .86rem; font-weight: 700; color: var(--sl-accent); }
html body .dz-cuando { font-size: .8rem; color: var(--sl-muted); font-variant-numeric: tabular-nums; }
html body .dz-quien { display: flex; align-items: center; gap: 12px; margin-top: 14px; }
html body .dz-quien b { display: block; font-size: 1rem; font-weight: 600; color: var(--sl-text); }
html body .dz-quien small { font-size: .8rem; color: var(--sl-muted); }
html body .dz-foto { flex: none; width: 52px; height: 52px; border-radius: 50%; object-fit: cover; object-position: 50% 15%;
  background: var(--sl-surface-2); }
html body .dz-foto.es-escudo, html body .dz-mini.es-escudo { border-radius: 0; object-fit: contain; background: none; }
/* la línea es el titular */
html body .dz-linea { margin: 10px 0 0; font-family: 'Archivo', var(--sl-font); font-stretch: 116%; font-weight: 700;
  font-size: clamp(1.7rem, 1.2rem + 1.6vw, 2.5rem); line-height: 1.05; letter-spacing: -.03em; color: var(--sl-text); }
html body .dz-datos { display: flex; flex-wrap: wrap; gap: 6px 18px; margin-top: 10px; font-size: .86rem; color: var(--sl-muted); }
html body .dz-datos b { color: var(--sl-text); font-weight: 700; font-variant-numeric: tabular-nums; }
html body .dz-datos .dz-valor b { color: #15803D; }
@media (prefers-color-scheme: dark) { html:root body .dz-datos .dz-valor b { color: #4ADE80; } }
html body .dz-texto { margin: 8px 0 0 !important; max-width: 58ch; font-size: .92rem; line-height: 1.5; color: var(--sl-muted); }
/* los últimos partidos: barras con la línea punteada; las que la superan, encendidas */
html body .dz-chart { position: relative; display: flex; align-items: flex-end; gap: 6px; height: 120px; margin-top: 18px;
  padding-top: 6px; border-bottom: 1px solid var(--sl-border); }
html body .dz-b { position: relative; flex: 1 1 0; height: 100%; display: flex; flex-direction: column; justify-content: flex-end; }
html body .dz-b i { display: block; height: var(--h); border-radius: 5px 5px 2px 2px; background: var(--sl-border);
  transform-origin: bottom; animation: dz-crece .5s cubic-bezier(.2, .7, .2, 1) both; }
html body .dz-b.si i { background: var(--sl-accent); }
html body .dz-b em { position: absolute; left: 0; right: 0; bottom: calc(var(--h) + 3px); text-align: center; font-style: normal;
  font-size: .68rem; font-weight: 600; color: var(--sl-muted); font-variant-numeric: tabular-nums; }
html body .dz-b.si em { color: var(--sl-text); }
html body .dz-b:nth-child(2) i { animation-delay: 40ms; } html body .dz-b:nth-child(3) i { animation-delay: 80ms; }
html body .dz-b:nth-child(4) i { animation-delay: 120ms; } html body .dz-b:nth-child(5) i { animation-delay: 160ms; }
html body .dz-b:nth-child(6) i { animation-delay: 200ms; } html body .dz-b:nth-child(7) i { animation-delay: 240ms; }
html body .dz-b:nth-child(8) i { animation-delay: 280ms; } html body .dz-b:nth-child(9) i { animation-delay: 320ms; }
html body .dz-b:nth-child(10) i { animation-delay: 360ms; } html body .dz-b:nth-child(11) i { animation-delay: 400ms; }
@keyframes dz-crece { from { transform: scaleY(0); } to { transform: none; } }
html body .dz-ln { position: absolute; left: 0; right: 0; bottom: var(--l); z-index: 2; border-top: 2px dashed var(--sl-text);
  pointer-events: none; filter: drop-shadow(0 0 1px var(--sl-surface)); }
html body .dz-ln b { position: absolute; right: 0; bottom: 4px; padding: 1px 6px; border-radius: 5px; font-size: .7rem; font-weight: 700;
  color: var(--sl-text); background: var(--sl-surface); border: 1px solid var(--sl-border); }
html body .dz-chart.es-esqueleto .dz-b i { height: 40%; animation: dz-pulso 1.4s ease-in-out infinite; }
html body .dz-chart.es-esqueleto .dz-b:nth-child(even) i { height: 65%; }
@keyframes dz-pulso { 50% { opacity: .45; } }
html body .dz-cargando { display: flex; flex-direction: column; gap: 4px; margin-top: 12px; }
html body .dz-cargando b { font-size: 1.15rem; color: var(--sl-text); }
html body .dz-cargando span { font-size: .86rem; color: var(--sl-muted); }
/* otras líneas fuertes */
html body .dz-otras { display: flex; flex-direction: column; margin-top: 16px; }
html body .dz-et2 { font-size: .78rem; font-weight: 600; color: var(--sl-muted); }
html body .dz-otra { display: flex; align-items: center; gap: 10px; padding: 9px 0; border-bottom: 1px solid var(--sl-border); }
html body .dz-otra:last-child { border-bottom: 0; }
html body .dz-mini { flex: none; width: 30px; height: 30px; border-radius: 50%; object-fit: cover; object-position: 50% 15%;
  background: var(--sl-surface-2); }
html body .dz-otra-t { flex: 1; min-width: 0; display: flex; flex-direction: column; }
html body .dz-otra-t b { font-size: .9rem; font-weight: 600; color: var(--sl-text); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
html body .dz-otra-t small, html body .dz-otra-d small { font-size: .76rem; color: var(--sl-muted); }
html body .dz-otra-d { display: flex; flex-direction: column; align-items: flex-end; font-variant-numeric: tabular-nums; }
html body .dz-otra-d b { font-size: .95rem; color: var(--sl-text); }
/* acciones */
html body .stApp .st-key-dz_acciones { flex-wrap: wrap !important; margin-top: 2px; }
html body .stApp .st-key-dz_acciones .stButton > button { min-height: 42px !important; border-radius: 10px !important; font-weight: 600 !important; }
/* pruebas: acierto y racha */
html body .dz-prueba { display: flex; flex-direction: column; gap: 8px; padding: 4px 0 16px; }
html body .dz-prueba + .dz-prueba { padding-top: 16px; border-top: 1px solid var(--sl-border); }
html body .dz-prueba:last-child { padding-bottom: 0; }
html body .stApp .st-key-dz_sim .stButton > button { min-height: 40px !important; border-radius: 10px !important; font-weight: 600 !important; }
html body .dz-acierto { display: flex; align-items: baseline; gap: 10px; }
html body .dz-acierto b { font-family: 'Archivo', var(--sl-font); font-stretch: 112%; font-size: 2.1rem; font-weight: 700; line-height: 1;
  color: var(--sl-text); font-variant-numeric: tabular-nums; }
html body .dz-acierto span { font-size: .84rem; line-height: 1.35; color: var(--sl-muted); }
html body .dz-pista { display: block; height: 6px; border-radius: 99px; background: var(--sl-surface-2); overflow: hidden; }
html body .dz-pista i { display: block; height: 100%; border-radius: 99px; background: #16A34A; }
html body .dz-racha { display: flex; align-items: center; gap: 10px; }
html body .dz-racha b { font-size: 1rem; color: var(--sl-text); }
html body .dz-prueba p { margin: 0 !important; font-size: .86rem; color: var(--sl-muted); }
html body .dz-prueba p b { color: var(--sl-text); }
@media (max-width: 640px) {
  html body .stApp .st-key-dz_hero { padding: 18px 16px 16px !important; }
  html body .dz-chart { height: 96px; gap: 4px; }
  html body .dz-b em { display: none; }
}
@media (prefers-reduced-motion: reduce) { html body .dz-b i, html body .dz-chart.es-esqueleto .dz-b i { animation: none !important; } }
</style>"""
