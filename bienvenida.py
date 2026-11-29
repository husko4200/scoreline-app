"""Portada de bienvenida: lo que trae ScoreLine a la izquierda y la cuenta a la derecha.

Se muestra al entrar cuando no hay sesión iniciada. Quien quiera mirar primero puede
pulsar «Explorar sin cuenta». Registrarse inicia la sesión automáticamente.

Uso en app.py (antes de construir el menú lateral):
    if bienvenida.debe_mostrarse():
        bienvenida.render(partidos_de_hoy)
        st.stop()
"""
import streamlit as st

import auth

CLAVE_VISTA = "_bienvenida_vista"

# Ejemplo ilustrativo de la tarjeta de líneas (no son datos reales: así se rotula en pantalla).
_EJEMPLO_LINEA = 24.5
_EJEMPLO_VALORES = [28, 22, 31, 26, 19, 27, 30, 25, 24, 29]

_CSS = """
<style>
/* La portada ocupa toda la pantalla: sin menú lateral ni cabecera */
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"], [data-testid="collapsedControl"],
[data-testid="stExpandSidebarButton"], [data-testid="stHeader"] { display: none !important; }
html body .stApp [data-testid="stMainBlockContainer"] {
  max-width: 1280px !important; padding: 28px 32px 40px !important; margin: 0 auto !important;
}
html body .stApp { background: #F4F3FA !important; }

/* Barra superior: salir de la portada */
.st-key-bv_top { margin-bottom: -6px; }
.bv-logo { width: 168px; height: auto; display: block; }
.bv-logo-txt { font-size: 1.3rem; color: #FFFFFF; }
.st-key-bv_saltar_top button {
  background: transparent !important; border: 1px solid #D9D6EA !important; color: #2A2550 !important;
  -webkit-text-fill-color: #2A2550 !important; box-shadow: none !important; font-weight: 500 !important;
}
.st-key-bv_saltar_top button:hover { background: #FFFFFF !important; border-color: #B9B3DA !important; }

/* Panel del argumento */
.bv-hero {
  position: relative; overflow: hidden; border-radius: 20px; padding: 44px 44px 36px; min-height: 620px;
  background: #141033; color: #EDEBFA; display: flex; flex-direction: column; gap: 28px;
}
html body [data-testid="stMain"] .bv-hero h1 {
  margin: 0 !important; padding: 0 !important; font-size: clamp(2rem, 3.4vw, 2.9rem) !important; line-height: 1.08 !important;
  font-weight: 650 !important; letter-spacing: -.03em !important; color: #FFFFFF !important; -webkit-text-fill-color: #FFFFFF !important;
  max-width: 15ch;
}
.bv-lead { margin: 0; max-width: 46ch; font-size: 1.02rem; line-height: 1.6; color: #B9B4DD; }

/* La pieza central: la tarjeta de líneas en miniatura */
.bv-demo { border-radius: 14px; background: #1C1745; border: 1px solid rgba(255, 255, 255, .07); padding: 18px 20px 16px; }
.bv-demo-top { display: flex; justify-content: space-between; align-items: flex-start; gap: 16px; }
.bv-demo-q { font-size: .82rem; color: #9C97C2; line-height: 1.4; }
.bv-demo-q b { display: block; margin-top: 2px; font-size: 1.05rem; font-weight: 600; color: #FFFFFF; letter-spacing: -.01em; }
.bv-demo-pct { text-align: right; flex: none; }
.bv-demo-pct b { display: block; font-size: 2.1rem; line-height: 1; font-weight: 650; letter-spacing: -.03em; color: #4ADE80; font-variant-numeric: tabular-nums; }
.bv-demo-pct span { font-size: .75rem; color: #9C97C2; }
.bv-barras { position: relative; display: flex; align-items: flex-end; gap: 6px; height: 118px; margin: 16px 0 0 38px; }
.bv-barras i { flex: 1; border-radius: 5px 5px 2px 2px; display: flex; justify-content: center; padding-top: 5px;
  font-style: normal; font-size: .68rem; font-weight: 600; font-variant-numeric: tabular-nums; }
.bv-barras i.si { background: #22C55E; color: #052E16; }
.bv-barras i.no { background: #3A3466; color: #C9C5E8; }
.bv-corte { position: absolute; left: -4px; right: 0; z-index: 2; border-top: 1.5px dashed #F5C542; pointer-events: none; }
.bv-corte span { position: absolute; left: -34px; top: -9px; padding: 0; font-size: .68rem; font-weight: 600; color: #F5C542; }
.st-key-bv_cuenta [data-baseweb="input"], .st-key-bv_cuenta [data-baseweb="base-input"], .st-key-bv_cuenta input {
  background: #FFFFFF !important; }
.st-key-bv_cuenta [data-baseweb="input"] { border: 1px solid #DEDBEC !important; }
.bv-demo-pie { margin-top: 10px; font-size: .72rem; color: #6E6A96; }

/* Lo que trae */
.bv-lista { display: grid; grid-template-columns: repeat(3, 1fr); gap: 22px; margin-top: auto; }
.bv-item b { display: block; font-size: .92rem; font-weight: 600; color: #FFFFFF; margin-bottom: 4px; }
.bv-item p { margin: 0; font-size: .82rem; line-height: 1.5; color: #9C97C2; }
.bv-item .bv-pro { margin-left: 6px; padding: 1px 6px; border-radius: 999px; font-size: .64rem; font-weight: 600; color: #141033; background: #A99BFF; vertical-align: 1px; }
.bv-hoy { display: flex; align-items: center; gap: 10px; font-size: .85rem; color: #B9B4DD; }
.bv-hoy b { color: #FFFFFF; font-weight: 600; font-variant-numeric: tabular-nums; }
.bv-hoy i { width: 7px; height: 7px; border-radius: 50%; background: #FF6B6B; box-shadow: 0 0 0 3px rgba(255, 107, 107, .2); }
.bv-hoy i.off { background: #A99BFF; box-shadow: 0 0 0 3px rgba(169, 155, 255, .2); }

/* Tarjeta de cuenta */
.st-key-bv_cuenta {
  background: #FFFFFF !important; border: 1px solid #E6E4F0 !important; border-radius: 20px !important;
  padding: 30px 30px 22px !important; box-shadow: 0 20px 48px -28px rgba(20, 16, 51, .35) !important;
}
.bv-c-t { font-size: 1.35rem; font-weight: 650; letter-spacing: -.02em; color: #141033; }
.bv-c-d { margin-top: 4px; font-size: .88rem; line-height: 1.5; color: #625D86; }
.st-key-bv_cuenta [data-testid="stForm"] { border: 0 !important; padding: 0 !important; background: none !important; }
.st-key-bv_cuenta button[kind="primaryFormSubmit"], .st-key-bv_cuenta [data-testid="stBaseButton-primaryFormSubmit"] {
  background: #141033 !important; border-color: #141033 !important; color: #FFFFFF !important; -webkit-text-fill-color: #FFFFFF !important;
  min-height: 44px !important; font-weight: 600 !important; box-shadow: none !important;
}
.st-key-bv_cuenta button[kind="primaryFormSubmit"]:hover, .st-key-bv_cuenta [data-testid="stBaseButton-primaryFormSubmit"]:hover { background: #2A2459 !important; }
.st-key-bv_cuenta button[kind="primaryFormSubmit"] p { color: #FFFFFF !important; -webkit-text-fill-color: #FFFFFF !important; }
.bv-c-nota { margin-top: 12px; font-size: .76rem; color: #8A86A8; text-align: center; }
.st-key-bv_saltar_pie button {
  background: transparent !important; border: 0 !important; box-shadow: none !important; color: #4F46E5 !important;
  -webkit-text-fill-color: #4F46E5 !important; font-weight: 500 !important;
}
.st-key-bv_saltar_pie button:hover { background: #F1F0FA !important; }

@media (max-width: 900px) {
  html body .stApp [data-testid="stMainBlockContainer"] { padding: 16px 14px 32px !important; }
  .bv-hero { min-height: 0; padding: 28px 22px 24px; gap: 22px; }
  .bv-lista { grid-template-columns: 1fr; gap: 14px; }
  .bv-barras { height: 96px; }
}
/* En el teléfono la cuenta debe quedar cerca: se omiten la lista y la nota del ejemplo */
@media (max-width: 640px) {
  .bv-lista, .bv-demo-pie { display: none; }
  .bv-hero { padding-bottom: 22px; }
}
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


def _saltar():
    st.session_state[CLAVE_VISTA] = True


def _demo_html() -> str:
    vals = _EJEMPLO_VALORES
    alto = max(vals) * 1.08
    cumple = sum(1 for v in vals if v > _EJEMPLO_LINEA)
    barras = "".join(
        f'<i class="{"si" if v > _EJEMPLO_LINEA else "no"}" style="height:{100 * v / alto:.0f}%">{v}</i>' for v in vals
    )
    corte = 100 * _EJEMPLO_LINEA / alto
    linea_txt = f"{_EJEMPLO_LINEA:.1f}".replace(".", ",")
    return (
        '<div class="bv-demo" role="img" aria-label="Ejemplo: superó la línea de '
        f'{linea_txt} puntos en {cumple} de {len(vals)} partidos">'
        '<div class="bv-demo-top">'
        f'<div class="bv-demo-q">Ejemplo de tarjeta de línea<b>Más de {linea_txt} puntos, últimos {len(vals)} partidos</b></div>'
        f'<div class="bv-demo-pct"><b>{round(100 * cumple / len(vals))}%</b><span>{cumple} de {len(vals)} cumplidos</span></div>'
        '</div>'
        f'<div class="bv-barras">{barras}<div class="bv-corte" style="bottom:{corte:.0f}%"><span>{linea_txt}</span></div></div>'
        '<div class="bv-demo-pie">Cada barra es un partido, del más antiguo al más reciente. En verde, los que superaron la línea.</div>'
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
        '<h1>Antes de apostar, mira cuántas veces se cumplió la línea</h1>'
        '<p class="bv-lead">ScoreLine cruza los últimos partidos de NBA, fútbol y tenis con la línea que te ofrecen '
        'y te muestra en segundos si el historial está de tu lado.</p>'
        f'{_demo_html()}'
        f'{_hoy_html(partidos)}'
        '<div class="bv-lista">'
        '<div class="bv-item"><b>Líneas con historial</b><p>Puntos, rebotes, goles, córners, tarjetas o games: '
        'elige la línea y ve en qué partidos se cumplió.</p></div>'
        '<div class="bv-item"><b>Marcadores en vivo</b><p>NBA y más de 20 ligas de fútbol, actualizados cada 30 segundos.</p></div>'
        '<div class="bv-item"><b>Proyecciones y alertas<span class="bv-pro">Pro</span></b><p>Simulación de cada partido y '
        'avisos cuando se mueve la línea de tus favoritos.</p></div>'
        '</div>'
        '</section>'
    )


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
            _saltar()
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
            _saltar()
            st.rerun()


def render(partidos=None, logo_b64: str = ""):
    """Dibuja la portada completa. Quien llama debe hacer st.stop() después."""
    partidos = list(partidos or [])
    st.markdown(_CSS, unsafe_allow_html=True)

    with st.container(key="bv_top"):
        _, c_saltar = st.columns([5, 1.2])
        with c_saltar:
            st.button("Explorar sin cuenta", key="bv_saltar_top", on_click=_saltar, use_container_width=True)

    izq, der = st.columns([1.35, 1], gap="large")
    with izq:
        st.markdown(_hero(partidos, logo_b64), unsafe_allow_html=True)
    with der:
        with st.container(key="bv_cuenta"):
            st.markdown(
                '<div class="bv-c-t">Crea tu cuenta gratis</div>'
                '<div class="bv-c-d">Guarda tus equipos y jugadores favoritos y recibe sus alertas. '
                'No necesitas tarjeta.</div>',
                unsafe_allow_html=True,
            )
            t_reg, t_login = st.tabs(["Crear cuenta", "Iniciar sesión"])
            with t_reg:
                _form_registro()
            with t_login:
                _form_login()
            st.markdown('<div class="bv-c-nota">¿Prefieres mirar primero?</div>', unsafe_allow_html=True)
            st.button("Explorar ScoreLine sin cuenta", key="bv_saltar_pie", on_click=_saltar, use_container_width=True)
