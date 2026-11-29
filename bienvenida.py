"""Portada de bienvenida: qué es ScoreLine a la izquierda y, a la derecha, un recorrido de 3 pasos.

1. ¿Qué deportes sigues?  (NBA, Fútbol, Tenis o todos)
2. ¿Qué buscas en ScoreLine?  (en vivo, estadísticas o pronósticos)
3. Crear cuenta, iniciar sesión o entrar sin cuenta.

Las respuestas se guardan con preferencias.py y ordenan lo que muestra la app (no ocultan nada). Se puede omitir.
Se muestra al entrar sin sesión; quien quiera mirar primero puede pulsar «Explorar sin cuenta».

Uso en app.py (antes de construir el menú lateral):
    if bienvenida.debe_mostrarse():
        bienvenida.render(partidos_de_hoy)
        st.stop()
"""
from html import escape as _esc

import streamlit as st

import auth
import preferencias as pf

CLAVE_VISTA = "_bienvenida_vista"
_K_PASO, _K_DEPS, _K_OBJ, _K_OMITIO = "bv_paso", "bv_deps", "bv_obj", "bv_omitio"
_CLAVE_DEP = {"NBA": "nba", "Fútbol": "futbol", "Tenis": "tenis"}

# Ejemplo ilustrativo de la tarjeta de análisis (no son datos reales: así se rotula en pantalla).
_EJEMPLO_LINEA = 24.5
_EJEMPLO_VALORES = [28, 22, 31, 26, 19, 27, 30, 25, 24, 29]

_CSS = """
<style>
/* La portada ocupa toda la pantalla: sin menú lateral ni cabecera */
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"], [data-testid="collapsedControl"],
[data-testid="stExpandSidebarButton"], [data-testid="stHeader"] { display: none !important; }
html body .stApp [data-testid="stMainBlockContainer"] { max-width: 1280px !important; padding: 24px 32px 40px !important; margin: 0 auto !important; }
html body .stApp { background: radial-gradient(70% 50% at 100% 0%, #E9E6FF 0%, transparent 60%),
  radial-gradient(60% 40% at 0% 100%, #EFEAFF 0%, transparent 60%), #F5F4FB !important; }

@keyframes bv-flota { 0%, 100% { transform: translateY(0); } 50% { transform: translateY(-6px); } }
@keyframes bv-brillo { 0%, 100% { opacity: .55; } 50% { opacity: 1; } }
@keyframes bv-entra { from { opacity: 0; transform: translateY(8px); } to { opacity: 1; transform: none; } }

/* Barra superior */
html body .stApp [data-testid="stMain"] .st-key-bv_top { margin-bottom: -6px; }
html body .stApp [data-testid="stMain"] .st-key-bv_saltar_top button { background: rgba(255, 255, 255, .7) !important; border: 1px solid #D9D6EA !important; color: #2A2550 !important;
  -webkit-text-fill-color: #2A2550 !important; box-shadow: none !important; font-weight: 500 !important; backdrop-filter: blur(8px); }
html body .stApp [data-testid="stMain"] .st-key-bv_saltar_top button:hover { background: #FFFFFF !important; border-color: #B9B3DA !important; }

/* ── Panel oscuro de cristal con los colores de ScoreLine ── */
.bv-hero { position: relative; overflow: hidden; border-radius: 24px; padding: 40px 42px 30px; min-height: 640px; isolation: isolate;
  color: #EDEBFA; display: flex; flex-direction: column; gap: 24px;
  background: radial-gradient(80% 60% at 0% 0%, rgba(99, 102, 241, .45) 0%, transparent 60%),
              radial-gradient(70% 55% at 100% 100%, rgba(139, 92, 246, .42) 0%, transparent 60%),
              linear-gradient(160deg, #15103F 0%, #0D0A26 100%);
  border: 1px solid rgba(167, 139, 250, .28); box-shadow: 0 30px 70px -30px rgba(21, 16, 63, .75), inset 0 1px 0 rgba(255, 255, 255, .08); }
.bv-hero::before { content: ""; position: absolute; inset: 0; z-index: -1; opacity: .35;
  background-image: linear-gradient(rgba(255, 255, 255, .05) 1px, transparent 1px), linear-gradient(90deg, rgba(255, 255, 255, .05) 1px, transparent 1px);
  background-size: 32px 32px; mask-image: radial-gradient(80% 70% at 50% 30%, #000, transparent); -webkit-mask-image: radial-gradient(80% 70% at 50% 30%, #000, transparent); }
.bv-hero::after { content: ""; position: absolute; width: 320px; height: 320px; right: -80px; top: -90px; z-index: -1; border-radius: 50%;
  background: radial-gradient(circle, rgba(129, 140, 248, .45), transparent 65%); filter: blur(10px); animation: bv-brillo 6s ease-in-out infinite; }
.bv-logo { width: 168px; height: auto; display: block; }
.bv-logo-txt { font-size: 1.3rem; color: #FFFFFF; }
.bv-ceja { align-self: flex-start; display: inline-flex; align-items: center; gap: 8px; padding: 5px 12px; border-radius: 999px; font-size: .74rem;
  font-weight: 600; letter-spacing: .02em; color: #DCD7FF; background: rgba(255, 255, 255, .07); border: 1px solid rgba(167, 139, 250, .35);
  backdrop-filter: blur(10px); }
.bv-ceja i { width: 7px; height: 7px; border-radius: 50%; background: #A5B4FC; box-shadow: 0 0 10px #A5B4FC; }
html body [data-testid="stMain"] .bv-hero h1 { margin: 0 !important; padding: 0 !important; font-size: clamp(2rem, 3.4vw, 2.9rem) !important;
  line-height: 1.07 !important; font-weight: 700 !important; letter-spacing: -.035em !important; max-width: 16ch;
  background: linear-gradient(100deg, #FFFFFF 0%, #E0DCFF 45%, #A5B4FC 100%); -webkit-background-clip: text; background-clip: text;
  color: transparent !important; -webkit-text-fill-color: transparent !important; }
.bv-lead { margin: 0; max-width: 50ch; font-size: 1.02rem; line-height: 1.6; color: #BDB8E3; }
.bv-lead b { color: #FFFFFF; font-weight: 600; }

/* Tarjeta de ejemplo en cristal */
.bv-demo { position: relative; border-radius: 16px; padding: 18px 20px 16px; background: rgba(255, 255, 255, .06);
  border: 1px solid rgba(255, 255, 255, .12); backdrop-filter: blur(14px); -webkit-backdrop-filter: blur(14px);
  box-shadow: 0 18px 40px -24px rgba(0, 0, 0, .7), inset 0 1px 0 rgba(255, 255, 255, .08); animation: bv-flota 7s ease-in-out infinite; }
.bv-demo-top { display: flex; justify-content: space-between; align-items: flex-start; gap: 16px; }
.bv-demo-q { font-size: .8rem; color: #A9A4D3; line-height: 1.4; }
.bv-demo-q b { display: block; margin-top: 2px; font-size: 1.05rem; font-weight: 600; color: #FFFFFF; letter-spacing: -.01em; }
.bv-demo-pct { text-align: right; flex: none; }
.bv-demo-pct b { display: block; font-size: 2.1rem; line-height: 1; font-weight: 700; letter-spacing: -.03em; font-variant-numeric: tabular-nums;
  background: linear-gradient(180deg, #A5B4FC, #818CF8); -webkit-background-clip: text; background-clip: text; color: transparent; }
.bv-demo-pct span { font-size: .75rem; color: #A9A4D3; }
.bv-barras { position: relative; display: flex; align-items: flex-end; gap: 6px; height: 112px; margin: 16px 0 0 38px; }
.bv-barras i { flex: 1; border-radius: 6px 6px 2px 2px; display: flex; justify-content: center; padding-top: 5px; font-style: normal;
  font-size: .68rem; font-weight: 600; font-variant-numeric: tabular-nums; }
.bv-barras i.si { background: linear-gradient(180deg, #818CF8, #6366F1); color: #FFFFFF; box-shadow: 0 6px 16px -8px rgba(99, 102, 241, .9); }
.bv-barras i.no { background: rgba(255, 255, 255, .1); color: #C9C5E8; }
.bv-corte { position: absolute; left: -4px; right: 0; z-index: 2; border-top: 1.5px dashed #F5C542; pointer-events: none; }
.bv-corte span { position: absolute; left: -34px; top: -9px; font-size: .68rem; font-weight: 600; color: #F5C542; }
.bv-demo-pie { margin-top: 10px; font-size: .72rem; color: #8F8ABB; }

.bv-hoy { display: flex; align-items: center; gap: 10px; font-size: .85rem; color: #BDB8E3; }
.bv-hoy b { color: #FFFFFF; font-weight: 600; font-variant-numeric: tabular-nums; }
.bv-hoy i { width: 7px; height: 7px; border-radius: 50%; background: #FF6B6B; box-shadow: 0 0 0 3px rgba(255, 107, 107, .2); }
.bv-hoy i.off { background: #A5B4FC; box-shadow: 0 0 0 3px rgba(165, 180, 252, .2); }

.bv-lista { display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; margin-top: auto; }
.bv-item { padding: 14px 14px 12px; border-radius: 14px; background: rgba(255, 255, 255, .05); border: 1px solid rgba(255, 255, 255, .09);
  backdrop-filter: blur(10px); }
.bv-item .bv-ico { width: 30px; height: 30px; border-radius: 9px; display: grid; place-items: center; margin-bottom: 9px; font-size: .95rem;
  background: linear-gradient(135deg, rgba(99, 102, 241, .5), rgba(139, 92, 246, .5)); box-shadow: inset 0 1px 0 rgba(255, 255, 255, .2); }
.bv-item b { display: block; font-size: .9rem; font-weight: 600; color: #FFFFFF; margin-bottom: 4px; }
.bv-item p { margin: 0; font-size: .8rem; line-height: 1.45; color: #A9A4D3; }
.bv-item .bv-pro { margin-left: 6px; padding: 1px 6px; border-radius: 999px; font-size: .62rem; font-weight: 700; color: #241A06; vertical-align: 1px;
  background: linear-gradient(135deg, #F8E7AE, #E7BE62 45%, #B98A32); }
.bv-aviso { display: flex; gap: 10px; align-items: flex-start; padding: 11px 13px; border-radius: 12px; font-size: .76rem; line-height: 1.45;
  color: #C9C5E8; background: rgba(255, 255, 255, .04); border: 1px dashed rgba(167, 139, 250, .35); }
.bv-aviso b { color: #FFFFFF; font-weight: 600; }
.bv-aviso span.e { flex: none; font-size: .66rem; font-weight: 800; padding: 1px 5px; border-radius: 4px; border: 1px solid #C9C5E8; }

/* ── Tarjeta derecha: recorrido de 3 pasos ── */
html body .stApp [data-testid="stMain"] .st-key-bv_cuenta { background: rgba(255, 255, 255, .92) !important; border: 1px solid #E6E4F0 !important; border-radius: 24px !important;
  padding: 26px 28px 20px !important; box-shadow: 0 24px 56px -30px rgba(21, 16, 63, .45) !important; backdrop-filter: blur(12px); }
.bv-pasos { display: flex; align-items: center; gap: 8px; margin-bottom: 14px; }
.bv-pasos i { height: 5px; flex: 1; border-radius: 999px; background: #E6E4F0; }
.bv-pasos i.on { background: linear-gradient(90deg, #4F46E5, #8B5CF6); }
.bv-pasos span { flex: none; font-size: .72rem; font-weight: 600; color: #8A86A8; margin-left: 4px; }
.bv-c-t { font-size: 1.4rem; font-weight: 700; letter-spacing: -.02em; color: #141033; animation: bv-entra .3s ease both; }
.bv-c-d { margin-top: 4px; font-size: .88rem; line-height: 1.5; color: #625D86; animation: bv-entra .3s ease both; }
.bv-resumen { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 10px; }
.bv-resumen span { font-size: .76rem; font-weight: 600; padding: 4px 10px; border-radius: 999px; color: #3730A3; background: #EEF2FF; border: 1px solid #C7D2FE; }

/* Opciones del cuestionario */
html body .stApp [data-testid="stMain"] .st-key-bv_cuenta [class*="st-key-bv_dep_"] button, html body .stApp [data-testid="stMain"] .st-key-bv_cuenta [class*="st-key-bv_obj_"] button {
  border-radius: 14px !important; border: 1.5px solid #E3E1F0 !important; background: #FFFFFF !important; color: #2A2550 !important;
  -webkit-text-fill-color: #2A2550 !important; box-shadow: none !important; font-weight: 600 !important;
  transition: transform .15s ease, border-color .15s ease, box-shadow .15s ease !important; }
html body .stApp [data-testid="stMain"] .st-key-bv_cuenta [class*="st-key-bv_dep_"] button { min-height: 92px !important; font-size: 1.02rem !important; }
html body .stApp [data-testid="stMain"] .st-key-bv_cuenta [class*="st-key-bv_obj_"] button { min-height: 54px !important; justify-content: flex-start !important; padding: 0 16px !important; }
html body .stApp [data-testid="stMain"] .st-key-bv_cuenta [class*="st-key-bv_obj_"] button > div { justify-content: flex-start !important; }
html body .stApp [data-testid="stMain"] .st-key-bv_cuenta [class*="st-key-bv_dep_"] button:hover, html body .stApp [data-testid="stMain"] .st-key-bv_cuenta [class*="st-key-bv_obj_"] button:hover {
  border-color: #A5B4FC !important; transform: translateY(-2px); box-shadow: 0 10px 22px -14px rgba(79, 70, 229, .6) !important; }
html body .stApp [data-testid="stMain"] .st-key-bv_cuenta [class*="st-key-bv_dep_"] button[kind="primary"], html body .stApp [data-testid="stMain"] .st-key-bv_cuenta [class*="st-key-bv_obj_"] button[kind="primary"] {
  border-color: transparent !important; color: #FFFFFF !important; -webkit-text-fill-color: #FFFFFF !important;
  background: radial-gradient(120% 140% at 0% 0%, rgba(165, 180, 252, .45), transparent 55%), linear-gradient(135deg, #4F46E5, #7C3AED) !important;
  box-shadow: 0 14px 28px -14px rgba(79, 70, 229, .9), inset 0 1px 0 rgba(255, 255, 255, .25) !important; }
html body .stApp [data-testid="stMain"] .st-key-bv_cuenta [class*="st-key-bv_dep_"] button :is(p, span), html body .stApp [data-testid="stMain"] .st-key-bv_cuenta [class*="st-key-bv_obj_"] button :is(p, span) {
  color: inherit !important; -webkit-text-fill-color: inherit !important; }
html body .stApp [data-testid="stMain"] .st-key-bv_todos button, html body .stApp [data-testid="stMain"] .st-key-bv_omitir button, html body .stApp [data-testid="stMain"] .st-key-bv_atras button, html body .stApp [data-testid="stMain"] .st-key-bv_saltar_pie button {
  background: transparent !important; border: 0 !important; box-shadow: none !important; color: #4F46E5 !important;
  -webkit-text-fill-color: #4F46E5 !important; font-weight: 500 !important; }
html body .stApp [data-testid="stMain"] .st-key-bv_todos button:hover, html body .stApp [data-testid="stMain"] .st-key-bv_omitir button:hover, html body .stApp [data-testid="stMain"] .st-key-bv_atras button:hover, html body .stApp [data-testid="stMain"] .st-key-bv_saltar_pie button:hover { background: #F1F0FA !important; }
html body .stApp [data-testid="stMain"] .st-key-bv_siguiente button, html body .stApp [data-testid="stMain"] .st-key-bv_cuenta button[kind="primaryFormSubmit"], html body .stApp [data-testid="stMain"] .st-key-bv_cuenta [data-testid="stBaseButton-primaryFormSubmit"] {
  min-height: 46px !important; border: 0 !important; border-radius: 12px !important; font-weight: 600 !important;
  color: #FFFFFF !important; -webkit-text-fill-color: #FFFFFF !important;
  background: linear-gradient(135deg, #4F46E5, #7C3AED) !important; box-shadow: 0 12px 26px -14px rgba(79, 70, 229, .9) !important; }
html body .stApp [data-testid="stMain"] .st-key-bv_siguiente button:hover, html body .stApp [data-testid="stMain"] .st-key-bv_cuenta button[kind="primaryFormSubmit"]:hover { filter: brightness(1.06); }
html body .stApp [data-testid="stMain"] .st-key-bv_siguiente button p, html body .stApp [data-testid="stMain"] .st-key-bv_cuenta button[kind="primaryFormSubmit"] p { color: #FFFFFF !important; -webkit-text-fill-color: #FFFFFF !important; }
html body .stApp [data-testid="stMain"] .st-key-bv_cuenta [data-testid="stForm"] { border: 0 !important; padding: 0 !important; background: none !important; }
html body .stApp [data-testid="stMain"] .st-key-bv_cuenta [data-baseweb="input"], html body .stApp [data-testid="stMain"] .st-key-bv_cuenta [data-baseweb="base-input"], html body .stApp [data-testid="stMain"] .st-key-bv_cuenta input { background: #FFFFFF !important; }
html body .stApp [data-testid="stMain"] .st-key-bv_cuenta [data-baseweb="input"] { border: 1px solid #DEDBEC !important; }
.bv-c-nota { margin-top: 10px; font-size: .76rem; color: #8A86A8; text-align: center; }

@media (max-width: 900px) {
  html body .stApp [data-testid="stMainBlockContainer"] { padding: 14px 14px 32px !important; }
  .bv-hero { min-height: 0; padding: 26px 22px 22px; gap: 18px; border-radius: 20px; }
  .bv-lista { grid-template-columns: 1fr; gap: 10px; }
  .bv-barras { height: 92px; }
  .st-key-bv_cuenta { padding: 22px 18px 16px !important; }
  /* En el teléfono las tres opciones de deporte siguen en una fila */
  .st-key-bv_cuenta [class*="st-key-bv_deps_fila"] [data-testid="stHorizontalBlock"] { flex-wrap: nowrap !important; gap: 8px !important; }
  .st-key-bv_cuenta [class*="st-key-bv_deps_fila"] [data-testid="stColumn"] { flex: 1 1 0 !important; min-width: 0 !important; width: auto !important; }
  .st-key-bv_cuenta [class*="st-key-bv_dep_"] button { min-height: 78px !important; font-size: .92rem !important; padding: 0 4px !important; }
}
/* En el teléfono el recorrido debe quedar cerca: se omiten el ejemplo y la lista */
@media (max-width: 640px) {
  .bv-lista, .bv-demo, .bv-hoy { display: none; }
  .bv-hero { padding-bottom: 20px; }
}
@media (prefers-reduced-motion: reduce) { .bv-demo, .bv-hero::after, .bv-c-t, .bv-c-d { animation: none !important; } }
</style>
"""


def debe_mostrarse() -> bool:
    """Al entrar sin sesión, salvo que ya la saltó o llega por un enlace directo a una sección o partido."""
    if auth.esta_autenticado() or st.session_state.get(CLAVE_VISTA):
        return False
    if st.query_params.get("sec") or st.query_params.get("partido"):
        st.session_state[CLAVE_VISTA] = True
        return False
    return True


# --------------------------------------------------------------------------- recorrido
def _paso() -> int:
    return int(st.session_state.get(_K_PASO, 1))


def _ir(paso: int) -> None:
    st.session_state[_K_PASO] = paso


def _alternar_deporte(dep: str) -> None:
    elegidos = set(st.session_state.get(_K_DEPS, []))
    elegidos ^= {dep}
    st.session_state[_K_DEPS] = [d for d in pf.DEPORTES if d in elegidos]


def _todos() -> None:
    st.session_state[_K_DEPS] = list(pf.DEPORTES)


def _elegir_objetivo(obj: str) -> None:
    st.session_state[_K_OBJ] = obj


def _omitir() -> None:
    st.session_state[_K_OMITIO] = True
    _ir(3)


def _prefs_elegidas() -> dict | None:
    if st.session_state.get(_K_OMITIO):
        return None
    deps, obj = st.session_state.get(_K_DEPS), st.session_state.get(_K_OBJ)
    return pf.normalizar(deps, obj) if (deps or obj) else None


def _finalizar() -> None:
    """Cierra la portada y aplica las preferencias (las recién elegidas o, si las omitió, las guardadas en su cuenta)."""
    prefs = _prefs_elegidas()
    if prefs:
        pf.guardar(prefs)          # con sesión iniciada también quedan en la cuenta
        pf.aplicar(prefs)
    else:
        st.session_state.pop(pf.CLAVE, None)   # vuelve a leerlas (p. ej. de la cuenta recién iniciada)
        guardadas = pf.obtener()
        if guardadas:
            pf.aplicar(guardadas)
    st.session_state[CLAVE_VISTA] = True


# --------------------------------------------------------------------------- HTML del panel
def _demo_html() -> str:
    vals = _EJEMPLO_VALORES
    alto = max(vals) * 1.08
    cumple = sum(1 for v in vals if v > _EJEMPLO_LINEA)
    barras = "".join(f'<i class="{"si" if v > _EJEMPLO_LINEA else "no"}" style="height:{100 * v / alto:.0f}%">{v}</i>' for v in vals)
    corte = 100 * _EJEMPLO_LINEA / alto
    linea_txt = f"{_EJEMPLO_LINEA:.1f}".replace(".", ",")
    return (
        '<div class="bv-demo" role="img" aria-label="Ejemplo: superó los '
        f'{linea_txt} puntos en {cumple} de {len(vals)} partidos">'
        '<div class="bv-demo-top">'
        f'<div class="bv-demo-q">Ejemplo de análisis<b>Más de {linea_txt} puntos · últimos {len(vals)} partidos</b></div>'
        f'<div class="bv-demo-pct"><b>{round(100 * cumple / len(vals))}%</b><span>{cumple} de {len(vals)} partidos</span></div>'
        '</div>'
        f'<div class="bv-barras">{barras}<div class="bv-corte" style="bottom:{corte:.0f}%"><span>{linea_txt}</span></div></div>'
        '<div class="bv-demo-pie">Cada barra es un partido, del más antiguo al más reciente. Es historial, no una predicción.</div>'
        '</div>'
    )


def _hoy_html(partidos) -> str:
    total = len(partidos)
    if not total:
        return ""
    vivos = sum(1 for m in partidos if m.get("state") == "in")
    if vivos:
        return (f'<div class="bv-hoy"><i></i><span><b>{vivos}</b> partidos en juego ahora y '
                f'<b>{total}</b> en total hoy para analizar</span></div>')
    return f'<div class="bv-hoy"><i class="off"></i><span>Hoy hay <b>{total}</b> partidos para analizar</span></div>'


def _hero(partidos, logo_b64: str = "") -> str:
    logo = (f'<img class="bv-logo" src="data:image/png;base64,{logo_b64}" alt="ScoreLine"/>' if logo_b64
            else '<b class="bv-logo-txt">ScoreLine</b>')
    return (
        '<section class="bv-hero">'
        f'{logo}'
        '<span class="bv-ceja"><i></i>Análisis deportivo con estadísticas</span>'
        '<h1>Entiende cada partido con datos, no con corazonadas</h1>'
        '<p class="bv-lead">ScoreLine reúne las estadísticas de <b>NBA, fútbol y tenis</b>: forma reciente, localía, rachas '
        'y cuántas veces se cumplió cada marca. Con eso calculamos <b>pronósticos estadísticos</b> para que entiendas '
        'cómo llega cada equipo.</p>'
        f'{_demo_html()}'
        f'{_hoy_html(partidos)}'
        '<div class="bv-lista">'
        '<div class="bv-item"><span class="bv-ico">📊</span><b>Estadísticas con historial</b><p>Puntos, rebotes, goles, córners '
        'o games: mira en qué partidos se cumplió cada marca.</p></div>'
        '<div class="bv-item"><span class="bv-ico">📡</span><b>Marcadores en vivo</b><p>NBA y más de 20 ligas de fútbol, '
        'actualizados cada 30 segundos.</p></div>'
        '<div class="bv-item"><span class="bv-ico">🤖</span><b>Pronósticos e IA<span class="bv-pro">Pro</span></b>'
        '<p>Probabilidades, simulaciones y análisis de partidos con ScoreLine AI.</p></div>'
        '</div>'
        '<div class="bv-aviso"><span class="e">+18</span><span><b>ScoreLine analiza, no apuesta por ti.</b> '
        'Nuestros pronósticos son estimaciones basadas en estadísticas, no certezas. No promovemos ni avalamos las apuestas.'
        '</span></div>'
        '</section>'
    )


def _barra_pasos(paso: int) -> str:
    return ('<div class="bv-pasos">' + "".join(f'<i class="{"on" if i <= paso else ""}"></i>' for i in (1, 2, 3))
            + f'<span>Paso {paso} de 3</span></div>')


# --------------------------------------------------------------------------- pasos
def _paso_deportes() -> None:
    st.markdown(_barra_pasos(1) + '<div class="bv-c-t">¿Qué deportes sigues?</div>'
                '<div class="bv-c-d">Elige uno o varios. Pondremos primero sus partidos, estadísticas y pronósticos.</div>',
                unsafe_allow_html=True)
    elegidos = st.session_state.get(_K_DEPS, [])
    with st.container(key="bv_deps_fila"):
        for col, dep in zip(st.columns(3), pf.DEPORTES):
            col.button(f"{pf.ICONOS[dep]}  {dep}", key=f"bv_dep_{_CLAVE_DEP[dep]}", use_container_width=True,
                       type="primary" if dep in elegidos else "secondary", on_click=_alternar_deporte, args=(dep,))
    st.button("Me gustan todos", key="bv_todos", on_click=_todos, use_container_width=True)
    st.button("Siguiente →", key="bv_siguiente", on_click=_ir, args=(2,), use_container_width=True)
    st.button("Omitir por ahora", key="bv_omitir", on_click=_omitir, use_container_width=True)


def _paso_objetivo() -> None:
    st.markdown(_barra_pasos(2) + '<div class="bv-c-t">¿Qué buscas en ScoreLine?</div>'
                '<div class="bv-c-d">Nos ayuda a conocerte mejor. Puedes cambiarlo cuando quieras.</div>',
                unsafe_allow_html=True)
    actual = st.session_state.get(_K_OBJ)
    for clave, (ico, titulo, _desc) in pf.OBJETIVOS.items():
        st.button(f"{ico}  {titulo}", key=f"bv_obj_{clave}", use_container_width=True,
                  type="primary" if actual == clave else "secondary", on_click=_elegir_objetivo, args=(clave,))
    st.button("Siguiente →", key="bv_siguiente", on_click=_ir, args=(3,), use_container_width=True)
    st.button("← Atrás", key="bv_atras", on_click=_ir, args=(1,), use_container_width=True)


def _paso_cuenta() -> None:
    prefs = _prefs_elegidas()
    if prefs:
        chips = [f"{pf.ICONOS[d]} {d}" for d in prefs["deportes"]]
        chips.append(" ".join(pf.OBJETIVOS[prefs["objetivo"]][:2]))
        resumen = '<div class="bv-resumen">' + "".join(f"<span>{_esc(c)}</span>" for c in chips) + "</div>"
        titulo, desc = "¡Tu ScoreLine está listo!", "Crea tu cuenta gratis para guardar tus preferencias y tus favoritos."
    else:
        resumen = ""
        titulo, desc = "Crea tu cuenta gratis", "Guarda tus equipos y jugadores favoritos y recibe sus alertas. No necesitas tarjeta."
    st.markdown(_barra_pasos(3) + f'<div class="bv-c-t">{titulo}</div><div class="bv-c-d">{desc}</div>{resumen}',
                unsafe_allow_html=True)
    t_reg, t_login = st.tabs(["Crear cuenta", "Iniciar sesión"])
    with t_reg:
        _form_registro()
    with t_login:
        _form_login()
    st.markdown('<div class="bv-c-nota">¿Prefieres mirar primero?</div>', unsafe_allow_html=True)
    st.button("Entrar sin cuenta", key="bv_saltar_pie", on_click=_finalizar, use_container_width=True)
    if not st.session_state.get(_K_OMITIO):
        st.button("← Atrás", key="bv_atras", on_click=_ir, args=(2,), use_container_width=True)


def _form_registro():
    with st.form("bv_form_reg", border=False):
        nom = st.text_input("Nombre de usuario", placeholder="carlos_99", key="bv_nom")
        mail = st.text_input("Correo electrónico", placeholder="tu@correo.com", key="bv_mail")
        c1, c2 = st.columns(2)
        tel = c1.text_input("Teléfono", placeholder="+56 9 1234 5678", key="bv_tel")
        pwd = c2.text_input("Contraseña", type="password", placeholder="Mínimo 6 caracteres", key="bv_pwd")
        terminos = st.checkbox("Acepto los Términos y Condiciones y la Política de Privacidad", key="bv_terminos")
        mayor = st.checkbox("Confirmo que soy mayor de 18 años", key="bv_mayor")
        novedades = st.checkbox("Quiero recibir novedades y promociones (opcional)", key="bv_novedades")
        if st.form_submit_button("Crear cuenta gratis", type="primary", use_container_width=True):
            if len("".join(c for c in tel if c.isdigit())) < 7:
                st.error("Ingresa un número de teléfono válido.")
                return
            ok, msg = auth.registrar_usuario(nom, mail, pwd, telefono=tel, acepta_terminos=terminos,
                                             mayor_18=mayor, recibir_novedades=novedades)
            if not ok:
                st.error(msg)
                return
            auth.iniciar_sesion(mail, pwd)   # quien se registra entra directamente
            _finalizar()                     # y sus preferencias quedan en la cuenta nueva
            st.rerun()


def _form_login():
    with st.form("bv_form_login", border=False):
        mail = st.text_input("Correo electrónico", placeholder="tu@correo.com", key="bv_l_mail")
        pwd = st.text_input("Contraseña", type="password", key="bv_l_pwd")
        if st.form_submit_button("Iniciar sesión", type="primary", use_container_width=True):
            ok, msg = auth.iniciar_sesion(mail, pwd)
            if not ok:
                st.error(msg)
                return
            _finalizar()
            st.rerun()


def render(partidos=None, logo_b64: str = ""):
    """Dibuja la portada completa. Quien llama debe hacer st.stop() después."""
    partidos = list(partidos or [])
    st.markdown(_CSS, unsafe_allow_html=True)

    with st.container(key="bv_top"):
        _, c_saltar = st.columns([5, 1.2])
        with c_saltar:
            st.button("Explorar sin cuenta", key="bv_saltar_top", on_click=_finalizar, use_container_width=True)

    izq, der = st.columns([1.35, 1], gap="large")
    with izq:
        st.markdown(_hero(partidos, logo_b64), unsafe_allow_html=True)
    with der:
        with st.container(key="bv_cuenta"):
            {1: _paso_deportes, 2: _paso_objetivo}.get(_paso(), _paso_cuenta)()


# --------------------------------------------------------------------------- después de entrar
@st.dialog("Personaliza tu ScoreLine")
def dialogo_preferencias():
    """Cambiar las preferencias más tarde (desde Favoritos o el menú de la cuenta)."""
    prefs = pf.obtener() or pf.normalizar(None, None)
    deps = st.pills("¿Qué deportes sigues?", pf.DEPORTES, selection_mode="multi", default=prefs["deportes"],
                    format_func=lambda d: f"{pf.ICONOS[d]} {d}", key="pf_dlg_deps")
    obj = st.radio("¿Qué buscas en ScoreLine?", list(pf.OBJETIVOS), index=list(pf.OBJETIVOS).index(prefs["objetivo"]),
                   format_func=lambda o: f"{pf.OBJETIVOS[o][0]} {pf.OBJETIVOS[o][1]}", key="pf_dlg_obj")
    st.caption("Las preferencias ordenan lo que ves primero; no ocultan nada.")
    st.button("Guardar preferencias", type="primary", use_container_width=True, key="pf_dlg_ok", on_click=_guardar_dialogo)
    if st.session_state.pop("_pf_dlg_listo", False):
        st.rerun()   # recarga completa: cierra el diálogo y aplica el nuevo orden


def _guardar_dialogo() -> None:
    """Callback (corre antes de dibujar): así puede cambiar el deporte de la barra superior sin error."""
    nuevas = pf.normalizar(st.session_state.get("pf_dlg_deps"), st.session_state.get("pf_dlg_obj"))
    en_cuenta = pf.guardar(nuevas)
    pf.aplicar(nuevas, abrir_seccion=False)
    st.toast("Preferencias guardadas en tu cuenta." if en_cuenta else "Preferencias guardadas para esta sesión.")
    st.session_state["_pf_dlg_listo"] = True
