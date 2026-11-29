"""Cancha de fútbol de las alineaciones: cada jugador en su puesto real, en busto sin fondo.

Ubicación: la formación de ESPN («4-2-3-1») dice cuántos jugadores hay en cada línea; la posición de cada uno
(«CD-L», «LB», «AM-R», «F»…) dice qué tan adelantado juega (para repartirlos en las líneas) y de qué lado
(para ordenarlos de izquierda a derecha). El equipo de arriba ataca hacia abajo, así que su izquierda queda
a la derecha de la pantalla.

Figura: busto del jugador sin fondo (cabeza y hombros, recorte.py) con su nota, tarjetas, goles y cambio;
debajo, «dorsal Apellido». Mientras el recorte se procesa se ve una silueta neutra.
"""
from __future__ import annotations

import re
from html import escape as _esc

# ---------------------------------------------------------------- posiciones
# Profundidad: 0 arquero … 4 delantero centro. Sirve para repartir a los jugadores en las líneas de la formación.
_PROFUNDIDAD = [
    (r"^(G|GK)$", 0.0),
    (r"^(SW)$", 0.8),
    (r"^(CD|CB|D|DF|LB|RB)(-[LR])?$", 1.0),
    (r"^(LWB|RWB|WB)$", 1.5),
    (r"^(DM|CDM)(-[LR])?$", 2.0),
    (r"^(CM|M|MF)(-[LR])?$", 2.5),
    (r"^(LM|RM)$", 2.6),
    (r"^(AM|CAM)(-[LR])?$", 3.2),
    (r"^(LW|RW|LF|RF)$", 3.6),
    (r"^(CF|F|FW|ST|S)(-[LR])?$", 4.0),
]


def profundidad(pos: str) -> float:
    p = str(pos or "").upper().strip()
    for patron, valor in _PROFUNDIDAD:
        if re.match(patron, p):
            return valor
    return 2.5   # sin dato: mediocampo


def lateral(pos: str) -> float:
    """-2 banda izquierda … 0 centro … 2 banda derecha (vista del propio equipo atacando hacia arriba)."""
    p = str(pos or "").upper().strip()
    if p in ("LB", "LWB", "LM", "LW", "LF"):
        return -2.0
    if p in ("RB", "RWB", "RM", "RW", "RF"):
        return 2.0
    if p.endswith("-L"):
        return -1.0
    if p.endswith("-R"):
        return 1.0
    return 0.0


def _lineas_formacion(formacion: str, n_campo: int) -> list[int]:
    nums = [int(x) for x in re.findall(r"\d+", str(formacion or ""))]
    if nums and sum(nums) == n_campo:
        return nums
    # sin formación válida: líneas según la profundidad (se resuelve en ubicar)
    return []


def _xs(n: int) -> list[float]:
    if n <= 1:
        return [50.0]
    ancho = {2: 34.0, 3: 52.0, 4: 72.0}.get(n, 80.0)
    ini = 50.0 - ancho / 2
    return [ini + ancho * i / (n - 1) for i in range(n)]


def ubicar(titulares: list[dict], mitad: str, formacion: str = "") -> list[tuple[dict, float, float]]:
    """[(jugador, x%, y%)] de los titulares en su mitad de cancha ("top" visita, "bot" local)."""
    jug = list(titulares[:11])
    if not jug:
        return []
    clave_fp = lambda j: int(j.get("fp") or 99) if str(j.get("fp") or "").isdigit() else 99   # noqa: E731
    arqs = [j for j in jug if profundidad(j.get("pos")) == 0.0]
    arq = min(arqs, key=clave_fp) if arqs else min(jug, key=clave_fp)
    campo = [j for j in jug if j is not arq]
    campo.sort(key=lambda j: (profundidad(j.get("pos")), clave_fp(j)))

    cuantas = _lineas_formacion(formacion, len(campo))
    filas: list[list[dict]] = []
    if cuantas:
        i = 0
        for n in cuantas:
            filas.append(campo[i:i + n])
            i += n
    else:   # agrupa por profundidad redondeada
        grupos: dict[int, list[dict]] = {}
        for j in campo:
            grupos.setdefault(round(profundidad(j.get("pos"))), []).append(j)
        filas = [grupos[k] for k in sorted(grupos)]

    y_arq, y_ini, y_fin = 6.0, 14.2, 44.0
    out = [(arq, 50.0, y_arq)]
    r = len(filas)
    for k, fila in enumerate(filas):
        y = y_ini if r == 1 else y_ini + (y_fin - y_ini) * k / (r - 1)
        fila = sorted(fila, key=lambda j: (lateral(j.get("pos")), clave_fp(j)))
        for j, x in zip(fila, _xs(len(fila))):
            out.append((j, x, y))
    if mitad == "top":   # ataca hacia abajo: espejo horizontal (su izquierda a nuestra derecha)
        return [(j, 100.0 - x, y) for j, x, y in out]
    return [(j, x, 100.0 - y) for j, x, y in out]


# ---------------------------------------------------------------- cancha y figura
def svg_cancha() -> str:
    """Cancha clara con líneas grises finas (misma proporción 300×425 que el resto de las canchas)."""
    return (
        '<svg class="sl-al-svg sl-fp-svg" viewBox="0 0 300 425" preserveAspectRatio="none" aria-hidden="true">'
        '<g fill="none" stroke="#E4E4E7" stroke-width="1.4">'
        '<rect x="8" y="8" width="284" height="409" rx="3"/>'
        '<line x1="8" y1="212.5" x2="292" y2="212.5"/>'
        '<circle cx="150" cy="212.5" r="34"/>'
        '<rect x="72" y="8" width="156" height="56"/><rect x="114" y="8" width="72" height="20"/>'
        '<path d="M124 64 A30 30 0 0 0 176 64"/>'
        '<rect x="72" y="361" width="156" height="56"/><rect x="114" y="397" width="72" height="20"/>'
        '<path d="M124 361 A30 30 0 0 1 176 361"/>'
        '<path d="M8 16 A8 8 0 0 0 16 8 M284 8 A8 8 0 0 0 292 16 M8 409 A8 8 0 0 1 16 417 M284 417 A8 8 0 0 1 292 409"/>'
        '</g><circle cx="150" cy="212.5" r="2.2" fill="#D4D4D8"/></svg>'
    )


_SILUETA = ('<svg class="sl-fp-sil" viewBox="0 0 64 64" aria-hidden="true"><circle cx="32" cy="23" r="13" fill="#D4D4D8"/>'
            '<path d="M6 64 Q8 41 32 40 Q56 41 58 64 Z" fill="#D4D4D8"/></svg>')
_BALON = ('<svg viewBox="0 0 24 24" width="13" height="13"><circle cx="12" cy="12" r="10" fill="#fff" stroke="#18181B" '
          'stroke-width="1.6"/><path d="M12 7l4 3-1.5 4.5h-5L8 10z" fill="#18181B"/></svg>')
_SALE = ('<svg viewBox="0 0 24 24" width="13" height="13"><circle cx="12" cy="12" r="11" fill="#DC2626"/>'
         '<path d="M12 6v11M7.5 12.5 12 17l4.5-4.5" fill="none" stroke="#fff" stroke-width="2.4" stroke-linecap="round" '
         'stroke-linejoin="round"/></svg>')


def figura_html(j: dict, x: float, y: float, nota_html: str = "") -> str:
    """Busto sin fondo (o silueta mientras se procesa), nota, tarjetas/goles/cambio y «dorsal Apellido» debajo."""
    foto = str(j.get("foto_recorte") or "")
    cara = (f'<img class="sl-fp-img" src="{_esc(foto, quote=True)}" alt="" loading="lazy">' if foto else _SILUETA)
    marcas = ""
    if j.get("rojas"):
        marcas += '<i class="sl-fp-tarj is-roja" title="Tarjeta roja"></i>'
    elif j.get("amarillas"):
        marcas += '<i class="sl-fp-tarj" title="Tarjeta amarilla"></i>'
    goles = int(j.get("goles") or 0)
    eventos = (_BALON * min(goles, 3)) + (_SALE if j.get("sale") else "")
    eventos_html = f'<span class="sl-fp-ev">{eventos}</span>' if eventos else ""
    dorsal = _esc(str(j.get("dorsal") or ""))
    return (
        # el de más arriba va encima: su nombre nunca queda tapado por la foto del jugador de abajo
        f'<div class="sl-fp" style="left:{x:.1f}%;top:{y:.1f}%;z-index:{200 - int(y)}" '
        f'title="{_esc(str(j.get("nom_largo") or j.get("nom") or ""), quote=True)}">'
        f'<div class="sl-fp-foto">{cara}{marcas}{eventos_html}{nota_html}</div>'
        f'<div class="sl-fp-nom"><span>{dorsal}</span>{_esc(_apellido(str(j.get("nom") or "")))}</div></div>'
    )


def _apellido(nombre: str) -> str:
    """'G. Magalhães' → 'Magalhães'; 'Vitor Reis' → 'Reis'."""
    partes = [p for p in str(nombre or "").replace(".", ". ").split() if p]
    resto = [p for p in partes if not p.endswith(".")]
    return " ".join(resto) if resto else (partes[-1] if partes else "?")


def nota_media(jugadores: list[dict]) -> float | None:
    notas = [j["nota"] for j in jugadores if j.get("nota") is not None]
    return round(sum(notas) / len(notas), 1) if notas else None


CSS = """
<style>
.sl-al-court-box.is-futbol { background: #FFFFFF !important; border: 1px solid #E4E4E7 !important; border-radius: 14px !important;
  box-shadow: 0 1px 2px rgba(9, 9, 11, .04) !important; outline: 0 !important; }
.sl-al-court-box.is-futbol .sl-al-team { background: transparent !important; border: 0 !important; box-shadow: none !important; gap: 6px; }
.sl-al-court-box.is-futbol .sl-al-team img { width: 42px !important; height: 42px !important; }
.sl-al-court-box.is-futbol .sl-al-team.top { top: 12px; left: 14px; }
.sl-al-court-box.is-futbol .sl-al-team.bot { bottom: 12px; right: 14px; }
.sl-al-court-box.is-futbol .sl-nota.en-equipo { display: inline-flex; align-items: center; gap: 3px; white-space: nowrap;
  width: auto; min-width: 0; height: 22px; padding: 0 7px; font-size: .76rem; }
.sl-al-court-box.is-futbol .sl-nota.en-equipo::before { content: "Ø"; font-weight: 500; opacity: .85; }
.sl-fp { position: absolute; transform: translate(-50%, -50%); width: 104px; display: flex; flex-direction: column; align-items: center; }
.sl-fp-foto { position: relative; width: 62px; height: 62px; display: flex; align-items: flex-end; justify-content: center; }
.sl-fp-img { width: 62px; height: 62px; object-fit: contain; object-position: 50% 100%; display: block; }
.sl-fp-sil { width: 54px; height: 54px; display: block; }
.sl-fp .sl-nota.en-fp { position: absolute; right: -22px; bottom: 2px; min-width: 30px; height: 20px; padding: 0 5px;
  font-size: .72rem; border-radius: 5px; box-shadow: none; }
.sl-fp-tarj { position: absolute; left: -12px; bottom: 6px; width: 10px; height: 14px; border-radius: 2px; background: #FACC15;
  box-shadow: 0 0 0 1px rgba(0, 0, 0, .12); }
.sl-fp-tarj.is-roja { background: #DC2626; }
.sl-fp-ev { position: absolute; left: -16px; top: 2px; display: flex; flex-direction: column; gap: 2px; }
.sl-fp-nom { margin-top: 3px; max-width: 104px; color: #18181B; font: 600 .8rem/1.2 Inter, system-ui, sans-serif;
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.sl-fp-nom span { color: #71717A; font-weight: 400; margin-right: 3px; }
@media (max-width: 640px) {
  .sl-al-court-box.is-futbol { aspect-ratio: 3 / 5.2 !important; }   /* más alta: las líneas no se pisan */
  .sl-al-court-box.is-futbol .sl-al-team img { width: 28px !important; height: 28px !important; }
  .sl-fp { width: 64px; }
  .sl-fp-foto, .sl-fp-img { width: 40px; height: 40px; }
  .sl-fp-sil { width: 34px; height: 34px; }
  .sl-fp .sl-nota.en-fp { right: -18px; bottom: 0; min-width: 24px; height: 15px; font-size: .58rem; padding: 0 3px; }
  .sl-fp-tarj { left: -9px; width: 7px; height: 10px; }
  .sl-fp-ev { left: -12px; } .sl-fp-ev svg { width: 10px; height: 10px; }
  .sl-fp-nom { font-size: .58rem; max-width: 64px; margin-top: 2px; }
  .sl-fp-nom span { margin-right: 2px; }
  /* listas de titulares/suplentes: la posición ya se ve en la cancha; nota más chica para que quepa el nombre */
  .sl-al-row .sl-al-rpos { display: none; }
  .sl-al-row .sl-nota.en-lista { min-width: 26px; height: 17px; font-size: .6rem; padding: 0 4px; border-radius: 4px; }
}
</style>
"""
