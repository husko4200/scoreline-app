"""Preferencias del usuario: qué deportes sigue y qué busca en ScoreLine.

Se eligen en el cuestionario de la portada de bienvenida (o después, desde Favoritos o el menú de la cuenta) y
ordenan lo que se muestra: no ocultan nada, solo ponen primero lo que le interesa.

- Con sesión: se guardan en la cuenta (campo «preferencias» del usuario).
- Sin sesión: valen para la sesión y se pasan a la cuenta si después se registra.
"""
from __future__ import annotations

import streamlit as st

CLAVE = "sl_prefs"
DEPORTES = ["NBA", "Fútbol", "Tenis"]
ICONOS = {"NBA": "🏀", "Fútbol": "⚽", "Tenis": "🎾"}
OBJETIVOS = {
    "vivo": ("📡", "Seguir partidos en vivo", "Marcadores al instante y lo que pasa ahora."),
    "analizar": ("📊", "Analizar estadísticas", "Forma reciente, rachas y cuántas veces se cumplió una línea."),
    "pronosticos": ("🎯", "Ver pronósticos del día", "Probabilidades y proyecciones basadas en estadísticas."),
}
SECCION_INICIO = "🏠 Inicio"   # al terminar la portada siempre se entra a Inicio (clave de app.py)


def _email() -> str | None:
    try:
        import auth
        usr = auth.usuario_actual() if auth.esta_autenticado() else None
        return (usr or {}).get("email")
    except Exception:  # noqa: BLE001
        return None


def obtener() -> dict | None:
    """Preferencias actuales ({"deportes": [...], "objetivo": "..."}) o None si nunca las eligió."""
    if CLAVE in st.session_state:
        return st.session_state[CLAVE]
    email = _email()
    prefs = None
    if email:
        try:
            import auth
            prefs = (auth._obtener_usuario(email) or {}).get("preferencias")
        except Exception:  # noqa: BLE001
            prefs = None
    st.session_state[CLAVE] = prefs if isinstance(prefs, dict) else None
    return st.session_state[CLAVE]


def normalizar(deportes, objetivo) -> dict:
    deps = [d for d in DEPORTES if d in (deportes or [])] or list(DEPORTES)   # sin elección = todos
    return {"deportes": deps, "objetivo": objetivo if objetivo in OBJETIVOS else "pronosticos"}


def guardar(prefs: dict) -> bool:
    """Guarda en la sesión y, si hay sesión iniciada, en la cuenta. Devuelve si quedó guardado en la cuenta."""
    prefs = normalizar(prefs.get("deportes"), prefs.get("objetivo"))
    st.session_state[CLAVE] = prefs
    email = _email()
    if not email:
        return False
    try:
        import auth
        registro = dict(auth._obtener_usuario(email) or {})
        if not registro:
            return False
        registro["preferencias"] = prefs
        return bool(auth._guardar_usuario(email, registro))
    except Exception:  # noqa: BLE001
        return False


# ---------------------------------------------------------------- modo oscuro / claro
TEMAS = ("oscuro", "claro")
TEMA_DEFECTO = "oscuro"          # la app se ve en oscuro mientras el usuario no elija otra cosa (modo_tema.py)
_K_TEMA = "sl_tema_cuenta"       # (correo, modo) leído de la cuenta en esta sesión


def tema() -> str | None:
    """El modo que la persona guardó en su cuenta («oscuro» | «claro»), o None si no inició sesión o nunca eligió.
    Se lee de la cuenta una vez por sesión."""
    email = _email()
    if not email:
        return None
    guardado = st.session_state.get(_K_TEMA)
    if guardado and guardado[0] == email:
        return guardado[1]
    try:
        import auth
        valor = (auth._obtener_usuario(email) or {}).get("tema")
    except Exception:  # noqa: BLE001
        valor = None
    valor = valor if valor in TEMAS else None
    st.session_state[_K_TEMA] = (email, valor)
    return valor


def guardar_tema(modo: str) -> bool:
    """Guarda en la cuenta el modo elegido con el interruptor del menú ☰ (lo llama el botón oculto que pulsa
    modo_tema.py). Sin sesión no hace nada: el navegador ya lo recuerda. Devuelve si quedó guardado en la cuenta."""
    email = _email()
    if modo not in TEMAS or not email:
        return False
    st.session_state[_K_TEMA] = (email, modo)
    try:
        import auth
        registro = dict(auth._obtener_usuario(email) or {})
        if not registro:
            return False
        registro["tema"] = modo
        return bool(auth._guardar_usuario(email, registro))
    except Exception:  # noqa: BLE001
        return False


def aplicar(prefs: dict, abrir_seccion: bool = True) -> None:
    """Ajusta la app a las preferencias: deporte de la barra superior y, al salir de la portada, abre Inicio
    (siempre Inicio, elija lo que elija en «¿Qué buscas?»)."""
    deps = prefs.get("deportes") or DEPORTES
    st.session_state["sl_deporte"] = deps[0] if len(deps) < len(DEPORTES) else "NBA"
    st.session_state["_sl_deporte_prev"] = st.session_state["sl_deporte"]
    if abrir_seccion:
        st.session_state["seccion"] = SECCION_INICIO


def deportes() -> list[str]:
    prefs = obtener()
    return list((prefs or {}).get("deportes") or DEPORTES)


def _deporte_de(m: dict) -> str:
    d = str(m.get("deporte", ""))
    return "NBA" if "NBA" in d else ("Tenis" if "Tenis" in d or "tenis" in d else "Fútbol")


def ordenar_partidos(partidos: list[dict], preferidos: list[str] | None = None) -> list[dict]:
    """Mismo orden por estado (en vivo, por jugar, finalizados) pero con los deportes preferidos primero en cada grupo."""
    pref = preferidos if preferidos is not None else deportes()
    if not pref or len(pref) == len(DEPORTES):
        return list(partidos)
    estado = {"in": 0, "pre": 1, "post": 2}
    return sorted(partidos, key=lambda m: (estado.get(m.get("state"), 3), 0 if _deporte_de(m) in pref else 1))
