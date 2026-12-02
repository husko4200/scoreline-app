"""Módulo de autenticación Freemium, gestión de suscripciones PRO y control de anuncios.

Permite:
- Navegación libre para visitantes sin forzar login.
- Botón en barra superior y menú lateral para Iniciar Sesión / Registrarse.
- Distinción de niveles: 'invitado', 'gratuito', 'pro' y 'admin'.
- Candado visual para bloquear herramientas exclusivas a usuarios de pago (PRO).
- Banners de anuncios para usuarios gratuitos (que se ocultan automáticamente al pagar).
- Panel de administración para activar clientes con fechas de vencimiento.
"""
import hashlib
from html import escape as _esc
import json
import os
import secrets
from datetime import date, datetime
import streamlit as st

_CARPETA = os.path.dirname(os.path.abspath(__file__))
ARCHIVO_USUARIOS = os.path.join(_CARPETA, "usuarios.json")
CLAVE_SESION = "auth_usuario"
MODAL_KEY = "abrir_modal_login"


# ---------------------------------------------------------------------------
# Seguridad y Criptografía
# ---------------------------------------------------------------------------
def _generar_salt() -> str:
    return secrets.token_hex(16)


def _hashear(password: str, salt: str) -> str:
    hash_bytes = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        100000,
    )
    return hash_bytes.hex()


# ---------------------------------------------------------------------------
# Persistencia de Usuarios (Firestore con respaldo local en usuarios.json)
# ---------------------------------------------------------------------------
def _db_firestore():
    """Obtiene el cliente Firestore compartido sin provocar importación circular."""
    try:
        import planes
        return planes._obtener_firestore()
    except Exception:
        return None


def _secreto(nombre: str) -> str:
    """Valor de st.secrets o de la variable de entorno; "" si no está."""
    valor = os.environ.get(nombre, "")
    try:
        valor = str(st.secrets.get(nombre, valor) or valor)
    except Exception:
        pass
    return str(valor or "").strip()


def _admin_defecto() -> dict | None:
    """Cuenta de administrador inicial, SOLO si se configuró ADMIN_DEFAULT_PASS (no hay contraseña por defecto en el
    código: una clave conocida como «admin123» incumple el deber de seguridad de la Ley 21.719)."""
    pwd_def = _secreto("ADMIN_DEFAULT_PASS")
    if len(pwd_def) < 10:
        return None
    salt = _generar_salt()
    return {
        "nombre": "Administrador",
        "email": "admin@deporte.com",
        "salt": salt,
        "password_hash": _hashear(pwd_def, salt),
        "rol": "admin",
        "plan": "pro",
        "activo": True,
        "vence": None,
        "creado": str(date.today()),
    }


def _pro_demo() -> dict | None:
    """Cuenta Pro de demostración, SOLO si se configuró PRO_DEMO_PASS (antes tenía una contraseña fija en el código)."""
    pwd = _secreto("PRO_DEMO_PASS")
    if len(pwd) < 10:
        return None
    salt = _generar_salt()
    return {
        "nombre": "Cuenta Pro Demo",
        "email": "pro@scoreline.app",
        "salt": salt,
        "password_hash": _hashear(pwd, salt),
        "rol": "pro",
        "plan": "pro",
        "activo": True,
        "vence": None,
        "creado": str(date.today()),
    }


def _cargar_usuarios_local() -> dict:
    if not os.path.exists(ARCHIVO_USUARIOS):
        usuarios_defecto = {mail: datos for mail, datos in (("admin@deporte.com", _admin_defecto()),
                                                            ("pro@scoreline.app", _pro_demo())) if datos}
        _guardar_usuarios_local(usuarios_defecto)
        return usuarios_defecto
    try:
        with open(ARCHIVO_USUARIOS, "r", encoding="utf-8") as f:
            data = json.load(f)
        if "pro@scoreline.app" not in data and (demo := _pro_demo()):
            data["pro@scoreline.app"] = demo
            _guardar_usuarios_local(data)
        return data
    except (OSError, ValueError):
        return {}


def _guardar_usuarios_local(usuarios: dict) -> bool:
    try:
        with open(ARCHIVO_USUARIOS, "w", encoding="utf-8") as f:
            json.dump(usuarios, f, ensure_ascii=False, indent=2)
        return True
    except OSError:
        return False


def _cargar_usuarios() -> dict:
    db = _db_firestore()
    if db is not None:
        try:
            usuarios = {}
            for snap in db.collection("usuarios").stream():
                data = snap.to_dict() or {}
                if "password_hash" in data or "email" in data:
                    usuarios[snap.id] = data
            if "admin@deporte.com" not in usuarios and (adm := _admin_defecto()):
                db.collection("usuarios").document("admin@deporte.com").set(adm, merge=True)
                usuarios["admin@deporte.com"] = adm
            return usuarios
        except Exception:
            pass
    return _cargar_usuarios_local()


def _guardar_usuarios(usuarios: dict) -> bool:
    db = _db_firestore()
    if db is not None:
        try:
            for mail, datos in usuarios.items():
                doc = dict(datos)
                doc["plan"] = "pro" if doc.get("rol") in ("pro", "admin") else "gratis"
                db.collection("usuarios").document(mail).set(doc, merge=True)
            return True
        except Exception:
            return False
    return _guardar_usuarios_local(usuarios)


def _obtener_usuario(email: str) -> dict | None:
    db = _db_firestore()
    if db is not None:
        try:
            snap = db.collection("usuarios").document(email).get()
            if snap.exists:
                data = snap.to_dict() or {}
                if "password_hash" in data:
                    return data
            inicial = {"admin@deporte.com": _admin_defecto, "pro@scoreline.app": _pro_demo}.get(email)
            datos = inicial() if inicial else None   # None si no se configuró su contraseña en los secretos
            if datos:
                db.collection("usuarios").document(email).set(datos, merge=True)
            return datos
        except Exception:
            pass
    return _cargar_usuarios_local().get(email)


def _guardar_usuario(email: str, datos: dict) -> bool:
    doc = dict(datos)
    doc["plan"] = "pro" if doc.get("rol") in ("pro", "admin") else "gratis"
    db = _db_firestore()
    if db is not None:
        try:
            db.collection("usuarios").document(email).set(doc, merge=True)
            return True
        except Exception:
            return False
    usuarios = _cargar_usuarios_local()
    usuarios[email] = doc
    return _guardar_usuarios_local(usuarios)


def _eliminar_usuario(email: str) -> bool:
    db = _db_firestore()
    if db is not None:
        try:
            db.collection("usuarios").document(email).delete()
            return True
        except Exception:
            return False
    usuarios = _cargar_usuarios_local()
    if email in usuarios:
        del usuarios[email]
        return _guardar_usuarios_local(usuarios)
    return True


# ---------------------------------------------------------------------------
# Control de Sesión y Niveles de Usuario
# ---------------------------------------------------------------------------
def usuario_actual() -> dict | None:
    return st.session_state.get(CLAVE_SESION)


def esta_autenticado() -> bool:
    usr = usuario_actual()
    if not usr:
        return False
    if not usr.get("activo", True):
        cerrar_sesion()
        return False
    vence = usr.get("vence")
    if vence:
        try:
            if date.today() > datetime.strptime(vence, "%Y-%m-%d").date():
                usr["rol"] = "gratuito"  # si venció, baja a plan gratuito
        except ValueError:
            pass
    return True


def es_pro() -> bool:
    """Retorna True si el usuario tiene plan de pago activo o es administrador."""
    if not esta_autenticado():
        return False
    usr = usuario_actual()
    return usr.get("rol") in ("pro", "admin")


def es_admin() -> bool:
    return esta_autenticado() and usuario_actual().get("rol") == "admin"


def cerrar_sesion():
    try:
        import sesiones
        sesiones.al_cerrar()   # revoca el token y borra la cookie: al recargar ya no vuelve a entrar sola
    except Exception:  # noqa: BLE001
        pass
    if CLAVE_SESION in st.session_state:
        del st.session_state[CLAVE_SESION]
    try:
        import auth_google
        auth_google.cerrar()   # si entró con Google, cierra también esa sesión
    except Exception:  # noqa: BLE001
        pass
    st.rerun()


def iniciar_sesion(email: str, password: str) -> tuple[bool, str]:
    email = email.strip().lower()
    usr = _obtener_usuario(email)
    if not usr:
        return False, "Usuario o contraseña incorrectos."
    if not usr.get("activo", True):
        return False, "Esta cuenta ha sido desactivada."

    salt = usr.get("salt", "")
    if _hashear(password, salt) != usr.get("password_hash"):
        return False, "Usuario o contraseña incorrectos."

    _poner_sesion(usr, email)
    try:
        import sesiones
        sesiones.al_iniciar(email)   # cookie con token: la sesión sigue aunque se recargue la página
    except Exception:  # noqa: BLE001
        pass
    return True, "¡Sesión iniciada con éxito!"


def abrir_sesion_guardada(email: str) -> bool:
    """Vuelve a iniciar la sesión de una cuenta con un token vigente (sesiones.restaurar), sin pedir la contraseña.
    No entra si la cuenta ya no existe o está desactivada."""
    email = str(email or "").strip().lower()
    usr = _obtener_usuario(email) if email else None
    if not usr or not usr.get("activo", True):
        return False
    _poner_sesion(usr, email)
    return True


def _poner_sesion(usr: dict, email: str) -> None:
    """Deja en la sesión los datos de la cuenta (rol según plan y vencimiento)."""
    rol = usr.get("rol", "gratuito")
    if rol == "gratuito" and str(usr.get("plan", "")).lower() in ("pro", "premium"):
        rol = "pro"
    vence = usr.get("vence")
    if vence:
        try:
            if date.today() > datetime.strptime(vence, "%Y-%m-%d").date():
                rol = "gratuito"
        except ValueError:
            pass

    st.session_state[CLAVE_SESION] = {
        "email": usr.get("email", email),
        "nombre": usr.get("nombre", email.split("@")[0]),
        "rol": rol,
        "activo": usr.get("activo", True),
        "vence": usr.get("vence"),
    }


def registrar_usuario(
    nombre: str,
    email: str,
    password: str,
    rol: str = "gratuito",
    vence: str | None = None,
    telefono: str = "",
    como_nos_conociste: str = "",
    acepta_terminos: bool = True,
    mayor_18: bool = True,
    recibir_novedades: bool = False,
) -> tuple[bool, str]:
    nombre = nombre.strip()
    email = email.strip().lower()
    telefono = telefono.strip()
    como_nos_conociste = como_nos_conociste.strip()

    if not nombre:
        return False, "Ingresa un nombre de usuario."
    if not email or "@" not in email:
        return False, "Ingresa un correo electrónico válido."
    if telefono:
        digitos = "".join(c for c in telefono if c.isdigit())
        if len(digitos) < 7:
            return False, "Ingresa un número de teléfono válido."
    if len(password) < 6:
        return False, "La contraseña debe tener al menos 6 caracteres."
    if not acepta_terminos:
        return False, "Debes aceptar los Términos y Condiciones para registrarte."
    if not mayor_18:
        return False, "Debes confirmar que eres mayor de 18 años."

    if _obtener_usuario(email):
        return False, "Ya existe una cuenta con este correo."

    salt = _generar_salt()
    nuevo = {
        "nombre": nombre or email.split("@")[0],
        "email": email,
        "telefono": telefono,
        "como_nos_conociste": como_nos_conociste,
        "acepta_terminos": bool(acepta_terminos),
        "mayor_18": bool(mayor_18),
        "recibir_novedades": bool(recibir_novedades),
        "salt": salt,
        "password_hash": _hashear(password, salt),
        "rol": rol,
        "activo": True,
        "vence": vence,
        "creado": str(date.today()),
    }
    _guardar_usuario(email, nuevo)
    return True, "Cuenta creada exitosamente."


# ---------------------------------------------------------------------------
# Componentes Visuales: Barra Superior, Login Modal y Candados PRO
# ---------------------------------------------------------------------------
_CSS_AUTH = """
<style>
/* Barra superior de usuario */
.auth-bar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 0.6rem 1.1rem;
    margin-bottom: 1.2rem;
    background: #ffffff;
    border: 1px solid #E2E8F0;
    border-radius: 14px;
    box-shadow: 0 2px 8px -2px rgba(15, 23, 42, 0.05);
}
.auth-bar-left {
    display: flex;
    align-items: center;
    gap: 0.6rem;
    font-size: 0.88rem;
    color: #475569;
}
.auth-badge-pro {
    background: linear-gradient(135deg, #F59E0B, #D97706);
    color: #ffffff;
    font-size: 0.72rem;
    font-weight: 800;
    letter-spacing: 0.06em;
    padding: 0.2rem 0.6rem;
    border-radius: 999px;
    box-shadow: 0 2px 8px rgba(245, 158, 11, 0.35);
}
.auth-badge-free {
    background: #F1F5F9;
    color: #475569;
    font-size: 0.72rem;
    font-weight: 700;
    padding: 0.2rem 0.55rem;
    border-radius: 999px;
}
/* Tarjeta de bloqueo PRO */
.pro-card-lock {
    background: radial-gradient(circle at 10% 20%, rgba(245, 158, 11, 0.08), transparent 45%), #ffffff;
    border: 1px solid rgba(245, 158, 11, 0.35);
    border-radius: 20px;
    padding: 2.2rem 2rem;
    text-align: center;
    margin: 1.5rem 0;
    box-shadow: 0 14px 34px -10px rgba(245, 158, 11, 0.14);
}
.pro-crown {
    font-size: 2.5rem;
    margin-bottom: 0.5rem;
    display: inline-block;
}
.pro-title {
    font-size: 1.4rem;
    font-weight: 800;
    color: #0F172A;
    margin-bottom: 0.4rem;
    font-family: 'Plus Jakarta Sans', system-ui, sans-serif;
}
.pro-desc {
    font-size: 0.92rem;
    color: #64748B;
    max-width: 500px;
    margin: 0 auto 1.4rem;
    line-height: 1.5;
}
/* Banner de anuncios inteligente para usuarios gratuitos (se oculta en PRO) */
.ad-banner {
    background: linear-gradient(135deg, #F8FAFC 0%, #EEF2FF 100%);
    border: 1px solid rgba(99, 102, 241, 0.22);
    border-radius: 14px;
    padding: 0.95rem 1.2rem;
    margin: 1.25rem 0 0.75rem;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 1rem;
    box-shadow: 0 4px 16px -6px rgba(15, 23, 42, 0.08);
    transition: border-color 0.2s cubic-bezier(.22, 1, .36, 1), box-shadow 0.2s cubic-bezier(.22, 1, .36, 1);
}
.ad-banner:hover {
    border-color: rgba(79, 70, 229, 0.42);
    box-shadow: 0 8px 22px -8px rgba(79, 70, 229, 0.16);
}
.ad-info {
    display: flex;
    flex-direction: column;
    gap: 0.25rem;
    min-width: 0;
}
.ad-head {
    display: flex;
    align-items: center;
    gap: 0.5rem;
    flex-wrap: wrap;
}
.ad-tag {
    font-size: 0.64rem;
    font-weight: 800;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    background: rgba(79, 70, 229, 0.10);
    color: #4338CA;
    border: 1px solid rgba(79, 70, 229, 0.20);
    padding: 0.14rem 0.5rem;
    border-radius: 999px;
}
.ad-title {
    font-size: 0.92rem;
    font-weight: 700;
    color: #0F172A;
}
.ad-text {
    font-size: 0.80rem;
    color: #475569;
    line-height: 1.4;
}
.ad-actions {
    display: flex;
    flex-direction: column;
    align-items: flex-end;
    gap: 0.35rem;
    flex-shrink: 0;
}
.ad-cta {
    display: inline-flex;
    align-items: center;
    gap: 0.35rem;
    background: linear-gradient(135deg, #4F46E5 0%, #6366F1 100%);
    color: #FFFFFF !important;
    text-decoration: none !important;
    font-size: 0.78rem;
    font-weight: 700;
    padding: 0.48rem 0.95rem;
    border-radius: 10px;
    white-space: nowrap;
    box-shadow: 0 4px 12px -3px rgba(79, 70, 229, 0.45);
    transition: transform 0.18s cubic-bezier(.22, 1, .36, 1), filter 0.18s ease;
}
.ad-cta:hover {
    transform: translateY(-1px);
    filter: brightness(1.06);
}
.ad-pro-note {
    font-size: 0.68rem;
    font-weight: 600;
    color: #64748B;
    white-space: nowrap;
}
/* Tarjeta de anuncio dark-aware para el sidebar */
.ad-sidebar {
    background: linear-gradient(155deg, rgba(255, 255, 255, 0.05) 0%, rgba(99, 102, 241, 0.08) 100%);
    border: 1px solid rgba(167, 139, 250, 0.24);
    border-radius: 12px;
    padding: 0.85rem 0.9rem;
    margin: 0.75rem 0 0.5rem;
    text-align: left;
}
.ad-sidebar .ad-tag {
    background: rgba(167, 139, 250, 0.16);
    color: #DDD6FE;
    border-color: rgba(167, 139, 250, 0.30);
    display: inline-block;
    margin-bottom: 0.45rem;
}
.ad-sidebar .ad-title {
    font-size: 0.84rem;
    font-weight: 700;
    color: #F8FAFC;
    margin-bottom: 0.25rem;
}
.ad-sidebar .ad-text {
    font-size: 0.74rem;
    color: #CBD5E1;
    margin-bottom: 0.65rem;
}
.ad-sidebar .ad-cta {
    width: 100%;
    justify-content: center;
    padding: 0.45rem 0.8rem;
    font-size: 0.76rem;
}
.ad-sidebar .ad-pro-note {
    display: block;
    text-align: center;
    color: #94A3B8;
    margin-top: 0.45rem;
    font-size: 0.66rem;
}
@media (max-width: 768px) {
    .ad-banner {
        flex-direction: column;
        align-items: flex-start;
        padding: 0.9rem 1rem;
    }
    .ad-actions {
        width: 100%;
        flex-direction: row;
        align-items: center;
        justify-content: space-between;
    }
}
[data-testid="stHorizontalBlock"]:has(.sl-auth-status) {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 14px;
    padding: 0.55rem 0.95rem;
    box-shadow: 0 2px 10px -3px rgba(15, 23, 42, 0.06);
    align-items: center !important;
    margin-top: 0.45rem;
}
.sl-auth-status {
    display: flex;
    align-items: center;
    gap: 0.6rem;
}
@media (max-width: 768px) {
    .sl-auth-status {
        justify-content: center !important;
        text-align: center !important;
        width: 100% !important;
        padding-top: 0 !important;
    }
}
</style>
"""


def barra_superior():
    """Barra superior elegante con estado del usuario y botón de login/registro."""
    try:
        st.markdown(_CSS_AUTH, unsafe_allow_html=True)
        usr = usuario_actual()

        col_izq, col_der = st.columns([2.5, 1])

        with col_izq:
            if esta_autenticado():
                badge = '<span class="auth-badge-pro">PRO ACTIVO</span>' if es_pro() else '<span class="auth-badge-free">MODO GRATUITO</span>'
                if es_admin():
                    badge = '<span class="auth-badge-pro" style="background:#4F46E5;">ADMIN</span>'
                st.markdown(
                    f'<div class="sl-auth-status">'
                    f'<span style="font-weight:700; color:#0F172A;">Hola, {usr.get("nombre")}</span> {badge}'
                    f'</div>',
                    unsafe_allow_html=True,
                )
            else:
                st.markdown(
                    '<div class="sl-auth-status" style="gap:0.5rem;">'
                    '<span style="font-weight:700; color:#0F172A;">ScoreLine · Acceso gratuito</span> '
                    '</div>',
                    unsafe_allow_html=True,
                )

        with col_der:
            if esta_autenticado():
                if st.button("Cerrar sesión", key="top_logout", use_container_width=True):
                    cerrar_sesion()
            else:
                if st.button("Iniciar sesión / Registrarse", type="primary", key="top_login", use_container_width=True):
                    st.session_state[MODAL_KEY] = True
                    st.rerun()

        # Si se pulsa el botón, mostrar formulario desplegable
        if st.session_state.get(MODAL_KEY, False):
            dialogo_autenticacion()
    except Exception:
        pass


def dialogo_autenticacion():
    """Vista enfocada de inicio de sesión, registro gratuito y plan Pro."""
    st.markdown(_CSS_AUTH, unsafe_allow_html=True)
    with st.container(border=True):
        st.markdown(
            '<div style="text-align:center;margin-bottom:8px;">'
            '<div style="font-size:1.15rem;font-weight:800;color:#0F172A;letter-spacing:-0.02em;">ScoreLine · Acceso a tu cuenta</div>'
            '<div style="font-size:.82rem;color:#64748B;margin-top:3px;">'
            'Guarda tus equipos favoritos, sigue marcadores en vivo y revisa estadísticas y pronósticos.'
            '</div></div>',
            unsafe_allow_html=True,
        )
        import planes   # aquí y no arriba: planes importa auth
        # Sin promoción del Pro, la pestaña «ScoreLine Pro» (ventajas y cómo activarlo) no aparece.
        pestanas = st.tabs(["Iniciar sesión", "Crear cuenta gratis"] + (["ScoreLine Pro"] if planes.promocionar() else []))
        t1, t2 = pestanas[0], pestanas[1]
        t3 = pestanas[2] if len(pestanas) > 2 else None

        with t1:
            with st.form("form_modal_login"):
                st.markdown(
                    '<div style="font-size:.82rem;color:#64748B;margin-bottom:6px;">'
                    'Ingresa con tu correo electrónico y contraseña.'
                    '</div>',
                    unsafe_allow_html=True,
                )
                email = st.text_input("Correo electrónico", placeholder="tu@correo.com", key="m_email")
                pwd = st.text_input("Contraseña", type="password", placeholder="••••••••", key="m_pass")
                if st.form_submit_button("Ingresar a ScoreLine", type="primary", use_container_width=True):
                    ok, msg = iniciar_sesion(email, pwd)
                    if ok:
                        st.session_state[MODAL_KEY] = False
                        st.success(msg)
                        st.rerun()
                    else:
                        st.error(msg)

        with t2:
            with st.form("form_modal_reg"):
                st.markdown(
                    '<div style="font-size:.82rem;color:#64748B;margin-bottom:6px;">'
                    'Crea tu cuenta gratuita en menos de un minuto.'
                    '</div>',
                    unsafe_allow_html=True,
                )
                c_u, c_e = st.columns(2)
                nom = c_u.text_input("Nombre de usuario", placeholder="carlos_99", key="m_nom")
                reg_mail = c_e.text_input("Correo electrónico", placeholder="carlos@correo.com", key="m_reg_mail")
                c_t, c_p = st.columns(2)
                reg_tel = c_t.text_input("Teléfono", placeholder="+56 9 1234 5678", key="m_reg_tel")
                reg_pwd = c_p.text_input("Contraseña (mín. 6 caracteres)", type="password", placeholder="••••••••", key="m_reg_pwd")
                reg_conociste = st.selectbox(
                    "¿Cómo nos conociste? (opcional)",
                    [
                        "",
                        "Instagram / TikTok",
                        "YouTube",
                        "Google / Buscador",
                        "Recomendación de un amigo",
                        "Telegram / WhatsApp",
                        "Otro",
                    ],
                    format_func=lambda x: "Selecciona una opción (opcional)" if x == "" else x,
                    key="m_reg_conociste",
                )
                acepta_terminos = st.checkbox("Acepto los [Términos y Condiciones](?sec=terminos) y la "
                                              "[Política de Privacidad](?sec=privacidad)", key="m_reg_terminos")
                mayor_18 = st.checkbox("Confirmo que soy mayor de 18 años", key="m_reg_mayor18")
                recibir_novedades = st.checkbox("Quiero recibir novedades y promociones (opcional)", key="m_reg_novedades")
                if st.form_submit_button("Crear cuenta gratuita", type="primary", use_container_width=True):
                    digitos_tel = "".join(c for c in reg_tel if c.isdigit())
                    if not reg_tel.strip() or len(digitos_tel) < 7:
                        st.error("Ingresa un número de teléfono válido.")
                    else:
                        ok, msg = registrar_usuario(
                            nom,
                            reg_mail,
                            reg_pwd,
                            telefono=reg_tel,
                            como_nos_conociste=reg_conociste,
                            acepta_terminos=acepta_terminos,
                            mayor_18=mayor_18,
                            recibir_novedades=recibir_novedades,
                        )
                        if ok:
                            iniciar_sesion(reg_mail, reg_pwd)   # quien se registra entra directamente
                            st.session_state[MODAL_KEY] = False
                            st.rerun()
                        else:
                            st.error(msg)

        if t3 is not None:
            with t3:
                st.markdown(
                    """
                    <div style="background:linear-gradient(180deg,#F5F7FF 0%,#FFFFFF 60%);border:1px solid #C7D2FE;border-radius:14px;padding:16px 18px;margin-bottom:10px;">
                      <div style="font-weight:800;font-size:1.05rem;color:#1E1B4B;margin-bottom:8px;">★ Ventajas de ScoreLine Pro</div>
                      <div style="font-size:.85rem;color:#334155;line-height:1.7;">
                        <div><b style="color:#4F46E5;">✓</b> <b>Experiencia limpia:</b> navegación fluida sin interrupciones.</div>
                        <div><b style="color:#4F46E5;">✓</b> <b>Estimaciones con modelo Poisson:</b> probabilidad estimada y valor esperado frente a la cuota.</div>
                        <div><b style="color:#4F46E5;">✓</b> <b>Simulación de 4.000 escenarios:</b> minutos y estadísticas estimadas en la NBA.</div>
                        <div><b style="color:#4F46E5;">✓</b> <b>Lector de boletas con IA:</b> lee tu combinada y calcula su probabilidad estimada.</div>
                      </div>
                      <div style="margin-top:8px;font-size:.74rem;color:#64748B;">Las probabilidades son estimaciones hechas con partidos pasados: no garantizan resultados. Solo +18.</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                st.caption("👉 ¿Listo para activarlo? Inicia sesión o crea tu cuenta gratis y elige el plan Pro.")
        if st.button("← Volver a ScoreLine", key="cerrar_modal", use_container_width=True):
            st.session_state[MODAL_KEY] = False
            st.rerun()


def perfil_sidebar():
    """Widget de cuenta en la barra lateral."""
    try:
        usr = usuario_actual()
        if esta_autenticado():
            rol_txt = "Administrador" if es_admin() else ("Suscripción PRO" if es_pro() else "Plan Gratuito")
            st.sidebar.markdown(
                f"""
                <div class="sl-profile-card">
                    <div class="sl-profile-row">
                        <div class="sl-profile-avatar">
                            {_esc(str(usr.get('nombre') or 'U')[:1].upper())}
                        </div>
                        <div class="sl-profile-info">
                            <div class="sl-profile-name">
                                {_esc(str(usr.get('nombre') or ''))}
                            </div>
                            <div class="sl-profile-role {'is-pro' if es_pro() else ''}">
                                {rol_txt}
                            </div>
                        </div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        else:
            if st.sidebar.button("Cuenta / Iniciar sesión", key="sb_login_btn", use_container_width=True):
                st.session_state[MODAL_KEY] = True
                st.session_state["_cerrar_sidebar_login"] = True
                st.rerun()
    except Exception:
        pass


def tarjeta_bloqueo_pro(herramienta: str = "esta herramienta", descripcion: str = ""):
    """Muestra un candado visual llamativo cuando una función es exclusiva para clientes PRO."""
    import planes
    if not planes.promocionar():
        return
    st.markdown(_CSS_AUTH, unsafe_allow_html=True)
    desc = descripcion or "Esta herramienta incluye cálculos avanzados de inteligencia artificial, modelos predictivos y proyecciones de alto valor reservadas para miembros suscriptores."
    st.markdown(
        f"""
        <div class="pro-card-lock">
            <span class="pro-crown">
              <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#F59E0B" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M2 4l3 12h14l3-12-5 4-5-4-5 4z"/><path d="M5 16h14v2H5z"/></svg>
            </span>
            <div class="pro-title">Desbloquea {herramienta} con PRO</div>
            <div class="pro-desc">{desc}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    col1, col2, col3 = st.columns([1, 1.4, 1])
    with col2:
        if st.button("Iniciar sesión o desbloquear Pro", type="primary", key=f"btn_lock_{herramienta}", use_container_width=True):
            st.session_state[MODAL_KEY] = True
            st.rerun()


# Configuración por defecto de espacios publicitarios (se puede sobreescribir en st.secrets["ANUNCIOS"])
_ANUNCIOS_DEFAULT = {
    "banner": {
        "activo": True,
        "badge": "Patrocinado",
        "titulo": "Espacio disponible para patrocinadores deportivos",
        "descripcion": "Promociona tu casa de apuestas, tipster o marca deportiva frente a usuarios activos.",
        "cta": "Anunciarse aquí",
        "url": "",
    },
    "sidebar": {
        "activo": True,
        "badge": "Patrocinado",
        "titulo": "Tu marca deportiva aquí",
        "descripcion": "Banner fijo visible para usuarios gratuitos.",
        "cta": "Espacio disponible",
        "url": "",
    },
}


def _obtener_anuncio(formato: str) -> dict | None:
    """Obtiene la configuración del anuncio desde st.secrets['ANUNCIOS'] o usa los valores por defecto."""
    base = dict(_ANUNCIOS_DEFAULT.get(formato, _ANUNCIOS_DEFAULT["banner"]))
    try:
        sec = st.secrets.get("ANUNCIOS", None)
        if sec and formato in sec:
            custom = sec[formato]
            for k in ("activo", "badge", "titulo", "descripcion", "cta", "url"):
                if k in custom:
                    base[k] = custom[k]
    except Exception:
        pass
    if not base.get("activo", True):
        return None
    return base


def mostrar_anuncio(formato: str = "banner"):
    """Si el usuario es PRO o Admin, NUNCA muestra anuncios. Si es gratuito, muestra el espacio publicitario."""
    try:
        import anuncios
        if not anuncios.PUBLICIDAD_ACTIVA:
            return   # sin publicidad: ScoreLine no tiene fines de lucro (ver anuncios.py)
        if es_pro():
            return  # Sin anuncios para usuarios de pago

        cfg = _obtener_anuncio(formato)
        if not cfg:
            return

        badge = _esc(str(cfg.get("badge", "Patrocinado")))
        titulo = _esc(str(cfg.get("titulo", "")))
        desc = _esc(str(cfg.get("descripcion", "")))
        cta = _esc(str(cfg.get("cta", "Ver más")))
        url = str(cfg.get("url", "") or "").strip()

        if url and (url.startswith("https://") or url.startswith("http://") or url.startswith("mailto:")):
            cta_html = f'<a class="ad-cta" href="{_esc(url)}" target="_blank" rel="noopener noreferrer sponsored">{cta} &rarr;</a>'
        else:
            cta_html = f'<span class="ad-cta" style="opacity:0.9;cursor:default;">{cta}</span>'

        if formato == "sidebar":
            # Los estilos del anuncio se cargan aquí mismo: antes llegaban al final de la página
            # y el anuncio aparecía unos instantes sin formato.
            st.sidebar.markdown(_CSS_AUTH, unsafe_allow_html=True)
            st.sidebar.markdown(
                f"""
                <div class="ad-sidebar">
                    <span class="ad-tag">{badge}</span>
                    <div class="ad-title">{titulo}</div>
                    <div class="ad-text">{desc}</div>
                    {cta_html}
                    <span class="ad-pro-note">Sin anuncios con ScoreLine Pro</span>
                </div>
                """,
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                f"""
                <div class="ad-banner">
                    <div class="ad-info">
                        <div class="ad-head">
                            <span class="ad-tag">{badge}</span>
                            <span class="ad-title">{titulo}</span>
                        </div>
                        <div class="ad-text">{desc}</div>
                    </div>
                    <div class="ad-actions">
                        {cta_html}
                        <span class="ad-pro-note">Sin anuncios con ScoreLine Pro</span>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
    except Exception:
        pass


def panel_administracion():
    """Panel de gestión de clientes exclusivo para el administrador."""
    if not es_admin():
        return

    with st.expander("⚙️ Panel de Gestión de Clientes (Solo Admin)", expanded=False):
        st.caption("Administra las cuentas de tus clientes y asígnales plan PRO o Gratuito.")
        usuarios = _cargar_usuarios()

        tab_lista, tab_crear = st.tabs(["👥 Clientes Registrados", "➕ Crear / Ascender a PRO"])

        with tab_lista:
            for mail, u in usuarios.items():
                if mail == "admin@deporte.com":
                    continue
                c1, c2, c3, c4 = st.columns([1.5, 1, 1, 1])
                rol_badge = "⭐ PRO" if u.get("rol") == "pro" else "Gratuito"
                tel_txt = f"\n\nTel: `{u.get('telefono')}`" if u.get("telefono") else ""
                c1.write(f"**{u.get('nombre')}**\n\n`{mail}`{tel_txt}\n\nPlan: **{rol_badge}**")
                c2.write(f"Estado: {'✅ Activo' if u.get('activo', True) else '❌ Inactivo'}\nVence: {u.get('vence') or 'Permanente'}")

                # Botón ascender a PRO o bajar a Gratis
                if u.get("rol") == "pro":
                    if c3.button("Bajar a Gratis", key=f"free_{mail}"):
                        u["rol"] = "gratuito"
                        _guardar_usuario(mail, u)
                        st.rerun()
                else:
                    if c3.button("⭐ Dar PRO", key=f"pro_{mail}"):
                        u["rol"] = "pro"
                        _guardar_usuario(mail, u)
                        st.rerun()

                # Botón eliminar
                if c4.button("🗑️ Eliminar", key=f"del_{mail}"):
                    _eliminar_usuario(mail)
                    st.rerun()
                st.divider()

        with tab_crear:
            with st.form("form_admin_crear_pro"):
                nuevo_nom = st.text_input("Nombre del cliente")
                nuevo_mail = st.text_input("Email")
                nuevo_pass = st.text_input("Contraseña", value="pro123")
                dias_sub = st.selectbox("Duración del Plan PRO", ["30 días (1 mes)", "90 días (3 meses)", "365 días (1 año)", "Permanente"])
                btn_crear = st.form_submit_button("Crear cuenta PRO")

                if btn_crear:
                    from datetime import timedelta
                    vence_str = None
                    if "30" in dias_sub:
                        vence_str = str(date.today() + timedelta(days=30))
                    elif "90" in dias_sub:
                        vence_str = str(date.today() + timedelta(days=90))
                    elif "365" in dias_sub:
                        vence_str = str(date.today() + timedelta(days=365))

                    ok, msg = registrar_usuario(nuevo_nom, nuevo_mail, nuevo_pass, rol="pro", vence=vence_str)
                    if ok:
                        st.success(f"Cuenta PRO creada con éxito para {nuevo_mail}. Vence: {vence_str or 'Sin vencimiento'}")
                        st.rerun()
                    else:
                        st.error(msg)
