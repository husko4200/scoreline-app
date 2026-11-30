"""Página «En vivo»: todos los partidos que se están jugando ahora en las ligas más populares, separados en Fútbol, NBA y
Tenis. Solo esta parte de la página se vuelve a leer, sola, cada CADA_SEG segundos.

  · Fútbol: las ligas del Calendario (calendario.LIGAS_FUTBOL: Champions, Premier, LaLiga, Serie A, Bundesliga, Ligue 1,
    Libertadores, Sudamericana, Liga Chilena, Argentina, Brasileirão, Liga MX, MLS y los torneos de selecciones).
  · NBA: el marcador del día.
  · Tenis: los torneos ATP y WTA en juego (individuales).

Datos: los marcadores de ESPN, leídos con las mismas funciones del Calendario (calendario.partidos_eventos y
partidos_tenis). De cada deporte se muestran los partidos en juego, agrupados por competición; si no hay ninguno, lo que
queda por jugar hoy. Arriba, un resumen con cuántos hay en vivo en cada deporte (cada uno lleva a su sección).
Estilos en tema.py (bloque «En vivo»); las filas son las del Calendario (cal-p).
"""
from __future__ import annotations

from datetime import datetime
from html import escape as _esc

import streamlit as st

import calendario as cal
import favoritos_datos as fd
from common import get_json

CADA_SEG = 30
MAX_PROXIMOS = 5
DEPORTES = ("Fútbol", "NBA", "Tenis")
_ANCLA = {"Fútbol": "ev-futbol", "NBA": "ev-nba", "Tenis": "ev-tenis"}
_NOMBRE = {"Fútbol": "fútbol", "NBA": "la NBA", "Tenis": "tenis"}
_ICONO = {   # mismos dibujos que las pestañas de deporte (tema.py)
    "Fútbol": '<circle cx="12" cy="12" r="9"/><path d="M12 7.5l3.8 2.8-1.4 4.4H9.6l-1.4-4.4z"/>'
              '<path d="M12 3v4.5M15.8 10.3l4.4-1.6M14.4 14.7l2.7 3.9M9.6 14.7l-2.7 3.9M8.2 10.3L3.8 8.7"/>',
    "NBA": '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3v18M5.7 5.7c3.4 3.4 3.4 9.2 0 12.6M18.3 5.7c-3.4 3.4-3.4 9.2 0 12.6"/>',
    "Tenis": '<circle cx="12" cy="12" r="9"/><path d="M5.6 5.6a9 9 0 0 1 0 12.8M18.4 5.6a9 9 0 0 0 0 12.8"/>',
}


# ================================================================ descargas (caché corta; lanzan si fallan)
@st.cache_data(ttl=CADA_SEG - 5, show_spinner=False)
def _futbol(slug: str) -> list[dict]:
    js = get_json(f"{cal._SOCCER}/{slug}/scoreboard", timeout=8, retries=1)
    liga = (js.get("leagues") or [{}])[0]
    return cal.partidos_eventos(js.get("events"), slug, cal.LIGAS_FUTBOL.get(slug, ""), cal._logo(liga))


@st.cache_data(ttl=CADA_SEG - 5, show_spinner=False)
def _nba() -> list[dict]:
    js = get_json(f"{cal._NBA}/scoreboard", timeout=8, retries=1)
    return cal.partidos_eventos(js.get("events"), "nba", "NBA", cal._LOGO_NBA)


@st.cache_data(ttl=CADA_SEG - 5, show_spinner=False)
def _tenis(tour: str) -> list[dict]:
    js = get_json(cal._TENIS.format(tour=tour.lower()), timeout=8, retries=1)
    return cal.partidos_tenis(js.get("events"), tour)[1]


def _leer() -> dict[str, dict]:
    """{deporte: {partidos, error}} con todas las descargas a la vez (si una liga falla, el resto se muestra igual)."""
    ligas = list(cal.LIGAS_FUTBOL)
    tareas = ([lambda s=s: _futbol(s) for s in ligas] + [_nba] + [lambda t=t: _tenis(t) for t in ("ATP", "WTA")])
    res = fd._paralelo(tareas, hilos=16)
    futbol, nba, tenis = res[:len(ligas)], res[len(ligas)], res[len(ligas) + 1:]
    return {"Fútbol": {"partidos": [p for r in futbol if r for p in r], "error": all(r is None for r in futbol)},
            "NBA": {"partidos": nba or [], "error": nba is None},
            "Tenis": {"partidos": [p for r in tenis if r for p in r], "error": all(r is None for r in tenis)}}


# ================================================================ armado (puro: se prueba)
def armar(partidos: list[dict], hoy: str, orden: list[str] | None = None, n_proximos: int = MAX_PROXIMOS) -> dict:
    """De los partidos de un deporte: {vivos: grupos por competición, n (en vivo), proximos (de hoy, por empezar)}.
    Sin repetir partidos (una liga puede traer el mismo dos veces) ni mostrar los cancelados."""
    unicos = list({p["id"]: p for p in partidos if p.get("id")}.values())
    vivos = [p for p in unicos if p["estado"] == "in"]
    proximos = sorted((p for p in unicos if p["estado"] == "pre" and p["dia"] == hoy and p["texto"] != "Cancelado"),
                      key=lambda p: (p["inicio"], p["equipos"][0]["n"]))
    return {"vivos": cal.agrupar(vivos, orden or []), "n": len(vivos), "proximos": proximos[:n_proximos]}


def _plural(n: int, uno: str, varios: str) -> str:
    return f"{n} {uno if n == 1 else varios}"


# ================================================================ dibujo
def _icono(dep: str) -> str:
    return (f'<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.9" '
            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{_ICONO[dep]}</svg>')


def _resumen(secciones: dict[str, dict], hora: str) -> str:
    chips = "".join(
        f'<a class="ev-chip{" hay" if s["n"] else ""}" href="#{_ANCLA[dep]}">{_icono(dep)}<b>{_esc(dep)}</b>'
        f'<span>{s["n"] if s["n"] else "—"}</span></a>' for dep, s in secciones.items())
    total = sum(s["n"] for s in secciones.values())
    estado = (f'<b>{_plural(total, "partido en vivo", "partidos en vivo")}</b>' if total
              else "<b>Ahora no hay partidos en vivo</b>")
    return (f'<div class="ev-resumen"><div class="ev-chips">{chips}</div><div class="ev-act">{estado}'
            f'<span>Actualizado {_esc(hora)} · se actualiza solo cada {CADA_SEG} s</span></div></div>')


def _seccion_html(dep: str, s: dict, error: bool) -> str:
    tenis = dep == "Tenis"
    pill = (f'<span class="ev-pill"><i></i>{s["n"]} en vivo</span>' if s["n"]
            else '<span class="ev-pill apagada">Sin partidos en vivo</span>')
    partes = [f'<div class="ev-cab" id="{_ANCLA[dep]}">{_icono(dep)}<b>{_esc(dep)}</b>{pill}</div>']
    for g in s["vivos"]:
        partes.append(cal._grupo(g, str(len(g["partidos"]))))
        partes += [cal._fila(p, tenis) for p in g["partidos"]]
    if not s["n"]:
        if error:
            partes.append('<div class="cal-vacio"><b>No pudimos leer los marcadores ahora mismo.</b>'
                          '<span>Se vuelve a intentar solo en unos segundos.</span></div>')
        else:
            sub = ("Más tarde hoy:" if s["proximos"] else
                   "Tampoco quedan partidos por jugar hoy en estas competiciones.")
            partes.append(f'<div class="cal-vacio"><b>Ahora no hay partidos de {_NOMBRE[dep]} en vivo.</b>'
                          f'<span>{sub}</span></div>')
            if s["proximos"]:
                for g in cal.agrupar(s["proximos"], list(cal.LIGAS_FUTBOL) if dep == "Fútbol" else []):
                    partes.append(cal._grupo(g, str(len(g["partidos"]))))
                    partes += [cal._fila(p, tenis) for p in g["partidos"]]
    return "".join(partes)


def marcas_html(dep: str, s: dict) -> str:
    """Marcas invisibles con el marcador de cada partido en vivo: movimiento.py celebra (sonido, confeti y aviso) cuando
    cambia una. Fútbol y NBA, como antes; el tenis cambia a cada punto y no se celebra. Van en su propio bloque porque
    movimiento.py saca del flujo el contenedor que las tiene."""
    if dep == "Tenis":
        return ""
    marcas = []
    for g in s["vivos"]:
        for p in g["partidos"]:
            a, b = p["equipos"]
            if not (a.get("score") and b.get("score")):
                continue
            ident = _esc(f"{'nba' if dep == 'NBA' else 'fut'}:{p['id']}", quote=True)
            nombre = _esc(f"{a['n']} vs {b['n']}", quote=True)
            marcas.append(f'<span class="pl-hook" data-pl-score data-pl-id="{ident}" data-pl-nombre="{nombre}">'
                          f'{_esc(a["score"])} - {_esc(b["score"])}</span>')
    return "".join(marcas)


@st.fragment(run_every=CADA_SEG)
def _contenido() -> None:
    ahora = datetime.now(cal.TZ)
    hoy = ahora.date().isoformat()
    with st.spinner("Buscando partidos en vivo…"):
        datos = _leer()
    secciones = {dep: armar(cal.visibles(datos[dep]["partidos"]), hoy, list(cal.LIGAS_FUTBOL) if dep == "Fútbol" else [])
                 for dep in DEPORTES}
    st.markdown(_resumen(secciones, ahora.strftime("%H:%M:%S")), unsafe_allow_html=True)
    for dep in DEPORTES:
        with st.container(key=f"ev_sec_{_ANCLA[dep]}"):
            st.markdown(_seccion_html(dep, secciones[dep], datos[dep]["error"]), unsafe_allow_html=True)
    marcas = "".join(marcas_html(dep, secciones[dep]) for dep in DEPORTES)
    if marcas:
        st.markdown(marcas, unsafe_allow_html=True)


def render() -> None:
    import tema
    st.markdown(tema.cabecera_html("En vivo", "Todos los partidos que se están jugando ahora en las ligas de fútbol más "
                                              "populares, la NBA y los torneos ATP y WTA.", vivo=True),
                unsafe_allow_html=True)
    _contenido()
