import importlib
import os
import sys
import time

import recarga


def _preparar(tmp_path, monkeypatch, codigo: str, nombre: str = "modrc_prueba"):
    archivo = tmp_path / f"{nombre}.py"
    archivo.write_text(codigo, encoding="utf-8")
    monkeypatch.syspath_prepend(str(tmp_path))
    monkeypatch.setattr(recarga, "_CARPETA", str(tmp_path))
    monkeypatch.setattr(sys, recarga._CLAVE, {"inicio": time.time() + 5, "vistos": {}}, raising=False)
    sys.modules.pop(nombre, None)
    mod = importlib.import_module(nombre)
    return archivo, mod


def _tocar(archivo, codigo: str, adelanto: float = 30):
    archivo.write_text(codigo, encoding="utf-8")
    t = time.time() + adelanto
    os.utime(archivo, (t, t))


def test_recarga_el_modulo_cambiado_como_en_streamlit_cloud(tmp_path, monkeypatch):
    archivo, mod = _preparar(tmp_path, monkeypatch, "def f():\n    return 1\n")
    referencia = mod                                   # como `import rachas` en app.py: misma referencia de módulo
    assert recarga.modulos_cambiados() == []           # nada cambió todavía
    _tocar(archivo, "def f():\n    return 2\n\ndef pagina():\n    return 'ok'\n")
    assert recarga.modulos_cambiados() == ["modrc_prueba"]
    assert referencia.f() == 2 and referencia.pagina() == "ok"   # la referencia vieja ve el código nuevo
    assert recarga.modulos_cambiados() == []           # y no se vuelve a recargar sin otro cambio
    sys.modules.pop("modrc_prueba", None)


def test_un_error_de_sintaxis_no_tumba_la_app(tmp_path, monkeypatch):
    archivo, mod = _preparar(tmp_path, monkeypatch, "def f():\n    return 1\n", "modrc_roto")
    _tocar(archivo, "def f(:\n")
    assert recarga.modulos_cambiados() == []           # no se pudo recargar: queda la versión anterior
    assert mod.f() == 1
    sys.modules.pop("modrc_roto", None)


def test_solo_toca_modulos_de_la_carpeta_del_proyecto(tmp_path, monkeypatch):
    monkeypatch.setattr(recarga, "_CARPETA", str(tmp_path))
    nombres = [n for n, _m, _a in recarga._modulos_del_proyecto()]
    assert "os" not in nombres and "streamlit" not in nombres and "__main__" not in nombres
