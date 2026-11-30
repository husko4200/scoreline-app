"""Favoritos de cada usuario: equipos y jugadores, compartidos por todas las secciones (Inicio, Favoritos, Jugadores,
alertas de la campana).

Dónde se guardan (nada se comparte entre usuarios):
  · Con sesión iniciada: en la cuenta (campo «favoritos» del usuario: {"equipos": [...], "jugadores": [...]}).
  · Sin sesión: en la sesión del navegador. Si después inicia sesión, se suman a los de su cuenta.
  · Al cerrar sesión se vacían (el siguiente que use el navegador no ve los de la cuenta).

Claves de sesión: «fav_equipos» y «jug_favoritos» (la que ya usaba la vista Jugadores de nba_jugadores.py).
Todos los ids son texto (los de ESPN). favoritos_equipos.json y favoritos_jugadores.json ya no se usan.
"""
import streamlit as st

CLAVE_EQUIPOS = "fav_equipos"
CLAVE_JUGADORES = "jug_favoritos"
CLAVE_DUENO = "fav_dueno"          # de quién son los favoritos cargados en la sesión (email, o None sin sesión)
CLAVE_ERROR = "jug_fav_error"      # True si no se pudieron guardar en la cuenta (las vistas muestran un aviso)
CAMPO_CUENTA = "favoritos"
_SIN_CARGAR = "\0"


def _unicos(ids):
    vistos, salida = set(), []
    for i in ids or []:
        i = str(i)
        if i and i not in vistos:
            vistos.add(i)
            salida.append(i)
    return salida


def _email():
    try:
        import auth
        usr = auth.usuario_actual() if auth.esta_autenticado() else None
        return (usr or {}).get("email")
    except Exception:  # noqa: BLE001
        return None


def _de_la_cuenta(email):
    try:
        import auth
        guardado = (auth._obtener_usuario(email) or {}).get(CAMPO_CUENTA)
    except Exception:  # noqa: BLE001
        return None
    if not isinstance(guardado, dict):
        return None
    return _unicos(guardado.get("equipos")), _unicos(guardado.get("jugadores"))


def _a_la_cuenta(email) -> bool:
    try:
        import auth
        registro = dict(auth._obtener_usuario(email) or {})
        if not registro:
            return False
        registro[CAMPO_CUENTA] = {"equipos": list(st.session_state[CLAVE_EQUIPOS]),
                                  "jugadores": list(st.session_state[CLAVE_JUGADORES])}
        return bool(auth._guardar_usuario(email, registro))
    except Exception:  # noqa: BLE001
        return False


def _cargar():
    """Deja en la sesión los favoritos de quien usa la app. Lee la cuenta solo al empezar y al iniciar/cerrar sesión."""
    email = _email()
    previo = st.session_state.get(CLAVE_DUENO, _SIN_CARGAR)
    if previo == email and CLAVE_EQUIPOS in st.session_state and CLAVE_JUGADORES in st.session_state:
        return
    de_sesion = (_unicos(st.session_state.get(CLAVE_EQUIPOS)), _unicos(st.session_state.get(CLAVE_JUGADORES)))
    eqs, jugs = [], []
    if email:
        eqs, jugs = _de_la_cuenta(email) or ([], [])
        if previo is None:                                  # inició sesión: se suman los que marcó sin sesión
            eqs, jugs = _unicos(eqs + de_sesion[0]), _unicos(jugs + de_sesion[1])
    elif previo is None or previo == _SIN_CARGAR:
        eqs, jugs = de_sesion                               # sigue sin sesión
    st.session_state[CLAVE_EQUIPOS], st.session_state[CLAVE_JUGADORES] = eqs, jugs
    st.session_state[CLAVE_DUENO] = email
    if email and previo is None and (de_sesion[0] or de_sesion[1]):
        _a_la_cuenta(email)


def _guardar(clave, ids) -> bool:
    """Guarda en la sesión y, con sesión iniciada, en la cuenta. Devuelve False solo si falló la cuenta."""
    _cargar()
    st.session_state[clave] = _unicos(ids)
    email = _email()
    ok = _a_la_cuenta(email) if email else True
    if ok:
        st.session_state.pop(CLAVE_ERROR, None)
    else:
        st.session_state[CLAVE_ERROR] = True
    return ok


def equipos() -> list[str]:
    _cargar()
    return list(st.session_state[CLAVE_EQUIPOS])


def jugadores() -> list[str]:
    _cargar()
    return list(st.session_state[CLAVE_JUGADORES])


def guardar_equipos(ids) -> bool:
    return _guardar(CLAVE_EQUIPOS, ids)


def guardar_jugadores(ids) -> bool:
    return _guardar(CLAVE_JUGADORES, ids)


def hay_favoritos() -> bool:
    return bool(equipos() or jugadores())


def en_la_cuenta() -> bool:
    """True si los favoritos se guardan en una cuenta (hay sesión iniciada)."""
    return bool(_email())
