"""Bustos (cabeza y hombros) de jugadores sin fondo (PNG transparente) a partir de una foto cualquiera.

Usa MODNet (matting de retratos, versión cuantizada de ~6,6 MB, Xenova/modnet en Hugging Face) con onnxruntime.
El modelo se descarga una vez y se verifica su huella SHA-256 antes de usarlo.

Cada foto toma ~0,5–1,5 s, así que se procesan en segundo plano (un solo hilo) y quedan en disco:
`cabezas(urls)` devuelve al instante las que ya están listas y encola las demás.
"""
from __future__ import annotations

import base64
import hashlib
import io
import os
import threading
from concurrent.futures import ThreadPoolExecutor

import requests

_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".cache_box")
_DIR_RECORTES = os.path.join(_DIR, "recortes")
_MODELO = os.path.join(_DIR, "modelos", "modnet_q.onnx")
_MODELO_URL = "https://huggingface.co/Xenova/modnet/resolve/main/onnx/model_quantized.onnx"
_MODELO_SHA256 = "92e49898c3e05a6d7a944fc67a8cb87c4aad754ffb6ebd949528c7d1105fee3a"
_HDRS = {"User-Agent": "ScoreLine/1.0 (https://scoreline-ai.web.app) python-requests"}
_LADO = 320                      # resolución de entrada del modelo (lado corto)

_LOCK = threading.Lock()
_POOL = ThreadPoolExecutor(max_workers=1, thread_name_prefix="recorte")
_EN_COLA: set[str] = set()
_SES = {"s": None, "error": False}


# ---------------------------------------------------------------- modelo
def _descargar_modelo() -> bool:
    if os.path.exists(_MODELO):
        return True
    try:
        os.makedirs(os.path.dirname(_MODELO), exist_ok=True)
        r = requests.get(_MODELO_URL, headers=_HDRS, timeout=60)
        r.raise_for_status()
        if hashlib.sha256(r.content).hexdigest() != _MODELO_SHA256:   # nunca se carga un archivo distinto al revisado
            return False
        with open(_MODELO + ".tmp", "wb") as f:
            f.write(r.content)
        os.replace(_MODELO + ".tmp", _MODELO)
        return True
    except Exception:  # noqa: BLE001
        return False


def _sesion():
    if _SES["s"] is not None or _SES["error"]:
        return _SES["s"]
    try:
        import onnxruntime as ort
        if not _descargar_modelo():
            _SES["error"] = True
            return None
        so = ort.SessionOptions()
        so.intra_op_num_threads = 2
        _SES["s"] = ort.InferenceSession(_MODELO, so, providers=["CPUExecutionProvider"])
    except Exception:  # noqa: BLE001
        _SES["error"] = True
    return _SES["s"]


# ---------------------------------------------------------------- recorte
def _matte(img, ses):
    import numpy as np
    from PIL import Image
    w, h = img.size
    s = _LADO / min(w, h)
    W, H = max(32, int(round(w * s / 32)) * 32), max(32, int(round(h * s / 32)) * 32)
    chico = img.convert("RGB").resize((W, H), Image.BILINEAR)
    x = (np.asarray(chico, dtype=np.float32) / 255.0 - 0.5) / 0.5
    alfa = ses.run(None, {ses.get_inputs()[0].name: x.transpose(2, 0, 1)[None]})[0][0, 0]
    return chico, np.clip(alfa, 0, 1)


def recortar_busto(chico, alfa):
    """Del retrato sin fondo deja cabeza y hombros (como las fotos de las alineaciones de TV), con corte recto abajo."""
    import numpy as np
    from PIL import Image
    H, W = alfa.shape
    m = alfa > 0.5
    filas = np.where(m.sum(1) > W * 0.02)[0]
    if not len(filas):
        return None
    top = int(filas[0])

    def ancho(r):
        xs = np.where(m[r])[0]
        return int(xs[-1] - xs[0] + 1) if len(xs) else 0

    frente = [ancho(r) for r in range(top + int(H * 0.03), min(H, top + int(H * 0.09)))]
    wh = float(np.median(frente)) if frente else W * 0.2   # ancho de la cabeza a la altura de la frente
    if wh < 8:
        return None
    corte = min(H, int(top + 2.15 * wh))                    # coronilla → inicio del pecho
    xs = np.where(m[top:top + int(0.9 * wh)].any(0))[0]
    cx = (xs[0] + xs[-1]) / 2 if len(xs) else W / 2
    x0, x1 = int(max(0, cx - 1.3 * wh)), int(min(W, cx + 1.3 * wh))
    rgba = np.dstack([np.asarray(chico), (alfa * 255).astype(np.uint8)])[max(0, top - 2):corte, x0:x1].copy()
    n = rgba.shape[0]
    f = max(1, int(n * 0.04))                               # apenas suaviza el borde del corte
    rgba[n - f:, :, 3] = (rgba[n - f:, :, 3] * np.linspace(1, 0.15, f)[:, None]).astype(np.uint8)
    out = Image.fromarray(rgba, "RGBA")
    out.thumbnail((128, 128))
    return out


def _ruta(url: str) -> str:
    # «v2»: cabeza y hombros (la versión anterior guardaba solo la cabeza)
    return os.path.join(_DIR_RECORTES, hashlib.sha1(("v2|" + url).encode("utf-8")).hexdigest() + ".png")


def _procesar(url: str) -> None:
    try:
        ses = _sesion()
        if ses is None:
            return
        from PIL import Image
        fuente = url.replace("/250px-", "/330px-")   # algo más de detalle (330 es un tamaño de miniatura permitido)
        r = requests.get(fuente, headers=_HDRS, timeout=12)
        if r.status_code != 200 and fuente != url:
            r = requests.get(url, headers=_HDRS, timeout=12)
        r.raise_for_status()
        img = Image.open(io.BytesIO(r.content))
        cab = recortar_busto(*_matte(img, ses))
        os.makedirs(_DIR_RECORTES, exist_ok=True)
        if cab is None:
            open(_ruta(url) + ".sin", "w").close()   # no se reintenta en cada ejecución
            return
        cab.save(_ruta(url) + ".tmp", "PNG", optimize=True)
        os.replace(_ruta(url) + ".tmp", _ruta(url))
    except Exception:  # noqa: BLE001
        pass
    finally:
        with _LOCK:
            _EN_COLA.discard(url)


def cabezas(urls: list[str]) -> tuple[dict[str, str], int]:
    """({url: data-URI PNG} de las listas, cuántas siguen en proceso). Encola las que faltan; nunca bloquea."""
    listas, pendientes = {}, 0
    for u in dict.fromkeys(x for x in urls if x):
        ruta = _ruta(u)
        if os.path.exists(ruta):
            try:
                with open(ruta, "rb") as f:
                    listas[u] = "data:image/png;base64," + base64.b64encode(f.read()).decode("ascii")
                continue
            except OSError:
                pass
        if os.path.exists(ruta + ".sin") or _SES["error"]:
            continue
        pendientes += 1
        with _LOCK:
            if u not in _EN_COLA:
                _EN_COLA.add(u)
                _POOL.submit(_procesar, u)
    return listas, pendientes
