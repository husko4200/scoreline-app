import numpy as np
from PIL import Image

import recorte


def _silueta(H, W, escala, cx, top):
    """Cabeza (elipse) + cuello + hombros, con la cabeza de 68·escala px de ancho y la coronilla en `top`."""
    yy, xx = np.mgrid[:H, :W]
    rx, ry = 34 * escala, 46 * escala
    cy = top + ry
    cabeza = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1
    cuello = (abs(xx - cx) <= 15 * escala) & (yy >= cy + 0.8 * ry) & (yy <= cy + 1.35 * ry)
    torso = (abs(xx - cx) <= 95 * escala) & (yy >= cy + 1.35 * ry)
    return (cabeza | cuello | torso).astype(np.float32)


def _ancho_cabeza(img):
    a = np.asarray(img)[:, :, 3] > 128
    fila = a[int(img.size[1] * 0.3)]   # a la altura de la cara en el encuadre fijo
    xs = np.where(fila)[0]
    return xs[-1] - xs[0] + 1


def test_misma_cabeza_mismo_tamano_en_primer_plano_y_cuerpo_entero():
    cerca = recorte.recortar_busto(Image.new("RGB", (300, 400), (200, 160, 130)), _silueta(400, 300, 1.6, 150, 20))
    lejos = recorte.recortar_busto(Image.new("RGB", (500, 800), (200, 160, 130)), _silueta(800, 500, 0.45, 220, 60))
    assert cerca.size == lejos.size == (128, 128)
    assert abs(_ancho_cabeza(cerca) - _ancho_cabeza(lejos)) <= 4          # la cara mide lo mismo en ambos
    assert abs(_ancho_cabeza(cerca) - 0.40 * 128) <= 6                     # ~40 % del ancho del cuadro


def test_cabeza_cortada_arriba_no_se_estira():
    out = recorte.recortar_busto(Image.new("RGB", (300, 300)), _silueta(300, 300, 1.5, 150, -20))
    assert out is not None and out.size == (128, 128)
    assert np.asarray(out)[0, :, 3].max() == 0          # arriba queda un margen transparente, no se estira la foto


def test_sin_silueta_no_devuelve_nada():
    assert recorte.recortar_busto(Image.new("RGB", (64, 64)), np.zeros((64, 64), np.float32)) is None


def test_alfa_propio_detecta_png_sin_fondo():
    png = Image.new("RGBA", (40, 40), (0, 0, 0, 0))
    png.paste(Image.new("RGBA", (10, 10), (255, 0, 0, 255)), (15, 15))
    assert recorte._alfa_propio(png) is not None
    assert recorte._alfa_propio(Image.new("RGB", (40, 40))) is None
