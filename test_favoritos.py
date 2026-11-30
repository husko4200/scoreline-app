"""Favoritos de cada usuario: en su cuenta o en su sesión, nunca compartidos entre usuarios."""
import pytest

import favoritos as fv

_CLAVES = (*fv.LISTAS.values(), fv.CLAVE_META, fv.CLAVE_DUENO, fv.CLAVE_ERROR)


@pytest.fixture(autouse=True)
def _sesion_limpia():
    for k in _CLAVES:
        fv.st.session_state.pop(k, None)
    yield
    for k in _CLAVES:
        fv.st.session_state.pop(k, None)


@pytest.fixture
def cuentas(monkeypatch):
    """auth en memoria: nada va a Firestore."""
    import auth
    usuarios = {"ana@test": {"nombre": "Ana"}, "beto@test": {"nombre": "Beto"}}
    monkeypatch.setattr(auth, "_obtener_usuario", lambda email: usuarios.get(email))
    monkeypatch.setattr(auth, "_guardar_usuario", lambda email, datos: usuarios.__setitem__(email, datos) or True)
    return usuarios


def _como(monkeypatch, email):
    monkeypatch.setattr(fv, "_email", lambda: email)


def _nueva_sesion():
    for k in _CLAVES:
        fv.st.session_state.pop(k, None)


def test_sin_sesion_empieza_vacio_y_queda_en_la_sesion(monkeypatch, cuentas):
    _como(monkeypatch, None)
    assert fv.equipos() == [] and fv.jugadores() == []
    assert fv.guardar_equipos(["13", "13", 2]) is True
    assert fv.equipos() == ["13", "2"]
    assert all("favoritos" not in u for u in cuentas.values())


def test_cada_cuenta_tiene_los_suyos(monkeypatch, cuentas):
    _como(monkeypatch, "ana@test")
    fv.guardar_equipos(["13"])
    fv.guardar_jugadores(["77"])
    _nueva_sesion()
    _como(monkeypatch, "beto@test")
    assert fv.equipos() == [] and not fv.hay_favoritos()           # Beto no ve los de Ana
    _nueva_sesion()
    _como(monkeypatch, "ana@test")
    assert fv.equipos() == ["13"] and fv.jugadores() == ["77"]     # Ana los recupera en otra sesión


def test_al_iniciar_sesion_se_suman_los_de_la_sesion(monkeypatch, cuentas):
    cuentas["ana@test"]["favoritos"] = {"equipos": ["13"], "jugadores": []}
    _como(monkeypatch, None)
    fv.guardar_equipos(["2"])
    _como(monkeypatch, "ana@test")
    assert fv.equipos() == ["13", "2"]
    assert cuentas["ana@test"]["favoritos"]["equipos"] == ["13", "2"]


def test_al_cerrar_sesion_no_quedan_a_la_vista(monkeypatch, cuentas):
    _como(monkeypatch, "ana@test")
    fv.guardar_equipos(["13"])
    _como(monkeypatch, None)
    assert fv.equipos() == []


def test_si_la_cuenta_falla_se_avisa(monkeypatch, cuentas):
    import auth
    _como(monkeypatch, "ana@test")
    monkeypatch.setattr(auth, "_guardar_usuario", lambda email, datos: False)
    assert fv.guardar_jugadores(["9"]) is False
    assert fv.jugadores() == ["9"] and fv.st.session_state.get(fv.CLAVE_ERROR) is True


def test_futbol_y_tenis_con_su_nombre_y_escudo(monkeypatch, cuentas):
    _como(monkeypatch, "ana@test")
    fv.agregar("futbol", "esp.1:83", {"n": "Barcelona", "img": "https://x/barca.png", "s": "LaLiga"})
    fv.agregar("tenis", "ATP:Sinner J.", {"n": "Sinner J.", "s": "ATP · #1"})
    assert fv.futbol() == ["esp.1:83"] and fv.tenis() == ["ATP:Sinner J."] and fv.total() == 2
    guardado = cuentas["ana@test"]["favoritos"]
    assert guardado["futbol"] == ["esp.1:83"] and guardado["meta"]["futbol:esp.1:83"]["n"] == "Barcelona"
    _nueva_sesion()
    assert fv.meta("tenis", "ATP:Sinner J.")["s"] == "ATP · #1"            # vuelve desde la cuenta
    fv.quitar("futbol", "esp.1:83")
    assert fv.futbol() == [] and fv.meta("futbol", "esp.1:83") == {}
    assert fv.es_favorito("tenis", "ATP:Sinner J.") and not fv.es_favorito("futbol", "esp.1:83")
