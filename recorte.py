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
_FALLOS: dict[str, int] = {}     # descargas/recortes fallidos por URL (en memoria: tras un reinicio se reintenta)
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
    """Máscara del jugador (0..1) al tamaño ORIGINAL de la foto: el modelo corre a baja resolución y se amplía."""
    import numpy as np
    from PIL import Image
    w, h = img.size
    s = _LADO / min(w, h)
    W, H = max(32, int(round(w * s / 32)) * 32), max(32, int(round(h * s / 32)) * 32)
    x = (np.asarray(img.convert("RGB").resize((W, H), Image.BILINEAR), dtype=np.float32) / 255.0 - 0.5) / 0.5
    alfa = np.clip(ses.run(None, {ses.get_inputs()[0].name: x.transpose(2, 0, 1)[None]})[0][0, 0], 0, 1)
    grande = Image.fromarray((alfa * 255).astype(np.uint8)).resize((w, h), Image.BILINEAR)
    return img.convert("RGB"), np.asarray(grande, dtype=np.float32) / 255.0


def medir_cabeza(m):
    """(coronilla, centro x, ancho de la cabeza) en píxeles a partir de la máscara del jugador.

    Se mide en píxeles reales (no en % de la foto), así sirve igual para un primer plano que para una foto de cuerpo
    entero: la cabeza mide ~1,35 veces su ancho y el ancho se toma en la zona de la cara (sin coronilla ni cuello)."""
    import numpy as np
    H, W = m.shape
    filas = np.where(m.sum(1) > max(2, W * 0.01))[0]
    if not len(filas):
        return None
    top = int(filas[0])
    hay = m.any(1)
    izq = np.where(hay, m.argmax(1), -1)
    der = np.where(hay, W - 1 - m[:, ::-1].argmax(1), -1)
    anchos = np.where(hay, der - izq + 1, 0)
    wh = float(np.median(anchos[top:top + max(3, H // 40)]) or 4) * 2   # semilla: lo ancho de la coronilla
    for _ in range(4):
        alto = 1.35 * wh
        zona = anchos[int(top + 0.3 * alto):max(int(top + 0.3 * alto) + 1, int(top + 0.75 * alto))]
        zona = zona[zona > 0]
        if not len(zona):
            break
        wh = float(np.median(zona))
    r0, r1 = int(top + 0.4 * wh), min(H, int(top + wh))
    centros = [(izq[r] + der[r]) / 2 for r in range(r0, r1) if izq[r] >= 0]
    cx = float(np.median(centros)) if centros else W / 2
    return top, cx, wh


def recortar_busto(img, alfa, lado: int = 128, frac: float = 0.40, margen: float = 0.07):
    """Busto con ENCUADRE FIJO: la cabeza ocupa `frac` del ancho y la coronilla queda a `margen` del borde superior.
    Así todas las caras salen del mismo tamaño, venga la foto de un primer plano o de cuerpo entero.
    Lo que la foto no alcanza a cubrir queda transparente (nunca se estira la imagen)."""
    import numpy as np
    from PIL import Image
    m = alfa > 0.5
    med = medir_cabeza(m)
    if med is None or med[2] < 6:
        return None
    top, cx, wh = med
    S = int(round(wh / frac))
    xi, yi = int(round(cx - S / 2)), int(round(top - margen * S))
    H, W = m.shape
    caja = (max(0, xi), max(0, yi), min(W, xi + S), min(H, yi + S))
    if caja[2] <= caja[0] or caja[3] <= caja[1]:
        return None
    rgba = np.dstack([np.asarray(img.convert("RGB")), (alfa * 255).astype(np.uint8)])
    lienzo = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    lienzo.paste(Image.fromarray(rgba, "RGBA").crop(caja), (caja[0] - xi, caja[1] - yi))
    out = np.asarray(lienzo.resize((lado, lado), Image.LANCZOS)).copy()
    f = max(1, int(lado * 0.05))                            # corte recto abajo, apenas suavizado
    out[lado - f:, :, 3] = (out[lado - f:, :, 3] * np.linspace(1, 0.1, f)[:, None]).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


def _ruta(url: str) -> str:
    # «v3»: encuadre fijo (todas las cabezas del mismo tamaño). v2 = busto sin normalizar, v1 = solo la cabeza.
    return os.path.join(_DIR_RECORTES, hashlib.sha1(("v3|" + url).encode("utf-8")).hexdigest() + ".png")


def _descargar(url: str):
    """La foto en la mejor resolución disponible (Wikipedia: miniatura de 500 px; si no existe, 330 o la original)."""
    from PIL import Image
    for fuente in dict.fromkeys([url.replace("/250px-", "/500px-"), url.replace("/250px-", "/330px-"), url]):
        r = requests.get(fuente, headers=_HDRS, timeout=12)
        if r.status_code == 200 and r.headers.get("content-type", "").startswith("image"):
            return Image.open(io.BytesIO(r.content))
    return None


def _alfa_propio(img):
    """Si la foto ya viene sin fondo (PNG de ESPN), su propia transparencia; si no, None."""
    import numpy as np
    if img.mode not in ("RGBA", "LA", "P"):
        return None
    a = np.asarray(img.convert("RGBA"))[:, :, 3]
    return a.astype(np.float32) / 255.0 if (a < 20).mean() > 0.1 else None


def _procesar(url: str) -> None:
    try:
        img = _descargar(url)
        if img is None:
            _FALLOS[url] = _FALLOS.get(url, 0) + 1
            return
        alfa = _alfa_propio(img)
        if alfa is not None:          # ya recortada: solo se encuadra igual que las demás
            base = img.convert("RGB")
        else:
            ses = _sesion()
            if ses is None:
                return
            base, alfa = _matte(img, ses)
        cab = recortar_busto(base, alfa)
        os.makedirs(_DIR_RECORTES, exist_ok=True)
        if cab is None:
            open(_ruta(url) + ".sin", "w").close()   # no se reintenta en cada ejecución
            return
        cab.save(_ruta(url) + ".tmp", "PNG", optimize=True)
        os.replace(_ruta(url) + ".tmp", _ruta(url))
    except Exception:  # noqa: BLE001
        _FALLOS[url] = _FALLOS.get(url, 0) + 1
    finally:
        with _LOCK:
            _EN_COLA.discard(url)


def cabezas(urls: list[str]) -> tuple[dict[str, str], int]:
    """({url: data-URI PNG} de las listas, cuántas siguen en proceso). Encola las que faltan; nunca bloquea.
    Sin licencia de fotos (fotos_espn.activas, apagado por defecto) no recorta nada: un busto sin fondo es una obra
    derivada de la foto (y una foto CC BY-SA de Commons obligaría a publicar el recorte con la misma licencia)."""
    import fotos_espn
    if not fotos_espn.activas():
        return {}, 0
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
        if os.path.exists(ruta + ".sin") or _FALLOS.get(u, 0) >= 2:
            continue   # sin silueta útil o falló dos veces: queda la silueta gris y la cancha deja de esperar
        if _SES["error"] and "espncdn.com" not in u:
            continue   # sin modelo solo se pueden encuadrar las fotos que ya vienen sin fondo (ESPN)
        pendientes += 1
        with _LOCK:
            if u not in _EN_COLA:
                _EN_COLA.add(u)
                _POOL.submit(_procesar, u)
    return listas, pendientes
