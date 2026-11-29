import numpy as np
from PIL import Image

import recorte


def test_recorta_busto_de_silueta_sintetica():
    H, W = 320, 256
    yy, xx = np.mgrid[:H, :W]
    cabeza = ((xx - 128) / 34) ** 2 + ((yy - 70) / 42) ** 2 <= 1          # cabeza: y de 28 a 112
    cuello = (abs(xx - 128) <= 16) & (yy >= 105) & (yy <= 135)
    torso = (abs(xx - 128) <= 90) & (yy >= 135)
    alfa = (cabeza | cuello | torso).astype(np.float32)
    chico = Image.new("RGB", (W, H), (200, 160, 130))
    out = recorte.recortar_busto(chico, alfa)
    assert out is not None and out.mode == "RGBA"
    a = np.asarray(out)[:, :, 3]
    assert 0.6 <= out.size[1] / out.size[0] <= 1.3                    # cabeza y hombros, no el torso entero
    assert out.size[0] <= 128 and out.size[1] <= 128                 # miniatura liviana


def test_sin_silueta_no_devuelve_nada():
    assert recorte.recortar_busto(Image.new("RGB", (64, 64)), np.zeros((64, 64), np.float32)) is None
