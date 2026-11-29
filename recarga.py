"""Recarga en caliente de los módulos del proyecto que cambiaron en disco.

Por qué existe: Streamlit Community Cloud, al recibir un push, vuelve a leer app.py pero a veces deja en memoria la
versión VIEJA de los módulos importados (rachas, bienvenida, inicio…). Resultado: app.py nuevo llamando a funciones que el
módulo viejo no tiene (AttributeError: rachas.pagina) o cambios que no aparecen (iconos de la portada) hasta reiniciar
la app a mano desde el panel de Streamlit.

Qué hace: en cada ejecución compara la fecha del archivo de cada módulo del proyecto con la del momento en que el proceso
arrancó (o con la de su última recarga). Si el archivo es más nuevo, lo recarga en su lugar (importlib.reload), así las
referencias que otros módulos tienen a él (`import rachas`) ven el código nuevo. Se recargan primero las dependencias.

Uso en app.py, justo después de los imports:
    recarga.modulos_cambiados()
"""
from __future__ import annotations

import importlib
import logging
import os
import sys
import time

_CARPETA = os.path.dirname(os.path.abspath(__file__))
_LOG = logging.getLogger(__name__)
# Estado que sobrevive entre ejecuciones del script (vive en el propio módulo `sys`, que nunca se recarga)
_CLAVE = "_scoreline_recarga"


def _inicio_proceso() -> float:
    """Hora (epoch) en que arrancó el proceso: /proc en Linux (Streamlit Cloud), GetProcessTimes en Windows; si no se
    puede saber, la hora de la primera llamada (entonces solo se detectan los cambios posteriores)."""
    try:
        return os.stat(f"/proc/{os.getpid()}").st_ctime
    except OSError:
        pass
    if os.name == "nt":
        try:
            import ctypes  # noqa: PLC0415
            from ctypes import wintypes  # noqa: PLC0415
            tiempos = [wintypes.FILETIME() for _ in range(4)]
            k32 = ctypes.windll.kernel32
            k32.GetCurrentProcess.restype = wintypes.HANDLE          # sin esto el handle se trunca a 32 bits
            k32.GetProcessTimes.argtypes = [wintypes.HANDLE] + [ctypes.POINTER(wintypes.FILETIME)] * 4
            k32.GetProcessTimes.restype = wintypes.BOOL
            if k32.GetProcessTimes(k32.GetCurrentProcess(), *(ctypes.byref(t) for t in tiempos)):
                c = tiempos[0]
                return ((c.dwHighDateTime << 32) | c.dwLowDateTime) / 1e7 - 11644473600   # FILETIME (1601) → epoch
        except Exception:  # noqa: BLE001
            pass
    return time.time()


def _estado() -> dict:
    est = getattr(sys, _CLAVE, None)
    if est is None:
        est = {"inicio": _inicio_proceso(), "vistos": {}}
        setattr(sys, _CLAVE, est)
    return est


def _modulos_del_proyecto() -> list[tuple[str, object, str]]:
    salida = []
    for nombre, mod in list(sys.modules.items()):   # orden de importación
        archivo = getattr(mod, "__file__", None) or ""
        if (nombre not in ("__main__", __name__) and archivo.endswith(".py")
                and os.path.dirname(os.path.abspath(archivo)) == _CARPETA and not nombre.startswith("test_")):
            salida.append((nombre, mod, archivo))
    return salida


def modulos_cambiados() -> list[str]:
    """Recarga los módulos del proyecto cuyo archivo cambió desde que se cargaron. Devuelve sus nombres."""
    est = _estado()
    vistos: dict = est["vistos"]
    viejos = []
    for nombre, mod, archivo in _modulos_del_proyecto():
        try:
            mtime = os.path.getmtime(archivo)
        except OSError:
            continue
        referencia = vistos.get(nombre, est["inicio"])
        if mtime > referencia + 1:          # +1 s de margen por la resolución del sistema de archivos
            viejos.append((nombre, mod, mtime))
        else:
            vistos.setdefault(nombre, max(mtime, est["inicio"]))
    recargados = []
    # Al revés del orden de importación: un módulo entra en sys.modules antes que los que él importa, así que las
    # dependencias quedan primero.
    for nombre, mod, mtime in reversed(viejos):
        try:
            importlib.reload(mod)
            recargados.append(nombre)
        except Exception:  # noqa: BLE001  (un error de sintaxis no debe tumbar la app: queda la versión anterior)
            _LOG.exception("No se pudo recargar %s", nombre)
        vistos[nombre] = mtime
    if recargados:
        _LOG.warning("Módulos recargados tras un cambio en disco: %s", ", ".join(recargados))
    return recargados
