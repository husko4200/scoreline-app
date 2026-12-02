"""Estilo «Arena animada»: el video ocurre dentro de un pabellón de baloncesto con personajes.

En lugar de pasar tarjetas, todo pasa en un mismo mundo: un pabellón con público, luces, parqué en perspectiva y la
canasta, y jugadores-personaje con los colores de cada equipo. La cámara se mueve dentro de ese mundo y lo que dice la
voz ocurre en pantalla en el mismo instante: al nombrar a un jugador aparece su etiqueta con una línea hacia él, al decir
un número sube el contador, si «no juega» se cae, si se habla de una racha tira a canasta tantas veces como diga el dato,
y la jugada final se celebra con confeti.

Piezas visuales (diseño propio de ScoreLine):
  · subtítulos arriba, pequeños, palabra por palabra, con la palabra que suena enmarcada;
  · etiquetas azules (nombres), amarillas (datos), rojas (fecha y bajas) y verdes (aciertos);
  · contadores grandes que suben, halo de luz bajo el protagonista y panel de predicción.

Solo para formato vertical y con los dos equipos elegidos; si no, el video usa el estilo dinámico de siempre.
"""
from __future__ import annotations

import io
import math
import random
import re
import zlib
from collections import OrderedDict
from functools import lru_cache, wraps

from PIL import Image, ImageChops, ImageDraw, ImageFilter

import video_analisis as V

AMARILLO = (255, 210, 40)
NAVY = (26, 40, 118)
ROJO = (228, 40, 66)
VERDE = (34, 186, 98)
OSCURO = (12, 13, 22)
BLANCO = (255, 255, 255)
PIELES = ((236, 188, 146), (214, 160, 116), (186, 128, 86), (150, 98, 64), (112, 72, 46))
PELOS = ((30, 24, 20), (52, 36, 24), (20, 20, 24), (96, 64, 36))


def _cl(x):
    return max(0.0, min(1.0, x))


def _out(k):                       # frena al llegar
    k = _cl(k)
    return 1 - (1 - k) ** 3


def _suave(k):
    k = _cl(k)
    return k * k * (3 - 2 * k)


def _rebote(k):                    # se pasa un poco y vuelve (las etiquetas «saltan» al aparecer)
    k = _cl(k)
    c1 = 1.9
    return 1 + (c1 + 1) * (k - 1) ** 3 + c1 * (k - 1) ** 2


def _mezcla(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def _vivo(col):
    """Un color de camiseta que se vea sobre el parqué (los muy oscuros se aclaran un poco)."""
    col = tuple(int(x) for x in col[:3])
    return _mezcla(col, (255, 255, 255), 0.18) if sum(col) < 150 else col


# ----------------------------------------------------------------------------------------------------------------------
# El pabellón
# ----------------------------------------------------------------------------------------------------------------------
class Mundo:
    """Pabellón dibujado una vez, más grande que la pantalla: la cámara recorta y amplía la parte que mira.

    Coordenadas de la cancha en pies: `u` a lo ancho (0 = centro, ±25 = bandas) y `v` en profundidad (0 = línea de
    fondo bajo la canasta, 47 = medio campo, que queda al pie de la pantalla)."""

    Z0 = 60.0                      # distancia de la cámara a la línea de fondo (pies)
    ALTO_JUG = 6.6                 # altura de un jugador (pies)

    def __init__(self, W, H, ca, cb, sig_v="", sig_l="", seed=7):
        self.W, self.H = W, H
        self.WW, self.HH = int(W * 1.6), int(H * 1.25)
        self.ca, self.cb = _vivo(ca), _vivo(cb)
        self.hor = 0.27 * self.HH                       # punto de fuga
        self.y_fondo = 0.435 * self.HH                  # línea de fondo
        self.F = 1.08 * self.WW
        self.K = (self.y_fondo - self.hor) * self.Z0
        cancha = self._cancha()
        self.img = [self._canasta(self._con_publico(cancha, seed, var)) for var in (0, 1)]

    # perspectiva
    def piso(self, u, v):
        z = self.Z0 - v
        return self.WW / 2 + u * self.F / z, self.hor + self.K / z

    def pxpie(self, v):
        return self.F / (self.Z0 - v)

    def aro(self):
        """Centro del aro en el mundo (a 10 pies del suelo, sobre (0, 5.25))."""
        x, y = self.piso(0, 5.25)
        return x, y - 10 * self.pxpie(5.25)

    def vista(self, cx, cy, z, var=0):
        z = max(0.85, z)
        w, h = self.W / z, self.H / z
        x0 = min(max(cx - w / 2, 0), self.WW - w)
        y0 = min(max(cy - h / 2, 0), self.HH - h)
        im = self.img[var % 2].resize((self.W, self.H), Image.BILINEAR, box=(x0, y0, x0 + w, y0 + h))
        return im, (x0, y0, z)

    # dibujo
    def _cancha(self):
        WW, HH = self.WW, self.HH
        im = Image.new("RGB", (WW, HH), (10, 12, 26))
        d = ImageDraw.Draw(im)
        yf = int(self.y_fondo)
        # parqué: tablones que fugan hacia el centro, más oscuros al fondo
        madera = [(218, 170, 116), (212, 164, 110), (222, 174, 120), (208, 160, 106)]
        n = 46
        for i in range(-n, n):
            u0, u1 = i * 1.9, (i + 1) * 1.9
            pts = [self.piso(u0, 0), self.piso(u1, 0), self.piso(u1, 46.5), self.piso(u0, 46.5)]
            d.polygon(pts, fill=madera[i % 4])
        sombra = Image.linear_gradient("L").resize((WW, HH - yf)).point(lambda v: int(140 * (1 - v / 255) ** 1.6))
        im.paste(Image.new("RGB", (WW, HH - yf), (60, 36, 20)), (0, yf), sombra.point(lambda v: int(v * 0.7)))
        brillo = Image.new("L", (WW, HH), 0)              # reflejo de las luces en el parqué
        ImageDraw.Draw(brillo).ellipse([WW * 0.28, yf + HH * 0.02, WW * 0.72, yf + HH * 0.22], fill=90)
        brillo = brillo.filter(ImageFilter.GaussianBlur(70))
        im.paste(Image.new("RGB", (WW, HH), (255, 236, 200)), (0, 0), brillo)
        # pintura de la zona con el color del local
        ov = Image.new("RGBA", (WW, HH), (0, 0, 0, 0))
        o = ImageDraw.Draw(ov)
        pintura = _mezcla(self.cb, (150, 100, 60), 0.25)
        o.polygon([self.piso(-8, 0), self.piso(8, 0), self.piso(8, 19), self.piso(-8, 19)], fill=pintura + (170,))
        o.ellipse([self.piso(-5, 33)[0], self.piso(0, 30)[1], self.piso(5, 33)[0], self.piso(0, 36)[1]], fill=self.ca + (60,))
        o.polygon([self.piso(-25, 0), self.piso(25, 0), self.piso(25, 0.9), self.piso(-25, 0.9)], fill=self.ca + (200,))
        im.paste(ov, (0, 0), ov)
        # líneas
        lw = 6
        blanco = (246, 244, 236)

        def linea(pts):
            d.line([self.piso(u, v) for u, v in pts], fill=blanco, width=lw, joint="curve")
        linea([(-25, 0), (25, 0)])
        linea([(-25, 0), (-25, 46.9)])
        linea([(25, 0), (25, 46.9)])
        linea([(-8, 0), (-8, 19), (8, 19), (8, 0)])
        linea([(6 * math.cos(a), 19 + 6 * math.sin(a)) for a in [i * math.pi / 40 for i in range(41)]])
        linea([(-22, 0), (-22, 14)])
        linea([(22, 0), (22, 14)])
        a0 = math.acos(22 / 23.75)
        linea([(23.75 * math.cos(a), 5.25 + 23.75 * math.sin(a)) for a in [a0 + (math.pi - 2 * a0) * i / 60 for i in range(61)]])
        linea([(4 * math.cos(a), 5.25 + 4 * math.sin(a)) for a in [i * math.pi / 24 for i in range(25)]])
        linea([(-25, 46.9), (25, 46.9)])
        return im

    def _canasta(self, im):
        """Poste, tablero, aro y red: van encima de la grada (se ven por delante del público)."""
        WW, HH = self.WW, self.HH
        d = ImageDraw.Draw(im)
        tx, ty = self.piso(0, 4.0)
        e4 = self.pxpie(4.0)
        d.rectangle([tx - 0.22 * e4, 0, tx + 0.22 * e4, ty - 13.2 * e4], fill=(40, 44, 58))      # cuelga del techo
        tab = Image.new("RGBA", (WW, HH), (0, 0, 0, 0))
        td = ImageDraw.Draw(tab)
        td.rectangle([tx - 3 * e4, ty - 13.4 * e4, tx + 3 * e4, ty - 9.6 * e4], fill=(230, 240, 255, 120), outline=(255, 255, 255, 255), width=5)
        td.rectangle([tx - 1 * e4, ty - 11.3 * e4, tx + 1 * e4, ty - 9.9 * e4], outline=(255, 255, 255, 255), width=4)
        im.paste(tab, (0, 0), tab)
        ax, ay = self.aro()
        e5 = self.pxpie(5.25)
        for i in range(9):                                 # red
            fx = -0.75 + 1.5 * i / 8
            d.line([(ax + fx * e5, ay), (ax + fx * 0.55 * e5, ay + 1.5 * e5)], fill=(250, 250, 250), width=3)
        for k in (0.5, 1.0):
            w_, yy = 0.75 - 0.2 * k, ay + 0.75 * k * e5
            d.line([(ax - w_ * e5, yy), (ax + w_ * e5, yy)], fill=(235, 235, 235), width=2)
        d.ellipse([ax - 0.78 * e5, ay - 0.16 * e5, ax + 0.78 * e5, ay + 0.16 * e5], outline=(242, 96, 30), width=7)
        return im

    def _con_publico(self, cancha, seed, var):
        WW, HH = self.WW, self.HH
        im = cancha.copy()
        top = Image.new("RGB", (WW, int(self.y_fondo)), (10, 12, 28))
        d = ImageDraw.Draw(top)
        y_valla = int(0.398 * HH)
        rnd = random.Random(seed)                         # misma gente en las dos variantes...
        rc = random.Random(seed * 31 + var)               # ...pero algunos cambian de color: el público «se mueve»
        paleta = [self.ca, self.cb, (200, 202, 214), (40, 44, 60), (62, 66, 86), (30, 32, 46), (96, 102, 130),
                  (150, 54, 62), (52, 56, 76), (24, 26, 38)]
        y = int(0.05 * HH)
        while y < y_valla - 6:
            p = (y - 0.05 * HH) / (y_valla - 0.05 * HH)
            s = 4 + 8 * p
            luz = 0.34 + 0.46 * p
            x = -rnd.uniform(0, s)
            while x < WW:
                col = rnd.choice(paleta)
                if rc.random() < 0.22:
                    col = rc.choice(paleta)
                col = tuple(int(cc * luz) for cc in col)
                d.rectangle([x, y, x + s * 0.92, y + s * 1.1], fill=col)
                x += s * 1.12 + rnd.uniform(-1, 1)
            y += int(s * 1.25)
        for yy, col in ((int(0.19 * HH), self.ca), (int(0.205 * HH), self.cb)):      # anillos LED de la grada
            d.rectangle([0, yy, WW, yy + 7], fill=col)
        luces = Image.new("RGB", (WW, int(self.y_fondo)), (0, 0, 0))
        dl = ImageDraw.Draw(luces)
        for i in range(9):                                # focos del techo
            lx = WW * (0.06 + 0.88 * i / 8)
            dl.ellipse([lx - 46, HH * 0.018, lx + 46, HH * 0.018 + 30], fill=(255, 250, 235))
        luces = luces.filter(ImageFilter.GaussianBlur(16))
        top = ImageChops.add(top, luces)
        # valla publicitaria con la marca
        vh = int(self.y_fondo) - y_valla
        valla = Image.new("RGB", (WW, vh), (0, 0, 0))
        grad = Image.linear_gradient("L").rotate(90, expand=True).resize((WW, vh))
        valla.paste(Image.new("RGB", (WW, vh), self.ca), (0, 0))
        valla.paste(Image.new("RGB", (WW, vh), (214, 40, 120)), (0, 0), grad.point(lambda v: int(255 * (1 - abs(v - 128) / 128))))
        valla.paste(Image.new("RGB", (WW, vh), self.cb), (0, 0), grad.point(lambda v: max(0, (v - 128) * 2)))
        dv = ImageDraw.Draw(valla)
        f = V._f(800, int(vh * 0.62))
        x = 20
        while x < WW:
            dv.text((x, vh * 0.16), "SCORELINE", font=f, fill=(255, 255, 255))
            x += f.getlength("SCORELINE") + vh * 1.6
        top = top.filter(ImageFilter.GaussianBlur(1.3))
        top.paste(valla, (0, y_valla))
        im.paste(top, (0, 0))
        return im


# ----------------------------------------------------------------------------------------------------------------------
# Personajes
# ----------------------------------------------------------------------------------------------------------------------
def _bytes(v):
    if isinstance(v, Image.Image):
        return v.width * v.height * len(v.getbands())
    if isinstance(v, tuple):
        return sum(_bytes(x) for x in v)
    return 0


_CACHES = []


def _cache_mb(mb):
    """Como lru_cache, pero con tope de memoria en vez de número de entradas: en los primeros planos un solo
    personaje pesa varios MB, y con tope por cantidad la caché llegaba a ~700 MB y tumbaba el servidor."""
    tope = mb * 2**20

    def deco(fn):
        datos, uso, cuenta = OrderedDict(), [0], [0, 0]

        @wraps(fn)
        def envuelta(*args):
            if args in datos:
                datos.move_to_end(args)
                cuenta[0] += 1
                return datos[args]
            cuenta[1] += 1
            v = fn(*args)
            datos[args] = v
            uso[0] += _bytes(v)
            while uso[0] > tope and len(datos) > 1:
                _, viejo = datos.popitem(last=False)
                uso[0] -= _bytes(viejo)
            return v

        def cache_clear():
            datos.clear()
            uso[0] = 0
        envuelta.cache_clear = cache_clear
        envuelta.cache_info = lambda: (cuenta[0], cuenta[1], round(uso[0] / 2**20))       # aciertos, fallos, MB
        _CACHES.append(envuelta)
        return envuelta
    return deco


def limpiar():
    """Suelta todo lo que se guardó para dibujar un video (se llama al terminar cada uno)."""
    for f in _CACHES:
        f.cache_clear()
    for f in (chip, _avatar, pastilla, panel, _subs_capa, _titulo_hook, _telefono, _dedo, _balon):
        f.cache_clear()


_PASO_ALTO = math.log(1.06)


def _altura_q(h):
    return int(round(math.log(max(20, h)) / _PASO_ALTO))


@_cache_mb(170)
def _sprite(aq, cam, short, piel, pelo, pose, fase, num):
    """Jugador-personaje dibujado de frente. Devuelve (imagen RGBA, x de los pies, y de los pies)."""
    alto = math.exp(aq * _PASO_ALTO)
    S = 2
    h = alto * S
    Wc, Hc = int(h * 0.98), int(h * 1.24)
    im = Image.new("RGBA", (Wc, Hc), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cx, pie = Wc / 2, Hc - h * 0.015
    top = pie - h

    def Y(f):
        return top + f * h
    ol = (16, 18, 30, 255)
    ow = max(2, int(h * 0.011))
    ang = fase * math.pi / 4
    # piernas
    lw, sep = h * 0.088, h * 0.058
    for lado in (-1, 1):
        sw = (h * 0.045 * math.sin(ang) * lado) if pose == "correr" else 0
        lx = cx + lado * sep + sw
        d.rounded_rectangle([lx - lw / 2, Y(0.65), lx + lw / 2, Y(0.93)], radius=lw * 0.4, fill=piel, outline=ol, width=ow)
        d.rectangle([lx - lw / 2 + ow, Y(0.83), lx + lw / 2 - ow, Y(0.905)], fill=(246, 246, 250))
        d.ellipse([lx - lw * 0.78, Y(0.9), lx + lw * 0.86, Y(0.997)], fill=(26, 28, 40), outline=ol, width=ow)
    # pantalón
    d.rounded_rectangle([cx - h * 0.19, Y(0.515), cx + h * 0.19, Y(0.715)], radius=h * 0.035, fill=short, outline=ol, width=ow)
    for lado in (-1, 1):
        d.rectangle([cx + lado * h * 0.172 - h * 0.012, Y(0.53), cx + lado * h * 0.172 + h * 0.012, Y(0.7)], fill=(245, 245, 245))
    # brazos (detrás del torso cuando están abajo)
    angulos = {"quieto": (11, 11), "festeja": (158 + 10 * math.sin(ang), 158 + 10 * math.cos(ang)), "tiro": (148, 172),
               "bota": (12, 28), "correr": (22 + 26 * math.sin(ang), 22 - 26 * math.sin(ang)), "caido": (14, 14)}
    a_izq, a_der = angulos.get(pose, (11, 11))
    brazos = []
    for lado, a in ((-1, a_izq), (1, a_der)):
        sx, sy = cx + lado * h * 0.188, Y(0.285)
        L = h * 0.3
        r = math.radians(a)
        ex, ey = sx + lado * math.sin(r) * L, sy + math.cos(r) * L
        brazos.append((sx, sy, ex, ey))
    aw = h * 0.074

    def brazo(sx, sy, ex, ey):
        d.line([(sx, sy), (ex, ey)], fill=ol, width=int(aw + 2 * ow))
        for px_, py_ in ((sx, sy), (ex, ey)):
            rr = aw / 2 + ow
            d.ellipse([px_ - rr, py_ - rr, px_ + rr, py_ + rr], fill=ol)
        d.line([(sx, sy), (ex, ey)], fill=piel, width=int(aw))
        for px_, py_ in ((sx, sy), (ex, ey)):
            rr = aw / 2
            d.ellipse([px_ - rr, py_ - rr, px_ + rr, py_ + rr], fill=piel)
    arriba = [b for b in brazos if b[3] < b[1] + h * 0.05]
    for b in brazos:
        if b not in arriba:
            brazo(*b)
    # torso (camiseta sin mangas)
    d.rounded_rectangle([cx - h * 0.172, Y(0.25), cx + h * 0.172, Y(0.565)], radius=h * 0.055, fill=cam, outline=ol, width=ow)
    claro = _mezcla(cam, (255, 255, 255), 0.22)
    d.rounded_rectangle([cx - h * 0.15, Y(0.27), cx - h * 0.085, Y(0.54)], radius=h * 0.03, fill=claro)
    d.polygon([(cx - h * 0.065, Y(0.25)), (cx + h * 0.065, Y(0.25)), (cx, Y(0.318))], fill=piel)
    d.line([(cx - h * 0.07, Y(0.252)), (cx, Y(0.325)), (cx + h * 0.07, Y(0.252))], fill=(250, 250, 250), width=max(2, int(h * 0.012)))
    if num:
        f = V._f(800, int(h * 0.12))
        tw = f.getlength(num)
        d.text((cx - tw / 2, Y(0.335)), num, font=f, fill=(250, 250, 250), stroke_width=max(1, int(h * 0.006)), stroke_fill=ol)
    for b in arriba:
        brazo(*b)
    # cabeza
    hr = h * 0.122
    hx, hy = cx, Y(0.135)
    d.ellipse([hx - hr * 0.42, Y(0.2), hx + hr * 0.42, Y(0.27)], fill=piel)                 # cuello
    d.ellipse([hx - hr, hy - hr, hx + hr, hy + hr], fill=piel, outline=ol, width=ow)
    d.pieslice([hx - hr, hy - hr, hx + hr, hy + hr * 0.9], 180, 360, fill=pelo)
    d.ellipse([hx - hr, hy - hr, hx + hr, hy + hr], outline=ol, width=ow)
    for lado in (-1, 1):
        ox = hx + lado * hr * 0.36
        d.ellipse([ox - hr * 0.1, hy + hr * 0.08, ox + hr * 0.1, hy + hr * 0.3], fill=(20, 20, 28))
    out = im.resize((Wc // S, Hc // S), Image.LANCZOS)
    return out, cx / S, pie / S


@_cache_mb(40)
def _sombra(w):
    w = max(8, int(w))
    m = Image.new("L", (w * 2, w), 0)
    ImageDraw.Draw(m).ellipse([w * 0.5, w * 0.36, w * 1.5, w * 0.64], fill=150)
    m = m.filter(ImageFilter.GaussianBlur(w * 0.08))
    out = Image.new("RGBA", m.size, (8, 6, 4, 0))
    out.putalpha(m)
    return out


@_cache_mb(60)
def _halo(w, col):
    """Aura de luz bajo y detrás del protagonista (lo señala sin taparlo)."""
    w = max(20, int(w))
    m = Image.new("L", (w * 2, w * 3), 0)
    dm = ImageDraw.Draw(m)
    dm.ellipse([w * 0.35, w * 2.35, w * 1.65, w * 2.95], fill=230)
    dm.ellipse([w * 0.55, w * 0.6, w * 1.45, w * 2.7], fill=110)
    m = m.filter(ImageFilter.GaussianBlur(w * 0.16))
    out = Image.new("RGBA", m.size, tuple(col) + (0,))
    out.putalpha(m)
    return out


def _quien(nombre, lado, i=0):
    """Rasgos estables de un personaje (piel, pelo, número) a partir de su nombre."""
    k = zlib.crc32(f"{nombre}|{lado}|{i}".encode())
    piel = PIELES[k % len(PIELES)] if not nombre else PIELES[1 + k % 3]
    return piel, PELOS[(k // 7) % len(PELOS)], ("" if nombre else str((k // 11) % 40 + 1))


class Actor:
    """Un jugador en la cancha: dónde está, de qué equipo es y qué hace."""

    def __init__(self, c, lado, u, v, nombre="", i=0):
        self.lado, self.u, self.v, self.nombre = lado, u, v, nombre
        col = c.mundo.ca if lado == "v" else c.mundo.cb
        self.cam = col
        self.short = _mezcla(col, (0, 0, 0), 0.22)
        self.piel, self.pelo, self.num = _quien(nombre, lado, i)
        self.fase0 = (zlib.crc32(f"{nombre}{i}{lado}".encode()) % 100) / 100

    def dibujar(self, c, im, tr, t, pose="quieto", dy=0.0, rot=0.0, halo=None, du=0.0, a=1.0):
        M = c.mundo
        x, y = M.piso(self.u + du, self.v)
        h_w = M.ALTO_JUG * M.pxpie(self.v)
        x0, y0, z = tr
        sx, sy, h = (x - x0) * z, (y - y0) * z, h_w * z
        if sx < -h or sx > c.W + h or h < 12:
            return None
        if halo:
            hl = _halo(int(h * 0.55), halo)
            im.paste(hl, (int(sx - hl.width / 2), int(sy - hl.height * 0.88)), hl)
        sm = _sombra(int(h * 0.55))
        im.paste(sm, (int(sx - sm.width / 2), int(sy - sm.height / 2)), sm)
        fase = int(((t * 2.2 + self.fase0) % 1.0) * 8)
        aq = _altura_q(h)
        spr, ax, ay = _sprite(aq, self.cam, self.short, self.piel, self.pelo, pose, fase if pose in ("festeja", "correr") else 0,
                              self.num)
        esc = h / math.exp(aq * _PASO_ALTO)
        if abs(esc - 1) > 0.01:
            spr = spr.resize((max(1, int(spr.width * esc)), max(1, int(spr.height * esc))), Image.BILINEAR)
            ax, ay = ax * esc, ay * esc
        bob = h * 0.012 * math.sin(t * 5.2 + self.fase0 * 6.28) if pose == "quieto" else 0
        py = sy - ay - dy * h + bob
        if rot:
            lienzo = Image.new("RGBA", (int(spr.height * 2.2), int(spr.height * 2.2)), (0, 0, 0, 0))
            cxl = lienzo.width / 2
            lienzo.paste(spr, (int(cxl - ax), int(cxl - ay)), spr)
            lienzo = lienzo.rotate(-rot, resample=Image.BICUBIC, center=(cxl, cxl))
            spr, ax, ay, py = lienzo, cxl, cxl, sy - cxl
        if a < 0.99:
            spr = spr.copy()
            spr.putalpha(spr.getchannel("A").point(lambda v: int(v * a)))
        im.paste(spr, (int(sx - ax), int(py)), spr)
        return sx, sy - h * (1 + dy), h          # posición de la cabeza (para las etiquetas)


# ----------------------------------------------------------------------------------------------------------------------
# Etiquetas, contadores y paneles
# ----------------------------------------------------------------------------------------------------------------------
@lru_cache(maxsize=300)
def chip(txt, fondo, color, px, borde=True):
    f = V._f(800, px)
    txt = str(txt).upper()
    pad_x, pad_y = int(px * 0.55), int(px * 0.28)
    w = int(f.getlength(txt) + 2 * pad_x)
    asc, desc = f.getmetrics()
    h = int(asc + desc * 0.4 + 2 * pad_y)
    im = Image.new("RGBA", (w + 8, h + 8), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([4, 6, w + 4, h + 6], radius=h // 4, fill=(0, 0, 0, 110))
    d.rounded_rectangle([2, 2, w + 2, h + 2], radius=h // 4, fill=tuple(fondo) + (255,),
                        outline=(255, 255, 255, 235) if borde else None, width=max(2, px // 14))
    d.text((2 + pad_x, 2 + pad_y - desc * 0.15), txt, font=f, fill=tuple(color) + (255,))
    return im


@lru_cache(maxsize=40)
def _avatar(foto, d):
    try:
        im = Image.open(io.BytesIO(foto)).convert("RGBA")
    except Exception:  # noqa: BLE001
        return None
    s = int(min(im.width * 0.74, im.height * 0.6))
    x0, y0 = (im.width - s) // 2, int(im.height * 0.04)
    im = im.crop((x0, y0, x0 + s, y0 + s)).resize((d, d), Image.LANCZOS)
    m = Image.new("L", (d, d), 0)
    ImageDraw.Draw(m).ellipse([0, 0, d - 1, d - 1], fill=255)
    out = Image.new("RGBA", (d + 8, d + 8), (0, 0, 0, 0))
    ImageDraw.Draw(out).ellipse([0, 0, d + 7, d + 7], fill=(255, 255, 255, 255))
    out.paste(im, (4, 4), m)
    return out


def chip_nombre(nombre, px, foto=None):
    """Etiqueta azul con el nombre; si hay foto, la cara en un círculo a la izquierda."""
    base = chip(nombre, NAVY, BLANCO, px)
    av = _avatar(foto, int(base.height * 1.35)) if foto else None
    if not av:
        return base
    out = Image.new("RGBA", (av.width + base.width - int(av.width * 0.3), max(av.height, base.height)), (0, 0, 0, 0))
    out.paste(base, (int(av.width * 0.7), (out.height - base.height) // 2), base)
    out.paste(av, (0, (out.height - av.height) // 2), av)
    return out


@lru_cache(maxsize=200)
def pastilla(num, l1, l2, px, acento=AMARILLO):
    """Contador: número grande + dos renglones cortos («27 | PUNTOS POR / PARTIDO»)."""
    fn, fl = V._f(800, int(px * 1.9)), V._f(800, int(px * 0.56))
    wn = fn.getlength(num)
    wl = max(fl.getlength(l1.upper()), fl.getlength(l2.upper()) if l2 else 0)
    pad = int(px * 0.45)
    w = int(pad * 2.6 + wn + wl)
    h = int(px * 2.35)
    im = Image.new("RGBA", (w + 10, h + 10), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([5, 8, w + 5, h + 8], radius=h // 4, fill=(0, 0, 0, 120))
    d.rounded_rectangle([3, 3, w + 3, h + 3], radius=h // 4, fill=OSCURO + (240,), outline=tuple(acento) + (255,), width=max(3, px // 10))
    asc, desc = fn.getmetrics()
    d.text((3 + pad, 3 + (h - asc - desc * 0.4) / 2 - desc * 0.1), num, font=fn, fill=tuple(acento) + (255,))
    xl = 3 + pad * 1.6 + wn
    if l2:
        d.text((xl, 3 + h * 0.2), l1.upper(), font=fl, fill=(255, 255, 255, 255))
        d.text((xl, 3 + h * 0.5), l2.upper(), font=fl, fill=(255, 255, 255, 255))
    else:
        d.text((xl, 3 + h * 0.34), l1.upper(), font=fl, fill=(255, 255, 255, 255))
    return im


@lru_cache(maxsize=60)
def panel(titulo, sub, ancho, px):
    """Panel azul de la predicción: título grande blanco y debajo una línea amarilla."""
    ft, fs = V._f(800, px), V._f(800, int(px * 0.5))
    lineas = V._wrap(titulo.upper(), 800, px, ancho - px, 2)
    h = int(px * 1.25 * len(lineas) + (px * 0.85 if sub else 0) + px * 0.7)
    im = Image.new("RGBA", (ancho + 12, h + 12), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([6, 10, ancho + 6, h + 10], radius=px // 3, fill=(0, 0, 0, 120))
    d.rounded_rectangle([3, 3, ancho + 3, h + 3], radius=px // 3, fill=(36, 50, 150, 245), outline=(255, 255, 255, 255), width=5)
    y = 3 + px * 0.3
    for ln in lineas:
        d.text((3 + (ancho - ft.getlength(ln)) / 2, y), ln, font=ft, fill=(255, 255, 255, 255))
        y += px * 1.25
    if sub:
        s = sub.upper()
        while fs.getlength(s) > ancho - 30 and len(s) > 4:
            s = s[:-2].rstrip() + "…" if not s.endswith("…") else s[:-2] + "…"
        d.text((3 + (ancho - fs.getlength(s)) / 2, y - px * 0.05), s, font=fs, fill=AMARILLO + (255,))
    return im


def pop(im, capa, x, y, t, t0, h="m", v="m", d=0.24):
    """Pega una pieza que «salta» al aparecer en t0 (escala con rebote)."""
    if capa is None or t < t0:
        return 0.0
    k = (t - t0) / d
    s = _rebote(k) if k < 1 else 1.0
    c_ = capa if abs(s - 1) < 0.02 else capa.resize((max(1, int(capa.width * s)), max(1, int(capa.height * s))), Image.BILINEAR)
    V._pega(im, c_, x, y, min(1.0, k * 3), h, v)
    return min(1.0, k)


def guia(im, x0, y0, x1, y1, a=1.0):
    """Línea de la etiqueta a la cabeza del jugador, con un codo."""
    if a <= 0.05:
        return
    d = ImageDraw.Draw(im)
    col = (255, 255, 255)
    ym = y0 + (y1 - y0) * 0.45
    d.line([(x0, y0), (x0, ym), (x1, y1)], fill=col, width=4, joint="curve")
    d.ellipse([x1 - 7, y1 - 7, x1 + 7, y1 + 7], fill=col)


@lru_cache(maxsize=24)
def _balon(dd):
    import video_pro as VP
    return VP._balon(max(6, int(dd)))


def balon(im, x, y, dd):
    b = _balon(int(dd))
    im.paste(b, (int(x - b.width / 2), int(y - b.height / 2)), b)


@lru_cache(maxsize=400)
def _subs_capa(palabras, activo, px, maxw):
    """Subtítulo de arriba: frase corta en minúsculas, palabra por palabra, con la que suena dentro de un marco blanco."""
    f = V._f(600, px)
    esp = f.getlength(" ")
    lineas, act, w = [], [], 0.0
    for i, p in enumerate(palabras):
        wp = f.getlength(p)
        if act and w + esp + wp > maxw:
            lineas.append(act)
            act, w = [], 0.0
        act.append((i, p))
        w += (esp if len(act) > 1 else 0) + wp
    if act:
        lineas.append(act)
    lh = int(px * 1.42)
    im = Image.new("RGBA", (int(maxw + px), lh * len(lineas) + px // 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for li, ln in enumerate(lineas):
        ancho = sum(f.getlength(p) for _, p in ln) + esp * (len(ln) - 1)
        x = (im.width - ancho) / 2
        y = li * lh + px * 0.2
        for i, p in ln:
            wp = f.getlength(p)
            if i <= activo:
                d.text((x + 2, y + 4), p, font=f, fill=(0, 0, 0, 150))
                d.text((x, y), p, font=f, fill=(255, 255, 255, 255), stroke_width=max(2, px // 11), stroke_fill=(8, 10, 24, 255))
                if i == activo:
                    d.rectangle([x - px * 0.18, y - px * 0.02, x + wp + px * 0.18, y + px * 1.22], outline=(255, 255, 255, 255),
                                width=max(3, px // 12))
            x += wp + esp
    return im


# ----------------------------------------------------------------------------------------------------------------------
# Tiempos: lo que pasa en pantalla cae justo cuando la voz lo dice
# ----------------------------------------------------------------------------------------------------------------------
def _palabras_t(e):
    out = []
    for a, b, pal, ts in getattr(e, "chunks", []) or []:
        if ts:
            out += list(zip(pal, ts))
    return out


def dicho(e, patrones, defecto):
    """Instante (dentro de la escena) en que la voz dice la primera palabra que coincide; si no, `defecto`."""
    for w, ti in _palabras_t(e):
        if any(re.search(p, str(w), re.I) for p in patrones):
            return ti
    return defecto


def _apodo(nombre):
    n = str(nombre or "")
    return "Trail Blazers" if n.endswith("Trail Blazers") else (n.split()[-1] if n else "")


def _ape(nombre):
    p = [x for x in str(nombre or "").split() if x.rstrip(".").lower() not in ("jr", "sr", "ii", "iii")]
    return p[-1] if p else ""


def _re_nombre(n):
    import unicodedata
    base = unicodedata.normalize("NFKD", n).encode("ascii", "ignore").decode()
    return rf"^({re.escape(n)}|{re.escape(base)}|{re.escape(base[:5])}\w*)$" if base else rf"^{re.escape(n)}$"


def _numeros(e):
    return [(w, ti) for w, ti in _palabras_t(e) if re.fullmatch(r"[-+]?\d+(?:[.,]\d+)?%?", str(w))]


def preparar(c, esc):
    """Después de fijar los tiempos de la voz: calcula cuándo ocurre cada cosa en cada escena y le pone su sonido."""
    for e in esc:
        D = e.dur
        ev = {}
        n = e.nombre
        if n == "hook":
            ev["golpe"] = 0.34
            e.sfx = [(0.0, "whoosh"), (0.3, "drop"), (0.34, "hit"), (0.36, "crowd"), (0.62, "pop"), (0.74, "pop")]
            e.shakes = [0.34]
        elif n == "baja":
            j = e.data["j"]
            ev["nombre"] = dicho(e, [_re_nombre(_ape(j["nombre"]))], 0.35)
            ev["cae"] = max(ev["nombre"] + 0.35, dicho(e, [r"^juega", r"^duda", r"^baja"], D * 0.42))
            nums = _numeros(e)
            ev["num"] = nums[0][1] if nums else ev["cae"] + 0.45
            e.sfx = [(0, "whoosh"), (ev["nombre"], "pop"), (ev["cae"], "drop"), (ev["cae"] + 0.18, "stamp"),
                     (ev["cae"] + 0.2, "alarm"), (ev["num"], "hit")] + [(ev["num"] + 0.05 + 0.06 * i, "tick") for i in range(8)]
            e.shakes = [ev["cae"] + 0.18]
        elif n == "duelo":
            a, b = e.data["a"], e.data["b"]
            ev["a"] = dicho(e, [_re_nombre(_ape(a["nombre"]))], 0.45)
            ev["b"] = max(ev["a"] + 0.3, dicho(e, [_re_nombre(_ape(b["nombre"]))], D * 0.55))
            nums = _numeros(e)
            ev["na"] = nums[0][1] if nums else ev["a"] + 0.35
            ev["nb"] = nums[1][1] if len(nums) > 1 else ev["b"] + 0.35
            e.sfx = [(0, "whoosh"), (ev["a"], "swish"), (ev["na"], "pop"), (ev["b"], "swish"), (ev["nb"], "pop"),
                     (ev["b"] + 0.1, "hit")]
            e.shakes = [ev["b"] + 0.1]
        elif n == "clave":
            dato = _dato(e)
            nums = _numeros(e)
            ev["titulo"] = 0.12
            ev["dato"] = nums[0][1] if nums else D * 0.35
            if dato:
                x, y_, _ = dato
                tiros = _tiros(x, y_)
                t0 = max(0.25, ev["dato"] - 0.5)
                paso = min(0.26, max(0.12, (D - t0 - 1.0) / max(1, len(tiros))))
                ev["tiros"] = [(t0 + i * paso, ok) for i, ok in enumerate(tiros)]
                e.sfx = [(0, "whoosh"), (0.12, "pop")] + [(ts + 0.5, "swish" if ok else "tick") for ts, ok in ev["tiros"]]
            else:
                e.sfx = [(0, "whoosh"), (0.12, "pop"), (ev["dato"], "hit")]
                e.shakes = [ev["dato"]]
        elif n == "fav":
            fav = c.proy["fav"] if c.proy else "l"
            nom = c.nl if fav == "l" else c.nv
            ev["fav"] = dicho(e, [_re_nombre(nom)], D * 0.5) if nom else D * 0.5
            e.sfx = [(0, "whoosh"), (ev["fav"], "hit"), (ev["fav"] + 0.02, "crowd"), (ev["fav"] + 0.3, "pop")]
            e.shakes = [ev["fav"]]
        elif n == "marc":
            nums = _numeros(e)
            ev["n1"] = nums[0][1] if nums else 0.5
            ev["n2"] = nums[1][1] if len(nums) > 1 else ev["n1"] + 0.6
            e.sfx = [(0, "whoosh")] + [(ev["n1"] + 0.05 * i, "tick") for i in range(10)] + [(ev["n1"] + 0.55, "hit"),
                                                                                            (ev["n2"] + 0.55, "hit")]
            e.shakes = [ev["n1"] + 0.55]
        elif n == "jug":
            nums = _numeros(e)
            ev["nombre"] = 0.3
            ev["num"] = nums[0][1] if nums else D * 0.5
            e.sfx = [(0, "whoosh"), (0.3, "pop"), (ev["num"], "hit")]
        elif n == "picks":
            k = len(c.picks)
            inicio = dicho(e, [r"^jugada"], 0.3)
            nums = _numeros(e)
            ts = [ti for _, ti in nums][:k]
            ev["picks"] = [max(inicio + 0.25 * (i + 1), ts[i] - 0.25 if i < len(ts) else inicio + 0.5 * (i + 1)) for i in range(k)]
            ev["fiesta"] = (ev["picks"][-1] + 0.45) if ev["picks"] else D * 0.5
            ev["cuota"] = dicho(e, [r"^cuota"], ev["fiesta"]) if c.cuota_total else None
            e.sfx = [(0, "whoosh"), (inicio, "pop")] + [(x, "hit") for x in ev["picks"]] + [(ev["fiesta"], "crowd"), (ev["fiesta"], "ding")]
            e.shakes = list(ev["picks"])
        elif n == "cta":
            ev["toque"] = min(D - 0.6, max(0.8, D * 0.45))
            e.sfx = [(0, "whoosh"), (0.2, "pop"), (ev["toque"], "pop"), (ev["toque"] + 0.05, "ding")]
        e.ev = ev
        import video_pro as VP                   # cómo se escribe cada palabra (los subtítulos llegan en mayúsculas)
        e.caso = {}
        for _, _, w in getattr(e, "palabras_voz", None) or []:
            nucleo = re.sub(r"^\W+|\W+$", "", str(w))
            nucleo = VP._DE_VUELTA.get(nucleo.lower(), nucleo)
            if nucleo:
                e.caso.setdefault(nucleo.upper(), nucleo)
        for k in ("SCORELINE",):
            e.caso[k] = "ScoreLine"


def _mostrar(p, caso):
    pre, nucleo, post = re.match(r"^(\W*)(.*?)(\W*)$", str(p)).groups()
    disp = caso.get(nucleo.upper()) or (nucleo if re.search(r"\d", nucleo) else nucleo.lower())
    return pre + disp + post


def _dato(e):
    import video_pro as VP
    try:
        return VP.dato_clave((e.data or {}).get("detalle", ""))
    except Exception:  # noqa: BLE001
        return None


def _tiros(x, y_):
    """Aciertos y fallos repartidos: 7 de 10 → ✓✓✗✓✓✗✓✓✗✓ (como mucho 10 tiros)."""
    n = max(1, min(10, int(y_)))
    k = max(0, min(n, int(round(x * n / max(1, y_)))))
    return [int((i + 1) * k / n) > int(i * k / n) for i in range(n)]


# ----------------------------------------------------------------------------------------------------------------------
# Escenas: cada una tiene su cámara y lo que pasa en ella
# ----------------------------------------------------------------------------------------------------------------------
def _cam(c, cx_u, cv, z, alto=0.55):
    """Cámara mirando al punto de la cancha (u, v), con el encuadre a `alto` de la altura de un jugador."""
    M = c.mundo
    x, y = M.piso(cx_u, cv)
    return x, y - M.ALTO_JUG * M.pxpie(cv) * alto, z


def _mover(a, b, k):
    k = _suave(k)
    return tuple(a[i] + (b[i] - a[i]) * k for i in range(3))


def _equipo_de_texto(c, texto):
    n = V._norm(texto)
    for lado, nom in (("l", c.nl), ("v", c.nv)):
        if nom and V._norm(nom) in n:
            return lado
    for lado, e in (("l", c.loc), ("v", c.vis)):
        ciudad = V._norm(" ".join(str((e or {}).get("nombre", "")).split()[:-1]))
        if ciudad and ciudad in n:
            return lado
    return None


def _foto(j):
    f = j.get("foto")
    return f if isinstance(f, (bytes, bytearray)) else None


def cam_hook(c, e, t):
    ini = _cam(c, 0, 34, 1.75, 0.9)                 # arranca encima de los jugadores y se abre de golpe
    fin = _cam(c, 0, 27, 1.18, 0.55)
    return _mover(ini, fin, t / 0.34)


def dib_hook(c, e, t, im, tr):
    W, H = c.W, c.H
    actores = getattr(e, "_actores", None)
    if actores is None:
        actores = [Actor(c, lado, sg * 2.4, v, "", i) for i, v in enumerate((36, 31.5, 27, 22.5, 18)) for lado, sg in (("v", -1), ("l", 1))]
        e._actores = actores
    for a in sorted(actores, key=lambda a: a.v):
        a.dibujar(c, im, tr, t, "festeja" if t > e.ev.get("golpe", 0.34) + 0.1 and a.v > 28 else "quieto",
                  dy=0.05 * abs(math.sin(t * 7 + a.fase0 * 6)) if t > 0.45 and a.v > 30 else 0)
    g0 = e.ev.get("golpe", 0.34)
    if g0 <= t < g0 + 0.09:                            # destello breve y suave (fuerte deja el cuadro lavado)
        a = int(42 * (1 - (t - g0) / 0.09))
        im.paste(Image.new("RGB", (W, H), (255, 255, 255)), (0, 0), Image.new("L", (W, H), a))
    # titular grande: el gancho palabra por palabra al ritmo de la voz
    palabras = (c.gancho or f"{c.nv} contra {c.nl}").split()
    ts = [ti for _, ti in _palabras_t(e)]
    if len(ts) < len(palabras):
        ts = [g0 + 0.02 + 0.12 * i for i in range(len(palabras))]
    vis = [p for p, ti in zip(palabras, ts) if t >= ti - 0.05]
    if vis:
        capa = _titulo_hook(tuple(vis), tuple(palabras), int(W * 0.1), int(W * 0.88), c.mundo.ca, c.mundo.cb)
        V._pega(im, capa, W / 2, H * 0.16, 1, "m", "t")
    fecha = ("NBA · " + (c.detalle.upper() if c.detalle else "ESTA NOCHE"))
    pop(im, chip(fecha, ROJO, BLANCO, int(W * 0.036)), W / 2, H * 0.43, t, g0 + 0.15)
    for lado, x in (("v", W * 0.3), ("l", W * 0.7)):
        nom = c.nv if lado == "v" else c.nl
        pop(im, chip(nom, NAVY, BLANCO, int(W * 0.04)), x, H * 0.83, t, g0 + (0.3 if lado == "v" else 0.42))


@lru_cache(maxsize=40)
def _titulo_hook(vis, todas, px, ancho, ca, cb):
    """Gancho en letras enormes: se reserva el sitio de toda la frase y se van encendiendo las palabras dichas."""
    f = V._f(800, px)
    lineas, act = [], []
    for p in todas:
        if act and f.getlength(" ".join(act + [p]).upper()) > ancho:
            lineas.append(act)
            act = []
        act.append(p)
    if act:
        lineas.append(act)
    lh = int(px * 1.12)
    tr = max(6, px // 14)
    im = Image.new("RGBA", (ancho + 4 * tr, lh * len(lineas) + 4 * tr), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    k = 0
    for i, ln in enumerate(lineas):
        texto = " ".join(ln).upper()
        x = (im.width - f.getlength(texto)) / 2
        for p in ln:
            if k < len(vis):
                col = AMARILLO if (k == len(vis) - 1 and len(vis) < len(todas)) else (255, 255, 255)
                d.text((x, 2 * tr + i * lh), p.upper(), font=f, fill=col + (255,), stroke_width=tr,
                       stroke_fill=_mezcla(cb if i % 2 else ca, (0, 0, 0), 0.45) + (255,))
            x += f.getlength(p.upper() + " ")
            k += 1
    return im


def cam_baja(c, e, t):
    a = _cam(c, 0, 33, 1.9, 0.5)
    b = _cam(c, 0, 33, 1.7, 0.45)
    k = _mover(a, b, t / max(0.5, e.dur))
    cae = e.ev.get("cae", 9)
    if t > cae:                                   # al caer, la cámara baja con él
        k = _mover(k, _cam(c, -2.6, 33, 1.7, 0.32), (t - cae) / 0.5)
    return k


def dib_baja(c, e, t, im, tr):
    W, H = c.W, c.H
    j = e.data["j"]
    lado = j.get("lado") or "v"
    if not hasattr(e, "_actores"):
        e._actores = [Actor(c, lado, -5, 20, "", 1), Actor(c, lado, 5, 18, "", 2), Actor(c, lado, 0, 33, j["nombre"])]
    ev = e.ev
    for a in e._actores[:2]:
        a.dibujar(c, im, tr, t)
    yo = e._actores[2]
    cae = ev.get("cae", e.dur * 0.4)
    k = _out((t - cae) / 0.32) if t > cae else 0
    cab = yo.dibujar(c, im, tr, t, "caido" if k > 0 else "quieto", rot=-86 * k, halo=ROJO if t > cae else AMARILLO)
    if t > cae:
        tinte = 0.22 * max(0, 1 - (t - cae) / 0.6)
        if tinte > 0.01:
            im.paste(Image.new("RGB", (W, H), ROJO), (0, 0), Image.new("L", (W, H), int(255 * tinte)))
    if cab:
        hx, hy, h = cab
        ch = chip_nombre(_ape(j["nombre"]), int(W * 0.046), _foto(j))
        cy = H * 0.3
        k_n = pop(im, ch, W / 2, cy, t, ev.get("nombre", 0.3))
        if k_n and k == 0:
            guia(im, W / 2, cy + ch.height / 2, hx, hy - 10, k_n)
    fuera = j.get("fuera", True)
    pop(im, chip("FUERA" if fuera else "EN DUDA", ROJO if fuera else (226, 140, 20), BLANCO, int(W * 0.075)), W / 2, H * 0.43,
        t, cae + 0.16, d=0.2)
    if j.get("ppg"):
        pts = int(round(float(j["ppg"])))
        kn = _out((t - ev.get("num", cae + 0.4)) / 0.5)
        if t >= ev.get("num", cae + 0.4):
            pop(im, pastilla(f"-{max(1, int(pts * kn))}", "puntos por", "partido", int(W * 0.06), ROJO), W / 2, H * 0.74, t,
                ev.get("num", cae + 0.4))


def cam_duelo(c, e, t):
    a = _cam(c, 0, 32, 1.62, 0.6)
    b = _cam(c, 0, 32, 1.48, 0.58)
    return _mover(a, b, t / max(0.5, e.dur))


def dib_duelo(c, e, t, im, tr):
    W, H = c.W, c.H
    A, B = e.data["a"], e.data["b"]
    if not hasattr(e, "_actores"):
        e._actores = [Actor(c, A.get("lado", "v"), -3.4, 32, A["nombre"]), Actor(c, B.get("lado", "l"), 3.4, 32, B["nombre"])]
    ev = e.ev
    for k, (act, j, tn, tnum, x) in enumerate(((e._actores[0], A, ev.get("a", 0.4), ev.get("na", 0.8), W * 0.27),
                                              (e._actores[1], B, ev.get("b", 1.0), ev.get("nb", 1.4), W * 0.73))):
        prot = t >= tn
        cab = act.dibujar(c, im, tr, t, "bota" if prot else "quieto", halo=AMARILLO if prot else None)
        if prot:
            hx, hy, h = cab or (x, H * 0.5, 300)
            bote = abs(math.sin((t - tn) * 6.5))
            balon(im, hx + h * 0.24, hy + h * (0.62 + 0.3 * bote), h * 0.13)
            ch = chip_nombre(_ape(j["nombre"]), int(W * 0.04), _foto(j))
            yy = H * (0.27 if k == 0 else 0.33)
            kk = pop(im, ch, x, yy, t, tn)
            guia(im, x, yy + ch.height / 2, hx, hy - 8, kk)
        if j.get("ppg") and t >= tnum:
            p = float(j["ppg"])
            kn = _out((t - tnum) / 0.6)
            pop(im, pastilla(str(int(round(p * kn))), "puntos por", "partido", int(W * 0.042)), x, H * 0.75, t, tnum)
    if t >= ev.get("b", 1.0):
        pop(im, chip("VS", AMARILLO, OSCURO, int(W * 0.06)), W / 2, H * 0.55, t, ev.get("b", 1.0) + 0.08)


def cam_clave(c, e, t):
    if _dato(e):
        return _mover(_cam(c, 0, 22, 1.2, 1.3), _cam(c, 0, 24, 1.06, 1.12), t / 0.6)
    return _mover(_cam(c, 0, 33, 1.85, 0.5), _cam(c, 0, 33, 1.65, 0.5), t / max(0.5, e.dur))


def dib_clave(c, e, t, im, tr):
    W, H = c.W, c.H
    d = e.data or {}
    titulo, detalle = d.get("titulo", ""), d.get("detalle", "")
    lado = _equipo_de_texto(c, detalle) or ("l" if (d.get("idx", 1) % 2) else "v")
    dato = _dato(e)
    ev = e.ev
    if not hasattr(e, "_actores"):
        e._actores = [Actor(c, lado, 0, 33, "", 7)]
    yo = e._actores[0]
    if dato:
        tiros = ev.get("tiros", [])
        tirando = any(0 <= t - ts < 0.22 for ts, _ in tiros)
        cab = yo.dibujar(c, im, tr, t, "tiro" if tirando else "quieto", halo=AMARILLO)
        M = c.mundo
        ax, ay = M.aro()
        x0, y0, z = tr
        rx, ry = (ax - x0) * z, (ay - y0) * z
        hx, hy, h = cab or (W / 2, H * 0.55, 300)
        bx0, by0 = hx + h * 0.18, hy - h * 0.12
        aciertos, total_ok = 0, sum(1 for _, ok in tiros if ok)
        for ts, ok in tiros:
            k = (t - ts) / 0.5
            if k < 0:
                continue
            if k <= 1:
                tx = rx + (0 if ok else (W * 0.05 if (ts * 10) % 2 > 1 else -W * 0.05))
                x = bx0 + (tx - bx0) * k
                y = by0 + (ry - by0) * k - math.sin(k * math.pi) * H * 0.2
                balon(im, x, y, h * 0.12 * (1 - 0.35 * k))
            elif k < 1.6:
                kk = (k - 1) / 0.6
                if ok:
                    balon(im, rx, ry + kk * H * 0.05, h * 0.078)
                pop(im, chip("✓" if ok else "✗", VERDE if ok else ROJO, BLANCO, int(W * 0.035)), rx + (W * 0.09 if ok else -W * 0.09),
                    ry - H * 0.04, t, ts + 0.5, d=0.15)
            aciertos += 1 if (ok and k >= 1) else 0
        x_, y_, suf = dato
        mostrado = round(aciertos * x_ / total_ok) if total_ok else 0      # el contador sube con cada canasta
        txt = f"{mostrado}{suf}"                                           # «7/10», «8-2», «62%»
        l1, l2 = (titulo[:20], "") if suf == "%" else (titulo[:20], "últimos")
        if tiros and t >= tiros[0][0]:
            pop(im, pastilla(txt, l1, l2, int(W * 0.058)), W / 2, H * 0.355, t, tiros[0][0])
    else:
        cab = yo.dibujar(c, im, tr, t, "quieto", halo=AMARILLO)
    pop(im, chip(titulo, NAVY, BLANCO, int(W * 0.058)), W / 2, H * 0.25, t, ev.get("titulo", 0.12))
    if not dato:
        txt = re.sub(r"\s+", " ", detalle).strip().rstrip(".")
        lineas = V._wrap(txt.upper(), 800, int(W * 0.052), int(W * 0.84), 3)
        y = H * 0.68
        for i, ln in enumerate(lineas):
            pop(im, chip(ln, AMARILLO, OSCURO, int(W * 0.052), borde=False), W / 2, y + i * W * 0.1, t,
                ev.get("dato", 0.5) - 0.25 + 0.1 * i)


def cam_fav(c, e, t):
    return _mover(_cam(c, 0, 29, 1.25, 0.7), _cam(c, 0, 30, 1.35, 0.62), t / max(0.5, e.dur))


def dib_fav(c, e, t, im, tr):
    W, H = c.W, c.H
    p = c.proy or {}
    fav = p.get("fav", "l")
    parejo = p.get("parejo", False)
    if not hasattr(e, "_actores"):
        e._actores = [Actor(c, lado, sg * u, v, "", i) for i, (u, v) in enumerate(((2.4, 35), (5.0, 29), (2.6, 24)))
                      for lado, sg in (("v", -1), ("l", 1))]
    tf = e.ev.get("fav", e.dur * 0.5)
    for a in sorted(e._actores, key=lambda a: a.v):
        fiesta = t >= tf and not parejo and a.lado == fav
        a.dibujar(c, im, tr, t, "festeja" if fiesta else "quieto", dy=0.06 * abs(math.sin(t * 8 + a.fase0 * 5)) if fiesta else 0,
                  halo=AMARILLO if fiesta and a.v == 35 else None)
    nom = c.nl if fav == "l" else c.nv
    x = W * (0.72 if fav == "l" else 0.28)
    pop(im, chip("Partido parejo" if parejo else f"Favorito: {nom}", AMARILLO, OSCURO, int(W * 0.046)), W / 2 if parejo else x,
        H * 0.3, t, tf)
    if p.get("prob_fav"):
        kn = _out((t - tf) / 0.6)
        if t >= tf:
            pop(im, pastilla(f"{int(p['prob_fav'] * kn)}%", "prob. de", "ganar", int(W * 0.055)), W / 2, H * 0.75, t, tf + 0.1)


def cam_marc(c, e, t):
    return _mover(_cam(c, 0, 31, 1.45, 0.62), _cam(c, 0, 31, 1.55, 0.58), t / max(0.5, e.dur))


def dib_marc(c, e, t, im, tr):
    W, H = c.W, c.H
    p = c.proy or {}
    if not hasattr(e, "_actores"):
        e._actores = [Actor(c, "v", -3.2, 31, "", 1), Actor(c, "l", 3.2, 31, "", 2)]
    for a in e._actores:
        a.dibujar(c, im, tr, t, "quieto")
    n1, n2 = e.ev.get("n1", 0.5), e.ev.get("n2", 1.1)
    pf, pd_ = (p.get("pl", 0), p.get("pv", 0)) if p.get("fav") == "l" else (p.get("pv", 0), p.get("pl", 0))
    vals = {"l": p.get("pl", 0), "v": p.get("pv", 0)}
    pop(im, chip("Marcador esperado", ROJO, BLANCO, int(W * 0.04)), W / 2, H * 0.27, t, 0.1)
    for lado, x, tn in (("v", W * 0.28, n1 if p.get("fav") == "v" else n2), ("l", W * 0.72, n1 if p.get("fav") == "l" else n2)):
        if t >= tn - 0.3:
            k = _out((t - tn + 0.3) / 0.7)
            nom = c.nv if lado == "v" else c.nl
            pop(im, pastilla(str(int(vals[lado] * k)), nom[:12], "puntos", int(W * 0.05)), x, H * 0.72, t, tn - 0.3)
    _ = (pf, pd_)


def cam_jug(c, e, t):
    return _mover(_cam(c, 0, 33, 1.85, 0.5), _cam(c, 0, 33, 1.65, 0.5), t / max(0.5, e.dur))


def dib_jug(c, e, t, im, tr):
    W, H = c.W, c.H
    j = c.jugador or {}
    if not hasattr(e, "_actores"):
        e._actores = [Actor(c, "l", 0, 33, str(j.get("nombre", "")))]
    cab = e._actores[0].dibujar(c, im, tr, t, "bota", halo=AMARILLO)
    if cab:
        hx, hy, h = cab
        balon(im, hx + h * 0.24, hy + h * (0.62 + 0.3 * abs(math.sin(t * 6.5))), h * 0.13)
        ch = chip_nombre(_ape(j.get("nombre", "")), int(W * 0.046), _foto(j))
        kk = pop(im, ch, W / 2, H * 0.3, t, 0.3)
        guia(im, W / 2, H * 0.3 + ch.height / 2, hx, hy - 8, kk)
    linea = str(j.get("linea") or "").strip()
    if linea:
        pop(im, chip(linea, AMARILLO, OSCURO, int(W * 0.05), borde=False), W / 2, H * 0.68, t, 0.5)
    if j.get("ppg"):
        tn = e.ev.get("num", 1.0)
        if t >= tn:
            pop(im, pastilla(f"{float(j['ppg']) * _out((t - tn) / 0.6):.1f}", "puntos por", "partido", int(W * 0.05)), W / 2,
                H * 0.78, t, tn)


def cam_picks(c, e, t):
    return _mover(_cam(c, 0, 30, 1.2, 0.85), _cam(c, 0, 31, 1.28, 0.75), t / max(0.5, e.dur))


def _texto_pick(c, p):
    m, s, lin = p["mercado"], str(p["seleccion"]), str(p["linea"])
    if m == "Total":
        num = re.sub(r"^[+\-−–]\s*", "", lin)
        return f"{'Menos' if 'menos' in s.lower() else 'Más'} de {num}", "Total de puntos"
    if m in ("Handicap", "Moneyline"):
        lado = c.equipo_de(s)
        nom = (c.nv if lado and lado[0] == "v" else c.nl) if lado else s
        return (f"{nom} {lin}".strip() if m == "Handicap" else f"{nom} gana"), ("Hándicap" if m == "Handicap" else "Ganador")
    return f"{_ape(s) or s} {lin}".strip(), m


def dib_picks(c, e, t, im, tr):
    W, H = c.W, c.H
    ev = e.ev
    if not hasattr(e, "_actores"):
        e._actores = [Actor(c, lado, sg * u, v, "", i) for i, (u, v) in enumerate(((2.8, 35), (5.4, 29)))
                      for lado, sg in (("v", -1), ("l", 1))]
    tf = ev.get("fiesta", e.dur * 0.6)
    for a in sorted(e._actores, key=lambda a: a.v):
        a.dibujar(c, im, tr, t, "festeja" if t >= tf else "quieto", dy=0.07 * abs(math.sin(t * 8 + a.fase0 * 5)) if t >= tf else 0)
    pop(im, chip("La jugada", AMARILLO, OSCURO, int(W * 0.05)), W / 2, H * 0.25, t, 0.15)
    tps = ev.get("picks", [])
    y = H * 0.33
    for p, tp in zip(c.picks, tps):
        tit, sub = _texto_pick(c, p)
        if p.get("cuota"):
            sub += f" · cuota {p['cuota']}"
        pn = panel(tit, sub, int(W * 0.8), int(W * 0.085))
        pop(im, pn, W / 2, y, t, tp, v="t")
        y += pn.height + W * 0.02
    if c.cuota_total and ev.get("cuota") is not None and t >= ev["cuota"]:
        pop(im, pastilla(f"{c.cuota_total:.2f}", "cuota", "total", int(W * 0.05)), W / 2, max(y + W * 0.08, H * 0.72), t, ev["cuota"])
    if t >= tf:
        import video_pro as VP
        VP._confeti(im, t, tf, W, H, [AMARILLO, BLANCO, c.mundo.ca, c.mundo.cb, VERDE], n=70, dur=2.6)


def cam_cta(c, e, t):
    return _cam(c, 0, 22, 1.0, 1.4)


def dib_cta(c, e, t, im, tr):
    W, H = c.W, c.H
    oscuro = Image.new("RGB", (W, H), (34, 16, 70))
    im.paste(im.filter(ImageFilter.GaussianBlur(12)), (0, 0))
    im.paste(oscuro, (0, 0), Image.new("L", (W, H), 150))
    tel = _telefono(int(W * 0.56))
    k = _out(t / 0.4)
    V._pega(im, tel, W / 2, H * 0.52 + (1 - k) * H * 0.1, k, "m", "m")
    tq = e.ev.get("toque", 1.2)
    bx, by = W / 2, H * 0.52 + tel.height * 0.08
    if t >= tq - 0.5:
        kd = _out((t - tq + 0.5) / 0.5)
        presion = 1 - abs(math.sin(min(1.0, max(0.0, (t - tq) / 0.25)) * math.pi)) * 0.06
        dedo = _dedo(int(W * 0.13))
        V._pega(im, dedo, bx + W * 0.05 + (1 - kd) * W * 0.35, by - W * 0.015 + (1 - kd) * H * 0.3 + (1 - presion) * 200, 1, "l", "t")
    if t >= tq:
        kr = (t - tq) / 0.6
        if kr < 1:
            r = W * (0.04 + 0.12 * kr)
            ImageDraw.Draw(im).ellipse([bx - r, by - r, bx + r, by + r], outline=(255, 255, 255), width=max(2, int(8 * (1 - kr))))
    firma = (c.firma or "@scoreline")
    pop(im, chip(f"Sigue a {firma}", NAVY, BLANCO, int(W * 0.045)), W / 2, H * 0.22, t, 0.25)


@lru_cache(maxsize=4)
def _telefono(w):
    h = int(w * 1.9)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=w // 7, fill=(18, 18, 26, 255), outline=(120, 124, 150, 255), width=5)
    pant = Image.new("RGB", (w - 28, h - 28), (0, 0, 0))
    g = Image.linear_gradient("L").resize(pant.size)
    pant.paste(Image.new("RGB", pant.size, (60, 30, 120)), (0, 0))
    pant.paste(Image.new("RGB", pant.size, (14, 18, 44)), (0, 0), g)
    m = Image.new("L", pant.size, 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, pant.width - 1, pant.height - 1], radius=w // 9, fill=255)
    im.paste(pant, (14, 14), m)
    lg = V._logo(int(w * 0.6))
    if lg is not None:
        im.alpha_composite(lg, (int((w - lg.width) / 2), int(h * 0.18)))
    else:
        t_ = V._txt("SCORELINE", 800, int(w * 0.14), (255, 255, 255))
        im.alpha_composite(t_, (int((w - t_.width) / 2), int(h * 0.2)))
    for k, txt in enumerate(("Análisis NBA con datos", "Previas · Picks · Pronósticos")):
        t_ = V._txt(txt, 600 if k == 0 else 400, int(w * (0.075 if k == 0 else 0.055)), (255, 255, 255) if k == 0 else (190, 196, 230))
        im.alpha_composite(t_, (int((w - t_.width) / 2), int(h * (0.36 + 0.06 * k))))
    bw, bh = int(w * 0.66), int(w * 0.16)
    bx, by = (w - bw) // 2, int(h * 0.5 + w * 0.08 - bh / 2)
    d.rounded_rectangle([bx, by, bx + bw, by + bh], radius=bh // 2, fill=(34, 190, 240, 255))
    t_ = V._txt("SEGUIR", 800, int(bh * 0.55), (255, 255, 255))
    im.alpha_composite(t_, (int(bx + (bw - t_.width) / 2), int(by + (bh - t_.height) / 2)))
    for i in range(3):                                    # tarjetas de análisis en miniatura
        y = int(h * 0.66 + i * h * 0.095)
        d.rounded_rectangle([w * 0.1, y, w * 0.9, y + h * 0.075], radius=12, fill=(40, 46, 90, 255))
        d.rounded_rectangle([w * 0.14, y + h * 0.02, w * 0.5, y + h * 0.035], radius=6, fill=(120, 130, 200, 255))
        d.rounded_rectangle([w * 0.14, y + h * 0.045, w * 0.38, y + h * 0.058], radius=6, fill=(80, 90, 150, 255))
    return im


@lru_cache(maxsize=4)
def _dedo(w):
    """Mano que toca el botón (dedo índice estirado)."""
    h = int(w * 3.2)
    im = Image.new("RGBA", (w * 2, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    piel, ol = (238, 186, 150, 255), (120, 70, 50, 255)
    d.rounded_rectangle([0, 0, w * 0.42, h * 0.62], radius=w // 5, fill=piel, outline=ol, width=4)
    d.rounded_rectangle([-w * 0.1, h * 0.42, w * 1.4, h], radius=w // 2, fill=piel, outline=ol, width=4)
    d.ellipse([w * 0.06, w * 0.06, w * 0.36, w * 0.36], fill=(250, 220, 205, 255))
    return im


ESCENAS = {"hook": (cam_hook, dib_hook), "baja": (cam_baja, dib_baja), "duelo": (cam_duelo, dib_duelo),
           "clave": (cam_clave, dib_clave), "fav": (cam_fav, dib_fav), "marc": (cam_marc, dib_marc),
           "jug": (cam_jug, dib_jug), "picks": (cam_picks, dib_picks), "cta": (cam_cta, dib_cta)}


# ----------------------------------------------------------------------------------------------------------------------
# Cuadro final
# ----------------------------------------------------------------------------------------------------------------------
@lru_cache(maxsize=4)
def _velo(W, H):
    m = Image.linear_gradient("L").resize((W, int(H * 0.26))).point(lambda v: int(185 * (1 - v / 255) ** 1.3))
    return m


def subs(c, im, e, t):
    if e.nombre == "hook":                       # en la portada el gancho ya va en letras enormes
        return
    for a, b, pal, ts in e.chunks:
        if a <= t < b:
            caso = getattr(e, "caso", {}) or {}
            vis = tuple(_mostrar(p, caso) for p in pal)
            activo = max([k for k, x in enumerate(ts) if t >= x] or [0]) if ts else len(pal) - 1
            capa = _subs_capa(vis, activo, int(c.W * 0.056), int(c.W * 0.88))
            V._pega(im, capa, c.W / 2, c.H * 0.125, 1, "m", "t")
            return


def cuadro(c, e, t, g):
    import video_fx as FX
    import video_pro as VP
    cam, dib = ESCENAS.get(e.nombre, (cam_clave, dib_clave))
    cx, cy, z = cam(c, e, t)
    z *= 1 + 0.07 * (1 - _out(t / 0.16))            # golpe de zoom al entrar a cada plano
    amp = 0.0
    for ts in e.shakes:
        if 0 <= t - ts < 0.45:
            a = 16 * math.exp(-(t - ts) * 10)
            cx += a * math.cos((t - ts) * 70) / z
            cy += a * 0.7 * math.sin((t - ts) * 83) / z
            z *= 1 + 0.003 * a
            amp += a
    im, tr = c.mundo.vista(cx, cy, z, int(g * 2.5))
    velo = _velo(c.W, c.H)
    im.paste(Image.new("RGB", velo.size, (4, 5, 14)), (0, 0), velo)
    dib(c, e, t, im, tr)
    if t < 0.1 and getattr(c, "_ultimo", None) is not None:      # corte con un destello corto, como los videos de referencia
        im = Image.blend(c._ultimo, im, _out(t / 0.1))
    c._ultimo = im.copy()
    VP._hud(c, im)
    VP._progreso(c, im, g)
    subs(c, im, e, t)
    lg = V._logo(int(c.W * 0.18))
    if lg is not None and e.nombre != "cta":
        V._pega(im, lg, c.W / 2, c.H * 0.94, 0.85, "m", "m")
    if c.cine:
        im = FX.post(im, g, amp)
    return im
