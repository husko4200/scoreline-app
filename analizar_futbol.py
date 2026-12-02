"""Rachas › Fútbol › Analizar: busca en las ligas principales (todas a la vez) la mejor racha del tipo que pida el
usuario y la compara con la cuota de la casa para el próximo partido de ese equipo.

Rachas: equipo ganador o perdedor y, con «más» o «menos», tarjetas, córners, tiros a puerta, remates totales, fueras de
juego, faltas, atajadas del arquero y saques de puerta. En el menú, cada estadística es una sola opción y al pasar el
mouse (o tocarla) se abre un mini menú: «Equipo con más …» / «Equipo con menos …». Cada estadística se mide «del equipo»
(individual) o «del partido» (general: los dos equipos sumados) contra una línea (p. ej. más de 4,5 córners).

Datos (ESPN, partidos de liga de los últimos ~13 meses, para llegar a los últimos 25 de cada equipo). Para no saturar a
ESPN (con muchas consultas seguidas responde 403 por un rato):
  · tarjetas: salen de los eventos del scoreboard (sin pedir cada partido); el resumen solo si faltan;
  · resúmenes: solo de los partidos que faltan, de a pocos en paralelo, con tope por búsqueda y guardados en disco
    (.cache_box/af_resumenes.json: un partido terminado no cambia, se pide una sola vez);
  · marcador, córners, tiros, tiros a puerta y faltas vienen en el scoreboard mensual de la liga (una consulta por mes);
  · tarjetas, fueras de juego, atajadas y tiros bloqueados, en el resumen de cada partido (se piden solo si hacen falta);
  · saques de puerta: ESPN no los publica. Se estiman con los remates del rival que no fueron al arco ni fueron
    bloqueados (casi todos terminan en saque de puerta). La app lo dice donde se muestran.

Rentabilidad: probabilidad ScoreLine = (veces que se cumplió + K · probabilidad del mercado sin margen) / (partidos + K).
Valor esperado = probabilidad × cuota − 1. Sin cuota publicada se informa la cuota mínima desde la que conviene.
"""
from __future__ import annotations

import datetime as _dt
import json
import os
import threading
from concurrent.futures import ThreadPoolExecutor
from html import escape as _esc

import streamlit as st

LIGAS = {"eng.1": "Premier League", "esp.1": "LaLiga", "ger.1": "Bundesliga", "ita.1": "Serie A", "fra.1": "Ligue 1",
         "chi.1": "Liga Chilena", "arg.1": "Liga Argentina", "bra.1": "Brasileirão"}

# clave → etiqueta, estadística, sentido, líneas por defecto (equipo, partido), unidad, ¿necesita el resumen del partido?
# Las líneas de «menos» van un punto sobre las de «más» (cerca del promedio de cada estadística).
MERCADOS = {
    "gana":           {"etiqueta": "Equipo ganador", "est": "RES", "sentido": "mas", "lineas": None, "unidad": "victorias", "resumen": False},
    "pierde":         {"etiqueta": "Equipo perdedor", "est": "RES", "sentido": "menos", "lineas": None, "unidad": "derrotas", "resumen": False},
    "tarj_mas":       {"etiqueta": "Más tarjetas", "est": "TA", "sentido": "mas", "lineas": (1.5, 3.5), "unidad": "tarjetas", "resumen": True},
    "tarj_menos":     {"etiqueta": "Menos tarjetas", "est": "TA", "sentido": "menos", "lineas": (2.5, 4.5), "unidad": "tarjetas", "resumen": True},
    "corn_mas":       {"etiqueta": "Más córners", "est": "CO", "sentido": "mas", "lineas": (4.5, 9.5), "unidad": "córners", "resumen": False},
    "corn_menos":     {"etiqueta": "Menos córners", "est": "CO", "sentido": "menos", "lineas": (5.5, 10.5), "unidad": "córners", "resumen": False},
    "tp":             {"etiqueta": "Más tiros a puerta", "est": "TP", "sentido": "mas", "lineas": (4.5, 8.5), "unidad": "tiros a puerta", "resumen": False},
    "tp_menos":       {"etiqueta": "Menos tiros a puerta", "est": "TP", "sentido": "menos", "lineas": (5.5, 9.5), "unidad": "tiros a puerta", "resumen": False},
    "tiros":          {"etiqueta": "Más remates totales", "est": "TI", "sentido": "mas", "lineas": (12.5, 23.5), "unidad": "remates", "resumen": False},
    "tiros_menos":    {"etiqueta": "Menos remates totales", "est": "TI", "sentido": "menos", "lineas": (13.5, 24.5), "unidad": "remates", "resumen": False},
    "off":            {"etiqueta": "Más fueras de juego", "est": "OF", "sentido": "mas", "lineas": (1.5, 3.5), "unidad": "fueras de juego", "resumen": True},
    "off_menos":      {"etiqueta": "Menos fueras de juego", "est": "OF", "sentido": "menos", "lineas": (2.5, 4.5), "unidad": "fueras de juego", "resumen": True},
    "faltas":         {"etiqueta": "Más faltas", "est": "FA", "sentido": "mas", "lineas": (11.5, 22.5), "unidad": "faltas", "resumen": False},
    "faltas_menos":   {"etiqueta": "Menos faltas", "est": "FA", "sentido": "menos", "lineas": (12.5, 23.5), "unidad": "faltas", "resumen": False},
    "atajadas":       {"etiqueta": "Más atajadas del arquero", "est": "AT", "sentido": "mas", "lineas": (2.5, 5.5), "unidad": "atajadas", "resumen": True},
    "atajadas_menos": {"etiqueta": "Menos atajadas del arquero", "est": "AT", "sentido": "menos", "lineas": (3.5, 6.5), "unidad": "atajadas", "resumen": True},
    "saques":         {"etiqueta": "Más saques de puerta", "est": "SP", "sentido": "mas", "lineas": (6.5, 13.5), "unidad": "saques de puerta", "resumen": True},
    "saques_menos":   {"etiqueta": "Menos saques de puerta", "est": "SP", "sentido": "menos", "lineas": (7.5, 14.5), "unidad": "saques de puerta", "resumen": True},
}
# Cómo se eligen en el menú: «Equipo ganador» y «Equipo perdedor» sueltos; el resto, una opción por estadística con un
# mini menú «Equipo con más …» / «Equipo con menos …».
SUELTOS = ("gana", "pierde")
GRUPOS = {"Tarjetas": ("tarj_mas", "tarj_menos"), "Córners": ("corn_mas", "corn_menos"),
          "Tiros a puerta": ("tp", "tp_menos"), "Remates totales": ("tiros", "tiros_menos"),
          "Fueras de juego": ("off", "off_menos"), "Faltas": ("faltas", "faltas_menos"),
          "Atajadas del arquero": ("atajadas", "atajadas_menos"), "Saques de puerta": ("saques", "saques_menos")}
ALCANCES = {"equipo": "Del equipo (individual)", "partido": "Del partido (general)"}
PARTIDOS_OPCIONES = [5, 10, 15, 20, 25]
PARTIDOS_DEFECTO = 10
MIN_PARTIDOS = 4
K_MERCADO = 8          # peso del mercado, en «partidos», al estimar la probabilidad (con pocos partidos manda la casa;
                       # además compensa que el elegido es el mejor de toda la liga, que tiende a exagerar su racha)
UMBRAL_VALOR = 0.03    # ±3 % de valor esperado separa «rentable», «ajustada» y «no rentable»
MAX_RESUMENES = 300    # resúmenes nuevos por búsqueda (los más recientes primero); el resto, en la siguiente
HILOS_RESUMEN = 6      # resúmenes en paralelo
DIAS = 400             # ~13 meses: alcanza para los últimos 25 partidos de liga de cada equipo (pasa a la temporada anterior)
ACTIVO_DIAS = 45       # un equipo cuyo último partido en la liga es 45 días más viejo que el último de la liga ya no está
                       # en ella (descendió): no entra al ranking con una racha de la temporada pasada

_SB_STATS = {"wonCorners": "CO", "shotsOnTarget": "TP", "totalShots": "TI", "foulsCommitted": "FA"}
_RES_STATS = {"yellowCards": "AM", "redCards": "RO", "offsides": "OF", "saves": "AT", "blockedShots": "BL",
              "totalShots": "TI", "shotsOnTarget": "TP", "wonCorners": "CO", "foulsCommitted": "FA"}
_SCOREBOARD = "https://site.api.espn.com/apis/site/v2/sports/soccer/{slug}/scoreboard"
_RESUMEN = "https://site.api.espn.com/apis/site/v2/sports/soccer/{slug}/summary"
_ODDS = "https://sports.core.api.espn.com/v2/sports/soccer/leagues/{slug}/events/{e}/competitions/{e}/odds"


# ================================================================ lógica pura
def _f(v) -> float | None:
    if isinstance(v, dict):
        v = v.get("value", v.get("displayValue"))
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def _n(x, dec: int = 1) -> str:
    """Número con coma decimal y sin ceros sobrantes (7 → «7», 4.5 → «4,5»)."""
    return f"{round(x, dec):g}".replace(".", ",")


def _cuota(c: float) -> str:
    return f"{c:.2f}".replace(".", ",")


def texto_menu(clave: str) -> str:
    """«Equipo con más tarjetas», «Equipo con menos córners»… (las opciones sueltas, tal cual)."""
    mk = MERCADOS[clave]
    if clave in SUELTOS:
        return mk["etiqueta"]
    return f"Equipo con {'más' if mk['sentido'] == 'mas' else 'menos'} {mk['unidad']}"


def grupo_de(clave: str) -> str | None:
    return next((g for g, claves in GRUPOS.items() if clave in claves), None)


def racha_actual(oks: list[bool]) -> int:
    n = 0
    for ok in reversed(oks):
        if not ok:
            break
        n += 1
    return n


def valor(row: dict, est: str, alcance: str) -> float | None:
    """Valor de la estadística `est` en un partido: del equipo o del partido (los dos sumados). None si falta el dato."""
    def de(lado: str):
        s, otro = row[lado], row["rv" if lado == "yo" else "yo"]
        if est == "TA":    # tarjetas: amarillas + rojas
            return None if s.get("AM") is None else s["AM"] + (s.get("RO") or 0)
        if est == "SP":    # saques de puerta propios ≈ remates del rival que no fueron al arco ni fueron bloqueados
            ti, tp, bl = otro.get("TI"), otro.get("TP"), otro.get("BL")
            return None if None in (ti, tp, bl) else max(0.0, ti - tp - bl)
        return s.get(est)
    a = de("yo")
    if alcance == "equipo" or a is None:
        return a
    b = de("rv")
    return None if b is None else a + b


def evaluar(rows: list[dict], mercado: str, alcance: str, linea: float | None, n: int) -> dict | None:
    """Racha actual, aciertos y promedio de los últimos `n` partidos con dato (del más antiguo al más reciente)."""
    mk = MERCADOS[mercado]
    if mk["est"] == "RES":
        usados = rows[-n:]
        vals = [r["gf"] - r["gc"] for r in usados]
        oks = [v > 0 if mk["sentido"] == "mas" else v < 0 for v in vals]
    else:
        pares = [(r, valor(r, mk["est"], alcance)) for r in rows]
        pares = [(r, v) for r, v in pares if v is not None][-n:]
        usados, vals = [r for r, _ in pares], [v for _, v in pares]
        oks = [v > linea if mk["sentido"] == "mas" else v < linea for v in vals]
    if len(vals) < MIN_PARTIDOS:
        return None
    return {"racha": racha_actual(oks), "hits": sum(oks), "n": len(vals), "prom": sum(vals) / len(vals),
            "vals": vals, "oks": oks, "rows": usados}


def ranking(equipos: dict[str, dict], mercado: str, alcance: str, linea: float | None, n: int) -> list[dict]:
    """Equipos ordenados por la racha pedida: racha actual, después % de aciertos y después el promedio."""
    out = []
    for tid, d in equipos.items():
        ev = evaluar(d["rows"], mercado, alcance, linea, n)
        if ev:
            out.append(dict(ev, tid=tid, eq=d["eq"], liga=d.get("liga")))
    menos = MERCADOS[mercado]["sentido"] == "menos"
    out.sort(key=lambda x: (-x["racha"], -x["hits"] / x["n"], x["prom"] if menos else -x["prom"]))
    return out


def probabilidad(hits: int, n: int, p_mercado: float | None = None) -> float:
    """Con cuota: los aciertos recientes, arrastrados hacia la probabilidad del mercado sin margen (K partidos de
    peso). Sin cuota: regla de Laplace, que nunca da 0 % ni 100 % con pocos partidos."""
    if p_mercado is not None:
        return (hits + K_MERCADO * p_mercado) / (n + K_MERCADO)
    return (hits + 1) / (n + 2)


def veredicto(valor_esperado: float) -> str:
    if valor_esperado >= UMBRAL_VALOR:
        return "rentable"
    return "ajustada" if valor_esperado > -UMBRAL_VALOR else "no"


def lineas_corners(items: list[dict]) -> dict:
    """Córners de la casa desde los propBets de ESPN: {"partido": {línea: (más, menos)}, "equipo": {id: {línea: …}}}.

    Cada línea viene dos veces y sin etiqueta. Normalmente primero el «Más» y después el «Menos»; se confirma con la
    forma del mercado: la cuota del «Más» sube cuando sube la línea. Si en ese grupo baja, el orden está invertido."""
    grupos: dict = {}
    for i in items:
        tipo = (i.get("type") or {}).get("name")
        if tipo not in ("Total Corners", "Team Total Corners"):
            continue
        cur = i.get("current") or {}
        linea = _f((cur.get("target") or {}).get("value"))
        precio = _f((cur.get("over") or {}).get("decimal")) or _f(((i.get("odds") or {}).get("decimal") or {}).get("value"))
        if linea is None or not precio or precio < 1.01:
            continue
        if tipo == "Total Corners":
            clave = ("partido", "")
        else:
            ref = str((i.get("team") or {}).get("$ref") or "")
            tid = ref.split("/teams/")[-1].split("?")[0] if "/teams/" in ref else ""
            if not tid:
                continue
            clave = ("equipo", tid)
        grupos.setdefault(clave, {}).setdefault(linea, []).append(precio)
    out: dict = {"partido": {}, "equipo": {}}
    for (tipo, tid), por_linea in grupos.items():
        pares = {ln: (ps[0], ps[1]) for ln, ps in por_linea.items() if len(ps) == 2}
        orden = sorted(pares)
        sube = sum(1 for a, b in zip(orden, orden[1:]) if pares[b][0] > pares[a][0])
        baja = sum(1 for a, b in zip(orden, orden[1:]) if pares[b][0] < pares[a][0])
        if baja > sube:
            pares = {ln: (u, o) for ln, (o, u) in pares.items()}
        if tipo == "partido":
            out["partido"] = pares
        else:
            out["equipo"][tid] = pares
    return out


def elegir_linea(pares: dict[float, tuple], linea: float) -> float | None:
    """La línea de la casa igual a la pedida o, si no está, la más cercana (a igual distancia, la más pareja)."""
    if not pares:
        return None
    return min(pares, key=lambda ln: (abs(ln - linea), abs(pares[ln][0] - pares[ln][1])))


# ================================================================ datos (ESPN)
def _get(url: str, params: dict | None = None, timeout: int = 12):
    from common import get_json
    try:
        return get_json(url, params=params, timeout=timeout, retries=1)
    except Exception:  # noqa: BLE001
        return None


def _equipo(c: dict) -> dict:
    t = c.get("team") or {}
    tid = str(t.get("id") or "")
    return {"id": tid, "nombre": t.get("displayName") or t.get("name") or "?",
            "corto": t.get("shortDisplayName") or t.get("displayName") or "?", "abbr": t.get("abbreviation") or "",
            "logo": t.get("logo") or f"https://a.espncdn.com/i/teamlogos/soccer/500/{tid}.png"}


def _scoreboard_mes(slug: str, mes: str) -> list[dict]:
    import football_recientes as fr

    def pedir():
        js = _get(_SCOREBOARD.format(slug=slug), {"dates": mes, "limit": 400})
        if js is None:
            return None
        out = []
        for e in js.get("events") or []:
            comp = (e.get("competitions") or [{}])[0]
            tipo = (comp.get("status") or e.get("status") or {}).get("type") or {}
            cs = comp.get("competitors") or []
            loc = next((c for c in cs if c.get("homeAway") == "home"), None)
            vis = next((c for c in cs if c.get("homeAway") == "away"), None)
            if not loc or not vis:
                continue
            terminado = bool(tipo.get("completed")) or tipo.get("state") == "post"
            odds = comp.get("odds") or []
            st_eq = {_equipo(c)["id"]: {_SB_STATS[s["name"]]: _f(s.get("displayValue", s.get("value")))
                                        for s in c.get("statistics") or [] if s.get("name") in _SB_STATS}
                     for c in (loc, vis)}
            if terminado:
                tarjetas_de_eventos(comp.get("details"), st_eq)
            out.append({"id": str(e.get("id")), "fecha": str(e.get("date") or comp.get("date") or ""),
                        "estado": "post" if terminado else tipo.get("state") or "pre",
                        "local": _equipo(loc), "visita": _equipo(vis), "gl": _f(loc.get("score")), "gv": _f(vis.get("score")),
                        "st": st_eq, "odds": odds[0] if odds and isinstance(odds[0], dict) else {}})
        return out
    return fr._cacheado(("af_sb", slug, mes), 900, pedir) or []


def tarjetas_de_eventos(detalles, st_eq: dict[str, dict]) -> None:
    """Cuenta amarillas (AM) y rojas (RO) de cada equipo con los eventos del partido del scoreboard (puro: se prueba).
    Solo si ESPN mandó la lista de eventos; si no, quedan sin dato y se piden al resumen."""
    if not isinstance(detalles, list):
        return
    for tid in st_eq:
        st_eq[tid]["AM"], st_eq[tid]["RO"] = 0.0, 0.0
    for d in detalles:
        tid = str((d.get("team") or {}).get("id") or "")
        if tid not in st_eq or not d.get("athletesInvolved"):
            continue   # sin jugador: tarjeta al cuerpo técnico (ni la ficha del partido ni las casas la cuentan)
        if d.get("redCard"):
            st_eq[tid]["RO"] += 1
        elif d.get("yellowCard"):
            st_eq[tid]["AM"] += 1


# Resúmenes guardados en disco: un partido terminado no cambia, así que se pide una sola vez a ESPN.
_RUTA_RES = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".cache_box", "af_resumenes.json")
_RES_LOCK = threading.Lock()
_RES_MEM: dict[str, dict] | None = None


def _res_disco() -> dict[str, dict]:
    global _RES_MEM
    if _RES_MEM is None:
        try:
            with open(_RUTA_RES, encoding="utf-8") as f:
                data = json.load(f)
            _RES_MEM = data if isinstance(data, dict) else {}
        except (OSError, ValueError):
            _RES_MEM = {}
    return _RES_MEM


def _guardar_res_disco() -> None:
    try:
        os.makedirs(os.path.dirname(_RUTA_RES), exist_ok=True)
        tmp = _RUTA_RES + ".tmp"
        with _RES_LOCK, open(tmp, "w", encoding="utf-8") as f:
            json.dump(_RES_MEM or {}, f)
        os.replace(tmp, _RUTA_RES)
    except OSError:
        pass


def _resumen(slug: str, evento: str) -> dict[str, dict]:
    """Estadísticas completas del partido por equipo (tarjetas, fueras de juego, atajadas, tiros bloqueados…).
    Con caché en disco; {} si ESPN no respondió (no se guarda: se reintenta en otra búsqueda)."""
    with _RES_LOCK:
        hit = _res_disco().get(str(evento))
    if hit is not None:
        return hit
    js = _get(_RESUMEN.format(slug=slug), {"event": evento})
    if js is None:
        return {}
    out = {}
    for t in (js.get("boxscore") or {}).get("teams") or []:
        tid = str((t.get("team") or {}).get("id") or "")
        out[tid] = {_RES_STATS[s["name"]]: _f(s.get("displayValue", s.get("value")))
                    for s in t.get("statistics") or [] if s.get("name") in _RES_STATS}
    if out:
        with _RES_LOCK:
            _res_disco()[str(evento)] = out
    return out


@st.cache_data(ttl=900, show_spinner=False)
def partidos_liga(slug: str) -> tuple[list[dict], list[dict]]:
    """(terminados, por jugar) de una liga (con caché)."""
    return _partidos_liga(slug)


@st.cache_data(ttl=900, show_spinner=False)
def partidos_ligas(slugs: tuple[str, ...]) -> dict[str, tuple[list[dict], list[dict]]]:
    """{liga: (terminados, por jugar)} de varias ligas en paralelo. Una liga que falla queda fuera; si fallan todas, lanza."""
    def una(slug):
        try:
            return slug, _partidos_liga(slug)
        except Exception:  # noqa: BLE001
            return slug, None
    with ThreadPoolExecutor(max_workers=2) as pool:   # 2 ligas a la vez × 4 meses a la vez: pocas consultas juntas
        res = dict(pool.map(una, slugs))
    out = {k: v for k, v in res.items() if v}
    if not out:
        raise RuntimeError("ESPN no entregó partidos de ninguna liga")
    return out


def _partidos_liga(slug: str) -> tuple[list[dict], list[dict]]:
    """(terminados, por jugar) de la liga: los últimos DIAS días y lo que queda de este mes y el próximo."""
    import football_recientes as fr
    hoy = _dt.date.today()
    meses = fr.meses(hoy - _dt.timedelta(days=DIAS), hoy + _dt.timedelta(days=32))
    with ThreadPoolExecutor(max_workers=4) as pool:
        listas = list(pool.map(lambda m: _scoreboard_mes(slug, m), meses))
    vistos, terminados, proximos = set(), [], []
    desde = (hoy - _dt.timedelta(days=DIAS)).isoformat()
    for e in (e for lst in listas for e in lst):
        if e["id"] in vistos:
            continue
        vistos.add(e["id"])
        if e["estado"] == "post" and e["gl"] is not None and e["gv"] is not None and e["fecha"][:10] >= desde:
            terminados.append(e)
        elif e["estado"] == "pre":
            proximos.append(e)
    if not vistos:
        raise RuntimeError("ESPN no entregó partidos de esta liga")
    return sorted(terminados, key=lambda e: e["fecha"]), sorted(proximos, key=lambda e: e["fecha"])


def series(terminados: list[dict], liga: str | None = None) -> dict[str, dict]:
    """{id de equipo: {"eq", "rows", "liga"}} con cada partido desde su punto de vista (del más antiguo al más reciente)."""
    equipos: dict[str, dict] = {}
    for e in terminados:
        for yo, rv, gf, gc, local in ((e["local"], e["visita"], e["gl"], e["gv"], True),
                                      (e["visita"], e["local"], e["gv"], e["gl"], False)):
            d = equipos.setdefault(yo["id"], {"eq": yo, "rows": [], "liga": liga})
            d["rows"].append({"id": e["id"], "fecha": e["fecha"][:10], "rival": rv, "local": local, "gf": gf, "gc": gc,
                              "yo": dict(e["st"].get(yo["id"]) or {}), "rv": dict(e["st"].get(rv["id"]) or {})})
    return equipos


def activos(equipos: dict[str, dict], dias: int = ACTIVO_DIAS) -> dict[str, dict]:
    """Solo los equipos que siguen en su liga: su último partido no es más de `dias` días anterior al último de la liga
    (así un equipo que descendió no aparece con una racha de la temporada pasada; en el receso no se descarta nadie)."""
    ultimo_liga: dict = {}
    for d in equipos.values():
        if d["rows"]:
            liga = d.get("liga")
            ultimo_liga[liga] = max(ultimo_liga.get(liga, ""), d["rows"][-1]["fecha"])
    out = {}
    for tid, d in equipos.items():
        if not d["rows"]:
            continue
        tope = _dt.date.fromisoformat(ultimo_liga[d.get("liga")][:10]) - _dt.timedelta(days=dias)
        if d["rows"][-1]["fecha"][:10] >= tope.isoformat():
            out[tid] = d
    return out


# qué datos del resumen necesita cada estadística (si ya están, ese partido no se pide)
_NECESITA = {"TA": ("AM",), "OF": ("OF",), "AT": ("AT",), "SP": ("TI", "TP", "BL")}


def resumenes_faltantes(equipos: dict[str, dict], n: int, est: str, slug: str | None = None) -> list[tuple[str, str]]:
    """(liga, partido) de los últimos `n` partidos de cada equipo a los que les falta el dato de `est`, del más reciente
    al más antiguo (si hay tope, se completan primero los partidos que deciden la racha actual)."""
    claves = _NECESITA.get(est, ())
    vistos, out = set(), []
    filas = [(r["fecha"], d.get("liga") or slug, r) for d in equipos.values() for r in d["rows"][-n:]]
    for _, liga, r in sorted(filas, key=lambda x: x[0], reverse=True):
        if r["id"] in vistos or all(r["yo"].get(k) is not None and r["rv"].get(k) is not None for k in claves):
            continue
        vistos.add(r["id"])
        out.append((liga, r["id"]))
    return out


def completar_resumenes(slug: str | None, equipos: dict[str, dict], n: int, est: str = "OF") -> dict:
    """Agrega a los últimos `n` partidos de cada equipo los datos del resumen que faltan para `est` (tarjetas, fueras
    de juego, atajadas o bloqueos). Cada equipo usa su propia liga (d["liga"]); `slug` es la de respaldo.
    Devuelve {"faltaban", "pedidos", "pendientes"} (pendientes: lo que quedó para la próxima búsqueda por el tope)."""
    faltan = resumenes_faltantes(equipos, n, est, slug)
    with _RES_LOCK:
        en_disco = _res_disco()
        nuevos = [par for par in faltan if par[1] not in en_disco]
    pedir = set(nuevos[:MAX_RESUMENES])
    ids_nuevos = {e for _, e in nuevos}
    pares = [par for par in faltan if par[1] not in ids_nuevos or par in pedir]   # los del disco y los que se piden
    with ThreadPoolExecutor(max_workers=HILOS_RESUMEN) as pool:
        res = dict(zip((e for _, e in pares), pool.map(lambda par: _resumen(*par), pares)))
    if pedir:
        _guardar_res_disco()
    for d in equipos.values():
        for r in d["rows"]:
            s = res.get(r["id"])
            if s:
                for lado, tid in (("yo", d["eq"]["id"]), ("rv", r["rival"]["id"])):
                    for k, v in (s.get(tid) or {}).items():
                        if r[lado].get(k) is None:   # lo del scoreboard (p. ej. tarjetas por eventos) no se pisa
                            r[lado][k] = v
    return {"faltaban": len(faltan), "pedidos": len(pedir), "pendientes": max(0, len(nuevos) - len(pedir))}


def props_corners(slug: str, evento: str) -> dict:
    """Líneas de córners de la casa (previa, no la «en vivo») para el partido, o {} si no las publica."""
    import football_recientes as fr

    def pedir():
        lst = (_get(_ODDS.format(slug=slug, e=evento)) or {}).get("items") or []
        casas = [it for it in lst if (it.get("propBets") or {}).get("$ref")
                 and "live" not in str((it.get("provider") or {}).get("name", "")).lower()]
        if not casas:
            return {}
        url = casas[0]["propBets"]["$ref"]
        items, pagina, paginas = [], 1, 1
        while pagina <= min(paginas, 3):
            d = _get(f"{url}{'&' if '?' in url else '?'}limit=1000&page={pagina}") or {}
            items += d.get("items") or []
            paginas = int(d.get("pageCount") or 1)
            pagina += 1
        out = lineas_corners(items)
        out["casa"] = str((casas[0].get("provider") or {}).get("name") or "la casa")
        return out
    return fr._cacheado(("af_props", slug, evento), 600, pedir) or {}


def proximo(proximos: list[dict], tid: str) -> dict | None:
    ahora = _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M")
    return next((e for e in proximos if tid in (e["local"]["id"], e["visita"]["id"]) and e["fecha"][:16] >= ahora), None)


# ================================================================ la apuesta del mejor equipo
def apuesta(slug: str, mejor: dict, equipos: dict, proximos: list[dict], mercado: str, alcance: str,
            linea: float | None, n: int, props=None) -> dict:
    """Qué apostar en el próximo partido del equipo, la cuota de la casa y si es rentable.

    {"partido", "rival", "local", "texto", "cuota", "casa", "linea", "prob", "ve", "veredicto", "minima", "hits", "n",
     "nota"}. `props` permite inyectar las líneas de córners (tests)."""
    import pronostico_partido as pp
    mk = MERCADOS[mercado]
    tid = mejor["tid"]
    e = proximo(proximos, tid)
    out = {"partido": e, "cuota": None, "casa": "", "linea": linea, "nota": ""}
    if not e:
        out["nota"] = "Sin próximo partido de liga programado todavía."
        return out
    local = e["local"]["id"] == tid
    rival = e["visita"] if local else e["local"]
    out.update(rival=rival, local=local)
    nombre = mejor["eq"]["corto"]
    p_mkt = None
    # historial del equipo y, si el rival es de la misma liga, el del rival visto «desde el otro lado»
    ev, ev_r = mejor, None
    if mk["est"] == "RES":
        cu = (pp.cuotas_de_espn(e.get("odds")) or {})
        pre = cu.get("pre") or {}
        lado = ("1" if local else "2") if mk["sentido"] == "mas" else ("2" if local else "1")
        out["texto"] = f"Gana {nombre}" if mk["sentido"] == "mas" else f"Gana {rival['corto']} (pierde {nombre})"
        if pre.get(lado):
            out.update(cuota=pre[lado], casa=cu.get("casa") or "la casa")
            p_mkt = (pp.sin_margen(pre, "1X2") or pp.sin_margen(pre, "12") or {}).get(lado)
        if rival["id"] in equipos:   # el rival, con el mercado opuesto: si nuestro equipo gana, el rival pierde
            ev_r = evaluar(equipos[rival["id"]]["rows"], "pierde" if mk["sentido"] == "mas" else "gana", alcance, None, n)
    else:
        if mk["est"] == "CO":
            props = props if props is not None else props_corners(slug, e["id"])
            pares = (props.get("equipo") or {}).get(tid, {}) if alcance == "equipo" else props.get("partido") or {}
            ln = elegir_linea(pares, linea)
            if ln is not None:
                o, u = pares[ln]
                linea = ln
                out.update(cuota=o if mk["sentido"] == "mas" else u, casa=props.get("casa") or "la casa", linea=ln)
                p_o = (1 / o) / (1 / o + 1 / u)
                p_mkt = p_o if mk["sentido"] == "mas" else 1 - p_o
                ev = evaluar(equipos[tid]["rows"], mercado, alcance, ln, n) or mejor
        if alcance == "partido" and rival["id"] in equipos:
            ev_r = evaluar(equipos[rival["id"]]["rows"], mercado, alcance, linea, n)
        quien = f"de {nombre}" if alcance == "equipo" else "en el partido"
        out["texto"] = f"{'Más' if mk['sentido'] == 'mas' else 'Menos'} de {_n(linea)} {mk['unidad']} {quien}"
    hits, tot = ev["hits"], ev["n"]
    if ev_r:
        hits, tot = hits + ev_r["hits"], tot + ev_r["n"]
    p = probabilidad(hits, tot, p_mkt)
    out.update(prob=p, hits=hits, n=tot, minima=1 / p if p > 0 else None, con_rival=bool(ev_r))
    if out["cuota"]:
        ve = p * out["cuota"] - 1
        out.update(ve=ve, veredicto=veredicto(ve))
    return out


# ================================================================ vista
def _fecha_txt(iso: str) -> str:
    try:
        from zoneinfo import ZoneInfo
        d = _dt.datetime.fromisoformat(iso.replace("Z", "+00:00")).astimezone(ZoneInfo("America/Santiago"))
        dias = ["lun", "mar", "mié", "jue", "vie", "sáb", "dom"]
        return f"{dias[d.weekday()]} {d.day}/{d.month} · {d:%H:%M}"
    except (ValueError, TypeError):
        return ""


def _fichas(ev: dict, mercado: str) -> str:
    mk = MERCADOS[mercado]
    out = []
    for r, v, ok in zip(ev["rows"], ev["vals"], ev["oks"]):
        tip = f"{r['fecha']} · {'vs' if r['local'] else '@'} {r['rival']['corto']} · {_n(r['gf'], 0)}-{_n(r['gc'], 0)}"
        if mk["est"] == "RES":
            txt = "G" if r["gf"] > r["gc"] else ("E" if r["gf"] == r["gc"] else "P")
        else:
            txt = _n(v, 0)
            tip += f" · {txt} {mk['unidad']}"
        out.append(f'<span class="af-f{" is-on" if ok else ""}" title="{_esc(tip)}">{_esc(txt)}</span>')
    return "".join(out)


def _frase(ev: dict, mercado: str, alcance: str, linea) -> str:
    mk = MERCADOS[mercado]
    if mk["est"] == "RES":
        return f"{'victorias' if mk['sentido'] == 'mas' else 'derrotas'} seguidas"
    quien = "" if alcance == "equipo" else " en sus partidos"
    return f"partidos seguidos con {'más' if mk['sentido'] == 'mas' else 'menos'} de {_n(linea)} {mk['unidad']}{quien}"


def tarjeta_mejor(mejor: dict, ap: dict, params: dict) -> str:
    mk = MERCADOS[params["mercado"]]
    eq = mejor["eq"]
    prom_txt = ("Diferencia de gol media " + (("+" if mejor["prom"] > 0 else "") + _n(mejor["prom"])) if mk["est"] == "RES"
                else f"Promedio {_n(mejor['prom'])} {mk['unidad']} por partido")
    e = ap.get("partido")
    if e:
        sede = "vs" if ap["local"] else "en cancha de"
        prox = (f'<div class="af-prox"><span>Próximo partido</span><b>{sede} {_esc(ap["rival"]["corto"])}</b>'
                f'<em>{_esc(_fecha_txt(e["fecha"]))}</em></div>')
        if ap.get("cuota"):
            ve = ap["ve"]
            cls = {"rentable": "ok", "ajustada": "eq", "no": "no"}[ap["veredicto"]]
            txt = {"rentable": "Valor a favor", "ajustada": "Cuota justa", "no": "Sin valor"}[ap["veredicto"]]
            cuota = (f'<div class="af-odd"><small>{_esc(ap["casa"])}</small><b>{_cuota(ap["cuota"])}</b></div>'
                     f'<div class="af-kpi"><small>Prob. ScoreLine</small><b>{round(100 * ap["prob"])}%</b></div>'
                     f'<div class="af-kpi"><small>Valor esperado</small><b>{"+" if ve >= 0 else ""}{round(100 * ve)}%</b></div>'
                     f'<div class="af-ver is-{cls}">{txt}</div>')
        else:
            cuota = (f'<div class="af-odd is-sin"><small>Cuota</small><b>sin publicar</b></div>'
                     f'<div class="af-kpi"><small>Prob. ScoreLine</small><b>{round(100 * ap["prob"])}%</b></div>'
                     f'<div class="af-kpi"><small>Con valor desde</small><b>{_cuota(ap["minima"])}</b></div>'
                     '<div class="af-ver is-eq">Compara la cuota</div>')
        base = (f'{ap["hits"]} de {ap["n"]} partidos recientes'
                + (" (sumando los del rival)" if ap.get("con_rival") else ""))
        apu = (f'<div class="af-bet"><div class="af-bet-t"><span>Apuesta sugerida</span><b>{_esc(ap["texto"])}</b>'
               f'<em>Basada en {base}.</em></div><div class="af-bet-n">{cuota}</div></div>')
    else:
        prox = f'<div class="af-prox"><span>Próximo partido</span><b>{_esc(ap.get("nota") or "Sin fecha")}</b></div>'
        apu = ""
    alcance = "" if mk["est"] == "RES" else f' · {ALCANCES[params["alcance"]].split(" (")[0].lower()}'
    extra = ('<div class="af-nota">Saques de puerta estimados: ESPN no los publica; se cuentan los remates del rival que no '
             'fueron al arco ni fueron bloqueados.</div>' if mk["est"] == "SP" else "")
    liga = LIGAS.get(mejor.get("liga") or params.get("liga") or "", "")
    return (f'<div class="af-best"><div class="af-kick">🔥 Mejor racha · {_esc(mk["etiqueta"])}{_esc(alcance)} · '
            f'{_esc(liga)}</div>'
            f'<div class="af-hd"><img src="{_esc(eq["logo"])}" alt=""><div class="af-id"><b>{_esc(eq["nombre"])}</b>'
            f'<span>{mejor["racha"]} {_esc(_frase(mejor, params["mercado"], params["alcance"], params.get("linea")))}</span></div>'
            f'<div class="af-num"><strong>{mejor["racha"]}</strong></div></div>'
            f'<div class="af-stats">Cumplió <b>{mejor["hits"]} de {mejor["n"]}</b> · {_esc(prom_txt)}</div>'
            f'<div class="af-fichas">{_fichas(mejor, params["mercado"])}</div>{prox}{apu}{extra}</div>')


def tabla_ranking(top: list[dict], params: dict, proximos: list[dict]) -> str:
    import pronostico_partido as pp
    mk = MERCADOS[params["mercado"]]
    filas = []
    for i, r in enumerate(top, start=1):
        e = proximo(proximos, r["tid"])
        if e:
            local = e["local"]["id"] == r["tid"]
            rv = e["visita"] if local else e["local"]
            prox = f'{"vs" if local else "@"} {rv["corto"]}'
            if mk["est"] == "RES":
                pre = (pp.cuotas_de_espn(e.get("odds")) or {}).get("pre") or {}
                lado = ("1" if local else "2") if mk["sentido"] == "mas" else ("2" if local else "1")
                if pre.get(lado):
                    prox += f' · {_cuota(pre[lado])}'
        else:
            prox = "—"
        prom = (("+" if r["prom"] > 0 else "") + _n(r["prom"])) if mk["est"] == "RES" else _n(r["prom"])
        filas.append(f'<div class="af-row"><span class="af-pos">{i}</span><img src="{_esc(r["eq"]["logo"])}" alt="">'
                     f'<b class="af-team">{_esc(r["eq"]["corto"])}<small>{_esc(LIGAS.get(r.get("liga") or "", ""))}</small></b>'
                     f'<span class="af-r"><strong>{r["racha"]}</strong> seguidos</span>'
                     f'<span class="af-h">{r["hits"]}/{r["n"]}</span><span class="af-p">{prom}</span>'
                     f'<span class="af-nx">{_esc(prox)}</span></div>')
    cab = ('<div class="af-row af-cab"><span class="af-pos">#</span><span></span><span class="af-team">Equipo</span>'
           '<span class="af-r">Racha</span><span class="af-h">Cumplió</span>'
           f'<span class="af-p">{"Dif. gol" if mk["est"] == "RES" else "Prom."}</span><span class="af-nx">Próximo</span></div>')
    return f'<div class="af-tabla">{cab}{"".join(filas)}</div>'


def _elegir_tipo(clave: str) -> None:
    st.session_state["af_tipo"] = clave


def _selector_tipo(actual: str) -> None:
    """«¿Qué racha buscas?»: Equipo ganador / perdedor sueltos y una opción por estadística que, al pasar el mouse (o
    tocarla en el teléfono), abre su mini menú «Equipo con más …» / «Equipo con menos …». Estilos en CSS («af-tipos»)."""
    st.markdown('<div class="af-lbl">¿Qué racha buscas?</div>', unsafe_allow_html=True)
    with st.container(key="af_tipos", horizontal=True, gap="small"):
        for clave in SUELTOS:
            st.button(texto_menu(clave), key=f"af_t_{clave}", type="primary" if actual == clave else "secondary",
                      on_click=_elegir_tipo, args=(clave,))
        for i, (nombre, claves) in enumerate(GRUPOS.items()):
            elegido = actual in claves
            etiqueta = nombre + (f" · {'más' if MERCADOS[actual]['sentido'] == 'mas' else 'menos'}" if elegido else "")
            with st.container(key=f"af_grp_{i}{'_on' if elegido else ''}"):
                st.markdown(f'<span class="af-chip" tabindex="0" role="button" aria-haspopup="menu">{_esc(etiqueta)}'
                            '<i aria-hidden="true"></i></span>', unsafe_allow_html=True)
                with st.container(key=f"af_menu_{i}"):
                    for clave in claves:
                        st.button(texto_menu(clave), key=f"af_t_{clave}", use_container_width=True,
                                  type="primary" if actual == clave else "secondary", on_click=_elegir_tipo, args=(clave,))


@st.dialog("Analizar rachas de fútbol", width="large")
def dialogo() -> None:
    """Menú del botón «Analizar»: tipo de racha, alcance, línea y partidos a revisar. Busca en todas las ligas."""
    st.markdown('<div class="af-dlg-intro">Elige qué racha quieres encontrar. ScoreLine revisa todos los equipos de las '
                f'{len(LIGAS)} ligas principales, te muestra el que mejor la cumple y la compara con la cuota de la casa '
                'para su próximo partido.</div>', unsafe_allow_html=True)
    previo = st.session_state.get("af_busqueda") or {}
    if st.session_state.get("af_tipo") not in MERCADOS:
        st.session_state["af_tipo"] = previo.get("mercado") if previo.get("mercado") in MERCADOS else "gana"
    mercado = st.session_state["af_tipo"]
    _selector_tipo(mercado)
    mk = MERCADOS[mercado]
    alcance, linea = "equipo", None
    if mk["est"] != "RES":
        c1, c2 = st.columns([1.4, 1])
        alcance = c1.segmented_control("¿Qué se mide?", list(ALCANCES), format_func=ALCANCES.get, default="equipo",
                                       key="af_alcance") or "equipo"
        defecto = mk["lineas"][0 if alcance == "equipo" else 1]
        linea = c2.number_input(f"Línea ({mk['unidad']})", min_value=0.5, max_value=80.5, value=defecto, step=1.0,
                                format="%.1f", key=f"af_linea_{mercado}_{alcance}")
        st.caption(f"Se busca la racha de partidos seguidos con {'más' if mk['sentido'] == 'mas' else 'menos'} de "
                   f"{_n(linea)} {mk['unidad']} {'del equipo' if alcance == 'equipo' else 'sumando los dos equipos'}.")
    previo_n = previo.get("n") if previo.get("n") in PARTIDOS_OPCIONES else PARTIDOS_DEFECTO
    n = st.segmented_control("Partidos a revisar", PARTIDOS_OPCIONES, default=previo_n, key="af_n",
                             format_func=lambda x: f"Últimos {x}") or previo_n
    if st.button("🔍 Buscar la mejor racha", type="primary", use_container_width=True, key="af_buscar"):
        st.session_state["af_busqueda"] = {"mercado": mercado, "alcance": alcance,
                                           "linea": float(linea) if linea is not None else None, "n": int(n)}
        st.rerun()


def datos_ligas(n: int, con_resumen: bool, est: str = "OF") -> tuple[dict[str, dict], list[dict], int]:
    """Equipos (activos) de todas las ligas, cada uno con su liga, todos los próximos partidos y cuántos resúmenes
    quedaron pendientes para la próxima búsqueda (por el tope)."""
    datos = partidos_ligas(tuple(LIGAS))
    equipos: dict[str, dict] = {}
    proximos: list[dict] = []
    for slug, (terminados, prox) in datos.items():
        equipos.update(series(terminados, slug))
        proximos += prox
    equipos = activos(equipos)
    pendientes = completar_resumenes(None, equipos, n, est)["pendientes"] if con_resumen else 0
    return equipos, sorted(proximos, key=lambda e: e["fecha"]), pendientes


def resultados(params: dict) -> None:
    """Mejor racha de la búsqueda (en todas las ligas), su apuesta con la cuota de la casa y el ranking."""
    st.markdown(CSS, unsafe_allow_html=True)
    if params.get("mercado") not in MERCADOS:
        return
    mk = MERCADOS[params["mercado"]]
    try:
        with st.spinner(f"Revisando los partidos de las {len(LIGAS)} ligas…"):
            equipos, proximos, pendientes = datos_ligas(params["n"], mk["resumen"], mk["est"])
            top = ranking(equipos, params["mercado"], params["alcance"], params.get("linea"), params["n"])
            ap = apuesta(top[0]["liga"], top[0], equipos, proximos, params["mercado"], params["alcance"],
                         params.get("linea"), params["n"]) if top else None
    except Exception:  # noqa: BLE001
        st.warning("No pudimos leer los datos de ESPN ahora mismo. Intenta de nuevo en un momento.")
        return
    if not top:
        st.info("No hay suficientes partidos con ese dato para buscar la racha.")
        return
    if pendientes:
        st.info(f"Primera vez con este dato: ScoreLine todavía está reuniendo las estadísticas de {pendientes} partidos. "
                "El ranking puede cambiar un poco; vuelve a buscar en un momento para verlo completo.")
    st.markdown(tarjeta_mejor(top[0], ap, params), unsafe_allow_html=True)
    st.markdown(f'<div class="af-sub">Ranking · {len(LIGAS)} ligas principales · últimos {params["n"]} partidos de liga</div>',
                unsafe_allow_html=True)
    st.markdown(tabla_ranking(top[:10], params, proximos), unsafe_allow_html=True)
    st.markdown('<div class="af-pie">Prob. ScoreLine: veces que se cumplió en los partidos recientes, ajustada hacia la '
                'probabilidad de la casa sin su margen. Valor esperado = probabilidad × cuota − 1: si es positivo, la '
                'cuota paga más de lo que debería. Las rachas describen lo que ya pasó y no garantizan el próximo '
                'resultado. +18</div>', unsafe_allow_html=True)



# Estilos del selector «¿Qué racha buscas?» (opciones sueltas en cápsula y mini menú al pasar el mouse). Plantilla con el
# prefijo de las claves de Streamlit: «af» (este analizador) y «anba» / «anbj» (NBA: equipos y jugadores).
_CSS_MENU = """/* «¿Qué racha buscas?»: opciones en cápsula; las estadísticas abren un mini menú al pasar el mouse (o al tocarlas) */
.af-lbl {{ margin: 4px 0 -2px; font-size: .875rem; color: var(--sl-text, #18181B); }}
html:root body .st-key-{P}_tipos {{ flex-wrap: wrap !important; gap: 8px !important; align-items: center !important; overflow: visible !important; }}
html:root body .st-key-{P}_tipos > * {{ width: auto !important; flex: 0 0 auto !important; min-width: 0 !important; }}
html:root body .st-key-{P}_tipos > [data-testid="stElementContainer"] .stButton > button[kind], html:root body .af-chip {{
  display: inline-flex !important; align-items: center !important; gap: 7px; height: 36px !important; min-height: 36px !important;
  padding: 0 15px !important; border-radius: 999px !important; border: 1px solid var(--sl-border, #E4E4E7) !important;
  background: var(--sl-surface, #FFFFFF) !important; background-image: none !important; box-shadow: none !important;
  color: var(--sl-text-2, #3F3F46) !important; -webkit-text-fill-color: var(--sl-text-2, #3F3F46) !important;
  font-size: .88rem !important; font-weight: 500 !important; white-space: nowrap; cursor: pointer; user-select: none;
  transition: background-color .15s ease, border-color .15s ease !important; }}
html:root body .st-key-{P}_tipos > [data-testid="stElementContainer"] .stButton > button[kind] :is(p, span) {{ color: inherit !important;
  -webkit-text-fill-color: inherit !important; font-size: inherit !important; font-weight: inherit !important; }}
html:root body .st-key-{P}_tipos > [data-testid="stElementContainer"] .stButton > button[kind]:hover, html:root body .af-chip:hover {{
  border-color: var(--sl-border-strong, #D4D4D8) !important; background: var(--sl-hover, #F4F4F5) !important; }}
/* elegido: índigo suave */
html:root body .st-key-{P}_tipos > [data-testid="stElementContainer"] .stButton > button[kind="primary"],
html:root body [class*="st-key-{P}_grp_"][class*="_on"] .af-chip {{
  background: var(--sl-accent-soft, #EEF2FF) !important; border-color: var(--sl-accent-line, #C7D2FE) !important;
  color: var(--sl-accent, #4F46E5) !important; -webkit-text-fill-color: var(--sl-accent, #4F46E5) !important; font-weight: 600 !important; }}
.af-chip i {{ width: 7px; height: 7px; margin: -3px 0 0 1px; border-right: 1.6px solid currentColor; border-bottom: 1.6px solid currentColor;
  transform: rotate(45deg); opacity: .55; transition: transform .15s ease; }}
html:root body [class*="st-key-{P}_grp_"] {{ position: relative !important; width: auto !important; gap: 0 !important; }}
html:root body [class*="st-key-{P}_grp_"] [data-testid="stMarkdownContainer"] {{ margin-bottom: 0 !important; }}
html:root body [class*="st-key-{P}_grp_"] [data-testid="stMarkdownContainer"] p {{ margin: 0 !important; line-height: 1 !important; }}
/* cada opción tiene su animación de entrada (aísla el z-index): la que está abierta pasa por encima de las demás */
html:root body .st-key-{P}_tipos > :is(:hover, :focus-within) {{ position: relative !important; z-index: 61 !important; }}
html:root body [class*="st-key-{P}_grp_"]:is(:hover, :focus-within) .af-chip i {{ transform: rotate(225deg); margin-top: 3px; }}
/* el mini menú: oculto hasta pasar el mouse por la opción (o tocarla: queda enfocada) */
html:root body [class*="st-key-{P}_grp_"] > [data-testid="stLayoutWrapper"]:has(> [class*="st-key-{P}_menu_"]) {{
  display: none !important; position: absolute !important; top: 100%; left: 0; z-index: 60; padding-top: 6px; width: max-content; }}
html:root body [class*="st-key-{P}_grp_"]:is(:hover, :focus-within) > [data-testid="stLayoutWrapper"]:has(> [class*="st-key-{P}_menu_"]) {{
  display: block !important; }}
html:root body [class*="st-key-{P}_menu_"] {{ min-width: 250px; padding: 6px !important; gap: 2px !important; border-radius: 12px;
  background: var(--sl-ib-solid, #FFFFFF); border: 1px solid var(--sl-border, #E4E4E7);
  box-shadow: 0 12px 32px -10px rgba(9, 9, 11, .28), 0 2px 6px rgba(9, 9, 11, .06); animation: {P}-menu .14s ease both; }}
@keyframes {P}-menu {{ from {{ opacity: 0; transform: translateY(-4px); }} to {{ opacity: 1; transform: none; }} }}
html:root body [class*="st-key-{P}_menu_"] .stButton > button[kind] {{
  justify-content: flex-start !important; height: 38px !important; min-height: 38px !important; padding: 0 12px !important;
  border-radius: 8px !important; border: 0 !important; background: transparent !important; background-image: none !important;
  box-shadow: none !important; color: var(--sl-text, #18181B) !important; -webkit-text-fill-color: var(--sl-text, #18181B) !important;
  font-size: .88rem !important; font-weight: 500 !important; text-align: left !important; }}
html:root body [class*="st-key-{P}_menu_"] .stButton > button[kind] > div {{ justify-content: flex-start !important; width: 100%; }}
html:root body [class*="st-key-{P}_menu_"] .stButton > button[kind] :is(p, span) {{ color: inherit !important;
  -webkit-text-fill-color: inherit !important; font-size: inherit !important; font-weight: inherit !important; text-align: left !important; }}
html:root body [class*="st-key-{P}_menu_"] .stButton > button[kind]:hover {{ background: var(--sl-hover, #F4F4F5) !important; }}
html:root body [class*="st-key-{P}_menu_"] .stButton > button[kind="primary"] {{ background: var(--sl-accent-soft, #EEF2FF) !important;
  color: var(--sl-accent, #4F46E5) !important; -webkit-text-fill-color: var(--sl-accent, #4F46E5) !important; font-weight: 600 !important; }}
"""


def css_menu(prefijo: str) -> str:
    return _CSS_MENU.format(P=prefijo)

CSS = """<style>
.af-hero { display: flex; align-items: center; gap: 14px; padding: 16px 18px; border-radius: 16px; margin: 4px 0 10px;
  background: linear-gradient(135deg, #FFF7ED, #FFFFFF 60%); border: 1px solid #FED7AA; }
.af-hero-ico { flex: none; width: 44px; height: 44px; border-radius: 12px; display: grid; place-items: center; font-size: 1.3rem;
  background: linear-gradient(135deg, #FB923C, #EA580C); box-shadow: 0 6px 16px -6px rgba(234, 88, 12, .55); }
.af-hero b { display: block; color: #18181B; font-size: 1rem; }
.af-hero span { color: #52525B; font-size: .84rem; line-height: 1.4; }
.af-dlg-intro { margin: -4px 0 6px; color: #52525B; font-size: .88rem; line-height: 1.45; }
""" + css_menu("af") + """.af-team small { display: block; font-size: .7rem; font-weight: 500; color: #A1A1AA; overflow: hidden; text-overflow: ellipsis; }
.af-best { position: relative; margin: 6px 0 14px; padding: 16px 18px; border-radius: 16px; background: #FFFFFF;
  border: 1px solid #E4E4E7; box-shadow: 0 8px 24px -12px rgba(9, 9, 11, .18); overflow: hidden; }
.af-best::before { content: ""; position: absolute; inset: 0 0 auto 0; height: 4px; background: linear-gradient(90deg, #F97316, #EF4444); }
.af-kick { font-size: .7rem; font-weight: 800; letter-spacing: .06em; text-transform: uppercase; color: #C2410C; }
.af-hd { display: flex; align-items: center; gap: 12px; margin: 10px 0 6px; }
.af-hd img { width: 52px; height: 52px; object-fit: contain; flex: none; }
.af-id { flex: 1; min-width: 0; }
.af-id b { display: block; font-size: 1.15rem; color: #18181B; }
.af-id span { color: #52525B; font-size: .86rem; }
.af-num strong { font-size: 2.6rem; line-height: 1; font-weight: 800; letter-spacing: -.03em;
  background: linear-gradient(160deg, #F97316, #DC2626); -webkit-background-clip: text; background-clip: text; color: transparent; }
.af-stats { color: #3F3F46; font-size: .86rem; margin: 2px 0 8px; }
.af-fichas { display: flex; flex-wrap: wrap; gap: 5px; margin-bottom: 12px; }
.af-f { min-width: 28px; height: 28px; padding: 0 6px; border-radius: 7px; display: grid; place-items: center; font-size: .76rem;
  font-weight: 800; background: #F4F4F5; color: #71717A; }
.af-f.is-on { background: linear-gradient(180deg, #FB923C, #EA580C); color: #FFFFFF; }
.af-prox { display: flex; flex-wrap: wrap; align-items: baseline; gap: 4px 10px; padding: 10px 12px; border-radius: 12px;
  background: #F8FAFC; border: 1px solid #E2E8F0; }
.af-prox span { font-size: .68rem; font-weight: 700; letter-spacing: .05em; text-transform: uppercase; color: #64748B; }
.af-prox b { color: #0F172A; font-size: .92rem; }
.af-prox em { font-style: normal; color: #64748B; font-size: .8rem; }
.af-bet { display: flex; flex-wrap: wrap; align-items: center; gap: 12px; margin-top: 10px; padding: 12px; border-radius: 12px;
  background: #F8FAFC; border: 1px solid #E2E8F0; }
.af-bet-t { flex: 1 1 220px; min-width: 0; }
.af-bet-t span { display: block; font-size: .68rem; font-weight: 700; letter-spacing: .05em; text-transform: uppercase; color: #64748B; }
.af-bet-t b { display: block; color: #0F172A; font-size: 1rem; margin: 2px 0; }
.af-bet-t em { font-style: normal; color: #64748B; font-size: .78rem; }
.af-bet-n { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; }
.af-odd, .af-kpi { padding: 5px 11px; border-radius: 10px; text-align: center; }
.af-odd { background: #ECFDF5; border: 1px solid #A7F3D0; color: #047857; }
.af-odd.is-sin { background: #F8FAFC; border-color: #E2E8F0; color: #94A3B8; }
.af-kpi { background: #FFFFFF; border: 1px solid #E2E8F0; color: #0F172A; }
.af-odd small, .af-kpi small { display: block; font-size: .6rem; font-weight: 700; text-transform: uppercase; letter-spacing: .03em;
  color: #64748B; }
.af-odd b, .af-kpi b { font-size: .98rem; font-weight: 800; }
.af-ver { padding: 7px 12px; border-radius: 999px; font-size: .8rem; font-weight: 800; }
.af-ver.is-ok { background: #DCFCE7; color: #15803D; } .af-ver.is-no { background: #FEE2E2; color: #B91C1C; }
.af-ver.is-eq { background: #F1F5F9; color: #475569; }
.af-nota { margin: 8px 0 0; color: #71717A; font-size: .76rem; }
.af-sub { margin: 4px 0 6px; font-size: .74rem; font-weight: 800; letter-spacing: .05em; text-transform: uppercase; color: #64748B; }
.af-tabla { border: 1px solid #E4E4E7; border-radius: 14px; overflow: hidden; background: #FFFFFF; }
.af-row { display: grid; grid-template-columns: 26px 26px minmax(0, 1.4fr) 92px 64px 64px minmax(0, 1.1fr); align-items: center;
  gap: 8px; padding: 8px 12px; border-top: 1px solid #F1F5F9; font-size: .86rem; color: #27272A; }
.af-row:first-child { border-top: 0; }
.af-row img { width: 24px; height: 24px; object-fit: contain; }
.af-cab { background: #F8FAFC; font-size: .66rem; font-weight: 800; letter-spacing: .05em; text-transform: uppercase; color: #64748B; }
.af-pos { color: #A1A1AA; font-weight: 700; text-align: center; }
.af-team { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.af-r strong { color: #EA580C; font-size: 1rem; }
.af-r { color: #71717A; font-size: .78rem; }
.af-h, .af-p { font-variant-numeric: tabular-nums; }
.af-nx { color: #52525B; font-size: .8rem; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.af-pie { margin: 10px 0 18px; color: #A1A1AA; font-size: .72rem; text-align: center; line-height: 1.45; }
.af-cab .af-h { white-space: nowrap; }
@media (max-width: 640px) {
  .af-best { padding: 14px; }
  .af-num strong { font-size: 2.1rem; }
  .af-row { grid-template-columns: 18px 22px minmax(0, 1fr) 74px 56px; font-size: .82rem; padding: 8px 10px; gap: 6px; }
  .af-cab { font-size: .6rem; }
  .af-row .af-p, .af-row .af-nx { display: none; }
  .af-bet-n { width: 100%; }
}
@media (prefers-color-scheme: dark) {
  html:root body .af-hero { background: linear-gradient(135deg, rgba(249, 115, 22, .14), rgba(255, 255, 255, .03)); border-color: rgba(251, 146, 60, .3); }
  html:root body :is(.af-hero b, .af-id b, .af-prox b, .af-bet-t b, .af-kpi b) { color: #FFFFFF; }
  html:root body :is(.af-hero span, .af-id span, .af-stats, .af-dlg-intro) { color: #CBD5E1; }
  html:root body :is(.af-best, .af-tabla) { background: var(--sl-surface, #1E1B3A); border-color: rgba(255, 255, 255, .1); }
  html:root body :is(.af-prox, .af-bet, .af-cab) { background: rgba(255, 255, 255, .04); border-color: rgba(255, 255, 255, .1); }
  html:root body .af-kpi { background: rgba(255, 255, 255, .06); border-color: rgba(255, 255, 255, .12); }
  html:root body .af-odd { background: rgba(34, 197, 94, .14); border-color: rgba(74, 222, 128, .32); color: #86EFAC; }
  html:root body .af-odd.is-sin { background: rgba(255, 255, 255, .04); border-color: rgba(255, 255, 255, .1); color: #94A3B8; }
  html:root body .af-f { background: rgba(255, 255, 255, .08); color: #A1A1AA; }
  html:root body .af-f.is-on { background: linear-gradient(180deg, #FB923C, #EA580C); color: #FFFFFF; }
  html:root body .af-row { color: #E4E4E7; border-top-color: rgba(255, 255, 255, .06); }
  html:root body .af-nx { color: #CBD5E1; }
  html:root body .af-ver.is-ok { background: rgba(34, 197, 94, .18); color: #86EFAC; }
  html:root body .af-ver.is-no { background: rgba(239, 68, 68, .18); color: #FCA5A5; }
  html:root body .af-ver.is-eq { background: rgba(255, 255, 255, .08); color: #CBD5E1; }
}
</style>"""
