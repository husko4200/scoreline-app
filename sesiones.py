"""Sesión que sobrevive a recargar la página e identificador del navegador.

Streamlit olvida st.session_state cada vez que se recarga la página (es una sesión nueva). Para que la persona siga
identificada:
  · Al iniciar sesión (auth.iniciar_sesion) se crea un token al azar. En el servidor solo se guarda su hash sha256, con
    el correo y el vencimiento (DIAS_SESION días), en Firestore (colección «sesiones») o en sesiones.json en local.
    El navegador guarda el token en la cookie «sl_sesion».
  · Al abrir la app, restaurar() lee esa cookie y, si el token sigue vigente, vuelve a iniciar la sesión sin pedir la
    contraseña. Cuenta desactivada o token vencido/revocado: no entra y la cookie se borra.
  · Al cerrar sesión (auth.cerrar_sesion) el token se revoca en el servidor y la cookie se borra.
  · id_dispositivo(): un id al azar en la cookie «sl_disp» (2 años) que identifica al navegador de quien no inició
    sesión (p. ej. para contar sus preguntas gratis de ScoreLine AI aunque recargue la página).

Las cookies se leen con st.context.cookies (las que el navegador mandó al abrir la sesión) y se escriben desde la página
con un componente sin alto (sincronizar(), una vez por ejecución). En https van con SameSite=None; Secure; Partitioned,
para que también funcionen con la app dentro del iframe de la web .web.app.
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

COLECCION = "sesiones"
ARCHIVO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sesiones.json")
DIAS_SESION = 30
COOKIE_SESION, COOKIE_DISP = "sl_sesion", "sl_disp"
_SEG_DISP = 2 * 365 * 86400
_RE_TOKEN = re.compile(r"[A-Za-z0-9_-]{20,128}")
_RE_DISP = re.compile(r"[0-9a-f]{32}")
_LOCK = threading.Lock()
_MEMORIA_TESTS: dict | None = None   # los tests ponen aquí un dict y nada toca el disco ni Firestore

# claves de st.session_state
_K_REVISADO = "_sl_ses_revisado"   # ya se miró la cookie de sesión en esta sesión de Streamlit
_K_TOKEN = "_sl_ses_token"         # token vigente (para escribir la cookie y revocarlo al salir)
_K_BORRAR = "_sl_ses_borrar"       # hay que borrar la cookie de sesión
_K_DISP = "_sl_disp"               # id del navegador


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


# ---------------------------------------------------------------- cookies (navegador)
def _cookie(nombre: str) -> str | None:
    try:
        valor = st.context.cookies.get(nombre)
    except Exception:  # noqa: BLE001
        return None
    return str(valor) if valor else None


def id_dispositivo() -> str:
    """Id al azar del navegador (cookie «sl_disp»); si no la trae, se crea uno y se guarda al sincronizar()."""
    disp = st.session_state.get(_K_DISP)
    if disp:
        return disp
    disp = _cookie(COOKIE_DISP)
    if not disp or not _RE_DISP.fullmatch(disp):
        disp = secrets.token_hex(16)
    st.session_state[_K_DISP] = disp
    return disp


def restaurar() -> bool:
    """Una vez por sesión de Streamlit: si llega la cookie con un token vigente, vuelve a iniciar la sesión.
    Va al principio de app.py, antes de decidir si se muestra la portada. Devuelve True si inició la sesión."""
    if st.session_state.get(_K_REVISADO):
        return False
    st.session_state[_K_REVISADO] = True
    import auth
    if auth.esta_autenticado():
        return False
    token = _cookie(COOKIE_SESION)
    if not token:
        return False
    email = email_de(token)
    if email and auth.abrir_sesion_guardada(email):
        st.session_state[_K_TOKEN] = token
        return True
    revocar(token)
    st.session_state[_K_BORRAR] = True
    return False


def al_iniciar(email: str) -> None:
    """auth.iniciar_sesion lo llama al entrar: token nuevo (el anterior de este navegador se revoca)."""
    revocar(st.session_state.get(_K_TOKEN))
    st.session_state[_K_TOKEN] = crear(email)
    st.session_state[_K_REVISADO] = True
    st.session_state.pop(_K_BORRAR, None)


def al_cerrar() -> None:
    """auth.cerrar_sesion lo llama al salir: revoca el token y pide borrar la cookie."""
    revocar(st.session_state.pop(_K_TOKEN, None))
    st.session_state[_K_BORRAR] = True


def script_cookies(disp: str, token: str | None, borrar: bool) -> str:
    """JS que deja las cookies como deben quedar (puro: se prueba)."""
    partes = [f"'{COOKIE_DISP}={disp}; max-age={_SEG_DISP}; path=/'"]
    if token:
        partes.append(f"'{COOKIE_SESION}={token}; max-age={DIAS_SESION * 86400}; path=/'")
    elif borrar:
        partes.append(f"'{COOKIE_SESION}=; max-age=0; path=/'")
    lineas = "".join(f"d.cookie={p}+x;" for p in partes)
    return ("<script>(function(){try{var w=window.parent,d=w.document;"
            "var x=w.location.protocol==='https:'?'; SameSite=None; Secure; Partitioned':'; SameSite=Lax';"
            f"{lineas}}}catch(e){{}}}})();</script>")


def sincronizar() -> None:
    """Escribe las cookies (id del navegador y token de sesión, o su borrado). Una vez por ejecución; como el contenido
    solo cambia al entrar o salir, el navegador no lo vuelve a ejecutar en cada recarga del script."""
    import streamlit.components.v1 as comp
    token = st.session_state.get(_K_TOKEN)
    if token and not _RE_TOKEN.fullmatch(str(token)):
        token = None
    comp.html(script_cookies(id_dispositivo(), token, bool(st.session_state.get(_K_BORRAR))), height=0, width=0)
