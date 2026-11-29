"""Rachas › Fútbol › Analizar: busca en una liga la mejor racha del tipo que pida el usuario y la compara con la cuota
de la casa para el próximo partido de ese equipo.

Rachas: equipo ganador o perdedor, más o menos tarjetas, más o menos córners, más tiros a puerta, más remates totales,
más fueras de juego, más faltas, más atajadas del arquero y más saques de puerta. Cada estadística se mide «del equipo»
(individual) o «del partido» (general: los dos equipos sumados) contra una línea (p. ej. más de 4,5 córners).

Datos (ESPN, partidos de liga de los últimos 150 días):
  · marcador, córners, tiros, tiros a puerta y faltas vienen en el scoreboard mensual de la liga (una consulta por mes);
  · tarjetas, fueras de juego, atajadas y tiros bloqueados, en el resumen de cada partido (se piden solo si hacen falta);
  · saques de puerta: ESPN no los publica. Se estiman con los remates del rival que no fueron al arco ni fueron
    bloqueados (casi todos terminan en saque de puerta). La app lo dice donde se muestran.

Rentabilidad: probabilidad ScoreLine = (veces que se cumplió + K · probabilidad del mercado sin margen) / (partidos + K).
Valor esperado = probabilidad × cuota − 1. Sin cuota publicada se informa la cuota mínima desde la que conviene.
"""
from __future__ import annotations

import datetime as _dt
from concurrent.futures import ThreadPoolExecutor
from html import escape as _esc

import streamlit as st

LIGAS = {"eng.1": "Premier League", "esp.1": "LaLiga", "ger.1": "Bundesliga", "ita.1": "Serie A", "fra.1": "Ligue 1",
         "chi.1": "Liga Chilena", "arg.1": "Liga Argentina", "bra.1": "Brasileirão"}

# clave → etiqueta, estadística, sentido, líneas por defecto (equipo, partido), unidad, ¿necesita el resumen del partido?
MERCADOS = {
    "gana":       {"etiqueta": "Equipo ganador", "est": "RES", "sentido": "mas", "lineas": None, "unidad": "victorias", "resumen": False},
    "pierde":     {"etiqueta": "Equipo perdedor", "est": "RES", "sentido": "menos", "lineas": None, "unidad": "derrotas", "resumen": False},
    "tarj_mas":   {"etiqueta": "Más tarjetas", "est": "TA", "sentido": "mas", "lineas": (1.5, 3.5), "unidad": "tarjetas", "resumen": True},
    "tarj_menos": {"etiqueta": "Menos tarjetas", "est": "TA", "sentido": "menos", "lineas": (2.5, 4.5), "unidad": "tarjetas", "resumen": True},
    "corn_mas":   {"etiqueta": "Más córners", "est": "CO", "sentido": "mas", "lineas": (4.5, 9.5), "unidad": "córners", "resumen": False},
    "corn_menos": {"etiqueta": "Menos córners", "est": "CO", "sentido": "menos", "lineas": (5.5, 10.5), "unidad": "córners", "resumen": False},
    "tp":         {"etiqueta": "Más tiros a puerta", "est": "TP", "sentido": "mas", "lineas": (4.5, 8.5), "unidad": "tiros a puerta", "resumen": False},
    "tiros":      {"etiqueta": "Más remates totales", "est": "TI", "sentido": "mas", "lineas": (12.5, 23.5), "unidad": "remates", "resumen": False},
    "off":        {"etiqueta": "Más fueras de juego", "est": "OF", "sentido": "mas", "lineas": (1.5, 3.5), "unidad": "fueras de juego", "resumen": True},
    "faltas":     {"etiqueta": "Más faltas", "est": "FA", "sentido": "mas", "lineas": (11.5, 22.5), "unidad": "faltas", "resumen": False},
    "atajadas":   {"etiqueta": "Más atajadas del arquero", "est": "AT", "sentido": "mas", "lineas": (2.5, 5.5), "unidad": "atajadas", "resumen": True},
    "saques":     {"etiqueta": "Más saques de puerta", "est": "SP", "sentido": "mas", "lineas": (6.5, 13.5), "unidad": "saques de puerta", "resumen": True},
}
ALCANCES = {"equipo": "Del equipo (individual)", "partido": "Del partido (general)"}
PARTIDOS_OPCIONES = [5, 8, 10]
MIN_PARTIDOS = 4
K_MERCADO = 8          # peso del mercado, en «partidos», al estimar la probabilidad (con pocos partidos manda la casa;
                       # además compensa que el elegido es el mejor de toda la liga, que tiende a exagerar su racha)
UMBRAL_VALOR = 0.03    # ±3 % de valor esperado separa «rentable», «ajustada» y «no rentable»
DIAS = 150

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
            out.append(dict(ev, tid=tid, eq=d["eq"]))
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
            out.append({"id": str(e.get("id")), "fecha": str(e.get("date") or comp.get("date") or ""),
                        "estado": "post" if terminado else tipo.get("state") or "pre",
                        "local": _equipo(loc), "visita": _equipo(vis), "gl": _f(loc.get("score")), "gv": _f(vis.get("score")),
                        "st": {_equipo(c)["id"]: {_SB_STATS[s["name"]]: _f(s.get("displayValue", s.get("value")))
                                                  for s in c.get("statistics") or [] if s.get("name") in _SB_STATS}
                               for c in (loc, vis)},
                        "odds": odds[0] if odds and isinstance(odds[0], dict) else {}})
        return out
    return fr._cacheado(("af_sb", slug, mes), 900, pedir) or []


def _resumen(slug: str, evento: str) -> dict[str, dict]:
    """Estadísticas completas del partido por equipo (tarjetas, fueras de juego, atajadas, tiros bloqueados…)."""
    import football_recientes as fr

    def pedir():
        js = _get(_RESUMEN.format(slug=slug), {"event": evento})
        if js is None:
            return None
        out = {}
        for t in (js.get("boxscore") or {}).get("teams") or []:
            tid = str((t.get("team") or {}).get("id") or "")
            out[tid] = {_RES_STATS[s["name"]]: _f(s.get("displayValue", s.get("value")))
                        for s in t.get("statistics") or [] if s.get("name") in _RES_STATS}
        return out
    return fr._cacheado(("af_res", slug, evento), 7 * 86400, pedir) or {}


@st.cache_data(ttl=900, show_spinner=False)
def partidos_liga(slug: str) -> tuple[list[dict], list[dict]]:
    """(terminados, por jugar) de la liga: últimos 150 días y lo que queda de este mes y el próximo."""
    import football_recientes as fr
    hoy = _dt.date.today()
    meses = fr.meses(hoy - _dt.timedelta(days=DIAS), hoy + _dt.timedelta(days=32))
    with ThreadPoolExecutor(max_workers=8) as pool:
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


def completar_resumenes(slug: str, equipos: dict[str, dict], n: int) -> None:
    """Agrega tarjetas, fueras de juego, atajadas y bloqueos a los últimos partidos de cada equipo (en paralelo)."""
    ids = sorted({r["id"] for d in equipos.values() for r in d["rows"][-(n + 2):]})
    with ThreadPoolExecutor(max_workers=12) as pool:
        res = dict(zip(ids, pool.map(lambda e: _resumen(slug, e), ids)))
    for d in equipos.values():
        for r in d["rows"]:
            s = res.get(r["id"])
            if s:
                r["yo"].update(s.get(d["eq"]["id"]) or {})
                r["rv"].update(s.get(r["rival"]["id"]) or {})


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
            txt = {"rentable": "Rentable", "ajustada": "Cuota justa", "no": "No rentable"}[ap["veredicto"]]
            cuota = (f'<div class="af-odd"><small>{_esc(ap["casa"])}</small><b>{_cuota(ap["cuota"])}</b></div>'
                     f'<div class="af-kpi"><small>Prob. ScoreLine</small><b>{round(100 * ap["prob"])}%</b></div>'
                     f'<div class="af-kpi"><small>Valor esperado</small><b>{"+" if ve >= 0 else ""}{round(100 * ve)}%</b></div>'
                     f'<div class="af-ver is-{cls}">{txt}</div>')
        else:
            cuota = (f'<div class="af-odd is-sin"><small>Cuota</small><b>sin publicar</b></div>'
                     f'<div class="af-kpi"><small>Prob. ScoreLine</small><b>{round(100 * ap["prob"])}%</b></div>'
                     f'<div class="af-kpi"><small>Rentable desde</small><b>{_cuota(ap["minima"])}</b></div>'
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
    return (f'<div class="af-best"><div class="af-kick">🔥 Mejor racha · {_esc(mk["etiqueta"])}{_esc(alcance)} · '
            f'{_esc(LIGAS[params["liga"]])}</div>'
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
                     f'<b class="af-team">{_esc(r["eq"]["corto"])}</b><span class="af-r"><strong>{r["racha"]}</strong> seguidos</span>'
                     f'<span class="af-h">{r["hits"]}/{r["n"]}</span><span class="af-p">{prom}</span>'
                     f'<span class="af-nx">{_esc(prox)}</span></div>')
    cab = ('<div class="af-row af-cab"><span class="af-pos">#</span><span></span><span class="af-team">Equipo</span>'
           '<span class="af-r">Racha</span><span class="af-h">Cumplió</span>'
           f'<span class="af-p">{"Dif. gol" if mk["est"] == "RES" else "Prom."}</span><span class="af-nx">Próximo</span></div>')
    return f'<div class="af-tabla">{cab}{"".join(filas)}</div>'


@st.dialog("Analizar rachas de fútbol", width="large")
def dialogo() -> None:
    """Menú del botón «Analizar»: liga, tipo de racha, alcance, línea y partidos a revisar."""
    st.markdown('<div class="af-dlg-intro">Elige qué racha quieres encontrar. ScoreLine revisa todos los equipos de la liga, '
                'te muestra el que mejor la cumple y la compara con la cuota de la casa para su próximo partido.</div>',
                unsafe_allow_html=True)
    previo = st.session_state.get("af_busqueda") or {}
    ligas = list(LIGAS)
    liga = st.selectbox("Liga", ligas, index=ligas.index(previo.get("liga", "eng.1")), format_func=LIGAS.get, key="af_liga")
    mercado = st.pills("¿Qué racha buscas?", list(MERCADOS), format_func=lambda k: MERCADOS[k]["etiqueta"],
                       selection_mode="single", default=previo.get("mercado", "gana"), key="af_mercado") or "gana"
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
    n = st.segmented_control("Partidos a revisar", PARTIDOS_OPCIONES, default=previo.get("n", 8), key="af_n",
                             format_func=lambda x: f"Últimos {x}") or 8
    if st.button("🔍 Buscar la mejor racha", type="primary", use_container_width=True, key="af_buscar"):
        st.session_state["af_busqueda"] = {"liga": liga, "mercado": mercado, "alcance": alcance,
                                           "linea": float(linea) if linea is not None else None, "n": int(n)}
        st.rerun()


def resultados(params: dict) -> None:
    """Mejor racha de la búsqueda, su apuesta con la cuota de la casa y el ranking de la liga."""
    st.markdown(CSS, unsafe_allow_html=True)
    mk = MERCADOS[params["mercado"]]
    try:
        with st.spinner(f"Revisando los partidos de {LIGAS[params['liga']]}…"):
            terminados, proximos = partidos_liga(params["liga"])
            equipos = series(terminados)
            if mk["resumen"]:
                completar_resumenes(params["liga"], equipos, params["n"])
            top = ranking(equipos, params["mercado"], params["alcance"], params.get("linea"), params["n"])
            ap = apuesta(params["liga"], top[0], equipos, proximos, params["mercado"], params["alcance"],
                         params.get("linea"), params["n"]) if top else None
    except Exception:  # noqa: BLE001
        st.warning("No pudimos leer los datos de ESPN ahora mismo. Intenta de nuevo en un momento.")
        return
    if not top:
        st.info("No hay suficientes partidos con ese dato en esta liga para buscar la racha.")
        return
    st.markdown(tarjeta_mejor(top[0], ap, params), unsafe_allow_html=True)
    st.markdown(f'<div class="af-sub">Ranking de {_esc(LIGAS[params["liga"]])} · últimos {params["n"]} partidos de liga</div>',
                unsafe_allow_html=True)
    st.markdown(tabla_ranking(top[:10], params, proximos), unsafe_allow_html=True)
    st.markdown('<div class="af-pie">Prob. ScoreLine: veces que se cumplió en los partidos recientes, ajustada hacia la '
                'probabilidad de la casa sin su margen. Valor esperado = probabilidad × cuota − 1: si es positivo, la '
                'cuota paga más de lo que debería. Las rachas describen lo que ya pasó y no garantizan el próximo '
                'resultado. +18</div>', unsafe_allow_html=True)


CSS = """<style>
.af-hero { display: flex; align-items: center; gap: 14px; padding: 16px 18px; border-radius: 16px; margin: 4px 0 10px;
  background: linear-gradient(135deg, #FFF7ED, #FFFFFF 60%); border: 1px solid #FED7AA; }
.af-hero-ico { flex: none; width: 44px; height: 44px; border-radius: 12px; display: grid; place-items: center; font-size: 1.3rem;
  background: linear-gradient(135deg, #FB923C, #EA580C); box-shadow: 0 6px 16px -6px rgba(234, 88, 12, .55); }
.af-hero b { display: block; color: #18181B; font-size: 1rem; }
.af-hero span { color: #52525B; font-size: .84rem; line-height: 1.4; }
.af-dlg-intro { margin: -4px 0 6px; color: #52525B; font-size: .88rem; line-height: 1.45; }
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
