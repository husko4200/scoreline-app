"""Rachas › NBA › Analizar rachas: busca el equipo o el jugador con la mejor racha de la línea que pida el usuario y la
compara con la cuota de la casa para su próximo partido (igual que analizar_futbol.py para el fútbol).

Equipos: ganador / perdedor, cubre el hándicap, más o menos puntos (del equipo o del partido), puntos de la 1.ª mitad,
triples, rebotes y asistencias. Jugadores (líderes de la liga): puntos, rebotes, asistencias, triples y combinados
(P+R+A, P+R, P+A), más o menos de una línea.

Datos (ESPN): el marcador de cada día de los últimos 45 días (puntos, cuartos, triples, rebotes y asistencias por equipo)
y el de los próximos días con las cuotas de DraftKings (ganador, hándicap y total). Jugadores: su registro partido a
partido de la temporada; la cuota de «Más de X» sale de los «Milestones» de DraftKings (p. ej. 25+ puntos = más de 24,5).

Rentabilidad: la misma de fútbol (analizar_futbol.probabilidad / veredicto).
"""
from __future__ import annotations

import datetime as _dt
import math
from concurrent.futures import ThreadPoolExecutor
from html import escape as _esc

import streamlit as st

import analizar_comun as ac

QUIENES = {"equipos": "Equipos", "jugadores": "Jugadores"}

# clave → etiqueta, estadística, sentido, líneas por defecto (equipo, partido), unidad
MERCADOS = {
    "gana":      {"etiqueta": "Equipo ganador", "est": "RES", "sentido": "mas", "lineas": None, "unidad": "victorias"},
    "pierde":    {"etiqueta": "Equipo perdedor", "est": "RES", "sentido": "menos", "lineas": None, "unidad": "derrotas"},
    "hand":      {"etiqueta": "Cubre el hándicap", "est": "HAND", "sentido": "mas", "lineas": (-4.5, None), "unidad": "puntos"},
    "pts_mas":   {"etiqueta": "Más puntos", "est": "PTS", "sentido": "mas", "lineas": (114.5, 226.5), "unidad": "puntos"},
    "pts_menos": {"etiqueta": "Menos puntos", "est": "PTS", "sentido": "menos", "lineas": (112.5, 224.5), "unidad": "puntos"},
    "pt1_mas":   {"etiqueta": "Más puntos en la 1.ª mitad", "est": "PT1", "sentido": "mas", "lineas": (57.5, 114.5),
                  "unidad": "puntos en la 1.ª mitad"},
    "pt1_menos": {"etiqueta": "Menos puntos en la 1.ª mitad", "est": "PT1", "sentido": "menos", "lineas": (55.5, 112.5),
                  "unidad": "puntos en la 1.ª mitad"},
    "tri_mas":   {"etiqueta": "Más triples", "est": "TRI", "sentido": "mas", "lineas": (12.5, 25.5), "unidad": "triples"},
    "tri_menos": {"etiqueta": "Menos triples", "est": "TRI", "sentido": "menos", "lineas": (13.5, 27.5), "unidad": "triples"},
    "reb_mas":   {"etiqueta": "Más rebotes", "est": "REB", "sentido": "mas", "lineas": (44.5, 88.5), "unidad": "rebotes"},
    "ast_mas":   {"etiqueta": "Más asistencias", "est": "AST", "sentido": "mas", "lineas": (26.5, 52.5), "unidad": "asistencias"},
}
ALCANCES = {"equipo": "Del equipo", "partido": "Del partido (los dos)"}
# clave → etiqueta, línea por defecto, unidad, columnas que se suman, «Milestones» de DraftKings para la cuota de «Más de»
JUGADOR = {
    "PTS": ("Puntos", 24.5, "puntos", ("PTS",), "Points Milestones"),
    "REB": ("Rebotes", 9.5, "rebotes", ("REB",), "Rebounds Milestones"),
    "AST": ("Asistencias", 6.5, "asistencias", ("AST",), "Assists Milestones"),
    "3PM": ("Triples", 2.5, "triples", ("3PM",), "3-Point Field Goals Milestones"),
    "PRA": ("Puntos + rebotes + asistencias", 35.5, "P+R+A", ("PTS", "REB", "AST"), "Points + Assists + Rebounds Milestones"),
    "PR":  ("Puntos + rebotes", 30.5, "P+R", ("PTS", "REB"), "Points + Rebounds Milestones"),
    "PA":  ("Puntos + asistencias", 30.5, "P+A", ("PTS", "AST"), "Points + Assists Milestones"),
}
SENTIDOS = {"mas": "Más de", "menos": "Menos de"}
PARTIDOS_OPCIONES = [5, 8, 10]
MIN_PARTIDOS = 4
DIAS = 45
MARGEN_MILESTONE = 1.06   # la cuota de un solo lado trae ~6 % de margen: se descuenta para estimar la probabilidad de la casa

_SB = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard"
_ODDS = "https://sports.core.api.espn.com/v2/sports/basketball/leagues/nba/events/{e}/competitions/{e}/odds"
_STATS = {"points": "PTS", "threePointFieldGoalsMade": "TRI", "rebounds": "REB", "assists": "AST"}


# ================================================================ lógica pura
def _f(v) -> float | None:
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def signo(x: float) -> str:
    """Hándicap con signo tipográfico: −4,5 / +6,5."""
    return f"{x:+g}".replace(".", ",").replace("-", "−")


def valor(row: dict, est: str, alcance: str) -> float | None:
    """Valor del mercado en un partido: diferencia de puntos (RES/HAND), del equipo o del partido (los dos sumados)."""
    if est in ("RES", "HAND"):
        return row["gf"] - row["gc"]
    a = row["yo"].get(est)
    if alcance == "equipo" or a is None:
        return a
    b = row["rv"].get(est)
    return None if b is None else a + b


def cumple(v: float, mk: dict, linea: float | None) -> bool:
    if mk["est"] == "RES":
        return v > 0 if mk["sentido"] == "mas" else v < 0
    if mk["est"] == "HAND":
        return v + linea > 0          # `linea` = hándicap del equipo (−4,5: gana por 5 o más)
    return v > linea if mk["sentido"] == "mas" else v < linea


def evaluar(rows: list[dict], mercado: str, alcance: str, linea: float | None, n: int) -> dict | None:
    mk = MERCADOS[mercado]
    pares = [(r, valor(r, mk["est"], alcance)) for r in rows]
    pares = [(r, v) for r, v in pares if v is not None][-n:]
    vals = [v for _, v in pares]
    return ac.evaluar_vals(vals, [cumple(v, mk, linea) for v in vals], [r for r, _ in pares], MIN_PARTIDOS)


def ranking(equipos: dict[str, dict], mercado: str, alcance: str, linea: float | None, n: int) -> list[dict]:
    out = []
    for tid, d in equipos.items():
        ev = evaluar(d["rows"], mercado, alcance, linea, n)
        if ev:
            out.append(dict(ev, tid=tid, eq=d["eq"]))
    return ac.ordenar(out, MERCADOS[mercado]["sentido"] == "menos")


def valor_jugador(fila: dict, cols: tuple) -> float | None:
    vals = [fila.get(c) for c in cols]
    return None if any(v is None for v in vals) else float(sum(vals))


def evaluar_jugador(filas: list[dict], clave: str, sentido: str, linea: float, n: int) -> dict | None:
    cols = JUGADOR[clave][3]
    pares = [(f, valor_jugador(f, cols)) for f in filas if (f.get("MIN") or 0) > 0]
    pares = [(f, v) for f, v in pares if v is not None][-n:]
    vals = [v for _, v in pares]
    oks = [v > linea if sentido == "mas" else v < linea for v in vals]
    return ac.evaluar_vals(vals, oks, [f for f, _ in pares], MIN_PARTIDOS)


def ranking_jugadores(jugadores: list[dict], clave: str, sentido: str, linea: float, n: int) -> list[dict]:
    out = []
    for j in jugadores:
        ev = evaluar_jugador(j["filas"], clave, sentido, linea, n)
        if ev:
            out.append(dict(ev, jug=j))
    return ac.ordenar(out, sentido == "menos")


def cuotas(odds: dict) -> dict:
    """Cuotas decimales del partido (bloque `odds` del marcador de ESPN): ganador, hándicap y total con sus precios."""
    import pronostico_partido as pp
    odds = odds or {}

    def fase(nodo):
        nodo = nodo or {}
        return nodo.get("current") or nodo.get("close") or nodo.get("open") or {}
    ml, ps, tot = odds.get("moneyline") or {}, odds.get("pointSpread") or {}, odds.get("total") or {}
    out = {"casa": str((odds.get("provider") or {}).get("name") or "la casa"), "ml": {}, "sp_line": {}, "sp": {}}
    for lado in ("home", "away"):
        c = pp._decimal(fase(ml.get(lado)).get("odds"))
        if c:
            out["ml"][lado] = c
        ln, c = _f(fase(ps.get(lado)).get("line")), pp._decimal(fase(ps.get(lado)).get("odds"))
        if ln is not None and c:
            out["sp_line"][lado], out["sp"][lado] = ln, c
    o, u = fase(tot.get("over")), fase(tot.get("under"))
    ln = _f(str(o.get("line") or "").lstrip("ou"))
    if ln is not None and pp._decimal(o.get("odds")) and pp._decimal(u.get("odds")):
        out.update(tot_line=ln, over=pp._decimal(o.get("odds")), under=pp._decimal(u.get("odds")))
    return out


def _p_dos(c: float, c2: float | None) -> float | None:
    """Probabilidad sin margen de un lado de un mercado de dos opciones."""
    return (1 / c) / (1 / c + 1 / c2) if c and c2 else None


# ================================================================ datos (ESPN)
def _equipo(c: dict) -> dict:
    t = c.get("team") or {}
    ab = str(t.get("abbreviation") or "")
    return {"id": str(t.get("id") or ""), "nombre": t.get("displayName") or ab or "?", "corto": t.get("shortDisplayName") or ab,
            "abbr": ab, "logo": t.get("logo") or f"https://a.espncdn.com/i/teamlogos/nba/500/{ab.lower()}.png"}


def _evento(e: dict) -> dict | None:
    comp = (e.get("competitions") or [{}])[0]
    tipo = (comp.get("status") or e.get("status") or {}).get("type") or {}
    cs = comp.get("competitors") or []
    loc = next((c for c in cs if c.get("homeAway") == "home"), None)
    vis = next((c for c in cs if c.get("homeAway") == "away"), None)
    if not loc or not vis:
        return None
    st_eq = {}
    for c in (loc, vis):
        d = {_STATS[s["name"]]: _f(s.get("displayValue", s.get("value"))) for s in c.get("statistics") or [] if s.get("name") in _STATS}
        cuartos = [_f(x.get("value")) for x in c.get("linescores") or []]
        if len(cuartos) >= 2 and None not in cuartos[:2]:
            d["PT1"] = cuartos[0] + cuartos[1]
        st_eq[_equipo(c)["id"]] = d
    odds = comp.get("odds") or []
    terminado = bool(tipo.get("completed")) or tipo.get("state") == "post"
    return {"id": str(e.get("id")), "fecha": str(e.get("date") or comp.get("date") or ""),
            "estado": "post" if terminado else tipo.get("state") or "pre", "local": _equipo(loc), "visita": _equipo(vis),
            "gl": _f(loc.get("score")), "gv": _f(vis.get("score")), "st": st_eq,
            "odds": odds[0] if odds and isinstance(odds[0], dict) else {}}


def _pedir_dia(dia: str) -> list[dict]:
    from common import get_json
    js = get_json(_SB, params={"dates": dia, "limit": 100}, timeout=12, retries=1)
    return [ev for ev in (_evento(e) for e in (js or {}).get("events") or []) if ev]


@st.cache_data(ttl=6 * 3600, show_spinner=False)
def _dia_pasado(dia: str) -> list[dict]:
    return _pedir_dia(dia)


@st.cache_data(ttl=600, show_spinner=False)
def _dia_reciente(dia: str) -> list[dict]:
    return _pedir_dia(dia)


def _dia(fecha: _dt.date) -> list[dict] | None:
    try:
        f = _dia_pasado if fecha < _dt.date.today() - _dt.timedelta(days=1) else _dia_reciente
        return f(fecha.strftime("%Y%m%d"))
    except Exception:  # noqa: BLE001  (un día que falla no tumba el análisis; no queda en caché)
        return None


@st.cache_data(ttl=900, show_spinner=False)
def partidos_nba() -> tuple[list[dict], list[dict]]:
    """(terminados, por jugar): los últimos 45 días y los próximos 3."""
    hoy = _dt.date.today()
    dias = [hoy - _dt.timedelta(days=d) for d in range(DIAS, -1, -1)] + [hoy + _dt.timedelta(days=d) for d in (1, 2, 3)]
    with ThreadPoolExecutor(max_workers=12) as pool:
        listas = list(pool.map(_dia, dias))
    if all(lst is None for lst in listas):
        raise RuntimeError("ESPN no entregó partidos de la NBA")
    vistos, terminados, proximos = set(), [], []
    for e in (e for lst in listas if lst for e in lst):
        if e["id"] in vistos:
            continue
        vistos.add(e["id"])
        if e["estado"] == "post" and e["gl"] is not None and e["gv"] is not None:
            terminados.append(e)
        elif e["estado"] == "pre":
            proximos.append(e)
    return sorted(terminados, key=lambda e: e["fecha"]), sorted(proximos, key=lambda e: e["fecha"])


def series(terminados: list[dict]) -> dict[str, dict]:
    """{id de equipo: {"eq", "rows"}} con cada partido desde su punto de vista (del más antiguo al más reciente)."""
    equipos: dict[str, dict] = {}
    for e in terminados:
        for yo, rv, gf, gc, local in ((e["local"], e["visita"], e["gl"], e["gv"], True),
                                      (e["visita"], e["local"], e["gv"], e["gl"], False)):
            d = equipos.setdefault(yo["id"], {"eq": yo, "rows": []})
            d["rows"].append({"id": e["id"], "fecha": e["fecha"][:10], "rival": rv, "local": local, "gf": gf, "gc": gc,
                              "yo": dict(e["st"].get(yo["id"]) or {}), "rv": dict(e["st"].get(rv["id"]) or {})})
    return equipos


def proximo(proximos: list[dict], *, tid: str = "", abbr: str = "") -> dict | None:
    ahora = _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M")
    for e in proximos:
        ids = (e["local"]["id"], e["visita"]["id"]) if tid else (e["local"]["abbr"], e["visita"]["abbr"])
        if (tid or abbr) in ids and e["fecha"][:16] >= ahora:
            return e
    return None


@st.cache_data(ttl=1800, show_spinner=False)
def jugadores_nba() -> list[dict]:
    """Líderes de la NBA (puntos, rebotes, asistencias y triples) con su registro partido a partido de la temporada."""
    import nba
    import nba_h2h_jugadores as h
    import rachas
    from common import get_json
    try:
        js = get_json(rachas._NBA_LIDERES, timeout=12)
    except Exception:  # noqa: BLE001
        js = {}
    jugadores: dict[str, dict] = {}
    for cat in (js.get("leaders") or {}).get("categories") or []:
        if cat.get("name") not in rachas._CATS_NBA:
            continue
        for lid in cat.get("leaders") or []:
            a = lid.get("athlete") or {}
            if a.get("id") and a["id"] not in jugadores:
                jugadores[a["id"]] = {"id": str(a["id"]), "nombre": a.get("displayName") or "?",
                                      "equipo": (lid.get("team") or {}).get("abbreviation") or "",
                                      "foto": (a.get("headshot") or {}).get("href")
                                      or f"https://a.espncdn.com/i/headshots/nba/players/full/{a['id']}.png"}
    if not jugadores:
        jugadores = {pid: {"id": pid, "nombre": nom, "equipo": eq,
                           "foto": f"https://a.espncdn.com/i/headshots/nba/players/full/{pid}.png"}
                     for pid, nom, eq in rachas._NBA_RESPALDO}
    temporada = nba.temporada_actual()
    with ThreadPoolExecutor(max_workers=8) as pool:
        logs = list(pool.map(lambda j: h._partidos(j["id"], temporada), jugadores.values()))
    if not any(logs):
        raise RuntimeError("ESPN no entregó partidos de jugadores NBA")
    limite = (_dt.date.today() - _dt.timedelta(days=15)).isoformat()
    out = []
    for j, filas in zip(jugadores.values(), logs):
        filas = sorted((f for f in filas or [] if f.get("fecha")), key=lambda f: f["fecha"])
        if filas and filas[-1]["fecha"] >= limite:   # solo los que están jugando (no lesionados largos)
            out.append(dict(j, filas=filas))
    return out


@st.cache_data(ttl=600, show_spinner=False)
def milestones(evento: str) -> dict:
    """{(tipo, id de jugador, objetivo): cuota decimal} de los «Milestones» de DraftKings (p. ej. 25+ puntos)."""
    from common import get_json
    try:
        lst = (get_json(_ODDS.format(e=evento), timeout=12, retries=1) or {}).get("items") or []
    except Exception:  # noqa: BLE001
        return {}
    casas = [it for it in lst if (it.get("propBets") or {}).get("$ref")
             and "live" not in str((it.get("provider") or {}).get("name", "")).lower()]
    if not casas:
        return {}
    url, items, pagina, paginas = casas[0]["propBets"]["$ref"], [], 1, 1
    while pagina <= min(paginas, 4):
        try:
            d = get_json(f"{url}{'&' if '?' in url else '?'}limit=1000&page={pagina}", timeout=12, retries=1) or {}
        except Exception:  # noqa: BLE001
            break
        items += d.get("items") or []
        paginas = int(d.get("pageCount") or 1)
        pagina += 1
    out: dict = {}
    for i in items:
        tipo = str((i.get("type") or {}).get("name") or "")
        if "Milestones" not in tipo or "Quarter" in tipo:
            continue
        ref = str((i.get("athlete") or {}).get("$ref") or "")
        aid = ref.split("/athletes/")[-1].split("?")[0] if "/athletes/" in ref else ""
        objetivo = _f(((i.get("current") or {}).get("target") or {}).get("value"))
        dec = _f(((i.get("odds") or {}).get("decimal") or {}).get("value"))
        if aid and objetivo is not None and dec and dec > 1.01:
            out.setdefault((tipo, aid, int(round(objetivo))), dec)
    return out


# ================================================================ apuesta sugerida
def apuesta_equipo(mejor: dict, equipos: dict, proximos: list[dict], mercado: str, alcance: str,
                   linea: float | None, n: int) -> dict:
    mk = MERCADOS[mercado]
    tid, nombre = mejor["tid"], mejor["eq"]["corto"]
    e = proximo(proximos, tid=tid)
    ap = {"partido": e, "cuota": None, "casa": "", "linea": linea, "nota": ""}
    if not e:
        ap["nota"] = "Sin partido programado en los próximos 3 días."
        return ap
    local = e["local"]["id"] == tid
    rival = e["visita"] if local else e["local"]
    lado, otro = ("home", "away") if local else ("away", "home")
    ap.update(prox_txt=f"{'vs' if local else '@'} {rival['corto']}", fecha_txt=ac.fecha_txt(e["fecha"]))
    cu = cuotas(e.get("odds"))
    ev, ev_r, p_mkt = mejor, None, None
    mas = mk["sentido"] == "mas"
    if mk["est"] == "RES":
        mio, suyo = (lado, otro) if mas else (otro, lado)
        ap["texto"] = f"Gana {nombre}" if mas else f"Gana {rival['corto']} (pierde {nombre})"
        if cu["ml"].get(mio):
            ap.update(cuota=cu["ml"][mio], casa=cu["casa"])
            p_mkt = _p_dos(cu["ml"][mio], cu["ml"].get(suyo))
        if rival["id"] in equipos:   # el rival, con el mercado opuesto: si nuestro equipo gana, el rival pierde
            ev_r = evaluar(equipos[rival["id"]]["rows"], "pierde" if mas else "gana", alcance, None, n)
    elif mk["est"] == "HAND":
        ln = cu["sp_line"].get(lado)
        if ln is not None:
            if abs(ln - linea) > 1e-9:
                ap["nota"] = f"La casa ofrece {nombre} {signo(ln)}: se usa esa línea (pediste {signo(linea)})."
            linea = ln
            ev = evaluar(equipos[tid]["rows"], mercado, alcance, ln, n) or mejor
            ap.update(cuota=cu["sp"][lado], casa=cu["casa"], linea=ln)
            p_mkt = _p_dos(cu["sp"][lado], cu["sp"].get(otro))
        ap["texto"] = f"{nombre} {signo(linea)} (hándicap)"
    else:
        if mk["est"] == "PTS" and alcance == "partido" and cu.get("tot_line") is not None:
            ln = cu["tot_line"]
            if abs(ln - linea) > 1e-9:
                ap["nota"] = f"La casa ofrece {ac.n(ln)} puntos en el partido: se usa esa línea (pediste {ac.n(linea)})."
            linea = ln
            c, c2 = (cu["over"], cu["under"]) if mas else (cu["under"], cu["over"])
            ap.update(cuota=c, casa=cu["casa"], linea=ln)
            p_mkt = _p_dos(c, c2)
            ev = evaluar(equipos[tid]["rows"], mercado, alcance, ln, n) or mejor
        if alcance == "partido" and rival["id"] in equipos:
            ev_r = evaluar(equipos[rival["id"]]["rows"], mercado, alcance, linea, n)
        quien = f"de {nombre}" if alcance == "equipo" else "en el partido"
        ap["texto"] = f"{'Más' if mas else 'Menos'} de {ac.n(linea)} {mk['unidad']} {quien}"
    hits, total = ev["hits"], ev["n"]
    if ev_r:
        hits, total = hits + ev_r["hits"], total + ev_r["n"]
        ap["con_rival"] = True
    return ac.cerrar_apuesta(ap, hits, total, p_mkt)


def apuesta_jugador(mejor: dict, proximos: list[dict], clave: str, sentido: str, linea: float,
                    cuotas_props: dict | None = None) -> dict:
    """`cuotas_props` permite inyectar los «Milestones» (tests); si no, se piden a ESPN."""
    jug = mejor["jug"]
    etiqueta, _def, unidad, _cols, tipo = JUGADOR[clave]
    e = proximo(proximos, abbr=jug["equipo"])
    ap = {"partido": e, "cuota": None, "casa": "", "linea": linea, "nota": ""}
    if not e:
        ap["nota"] = "Sin partido programado en los próximos 3 días."
        return ap
    local = e["local"]["abbr"] == jug["equipo"]
    rival = e["visita"] if local else e["local"]
    ap.update(prox_txt=f"{jug['equipo']} {'vs' if local else '@'} {rival['corto']}", fecha_txt=ac.fecha_txt(e["fecha"]),
              texto=f"{jug['nombre']}: {SENTIDOS[sentido].lower()} {ac.n(linea)} {unidad}")
    p_mkt = None
    if sentido == "mas":   # «Más de 24,5» = 25+ puntos: el Milestone de DraftKings con ese objetivo
        props = cuotas_props if cuotas_props is not None else milestones(e["id"])
        c = props.get((tipo, str(jug["id"]), math.floor(linea) + 1))
        if c:
            ap.update(cuota=c, casa="DraftKings")
            p_mkt = min(0.97, 1 / c / MARGEN_MILESTONE)
    else:
        ap["nota"] = "Las casas publican el «Menos de» de jugadores solo como línea del partido; compara con la tuya."
    return ac.cerrar_apuesta(ap, mejor["hits"], mejor["n"], p_mkt)


# ================================================================ vista
def _fichas_equipo(ev: dict, mercado: str) -> str:
    mk = MERCADOS[mercado]
    items = []
    for r, v, ok in zip(ev["rows"], ev["vals"], ev["oks"]):
        tip = f"{r['fecha']} · {'vs' if r['local'] else '@'} {r['rival']['corto']} · {ac.n(r['gf'], 0)}-{ac.n(r['gc'], 0)}"
        if mk["est"] == "RES":
            txt = "G" if v > 0 else "P"
        elif mk["est"] == "HAND":
            txt = signo(v)
            tip += f" · diferencia {txt}"
        else:
            txt = ac.n(v, 0)
            tip += f" · {txt} {mk['unidad']}"
        items.append((txt, ok, tip))
    return ac.fichas(items)


def _frase_equipo(mk: dict, alcance: str, linea) -> str:
    if mk["est"] == "RES":
        return f"{'victorias' if mk['sentido'] == 'mas' else 'derrotas'} seguidas"
    if mk["est"] == "HAND":
        return f"partidos seguidos cubriendo {signo(linea)}"
    quien = "" if alcance == "equipo" else " en sus partidos"
    return f"partidos seguidos con {'más' if mk['sentido'] == 'mas' else 'menos'} de {ac.n(linea)} {mk['unidad']}{quien}"


def _prox_tabla(e: dict | None, tid: str, mk: dict) -> str:
    if not e:
        return "—"
    local = e["local"]["id"] == tid
    rv = e["visita"] if local else e["local"]
    txt = f'{"vs" if local else "@"} {rv["corto"]}'
    if mk["est"] == "RES":
        cu = cuotas(e.get("odds"))
        lado = ("home" if local else "away") if mk["sentido"] == "mas" else ("away" if local else "home")
        if cu["ml"].get(lado):
            txt += f" · {ac.cuota_txt(cu['ml'][lado])}"
    return txt


@st.dialog("Analizar rachas de la NBA", width="large")
def dialogo() -> None:
    """Menú del botón «Analizar rachas»: equipos o jugadores, la línea y los partidos a revisar."""
    st.markdown('<div class="af-dlg-intro">Elige qué racha quieres encontrar. ScoreLine revisa todos los equipos (o los '
                'líderes de la liga), te muestra el que mejor la cumple y la compara con la cuota de la casa para su '
                'próximo partido.</div>', unsafe_allow_html=True)
    previo = st.session_state.get("anba_busqueda") or {}
    quien = st.segmented_control("¿De quién?", list(QUIENES), format_func=QUIENES.get, default=previo.get("quien", "equipos"),
                                 key="anba_quien") or "equipos"
    params: dict = {"quien": quien}
    if quien == "equipos":
        defecto = previo.get("mercado") if previo.get("mercado") in MERCADOS else "gana"
        mercado = st.pills("¿Qué racha buscas?", list(MERCADOS), format_func=lambda k: MERCADOS[k]["etiqueta"],
                           selection_mode="single", default=defecto, key="anba_mercado") or "gana"
        mk = MERCADOS[mercado]
        alcance, linea = "equipo", None
        if mk["est"] == "HAND":
            linea = st.number_input("Hándicap del equipo", min_value=-30.5, max_value=30.5, value=mk["lineas"][0], step=1.0,
                                    format="%+.1f", key="anba_hand")
            st.caption("−4,5 = gana por 5 o más puntos · +6,5 = gana o pierde por 6 o menos.")
        elif mk["est"] != "RES":
            c1, c2 = st.columns([1.4, 1])
            alcance = c1.segmented_control("¿Qué se mide?", list(ALCANCES), format_func=ALCANCES.get, default="equipo",
                                           key="anba_alcance") or "equipo"
            defecto_l = mk["lineas"][0 if alcance == "equipo" else 1]
            linea = c2.number_input(f"Línea ({mk['unidad']})", min_value=0.5, max_value=399.5, value=defecto_l, step=1.0,
                                    format="%.1f", key=f"anba_linea_{mercado}_{alcance}")
            st.caption(f"Se busca la racha de partidos seguidos con {'más' if mk['sentido'] == 'mas' else 'menos'} de "
                       f"{ac.n(linea)} {mk['unidad']} {'del equipo' if alcance == 'equipo' else 'sumando los dos equipos'}.")
        params.update(mercado=mercado, alcance=alcance, linea=float(linea) if linea is not None else None)
    else:
        defecto = previo.get("clave") if previo.get("clave") in JUGADOR else "PTS"
        clave = st.pills("¿Qué línea?", list(JUGADOR), format_func=lambda k: JUGADOR[k][0], selection_mode="single",
                         default=defecto, key="anba_clave") or "PTS"
        c1, c2 = st.columns([1.4, 1])
        sentido = c1.segmented_control("Lado", list(SENTIDOS), format_func=SENTIDOS.get, default="mas",
                                       key="anba_sentido") or "mas"
        linea = c2.number_input(f"Línea ({JUGADOR[clave][2]})", min_value=0.5, max_value=99.5, value=JUGADOR[clave][1],
                                step=1.0, format="%.1f", key=f"anba_jlinea_{clave}")
        st.caption(f"Se busca el jugador con más partidos seguidos con {SENTIDOS[sentido].lower()} {ac.n(linea)} "
                   f"{JUGADOR[clave][2]}, entre los líderes de la liga.")
        params.update(clave=clave, sentido=sentido, linea=float(linea))
    n = st.segmented_control("Partidos a revisar", PARTIDOS_OPCIONES, default=previo.get("n", 8), key="anba_n",
                             format_func=lambda x: f"Últimos {x}") or 8
    if st.button("🔍 Buscar la mejor racha", type="primary", use_container_width=True, key="anba_buscar"):
        st.session_state["anba_busqueda"] = dict(params, n=int(n))
        st.rerun()


def resultados(params: dict) -> None:
    st.markdown(ac.CSS, unsafe_allow_html=True)
    if params.get("quien") == "jugadores":
        _resultados_jugadores(params)
    else:
        _resultados_equipos(params)


def _resultados_equipos(params: dict) -> None:
    mk = MERCADOS[params["mercado"]]
    try:
        with st.spinner("Revisando los partidos de la NBA…"):
            terminados, proximos = partidos_nba()
            equipos = series(terminados)
            top = ranking(equipos, params["mercado"], params["alcance"], params.get("linea"), params["n"])
            ap = apuesta_equipo(top[0], equipos, proximos, params["mercado"], params["alcance"], params.get("linea"),
                                params["n"]) if top else None
    except Exception:  # noqa: BLE001
        st.warning("No pudimos leer los datos de ESPN ahora mismo. Intenta de nuevo en un momento.")
        return
    if not top:
        st.info("No hay suficientes partidos con ese dato para buscar la racha.")
        return
    mejor = top[0]
    alcance_txt = "" if mk["est"] in ("RES", "HAND") else f' · {ALCANCES[params["alcance"]].split(" (")[0].lower()}'
    stats_txt = ("Diferencia media " + signo(round(mejor["prom"], 1)) if mk["est"] in ("RES", "HAND")
                 else f"Promedio {ac.n(mejor['prom'])} {mk['unidad']} por partido")
    st.markdown(ac.tarjeta(f"{mk['etiqueta']}{alcance_txt} · NBA", mejor["eq"]["logo"], mejor["eq"]["nombre"],
                           _frase_equipo(mk, params["alcance"], params.get("linea")), mejor, stats_txt,
                           _fichas_equipo(mejor, params["mercado"]),
                           ac.bloque_apuesta(ap, "(sumando los del rival)" if ap.get("con_rival") else "")),
                unsafe_allow_html=True)
    st.markdown(f'<div class="af-sub">Ranking de la NBA · últimos {params["n"]} partidos</div>', unsafe_allow_html=True)
    filas = [{"img": r["eq"]["logo"], "nombre": r["eq"]["corto"], "racha": r["racha"], "hits": r["hits"], "n": r["n"],
              "prom_txt": signo(round(r["prom"], 1)) if mk["est"] in ("RES", "HAND") else ac.n(r["prom"]),
              "prox": _prox_tabla(proximo(proximos, tid=r["tid"]), r["tid"], mk)} for r in top[:10]]
    st.markdown(ac.tabla(filas, "Equipo", "Dif." if mk["est"] in ("RES", "HAND") else "Prom."), unsafe_allow_html=True)
    st.markdown(ac.PIE, unsafe_allow_html=True)


def _resultados_jugadores(params: dict) -> None:
    clave, sentido, linea = params["clave"], params["sentido"], params["linea"]
    etiqueta, _def, unidad, _cols, _tipo = JUGADOR[clave]
    try:
        with st.spinner("Revisando a los líderes de la NBA…"):
            jugadores = jugadores_nba()
            _terminados, proximos = partidos_nba()
            top = ranking_jugadores(jugadores, clave, sentido, linea, params["n"])
            ap = apuesta_jugador(top[0], proximos, clave, sentido, linea) if top else None
    except Exception:  # noqa: BLE001
        st.warning("No pudimos leer los datos de ESPN ahora mismo. Intenta de nuevo en un momento.")
        return
    if not top:
        st.info("No hay suficientes partidos para buscar esa racha.")
        return
    mejor = top[0]
    jug = mejor["jug"]
    items = [(ac.n(v, 0), ok, f"{f['fecha']} · {'vs' if f.get('sede') == 'Local' else '@'} {f.get('rival', '?')} · "
                              f"{ac.n(v, 0)} {unidad}") for f, v, ok in zip(mejor["rows"], mejor["vals"], mejor["oks"])]
    frase = f"partidos seguidos con {SENTIDOS[sentido].lower()} {ac.n(linea)} {unidad}"
    st.markdown(ac.tarjeta(f"{etiqueta} · {SENTIDOS[sentido].lower()} {ac.n(linea)} · NBA", jug["foto"],
                           f"{jug['nombre']} · {jug['equipo']}", frase, mejor,
                           f"Promedio {ac.n(mejor['prom'])} {unidad} por partido", ac.fichas(items),
                           ac.bloque_apuesta(ap), foto=True), unsafe_allow_html=True)
    st.markdown(f'<div class="af-sub">Ranking · líderes de la NBA · últimos {params["n"]} partidos</div>',
                unsafe_allow_html=True)
    filas = []
    for r in top[:10]:
        e = proximo(proximos, abbr=r["jug"]["equipo"])
        prox = "—"
        if e:
            local = e["local"]["abbr"] == r["jug"]["equipo"]
            prox = f'{"vs" if local else "@"} {(e["visita"] if local else e["local"])["corto"]}'
        filas.append({"img": r["jug"]["foto"], "nombre": f'{r["jug"]["nombre"]} ({r["jug"]["equipo"]})', "racha": r["racha"],
                      "hits": r["hits"], "n": r["n"], "prom_txt": ac.n(r["prom"]), "prox": prox})
    st.markdown(ac.tabla(filas, "Jugador", "Prom.", foto=True), unsafe_allow_html=True)
    st.markdown(ac.PIE, unsafe_allow_html=True)
