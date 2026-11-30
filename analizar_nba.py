"""Rachas › NBA › Analizar: los mercados que publica la casa para los partidos de hoy y mañana, con SU línea, analizados
con los últimos partidos de cada equipo o jugador (igual que analizar_futbol.py para el fútbol).

Equipos: ganador del partido, hándicap, total del partido, puntos del equipo, total de la 1.ª mitad y triples del equipo.
Jugadores: puntos, rebotes, asistencias, triples, combinados (P+R+A, P+R, P+A, R+A), robos, tapones y robos + tapones.
Las líneas son las de DraftKings (vía ESPN): el usuario no escribe ninguna. De cada equipo o jugador con línea se mira
el % de aciertos con esa línea en sus últimos N partidos, el rendimiento (su promedio frente a la línea) y la racha
actual; se ordena en ese orden y se calcula la probabilidad ScoreLine y el valor esperado con la cuota.

Datos (ESPN): el marcador de cada día de los últimos DIAS días (puntos, cuartos, triples por equipo; sin pretemporada) y el
de los próximos días con la cuota del partido (ganador, hándicap y total). El resto de las líneas sale de los «propBets»
de DraftKings: cada línea viene dos veces y sin etiqueta, primero el «Más» y después el «Menos» (comprobado contra los
«Milestones», que sí son de un solo lado: coincidió en 164 de 164 líneas). Jugadores: su registro partido a partido.

Rentabilidad: la misma de fútbol (analizar_futbol.probabilidad / veredicto, vía analizar_comun.cerrar_apuesta).
"""
from __future__ import annotations

import datetime as _dt
import logging
import re
from concurrent.futures import ThreadPoolExecutor
from html import escape as _esc

import streamlit as st

import analizar_comun as ac

QUIENES = {"equipos": "Equipos", "jugadores": "Jugadores"}

# Equipos. clave → etiqueta, estadística, ¿del equipo o del partido?, sentido, unidad, de dónde sale la línea de la casa
# («ml» / «sp» / «tot»: el bloque de cuotas del partido; si no, el tipo de propBet de DraftKings)
MERCADOS = {
    "gana":      {"etiqueta": "Ganador del partido", "est": "RES", "alcance": "equipo", "sentido": "mas", "unidad": "victorias", "fuente": "ml"},
    "hand":      {"etiqueta": "Hándicap", "est": "HAND", "alcance": "equipo", "sentido": "mas", "unidad": "puntos", "fuente": "sp"},
    "tot_mas":   {"etiqueta": "Total del partido", "est": "PTS", "alcance": "partido", "sentido": "mas", "unidad": "puntos", "fuente": "tot"},
    "tot_menos": {"etiqueta": "Total del partido", "est": "PTS", "alcance": "partido", "sentido": "menos", "unidad": "puntos", "fuente": "tot"},
    "eq_mas":    {"etiqueta": "Puntos del equipo", "est": "PTS", "alcance": "equipo", "sentido": "mas", "unidad": "puntos",
                  "fuente": "Team Total Points"},
    "eq_menos":  {"etiqueta": "Puntos del equipo", "est": "PTS", "alcance": "equipo", "sentido": "menos", "unidad": "puntos",
                  "fuente": "Team Total Points"},
    "m1_mas":    {"etiqueta": "Total de la 1.ª mitad", "est": "PT1", "alcance": "partido", "sentido": "mas",
                  "unidad": "puntos en la 1.ª mitad", "fuente": "1st Half Total"},
    "m1_menos":  {"etiqueta": "Total de la 1.ª mitad", "est": "PT1", "alcance": "partido", "sentido": "menos",
                  "unidad": "puntos en la 1.ª mitad", "fuente": "1st Half Total"},
    "tri_mas":   {"etiqueta": "Triples del equipo", "est": "TRI", "alcance": "equipo", "sentido": "mas", "unidad": "triples",
                  "fuente": "Team Total 3-Pointers Made"},
    "tri_menos": {"etiqueta": "Triples del equipo", "est": "TRI", "alcance": "equipo", "sentido": "menos", "unidad": "triples",
                  "fuente": "Team Total 3-Pointers Made"},
}
SUELTOS = ("gana", "hand")
GRUPOS = {"Total del partido": ("tot_mas", "tot_menos"), "Puntos del equipo": ("eq_mas", "eq_menos"),
          "Total de la 1.ª mitad": ("m1_mas", "m1_menos"), "Triples del equipo": ("tri_mas", "tri_menos")}

# Jugadores. clave → etiqueta, unidad, columnas del registro que se suman, tipo de propBet de DraftKings (más/menos)
JUGADOR = {
    "PTS": ("Puntos", "puntos", ("PTS",), "Total Points"),
    "REB": ("Rebotes", "rebotes", ("REB",), "Total Rebounds"),
    "AST": ("Asistencias", "asistencias", ("AST",), "Total Assists"),
    "3PM": ("Triples", "triples", ("3PM",), "Total 3-Point Field Goals"),
    "PRA": ("Puntos + rebotes + asistencias", "P+R+A", ("PTS", "REB", "AST"), "Total Points, Rebounds, and Assists"),
    "PR":  ("Puntos + rebotes", "P+R", ("PTS", "REB"), "Total Points and Rebounds"),
    "PA":  ("Puntos + asistencias", "P+A", ("PTS", "AST"), "Total Points and Assists"),
    "RA":  ("Rebotes + asistencias", "R+A", ("REB", "AST"), "Total Assists and Rebounds"),
    "STL": ("Robos", "robos", ("STL",), "Total Steals"),
    "BLK": ("Tapones", "tapones", ("BLK",), "Total Blocks"),
    "SB":  ("Robos + tapones", "robos + tapones", ("STL", "BLK"), "Total Steals and Blocks"),
}
SENTIDOS = {"mas": "Más de", "menos": "Menos de"}
TIPOS_CASA = {m["fuente"] for m in MERCADOS.values() if m["fuente"] not in ("ml", "sp", "tot")} | {j[3] for j in JUGADOR.values()}

PARTIDOS_OPCIONES = [5, 10, 15, 20, 25]
PARTIDOS_DEFECTO = 10
MIN_PARTIDOS = 4
DIAS = 75            # días de partidos de equipos que se leen: alcanza para 25 partidos (la NBA juega cada ~2 días)
DIAS_PROXIMOS = 2    # hoy y mañana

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
        return v > 0
    if mk["est"] == "HAND":
        return v + linea > 0          # `linea` = hándicap del equipo (−4,5: gana por 5 o más)
    return v > linea if mk["sentido"] == "mas" else v < linea


def evaluar(rows: list[dict], mercado: str, linea: float | None, n: int) -> dict | None:
    """Últimos `n` partidos de un equipo con la línea de la casa: aciertos, promedio, racha actual y cada valor."""
    mk = MERCADOS[mercado]
    pares = [(r, valor(r, mk["est"], mk["alcance"])) for r in rows]
    pares = [(r, v) for r, v in pares if v is not None][-n:]
    vals = [v for _, v in pares]
    return ac.evaluar_vals(vals, [cumple(v, mk, linea) for v in vals], [r for r, _ in pares], MIN_PARTIDOS)


def evaluar_jugador(filas: list[dict], clave: str, sentido: str, linea: float, n: int) -> dict | None:
    cols = JUGADOR[clave][2]
    pares = [(f, sum(f[c] for c in cols)) for f in filas
             if (f.get("MIN") or 0) > 0 and all(f.get(c) is not None for c in cols)][-n:]
    vals = [float(v) for _, v in pares]
    oks = [v > linea if sentido == "mas" else v < linea for v in vals]
    return ac.evaluar_vals(vals, oks, [f for f, _ in pares], MIN_PARTIDOS)


def margen(ev: dict, est: str, sentido: str, linea: float | None) -> float:
    """Rendimiento frente a la línea: cuánto la supera en promedio, a favor de la apuesta (positivo = mejor)."""
    if est == "RES":
        return ev["prom"]
    if est == "HAND":
        return ev["prom"] + linea
    return (ev["prom"] - linea) if sentido == "mas" else (linea - ev["prom"])


def ordenar(opciones: list[dict]) -> list[dict]:
    """% de aciertos con la línea de la casa, después el rendimiento (promedio frente a la línea) y después la racha."""
    return sorted(opciones, key=lambda o: (-o["ev"]["hits"] / o["ev"]["n"], -o["margen"], -o["ev"]["racha"]))


def juntar(ev_a: dict | None, ev_b: dict | None) -> dict | None:
    """Mercado del partido (total, 1.ª mitad): los dos equipos con la misma línea. Aciertos sumados; la racha es la que
    llevan los dos a la vez (la menor); las fichas son las del local."""
    if not ev_a or not ev_b:
        return ev_a or ev_b
    vals = ev_a["vals"] + ev_b["vals"]
    return dict(ev_a, hits=ev_a["hits"] + ev_b["hits"], n=ev_a["n"] + ev_b["n"], prom=sum(vals) / len(vals),
                racha=min(ev_a["racha"], ev_b["racha"]), rival=ev_b)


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


def props(items: list[dict]) -> dict:
    """Líneas de la casa desde los propBets: {(tipo, id de jugador o equipo, "" si es del partido): {linea, mas, menos}}.
    Cada línea viene dos veces y sin etiqueta: primero el «Más» y después el «Menos». Se toma la primera línea completa
    de cada (tipo, sujeto)."""
    out: dict = {}
    pendiente: dict = {}
    for i in items:
        tipo = str((i.get("type") or {}).get("name") or "")
        if tipo not in TIPOS_CASA:
            continue
        ref = str((i.get("athlete") or {}).get("$ref") or (i.get("team") or {}).get("$ref") or "")
        m = re.search(r"/(?:athletes|teams)/(\d+)", ref)
        clave = (tipo, m.group(1) if m else "")
        if clave in out:
            continue
        odds = i.get("odds") or {}
        linea = _f((odds.get("total") or {}).get("value"))
        if linea is None:
            linea = _f(((i.get("current") or {}).get("target") or {}).get("value"))
        dec = _f((odds.get("decimal") or {}).get("value"))
        if linea is None or not dec or dec <= 1.0:
            continue
        previa = pendiente.pop(clave, None)
        if previa and previa[0] == linea:
            out[clave] = {"linea": linea, "mas": previa[1], "menos": dec}
        else:
            pendiente[clave] = (linea, dec)
    return out


def _p_dos(c: float | None, c2: float | None) -> float | None:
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
            "temporada": int((e.get("season") or {}).get("type") or 2),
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
    """(terminados, por jugar): los últimos DIAS días (sin pretemporada) y los próximos DIAS_PROXIMOS."""
    hoy = _dt.date.today()
    dias = ([hoy - _dt.timedelta(days=d) for d in range(DIAS, -1, -1)]
            + [hoy + _dt.timedelta(days=d) for d in range(1, DIAS_PROXIMOS + 1)])
    with ThreadPoolExecutor(max_workers=12) as pool:
        listas = list(pool.map(_dia, dias))
    if all(lst is None for lst in listas):
        raise RuntimeError("ESPN no entregó partidos de la NBA")
    vistos, terminados, proximos = set(), [], []
    for e in (e for lst in listas if lst for e in lst):
        if e["id"] in vistos or e.get("temporada", 2) == 1:   # 1 = pretemporada (los días en caché de antes no la traen)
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


@st.cache_data(ttl=600, show_spinner=False)
def props_evento(evento: str) -> dict:
    """Líneas de DraftKings de un partido (ver props). {} si la casa aún no las publica."""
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
    return props(items)


def _lineas(proximos: list[dict]) -> dict[str, dict]:
    """{id del partido: líneas de DraftKings} de los próximos partidos (a la vez)."""
    with ThreadPoolExecutor(max_workers=8) as pool:
        return dict(zip((e["id"] for e in proximos), pool.map(lambda e: props_evento(e["id"]), proximos)))


def _info_jugadores() -> dict[str, dict]:
    """{id: {nombre, equipo}} de los planteles actuales (la misma lista de la vista Jugadores)."""
    try:
        import favoritos_datos as fd
        return fd.jugadores_info()
    except Exception:  # noqa: BLE001
        return {}


def registros(ids: list[str]) -> dict[str, list[dict]]:
    """Registro partido a partido de la temporada de cada jugador (a la vez), del más antiguo al más reciente."""
    import nba
    import nba_h2h_jugadores as h
    temporada = nba.temporada_actual()
    with ThreadPoolExecutor(max_workers=8) as pool:
        logs = list(pool.map(lambda pid: h._partidos(pid, temporada), ids))
    return {pid: sorted((f for f in filas or [] if f.get("fecha")), key=lambda f: f["fecha"]) for pid, filas in zip(ids, logs)}


# ================================================================ opciones (una por equipo, partido o jugador con línea)
def _partido_txt(e: dict, local: bool | None = None) -> str:
    if local is None:
        return f'{e["visita"]["corto"]} @ {e["local"]["corto"]}'
    rival = e["visita"] if local else e["local"]
    return f'{"vs" if local else "@"} {rival["corto"]}'


def _base(e: dict, linea, cuota, otra, casa: str, texto: str) -> dict:
    return {"partido": e, "linea": linea, "cuota": cuota, "cuota_otra": otra, "casa": casa, "texto": texto,
            "fecha_txt": ac.fecha_txt(e["fecha"])}


def opciones_equipos(mercado: str, equipos: dict[str, dict], proximos: list[dict], lineas: dict[str, dict], n: int) -> list[dict]:
    """Cada equipo (o partido, en los mercados del partido) con la línea de la casa, evaluado con sus últimos n partidos."""
    mk = MERCADOS[mercado]
    mas = mk["sentido"] == "mas"
    out = []
    for e in proximos:
        cu = cuotas(e.get("odds"))
        if mk["alcance"] == "partido":
            if mk["fuente"] == "tot":
                ln, c_mas, c_menos = cu.get("tot_line"), cu.get("over"), cu.get("under")
            else:
                p = lineas.get(e["id"], {}).get((mk["fuente"], ""))
                ln, c_mas, c_menos = (p["linea"], p["mas"], p["menos"]) if p else (None, None, None)
            if ln is None:
                continue
            ev = juntar(evaluar(equipos.get(e["local"]["id"], {}).get("rows", []), mercado, ln, n),
                        evaluar(equipos.get(e["visita"]["id"], {}).get("rows", []), mercado, ln, n))
            if not ev:
                continue
            c, c2 = (c_mas, c_menos) if mas else (c_menos, c_mas)
            texto = f'{SENTIDOS[mk["sentido"]]} {ac.n(ln)} {mk["unidad"]} en el partido'
            out.append(dict(_base(e, ln, c, c2, cu["casa"] if mk["fuente"] == "tot" else "DraftKings", texto),
                            ev=ev, margen=margen(ev, mk["est"], mk["sentido"], ln), img=e["local"]["logo"],
                            nombre=_partido_txt(e), sub="", prox=_partido_txt(e)))
            continue
        for lado, eq, local in (("home", e["local"], True), ("away", e["visita"], False)):
            otro = "away" if lado == "home" else "home"
            if mk["fuente"] == "ml":
                ln, c, c2 = None, cu["ml"].get(lado), cu["ml"].get(otro)
                texto = f'Gana {eq["corto"]}'
                if not c:
                    continue
            elif mk["fuente"] == "sp":
                ln, c, c2 = cu["sp_line"].get(lado), cu["sp"].get(lado), cu["sp"].get(otro)
                if ln is None:
                    continue
                texto = f'{eq["corto"]} {signo(ln)} (hándicap)'
            else:
                p = lineas.get(e["id"], {}).get((mk["fuente"], eq["id"]))
                if not p:
                    continue
                ln = p["linea"]
                c, c2 = (p["mas"], p["menos"]) if mas else (p["menos"], p["mas"])
                texto = f'{eq["corto"]}: {SENTIDOS[mk["sentido"]].lower()} {ac.n(ln)} {mk["unidad"]}'
            ev = evaluar(equipos.get(eq["id"], {}).get("rows", []), mercado, ln, n)
            if not ev:
                continue
            casa = cu["casa"] if mk["fuente"] in ("ml", "sp") else "DraftKings"
            out.append(dict(_base(e, ln, c, c2, casa, texto), ev=ev, margen=margen(ev, mk["est"], mk["sentido"], ln),
                            img=eq["logo"], nombre=eq["nombre"], sub=_partido_txt(e, local),
                            prox=f'{eq["corto"]} {_partido_txt(e, local)}'))
    return ordenar(out)


def opciones_jugadores(clave: str, sentido: str, proximos: list[dict], lineas: dict[str, dict], info: dict[str, dict],
                       filas: dict[str, list[dict]], n: int) -> list[dict]:
    """Cada jugador con línea de la casa en ese mercado, evaluado con sus últimos n partidos."""
    etiqueta, unidad, _cols, tipo = JUGADOR[clave]
    mas = sentido == "mas"
    out = []
    for e in proximos:
        for (t, pid), p in lineas.get(e["id"], {}).items():
            if t != tipo or not pid:
                continue
            ev = evaluar_jugador(filas.get(pid) or [], clave, sentido, p["linea"], n)
            if not ev:
                continue
            j = info.get(pid) or {}
            local = j.get("equipo") == e["local"]["abbr"] if j.get("equipo") else None
            nombre = j.get("nombre") or "Jugador"
            c, c2 = (p["mas"], p["menos"]) if mas else (p["menos"], p["mas"])
            texto = f"{nombre}: {SENTIDOS[sentido].lower()} {ac.n(p['linea'])} {unidad}"
            sub = (f'{j.get("equipo")} {_partido_txt(e, local)}' if local is not None else _partido_txt(e))
            out.append(dict(_base(e, p["linea"], c, c2, "DraftKings", texto), ev=ev, img=foto(pid), nombre=nombre,
                            sub=sub, prox=sub, margen=margen(ev, "N", sentido, p["linea"]), pid=pid))
    return ordenar(out)


def foto(pid: str) -> str:
    return f"https://a.espncdn.com/i/headshots/nba/players/full/{pid}.png"


def jugadores_con_linea(clave: str, proximos: list[dict], lineas: dict[str, dict]) -> list[str]:
    tipo = JUGADOR[clave][3]
    return sorted({pid for e in proximos for (t, pid) in lineas.get(e["id"], {}) if t == tipo and pid})


def apuesta(op: dict) -> dict:
    """La apuesta sugerida de una opción: su línea y cuota de la casa, la probabilidad ScoreLine y el valor esperado."""
    ap = {"partido": op["partido"], "cuota": op["cuota"], "casa": op["casa"], "linea": op["linea"], "texto": op["texto"],
          "prox_txt": op.get("prox") or _partido_txt(op["partido"]), "fecha_txt": op["fecha_txt"], "nota": ""}
    return ac.cerrar_apuesta(ap, op["ev"]["hits"], op["ev"]["n"], _p_dos(op["cuota"], op["cuota_otra"]))


# ================================================================ menú
_K_TIPO, _K_JTIPO = "anba_tipo", "anbj_tipo"


def texto_menu(clave: str) -> str:
    mk = MERCADOS[clave]
    if clave in SUELTOS:
        return mk["etiqueta"]
    return f"{'Más' if mk['sentido'] == 'mas' else 'Menos'} de la línea de la casa"


@st.dialog("Analizar rachas de la NBA", width="large")
def dialogo() -> None:
    """Menú del botón «Analizar»: equipos o jugadores, el mercado de la casa y los partidos a revisar."""
    import analizar_futbol as af
    st.markdown(f"<style>{af.css_menu('anba')}{af.css_menu('anbj')}</style>", unsafe_allow_html=True)
    st.markdown('<div class="af-dlg-intro">Elige un mercado que publique la casa. ScoreLine toma la línea de DraftKings '
                'para cada partido de hoy y mañana, revisa los últimos partidos de cada equipo o jugador con esa línea y '
                'los ordena por % de aciertos, rendimiento frente a la línea y racha.</div>', unsafe_allow_html=True)
    previo = st.session_state.get("anba_busqueda") or {}
    quien = st.segmented_control("¿De quién?", list(QUIENES), format_func=QUIENES.get, default=previo.get("quien", "equipos"),
                                 key="anba_quien") or "equipos"
    params: dict = {"quien": quien}
    if quien == "equipos":
        if st.session_state.get(_K_TIPO) not in MERCADOS:
            st.session_state[_K_TIPO] = previo.get("mercado") if previo.get("mercado") in MERCADOS else "gana"
        actual = st.session_state[_K_TIPO]
        ac.selector("anba", _K_TIPO, [(c, texto_menu(c)) for c in SUELTOS],
                  [(g, [(c, texto_menu(c)) for c in cs]) for g, cs in GRUPOS.items()], actual,
                  lambda c: "más" if MERCADOS[c]["sentido"] == "mas" else "menos")
        params["mercado"] = actual
    else:
        defecto = f'{previo.get("clave")}:{previo.get("sentido")}' if previo.get("clave") in JUGADOR else "PTS:mas"
        if str(st.session_state.get(_K_JTIPO, "")).split(":")[0] not in JUGADOR:
            st.session_state[_K_JTIPO] = defecto
        actual = st.session_state[_K_JTIPO]
        ac.selector("anbj", _K_JTIPO, [],
                  [(et, [(f"{c}:mas", "Más de su línea"), (f"{c}:menos", "Menos de su línea")]) for c, (et, *_r) in JUGADOR.items()],
                  actual, lambda c: "más" if c.endswith(":mas") else "menos")
        clave, sentido = actual.split(":")
        params.update(clave=clave, sentido=sentido)
    previo_n = previo.get("n") if previo.get("n") in PARTIDOS_OPCIONES else PARTIDOS_DEFECTO
    n = st.segmented_control("Partidos a revisar", PARTIDOS_OPCIONES, default=previo_n, key="anba_n",
                             format_func=lambda x: f"Últimos {x}") or previo_n
    if st.button("🔍 Buscar las mejores líneas", type="primary", use_container_width=True, key="anba_buscar"):
        st.session_state["anba_busqueda"] = dict(params, n=int(n))
        st.rerun()


# ================================================================ resultados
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


def _linea_tarjeta(ev: dict, est: str, sentido: str, linea, unidad: str) -> str:
    """Bajo el nombre: «9 de 10 partidos con más de 10,5 puntos» (lo que destaca la cifra grande, el % de aciertos)."""
    if est == "RES":
        que = "ganados"
    elif est == "HAND":
        que = f"cubriendo {signo(linea)}"
    else:
        que = f"con {'más' if sentido == 'mas' else 'menos'} de {ac.n(linea)} {unidad}"
    return f"{ev['hits']} de {ev['n']} partidos {que}"


def _pct(ev: dict) -> int:
    return round(100 * ev["hits"] / ev["n"])


def tabla(opciones: list[dict], etiqueta: str, foto_: bool = False) -> str:
    """Ranking: línea y cuota de la casa, aciertos, promedio frente a la línea, racha y valor esperado."""
    filas = []
    for i, o in enumerate(opciones, start=1):
        ev, ap = o["ev"], o["ap"]
        ve = ap.get("ve")
        ve_txt = "—" if ve is None else f'{"+" if ve >= 0 else ""}{round(100 * ve)}%'
        ve_cls = "" if ve is None else (" is-ok" if ap.get("veredicto") == "rentable" else " is-no" if ap.get("veredicto") == "no" else "")
        linea = "—" if o["linea"] is None else (signo(o["linea"]) if o.get("hand") else ac.n(o["linea"]))
        rend = f'{"+" if o["margen"] >= 0 else ""}{ac.n(o["margen"])}'
        img = (f'<img class="{"af-av-s" if foto_ else ""}" src="{_esc(o["img"], quote=True)}" alt="" loading="lazy">'
               if o.get("img") else '<span></span>')
        filas.append(
            f'<div class="anba-row"><span class="anba-pos">{i}</span>{img}'
            f'<b class="anba-nom">{_esc(o["nombre"])}<small>{_esc(" · ".join(x for x in (o["sub"], o["fecha_txt"]) if x))}</small></b>'
            f'<span class="anba-ln">{_esc(linea)}</span><span class="anba-cu">{ac.cuota_txt(o["cuota"]) if o["cuota"] else "—"}</span>'
            f'<span class="anba-ac"><strong>{_pct(ev)}%</strong><small>{ev["hits"]}/{ev["n"]}</small></span>'
            f'<span class="anba-re">{_esc(rend)}</span><span class="anba-ra">{ev["racha"]}</span>'
            f'<span class="anba-ve{ve_cls}">{ve_txt}</span></div>')
    cab = (f'<div class="anba-row anba-cab"><span class="anba-pos">#</span><span></span><span class="anba-nom">{_esc(etiqueta)}</span>'
           '<span class="anba-ln">Línea</span><span class="anba-cu">Cuota</span><span class="anba-ac">Aciertos</span>'
           '<span class="anba-re" title="Promedio frente a la línea, a favor de la apuesta">Rend.</span>'
           '<span class="anba-ra" title="Partidos seguidos cumpliendo">Racha</span>'
           '<span class="anba-ve" title="Valor esperado con la cuota">Valor</span></div>')
    return f'<div class="anba-tabla">{cab}{"".join(filas)}</div>'


def resultados(params: dict) -> None:
    st.markdown(ac.CSS + CSS, unsafe_allow_html=True)
    if params.get("quien") == "jugadores":
        _resultados_jugadores(params)
    else:
        _resultados_equipos(params)


def _sin_lineas() -> None:
    st.info("La casa todavía no publica líneas para los partidos de hoy y mañana en este mercado. Prueba con otro mercado "
            "o vuelve más tarde.")


def _resultados_equipos(params: dict) -> None:
    mercado = params.get("mercado")
    if mercado not in MERCADOS:
        return
    mk = MERCADOS[mercado]
    try:
        with st.spinner("Leyendo las líneas de la casa y los partidos de la NBA…"):
            terminados, proximos = partidos_nba()
            equipos = series(terminados)
            lineas = _lineas(proximos) if mk["fuente"] not in ("ml", "sp", "tot") else {}
            ops = opciones_equipos(mercado, equipos, proximos, lineas, params["n"])
    except Exception:  # noqa: BLE001
        logging.getLogger(__name__).exception("analizador NBA")
        st.warning("No pudimos leer los datos de ESPN ahora mismo. Intenta de nuevo en un momento.")
        return
    if not ops:
        _sin_lineas()
        return
    for o in ops:
        o["ap"], o["hand"] = apuesta(o), mk["est"] == "HAND"
    mejor = ops[0]
    ev = mejor["ev"]
    titulo = mk["etiqueta"] + ("" if mercado in SUELTOS else f' · {"más" if mk["sentido"] == "mas" else "menos"}')
    rend = f'{"+" if mejor["margen"] >= 0 else ""}{ac.n(mejor["margen"])}'
    stats = (f"rendimiento {rend} " + ("puntos de diferencia" if mk["est"] in ("RES", "HAND") else
                                         f"{mk['unidad']} frente a la línea") + f" · racha actual {ev['racha']}")
    fichas = _fichas_equipo(ev, mercado)
    nota = "(sumando los del rival)" if ev.get("rival") else ""
    st.markdown(ac.tarjeta(f"{titulo} · NBA", mejor["img"], mejor["nombre"], "", ev, stats, fichas,
                           ac.bloque_apuesta(mejor["ap"], nota), prefijo="Mejor línea", numero=f"{_pct(ev)}%",
                           linea=_linea_tarjeta(ev, mk["est"], mk["sentido"], mejor["linea"], mk["unidad"])),
                unsafe_allow_html=True)
    st.markdown(f'<div class="af-sub">Ranking con las líneas de la casa · últimos {params["n"]} partidos de cada '
                f'{"partido (los dos equipos)" if mk["alcance"] == "partido" else "equipo"}</div>', unsafe_allow_html=True)
    st.markdown(tabla(ops[:15], "Partido" if mk["alcance"] == "partido" else "Equipo"), unsafe_allow_html=True)
    st.markdown(PIE, unsafe_allow_html=True)


def _resultados_jugadores(params: dict) -> None:
    clave, sentido = params.get("clave"), params.get("sentido")
    if clave not in JUGADOR or sentido not in SENTIDOS:
        return
    etiqueta, unidad, _cols, _tipo = JUGADOR[clave]
    try:
        with st.spinner("Leyendo las líneas de la casa y los partidos de cada jugador…"):
            _terminados, proximos = partidos_nba()
            lineas = _lineas(proximos)
            ids = jugadores_con_linea(clave, proximos, lineas)
            filas = registros(ids) if ids else {}
            ops = opciones_jugadores(clave, sentido, proximos, lineas, _info_jugadores(), filas, params["n"])
    except Exception:  # noqa: BLE001
        logging.getLogger(__name__).exception("analizador NBA")
        st.warning("No pudimos leer los datos de ESPN ahora mismo. Intenta de nuevo en un momento.")
        return
    if not ops:
        _sin_lineas()
        return
    for o in ops:
        o["ap"] = apuesta(o)
    mejor = ops[0]
    ev = mejor["ev"]
    items = [(ac.n(v, 0), ok, f"{f['fecha']} · {'vs' if f.get('sede') == 'Local' else '@'} {f.get('rival', '?')} · "
                              f"{ac.n(v, 0)} {unidad}") for f, v, ok in zip(ev["rows"], ev["vals"], ev["oks"])]
    rend = f'{"+" if mejor["margen"] >= 0 else ""}{ac.n(mejor["margen"])}'
    st.markdown(ac.tarjeta(f"{etiqueta} · {'más' if sentido == 'mas' else 'menos'} de su línea · NBA", mejor["img"],
                           f"{mejor['nombre']} · {mejor['sub']}", "", ev,
                           f"rendimiento {rend} {unidad} frente a la línea · racha actual {ev['racha']}", ac.fichas(items),
                           ac.bloque_apuesta(mejor["ap"]), foto=True, prefijo="Mejor línea", numero=f"{_pct(ev)}%",
                           linea=_linea_tarjeta(ev, "N", sentido, mejor["linea"], unidad)), unsafe_allow_html=True)
    st.markdown(f'<div class="af-sub">Ranking con las líneas de la casa · últimos {params["n"]} partidos de cada jugador</div>',
                unsafe_allow_html=True)
    st.markdown(tabla(ops[:20], "Jugador", foto_=True), unsafe_allow_html=True)
    st.markdown(PIE, unsafe_allow_html=True)


PIE = ('<div class="af-pie">Líneas y cuotas de DraftKings para los partidos de hoy y mañana. Aciertos: veces que se cumplió '
       'esa misma línea en los últimos partidos. Rend.: el promedio frente a la línea, a favor de la apuesta. Prob. '
       'ScoreLine: los aciertos ajustados hacia la probabilidad de la casa sin su margen. Valor = probabilidad × cuota − 1: '
       'si es positivo, la cuota paga más de lo que debería. Las rachas describen lo que ya pasó y no garantizan el '
       'próximo resultado. +18</div>')

CSS = """<style>
/* ranking con las líneas de la casa: una fila por equipo, partido o jugador */
.anba-tabla { margin: 6px 0 10px; border: 1px solid var(--sl-border, #E4E4E7); border-radius: 14px; overflow: hidden;
  background: var(--sl-surface, #FFFFFF); }
.anba-row { display: grid; grid-template-columns: 26px 30px minmax(0, 1fr) 62px 56px 74px 56px 50px 60px; align-items: center;
  gap: 10px; padding: 9px 14px; border-top: 1px solid var(--sl-border, #E4E4E7); font-size: .86rem; color: var(--sl-text, #18181B);
  font-variant-numeric: tabular-nums; }
.anba-row:first-child { border-top: 0; }
.anba-row > img { width: 28px; height: 28px; object-fit: contain; }
.anba-row > img.af-av-s { border-radius: 50%; object-fit: cover; object-position: 50% 15%; background: var(--sl-surface-2, #F4F4F5); }
.anba-cab { padding: 8px 14px; font-size: .7rem; font-weight: 600; color: var(--sl-muted, #71717A); background: var(--sl-surface-2, #FAFAFA); }
.anba-pos { color: var(--sl-muted, #71717A); font-size: .78rem; text-align: center; }
.anba-nom { min-width: 0; font-weight: 600; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.anba-nom small { display: block; font-size: .72rem; font-weight: 500; color: var(--sl-muted, #71717A); overflow: hidden; text-overflow: ellipsis; }
.anba-ln, .anba-cu, .anba-re, .anba-ra, .anba-ve { text-align: right; }
.anba-ac { display: flex; flex-direction: column; align-items: flex-end; line-height: 1.15; }
.anba-ac strong { font-weight: 700; }
.anba-ac small { font-size: .7rem; color: var(--sl-muted, #71717A); }
.anba-ra { font-weight: 700; }
.anba-ve { font-weight: 600; color: var(--sl-muted, #71717A); }
.anba-ve.is-ok { color: #15803D; }
.anba-ve.is-no { color: #B91C1C; }
@media (prefers-color-scheme: dark) { html:root body .anba-ve.is-ok { color: #4ADE80; } html:root body .anba-ve.is-no { color: #F87171; } }
@media (max-width: 720px) {
  .anba-row { grid-template-columns: 22px 26px minmax(0, 1fr) 52px 66px 44px 52px; gap: 8px; padding: 9px 10px; }
  .anba-row .anba-cu, .anba-row .anba-re { display: none; }
}
</style>"""
