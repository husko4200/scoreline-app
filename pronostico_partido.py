"""Pronóstico del «Partido del día»: probabilidades 1X2 (o ganador en NBA) y el panel que se abre al votar.

Fútbol — modelo de Poisson calibrado con el mercado:
  · goles esperados totales = línea de total (p. ej. 2,5) + 0,15;
  · el reparto entre local y visita se ajusta hasta que la probabilidad de victoria del equipo nombrado en la cuota
    («ARS +105») coincida con la implícita en esa cuota (sin el margen de la casa);
  · si ESPN trae las cuotas 1X2 de la casa (DraftKings), los goles esperados de cada equipo se ajustan para reproducir
    exactamente sus probabilidades sin margen (victoria local, empate y visita);
  · en vivo: marcador actual + goles que faltan. Los goles no caen parejos: el ritmo sube a lo largo del partido
    (≈45 % en el 1T y 55 % en el 2T, más el descuento), y el que va perdiendo ataca más (×1,15) mientras el que gana
    se cuida (×0,95). Calibrado con cuotas en vivo reales (Arsenal 1-2 Man City al 59': mercado 13/26/61 %).
NBA — margen final ~ Normal(−hándicap, 12 pts); en vivo se suma la ventaja actual y se escala por el tiempo que queda.
Partido terminado: el resultado real (100 %).

Cuotas que se muestran: las REALES de la casa cuando ESPN las publica (en vivo, las «current»; antes del partido, las
actuales o las de cierre). Si no hay, una cuota ESTIMADA = 1 ÷ (probabilidad × (1 + margen de la casa)), rotulada como
estimada: la «cuota justa» (1 ÷ probabilidad) no existe en ninguna casa, porque todas cobran margen.
"""
from __future__ import annotations

import math
import re
from html import escape as _esc

import streamlit as st

SIGMA_NBA = 12.0
SIGMA_TOTAL_NBA = 18.0                 # desviación típica del total de puntos de un partido NBA
K_ATRAS, K_DELANTE = 1.15, 0.95        # ritmo de goles en vivo del que va perdiendo / ganando
RITMO_FINAL = 0.45                     # el ritmo de goles del minuto 90 es 45 % mayor que el del minuto 0
MIN_TOTAL = 96                         # 90 + descuento típico
MARGEN = {3: 0.06, 2: 0.045}           # margen típico de una casa (1X2 / ganador) si no hay cuotas reales
MARGEN_VIVO_EXTRA = 0.02               # en vivo las casas cobran algo más


# ================================================================ cuotas de la casa (ESPN → DraftKings)
def _decimal(v) -> float | None:
    """Cuota americana («+105», «-112», «EVEN») → decimal (2,05 / 1,89 / 2,00)."""
    t = str(v if v is not None else "").strip().upper()
    if t in ("EVEN", "EV"):
        return 2.0
    try:
        a = float(t.replace("+", ""))
    except ValueError:
        return None
    if a >= 100:
        return round(1 + a / 100, 3)
    if a <= -100:
        return round(1 + 100 / -a, 3)
    return None


def cuotas_de_espn(odds) -> dict | None:
    """Cuotas decimales del bloque `odds` de un partido del marcador de ESPN.

    {"casa": "DraftKings", "pre": {"1", "X", "2", "over", "under", "linea_ou"} | None, "vivo": {...} | None}
    «pre» = cierre antes del partido (o apertura); «vivo» = las actuales («current»), que ESPN publica en juego."""
    if not isinstance(odds, dict):
        return None
    ml, tot = odds.get("moneyline") or {}, odds.get("total") or {}

    def fase(clave: str) -> dict | None:
        out = {}
        for k, lado in (("1", "home"), ("X", "draw"), ("2", "away")):
            d = _decimal(((ml.get(lado) or {}).get(clave) or {}).get("odds"))
            if d:
                out[k] = d
        for k in ("over", "under"):
            nodo = (tot.get(k) or {}).get(clave) or {}
            d = _decimal(nodo.get("odds"))
            linea = _num(re.sub(r"[^\d.]", "", str(nodo.get("line") or "")))
            if d and linea:
                out[k], out["linea_ou"] = d, linea
        return out if "1" in out and "2" in out else None

    pre = fase("close") or fase("open")
    if not pre:   # formato del resumen del partido: homeTeamOdds.moneyLine
        h = _decimal((odds.get("homeTeamOdds") or {}).get("moneyLine"))
        a = _decimal((odds.get("awayTeamOdds") or {}).get("moneyLine"))
        x = _decimal((odds.get("drawOdds") or {}).get("moneyLine"))
        if h and a:
            pre = {"1": h, "2": a, **({"X": x} if x else {})}
    vivo = fase("current")
    if not pre and not vivo:
        return None
    return {"casa": str((odds.get("provider") or {}).get("name") or "la casa"), "pre": pre, "vivo": vivo}


def sin_margen(cuotas: dict | None, claves: str) -> dict | None:
    """Probabilidades implícitas sin el margen de la casa (normalización proporcional)."""
    if not cuotas or any(not cuotas.get(k) for k in claves):
        return None
    q = {k: 1 / cuotas[k] for k in claves}
    s = sum(q.values())
    return {k: v / s for k, v in q.items()}


def margen_de(cuotas: dict | None, claves: str) -> float | None:
    if not cuotas or any(not cuotas.get(k) for k in claves):
        return None
    return sum(1 / cuotas[k] for k in claves) - 1


# ================================================================ modelo
def _pois(k: int, lam: float) -> float:
    return math.exp(-lam) * lam ** k / math.factorial(k)


def futbol_1x2(lh: float, la: float, gh: int = 0, ga: int = 0, max_goles: int = 10) -> dict:
    """Probabilidades del resultado FINAL con `gh`-`ga` ya marcados y lh/la goles esperados por jugarse."""
    ph = [_pois(k, lh) for k in range(max_goles + 1)]
    pa = [_pois(k, la) for k in range(max_goles + 1)]
    p1 = px = p2 = over = btts = 0.0
    marcadores = []
    for i, a in enumerate(ph):
        for j, b in enumerate(pa):
            p = a * b
            fh, fa = gh + i, ga + j
            if fh > fa:
                p1 += p
            elif fh == fa:
                px += p
            else:
                p2 += p
            over += p if fh + fa >= 3 else 0
            btts += p if fh > 0 and fa > 0 else 0
            marcadores.append((fh, fa, p))
    tot = p1 + px + p2 or 1
    marcadores.sort(key=lambda t: -t[2])
    return {"1": p1 / tot, "X": px / tot, "2": p2 / tot, "over25": over / tot, "btts": btts / tot,
            "marcadores": [(h, a, p / tot) for h, a, p in marcadores[:5]]}


def _gana(lam_yo: float, lam_rival: float) -> float:
    r = futbol_1x2(lam_yo, lam_rival)
    return r["1"]


def repartir_goles(total: float, p_gana: float) -> tuple[float, float]:
    """(λ del equipo, λ del rival) con λ+λ = total y P(gana el equipo) = p_gana (búsqueda binaria)."""
    lo, hi = 0.02, 0.98
    for _ in range(40):
        s = (lo + hi) / 2
        if _gana(s * total, (1 - s) * total) < p_gana:
            lo = s
        else:
            hi = s
    s = (lo + hi) / 2
    return s * total, (1 - s) * total


def ajustar_goles(p1: float, p2: float) -> tuple[float, float]:
    """(λ local, λ visita) cuya Poisson da P(gana local) = p1 y P(gana visita) = p2 (Newton en 2 variables)."""
    lh, la = 1.4, 1.1
    for _ in range(60):
        r = futbol_1x2(lh, la)
        e1, e2 = r["1"] - p1, r["2"] - p2
        if abs(e1) + abs(e2) < 1e-7:
            break
        h = 1e-4
        rh, ra = futbol_1x2(lh + h, la), futbol_1x2(lh, la + h)
        a, b = (rh["1"] - r["1"]) / h, (ra["1"] - r["1"]) / h
        c, d = (rh["2"] - r["2"]) / h, (ra["2"] - r["2"]) / h
        det = a * d - b * c
        if abs(det) < 1e-12:
            break
        lh = min(6.0, max(0.05, lh - (d * e1 - b * e2) / det))
        la = min(6.0, max(0.05, la - (-c * e1 + a * e2) / det))
    return lh, la


def fraccion_restante(minuto: float) -> float:
    """Parte de los goles del partido que aún falta, con un ritmo que crece linealmente hasta el final."""
    w = lambda t: t + RITMO_FINAL * t * t / 180   # noqa: E731  (integral de 1 + RITMO_FINAL·t/90)
    t = min(max(float(minuto), 0.0), MIN_TOTAL - 0.5)
    return max(0.01, (w(MIN_TOTAL) - w(t)) / w(MIN_TOTAL))


def minuto_futbol(hora: str) -> int | None:
    """«47'» → 47 · «45'+1'» → 46 · «HT»/«Descanso» → 45. None si no se reconoce."""
    t = str(hora or "")
    if re.search(r"\b(HT|Descanso|Entretiempo)\b", t, re.I):
        return 45
    m = re.search(r"(\d{1,3})'\s*(?:\+\s*(\d{1,2}))?", t)
    if not m:
        return None
    return int(m.group(1)) + int(m.group(2) or 0)


def _phi(x: float) -> float:
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def jugado_nba(hora: str) -> float | None:
    """Fracción del partido ya jugada (0..1) a partir de «5:21 · Cuarto 3», «Descanso», «Fin de Cuarto 1»…"""
    t = str(hora or "")
    if re.search(r"Descanso|Halftime", t, re.I):
        return 0.5
    if re.search(r"Prórroga|OT", t):
        return 0.99
    q = re.search(r"Cuarto\s*(\d)", t)
    if not q:
        return None
    n = int(q.group(1))
    if re.search(r"Fin de", t):
        return min(1.0, n / 4)
    reloj = re.search(r"(\d{1,2}):(\d{2})", t)
    resta = (int(reloj.group(1)) + int(reloj.group(2)) / 60) if reloj else 6.0
    return max(0.0, min(0.99, ((n - 1) * 12 + (12 - resta)) / 48))


def _num(v) -> float | None:
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def calcular(m: dict) -> dict:
    """Pronóstico del partido `m` (formato de inicio._extraer_partidos)."""
    import pronosticos as pr
    futbol = "NBA" not in str(m.get("deporte") or "")
    estado = m.get("state") or "pre"
    gh, ga = _num(m["home"].get("score")), _num(m["away"].get("score"))
    linea = str(m.get("linea_txt") or "").strip()
    total = _num(m.get("linea_total"))
    fuente = []

    if estado == "post" and gh is not None and ga is not None:
        k = "1" if gh > ga else ("2" if ga > gh else "X")
        p = {"1": 0.0, "X": 0.0, "2": 0.0} if futbol else {"1": 0.0, "2": 0.0}
        p[k] = 1.0
        return {"futbol": futbol, "estado": "post", "p": p, "fav": k, "marcadores": [(int(gh), int(ga), 1.0)],
                "over25": float(gh + ga >= 3), "btts": float(gh > 0 and ga > 0), "fuente": "Resultado final.",
                "proy": (gh, ga)}

    if futbol:
        cu = m.get("cuotas") or {}
        q_pre = sin_margen(cu.get("pre"), "1X2")
        if q_pre:
            lh, la = ajustar_goles(q_pre["1"], q_pre["2"])
            fuente.append(f"cuotas 1X2 de {cu.get('casa', 'la casa')} antes del partido")
        else:
            tot = (total if total and 0.5 <= total <= 6 else 2.5) + 0.15
            p_nombrado, lado = None, None
            r = re.match(r"^\s*(.+?)\s*([+-]\d{3,4})\s*$", linea)
            if r:
                lado = pr._equipo_de_linea(r.group(1), m)
                if lado:
                    p_nombrado = pr._prob_moneyline(float(r.group(2)))
            if lado and p_nombrado:
                yo, rival = repartir_goles(tot, p_nombrado)
                lh, la = (yo, rival) if lado == "home" else (rival, yo)
                fuente.append(f"cuota {linea}")
            else:
                lh, la = tot * 0.55, tot * 0.45   # sin cuota: ventaja de localía típica
                fuente.append("ventaja de localía")
            fuente.append(f"total {str(total or 2.5).replace('.', ',')} goles")
        base_h = base_a = 0
        minuto = None
        if estado == "in" and gh is not None and ga is not None:
            minuto = minuto_futbol(m.get("hora")) or 45
            resta = fraccion_restante(minuto)
            lh, la = lh * resta, la * resta
            base_h, base_a = int(gh), int(ga)
            if base_h < base_a:     # el que pierde ataca más; el que gana se cuida
                lh, la = lh * K_ATRAS, la * K_DELANTE
            elif base_h > base_a:
                lh, la = lh * K_DELANTE, la * K_ATRAS
            fuente.append(f"marcador {base_h}-{base_a} al minuto {minuto}")
        res = futbol_1x2(lh, la, base_h, base_a)
        p = {"1": res["1"], "X": res["X"], "2": res["2"]}
        return {"futbol": True, "estado": estado, "p": p, "fav": max(p, key=p.get), "marcadores": res["marcadores"],
                "over25": res["over25"], "btts": res["btts"], "minuto": minuto, "lam": (lh, la, base_h, base_a),
                "fuente": "Modelo de Poisson con " + ", ".join(fuente) + "."}

    # NBA
    import favoritos_datos as fd
    sp = fd.spread_local(linea, m["home"].get("abrev")) if linea else None
    T = total if total and 150 <= total <= 300 else 225.0
    sp = sp if sp is not None else -2.0   # sin línea: ventaja de localía (~2 pts)
    fuente.append(f"hándicap {linea}" if linea else "ventaja de localía")
    fuente.append(f"total {str(T).replace('.', ',')}")
    proy_h, proy_a = (T - sp) / 2, (T + sp) / 2
    media, sigma = -sp, SIGMA_NBA
    if estado == "in" and gh is not None and ga is not None:
        f = jugado_nba(m.get("hora"))
        if f is not None:
            resto = 1 - f
            media = (gh - ga) + (-sp) * resto
            sigma = max(1.5, SIGMA_NBA * math.sqrt(resto))
            proy_h, proy_a = gh + (T - sp) / 2 * resto, ga + (T + sp) / 2 * resto
            fuente.append(f"marcador {int(gh)}-{int(ga)} con el {round(100 * f)} % jugado")
    p1 = _phi(media / sigma)
    p = {"1": p1, "2": 1 - p1}
    resto_t = (sigma / SIGMA_NBA) ** 2   # fracción del partido que falta (1 antes de empezar)
    return {"futbol": False, "estado": estado, "p": p, "fav": max(p, key=p.get), "proy": (proy_h, proy_a),
            "margen": (media, sigma), "total": (proy_h + proy_a, max(2.0, SIGMA_TOTAL_NBA * math.sqrt(resto_t))),
            "fuente": "Margen normal (σ = 12 pts) con " + ", ".join(fuente) + "."}


def cuota_justa(p: float) -> str:
    return "—" if p <= 0.005 else f"{1 / p:.2f}".replace(".", ",")


def _fmt_cuota(c: float | None) -> str:
    return "—" if not c or c < 1.005 else f"{c:.2f}".replace(".", ",")


def cuotas_panel(m: dict, pron: dict) -> dict:
    """Cuota que se muestra en cada opción y de dónde sale.

    {"real": bool, "casa": str, "c": {"1": 7.2, ...}, "mercado": {"1": 0.13, ...} | None, "margen": float}
    Reales: en vivo las actuales de la casa; antes del partido las actuales o las de cierre. Sin cuotas reales: estimadas
    con la probabilidad del modelo y el margen de la casa (el de sus cuotas previas si se conocen)."""
    claves = "1X2" if pron["futbol"] else "12"
    cu = m.get("cuotas") or {}
    casa = cu.get("casa") or "la casa"
    estado = pron["estado"]
    fase = cu.get("vivo") if estado == "in" else (cu.get("vivo") or cu.get("pre")) if estado == "pre" else None
    if fase and all(fase.get(k) for k in claves):
        return {"real": True, "casa": casa, "c": {k: fase[k] for k in claves}, "mercado": sin_margen(fase, claves),
                "margen": margen_de(fase, claves)}
    margen = margen_de(cu.get("pre"), claves)
    if margen is None or not 0 < margen < 0.2:
        margen = MARGEN[len(claves)]
    if estado == "in":
        margen += MARGEN_VIVO_EXTRA
    p = pron["p"]
    return {"real": False, "casa": casa, "mercado": None, "margen": margen,
            "c": {k: (1 / (p[k] * (1 + margen)) if p[k] > 0.005 else None) for k in claves}}


def pct(p: float) -> str:
    return f"{round(100 * p)}%"


# ================================================================ líneas: más/menos y hándicap
def _num_txt(x: float) -> str:
    return f"{x:g}".replace(".", ",")


def prob_mas_de(pron: dict, linea: float, real: tuple | None = None) -> float | None:
    """P(el total FINAL del partido supere `linea`): goles en fútbol, puntos en NBA. Terminado: 1 o 0 con el real."""
    if pron["estado"] == "post":
        return None if real is None else float(sum(real) > linea)
    if pron["futbol"]:
        lh, la, bh, ba = pron.get("lam") or (1.3, 1.1, 0, 0)
        falta = linea - (bh + ba)            # goles que todavía hacen falta para superar la línea
        if falta < 0:
            return 1.0
        lam = lh + la                         # suma de Poisson independientes = Poisson(λ local + λ visita)
        return max(0.0, 1 - sum(_pois(k, lam) for k in range(int(math.floor(falta)) + 1)))
    media, sigma = pron.get("total") or (sum(pron["proy"]), SIGMA_TOTAL_NBA)
    return 1 - _phi((linea - media) / sigma)


def _spread_nombrado(m: dict) -> tuple[str, float] | None:
    """('home'|'away', hándicap del equipo nombrado) desde «LAL -4.5»; None si no es un hándicap de puntos."""
    import pronosticos as pr
    r = re.match(r"^\s*(.+?)\s*([+-]?\d+(?:\.\d+)?)\s*$", str(m.get("linea_txt") or ""))
    if not r or abs(float(r.group(2))) >= 60:   # ±100 o más es una cuota americana (fútbol), no un hándicap
        return None
    lado = pr._equipo_de_linea(r.group(1), m)
    return (lado, float(r.group(2))) if lado else None


def _ofertas(casas: dict | None, fase: dict | None, casa_espn: str, mercado: str, linea: float | None = None) -> list:
    """[(casa, cuota)] de la mejor a la peor: las de varias casas (cuotas_casas.py) más la de ESPN si publica esa misma
    opción (y, en el total, la misma línea)."""
    import cuotas_casas as cc
    out = cc.ofertas((casas or {}).get("casas"), mercado, linea)
    v = None
    if fase and mercado in ("1", "X", "2"):
        v = fase.get(mercado)
    elif fase and mercado in ("over", "under") and linea is not None and fase.get("linea_ou") == linea:
        v = fase.get(mercado)
    if v and v > 1.005 and all(c != casa_espn for c, _ in out):
        out.append((casa_espn, float(v)))
    out.sort(key=lambda x: -x[1])
    return out[:cc.MAX_CASAS]


def lineas(m: dict, pron: dict, casas: dict | None = None) -> list[dict]:
    """Filas del bloque «Línea recomendada»: cada una con el mercado, la opción recomendada (la más probable según el
    modelo), su probabilidad, las cuotas de las casas para esa opción («ofertas», de la mejor a la peor), una cuota
    estimada si ninguna casa la publica y el detalle de ambas opciones. Terminado: qué pasó.

    `casas`: cuotas de varias casas (cuotas_casas.del_partido); None = solo las de ESPN."""
    h, a = m["home"], m["away"]
    ab = {"1": (h.get("abrev") or h["nombre"][:3]).upper(), "X": "Empate", "2": (a.get("abrev") or a["nombre"][:3]).upper()}
    nom = {"1": h["nombre"], "X": "Empate", "2": a["nombre"]}
    gh, ga = _num(h.get("score")), _num(a.get("score"))
    real = (gh, ga) if gh is not None and ga is not None else None
    cu = m.get("cuotas") or {}
    casa = cu.get("casa") or "la casa"
    fase = cu.get("vivo") if pron["estado"] == "in" else (cu.get("vivo") or cu.get("pre")) if pron["estado"] == "pre" else None
    filas = []

    # Ganador (fútbol: 1X2; en NBA el ganador ya está en la barra, aquí va el hándicap)
    if pron["futbol"]:
        if pron["estado"] == "post" and real:
            k = pron["fav"]
            pick = "Empate" if k == "X" else f"Ganó {nom[k]}"
            filas.append({"titulo": "Resultado", "pick": f"{pick} {int(gh)}-{int(ga)}", "prob": None, "cuota": "",
                          "detalle": "Partido terminado.", "ofertas": [], "estimada": ""})
        else:
            cp = cuotas_panel(m, pron)
            k = pron["fav"]
            et = casa if cp["real"] else "cuota est."
            ofs = _ofertas(casas, fase, casa, k)
            filas.append({"titulo": "Ganador · 1X2", "pick": "Empate" if k == "X" else f"Gana {nom[k]}", "prob": pron["p"][k],
                          "cuota": f"{et} {_fmt_cuota(cp['c'].get(k))}",
                          "ofertas": ofs, "estimada": "" if ofs else _fmt_cuota(cp["c"].get(k)).replace("—", ""),
                          "detalle": " · ".join(f"{ab[x]} {pct(pron['p'][x])}" for x in "1X2")})
    else:
        sp = _spread_nombrado(m)
        if sp:
            lado, v = sp
            k_nom = "1" if lado == "home" else "2"
            k_otro = "2" if k_nom == "1" else "1"
            if pron["estado"] == "post" and real:
                margen_nom = (gh - ga) if lado == "home" else (ga - gh)
                cubre = margen_nom + v
                txt = "push (justo en la línea)" if cubre == 0 else ("cubrió" if cubre > 0 else "no cubrió")
                filas.append({"titulo": f"Hándicap · {ab[k_nom]} {v:+g}".replace(".", ","), "prob": None, "cuota": "",
                              "pick": f"{ab[k_nom]} {txt}", "detalle": f"{ab[k_nom]} terminó con margen {margen_nom:+g}.",
                              "ofertas": [], "estimada": ""})
            else:
                media, sigma = pron["margen"]          # margen del LOCAL ~ Normal(media, sigma)
                p_nom = (1 - _phi((-v - media) / sigma)) if lado == "home" else _phi((v - media) / sigma)
                fav = "favorito" if v < 0 else "underdog"
                if p_nom >= 0.5:
                    pick, prob = f"{ab[k_nom]} {_num_txt(v) if v < 0 else '+' + _num_txt(v)}", p_nom
                    ofs = _ofertas(casas, None, casa, "spread" + k_nom, v)
                else:
                    pick, prob = f"{ab[k_otro]} {'+' + _num_txt(-v) if v < 0 else _num_txt(-v)}", 1 - p_nom
                    ofs = _ofertas(casas, None, casa, "spread" + k_otro, -v)
                filas.append({"titulo": "Hándicap de puntos", "pick": pick, "prob": prob, "cuota": "", "ofertas": ofs,
                              "estimada": "", "detalle": f"Línea de {casa}: {ab[k_nom]} {v:+g} ({fav})".replace(".", ",")})

    # Total (más / menos): en vivo, la línea que la casa ofrece ahora; si no, la previa
    linea_t = (fase or {}).get("linea_ou") or _num(m.get("linea_total"))
    if linea_t and pron["futbol"] and pron["estado"] == "in" and real and sum(real) > linea_t \
            and not (fase or {}).get("linea_ou"):
        linea_t = sum(real) + 0.5   # la línea previa ya se superó: la siguiente media línea, como hacen las casas en vivo
    if linea_t:
        unidad = "goles" if pron["futbol"] else "puntos"
        lt = _num_txt(linea_t)
        if pron["estado"] == "post" and real:
            tot = int(gh + ga)
            lado = "Más" if tot > linea_t else ("Menos" if tot < linea_t else "Justo en")
            filas.append({"titulo": f"Total de {unidad} · línea {lt}", "prob": None, "cuota": "",
                          "pick": f"Se dio {lado} de {lt}", "detalle": f"Terminó con {tot} {unidad}.", "ofertas": [], "estimada": ""})
        else:
            pm = prob_mas_de(pron, linea_t)
            mas = pm >= 0.5
            c_real = (fase or {}).get("over" if mas else "under") if (fase or {}).get("linea_ou") == linea_t else None
            proy = "" if pron["futbol"] else f" · proyección {round(sum(pron['proy']))} pts"
            filas.append({"titulo": f"Total de {unidad} · línea {lt}", "pick": f"{'Más' if mas else 'Menos'} de {lt} {unidad}",
                          "prob": max(pm, 1 - pm), "cuota": f"{casa} {_fmt_cuota(c_real)}" if c_real else "",
                          "ofertas": _ofertas(casas, fase, casa, "over" if mas else "under", linea_t), "estimada": "",
                          "detalle": f"Más de {lt}: {pct(pm)} · Menos de {lt}: {pct(1 - pm)}{proy}"})
    return filas


def estado_html(m: dict, pron: dict) -> str:
    """Rótulo de estado del bloque: «En vivo · 67'», «Antes del partido · Hoy 20:30» o «Final»."""
    if pron["estado"] == "in":
        if pron["futbol"]:
            minuto = minuto_futbol(m.get("hora"))
            txt = f"En vivo · {minuto}'" if minuto is not None else "En vivo"
        else:
            txt = f"En vivo · {m.get('hora')}" if m.get("hora") else "En vivo"
        return f'<span class="ln2-estado is-vivo"><i></i>{_esc(txt)}</span>'
    if pron["estado"] == "post":
        return '<span class="ln2-estado is-final">Final</span>'
    hora = str(m.get("hora") or "").strip()
    return f'<span class="ln2-estado">Antes del partido{" · " + _esc(hora) if hora else ""}</span>'


def _explicacion(m: dict, pron: dict) -> str:
    if pron["estado"] == "post":
        return "Cómo terminó cada línea."
    if pron["estado"] == "in" and pron["futbol"]:
        gh, ga = _num(m["home"].get("score")), _num(m["away"].get("score"))
        marcador = f"{int(gh)}-{int(ga)}" if gh is not None and ga is not None else "actual"
        if minuto_futbol(m.get("hora")) is None:
            return f"Probabilidades recalculadas con el marcador {marcador} (minuto no informado: se supone el entretiempo)."
        return f"Probabilidades recalculadas con el marcador {marcador} y el minuto de juego."
    if pron["estado"] == "in":
        return "Probabilidades recalculadas con el marcador y el tiempo que queda."
    return "La opción más probable de cada mercado según el modelo ScoreLine, antes de que empiece."


def lineas_html(m: dict, pron: dict, casas: dict | None = None) -> str:
    """Bloque «Línea recomendada» (centro del partido). '' si no hay ninguna línea publicada.

    Cada mercado: la opción recomendada con su probabilidad (número y barra), el reparto de ambas opciones y las cuotas
    de las casas para esa opción (la mejor primero; en vivo, las actuales). Sus estilos (CSS_LINEAS) van en un
    st.markdown APARTE: la app oculta los elementos que contienen <style>."""
    filas = lineas(m, pron, casas)
    if not filas:
        return ""
    en_vivo = pron["estado"] == "in"
    cuerpo = []
    for f in filas:
        prob = (f'<div class="ln2-prob"><b>{pct(f["prob"])}</b><small>probabilidad</small></div>'
                if f["prob"] is not None else "")
        barra = (f'<div class="ln2-barra" role="img" aria-label="Probabilidad {pct(f["prob"])}">'
                 f'<i style="width:{100 * f["prob"]:.1f}%"></i></div>' if f["prob"] is not None else "")
        if pron["estado"] == "post":
            cuotas = ""
        elif f.get("ofertas"):
            chips = "".join(f'<span class="ln2-ct{" es-mejor" if i == 0 else ""}"><em>{_esc(c)}</em><b>{_fmt_cuota(v)}</b></span>'
                            for i, (c, v) in enumerate(f["ofertas"]))
            cuotas = (f'<div class="ln2-cuotas"><span class="ln2-ct-t">{"Cuotas en vivo" if en_vivo else "Cuotas"}</span>'
                      f'{chips}</div>')
        elif f.get("estimada"):
            cuotas = (f'<div class="ln2-cuotas is-vacio">Ninguna casa publica esta cuota{" en vivo" if en_vivo else ""} · '
                      f'estimada <b>{_esc(f["estimada"])}</b></div>')
        else:
            cuotas = f'<div class="ln2-cuotas is-vacio">Ninguna casa publica esta cuota{" en vivo" if en_vivo else ""}.</div>'
        cuerpo.append(f'<div class="ln2-fila"><div class="ln2-merc">{_esc(f["titulo"])}</div>'
                      f'<div class="ln2-main"><div class="ln2-pick">{_esc(f["pick"])}</div>{prob}</div>{barra}'
                      f'<div class="ln2-det">{_esc(f["detalle"])}</div>{cuotas}</div>')
    titulo = "Resultado frente a las líneas" if pron["estado"] == "post" else "Línea recomendada"
    fuentes = "las casas de apuestas" + (" (se actualizan cada minuto y medio)" if casas else "")
    pie = ("Probabilidad: modelo ScoreLine. Cuotas: " + fuentes + ". La mejor cuota va primero. Estimaciones, no garantías · +18"
           if pron["estado"] != "post" else "Modelo ScoreLine frente al resultado final.")
    return (f'<div class="ln2"><div class="ln2-cab"><div><div class="ln2-tit">{titulo}</div>'
            f'<div class="ln2-sub">{_esc(_explicacion(m, pron))}</div></div>{estado_html(m, pron)}</div>'
            f'{"".join(cuerpo)}<div class="ln2-pie">{_esc(pie)}</div></div>')


CSS_LINEAS = """<style>
.ln2 { margin: 12px 0; border-radius: 14px; background: var(--sl-surface, #FFFFFF); border: 1px solid var(--sl-border, #E4E4E7); overflow: hidden; }
.ln2-cab { display: flex; align-items: flex-start; justify-content: space-between; gap: 12px; padding: 14px 18px 12px; border-bottom: 1px solid var(--sl-border, #E4E4E7); }
.ln2-tit { font-size: 1rem; font-weight: 700; letter-spacing: -.01em; color: var(--sl-text, #18181B); }
.ln2-sub { margin-top: 2px; font-size: .78rem; line-height: 1.4; color: var(--sl-muted, #71717A); }
.ln2-estado { flex: none; display: inline-flex; align-items: center; gap: 6px; padding: 4px 10px; border-radius: 999px; font-size: .72rem; font-weight: 700;
  letter-spacing: .02em; white-space: nowrap; color: var(--sl-text-2, #3F3F46); background: var(--sl-hover, #F4F4F5); border: 1px solid var(--sl-border, #E4E4E7); }
.ln2-estado.is-vivo { color: var(--sl-live, #DC2626); background: var(--sl-live-soft, #FEF2F2); border-color: transparent; }
.ln2-estado.is-vivo i { width: 7px; height: 7px; border-radius: 50%; background: currentColor; animation: ln2-pulso 1.6s ease-in-out infinite; }
.ln2-estado.is-final { color: var(--sl-muted, #71717A); }
@keyframes ln2-pulso { 50% { opacity: .35; } }
.ln2-fila { padding: 14px 18px; border-bottom: 1px solid var(--sl-border, #E4E4E7); }
.ln2-merc { font-size: .7rem; font-weight: 700; letter-spacing: .07em; text-transform: uppercase; color: var(--sl-muted, #71717A); }
.ln2-main { display: flex; align-items: flex-end; justify-content: space-between; gap: 12px; margin-top: 4px; }
.ln2-pick { font-size: 1.08rem; font-weight: 700; letter-spacing: -.01em; color: var(--sl-text, #18181B); }
.ln2-prob { flex: none; text-align: right; line-height: 1; }
.ln2-prob b { display: block; font-size: 1.35rem; font-weight: 750; letter-spacing: -.02em; color: var(--sl-text, #18181B); font-variant-numeric: tabular-nums; }
.ln2-prob small { font-size: .66rem; color: var(--sl-muted, #71717A); }
.ln2-barra { height: 6px; margin-top: 10px; border-radius: 999px; background: var(--sl-hover, #F4F4F5); overflow: hidden; }
.ln2-barra i { display: block; height: 100%; border-radius: 999px; background: var(--sl-accent, #4F46E5); }
.ln2-det { margin-top: 8px; font-size: .78rem; color: var(--sl-muted, #71717A); font-variant-numeric: tabular-nums; }
.ln2-cuotas { display: flex; flex-wrap: wrap; align-items: center; gap: 6px; margin-top: 10px; }
.ln2-ct-t { font-size: .7rem; font-weight: 600; color: var(--sl-muted, #71717A); margin-right: 2px; }
.ln2-ct { display: inline-flex; align-items: baseline; gap: 6px; padding: 4px 10px; border-radius: 8px; border: 1px solid var(--sl-border, #E4E4E7);
  background: var(--sl-surface-2, #FAFAFA); font-variant-numeric: tabular-nums; }
.ln2-ct em { font-style: normal; font-size: .72rem; color: var(--sl-muted, #71717A); }
.ln2-ct b { font-size: .86rem; font-weight: 700; color: var(--sl-text, #18181B); }
.ln2-ct.es-mejor { border-color: var(--sl-win, #15803D); }
.ln2-ct.es-mejor::before { content: "Mejor"; font-size: .62rem; font-weight: 700; letter-spacing: .04em; text-transform: uppercase; color: var(--sl-win, #15803D); }
.ln2-cuotas.is-vacio { font-size: .76rem; color: var(--sl-muted, #71717A); }
.ln2-cuotas.is-vacio b { color: var(--sl-text-2, #3F3F46); font-variant-numeric: tabular-nums; }
.ln2-pie { padding: 10px 18px 12px; font-size: .7rem; line-height: 1.45; color: var(--sl-faint, #A1A1AA); }
@media (prefers-reduced-motion: reduce) { .ln2-estado.is-vivo i { animation: none; } }
</style>"""


# ================================================================ barra de la tarjeta
def barra_html(m: dict, pron: dict) -> str:
    """Barra de probabilidades para la tarjeta «Partido del día» (3 tramos en fútbol, 2 en NBA)."""
    h_ab = _esc((m["home"].get("abrev") or m["home"]["nombre"][:3]).upper())
    a_ab = _esc((m["away"].get("abrev") or m["away"]["nombre"][:3]).upper())
    p = pron["p"]
    # Cada tramo con su color (local índigo, empate gris, visita naranja) y un punto del mismo color junto a su rótulo.
    # Los tramos de 0 % no se dibujan: dejaban una astilla de color en el borde.
    def tramo(clase: str, prob: float) -> str:
        return f'<div class="{clase}" style="width:{100 * prob:.1f}%"></div>' if prob >= 0.005 else ""
    local = f'<span><i class="sl-prob-dot is-home"></i><small>{h_ab}</small> {pct(p["1"])}</span>'
    visita = f'<span>{pct(p["2"])} <small>{a_ab}</small><i class="sl-prob-dot is-away"></i></span>'
    if pron["futbol"]:
        etiquetas = f'{local}<span class="sl-prob-title"><i class="sl-prob-dot is-draw"></i>Empate {pct(p["X"])}</span>{visita}'
        tramos = tramo("sl-prob-home", p["1"]) + tramo("sl-prob-draw", p["X"]) + tramo("sl-prob-away", p["2"])
    else:
        etiquetas = f'{local}<span class="sl-prob-title">Prob. de victoria</span>{visita}'
        tramos = tramo("sl-prob-home", p["1"]) + tramo("sl-prob-away", p["2"])
    return (f'<div class="sl-prob-wrap potd-prob"><div class="sl-prob-labels">{etiquetas}</div>'
            f'<div class="sl-prob-bar">{tramos}</div></div>')


# ================================================================ panel al votar
def _escudo(t: dict) -> str:
    if t.get("logo"):
        return f'<img src="{_esc(t["logo"], quote=True)}" alt="">'
    return f'<b>{_esc((t.get("abrev") or t.get("nombre") or "?")[:3].upper())}</b>'


def _veredicto(voto: str, pron: dict, nombres: dict) -> str:
    """Frase que compara el voto con el modelo (o con el resultado, si el partido ya terminó)."""
    p, fav = pron["p"], pron["fav"]
    res = lambda k: "empate" if k == "X" else f"victoria de {nombres[k]}"   # noqa: E731
    if pron["estado"] == "post":
        if voto == fav:
            return f'<div class="pp-ver is-ok"><b>✓ Acertaste.</b> El partido terminó en {_esc(res(fav))}.</div>'
        return f'<div class="pp-ver is-no"><b>✕ No se dio.</b> El partido terminó en {_esc(res(fav))}.</div>'
    if voto == fav:
        return (f'<div class="pp-ver is-ok"><b>Coincides con ScoreLine.</b> La {_esc(res(voto))} es lo más probable '
                f'({pct(p[voto])}).</div>'.replace("La empate", "El empate"))
    return (f'<div class="pp-ver is-contra"><b>Vas contra la corriente.</b> El modelo le da {pct(p[voto])} a la '
            f'{_esc(res(voto))}; lo más probable es la {_esc(res(fav))} ({pct(p[fav])}).</div>'
            .replace("a la empate", "al empate").replace("es la empate", "es el empate"))


def _texto_cuotas(cuotas: dict, cortos: dict, pron: dict) -> str:
    if pron["estado"] == "post":
        return ""
    casa = _esc(cuotas["casa"])
    if cuotas["real"]:
        cuando = "en vivo" if pron["estado"] == "in" else "antes del partido"
        merc = " · ".join(f"{_esc(cortos[k])} {pct(v)}" for k, v in (cuotas["mercado"] or {}).items())
        return (f'<b>Cuotas:</b> las de {casa} {cuando}, vía ESPN (se actualizan cada minuto; tu casa puede diferir un '
                f'poco). Sin su margen ({round(100 * (cuotas["margen"] or 0))} %), el mercado da {merc}.')
    return (f'<b>Cuotas estimadas:</b> ESPN no publica cuotas de {casa} para este momento del partido, así que se '
            f'calculan con la probabilidad del modelo y un margen de casa de {round(100 * cuotas["margen"])} %. '
            f'Compáralas con las de tu casa: si la tuya paga más, el modelo ve valor.')


def panel_html(m: dict, pron: dict, voto: str, es_pro: bool) -> str:
    h, a = m["home"], m["away"]
    nombres = {"1": h["nombre"], "X": "Empate", "2": a["nombre"]}
    cortos = {"1": (h.get("abrev") or h["nombre"][:3]).upper(), "X": "Empate", "2": (a.get("abrev") or a["nombre"][:3]).upper()}
    marcador = (f'{_esc(str(h.get("score")))} - {_esc(str(a.get("score")))}' if m.get("state") in ("in", "post") else "vs")
    estado = {"in": f'<span class="pp-live"><i></i>En vivo · {_esc(m.get("hora", ""))}</span>',
              "post": '<span class="pp-fin">Finalizado</span>'}.get(m.get("state"), f'<span class="pp-pre">{_esc(m.get("hora", ""))}</span>')
    cab = (f'<div class="pp-head"><div class="pp-eq">{_escudo(h)}<span>{_esc(h["nombre"])}</span></div>'
           f'<div class="pp-mid"><strong>{marcador}</strong>{estado}<small>{_esc(m.get("liga", ""))}</small></div>'
           f'<div class="pp-eq">{_escudo(a)}<span>{_esc(a["nombre"])}</span></div></div>')
    p = pron["p"]
    opciones = ["1", "X", "2"] if pron["futbol"] else ["1", "2"]
    cuotas = cuotas_panel(m, pron)
    etiqueta_cuota = _esc(cuotas["casa"]) if cuotas["real"] else "Cuota est."
    if pron["estado"] == "post":
        etiqueta_cuota, cuotas["c"] = "Cuota", {}
    tarjetas = []
    for k in opciones:
        etiquetas = ""
        if k == voto:
            etiquetas += '<em class="is-voto">Tu voto</em>'
        if k == pron["fav"] and pron["estado"] != "post":
            etiquetas += '<em class="is-fav">Favorito</em>'
        tarjetas.append(
            f'<div class="pp-op{" is-voto" if k == voto else ""}{" is-fav" if k == pron["fav"] else ""}">'
            f'<div class="pp-op-top"><span>{_esc(cortos[k])}</span><div>{etiquetas}</div></div>'
            f'<strong>{pct(p[k])}</strong><div class="pp-op-bar"><i style="width:{100 * p[k]:.1f}%"></i></div>'
            f'<small>{etiqueta_cuota} <b>{_fmt_cuota(cuotas["c"].get(k))}</b></small></div>')
    bloque = f'<div class="pp-ops n{len(opciones)}">{"".join(tarjetas)}</div>'

    import planes
    if pron["futbol"]:
        if es_pro:
            chips = "".join(f'<span class="pp-chip"><b>{hh}-{aa}</b>{pct(pp)}</span>' for hh, aa, pp in pron["marcadores"])
            extra = (f'<div class="pp-sec"><h5>Marcadores más probables</h5><div class="pp-chips">{chips}</div></div>'
                     f'<div class="pp-sec pp-mk"><div><span>Más de 2,5 goles</span><b>{pct(pron["over25"])}</b></div>'
                     f'<div><span>Ambos anotan</span><b>{pct(pron["btts"])}</b></div></div>')
        elif not planes.promocionar():
            extra = ""   # sin promoción del Pro: el usuario gratis no ve el bloque bloqueado
        else:   # sin los números en el HTML: el desenfoque no se puede saltar mirando el código
            chips = "".join(f'<span class="pp-chip"><b>{x}</b>··%</span>' for x in ("1-0", "1-1", "2-1", "0-0", "2-0"))
            extra = (f'<div class="pp-sec pp-lock"><h5>Marcadores más probables · Más de 2,5 · Ambos anotan</h5>'
                     f'<div class="pp-chips pp-blur">{chips}</div><div class="pp-lock-tag">✦ Pro</div></div>')
    else:
        ph_, pa_ = pron["proy"]
        extra = (f'<div class="pp-sec pp-mk"><div><span>Marcador proyectado</span><b>{round(ph_)} - {round(pa_)}</b></div>'
                 f'<div><span>Total proyectado</span><b>{round(ph_ + pa_)}</b></div>'
                 f'<div><span>Margen esperado</span><b>{_esc(cortos["1"] if ph_ >= pa_ else cortos["2"])} por '
                 f'{max(1, abs(round(ph_ - pa_)))}</b></div></div>')
    return (f'<div class="pp">{cab}{_veredicto(voto, pron, nombres)}{bloque}{extra}'
            f'<div class="pp-fuente"><b>Cómo lo calculamos:</b> {_esc(pron["fuente"])} {_texto_cuotas(cuotas, cortos, pron)}</div>'
            f'<div class="pp-pie">Probabilidades estimadas, no garantías · +18</div></div>')


@st.dialog("Pronóstico ScoreLine", width="large")
def abrir(m: dict) -> None:
    import planes
    st.markdown(CSS, unsafe_allow_html=True)
    pron = calcular(m)
    opciones = ["1", "X", "2"] if pron["futbol"] else ["1", "2"]
    nombres = {"1": (m["home"].get("abrev") or m["home"]["nombre"][:3]).upper(), "X": "Empate",
               "2": (m["away"].get("abrev") or m["away"]["nombre"][:3]).upper()}
    if st.session_state.get("potd_voto") not in opciones:
        st.session_state["potd_voto"] = pron["fav"]
    st.session_state.setdefault("pp_voto", st.session_state["potd_voto"])
    if st.session_state["pp_voto"] not in opciones:
        st.session_state["pp_voto"] = st.session_state["potd_voto"]
    voto = st.segmented_control("Tu pronóstico", opciones, key="pp_voto", format_func=nombres.get,
                                label_visibility="collapsed") or st.session_state["potd_voto"]
    st.session_state["potd_voto"] = voto   # cambiar el voto aquí lo cambia también en la tarjeta
    es_pro = planes.es_pro()
    st.markdown(panel_html(m, pron, voto, es_pro), unsafe_allow_html=True)
    if pron["futbol"] and not es_pro and planes.promocionar():
        if st.button("✦ Ver marcadores y mercados con Pro", key="pp_pro", use_container_width=True):
            st.session_state["_abrir_modal_pro"] = "Marcadores más probables y mercados de goles del pronóstico ScoreLine."
            st.rerun()


CSS = """
<style>
html body [class*="st-key-pp_voto"], html body [class*="st-key-pp_voto"] [data-testid="stButtonGroup"],
html body [class*="st-key-pp_voto"] [role="radiogroup"] { width: 100% !important; max-width: 100% !important; display: flex !important; }
html body [class*="st-key-pp_voto"] [role="radiogroup"] > button { flex: 1 1 0 !important; min-width: 0 !important; max-width: none !important;
  justify-content: center !important; min-height: 40px !important; font-weight: 600 !important; }
html body [class*="st-key-pp_voto"] [role="radiogroup"] > button :is(p, div, span) { overflow: visible !important;
  text-overflow: clip !important; white-space: nowrap !important; max-width: none !important; }
.pp { margin-top: 4px; }
.pp-head { display: grid; grid-template-columns: 1fr auto 1fr; align-items: center; gap: 10px; padding: 14px; border-radius: 14px;
  background: linear-gradient(135deg, #F5F3FF, #FFFFFF 60%); border: 1px solid #E0E7FF; }
.pp-eq { display: flex; flex-direction: column; align-items: center; gap: 6px; text-align: center; min-width: 0; }
.pp-eq img { width: 48px; height: 48px; object-fit: contain; filter: drop-shadow(0 6px 8px rgba(9, 9, 11, .12)); }
.pp-eq b { width: 48px; height: 48px; border-radius: 50%; display: grid; place-items: center; background: #EEF2FF; color: #4338CA; }
.pp-eq span { font-weight: 700; color: #18181B; font-size: .9rem; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-width: 100%; }
.pp-mid { display: flex; flex-direction: column; align-items: center; gap: 4px; }
.pp-mid strong { font-size: 1.7rem; font-weight: 800; color: #18181B; letter-spacing: -.02em; font-variant-numeric: tabular-nums; }
.pp-mid small { color: #A1A1AA; font-size: .7rem; }
.pp-live, .pp-fin, .pp-pre { font-size: .7rem; font-weight: 700; padding: 2px 8px; border-radius: 999px; }
.pp-live { color: #DC2626; background: #FEF2F2; display: inline-flex; align-items: center; gap: 5px; }
.pp-live i { width: 6px; height: 6px; border-radius: 50%; background: currentColor; animation: pp-pulso 1.4s ease-in-out infinite; }
@keyframes pp-pulso { 50% { opacity: .3; } }
.pp-fin { color: #52525B; background: #F4F4F5; } .pp-pre { color: #4F46E5; background: #EEF2FF; }
.pp-ver { margin: 12px 0; padding: 10px 12px; border-radius: 10px; font-size: .84rem; line-height: 1.4; }
.pp-ver.is-ok { background: #F0FDF4; color: #166534; border: 1px solid #BBF7D0; }
.pp-ver.is-contra { background: #FFFBEB; color: #92400E; border: 1px solid #FDE68A; }
.pp-ver.is-no { background: #FEF2F2; color: #991B1B; border: 1px solid #FECACA; }
.pp-ops { display: grid; gap: 10px; }
.pp-ops.n3 { grid-template-columns: repeat(3, minmax(0, 1fr)); } .pp-ops.n2 { grid-template-columns: repeat(2, minmax(0, 1fr)); }
.pp-op { position: relative; padding: 12px; border-radius: 12px; border: 1px solid #E4E4E7; background: #FFFFFF; transition: all .2s ease; }
.pp-op.is-voto { border-color: #6366F1; box-shadow: 0 0 0 3px rgba(99, 102, 241, .15), 0 10px 24px -14px rgba(79, 70, 229, .6); }
.pp-op-top { display: flex; justify-content: space-between; align-items: center; gap: 4px; min-height: 20px; }
.pp-op-top > span { font-size: .78rem; font-weight: 700; color: #52525B; letter-spacing: .02em; }
.pp-op-top em { font-style: normal; font-size: .6rem; font-weight: 800; padding: 2px 6px; border-radius: 999px; margin-left: 3px; }
.pp-op-top em.is-voto { background: #EEF2FF; color: #4338CA; } .pp-op-top em.is-fav { background: #FEF3C7; color: #92400E; }
.pp-op strong { display: block; margin: 6px 0 6px; font-size: 1.9rem; line-height: 1; font-weight: 800; color: #18181B;
  font-variant-numeric: tabular-nums; letter-spacing: -.03em; }
.pp-op.is-fav strong { color: #4F46E5; }
.pp-op-bar { height: 6px; border-radius: 999px; background: #F4F4F5; overflow: hidden; }
.pp-op-bar i { display: block; height: 100%; border-radius: 999px; background: linear-gradient(90deg, #6366F1, #8B5CF6); }
.pp-op small { display: block; margin-top: 8px; color: #71717A; font-size: .72rem; }
.pp-op small b { color: #18181B; }
.pp-sec { position: relative; margin-top: 14px; padding: 12px; border-radius: 12px; border: 1px solid #E4E4E7; background: #FAFAFA; }
.pp-sec h5 { margin: 0 0 8px !important; padding: 0 !important; font-size: .74rem !important; font-weight: 700 !important;
  letter-spacing: .05em; text-transform: uppercase; color: #71717A !important; }
.pp-chips { display: flex; flex-wrap: wrap; gap: 6px; }
.pp-chip { display: inline-flex; align-items: center; gap: 6px; padding: 5px 10px; border-radius: 8px; background: #FFFFFF;
  border: 1px solid #E4E4E7; font-size: .78rem; color: #52525B; font-variant-numeric: tabular-nums; }
.pp-chip b { color: #18181B; }
.pp-mk { display: grid; grid-template-columns: repeat(auto-fit, minmax(140px, 1fr)); gap: 10px; }
.pp-mk > div { display: flex; flex-direction: column; gap: 2px; }
.pp-mk span { color: #71717A; font-size: .74rem; } .pp-mk b { color: #18181B; font-size: 1.15rem; font-variant-numeric: tabular-nums; }
.pp-blur { filter: blur(4px); user-select: none; }
.pp-lock h5 { padding-right: 64px !important; }   /* el título no queda bajo la etiqueta «✦ Pro» */
.pp-lock-tag { position: absolute; right: 12px; top: 10px; padding: 2px 8px; border-radius: 999px; font-size: .66rem; font-weight: 800;
  background: linear-gradient(135deg, #F8E7AE, #E7BE62 45%, #B98A32); color: #241A06; }
.pp-fuente { margin-top: 12px; color: #71717A; font-size: .74rem; line-height: 1.45; }
.pp-pie { margin-top: 6px; color: #A1A1AA; font-size: .68rem; text-align: center; }
[class*="st-key-pp_pro"] button { background: linear-gradient(135deg, #1D1912, #0B0A08) !important; color: #F3DC97 !important;
  -webkit-text-fill-color: #F3DC97 !important; border: 1px solid rgba(231, 190, 98, .6) !important; font-weight: 700 !important; }
[class*="st-key-pp_pro"] button :is(p, span, div) { color: inherit !important; -webkit-text-fill-color: inherit !important; }
@media (max-width: 640px) {
  .pp-ops.n3 { gap: 6px; } .pp-op { padding: 10px 8px; } .pp-op strong { font-size: 1.45rem; }
  .pp-op-top { flex-direction: column; align-items: flex-start; } .pp-op-top em { margin: 2px 0 0; }
  .pp-op small { font-size: .64rem; }
  .pp-mid strong { font-size: 1.35rem; } .pp-eq img { width: 38px; height: 38px; }
}
</style>
"""
