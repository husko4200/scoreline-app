"""Página «Calendario»: los partidos día por día de las ligas de fútbol más populares, la NBA y los torneos ATP y WTA.

  · Fútbol: las ligas de LIGAS_FUTBOL, un pedido a ESPN por liga y mes («dates=AAAAMM» trae el mes entero; ESPN ya no
    acepta rangos de días). Además entran los partidos de lo que sigues en cualquier competición: la agenda de cada
    equipo favorito y, de cada jugador favorito, la de su club y la de su selección.
  · NBA: solo la NBA (marcador de ESPN día por día). Favoritos: los equipos y el equipo de cada jugador.
  · Tenis: solo ATP y WTA, individuales (marcador de ESPN por mes: los torneos con sus partidos). Favoritos: tenistas.

Los días van en la hora de Chile (common.ZONA). La semana se cambia con flechas y el día con una tira de siete días que
dice cuántos partidos hay y marca con ★ los días en que juega algo que sigues. Al lado, «De tus favoritos»: sus
próximos partidos; al tocar uno, el calendario salta a ese día.

Todo va dentro de un fragmento: cambiar de deporte, semana, día o liga no recarga el resto de la app.
Estilos en tema.py (bloque «Calendario»).
"""
from __future__ import annotations

import hashlib
import re
from datetime import date, datetime, timedelta, timezone
from html import escape as _esc
from zoneinfo import ZoneInfo

import streamlit as st

import favoritos
import favoritos_datos as fd
import favoritos_pagina as fp
import selecciones
from common import ZONA, get_json, num

TZ = ZoneInfo(ZONA)
ET = ZoneInfo("America/New_York")   # ESPN arma el marcador de la NBA y las fechas de los torneos de tenis en hora del este
DEPORTES = ["Fútbol", "NBA", "Tenis"]
TODAS = "todas"
DIAS_FAVORITOS = 14     # «De tus favoritos»: los partidos de estos días (y, de quien no juega en ellos, el próximo)
MAX_FAVORITOS = 12

DIAS_SEMANA = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]
DIAS_CORTOS = ["lun", "mar", "mié", "jue", "vie", "sáb", "dom"]
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre",
         "diciembre"]
MESES_CORTOS = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]

# Ligas del calendario de fútbol, en el orden de la página. Los torneos de selecciones solo traen partidos cuando se juegan.
LIGAS_FUTBOL = {
    "fifa.world": "Mundial", "conmebol.america": "Copa América", "uefa.euro": "Eurocopa",
    "uefa.champions": "Champions League", "eng.1": "Premier League", "esp.1": "LaLiga", "ita.1": "Serie A",
    "ger.1": "Bundesliga", "fra.1": "Ligue 1", "uefa.europa": "Europa League",
    "conmebol.libertadores": "Copa Libertadores", "conmebol.sudamericana": "Copa Sudamericana",
    "chi.1": "Liga Chilena", "arg.1": "Liga Argentina", "bra.1": "Brasileirão", "mex.1": "Liga MX", "usa.1": "MLS",
}
# Otras competiciones en las que pueden jugar tus favoritos (el resto usa el nombre corto de ESPN)
_OTRAS = {
    "uefa.europa.conf": "Conference League", "uefa.nations": "Nations League", "uefa.super_cup": "Supercopa de Europa",
    "fifa.friendly": "Amistoso internacional", "fifa.cwc": "Mundial de Clubes", "fifa.intercontinental_cup": "Copa Intercontinental",
    "esp.copa_del_rey": "Copa del Rey", "esp.super_cup": "Supercopa de España", "eng.fa": "FA Cup",
    "eng.league_cup": "Copa de la Liga inglesa", "ita.coppa_italia": "Copa Italia", "ger.dfb_pokal": "Copa de Alemania",
    "fra.coupe_de_france": "Copa de Francia", "chi.copa_chi": "Copa Chile", "arg.copa": "Copa Argentina",
    "bra.copa_do_brazil": "Copa de Brasil", "concacaf.champions": "Concachampions", "club.friendly": "Amistoso",
}

_SOCCER = "https://site.api.espn.com/apis/site/v2/sports/soccer"
_NBA = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba"
_TENIS = "https://site.api.espn.com/apis/site/v2/sports/tennis/{tour}/scoreboard"
_ATLETA_FUTBOL = "https://site.web.api.espn.com/apis/common/v3/sports/soccer/athletes/{id}"
_BUSCA = "https://site.web.api.espn.com/apis/search/v2"
_LOGO_NBA = "https://a.espncdn.com/i/teamlogos/leagues/500/nba.png"


# ================================================================ fechas
def a_local(iso, tz=TZ) -> datetime | None:
    """'2026-12-02T20:30Z' → datetime en la zona pedida (Chile por defecto); None si no es una fecha."""
    try:
        dt = datetime.fromisoformat(str(iso).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(tz)


def semana(d: date) -> list[date]:
    """Los siete días (lunes a domingo) de la semana de «d»."""
    lunes = d - timedelta(days=d.weekday())
    return [lunes + timedelta(days=i) for i in range(7)]


def meses(dias: list[date]) -> list[str]:
    """Meses (AAAAMM) que hay que pedir para cubrir esos días, con un día de margen a cada lado: un partido de la noche
    en Chile puede caer al día siguiente en hora de ESPN."""
    out = []
    for d in [dias[0] - timedelta(days=1), *dias, dias[-1] + timedelta(days=1)]:
        m = d.strftime("%Y%m")
        if m not in out:
            out.append(m)
    return out


def fecha_larga(d: date) -> str:
    return f"{DIAS_SEMANA[d.weekday()]} {d.day} de {MESES[d.month - 1]}"


def rango(dias: list[date]) -> str:
    """'30 nov – 6 dic 2026' o '7 – 13 dic 2026'."""
    a, b = dias[0], dias[-1]
    if a.month == b.month:
        return f"{a.day} – {b.day} {MESES_CORTOS[b.month - 1]} {b.year}"
    ini = f"{a.day} {MESES_CORTOS[a.month - 1]}" + (f" {a.year}" if a.year != b.year else "")
    return f"{ini} – {b.day} {MESES_CORTOS[b.month - 1]} {b.year}"


# ================================================================ lectura de ESPN (pura: se prueba)
def nombre_competicion(slug: str, liga: dict | None = None) -> str:
    if slug in LIGAS_FUTBOL:
        return LIGAS_FUTBOL[slug]
    if slug in _OTRAS:
        return _OTRAS[slug]
    if slug.startswith("fifa.worldq"):
        return "Eliminatorias al Mundial"
    liga = liga or {}
    return str(liga.get("shortName") or liga.get("abbreviation") or liga.get("name") or slug or "Otra competición")


_TRAD_VIVO = [(r"\b(Halftime|HT)\b", "Entretiempo"), (r"\bEnd of\b", "Fin del"), (r"\b1st\b", "1.º"), (r"\b2nd\b", "2.º"),
              (r"\b3rd\b", "3.º"), (r"\b4th\b", "4.º"), (r"\bIn Progress\b", "En juego"), (r"\bDelayed\b", "Demorado")]


def _estado(status: dict | None) -> tuple[str, str]:
    """(estado, texto): ('pre', ''), ('in', "67'"), ('post', 'Final' | 'Aplazado' | 'Cancelado' | 'Suspendido')."""
    tipo = (status or {}).get("type") or {}
    estado = tipo.get("state") or "pre"
    nombre = str(tipo.get("name") or "").upper()
    if "POSTPONED" in nombre:
        return "post", "Aplazado"
    if "CANCEL" in nombre:
        return "post", "Cancelado"
    if any(x in nombre for x in ("SUSPENDED", "ABANDONED", "FORFEIT")):
        return "post", "Suspendido"
    if estado == "post":
        return "post", "Final"
    if estado == "in":
        txt = str(tipo.get("shortDetail") or tipo.get("detail") or "").strip()
        for patron, es in _TRAD_VIVO:
            txt = re.sub(patron, es, txt)
        return "in", txt or "En juego"
    return "pre", ""


def _logo(team: dict) -> str:
    if team.get("logo"):
        return str(team["logo"])
    logos = team.get("logos") or []
    return str((logos[0] or {}).get("href") or "") if logos else ""


def _equipo(x: dict, estado: str, texto: str) -> dict:
    t = x.get("team") or {}
    sc = num(x.get("score"))
    nombre = str(t.get("displayName") or t.get("shortDisplayName") or t.get("abbreviation") or "").strip()
    nombre = "Por definir" if nombre.upper() in ("", "TBD") else selecciones.nombre(nombre)
    return {"id": str(t.get("id") or x.get("id") or ""), "n": nombre, "img": _logo(t),
            "score": str(int(sc)) if sc is not None and (estado == "in" or texto == "Final") else "",
            "gana": bool(x.get("winner"))}


def _cuando(c: dict, ev: dict, tz=TZ) -> tuple[datetime | None, str]:
    dt = a_local(c.get("date") or c.get("startDate") or ev.get("date"), tz)
    con_hora = c.get("timeValid", ev.get("timeValid", True)) is not False
    return dt, (dt.strftime("%H:%M") if dt and con_hora else "")


def partidos_eventos(eventos, comp: str = "", comp_n: str = "", logo: str = "") -> list[dict]:
    """Eventos de ESPN (el marcador de una liga o la agenda de un equipo; fútbol o NBA) → partidos, el local primero.

    Cada partido: {id, inicio, dia, hora, estado, texto, comp, comp_n, logo, equipos: [local, visita]}."""
    out = []
    for ev in eventos or []:
        c = (ev.get("competitions") or [{}])[0]
        cs = c.get("competitors") or []
        if len(cs) < 2:
            continue
        loc = next((x for x in cs if x.get("homeAway") == "home"), cs[0])
        vis = next((x for x in cs if x is not loc), cs[1])
        dt, hora = _cuando(c, ev)
        if dt is None:
            continue
        estado, texto = _estado(c.get("status") or ev.get("status"))
        liga = ev.get("league") if isinstance(ev.get("league"), dict) else {}
        slug = comp or str(liga.get("slug") or "")
        out.append({"id": str(ev.get("id") or c.get("id") or ""), "inicio": dt.isoformat(), "dia": dt.date().isoformat(),
                    "hora": hora, "estado": estado, "texto": texto, "comp": slug,
                    "comp_n": comp_n or nombre_competicion(slug, liga), "logo": logo,
                    "equipos": [_equipo(loc, estado, texto), _equipo(vis, estado, texto)]})
    return out


def ronda(txt) -> str:
    """Ronda de un partido de tenis en español ('Quarterfinal' → 'Cuartos de final')."""
    t = str(txt or "").strip()
    b = t.lower()
    if b.startswith("qualifying"):
        return "Clasificación"
    fijas = {"final": "Final", "semifinal": "Semifinal", "semifinals": "Semifinal", "quarterfinal": "Cuartos de final",
             "quarterfinals": "Cuartos de final", "round robin": "Fase de grupos"}
    if b in fijas:
        return fijas[b]
    m = re.fullmatch(r"round of (\d+)", b)
    if m:
        return f"Ronda de {m.group(1)}"
    m = re.fullmatch(r"round (\d+)", b)
    if m:
        return f"{m.group(1)}.ª ronda"
    return t


def _tenista(x: dict) -> dict:
    a = x.get("athlete") or {}
    sets = []
    for s in x.get("linescores") or []:
        v = num(s.get("value"))
        if v is not None:
            tb = num(s.get("tiebreak"))
            sets.append([str(int(v)), str(int(tb)) if tb is not None else ""])
    nombre = str(a.get("displayName") or a.get("fullName") or "").strip()
    return {"id": str(a.get("id") or x.get("id") or ""), "n": "Por definir" if nombre.upper() in ("", "TBD") else nombre,
            "img": str((a.get("flag") or {}).get("href") or ""), "sets": sets, "gana": bool(x.get("winner")), "score": ""}


def partidos_tenis(eventos, tour: str) -> tuple[list[dict], list[dict]]:
    """Marcador de tenis de ESPN → (torneos, partidos individuales). Los torneos: {id, n, tour, desde, hasta} (días)."""
    torneos, partidos = [], []
    for ev in eventos or []:
        ini, fin = a_local(ev.get("date"), ET), a_local(ev.get("endDate"), ET)
        if ini is None:
            continue
        tid = f"{tour}:{ev.get('id')}"
        nombre = str(ev.get("name") or ev.get("shortName") or "Torneo")
        torneos.append({"id": tid, "n": nombre, "tour": tour, "desde": ini.date().isoformat(),
                        "hasta": (fin or ini).date().isoformat()})
        for gp in ev.get("groupings") or []:
            for c in gp.get("competitions") or []:
                tipo = str((c.get("type") or {}).get("slug") or (gp.get("grouping") or {}).get("slug") or "")
                if not tipo.endswith("singles"):            # solo individuales (sin dobles)
                    continue
                cs = sorted(c.get("competitors") or [], key=lambda x: x.get("order") or 0)
                if len(cs) < 2:
                    continue
                jug = [_tenista(x) for x in cs[:2]]
                if all(j["n"] == "Por definir" for j in jug):
                    continue
                dt, hora = _cuando(c, ev)
                if dt is None:
                    continue
                estado, texto = _estado(c.get("status"))
                partidos.append({"id": f"{tour}:{c.get('id')}", "inicio": dt.isoformat(), "dia": dt.date().isoformat(),
                                 "hora": hora, "estado": estado, "texto": texto, "comp": tid, "comp_n": nombre,
                                 "logo": "", "tour": tour, "ronda": ronda((c.get("round") or {}).get("displayName")),
                                 "equipos": jug})
    return torneos, partidos


# ================================================================ favoritos (puro: se prueba)
def marcar(partidos: list[dict], seguidos: dict, tenis: bool = False) -> list[dict]:
    """Marca lo que sigues. «seguidos»: {id de equipo: [nombres]} (fútbol y NBA) o {(tour, clave del tenista): [nombres]}.

    Cada partido queda con «fav» (¿juega algo que sigues?) y «por» (a quién sigues ahí); cada equipo, con «fav».
    Un nombre vacío en «seguidos» se reemplaza por el del equipo del partido."""
    out = []
    for p in partidos:
        por, eqs = [], []
        for e in p["equipos"]:
            if tenis:
                claves = fp._claves_tenis(e["n"]) if e["n"] != "Por definir" else set()
                motivos = [m for k in claves for m in seguidos.get((p.get("tour"), k), [])]
            else:
                motivos = seguidos.get(e["id"], []) if e["id"] else []
            motivos = [m or e["n"] for m in motivos]
            eqs.append({**e, "fav": bool(motivos)})
            por += [m for m in motivos if m not in por]
        out.append({**p, "equipos": eqs, "fav": bool(por), "por": por})
    return out


def proximos_favoritos(partidos: list[dict], hoy: date, dias: int = DIAS_FAVORITOS, n: int = MAX_FAVORITOS) -> list[dict]:
    """Los partidos por jugar de lo que sigues en los próximos «dias» días; quien no juega en ellos aporta su próximo."""
    desde, hasta = hoy.isoformat(), (hoy + timedelta(days=dias)).isoformat()
    unicos = {p["id"]: p for p in partidos if p.get("fav") and p["estado"] != "post" and p["dia"] >= desde}
    futuros = sorted(unicos.values(), key=lambda p: p["inicio"])
    elegidos = [p for p in futuros if p["dia"] <= hasta]
    cubiertos = {m for p in elegidos for m in p["por"]}
    for p in futuros:
        if p["dia"] > hasta and any(m not in cubiertos for m in p["por"]):
            elegidos.append(p)
            cubiertos.update(p["por"])
    return sorted(elegidos, key=lambda p: p["inicio"])[:n]


def agrupar(partidos: list[dict], orden: list[str]) -> list[dict]:
    """Por competición: primero las que tienen algo que sigues, luego en el orden de «orden», luego por nombre.
    Dentro de cada una, por hora."""
    grupos: dict = {}
    for p in sorted(partidos, key=lambda p: (p["inicio"], p["equipos"][0]["n"])):
        g = grupos.setdefault(p["comp"], {"comp": p["comp"], "n": p["comp_n"], "logo": p.get("logo", ""),
                                          "tour": p.get("tour", ""), "partidos": []})
        g["logo"] = g["logo"] or p.get("logo", "")
        g["partidos"].append(p)

    def clave(g):
        fav = any(p.get("fav") for p in g["partidos"])
        return (not fav, orden.index(g["comp"]) if g["comp"] in orden else len(orden), g["n"])

    return sorted(grupos.values(), key=clave)


def visibles(partidos: list[dict]) -> list[dict]:
    """Sin los partidos cancelados (ESPN deja, p. ej., los de playoffs que no hicieron falta), salvo los de lo que sigues."""
    return [p for p in partidos if p["texto"] != "Cancelado" or p.get("fav")]


def conteo(partidos: list[dict]) -> dict[str, tuple[int, bool]]:
    """{día: (partidos, ¿juega algo que sigues?)}."""
    out: dict[str, tuple[int, bool]] = {}
    for p in partidos:
        n, fav = out.get(p["dia"], (0, False))
        out[p["dia"]] = (n + 1, fav or bool(p.get("fav")))
    return out


# ================================================================ descargas (con caché; lanzan si fallan, así no se guarda un error)
@st.cache_data(ttl=600, show_spinner=False)
def _futbol_mes(slug: str, mes: str) -> list[dict]:
    js = get_json(f"{_SOCCER}/{slug}/scoreboard", params={"dates": mes, "limit": 500}, timeout=10, retries=1)
    liga = (js.get("leagues") or [{}])[0]
    return partidos_eventos(js.get("events"), slug, LIGAS_FUTBOL.get(slug, ""), _logo(liga))


@st.cache_data(ttl=600, show_spinner=False)
def _nba_dia(dia_et: str) -> list[dict]:
    js = get_json(f"{_NBA}/scoreboard", params={"dates": dia_et}, timeout=10, retries=1)
    return partidos_eventos(js.get("events"), "nba", "NBA", _LOGO_NBA)


@st.cache_data(ttl=900, show_spinner=False)
def _tenis_mes(tour: str, mes: str) -> tuple[list[dict], list[dict]]:
    js = get_json(_TENIS.format(tour=tour.lower()), params={"dates": mes}, timeout=10, retries=1)
    return partidos_tenis(js.get("events"), tour)


@st.cache_data(ttl=1800, show_spinner=False)
def _agenda_futbol(team_id: str) -> list[dict]:
    """Próximos partidos de un equipo (club o selección) en todas sus competiciones."""
    js = get_json(f"{_SOCCER}/all/teams/{team_id}/schedule", params={"fixture": "true"}, timeout=10, retries=1)
    return partidos_eventos(js.get("events"))


@st.cache_data(ttl=1800, show_spinner=False)
def _agenda_nba(team_id: str) -> list[dict]:
    js = get_json(f"{_NBA}/teams/{team_id}/schedule", timeout=10, retries=1)
    return [p for p in partidos_eventos(js.get("events"), "nba", "NBA", _LOGO_NBA) if p["estado"] != "post"]


@st.cache_data(ttl=7 * 86400, show_spinner=False)
def _seleccion(pais: str, femenina: bool = False) -> dict | None:
    """Selección absoluta de un país en ESPN ({id, n}), buscándola por su nombre."""
    js = get_json(_BUSCA, params={"query": pais, "limit": 40}, timeout=6, retries=1)
    buscado = "women's soccer team" if femenina else "men's soccer team"
    candidatos = []
    for r in js.get("results") or []:
        if r.get("type") != "team":
            continue
        for c in r.get("contents") or []:
            m = re.search(r"~t:(\d+)$", str(c.get("uid") or ""))
            if c.get("sport") == "soccer" and m and fp._norm(c.get("displayName")) == fp._norm(pais):
                sub = str(c.get("subtitle") or "").lower()
                exacto = sub == buscado                         # «Men's soccer team»: la absoluta (las juveniles se llaman «Chile U20»)
                if exacto or ("women" in sub) == femenina:
                    candidatos.append((not exacto, {"id": m.group(1), "n": str(c.get("displayName"))}))
    return min(candidatos, key=lambda x: x[0])[1] if candidatos else None


@st.cache_data(ttl=86400, show_spinner=False)
def _jugador_futbol(pid: str) -> dict:
    """Club y selección de un futbolista ({n, club: {id, n} | None, sel: {id, n} | None})."""
    js = get_json(_ATLETA_FUTBOL.format(id=pid), timeout=8, retries=1)
    a = js.get("athlete", js)
    club = a.get("team") or {}
    out = {"n": str(a.get("displayName") or ""), "sel": None,
           "club": {"id": str(club["id"]), "n": str(club.get("displayName") or "")} if club.get("id") else None}
    pais = str(a.get("citizenship") or "")
    if pais:
        try:
            out["sel"] = _seleccion(pais, str(a.get("gender") or "").upper() == "FEMALE")
        except Exception:  # noqa: BLE001
            pass
    return out


# ================================================================ lo que sigues, por deporte
def _seguidos(dep: str) -> dict:
    seg: dict = {}

    def poner(clave, nombre):
        lista = seg.setdefault(clave, [])
        if nombre not in lista:
            lista.append(nombre)

    if dep == "Fútbol":
        for fid in favoritos.lista("futbol"):
            poner(fid.split(":")[-1], favoritos.meta("futbol", fid).get("n", ""))
        jugadores = favoritos.lista("futbol_jug")
        for pid, info in zip(jugadores, fd._paralelo([lambda p=p: _jugador_futbol(p) for p in jugadores])):
            nombre = favoritos.meta("futbol_jug", pid).get("n") or (info or {}).get("n") or "Jugador"
            for t in ((info or {}).get("club"), (info or {}).get("sel")):
                if t:
                    poner(t["id"], nombre)
    elif dep == "NBA":
        ids_eq, ids_jug = favoritos.lista("equipos"), favoritos.lista("jugadores")
        equipos = fd.mapa_equipos() if ids_eq or ids_jug else {}
        for tid in ids_eq:
            poner(tid, favoritos.meta("equipos", tid).get("n") or (equipos.get(tid) or {}).get("nombre", ""))
        info = fd.jugadores_info() if ids_jug else {}
        for pid in ids_jug:
            meta = favoritos.meta("jugadores", pid)
            eq = fd.equipo_de_jugador(pid)
            if eq is None:                                      # jugador marcado desde la búsqueda de ESPN: «Jugador · Lakers»
                txt = fp._norm(meta.get("s", "").split("·")[-1])
                eq = next((e for e in equipos.values() if txt and (txt == fp._norm(e["nombre"]) or
                                                                  fp._norm(e["nombre"]).endswith(" " + txt))), None)
            if eq:
                poner(eq["id"], meta.get("n") or (info.get(pid) or {}).get("nombre") or "Jugador")
    else:
        for fid in favoritos.lista("tenis"):
            tour, nombre = (fid.split(":", 1) + [""])[:2]
            for k in fp._claves_tenis(nombre):
                poner((tour, k), favoritos.meta("tenis", fid).get("n") or nombre)
    return seg


def _sin_repetir(*listas) -> list[dict]:
    vistos, out = set(), []
    for lista in listas:
        for p in lista or []:
            if p["id"] not in vistos:
                vistos.add(p["id"])
                out.append(p)
    return out


def _datos(dep: str, dias: list[date], hoy: date, seguidos: dict) -> dict:
    """{partidos (de la semana), proximos (de tus favoritos), torneos (tenis), error}."""
    datos = _datos_red(dep, dias, hoy, seguidos)
    return {**datos, "partidos": visibles(datos["partidos"])}


def _datos_red(dep: str, dias: list[date], hoy: date, seguidos: dict) -> dict:
    desde, hasta = dias[0].isoformat(), dias[-1].isoformat()
    if dep == "Fútbol":
        pedidos = [(s, m) for s in LIGAS_FUTBOL for m in meses(dias)]
        res = fd._paralelo([lambda s=s, m=m: _futbol_mes(s, m) for s, m in pedidos]
                           + [lambda t=t: _agenda_futbol(t) for t in seguidos], hilos=16)
        ligas, agendas = res[:len(pedidos)], res[len(pedidos):]
        agenda = marcar(_sin_repetir(*agendas), seguidos)
        todos = marcar(_sin_repetir(*ligas, *agendas), seguidos)
        return {"partidos": [p for p in todos if desde <= p["dia"] <= hasta], "torneos": [],
                "proximos": proximos_favoritos(agenda, hoy), "error": all(r is None for r in ligas)}
    if dep == "NBA":
        dias_et = [(dias[0] + timedelta(days=i - 1)).strftime("%Y%m%d") for i in range(8)]
        res = fd._paralelo([lambda d=d: _nba_dia(d) for d in dias_et] + [lambda t=t: _agenda_nba(t) for t in seguidos])
        juegos, agendas = res[:len(dias_et)], res[len(dias_et):]
        todos = marcar(_sin_repetir(*juegos), seguidos)
        return {"partidos": [p for p in todos if desde <= p["dia"] <= hasta], "torneos": [],
                "proximos": proximos_favoritos(marcar(_sin_repetir(*agendas), seguidos), hoy),
                "error": all(r is None for r in juegos)}
    siguiente = (date(hoy.year, hoy.month, 1) + timedelta(days=32)).strftime("%Y%m")
    lista_meses = list(dict.fromkeys(meses(dias) + [hoy.strftime("%Y%m"), siguiente]))
    pedidos = [(t, m) for t in ("ATP", "WTA") for m in lista_meses]
    res = fd._paralelo([lambda t=t, m=m: _tenis_mes(t, m) for t, m in pedidos])
    torneos = {t["id"]: t for r in res if r for t in r[0]}
    todos = marcar(_sin_repetir(*(r[1] for r in res if r)), seguidos, tenis=True)
    return {"partidos": [p for p in todos if desde <= p["dia"] <= hasta], "torneos": list(torneos.values()),
            "proximos": proximos_favoritos(todos, hoy), "error": all(r is None for r in res)}


# ================================================================ dibujo
def _iniciales(nombre: str) -> str:
    partes = [p for p in str(nombre).replace(".", " ").split() if p]
    return "".join(p[0] for p in partes[:2]).upper() or "?"


def _img(url: str, nombre: str, clase: str = "cal-img") -> str:
    dentro = (f'<img src="{_esc(url)}" alt="" loading="lazy">' if url
              else f'<span>{_esc(_iniciales(nombre))}</span>')
    return f'<span class="{clase}">{dentro}</span>'


def _linea(e: dict, p: dict, tenis: bool) -> str:
    final = p["texto"] == "Final"
    hay_ganador = final and any(x.get("gana") for x in p["equipos"])
    clase = "cal-eq" + (" gana" if hay_ganador and e.get("gana") else " pierde" if hay_ganador else "")
    if tenis:
        marcador = "".join(f'<i>{v}{f"<sup>{tb}</sup>" if tb else ""}</i>' for v, tb in e.get("sets") or [])
    else:
        marcador = f'<i>{e["score"]}</i>' if e.get("score") else ""
    estrella = '<em title="Lo sigues">★</em>' if e.get("fav") else ""
    return (f'<div class="{clase}">{_img(e.get("img", ""), e["n"], "cal-img es-bandera" if tenis else "cal-img")}'
            f'<b>{_esc(e["n"])}</b>{estrella}<span class="cal-sc">{marcador}</span></div>')


def _hora(p: dict) -> str:
    if p["estado"] == "pre":
        return _esc(p["hora"]) if p["hora"] else '<span class="cal-sinhora" title="Hora por confirmar">Sin hora</span>'
    if len(p["texto"]) > 7:                                 # «Cancelado», «Entretiempo»… no caben en la columna de la hora
        return f'<span class="cal-largo">{_esc(p["texto"])}</span>'
    return _esc(p["texto"])


def _fila(p: dict, tenis: bool) -> str:
    clase = "cal-p" + (" es-fav" if p.get("fav") else "") + (" es-vivo" if p["estado"] == "in" else "") \
        + (" es-final" if p["estado"] == "post" else "")
    sub = f'<small>{_esc(p["ronda"])}</small>' if p.get("ronda") else ""
    eqs = "".join(_linea(e, p, tenis) for e in p["equipos"])
    return f'<div class="{clase}"><div class="cal-h">{_hora(p)}{sub}</div><div class="cal-eqs">{eqs}</div></div>'


def _grupo(g: dict, n_txt: str = "") -> str:
    logo = f'<img src="{_esc(g["logo"])}" alt="" loading="lazy">' if g.get("logo") else ""
    tour = f'<span class="cal-tour">{_esc(g["tour"])}</span>' if g.get("tour") else ""
    return f'<div class="cal-grupo">{logo}{tour}<span>{_esc(g["n"])}</span><i>{n_txt}</i></div>'


def _plural(n: int, uno: str, varios: str) -> str:
    return f"{n} {uno if n == 1 else varios}"


def _etiqueta_dia(d: date, hoy: date, n: int, fav: bool) -> str:
    """Texto (Markdown) de cada día de la tira: «lun **30** *12*», con «hoy» y una ★ si juega algo que sigues."""
    corto = "hoy" if d == hoy else DIAS_CORTOS[d.weekday()]
    return f"{corto} **{d.day}** *{n if n else '–'}*" + (" `★`" if fav else "")


def _mover(dias: int) -> None:
    d = date.fromisoformat(st.session_state["cal_sel"]) + timedelta(days=dias)
    st.session_state["cal_sel"] = d.isoformat()


def _ir_a_dia(dia: str) -> None:
    st.session_state["cal_sel"] = dia


def _elegir_dia(clave: str) -> None:
    valor = st.session_state.get(clave)
    if valor:
        st.session_state["cal_sel"] = valor
    else:                                                   # tocó el día ya elegido: sigue elegido
        st.session_state[clave] = st.session_state["cal_sel"]


def _restaurar(clave: str, respaldo: str) -> None:
    """Los controles de una opción se desmarcan al tocar la elegida: aquí se vuelve a marcar."""
    if st.session_state.get(clave) is None:
        st.session_state[clave] = st.session_state.get(respaldo)
    else:
        st.session_state[respaldo] = st.session_state[clave]


def _navegacion(dias: list[date], sel: date, hoy: date) -> None:
    """«30 nov – 6 dic 2026» a la izquierda; semana anterior, siguiente y «Hoy» a la derecha."""
    with st.container(key="cal_nav", horizontal=True, vertical_alignment="center", gap="small"):
        st.markdown(f'<div class="cal-rango">{_esc(rango(dias))}</div>', unsafe_allow_html=True)
        st.button("Semana anterior", key="cal_prev", icon=":material/chevron_left:", on_click=_mover, args=(-7,))
        st.button("Semana siguiente", key="cal_next", icon=":material/chevron_right:", on_click=_mover, args=(7,))
        st.button("Hoy", key="cal_hoy", on_click=_ir_a_dia, args=(hoy.isoformat(),), disabled=sel == hoy)


def _tira(dias: list[date], sel: date, hoy: date, cuenta: dict) -> None:
    clave = f"cal_dia_{dias[0].isoformat()}"
    st.session_state[clave] = sel.isoformat()
    etiquetas = {d.isoformat(): _etiqueta_dia(d, hoy, *cuenta.get(d.isoformat(), (0, False))) for d in dias}
    st.segmented_control("Día", list(etiquetas), key=clave, format_func=etiquetas.get, label_visibility="collapsed",
                         on_change=_elegir_dia, args=(clave,), width="stretch")


def _opciones_liga(partidos: list[dict]) -> list[str]:
    """«Todas» + las ligas que juegan esta semana (en el orden de LIGAS_FUTBOL). Deja la elegida dentro de las opciones."""
    con_partidos = {p["comp"] for p in partidos}
    opciones = [TODAS] + [s for s in LIGAS_FUTBOL if s in con_partidos]
    if st.session_state.get("cal_liga") not in opciones:
        st.session_state["cal_liga"] = TODAS
    st.session_state["_cal_liga_ok"] = st.session_state["cal_liga"]
    return opciones


def _filtro_ligas(opciones: list[str]) -> None:
    st.pills("Liga", opciones, key="cal_liga", label_visibility="collapsed",
             format_func=lambda s: "Todas las ligas" if s == TODAS else LIGAS_FUTBOL[s],
             on_change=_restaurar, args=("cal_liga", "_cal_liga_ok"))


def _lista(dep: str, sel: date, hoy: date, partidos: list[dict], torneos: list[dict], liga: str, error: bool) -> None:
    tenis = dep == "Tenis"
    del_dia = [p for p in partidos if p["dia"] == sel.isoformat()]
    titulo = ("Hoy · " if sel == hoy else "") + fecha_larga(sel)
    partes = [f'<div class="cal-dia-cab"><b>{_esc(titulo)}</b><span>{_plural(len(del_dia), "partido", "partidos")}</span></div>']
    orden = list(LIGAS_FUTBOL) if dep == "Fútbol" else []
    grupos = agrupar(del_dia, orden)
    if tenis:   # torneos en juego ese día aunque aún no publiquen partidos
        en_juego = [t for t in torneos if t["desde"] <= sel.isoformat() <= t["hasta"]]
        ya = {g["comp"] for g in grupos}
        grupos += [{"comp": t["id"], "n": t["n"], "logo": "", "tour": t["tour"], "partidos": []}
                   for t in sorted(en_juego, key=lambda t: (t["tour"], t["n"])) if t["id"] not in ya]
    for g in grupos:
        partes.append(_grupo(g, str(len(g["partidos"])) if g["partidos"] else ""))
        if g["partidos"]:
            partes += [_fila(p, tenis) for p in g["partidos"]]
        else:
            partes.append('<p class="cal-nota">El orden de juego de este día aún no se publica.</p>')
    if not grupos:
        if error:
            txt = "No pudimos cargar el calendario ahora mismo. Inténtalo de nuevo en un momento."
        elif dep == "Fútbol" and liga != TODAS:
            txt = f"Sin partidos de {LIGAS_FUTBOL.get(liga, 'esta liga')} este día."
        elif dep == "Fútbol":
            txt = "No hay partidos de estas ligas este día."
        elif dep == "NBA":
            txt = "No hay partidos de la NBA este día."
        else:
            txt = "No hay torneos ATP ni WTA en juego este día."
        partes.append(f'<div class="cal-vacio"><b>{_esc(txt)}</b>'
                      + ("<span>Elige otro día de la semana o cambia de semana con las flechas.</span>" if not error else "")
                      + "</div>")
        if tenis and not error:
            proximos = sorted((t for t in torneos if t["desde"] > sel.isoformat()), key=lambda t: (t["desde"], t["tour"]))[:5]
            if proximos:
                partes.append('<div class="cal-grupo"><span>Próximos torneos</span><i></i></div>')
                for t in proximos:
                    d1, d2 = date.fromisoformat(t["desde"]), date.fromisoformat(t["hasta"])
                    partes.append(f'<div class="cal-torneo"><span class="cal-tour">{_esc(t["tour"])}</span>'
                                  f'<b>{_esc(t["n"])}</b><small>{d1.day} {MESES_CORTOS[d1.month - 1]} – '
                                  f'{d2.day} {MESES_CORTOS[d2.month - 1]}</small></div>')
    with st.container(key="cal_lista"):
        st.markdown("".join(partes), unsafe_allow_html=True)


_VACIO_FAV = {"Fútbol": "Aún no sigues equipos ni jugadores de fútbol.", "NBA": "Aún no sigues equipos ni jugadores de la NBA.",
              "Tenis": "Aún no sigues tenistas."}
_NADA_FAV = {"Fútbol": "Lo que sigues no tiene partidos programados por ahora.",
             "NBA": "Lo que sigues no tiene partidos programados por ahora.",
             "Tenis": "Tus tenistas no tienen partidos programados por ahora. ESPN publica cada partido cuando sale "
                      "el orden de juego del torneo."}


def _fila_favorito(p: dict, hoy: date) -> str:
    d = date.fromisoformat(p["dia"])
    corto = "hoy" if d == hoy else DIAS_CORTOS[d.weekday()]
    a, b = p["equipos"]
    if p["estado"] == "in":
        cuando = f'<span class="cal-fv-vivo">En vivo · {_esc(p["texto"])}</span>'
    else:
        cuando = _esc(p["hora"] or "Hora por confirmar")
    meta = " · ".join(x for x in (cuando, _esc(p["comp_n"]), _esc(p.get("ronda", ""))) if x)
    return (f'<div class="cal-fv"><div class="cal-fv-dia{" es-hoy" if d == hoy else ""}"><small>{corto}</small>'
            f'<b>{d.day}</b><small>{MESES_CORTOS[d.month - 1]}</small></div>'
            f'<div class="cal-fv-txt"><b>{_esc(a["n"])} <i>vs</i> {_esc(b["n"])}</b><small>{meta}</small>'
            f'<small class="cal-fv-por">★ {_esc(", ".join(p["por"]))}</small></div></div>')


def _panel(dep: str, seguidos: dict, proximos: list[dict], hoy: date, ir_a_favoritos) -> None:
    with st.container(key="cal_panel"):
        st.markdown(f'<div class="fv-panel-cab"><b>De tus favoritos</b><span>{len(proximos) or ""}</span></div>',
                    unsafe_allow_html=True)
        if not seguidos:
            st.markdown(f'<p class="fv-nota">{_VACIO_FAV[dep]} Márcalos con la estrella en Favoritos y sus partidos '
                        'aparecerán aquí y destacados en el calendario.</p>', unsafe_allow_html=True)
            if ir_a_favoritos and st.button("Ir a Favoritos", key="cal_ir_fav", icon=":material/star:"):
                ir_a_favoritos(dep)
                st.rerun()
            return
        if not proximos:
            st.markdown(f'<p class="fv-nota">{_NADA_FAV[dep]}</p>', unsafe_allow_html=True)
            return
        for p in proximos:
            h = hashlib.md5(p["id"].encode()).hexdigest()[:10]
            with st.container(key=f"cal_fv_{h}", horizontal=True, vertical_alignment="center", gap="small"):
                st.markdown(_fila_favorito(p, hoy), unsafe_allow_html=True)
                st.button("Ver en el calendario", key=f"cal_ver_{h}", icon=":material/chevron_right:",
                          on_click=_ir_a_dia, args=(p["dia"],))
        st.markdown(f'<p class="fv-nota">Próximos {DIAS_FAVORITOS} días y, de quien no juega en ellos, su siguiente '
                    'partido. Toca uno para verlo en el calendario.</p>', unsafe_allow_html=True)


@st.fragment
def _contenido(ir_a_favoritos=None) -> None:
    global_ = st.session_state.get("sl_deporte")
    if st.session_state.get("_cal_dep_global") != global_:      # el deporte de la barra superior manda al entrar o al cambiarlo
        st.session_state["_cal_dep_global"] = global_
        if global_ in DEPORTES:
            st.session_state["cal_dep"] = global_
    if st.session_state.get("cal_dep") not in DEPORTES:
        st.session_state["cal_dep"] = "Fútbol"
    st.session_state["_cal_dep_ok"] = st.session_state["cal_dep"]
    st.segmented_control("Deporte", DEPORTES, key="cal_dep", label_visibility="collapsed",
                         on_change=_restaurar, args=("cal_dep", "_cal_dep_ok"))
    dep = st.session_state.get("cal_dep") or "Fútbol"

    hoy = datetime.now(TZ).date()
    try:
        sel = date.fromisoformat(str(st.session_state.get("cal_sel")))
    except ValueError:
        sel = hoy
    st.session_state["cal_sel"] = sel.isoformat()
    dias = semana(sel)

    with st.spinner("Cargando calendario…"):
        seguidos = _seguidos(dep)
        datos = _datos(dep, dias, hoy, seguidos)

    izq, der = st.columns([1.6, 1], gap="large")
    with izq:
        _navegacion(dias, sel, hoy)
        partidos, liga = datos["partidos"], TODAS
        if dep == "Fútbol":                                     # la liga elegida cambia también la cuenta de cada día
            opciones = _opciones_liga(partidos)
            liga = st.session_state["cal_liga"]
            if liga != TODAS:
                partidos = [p for p in partidos if p["comp"] == liga]
        _tira(dias, sel, hoy, conteo(partidos))
        if dep == "Fútbol":
            _filtro_ligas(opciones)
        _lista(dep, sel, hoy, partidos, datos["torneos"], liga, datos["error"])
    with der:
        _panel(dep, seguidos, datos["proximos"], hoy, ir_a_favoritos)


def render(ir_a_favoritos=None) -> None:
    """«ir_a_favoritos(deporte)»: lo llama el botón «Ir a Favoritos» (app.py cambia de sección)."""
    import tema
    st.markdown(tema.cabecera_html("Calendario", "Los partidos de cada día en las ligas de fútbol más populares, la NBA y "
                                                 "los torneos ATP y WTA. Lo que sigues en Favoritos aparece con ★."),
                unsafe_allow_html=True)
    _contenido(ir_a_favoritos)
