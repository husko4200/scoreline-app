"""Favoritos de cada usuario, por deporte, compartidos por todas las secciones (Favoritos, Inicio, Jugadores NBA,
alertas de la campana).

Listas (todas de textos):
  · «equipos»:   equipos NBA (id de ESPN)                       · sesión «fav_equipos»
  · «jugadores»: jugadores NBA (id de ESPN)                     · sesión «jug_favoritos» (la de nba_jugadores.py)
  · «futbol»:    equipos de fútbol («liga:id», p. ej. esp.1:83)  · sesión «fav_futbol»
  · «futbol_jug»: jugadores de fútbol (id de ESPN)              · sesión «fav_futbol_jug»
  · «tenis»:     tenistas («ATP:Sinner J.»)                     · sesión «fav_tenis»
Además, «meta» guarda nombre, imagen y subtítulo de cada favorito marcado desde la página Favoritos, para dibujar la
lista sin volver a pedir los catálogos.

Dónde se guardan (nada se comparte entre usuarios):
  · Con sesión iniciada: en la cuenta (campo «favoritos» del usuario).
  · Sin sesión: en la sesión del navegador. Si después inicia sesión, se suman a los de su cuenta.
  · Al cerrar sesión se vacían (el siguiente que use el navegador no ve los de la cuenta).
"""
import streamlit as st

LISTAS = {"equipos": "fav_equipos", "jugadores": "jug_favoritos", "futbol": "fav_futbol", "futbol_jug": "fav_futbol_jug",
          "tenis": "fav_tenis"}
CLAVE_EQUIPOS = LISTAS["equipos"]
CLAVE_JUGADORES = LISTAS["jugadores"]
CLAVE_META = "fav_meta"            # {"tipo:id": {"n": nombre, "img": url, "s": subtítulo}}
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


def _meta_valida(m):
    return {str(k): {c: str(v.get(c) or "") for c in ("n", "img", "s")} for k, v in (m or {}).items() if isinstance(v, dict)}


def _email():
    try:
        import auth
        usr = auth.usuario_actual() if auth.esta_autenticado() else None
        return (usr or {}).get("email")
    except Exception:  # noqa: BLE001
        return None


def _de_la_cuenta(email):
    """{tipo: [ids], "meta": {...}} guardado en la cuenta, o None."""
    try:
        import auth
        guardado = (auth._obtener_usuario(email) or {}).get(CAMPO_CUENTA)
    except Exception:  # noqa: BLE001
        return None
    if not isinstance(guardado, dict):
        return None
    datos = {tipo: _unicos(guardado.get(tipo)) for tipo in LISTAS}
    datos["meta"] = _meta_valida(guardado.get("meta"))
    return datos


def _de_la_sesion():
    datos = {tipo: _unicos(st.session_state.get(clave)) for tipo, clave in LISTAS.items()}
    datos["meta"] = _meta_valida(st.session_state.get(CLAVE_META))
    return datos


def _a_la_cuenta(email) -> bool:
    try:
        import auth
        registro = dict(auth._obtener_usuario(email) or {})
        if not registro:
            return False
        datos = {tipo: list(st.session_state[clave]) for tipo, clave in LISTAS.items()}
        datos["meta"] = dict(st.session_state[CLAVE_META])
        registro[CAMPO_CUENTA] = datos
        return bool(auth._guardar_usuario(email, registro))
    except Exception:  # noqa: BLE001
        return False


def _poner(datos):
    for tipo, clave in LISTAS.items():
        st.session_state[clave] = list(datos.get(tipo) or [])
    st.session_state[CLAVE_META] = dict(datos.get("meta") or {})


def _cargar():
    """Deja en la sesión los favoritos de quien usa la app. Lee la cuenta solo al empezar y al iniciar/cerrar sesión."""
    email = _email()
    previo = st.session_state.get(CLAVE_DUENO, _SIN_CARGAR)
    if previo == email and all(c in st.session_state for c in (*LISTAS.values(), CLAVE_META)):
        return
    de_sesion = _de_la_sesion()
    vacio = {tipo: [] for tipo in LISTAS} | {"meta": {}}
    if email:
        datos = _de_la_cuenta(email) or vacio
        if previo is None:                                  # inició sesión: se suman los que marcó sin sesión
            datos = {tipo: _unicos(datos[tipo] + de_sesion[tipo]) for tipo in LISTAS} | {"meta": {**de_sesion["meta"], **datos["meta"]}}
    elif previo is None or previo == _SIN_CARGAR:
        datos = de_sesion                                   # sigue sin sesión
    else:
        datos = vacio                                       # cerró sesión
    _poner(datos)
    st.session_state[CLAVE_DUENO] = email
    if email and previo is None and any(de_sesion[t] for t in LISTAS):
        _a_la_cuenta(email)


def _persistir() -> bool:
    """Guarda en la cuenta si hay sesión iniciada. Devuelve False solo si falló la cuenta (y deja el aviso)."""
    email = _email()
    ok = _a_la_cuenta(email) if email else True
    if ok:
        st.session_state.pop(CLAVE_ERROR, None)
    else:
        st.session_state[CLAVE_ERROR] = True
    return ok


# ---------------------------------------------------------------- lectura
def lista(tipo: str) -> list[str]:
    _cargar()
    return list(st.session_state[LISTAS[tipo]])


def equipos() -> list[str]:
    return lista("equipos")


def jugadores() -> list[str]:
    return lista("jugadores")


def futbol() -> list[str]:
    return lista("futbol")


def tenis() -> list[str]:
    return lista("tenis")


def es_favorito(tipo: str, ident) -> bool:
    return str(ident) in lista(tipo)


def meta(tipo: str, ident) -> dict:
    _cargar()
    return dict(st.session_state[CLAVE_META].get(f"{tipo}:{ident}") or {})


def total() -> int:
    return sum(len(lista(t)) for t in LISTAS)


def hay_favoritos() -> bool:
    return total() > 0


def en_la_cuenta() -> bool:
    """True si los favoritos se guardan en una cuenta (hay sesión iniciada)."""
    return bool(_email())


# ---------------------------------------------------------------- escritura
def guardar_lista(tipo: str, ids) -> bool:
    _cargar()
    st.session_state[LISTAS[tipo]] = _unicos(ids)
    return _persistir()


def guardar_equipos(ids) -> bool:
    return guardar_lista("equipos", ids)


def guardar_jugadores(ids) -> bool:
    return guardar_lista("jugadores", ids)


def agregar(tipo: str, ident, info: dict | None = None) -> bool:
    """Marca un favorito (con su nombre/imagen/subtítulo para la lista). Devuelve si quedó guardado."""
    _cargar()
    ident = str(ident)
    if info:
        st.session_state[CLAVE_META][f"{tipo}:{ident}"] = {c: str(info.get(c) or "") for c in ("n", "img", "s")}
    st.session_state[LISTAS[tipo]] = _unicos(st.session_state[LISTAS[tipo]] + [ident])
    return _persistir()


def quitar(tipo: str, ident) -> bool:
    _cargar()
    ident = str(ident)
    st.session_state[LISTAS[tipo]] = [i for i in st.session_state[LISTAS[tipo]] if i != ident]
    st.session_state[CLAVE_META].pop(f"{tipo}:{ident}", None)
    return _persistir()
