"""«Continuar con Google»: entrar con la cuenta de Google usando el inicio de sesión de Streamlit (st.login, OIDC).

Cómo funciona:
  · El botón llama a st.login("google"): la persona elige su cuenta en Google y vuelve a la app. Streamlit guarda su
    identidad (st.user) en una cookie firmada por 30 días, así que también sigue dentro al recargar.
  · sincronizar() (al principio de app.py) pasa esa identidad a una cuenta de ScoreLine:
      - si ya hay una cuenta con ese correo, entra a esa (con su plan Pro o su rol de administrador);
      - si no, se crea una cuenta gratuita con el nombre de Google (sin contraseña utilizable: entra con Google);
      - si la cuenta está desactivada o Google no verificó el correo, no entra: se avisa una vez y no se reintenta
        en esa visita (puede entrar con su correo y contraseña).
  · auth.cerrar_sesion() también cierra la sesión de Google (st.logout).

Solo se muestra si está configurado: sección [auth] y [auth.google] en los Secrets y el paquete Authlib instalado.
Formato de los Secrets (Streamlit Cloud → Settings → Secrets; en local, .streamlit/secrets.toml):

    [auth]
    redirect_uri = "https://TU-APP.streamlit.app/oauth2callback"
    cookie_secret = "una cadena larga y al azar"

    [auth.google]
    client_id = "....apps.googleusercontent.com"
    client_secret = "...."
    server_metadata_url = "https://accounts.google.com/.well-known/openid-configuration"
"""
from __future__ import annotations

import importlib.util
import secrets
from datetime import date

import streamlit as st

PROVEEDOR = "google"
_K_AVISO = "_sl_google_aviso"   # mensaje para mostrar si Google no pudo abrir la sesión
_K_RECHAZO = "_sl_google_rechazo"   # correo de Google que no pudo entrar (no se reintenta en esta sesión)
_REQUERIDOS = ("client_id", "client_secret", "server_metadata_url")


def disponible() -> bool:
    """True si hay Secrets de Google completos y Authlib instalado (si no, el botón no aparece)."""
    try:
        cfg = st.secrets.get("auth") or {}
        g = cfg.get(PROVEEDOR) or {}
        completos = bool(cfg.get("redirect_uri") and cfg.get("cookie_secret") and all(g.get(k) for k in _REQUERIDOS))
    except Exception:  # noqa: BLE001
        return False
    return completos and importlib.util.find_spec("authlib") is not None


def _identidad() -> dict | None:
    """{email, nombre, verificado} de quien entró con Google, o None."""
    try:
        if not st.user.is_logged_in:
            return None
        datos = st.user.to_dict()
    except Exception:  # noqa: BLE001
        return None
    email = str(datos.get("email") or "").strip().lower()
    if not email or "@" not in email:
        return None
    nombre = " ".join(str(datos.get("name") or datos.get("given_name") or email.split("@")[0]).split())[:60]
    return {"email": email, "nombre": nombre, "verificado": datos.get("email_verified", True) is not False}


def cuenta_nueva(email: str, nombre: str) -> dict:
    """Registro de una cuenta creada con Google (puro: se prueba). La contraseña es al azar e imposible de adivinar:
    esa cuenta entra con Google (el hash existe porque auth.py lo espera en cada usuario)."""
    import auth
    salt = auth._generar_salt()
    return {"nombre": nombre or email.split("@")[0], "email": email, "telefono": "", "como_nos_conociste": "Google",
            "acepta_terminos": True, "mayor_18": True, "recibir_novedades": False,
            "salt": salt, "password_hash": auth._hashear(secrets.token_urlsafe(32), salt),
            "rol": "gratuito", "activo": True, "vence": None, "creado": str(date.today()), "proveedor": PROVEEDOR}


def sincronizar() -> bool:
    """Si la persona entró con Google y aún no hay sesión de ScoreLine, la abre (creando la cuenta si hace falta).
    Va al principio de app.py, justo después de sesiones.restaurar() y antes de decidir si se muestra la portada."""
    import auth
    if auth.esta_autenticado():
        return False
    ident = _identidad()
    if ident is None or st.session_state.get(_K_RECHAZO) == ident["email"]:
        return False
    st.session_state[_K_RECHAZO] = ident["email"]   # si algo falla abajo, no se vuelve a intentar en cada ejecución
    if not ident["verificado"]:
        return _rechazar("Google no confirmó tu correo. Prueba con otra cuenta o entra con tu correo y contraseña.")
    usr = auth._obtener_usuario(ident["email"])
    if usr is None:
        if not auth._guardar_usuario(ident["email"], cuenta_nueva(ident["email"], ident["nombre"])):
            return _rechazar("No pudimos crear tu cuenta. Inténtalo de nuevo en un momento.")
    elif not usr.get("activo", True):
        return _rechazar("Esta cuenta ha sido desactivada.")
    if not auth.abrir_sesion_guardada(ident["email"]):
        return _rechazar("No pudimos abrir tu sesión. Inténtalo de nuevo en un momento.")
    st.session_state.pop(_K_RECHAZO, None)
    try:   # token propio en el navegador: al recargar vuelve a entrar aunque la cookie de Google no llegue (marco .web.app)
        import sesiones
        sesiones.al_iniciar(ident["email"])
    except Exception:  # noqa: BLE001
        pass
    return True


def _rechazar(motivo: str) -> bool:
    st.session_state[_K_AVISO] = motivo
    return False


def cerrar() -> None:
    """Cierra también la sesión de Google si la hay (auth.cerrar_sesion lo llama). st.logout recarga la página."""
    try:
        if st.user.is_logged_in:
            ident = _identidad()
            if ident:   # por si la página no llega a recargarse: que no vuelva a entrar sola en esta sesión
                st.session_state[_K_RECHAZO] = ident["email"]
            st.logout()
    except Exception:  # noqa: BLE001
        pass


def aviso() -> str | None:
    return st.session_state.pop(_K_AVISO, None)


def boton(key: str) -> None:
    """«Continuar con Google», la nota legal y un separador «o con tu correo». No dibuja nada si no está configurado."""
    if not disponible():
        return
    st.markdown(CSS, unsafe_allow_html=True)
    with st.container(key=f"sl_google_{key}"):
        st.button("Continuar con Google", key=f"sl_google_btn_{key}", use_container_width=True,
                  on_click=st.login, args=(PROVEEDOR,))
        st.markdown('<p class="sl-google-nota">Al continuar aceptas los <a href="?sec=terminos" target="_blank">Términos y '
                    'Condiciones</a> y la <a href="?sec=privacidad" target="_blank">Política de Privacidad</a>, y '
                    'confirmas que eres mayor de 18 años.</p><div class="sl-google-o"><span>o con tu correo</span></div>',
                    unsafe_allow_html=True)


CSS = """
<style>
html body .stApp [class*="st-key-sl_google_btn_"] button {
  min-height: 46px !important; border-radius: 12px !important; background: #FFFFFF !important; background-image: none !important;
  color: #1F1F1F !important; -webkit-text-fill-color: #1F1F1F !important; border: 1px solid #DADCE0 !important;
  box-shadow: 0 1px 2px rgba(60, 64, 67, .12) !important; font-weight: 600 !important; gap: 10px !important; }
html body .stApp [class*="st-key-sl_google_btn_"] button:hover { background: #F8F9FA !important; border-color: #C6C9CE !important; }
html body .stApp [class*="st-key-sl_google_btn_"] button :is(p, span) { color: inherit !important; -webkit-text-fill-color: inherit !important;
  font-weight: 600 !important; }
html body .stApp [class*="st-key-sl_google_btn_"] button::before { content: ""; width: 18px; height: 18px; flex: none;
  background: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 48 48'%3E%3Cpath fill='%23FFC107' d='M43.6 20.5H42V20H24v8h11.3C33.7 32.7 29.2 36 24 36c-6.6 0-12-5.4-12-12s5.4-12 12-12c3.1 0 5.9 1.2 8 3.1l5.7-5.7C34 6.1 29.3 4 24 4 12.9 4 4 12.9 4 24s8.9 20 20 20 20-8.9 20-20c0-1.3-.1-2.4-.4-3.5z'/%3E%3Cpath fill='%23FF3D00' d='M6.3 14.7l6.6 4.8C14.7 15.1 19 12 24 12c3.1 0 5.9 1.2 8 3.1l5.7-5.7C34 6.1 29.3 4 24 4 16.3 4 9.7 8.3 6.3 14.7z'/%3E%3Cpath fill='%234CAF50' d='M24 44c5.2 0 9.9-2 13.4-5.2l-6.2-5.2C29.2 35.1 26.7 36 24 36c-5.2 0-9.6-3.3-11.3-8l-6.5 5C9.5 39.6 16.2 44 24 44z'/%3E%3Cpath fill='%231976D2' d='M43.6 20.5H42V20H24v8h11.3c-.8 2.2-2.2 4.2-4.1 5.6l6.2 5.2C37 39.2 44 34 44 24c0-1.3-.1-2.4-.4-3.5z'/%3E%3C/svg%3E") center / contain no-repeat; }
html body .sl-google-nota { margin: 6px 2px 0; font-size: .72rem; line-height: 1.4; text-align: center; color: var(--sl-muted, #71717A); }
html body .sl-google-o { display: flex; align-items: center; gap: 10px; margin: 10px 0 2px; font-size: .72rem; font-weight: 600;
  letter-spacing: .06em; text-transform: uppercase; color: var(--sl-faint, #A1A1AA); }
html body .sl-google-o::before, html body .sl-google-o::after { content: ""; flex: 1; height: 1px; background: currentColor; opacity: .35; }
</style>
"""
