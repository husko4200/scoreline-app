"""«Continuar con Google»: la identidad de Google entra a la cuenta con el mismo correo o crea una gratuita;
cuentas desactivadas o correos sin verificar no entran (y no se reintenta en cada ejecución)."""
import pytest

import auth
import auth_google as ag

_CLAVES_ST = (auth.CLAVE_SESION, ag._K_AVISO, ag._K_RECHAZO, "_sl_ses_token", "_sl_ses_revisado", "_sl_ses_borrar")


@pytest.fixture(autouse=True)
def limpio():
    for k in _CLAVES_ST:
        ag.st.session_state.pop(k, None)
    yield
    for k in _CLAVES_ST:
        ag.st.session_state.pop(k, None)


@pytest.fixture
def cuentas(monkeypatch):
    usuarios = {"pro@test.com": {"email": "pro@test.com", "nombre": "Cuenta Pro", "rol": "pro", "activo": True,
                                 "password_hash": "x", "salt": "y"},
                "baja@test.com": {"email": "baja@test.com", "nombre": "Baja", "rol": "gratuito", "activo": False,
                                  "password_hash": "x", "salt": "y"}}
    monkeypatch.setattr(auth, "_obtener_usuario", lambda email: usuarios.get(email))
    monkeypatch.setattr(auth, "_guardar_usuario", lambda email, datos: usuarios.__setitem__(email, datos) or True)
    return usuarios


def _google(monkeypatch, email, nombre="Ana Pérez", verificado=True):
    monkeypatch.setattr(ag, "_identidad", lambda: {"email": email, "nombre": nombre, "verificado": verificado})


def test_sin_secrets_el_boton_no_aparece():
    assert ag.disponible() is False


def test_correo_con_cuenta_entra_a_esa_cuenta(monkeypatch, cuentas):
    _google(monkeypatch, "pro@test.com")
    assert ag.sincronizar() is True
    assert auth.usuario_actual()["email"] == "pro@test.com" and auth.es_pro()


def test_correo_nuevo_crea_una_cuenta_gratuita(monkeypatch, cuentas):
    _google(monkeypatch, "ana@gmail.com", "Ana Pérez")
    assert ag.sincronizar() is True
    nueva = cuentas["ana@gmail.com"]
    assert nueva["proveedor"] == "google" and nueva["rol"] == "gratuito" and nueva["nombre"] == "Ana Pérez"
    assert nueva["password_hash"] and nueva["acepta_terminos"] and nueva["mayor_18"]
    assert auth.usuario_actual()["nombre"] == "Ana Pérez" and not auth.es_pro()


def test_cuenta_desactivada_no_entra_y_no_se_reintenta(monkeypatch, cuentas):
    _google(monkeypatch, "baja@test.com")
    assert ag.sincronizar() is False and not auth.esta_autenticado()
    assert ag.aviso() == "Esta cuenta ha sido desactivada." and ag.aviso() is None   # se avisa una vez
    llamadas = []
    monkeypatch.setattr(auth, "_obtener_usuario", lambda email: llamadas.append(email))
    assert ag.sincronizar() is False and llamadas == []                            # no vuelve a consultar


def test_correo_sin_verificar_no_entra(monkeypatch, cuentas):
    _google(monkeypatch, "pro@test.com", verificado=False)
    assert ag.sincronizar() is False and not auth.esta_autenticado()
    assert "no confirmó tu correo" in ag.aviso()


def test_sin_identidad_de_google_no_hace_nada(monkeypatch, cuentas):
    monkeypatch.setattr(ag, "_identidad", lambda: None)
    assert ag.sincronizar() is False and ag.aviso() is None
