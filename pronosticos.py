"""Pronósticos ScoreLine: el pick de cada partido, guardado ANTES de que termine y calificado al final.

Por qué se guarda: ESPN borra la línea de mercado cuando el partido termina, así que el pronóstico no se puede
recalcular después. Cada partido que se ve «por jugar» o «en juego» con línea publicada queda registrado con su pick;
al verlo «finalizado» se califica (cumplido / fallado). Así el % de acierto es honesto: solo cuenta lo que se
pronosticó antes del resultado.

Almacenamiento: Firestore (colección «pronosticos») si está configurado; si no, .cache_box/pronosticos.json.
Plan gratis: 3 pronósticos de hoy visibles; el resto, con ScoreLine Pro.
"""
from __future__ import annotations

import json
import os
import re
import textwrap
import threading
from datetime import datetime, timedelta
from html import escape as _esc
from zoneinfo import ZoneInfo

import streamlit as st

import planes

GRATIS_VISIBLES = 3
DIAS_HISTORIAL = 7
_TZ = ZoneInfo("America/Santiago")
_RUTA = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".cache_box", "pronosticos.json")
_LOCK = threading.Lock()
_ESCRITOS: dict[str, tuple] = {}   # id -> firma (estado, líneas, props) ya guardada (evita reescribir en cada ejecución)
_MEMORIA_TESTS: dict | None = None   # los tests lo apuntan a un dict para no tocar disco ni Firestore


# ---------------------------------------------------------------- lógica pura
def _norm(txt: str) -> str:
    return re.sub(r"[^a-z0-9]", "", str(txt or "").lower())


def _equipo_de_linea(nombre: str, m: dict) -> str | None:
    """'home' / 'away' según a quién nombra la línea («BOS -5.5», «U. de Chile -115»)."""
    n = _norm(nombre)
    if not n:
        return None
    for lado in ("home", "away"):
        t = m.get(lado) or {}
        for cand in (t.get("abrev"), t.get("nombre")):
            c = _norm(cand)
            if c and (c == n or c.startswith(n) or n.startswith(c)):
                return lado
    return None


def _prob_moneyline(v: float) -> float:
    """Probabilidad implícita de una cuota americana, sin el margen de la casa (aprox.)."""
    p = (-v / (-v + 100)) if v < 0 else (100 / (v + 100))
    return p * 0.95


def calcular_pick(m: dict) -> dict | None:
    """Pick previo al partido a partir de la línea de mercado, o None si no hay línea legible.

    Devuelve {"tipo": "gana" | "doble", "lado": "home" | "away", "prob": 0..100}.
    En fútbol, si nadie es claro favorito, el pick es «X o empate» (doble oportunidad)."""
    txt = str(m.get("linea_txt") or "").strip()
    if not txt:
        return None
    futbol = "NBA" not in str(m.get("deporte") or "") and "NBA" not in str(m.get("liga") or "")
    if txt.upper() in ("EVEN", "PK", "PICK", "PICK'EM"):
        return {"tipo": "doble" if futbol else "gana", "lado": "home", "prob": 70 if futbol else 52}
    r = re.match(r"^\s*(.+?)\s*([+-]?\d+(?:\.\d+)?)\s*$", txt)
    if not r:
        return None
    lado = _equipo_de_linea(r.group(1), m)
    if lado is None:
        return None
    otro = "away" if lado == "home" else "home"
    v = float(r.group(2))
    if abs(v) >= 100:   # cuota americana (moneyline)
        p = _prob_moneyline(v)
        if not futbol:
            return {"tipo": "gana", "lado": lado if p >= 0.5 else otro, "prob": round(100 * max(p, 1 - p))}
        if p >= 0.55:
            return {"tipo": "gana", "lado": lado, "prob": round(100 * p)}
        if p >= 0.38:
            return {"tipo": "doble", "lado": lado, "prob": round(100 * min(p + 0.26, 0.9))}
        return {"tipo": "doble", "lado": otro, "prob": round(100 * min(1 - p, 0.9))}
    # hándicap (puntos): negativo = el equipo nombrado es favorito
    fav = lado if v <= 0 else otro
    prob = round(100 * min(0.88, 0.5 + abs(v) * 0.03))
    if futbol and abs(v) < 0.75:
        return {"tipo": "doble", "lado": fav, "prob": max(prob, 66)}
    return {"tipo": "gana", "lado": fav, "prob": max(prob, 52)}


def texto_pick(pick: dict, m: dict) -> str:
    nombre = (m.get(pick["lado"]) or {}).get("nombre") or "Local"
    return f"Gana {nombre}" if pick["tipo"] == "gana" else f"{nombre} o empate"


def cumple(pick: dict, hs, as_) -> bool | None:
    """¿El marcador cumple el pick? None si el marcador no es numérico."""
    try:
        h, a = float(hs), float(as_)
    except (TypeError, ValueError):
        return None
    propio, rival = (h, a) if pick["lado"] == "home" else (a, h)
    return propio > rival if pick["tipo"] == "gana" else propio >= rival


def _dia(fecha_iso: str) -> str:
    try:
        return datetime.fromisoformat(str(fecha_iso).replace("Z", "+00:00")).astimezone(_TZ).date().isoformat()
    except (TypeError, ValueError):
        return datetime.now(_TZ).date().isoformat()


def _clave(m: dict) -> str:
    return f"{m.get('liga_slug') or _norm(m.get('liga')) or 'x'}_{m.get('id')}"


def registro_de(m: dict, pick: dict) -> dict:
    eq = lambda t: {"nombre": t.get("nombre", ""), "abrev": t.get("abrev", ""), "logo": t.get("logo", "")}  # noqa: E731
    return {"id": _clave(m), "dia": _dia(m.get("fecha")), "fecha": m.get("fecha") or "", "liga": m.get("liga") or "",
            "deporte": m.get("deporte") or "", "home": eq(m.get("home") or {}), "away": eq(m.get("away") or {}),
            "pick": pick, "estado": "pendiente", "marcador": ""}


def _es_nba(m: dict) -> bool:
    return "NBA" in str(m.get("deporte") or "") or "NBA" in str(m.get("liga") or "")


_STANDINGS_NBA = "https://site.api.espn.com/apis/v2/sports/basketball/nba/standings"
_PROMEDIOS = {"ts": 0.0, "data": {}}


def promedios_nba() -> dict[str, tuple[float, float]]:
    """{team_id: (puntos a favor, puntos en contra) por partido} de la temporada, desde la tabla de ESPN (una sola
    consulta para los 30 equipos; caché de 1 h, reintento a los 5 min si falla)."""
    import time
    if _PROMEDIOS["data"] and time.time() - _PROMEDIOS["ts"] < 3600:
        return _PROMEDIOS["data"]
    if not _PROMEDIOS["data"] and time.time() - _PROMEDIOS["ts"] < 300:
        return {}
    data = {}
    for conf in (_get_json(_STANDINGS_NBA) or {}).get("children") or []:
        for e in (conf.get("standings") or {}).get("entries") or []:
            st_ = {s.get("name"): _num_f(s.get("value")) for s in e.get("stats") or []}
            tid = str((e.get("team") or {}).get("id") or "")
            if tid and st_.get("avgPointsFor") and st_.get("avgPointsAgainst"):
                data[tid] = (st_["avgPointsFor"], st_["avgPointsAgainst"])
    _PROMEDIOS.update(ts=time.time(), data=data or _PROMEDIOS["data"])
    return _PROMEDIOS["data"]


def _lineas_previas_nba(m: dict) -> dict | None:
    """Ganador y total de puntos (Más/Menos) con la cuota REAL de la casa. Solo antes del salto inicial: en juego
    ESPN ya no publica las cuotas previas."""
    if m.get("state") != "pre":
        return None
    import pronostico_partido as pp
    cu = m.get("cuotas") or {}
    pre = cu.get("pre") or {}
    linea_t = pre.get("linea_ou") or pp._num(m.get("linea_total"))
    if not str(m.get("linea_txt") or "").strip() and not pre:
        return None
    pron = pp.calcular(m)
    k = pron["fav"]
    out = {"casa": cu.get("casa") or "", "ganador": {"lado": k, "prob": round(100 * pron["p"][k]), "cuota": pre.get(k)}}
    if linea_t:
        linea_t = float(linea_t)
        media, sigma = pron["total"]
        prom = promedios_nba()
        h, a = prom.get(str(m["home"].get("id"))), prom.get(str(m["away"].get("id")))
        if h and a:
            # puntos esperados de cada equipo = su ataque y la defensa del rival, en promedio
            modelo = (h[0] + a[1]) / 2 + (a[0] + h[1]) / 2
            if 150 <= modelo <= 300:
                media += 0.5 * (modelo - media)   # la línea de la casa, corregida a medias hacia los promedios
            pm = 1 - pp._phi((linea_t - media) / sigma)
        elif pre.get("over") and pre.get("under") and pre.get("linea_ou") == linea_t:
            pm = (1 / pre["over"]) / (1 / pre["over"] + 1 / pre["under"])   # sin promedios: el mercado sin margen
        else:
            pm = 1 - pp._phi((linea_t - media) / sigma)
        mas = pm >= 0.5
        out["total"] = {"linea": linea_t, "mas": mas, "prob": round(100 * max(pm, 1 - pm)), "proy": round(media),
                        "cuota": pre.get("over" if mas else "under") if pre.get("linea_ou") == linea_t else None}
    return out


def lineas_previas(m: dict) -> dict | None:
    """Línea recomendada de total (goles / puntos) y ganador con la cuota REAL de la casa.

    Se calculan SOLO con datos previos al partido (cuotas de cierre/apertura de ESPN y la línea de total), nunca con el
    marcador: así, aunque se registre con el partido en juego, la recomendación es la que había antes de empezar.
    ESPN borra las cuotas cuando el partido termina, por eso hay que guardarlas antes. None si no hay datos."""
    if _es_nba(m):
        return _lineas_previas_nba(m)
    import pronostico_partido as pp
    cu = m.get("cuotas") or {}
    pre = cu.get("pre") or {}
    linea_t = pre.get("linea_ou") or pp._num(m.get("linea_total"))
    if not pre and not linea_t:
        return None
    m0 = dict(m, state="pre", hora="", home=dict(m["home"], score="-"), away=dict(m["away"], score="-"),
              cuotas={"casa": cu.get("casa"), "pre": pre or None, "vivo": None} if cu else None)
    pron = pp.calcular(m0)
    k = pron["fav"]
    out = {"casa": cu.get("casa") or "", "ganador": {"lado": k, "prob": round(100 * pron["p"][k]), "cuota": pre.get(k)}}
    if linea_t:
        pm = pp.prob_mas_de(pron, float(linea_t))
        mas = pm >= 0.5
        out["total"] = {"linea": float(linea_t), "mas": mas, "prob": round(100 * max(pm, 1 - pm)),
                        "cuota": pre.get("over" if mas else "under") if pre.get("linea_ou") == linea_t else None}
    return out


def califica_linea(clave: str, lin: dict, gh, ga) -> bool | None:
    """¿Se cumplió la línea guardada? `clave` = "total" o "ganador". None si no hay marcador o terminó justo en la línea."""
    try:
        h, a = float(gh), float(ga)
    except (TypeError, ValueError):
        return None
    if clave == "total":
        tot = h + a
        if tot == lin["linea"]:
            return None   # push: se devuelve la apuesta
        return tot > lin["linea"] if lin["mas"] else tot < lin["linea"]
    res = "1" if h > a else ("2" if a > h else "X")
    return res == lin["lado"]


# ---------------------------------------------------------------- líneas de jugadores (NBA)
# Las líneas y cuotas son las REALES de la casa (DraftKings vía ESPN). ScoreLine elige el lado (Más / Menos) con los
# últimos partidos del jugador, partiendo de la probabilidad del mercado sin margen. Se guardan antes del salto inicial.
PROP_STATS = {"Total Points": ("PTS", "Puntos", "pts"), "Total Rebounds": ("REB", "Rebotes", "reb"),
              "Total Assists": ("AST", "Asistencias", "ast")}
_HITOS = {"Points Milestones": "PTS", "Rebounds Milestones": "REB", "Assists Milestones": "AST"}
N_FORMA = 15         # partidos recientes que se miran
MIN_PARTIDOS = 5     # menos que esto no alcanza para opinar
K_MERCADO = 5        # peso del mercado, en «partidos», al estimar la probabilidad (evita 100 % con pocos datos)
PROPS_POR_PARTIDO = 3
_ESPN_CORE = "https://sports.core.api.espn.com/v2/sports/basketball/leagues/nba/events/{e}/competitions/{e}/odds"
_ESPN_SUMMARY = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/summary?event={e}"


def _get_json(url: str, timeout: float = 8) -> dict | None:
    import requests
    for intento in range(2):
        try:
            r = requests.get(url, timeout=timeout, headers={"User-Agent": "Mozilla/5.0"})
            r.raise_for_status()
            return r.json()
        except Exception:  # noqa: BLE001
            if intento:
                return None
    return None


def candidatos_props(m: dict) -> dict[str, dict]:
    """Jugadores a mirar: los líderes de la temporada de cada equipo (puntos, rebotes, asistencias y valoración) que
    ESPN publica en el scoreboard ANTES del partido. {athlete_id: {"nombre", "equipo"}}."""
    out = {}
    for lado in ("home", "away"):
        t = m.get(lado) or {}
        for grp in t.get("leaders") or []:
            if not (str(grp.get("name") or "").endswith("PerGame") or grp.get("name") == "rating"):
                continue   # en juego los líderes son los del partido: no sirven para elegir antes
            for e in (grp.get("leaders") or [])[:1]:
                a = e.get("athlete") or {}
                pid = str(a.get("id") or "")
                if pid and pid not in out:
                    out[pid] = {"nombre": a.get("shortName") or a.get("displayName") or "", "equipo": t.get("abrev", "")}
    return out


def mercado_props(items: list[dict]) -> dict[tuple, dict]:
    """{(athlete_id, "PTS"): {"linea", "over", "under"}} desde los propBets de ESPN.

    Cada línea viene dos veces (sin etiqueta): primero el «Más» y después el «Menos». Se confirma con el hito «N+»
    (N = línea + 0,5), que paga lo mismo que el «Más»; si no calza con el primero, se invierte el orden."""
    aid = lambda i: str((i.get("athlete") or {}).get("$ref", "")).split("/athletes/")[-1].split("?")[0]  # noqa: E731
    precio = lambda i: _num_f(((i.get("odds") or {}).get("decimal") or {}).get("value"))  # noqa: E731
    meta = lambda i: _num_f(((i.get("current") or {}).get("target") or {}).get("value"))  # noqa: E731
    pares, hitos = {}, {}
    for i in items:
        tipo = (i.get("type") or {}).get("name")
        pid = aid(i)
        if not pid:
            continue
        if tipo in PROP_STATS:
            pares.setdefault((pid, PROP_STATS[tipo][0]), []).append(i)
        elif tipo in _HITOS and meta(i) is not None:
            hitos[(pid, _HITOS[tipo], meta(i))] = precio(i)
    out = {}
    for (pid, stat), lst in pares.items():
        if len(lst) != 2 or meta(lst[0]) is None or meta(lst[0]) != meta(lst[1]):
            continue
        linea = meta(lst[0])
        o, u = precio(lst[0]), precio(lst[1])
        if not o or not u or o < 1.01 or u < 1.01:
            continue
        h = hitos.get((pid, stat, linea + 0.5))
        if h and abs(h - u) < abs(h - o) - 0.02:
            o, u = u, o
        out[(pid, stat)] = {"linea": linea, "over": o, "under": u}
    return out


def _num_f(v) -> float | None:
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def props_espn(evento: str) -> dict[tuple, dict]:
    """Líneas de jugadores de la casa principal (previa, no la «en vivo») para el partido `evento`."""
    lst = (_get_json(_ESPN_CORE.format(e=evento)) or {}).get("items") or []
    casas = [it for it in lst if (it.get("propBets") or {}).get("$ref")
             and "live" not in str((it.get("provider") or {}).get("name", "")).lower()]
    if not casas:
        return {}
    casa = casas[0]
    url = casa["propBets"]["$ref"]
    items, pagina, paginas = [], 1, 1
    while pagina <= min(paginas, 4):
        d = _get_json(f"{url}{'&' if '?' in url else '?'}limit=1000&page={pagina}", timeout=12) or {}
        items += d.get("items") or []
        paginas = int(d.get("pageCount") or 1)
        pagina += 1
    out = mercado_props(items)
    nombre = str((casa.get("provider") or {}).get("name") or "")
    for v in out.values():
        v["casa"] = nombre
    return out


def elegir_props(cands: dict, mercado: dict, logs: dict, evento: str, maximo: int = PROPS_POR_PARTIDO) -> list[dict]:
    """Las `maximo` líneas de jugador más probables (máximo una por jugador mientras alcance).

    Probabilidad = (aciertos en los últimos N + K · prob. del mercado sin margen) / (N + K): con pocos partidos pesa
    el mercado; con muchos, la forma del jugador. Solo usa partidos anteriores (excluye `evento`) en los que jugó."""
    opciones = []
    for (pid, stat), mk in mercado.items():
        if pid not in cands:
            continue
        juegos = sorted((g for g in logs.get(pid) or [] if str(g.get("event")) != str(evento)
                         and (_num_f(g.get("MIN")) or 0) > 0 and _num_f(g.get(stat)) is not None),
                        key=lambda g: g.get("fecha") or "", reverse=True)[:N_FORMA]
        vals = [_num_f(g[stat]) for g in juegos]
        n = len(vals)
        if n < MIN_PARTIDOS:
            continue
        L = mk["linea"]
        p_mkt = (1 / mk["over"]) / (1 / mk["over"] + 1 / mk["under"])
        sobre, bajo = sum(v > L for v in vals), sum(v < L for v in vals)
        p = (sobre + K_MERCADO * p_mkt) / (n + K_MERCADO)
        mas = p >= 0.5
        opciones.append({"pid": pid, "nombre": cands[pid]["nombre"], "equipo": cands[pid]["equipo"], "stat": stat,
                         "linea": L, "mas": mas, "prob": round(100 * (p if mas else 1 - p)),
                         "cuota": mk["over"] if mas else mk["under"], "casa": mk.get("casa", ""),
                         "hits": sobre if mas else bajo, "n": n, "prom": round(sum(vals) / n, 1)})
    opciones.sort(key=lambda o: (-o["prob"], -(o["cuota"] or 0)))
    elegidas, usados = [], set()
    for o in opciones:
        if o["pid"] not in usados and len(elegidas) < maximo:
            elegidas.append(o)
            usados.add(o["pid"])
    for o in opciones:
        if len(elegidas) >= maximo:
            break
        if o not in elegidas:
            elegidas.append(o)
    return elegidas


def props_previas(m: dict) -> list[dict] | None:
    """Líneas de jugador recomendadas para un partido NBA por jugar, o None si todavía no hay datos (se reintenta)."""
    if not _es_nba(m) or m.get("state") != "pre":
        return None
    cands = candidatos_props(m)
    mercado = {k: v for k, v in props_espn(str(m.get("id"))).items() if k[0] in cands} if cands else {}
    if not mercado:
        return None
    import nba
    import nba_h2h_jugadores as h2h
    from concurrent.futures import ThreadPoolExecutor
    pids = sorted({pid for pid, _ in mercado})
    temporada = nba.temporada_actual()
    with ThreadPoolExecutor(max_workers=6) as pool:
        logs = dict(zip(pids, pool.map(lambda p: h2h._partidos(p, temporada), pids)))
    return elegir_props(cands, mercado, logs, str(m.get("id"))) or None


def califica_prop(p: dict, fila: dict | None) -> bool | None:
    """¿Se cumplió la línea de jugador? None si no jugó (anulada) o terminó justo en la línea."""
    if not fila or (_num_f(fila.get("MIN")) or 0) <= 0 or _num_f(fila.get(p["stat"])) is None:
        return None
    v = _num_f(fila[p["stat"]])
    if v == p["linea"]:
        return None
    return v > p["linea"] if p["mas"] else v < p["linea"]


def boxscore_nba(evento: str) -> dict[str, dict] | None:
    """{athlete_id: {"MIN", "PTS", "REB", "AST"}} del partido terminado; None si ESPN no respondió."""
    d = _get_json(_ESPN_SUMMARY.format(e=evento))
    if not d:
        return None
    out = {}
    for eq in (d.get("boxscore") or {}).get("players") or []:
        for bloque in eq.get("statistics") or []:
            etiquetas = bloque.get("labels") or []
            for a in bloque.get("athletes") or []:
                pid = str((a.get("athlete") or {}).get("id") or "")
                if pid:
                    out[pid] = dict(zip(etiquetas, a.get("stats") or [])) if a.get("stats") else {"MIN": "0"}
    return out or None


_INTENTOS_PROPS: dict[str, float] = {}   # clave -> último intento sin datos (reintenta cada 10 min)
_EN_CURSO: set[str] = set()              # claves que otro hilo está calculando ahora


def registrar_props(registros: dict[str, dict], partidos: list[dict]) -> list[dict]:
    """Guarda las líneas de jugador de los partidos NBA por jugar que aún no las tienen. Devuelve los cambiados."""
    import time
    from concurrent.futures import ThreadPoolExecutor
    pend = []
    with _LOCK:
        for m in partidos:
            reg = registros.get(_clave(m))
            if (_es_nba(m) and m.get("state") == "pre" and reg is not None and not reg.get("props")
                    and reg["id"] not in _EN_CURSO and time.time() - _INTENTOS_PROPS.get(reg["id"], 0) > 600):
                pend.append((m, reg))
                _EN_CURSO.add(reg["id"])
    if not pend:
        return []
    try:
        with ThreadPoolExecutor(max_workers=4) as pool:
            res = list(pool.map(lambda x: props_previas(x[0]), pend))
    finally:
        _EN_CURSO.difference_update(reg["id"] for _, reg in pend)
    cambios = []
    for (m, reg), props in zip(pend, res):
        if props:
            reg["props"] = props
            cambios.append(reg)
        else:
            _INTENTOS_PROPS[reg["id"]] = time.time()
    return cambios


_HILO = {"vivo": False}


def en_segundo_plano(partidos: list[dict], hoy: str) -> None:
    """Registra / califica las líneas de jugador NBA sin frenar la página (las piden varios endpoints de ESPN)."""
    nba_ = [m for m in partidos if _es_nba(m) and m.get("state") in ("pre", "post")]
    if not nba_ or _HILO["vivo"] or _MEMORIA_TESTS is not None:
        return

    def tarea():
        try:
            regs = _cargar(hoy)
            _guardar(registrar_props(regs, nba_) + calificar_props(regs, nba_), hoy)
        except Exception:  # noqa: BLE001
            pass
        finally:
            _HILO["vivo"] = False

    _HILO["vivo"] = True
    threading.Thread(target=tarea, daemon=True, name="scoreline-props").start()


def calificar_props(registros: dict[str, dict], partidos: list[dict]) -> list[dict]:
    """Califica con el boxscore las líneas de jugador de los partidos NBA terminados. Devuelve los cambiados."""
    from concurrent.futures import ThreadPoolExecutor
    pend = [(m, registros[_clave(m)]) for m in partidos if _es_nba(m) and m.get("state") == "post"
            and _clave(m) in registros and registros[_clave(m)].get("props")
            and not registros[_clave(m)].get("props_cal")]
    if not pend:
        return []
    with ThreadPoolExecutor(max_workers=4) as pool:
        cajas = list(pool.map(lambda x: boxscore_nba(str(x[0].get("id"))), pend))
    cambios = []
    for (m, reg), caja in zip(pend, cajas):
        if not caja:
            continue   # ESPN no respondió: se intenta en la próxima visita
        for p in reg["props"]:
            fila = caja.get(p["pid"])
            p["ok"] = califica_prop(p, fila)
            p["real"] = _num_f((fila or {}).get(p["stat"])) if fila and (_num_f(fila.get("MIN")) or 0) > 0 else None
        reg["props_cal"] = True
        cambios.append(reg)
    return cambios


def actualizar(registros: dict[str, dict], partidos: list[dict]) -> list[dict]:
    """Registra picks nuevos y califica los terminados. Devuelve los registros que cambiaron (para guardar)."""
    cambios = []
    for m in partidos:
        k = _clave(m)
        reg = registros.get(k)
        if reg is None:
            if m.get("state") not in ("pre", "in"):
                continue   # sin pick previo no se inventa uno a posteriori
            pick = calcular_pick(m)
            if not pick:
                continue
            reg = registro_de(m, pick)
            registros[k] = reg
            cambios.append(reg)
        if m.get("state") in ("pre", "in") and not reg.get("lineas"):
            lin = lineas_previas(m)   # mientras ESPN todavía publica las cuotas previas
            if lin:
                reg["lineas"] = lin
                if reg not in cambios:
                    cambios.append(reg)
        if m.get("state") == "post" and reg.get("estado") == "pendiente":
            ok = cumple(reg["pick"], m["home"].get("score"), m["away"].get("score"))
            if ok is not None:
                reg["estado"] = "cumplido" if ok else "fallado"
                reg["marcador"] = f'{m["home"].get("score")}-{m["away"].get("score")}'
                if reg not in cambios:
                    cambios.append(reg)
    return cambios


def resumen(registros: dict[str, dict], hoy: str, dias: int = DIAS_HISTORIAL) -> dict:
    """Acierto de los últimos `dias` días (solo pronósticos calificados)."""
    desde = (datetime.fromisoformat(hoy) - timedelta(days=dias - 1)).date().isoformat()
    cal = [r for r in registros.values() if r.get("dia", "") >= desde and r.get("estado") in ("cumplido", "fallado")]
    ok = sum(1 for r in cal if r["estado"] == "cumplido")
    return {"total": len(cal), "cumplidos": ok, "pct": round(100 * ok / len(cal)) if cal else 0}


def deporte_corto(r: dict) -> str:
    d = f'{r.get("deporte", "")} {r.get("liga", "")}'
    if "NBA" in d:
        return "NBA"
    if any(x in d for x in ("Tenis", "ATP", "WTA", "🎾")):
        return "Tenis"
    return "Fútbol"


def rendimiento(registros: dict[str, dict], hoy: str, dias: int = DIAS_HISTORIAL) -> dict:
    """Para la tarjeta «Así acierta ScoreLine» de Inicio (solo pronósticos calificados de los últimos `dias` días):
    aciertos por día (del más antiguo a hoy), por deporte y la racha actual de aciertos seguidos."""
    base = datetime.fromisoformat(hoy).date()
    fechas = [(base - timedelta(days=i)).isoformat() for i in range(dias - 1, -1, -1)]
    cal = [r for r in registros.values() if r.get("dia") in fechas and r.get("estado") in ("cumplido", "fallado")]
    por_dia = [{"dia": f, "cumplidos": sum(1 for r in cal if r["dia"] == f and r["estado"] == "cumplido"),
                "fallados": sum(1 for r in cal if r["dia"] == f and r["estado"] == "fallado")} for f in fechas]
    deps = []
    for nombre in ("NBA", "Fútbol", "Tenis"):
        del_dep = [r for r in cal if deporte_corto(r) == nombre]
        if del_dep:
            ok = sum(1 for r in del_dep if r["estado"] == "cumplido")
            deps.append({"nombre": nombre, "cumplidos": ok, "total": len(del_dep), "pct": round(100 * ok / len(del_dep))})
    racha = 0
    for r in sorted(cal, key=lambda r: (r.get("fecha") or r.get("dia") or ""), reverse=True):
        if r["estado"] != "cumplido":
            break
        racha += 1
    ok = sum(1 for r in cal if r["estado"] == "cumplido")
    return {"dias": por_dia, "deportes": deps, "racha": racha, "total": len(cal), "cumplidos": ok,
            "pct": round(100 * ok / len(cal)) if cal else 0}


def datos_rendimiento() -> dict:
    """rendimiento() con los registros guardados (la misma caché de 2 min que usa la tarjeta de pronósticos)."""
    hoy = datetime.now(_TZ).date().isoformat()
    return rendimiento(_cargar(hoy), hoy)


# ---------------------------------------------------------------- almacenamiento
def _leer_local() -> dict:
    try:
        with open(_RUTA, encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


_CACHE = {"dia": "", "ts": 0.0, "data": None}   # compartido entre sesiones: Firestore se lee como mucho cada 2 min


def _cargar(hoy: str) -> dict[str, dict]:
    if _MEMORIA_TESTS is not None:
        return _MEMORIA_TESTS
    import time
    if _CACHE["data"] is not None and _CACHE["dia"] == hoy and time.time() - _CACHE["ts"] < 120:
        return _CACHE["data"]
    _CACHE.update(dia=hoy, ts=time.time(), data=_cargar_fuente(hoy))
    return _CACHE["data"]


def _cargar_fuente(hoy: str) -> dict[str, dict]:
    desde = (datetime.fromisoformat(hoy) - timedelta(days=DIAS_HISTORIAL + 1)).date().isoformat()
    db = planes._obtener_firestore()
    if db is not None:
        try:
            docs = db.collection("pronosticos").where("dia", ">=", desde).stream()
            return {d.id: d.to_dict() for d in docs}
        except Exception:  # noqa: BLE001
            pass
    with _LOCK:
        return {k: v for k, v in _leer_local().items() if v.get("dia", "") >= desde}


def _guardar(cambios: list[dict], hoy: str) -> None:
    firma = lambda r: (r["estado"], bool(r.get("lineas")), len(r.get("props") or []), bool(r.get("props_cal")))  # noqa: E731
    cambios = [r for r in cambios if _ESCRITOS.get(r["id"]) != firma(r)]
    if not cambios or _MEMORIA_TESTS is not None:
        return
    db = planes._obtener_firestore()
    if db is not None:
        try:
            lote = db.batch()
            for r in cambios:
                lote.set(db.collection("pronosticos").document(r["id"]), r)
            lote.commit()
            _ESCRITOS.update({r["id"]: firma(r) for r in cambios})
            return
        except Exception:  # noqa: BLE001
            pass
    limite = (datetime.fromisoformat(hoy) - timedelta(days=30)).date().isoformat()
    with _LOCK:
        data = {k: v for k, v in _leer_local().items() if v.get("dia", "") >= limite}
        data.update({r["id"]: r for r in cambios})
        try:
            os.makedirs(os.path.dirname(_RUTA), exist_ok=True)
            with open(_RUTA + ".tmp", "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False)
            os.replace(_RUTA + ".tmp", _RUTA)
            _ESCRITOS.update({r["id"]: firma(r) for r in cambios})
        except OSError:
            pass


# ---------------------------------------------------------------- vista
_ICONO_OK = '<svg viewBox="0 0 24 24" width="12" height="12" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"/></svg>'
_ICONO_NO = '<svg viewBox="0 0 24 24" width="12" height="12" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>'
_ICONO_CANDADO = '<svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"><rect x="4" y="11" width="16" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/></svg>'


def _escudo(t: dict) -> str:
    if t.get("logo"):
        return f'<img src="{_esc(t["logo"])}" alt="">'
    return f'<i>{_esc((t.get("abrev") or t.get("nombre") or "?")[:3].upper())}</i>'


def _estado_html(reg: dict, m: dict | None, bloqueada: bool = False) -> str:
    est = reg.get("estado")
    if bloqueada:   # neutro: ni el color ni el texto delatan si el pick va bien
        if est in ("cumplido", "fallado"):
            return f'<span class="spr-st">Final · {_esc(reg.get("marcador", ""))}</span>'
        if m and m.get("state") == "in":
            return f'<span class="spr-st is-live"><b></b>En juego · {_esc(m["home"].get("score"))}-{_esc(m["away"].get("score"))}</span>'
    if est == "cumplido":
        return f'<span class="spr-st is-ok">{_ICONO_OK}Cumplido · {_esc(reg.get("marcador", ""))}</span>'
    if est == "fallado":
        return f'<span class="spr-st is-no">{_ICONO_NO}Fallado · {_esc(reg.get("marcador", ""))}</span>'
    if m and m.get("state") == "in":
        va = cumple(reg["pick"], m["home"].get("score"), m["away"].get("score"))
        marc = f'{m["home"].get("score")}-{m["away"].get("score")}'
        cls = "is-live-ok" if va else "is-live"
        return f'<span class="spr-st {cls}"><b></b>En juego · {_esc(marc)}</span>'
    hora = (m or {}).get("hora") or "Por jugar"
    return f'<span class="spr-st is-pre">{_esc(hora)}</span>'


def fila_html(reg: dict, m: dict | None, bloqueada: bool) -> str:
    h, a = reg["home"], reg["away"]
    if bloqueada:   # sin el pick en el HTML: el desenfoque no debe poder saltarse mirando el código
        pick_html = f'<span class="spr-pick is-lock">{_ICONO_CANDADO}Pronóstico Pro</span><span class="spr-prob is-lock">··%</span>'
    else:
        pick_html = (f'<span class="spr-pick">{_esc(texto_pick(reg["pick"], reg))}</span>'
                     f'<span class="spr-prob">{int(reg["pick"]["prob"])}%</span>')
    cls = " is-locked" if bloqueada else (" is-" + reg["estado"] if reg.get("estado") in ("cumplido", "fallado") else "")
    return (f'<div class="spr-row{cls}"><div class="spr-teams">'
            f'<span class="spr-t">{_escudo(h)}<span>{_esc(h["nombre"])}</span></span>'
            f'<span class="spr-t">{_escudo(a)}<span>{_esc(a["nombre"])}</span></span></div>'
            f'<div class="spr-right"><div class="spr-pickline">{pick_html}</div>{_estado_html(reg, m, bloqueada)}</div></div>')


def tarjeta_html(regs_hoy: list[dict], por_id: dict, res: dict, es_pro: bool) -> str:
    orden = {"in": 0, "pre": 1}
    regs = sorted(regs_hoy, key=lambda r: (orden.get((por_id.get(r["id"]) or {}).get("state"), 2), r.get("fecha", "")))
    if not es_pro:   # gratis: 3 visibles y 3 de muestra bloqueadas (el botón dice cuántas más hay)
        # sin promoción del Pro: solo las visibles, sin filas bloqueadas
        regs = regs[:GRATIS_VISIBLES * (2 if planes.promocionar() else 1)]
    filas = "".join(fila_html(r, por_id.get(r["id"]), not es_pro and i >= GRATIS_VISIBLES) for i, r in enumerate(regs))
    if not filas:
        filas = '<div class="spr-empty">Aún no hay líneas publicadas para los partidos de hoy.</div>'
    if res["total"] >= 3:
        stat = (f'<div class="spr-stat"><div class="spr-ring" style="--p:{res["pct"]}"><span>{res["pct"]}%</span></div>'
                f'<div><b>{res["cumplidos"]} de {res["total"]} cumplidos</b>'
                f'<small>Acierto de los últimos {DIAS_HISTORIAL} días</small></div></div>')
    else:
        stat = ('<div class="spr-stat is-new"><div><b>Cada pronóstico queda registrado antes del partido</b>'
                '<small>Al terminar se marca como cumplido o fallado. Así se ve el acierto real.</small></div></div>')
    hechos = sum(1 for r in regs_hoy if r.get("estado") == "cumplido")
    chip = f'<span class="spr-chip">{_ICONO_OK}{hechos} hoy</span>' if hechos else ""
    return textwrap.dedent(f"""
    <div class="dash-panel-box spr-card">
      <div class="dp-header">
        <span class="dp-kicker spr-kicker">
          <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1.5" fill="currentColor"/></svg>
          PRONÓSTICOS SCORELINE
        </span>
        {chip}
      </div>
      {stat}
      <div class="spr-list">{filas}</div>
    </div>
    """).strip()


def render(partidos: list[dict]) -> None:
    """Tarjeta de Inicio. Registra/califica los picks de `partidos` y muestra los de hoy."""
    hoy = datetime.now(_TZ).date().isoformat()
    registros = _cargar(hoy)
    _guardar(actualizar(registros, partidos), hoy)
    en_segundo_plano(partidos, hoy)   # líneas de jugador NBA: se guardan antes del partido y se califican al final
    por_id = {_clave(m): m for m in partidos}
    regs_hoy = [r for r in registros.values() if r.get("dia") == hoy or r["id"] in por_id]
    es_pro = planes.es_pro()
    st.markdown(tarjeta_html(regs_hoy, por_id, resumen(registros, hoy), es_pro), unsafe_allow_html=True)
    ocultos = len(regs_hoy) - GRATIS_VISIBLES
    if not es_pro and ocultos > 0 and planes.promocionar():
        if st.button(f"Ver los {ocultos} pronósticos restantes", key="btn_prono_pro", use_container_width=True):
            st.session_state["_abrir_modal_pro"] = ("Todos los pronósticos de ScoreLine, con su probabilidad y "
                                                    "seguimiento en vivo, son parte del plan Pro.")
            st.rerun()
