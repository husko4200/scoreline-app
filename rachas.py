"""Página «Rachas»: el analizador de rachas y, debajo, la tabla de líderes y rachas de la temporada (lideres.py).

Tocas «Analizar», eliges el deporte (Fútbol, NBA o Tenis) y se abre el menú de ese deporte para elegir qué racha buscar
(analizar_futbol.py, analizar_nba.py y analizar_tenis.py: qué se mide, la línea y cuántos partidos). Debajo queda el
resultado del último análisis: quién lleva la racha más larga y si la cuota de su próximo partido la paga bien.

Inicio puede abrir el analizador de un deporte directamente (st.session_state["rch_abrir_analizador"] = deporte).
Estilos en CSS (abajo): usan las variables del tema (--sl-*), así sirven en el modo claro y en el oscuro.
"""
from __future__ import annotations

from html import escape as _esc

import streamlit as st

# deporte: (clave, qué se puede medir)
DEPORTES = {
    "Fútbol": ("futbol", "Ganar, goles, tarjetas, córners y tiros en las ligas principales"),
    "NBA": ("nba", "Equipos y jugadores: puntos, rebotes, asistencias, triples y hándicap"),
    "Tenis": ("tenis", "ATP y WTA: ganar, sets, tie-breaks y games según la superficie"),
}
_ICONO = {   # los mismos dibujos de las pestañas de deporte
    "Fútbol": '<circle cx="12" cy="12" r="9"/><path d="M12 7.5l3.8 2.8-1.4 4.4H9.6l-1.4-4.4z"/>'
              '<path d="M12 3v4.5M15.8 10.3l4.4-1.6M14.4 14.7l2.7 3.9M9.6 14.7l-2.7 3.9M8.2 10.3L3.8 8.7"/>',
    "NBA": '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3v18M5.7 5.7c3.4 3.4 3.4 9.2 0 12.6M18.3 5.7c-3.4 3.4-3.4 9.2 0 12.6"/>',
    "Tenis": '<circle cx="12" cy="12" r="9"/><path d="M5.6 5.6a9 9 0 0 1 0 12.8M18.4 5.6a9 9 0 0 0 0 12.8"/>',
}
# La tira del encabezado dibuja qué es una racha: partidos que cumplieron (si) o no (no) y, al final, la seguidilla
# actual (racha), que se enciende de izquierda a derecha al abrir la página. Es un dibujo, no datos.
_TIRA = "si no si si no si no no si no " + "racha " * 9

_K_ELEGIR = "rch_elegir"   # el selector de deporte está abierto
_K_ULTIMO = "rch_ultimo"   # deporte del último análisis (su resultado va debajo)
_K_VISTO = "rch_visto"     # la búsqueda que había al elegir el deporte: si cambia, hubo un análisis nuevo


def _analizador(dep: str):
    """(módulo del analizador, clave de st.session_state donde deja su búsqueda)."""
    if dep == "Fútbol":
        import analizar_futbol as m
        return m, "af_busqueda"
    if dep == "NBA":
        import analizar_nba as m
        return m, "anba_busqueda"
    import analizar_tenis as m
    return m, "aten_busqueda"


def _firma(dep: str) -> str:
    _, clave = _analizador(dep)
    return f"{dep}|{st.session_state.get(clave)!r}"


def _icono(dep: str, tam: int = 22) -> str:
    return (f'<svg viewBox="0 0 24 24" width="{tam}" height="{tam}" fill="none" stroke="currentColor" stroke-width="1.8" '
            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{_ICONO[dep]}</svg>')


def encabezado_html() -> str:
    n = 0
    barras = []
    for tipo in _TIRA.split():
        if tipo == "racha":
            barras.append(f'<i class="racha" style="--n:{n}"></i>')
            n += 1
        else:
            barras.append(f'<i class="{tipo}"></i>')
    return ('<div class="rch-hero"><div class="rch-hero-tit" role="heading" aria-level="2">Analizador de rachas</div>'
            '<p>Elige un deporte y qué quieres medir. Revisamos los últimos partidos de cada equipo o jugador, te mostramos '
            'quién lleva la racha más larga y la comparamos con la cuota de su próximo partido.</p>'
            f'<div class="rch-tira" aria-hidden="true">{"".join(barras)}</div></div>')


def ficha_html(dep: str) -> str:
    return (f'<div class="rch-ficha"><span class="rch-ficha-ico">{_icono(dep)}</span><b>{_esc(dep)}</b>'
            f'<span class="rch-ficha-txt">{_esc(DEPORTES[dep][1])}</span></div>')


def _abrir_selector() -> None:
    st.session_state[_K_ELEGIR] = True


def _cerrar_selector() -> None:
    st.session_state[_K_ELEGIR] = False


def pagina() -> None:
    """Sección «Rachas» del menú."""
    import analizar_futbol as af
    import tema
    st.markdown(CSS + af.CSS, unsafe_allow_html=True)   # af.CSS: menús y resultados de los tres analizadores
    st.markdown(tema.cabecera_html("Rachas", "Quién llega en racha y si la cuota de la casa la paga bien."),
                unsafe_allow_html=True)

    ultimo = st.session_state.get(_K_ULTIMO)
    if ultimo in DEPORTES and st.session_state.get(_K_VISTO) != _firma(ultimo):   # terminó un análisis: se ve abajo
        st.session_state[_K_VISTO] = _firma(ultimo)
        st.session_state[_K_ELEGIR] = False
    pedido = st.session_state.pop("rch_abrir_analizador", None)   # las tarjetas de Inicio abren un deporte directo
    if pedido in DEPORTES:
        st.session_state[_K_ELEGIR] = True

    elegido = None
    with st.container(key="rch_hero"):
        st.markdown(encabezado_html(), unsafe_allow_html=True)
        if not st.session_state.get(_K_ELEGIR):
            st.button("Analizar", key="rch_analizar", type="primary", icon=":material/search:", on_click=_abrir_selector)
        else:
            with st.container(key="rch_selector"):
                with st.container(key="rch_selector_cab", horizontal=True, vertical_alignment="center"):
                    st.markdown('<p class="rch-pregunta">¿Qué deporte quieres analizar?</p>', unsafe_allow_html=True)
                    st.button("Volver", key="rch_volver", type="tertiary", on_click=_cerrar_selector)
                for col, dep in zip(st.columns(len(DEPORTES), gap="small"), DEPORTES):
                    slug = DEPORTES[dep][0]
                    with col, st.container(key=f"rch_dep_{slug}"):
                        st.markdown(ficha_html(dep), unsafe_allow_html=True)
                        if st.button(f"Analizar {dep}", key=f"rch_elegir_{slug}"):
                            elegido = dep
    elegido = elegido or (pedido if pedido in DEPORTES else None)
    if elegido:
        st.session_state[_K_ULTIMO] = ultimo = elegido
        st.session_state[_K_VISTO] = _firma(elegido)
        _analizador(elegido)[0].dialogo()

    if ultimo in DEPORTES:
        modulo, clave = _analizador(ultimo)
        busqueda = st.session_state.get(clave)
        if busqueda:
            st.markdown(f'<div class="rch-res-tit" role="heading" aria-level="2">{_icono(ultimo, 20)}'
                        f'<span>Tu análisis de {_esc("la NBA" if ultimo == "NBA" else ultimo.lower())}</span></div>',
                        unsafe_allow_html=True)
            modulo.resultados(busqueda)
    import lideres
    lideres.render()   # líderes de cada estadística y rachas de los equipos (lideres.py)
    st.markdown('<p class="rch-pie">Las rachas cuentan lo que ya pasó; no garantizan el próximo resultado.</p>',
                unsafe_allow_html=True)


CSS = """
<style>
/* Rachas: una tarjeta con el analizador; al tocar «Analizar» aparecen tres fichas, una por deporte */
html body .stApp .st-key-rch_hero { background: var(--sl-surface); border: 1px solid var(--sl-border); border-radius: 16px;
  padding: 26px 28px 24px !important; gap: 20px !important; }
html body .stApp .st-key-rch_hero [data-testid="stMarkdownContainer"] { margin-bottom: 0 !important; }
html body .rch-hero-tit { font-family: 'Archivo', var(--sl-font); font-stretch: 118%; font-weight: 700;
  font-size: clamp(1.35rem, 1.05rem + .9vw, 1.8rem); line-height: 1.1; letter-spacing: -.025em; color: var(--sl-text); }
html body .rch-hero p { max-width: 62ch; margin: 10px 0 0; font-size: .96rem; line-height: 1.55; color: var(--sl-muted); }

/* la tira: cada barra es un partido; la seguidilla del final se enciende una sola vez */
html body .rch-tira { display: flex; align-items: stretch; gap: 6px; height: 40px; max-width: 340px; margin-top: 22px; }
html body .rch-tira i { flex: 1 1 0; min-width: 4px; border-radius: 3px; background: var(--sl-border); }
html body .rch-tira i.si { background: color-mix(in srgb, var(--sl-accent) 32%, transparent); }
html body .rch-tira i.racha { background: var(--sl-accent); transform-origin: bottom;
  animation: rch-enciende .42s cubic-bezier(.2, .7, .2, 1) both; animation-delay: calc(var(--n) * 75ms + 250ms); }
@keyframes rch-enciende { from { background: var(--sl-border); transform: scaleY(.5); } to { transform: none; } }

/* «Analizar»: del ancho de su texto, alineado a la izquierda */
html body .stApp .st-key-rch_analizar .stButton > button { width: auto !important; min-height: 44px !important; padding: 0 22px !important;
  border-radius: 10px !important; font-weight: 600 !important; }

/* selector de deporte */
html body .stApp .st-key-rch_selector { gap: 12px !important; animation: rch-aparece .24s ease-out both; }
@keyframes rch-aparece { from { opacity: 0; transform: translateY(6px); } to { opacity: 1; transform: none; } }
html body .stApp .st-key-rch_selector_cab { justify-content: space-between !important; flex-wrap: nowrap !important; }
html body .rch-pregunta { margin: 0 !important; font-size: .98rem; font-weight: 600; color: var(--sl-text); }
html body .stApp .st-key-rch_volver .stButton > button { min-height: 32px !important; padding: 0 6px !important; color: var(--sl-muted) !important;
  font-weight: 500 !important; }
html body .stApp .st-key-rch_volver .stButton > button:hover { color: var(--sl-text) !important; }

/* cada ficha es un botón entero: el botón real va encima, transparente (su nombre lo leen los lectores de pantalla) */
html body .stApp [class*="st-key-rch_dep_"] { position: relative; gap: 0 !important; height: 100%; container-type: inline-size; }
html body .stApp [class*="st-key-rch_elegir_"] { position: absolute !important; inset: 0; z-index: 2; width: auto !important; margin: 0 !important; }
html body .stApp [class*="st-key-rch_elegir_"] :is(.stButton, .stButton > button) { width: 100% !important; height: 100% !important; }
html body .stApp [class*="st-key-rch_elegir_"] .stButton > button { opacity: 0 !important; cursor: pointer; border-radius: 12px !important; }
html body .rch-ficha { display: grid; grid-template-columns: auto 1fr; align-content: start; column-gap: 14px; row-gap: 4px; height: 100%;
  min-height: 112px; padding: 16px 18px 18px; border: 1px solid var(--sl-border); border-radius: 12px; background: var(--sl-surface);
  transition: border-color .15s ease, background-color .15s ease; }
html body .rch-ficha-ico { grid-row: 1 / span 2; width: 42px; height: 42px; border-radius: 11px; display: grid; place-items: center;
  color: var(--sl-accent); background: var(--sl-accent-soft); transition: transform .2s cubic-bezier(.2, .7, .2, 1); }
html body .rch-ficha b { align-self: end; font-family: 'Archivo', var(--sl-font); font-stretch: 112%; font-size: 1.12rem; font-weight: 700;
  letter-spacing: -.015em; color: var(--sl-text); }
html body .rch-ficha-txt { font-size: .84rem; line-height: 1.42; color: var(--sl-muted); }
html body .stApp [class*="st-key-rch_dep_"]:has(button:hover) .rch-ficha { border-color: var(--sl-accent); background: var(--sl-hover); }
html body .stApp [class*="st-key-rch_dep_"]:has(button:hover) .rch-ficha-ico { transform: scale(1.06); }
html body .stApp [class*="st-key-rch_dep_"]:has(button:focus-visible) .rch-ficha { outline: 2px solid var(--sl-accent); outline-offset: 2px; }
html body .stApp [class*="st-key-rch_dep_"]:has(button:active) .rch-ficha { background: var(--sl-accent-soft); }

/* resultado del último análisis */
html body .rch-res-tit { display: flex; align-items: center; gap: 10px; margin: 26px 0 4px; color: var(--sl-text);
  font-family: 'Archivo', var(--sl-font); font-stretch: 112%; font-size: 1.15rem; font-weight: 700; letter-spacing: -.015em; }
html body .rch-res-tit svg { color: var(--sl-accent); }
html body .rch-pie { margin: 18px 0 0 !important; font-size: .76rem; color: var(--sl-muted); }

/* lado a lado las fichas tienen la misma altura; apiladas (pantalla angosta) cada una mide lo que su texto */
@container (min-width: 420px) { html body .rch-ficha { min-height: 0; } }
@media (max-width: 640px) {
  html body .stApp .st-key-rch_hero { padding: 20px 18px 18px !important; }
}
@media (prefers-reduced-motion: reduce) {
  html body .rch-tira i.racha, html body .stApp .st-key-rch_selector { animation: none !important; }
}
</style>
"""
