"""Sesión que sobrevive a recargar la página e identificador del navegador.

Streamlit olvida st.session_state cada vez que se recarga la página (es una sesión nueva). Para que la persona siga
identificada:
  · Al iniciar sesión (auth.iniciar_sesion) se crea un token al azar. En el servidor solo se guarda su hash sha256, con
    el correo y el vencimiento (DIAS_SESION días), en Firestore (colección «sesiones») o en sesiones.json en local.
    El navegador guarda el token como «sl_sesion».
  · Al abrir la app, restaurar() mira qué guarda el navegador y, si el token sigue vigente, vuelve a iniciar la sesión
    sin pedir la contraseña. Cuenta desactivada o token vencido/revocado: no entra y el token se borra del navegador.
  · Al cerrar sesión (auth.cerrar_sesion) el token se revoca en el servidor y se borra del navegador.
  · id_dispositivo(): un id al azar («sl_disp») que identifica al navegador de quien no inició sesión, y
    uso_ai_local(): las preguntas gratis de ScoreLine AI que ese navegador ya usó («sl_ai_uso»).

Dónde lo guarda el navegador: en localStorage, con copia en cookie, mediante un componente invisible propio
(componentes/almacen) que además le devuelve a Python lo guardado. La app publicada va dentro de un marco (la web .web.app
muestra scoreline.streamlit.app): ahí las cookies son «de terceros» y muchos navegadores no las guardan o no las mandan
al servidor; localStorage dentro del marco sí se conserva. La cookie (st.context.cookies) queda como camino rápido: si
llega, la sesión se restaura sin esperar al componente.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import secrets
import threading
from datetime import datetime, timedelta, timezone

import streamlit as st
import streamlit.components.v1 as components

COLECCION = "sesiones"
ARCHIVO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sesiones.json")
DIAS_SESION = 30
COOKIE_SESION, COOKIE_DISP = "sl_sesion", "sl_disp"   # nombres en el navegador (localStorage y cookie)
CLAVE_USO_AI = "sl_ai_uso"
_RE_TOKEN = re.compile(r"[A-Za-z0-9_-]{20,128}")
_RE_DISP = re.compile(r"[0-9a-f]{32}")
_LOCK = threading.Lock()
_MEMORIA_TESTS: dict | None = None   # los tests ponen aquí un dict y nada toca el disco ni Firestore

# claves de st.session_state
_K_REVISADO = "_sl_ses_revisado"   # ya se miró lo que guarda el navegador en esta sesión de Streamlit
_K_TOKEN = "_sl_ses_token"         # token vigente (para guardarlo en el navegador y revocarlo al salir)
_K_BORRAR = "_sl_ses_borrar"       # hay que borrar el token del navegador
_K_DISP = "_sl_disp"               # id del navegador
_K_NAV = "_sl_nav"                 # lo último que contestó el navegador
_K_ESPERAS = "_sl_nav_esperas"     # vueltas del reloj mientras se espera al navegador
_K_USO_AI = "_sl_ai_uso"           # preguntas gratis usadas sin sesión (para guardarlas en el navegador)


# ---------------------------------------------------------------- tokens (servidor)
def _hash(token: str) -> str:
    return hashlib.sha256(str(token).encode()).hexdigest()


def _ahora() -> datetime:
    return datetime.now(timezone.utc)


def _db():
    if _MEMORIA_TESTS is not None:
        return None
    try:
        import planes
        return planes._obtener_firestore()
    except Exception:  # noqa: BLE001
        return None


def _leer_local() -> dict:
    if _MEMORIA_TESTS is not None:
        return _MEMORIA_TESTS
    try:
        with open(ARCHIVO, encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _escribir_local(data: dict) -> None:
    if _MEMORIA_TESTS is not None:
        return
    tmp = ARCHIVO + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, ARCHIVO)


def _guardar(h: str, doc: dict | None) -> None:
    db = _db()
    if db is not None:
        try:
            ref = db.collection(COLECCION).document(h)
            ref.delete() if doc is None else ref.set(doc)
            return
        except Exception:  # noqa: BLE001
            pass
    with _LOCK:
        data = _leer_local()
        ahora = _ahora().isoformat()
        for k in [k for k, v in data.items() if not isinstance(v, dict) or v.get("vence", "") <= ahora]:
            del data[k]   # limpia los vencidos
        if doc is None:
            data.pop(h, None)
        else:
            data[h] = doc
        _escribir_local(data)


def _buscar(h: str) -> dict | None:
    db = _db()
    if db is not None:
        try:
            snap = db.collection(COLECCION).document(h).get()
            return (snap.to_dict() or None) if snap.exists else None
        except Exception:  # noqa: BLE001
            pass
    with _LOCK:
        doc = _leer_local().get(h)
    return doc if isinstance(doc, dict) else None


def crear(email: str, dias: int = DIAS_SESION) -> str:
    """Token nuevo para esa cuenta (el servidor guarda solo su hash)."""
    token = secrets.token_urlsafe(32)
    ahora = _ahora()
    _guardar(_hash(token), {"email": str(email).strip().lower(), "creado": ahora.isoformat(),
                            "vence": (ahora + timedelta(days=dias)).isoformat()})
    return token


def email_de(token: str | None) -> str | None:
    """El correo de un token vigente, o None (inexistente, vencido, revocado o con formato raro)."""
    if not token or not _RE_TOKEN.fullmatch(str(token)):
        return None
    h = _hash(token)
    doc = _buscar(h)
    if not doc:
        return None
    if str(doc.get("vence", "")) <= _ahora().isoformat():
        _guardar(h, None)
        return None
    return str(doc.get("email") or "") or None


def revocar(token: str | None) -> None:
    if token and _RE_TOKEN.fullmatch(str(token)):
        _guardar(_hash(token), None)


# ---------------------------------------------------------------- navegador (localStorage + cookie)
_ALMACEN = components.declare_component(
    "sl_almacen", path=os.path.join(os.path.dirname(os.path.abspath(__file__)), "componentes", "almacen"))


def _cookie(nombre: str) -> str | None:
    try:
        valor = st.context.cookies.get(nombre)
    except Exception:  # noqa: BLE001
        return None
    return str(valor) if valor else None


def pendiente() -> dict:
    """Lo que el navegador debe guardar ahora ({clave: valor}; None = borrar). Puro sobre st.session_state: se prueba."""
    guardar: dict = {}
    token = st.session_state.get(_K_TOKEN)
    if token and _RE_TOKEN.fullmatch(str(token)):
        guardar[COOKIE_SESION] = str(token)
    elif st.session_state.get(_K_BORRAR):
        guardar[COOKIE_SESION] = None
    disp = st.session_state.get(_K_DISP)
    if disp and _RE_DISP.fullmatch(str(disp)):
        guardar[COOKIE_DISP] = str(disp)
    if st.session_state.get(_K_USO_AI) is not None:
        guardar[CLAVE_USO_AI] = uso_ai_local()
    return guardar


def navegador() -> dict | None:
    """Dibuja el componente invisible (componentes/almacen) y devuelve lo que guarda el navegador: {sl_sesion, sl_disp,
    sl_ai_uso}. None mientras no contesta (la primera ejecución de cada sesión). Va en cada ejecución y siempre en el
    mismo lugar (lo llama restaurar(), al principio de app.py), así el componente no se vuelve a crear."""
    with st.container(key="sl_almacen_box"):   # tema.py lo saca del flujo: no ocupa lugar
        valor = _ALMACEN(guardar=pendiente(), key="sl_almacen", default=None)
    if isinstance(valor, dict):
        st.session_state[_K_NAV] = {k: (str(v) if v is not None else None) for k, v in valor.items()}
    return st.session_state.get(_K_NAV)


def id_dispositivo() -> str:
    """Id al azar del navegador (guardado en el navegador como «sl_disp»); si no hay, se crea uno y navegador() lo guarda."""
    disp = st.session_state.get(_K_DISP)
    if disp:
        return disp
    for cand in ((st.session_state.get(_K_NAV) or {}).get(COOKIE_DISP), _cookie(COOKIE_DISP)):
        if cand and _RE_DISP.fullmatch(str(cand)):
            disp = str(cand)
            break
    else:
        disp = secrets.token_hex(16)
    st.session_state[_K_DISP] = disp
    return disp


def uso_ai_local() -> int:
    """Preguntas gratis de ScoreLine AI que este navegador ya usó sin sesión, según lo que guarda el propio navegador
    (sirve aunque el conteo del servidor se haya perdido). chatbot_ai.py toma el mayor entre esto y el servidor."""
    v = st.session_state.get(_K_USO_AI)
    if v is None:
        v = (st.session_state.get(_K_NAV) or {}).get(CLAVE_USO_AI)
    try:
        return max(0, min(int(v), 1000))
    except (TypeError, ValueError):
        return 0


def guardar_uso_ai(n: int) -> None:
    """Anota las preguntas usadas sin sesión; navegador() las guarda en la próxima ejecución (nunca baja)."""
    st.session_state[_K_USO_AI] = max(int(n), uso_ai_local())


def restaurar() -> bool:
    """Si el navegador guarda un token vigente, vuelve a iniciar la sesión (una vez por sesión de Streamlit).
    Va al principio de app.py, antes de decidir si se muestra la portada. Devuelve True si inició la sesión.
    En la primera ejecución el navegador todavía no contestó: si tampoco llegó la cookie, no decide nada
    (esperando() da True y app.py espera con la pantalla de carga)."""
    nav = navegador()
    if st.session_state.get(_K_REVISADO):
        return False
    import auth
    token = (nav or {}).get(COOKIE_SESION) or _cookie(COOKIE_SESION)
    if nav is None and not token and not auth.esta_autenticado() and st.session_state.get(_K_ESPERAS, 0) < 2:
        return False
    st.session_state[_K_REVISADO] = True
    if nav is not None:
        id_dispositivo()   # deja guardado el id del navegador desde ya
    if auth.esta_autenticado() or not token:
        return False
    email = email_de(token)
    if email and auth.abrir_sesion_guardada(email):
        st.session_state[_K_TOKEN] = token
        return True
    revocar(token)
    st.session_state[_K_BORRAR] = True
    return False


def esperando() -> bool:
    """True mientras no se sabe qué guarda el navegador (primera ejecución de la sesión)."""
    return not st.session_state.get(_K_REVISADO)


@st.fragment(run_every=1.5)
def _reloj_espera() -> None:
    n = st.session_state.get(_K_ESPERAS, 0) + 1
    st.session_state[_K_ESPERAS] = n
    if n >= 2:   # el navegador no contestó en ~1,5 s: se sigue sin lo guardado
        st.rerun()


def esperar_navegador() -> None:
    """app.py lo llama (con la pantalla de carga puesta y antes de st.stop()) mientras esperando(): el componente contesta
    en una fracción de segundo y eso vuelve a ejecutar la app. Si no contesta, este reloj la vuelve a ejecutar igual."""
    _reloj_espera()


def al_iniciar(email: str) -> None:
    """auth.iniciar_sesion (y el inicio con Google) lo llaman al entrar: token nuevo (el anterior se revoca)."""
    revocar(st.session_state.get(_K_TOKEN))
    st.session_state[_K_TOKEN] = crear(email)
    st.session_state[_K_REVISADO] = True
    st.session_state.pop(_K_BORRAR, None)


def al_cerrar() -> None:
    """auth.cerrar_sesion lo llama al salir: revoca el token y pide borrarlo del navegador."""
    revocar(st.session_state.pop(_K_TOKEN, None))
    st.session_state[_K_BORRAR] = True
