"""Sesión que sobrevive a recargar: tokens (solo su hash en el servidor), vencimiento, revocación y restauración;
y el cupo gratis de ScoreLine AI, que no vuelve a cero al recargar."""
from datetime import timedelta

import pytest

import auth
import sesiones as ses

_CLAVES_ST = (ses._K_REVISADO, ses._K_TOKEN, ses._K_BORRAR, ses._K_DISP, auth.CLAVE_SESION, "_ai_anon_id")


def _limpiar():
    for k in _CLAVES_ST:
        ses.st.session_state.pop(k, None)


@pytest.fixture(autouse=True)
def memoria(monkeypatch):
    monkeypatch.setattr(ses, "_MEMORIA_TESTS", {})
    _limpiar()
    yield
    _limpiar()


@pytest.fixture
def cuentas(monkeypatch):
    usuarios = {"ana@test.com": {"email": "ana@test.com", "nombre": "Ana", "rol": "pro", "activo": True},
                "baja@test.com": {"email": "baja@test.com", "nombre": "Baja", "rol": "gratuito", "activo": False}}
    monkeypatch.setattr(auth, "_obtener_usuario", lambda email: usuarios.get(email))
    return usuarios


def _nueva_sesion_streamlit(monkeypatch, cookies: dict):
    """Simula recargar la página: la sesión de Streamlit empieza vacía y llegan las cookies del navegador."""
    _limpiar()
    monkeypatch.setattr(ses, "_cookie", lambda nombre: cookies.get(nombre))


def test_el_servidor_guarda_solo_el_hash_del_token():
    token = ses.crear("Ana@Test.com")
    assert token not in str(ses._MEMORIA_TESTS) and ses._hash(token) in ses._MEMORIA_TESTS
    assert ses.email_de(token) == "ana@test.com"


def test_token_vencido_revocado_o_raro_no_sirve(monkeypatch):
    token = ses.crear("ana@test.com")
    ses.revocar(token)
    assert ses.email_de(token) is None
    assert ses.email_de("x") is None and ses.email_de("a;b=c" * 10) is None and ses.email_de(None) is None
    viejo = ses.crear("ana@test.com", dias=1)
    futuro = ses._ahora() + timedelta(days=2)
    monkeypatch.setattr(ses, "_ahora", lambda: futuro)
    assert ses.email_de(viejo) is None and ses._hash(viejo) not in ses._MEMORIA_TESTS   # se limpia al leerlo


def test_recargar_la_pagina_mantiene_la_sesion(monkeypatch, cuentas):
    ses.al_iniciar("ana@test.com")                    # inició sesión: el token va a la cookie
    token = ses.st.session_state[ses._K_TOKEN]
    _nueva_sesion_streamlit(monkeypatch, {ses.COOKIE_SESION: token})
    assert not auth.esta_autenticado()
    assert ses.restaurar() is True
    assert auth.usuario_actual()["email"] == "ana@test.com" and auth.usuario_actual()["rol"] == "pro"
    assert ses.restaurar() is False                   # una sola vez por sesión


def test_tras_cerrar_sesion_recargar_no_vuelve_a_entrar(monkeypatch, cuentas):
    ses.al_iniciar("ana@test.com")
    token = ses.st.session_state[ses._K_TOKEN]
    ses.al_cerrar()
    assert ses.st.session_state.get(ses._K_BORRAR) is True
    _nueva_sesion_streamlit(monkeypatch, {ses.COOKIE_SESION: token})   # aunque el navegador aún mande la cookie
    assert ses.restaurar() is False and not auth.esta_autenticado()


def test_cuenta_desactivada_no_se_restaura(monkeypatch, cuentas):
    token = ses.crear("baja@test.com")
    _nueva_sesion_streamlit(monkeypatch, {ses.COOKIE_SESION: token})
    assert ses.restaurar() is False and not auth.esta_autenticado()
    assert ses.st.session_state.get(ses._K_BORRAR) is True and ses.email_de(token) is None


def test_id_del_navegador_se_mantiene(monkeypatch):
    _nueva_sesion_streamlit(monkeypatch, {})
    nuevo = ses.id_dispositivo()
    assert len(nuevo) == 32 and ses.id_dispositivo() == nuevo
    _nueva_sesion_streamlit(monkeypatch, {ses.COOKIE_DISP: nuevo})
    assert ses.id_dispositivo() == nuevo
    _nueva_sesion_streamlit(monkeypatch, {ses.COOKIE_DISP: "<script>"})   # valor raro: se reemplaza
    assert ses.id_dispositivo() != "<script>"


def test_script_de_cookies():
    js = ses.script_cookies("a" * 32, "T" * 43, False)
    assert "sl_disp=" + "a" * 32 in js and "sl_sesion=" + "T" * 43 in js and "Partitioned" in js
    assert "sl_sesion=; max-age=0" in ses.script_cookies("a" * 32, None, True)
    assert "sl_sesion" not in ses.script_cookies("a" * 32, None, False)


def test_cupo_gratis_no_vuelve_a_cero_al_recargar(monkeypatch, tmp_path):
    import chatbot_ai as ca
    monkeypatch.setattr(ca, "_USO_LOCAL_PATH", str(tmp_path / "uso.json"))
    monkeypatch.setattr(ca.planes, "_obtener_firestore", lambda: None)
    monkeypatch.setattr(ca.planes, "uid_actual", lambda: None)
    _nueva_sesion_streamlit(monkeypatch, {})
    disp = ses.id_dispositivo()
    for _ in range(3):
        ca._incrementar_uso()
    assert ca.consultas_usadas() == 3
    _nueva_sesion_streamlit(monkeypatch, {ses.COOKIE_DISP: disp})   # recarga: mismo navegador
    assert ca.consultas_usadas() == 3
    monkeypatch.setattr(ca.planes, "uid_actual", lambda: "ana@test.com")   # con sesión cuenta su cuenta
    assert ca.consultas_usadas() == 0
    ca._incrementar_uso()
    _nueva_sesion_streamlit(monkeypatch, {})
    assert ca.consultas_usadas() == 1
