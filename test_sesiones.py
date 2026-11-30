"""Sesión que sobrevive a recargar: tokens (solo su hash en el servidor), vencimiento, revocación y restauración desde
lo que guarda el navegador (localStorage o cookie); y el cupo gratis de ScoreLine AI, que no vuelve a cero al recargar."""
from datetime import timedelta

import pytest

import auth
import sesiones as ses

_CLAVES_ST = (ses._K_REVISADO, ses._K_TOKEN, ses._K_BORRAR, ses._K_DISP, ses._K_NAV, ses._K_ESPERAS, ses._K_USO_AI,
              auth.CLAVE_SESION, "_ai_anon_id")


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


def _nueva_sesion_streamlit(monkeypatch, cookies: dict, guardado: dict | None = None):
    """Simula recargar la página: la sesión de Streamlit empieza vacía; llegan las cookies (si el navegador las manda) y
    el componente contesta con lo que guarda el navegador (`guardado`; None = todavía no contestó)."""
    _limpiar()
    monkeypatch.setattr(ses, "_cookie", lambda nombre: cookies.get(nombre))
    monkeypatch.setattr(ses, "_ALMACEN", lambda **kw: guardado)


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


def test_recargar_dentro_del_marco_sin_cookies(monkeypatch, cuentas):
    """La app dentro de la web .web.app: el navegador no manda cookies, pero guarda el token en localStorage."""
    ses.al_iniciar("ana@test.com")
    token = ses.st.session_state[ses._K_TOKEN]
    assert ses.pendiente()[ses.COOKIE_SESION] == token            # el componente lo guarda en el navegador
    _nueva_sesion_streamlit(monkeypatch, {}, guardado=None)       # recarga: el componente aún no contesta
    assert ses.restaurar() is False and ses.esperando()           # app.py espera con la pantalla de carga
    _nueva_sesion_streamlit(monkeypatch, {}, guardado={ses.COOKIE_SESION: token, ses.COOKIE_DISP: "b" * 32})
    assert ses.restaurar() is True and not ses.esperando()
    assert auth.usuario_actual()["email"] == "ana@test.com" and ses.id_dispositivo() == "b" * 32


def test_si_el_navegador_no_contesta_se_sigue_sin_sesion(monkeypatch, cuentas):
    _nueva_sesion_streamlit(monkeypatch, {}, guardado=None)
    assert ses.restaurar() is False and ses.esperando()
    ses.st.session_state[ses._K_ESPERAS] = 2                       # el reloj de espera dio dos vueltas
    assert ses.restaurar() is False and not ses.esperando() and not auth.esta_autenticado()


def test_lo_que_se_guarda_en_el_navegador(monkeypatch):
    _nueva_sesion_streamlit(monkeypatch, {}, guardado={})
    assert ses.pendiente() == {}                                   # nada que tocar todavía
    disp = ses.id_dispositivo()
    ses.guardar_uso_ai(2)
    assert ses.pendiente() == {ses.COOKIE_DISP: disp, ses.CLAVE_USO_AI: 2}
    ses.guardar_uso_ai(1)                                          # nunca baja
    assert ses.uso_ai_local() == 2
    ses.al_cerrar()
    assert ses.pendiente()[ses.COOKIE_SESION] is None              # al salir se borra el token del navegador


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


def test_cupo_gratis_sigue_aunque_el_servidor_lo_pierda(monkeypatch, tmp_path):
    """Sin Firestore, reiniciar el servidor borra ai_uso.json: vale lo que anotó el navegador (3 de 3 usadas)."""
    import chatbot_ai as ca
    monkeypatch.setattr(ca, "_USO_LOCAL_PATH", str(tmp_path / "uso.json"))
    monkeypatch.setattr(ca.planes, "_obtener_firestore", lambda: None)
    monkeypatch.setattr(ca.planes, "uid_actual", lambda: None)
    monkeypatch.setattr(ca.planes, "es_pro", lambda *a: False)
    _nueva_sesion_streamlit(monkeypatch, {}, guardado={})
    for _ in range(ca.LIMITE_GRATIS):
        ca._incrementar_uso()
    assert ca.consultas_restantes() == 0
    anotado = ses.pendiente()[ses.CLAVE_USO_AI]
    (tmp_path / "uso.json").unlink()                               # el servidor perdió el conteo
    _nueva_sesion_streamlit(monkeypatch, {}, guardado={ses.CLAVE_USO_AI: str(anotado)})
    ses.restaurar()                                                # app.py: lee lo que guarda el navegador
    assert ca.consultas_restantes() == 0
