"""Alertas por usuario: ajustes propios (sesión o cuenta) y lo «ya visto» de cada uno."""
import pytest

import alertas as al


@pytest.fixture(autouse=True)
def _sesion_limpia():
    for k in (al.CLAVE_CFG, al.CLAVE_ESTADO, *al._CLAVES_WIDGETS):
        al.st.session_state.pop(k, None)
    yield
    for k in (al.CLAVE_CFG, al.CLAVE_ESTADO, *al._CLAVES_WIDGETS):
        al.st.session_state.pop(k, None)


class _CuentasFalsas:
    """Reemplaza auth: usuarios en memoria (nada va a Firestore)."""

    def __init__(self, usuarios):
        self.usuarios = usuarios

    def _obtener_usuario(self, email):
        return self.usuarios.get(email)

    def _guardar_usuario(self, email, datos):
        self.usuarios[email] = datos
        return True


@pytest.fixture
def cuentas(monkeypatch):
    import auth
    falsas = _CuentasFalsas({"ana@test": {"nombre": "Ana"}, "beto@test": {"nombre": "Beto"}})
    monkeypatch.setattr(auth, "_obtener_usuario", falsas._obtener_usuario)
    monkeypatch.setattr(auth, "_guardar_usuario", falsas._guardar_usuario)
    return falsas


def _como(monkeypatch, email):
    monkeypatch.setattr(al, "_email", lambda: email)


def test_normalizar_config_rellena_y_acota():
    assert al.normalizar_config(None) == al.CONFIG_BASE
    cfg = al.normalizar_config({"partido": False, "minutos": 999, "umbral": "x", "otra": 1})
    assert cfg == {**al.CONFIG_BASE, "partido": False, "minutos": 180}


def test_sin_sesion_los_ajustes_quedan_en_la_sesion(monkeypatch, cuentas):
    _como(monkeypatch, None)
    assert al.guardar_config({"lesion": False}) is False          # no hay cuenta donde guardar
    assert al.cargar_config()["lesion"] is False
    assert "alertas" not in cuentas.usuarios["ana@test"]


def test_cada_cuenta_tiene_sus_propios_ajustes(monkeypatch, cuentas):
    _como(monkeypatch, "ana@test")
    assert al.guardar_config({"linea": False, "minutos": 10}) is True
    al.st.session_state.pop(al.CLAVE_CFG)                          # otra sesión (otro navegador, otro día)
    _como(monkeypatch, "beto@test")
    assert al.cargar_config() == al.CONFIG_BASE                    # Beto no hereda lo de Ana
    _como(monkeypatch, "ana@test")
    assert al.cargar_config()["linea"] is False and al.cargar_config()["minutos"] == 10


def test_al_iniciar_sesion_se_quedan_los_ajustes_de_la_sesion(monkeypatch, cuentas):
    _como(monkeypatch, None)
    al.guardar_config({"partido": False})
    al.st.session_state["al_partido"] = False                      # estado del interruptor
    _como(monkeypatch, "beto@test")                                # inicia sesión: su cuenta no tiene ajustes
    assert al.cargar_config()["partido"] is False
    assert "al_partido" not in al.st.session_state                 # el interruptor se vuelve a leer


def test_cada_usuario_recibe_su_aviso_de_lesion(monkeypatch):
    """Antes el estado «visto» era un archivo compartido: el primero que revisaba se quedaba con el aviso."""
    reporte = {"7": {"estado": ""}}
    monkeypatch.setattr(al.favoritos, "jugadores", lambda: ["7"])
    monkeypatch.setattr(al.favoritos, "equipos", lambda: [])
    for nombre, f in {"mapa_equipos": lambda: {}, "precargar": lambda *a, **k: None,
                      "jugadores_info": lambda: {"7": {"nombre": "Jugador Siete"}}, "equipo_de_jugador": lambda pid: None,
                      "foto": lambda pid: "", "nivel_lesion": lambda e: "mal", "lesiones": lambda: reporte}.items():
        monkeypatch.setattr(al.fd, nombre, f)
    cfg = al.normalizar_config({"partido": False, "linea": False})
    ana, beto = {}, {}
    assert al.revisar(cfg, 1, ana) == [] and al.revisar(cfg, 1, beto) == []   # primera revisión: punto de partida
    reporte["7"] = {"estado": "Out"}
    assert [a["tipo"] for a in al.revisar(cfg, 2, ana)] == ["lesion"]
    assert [a["tipo"] for a in al.revisar(cfg, 2, beto)] == ["lesion"]       # Beto también se entera
    assert al.revisar(cfg, 3, ana) == []                                     # y no se repite
