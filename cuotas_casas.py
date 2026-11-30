"""Cuotas de varias casas de apuestas para un partido (The Odds API), en vivo y antes del partido.

Necesita ODDS_API_KEY (variable de entorno o st.secrets, la misma que usa nba_analisis.py). Sin clave, del_partido()
devuelve None y la app sigue mostrando solo las cuotas que trae ESPN (DraftKings).

Una llamada trae todos los partidos de una liga con el ganador (1X2), el total y, en la NBA, el hándicap, de varias casas
europeas (las que se usan en Chile: Betano, bet365, 1xBet, Betsson…). Se guarda 90 s en caché: abrir muchos partidos de la
misma liga no gasta más créditos (unos 2-3 por llamada). La API devuelve juntos los partidos por jugar y los en juego, así
que en vivo las cuotas son las actuales de cada casa.

Las funciones puras (elegir_evento, resumir, ofertas) se prueban sin red en test_cuotas_casas.py.
"""
from __future__ import annotations

import json
import os
import re
import unicodedata
import urllib.parse
import urllib.request
from datetime import datetime, timezone

import streamlit as st

_BASE = "https://api.the-odds-api.com/v4/sports"
# liga de ESPN (liga_slug del partido) → deporte de The Odds API
DEPORTES = {
    "eng.1": "soccer_epl", "esp.1": "soccer_spain_la_liga", "ger.1": "soccer_germany_bundesliga",
    "ita.1": "soccer_italy_serie_a", "fra.1": "soccer_france_ligue_one", "chi.1": "soccer_chile_campeonato",
    "arg.1": "soccer_argentina_primera_division", "bra.1": "soccer_brazil_campeonato",
    "uefa.champions": "soccer_uefa_champs_league", "uefa.europa": "soccer_uefa_europa_league",
    "usa.1": "soccer_usa_mls", "mex.1": "soccer_mexico_ligamx", "por.1": "soccer_portugal_primeira_liga",
    "ned.1": "soccer_netherlands_eredivisie", "nba": "basketball_nba",
}
MAX_CASAS = 5
_RUIDO = {"fc", "cf", "sc", "ac", "afc", "club", "de", "del", "la", "el", "cd", "ca", "cs", "sd", "ud", "the", "and"}


def clave() -> str:
    k = os.environ.get("ODDS_API_KEY", "")
    if not k:
        try:
            k = str(st.secrets.get("ODDS_API_KEY", ""))
        except Exception:  # noqa: BLE001
            k = ""
    return k.strip()


def _tokens(nombre: str) -> set[str]:
    t = unicodedata.normalize("NFD", str(nombre or "")).encode("ascii", "ignore").decode().lower()
    return {w for w in re.findall(r"[a-z0-9]+", t) if w not in _RUIDO and len(w) > 1}


def mismo_equipo(a: str, b: str) -> bool:
    """«U. de Chile» ≈ «Universidad de Chile», «Man City» ≈ «Manchester City», «LA Clippers» ≈ «Los Angeles Clippers»."""
    ta, tb = _tokens(a), _tokens(b)
    if not ta or not tb:
        return False
    if ta <= tb or tb <= ta:
        return True
    # abreviaturas: «man» de manchester, «nott» de nottingham… (CADA palabra del nombre corto empieza una del largo).
    # No basta con compartir una palabra: «Universidad Católica» ≠ «Universidad de Chile», «Manchester City» ≠ «… United».
    cortas, largas = (ta, tb) if len(" ".join(ta)) <= len(" ".join(tb)) else (tb, ta)
    return all(any(l.startswith(c) for l in largas) for c in cortas)


def elegir_evento(eventos: list[dict], local: str, visita: str, fecha_iso: str = "") -> dict | None:
    """El evento de la API que corresponde al partido (los dos equipos, en cualquier orden, y fecha cercana)."""
    try:
        fecha = datetime.fromisoformat(str(fecha_iso).replace("Z", "+00:00")) if fecha_iso else None
    except ValueError:
        fecha = None
    for ev in eventos or []:
        h, a = ev.get("home_team", ""), ev.get("away_team", "")
        if not ((mismo_equipo(local, h) and mismo_equipo(visita, a)) or (mismo_equipo(local, a) and mismo_equipo(visita, h))):
            continue
        if fecha and ev.get("commence_time"):
            try:
                inicio = datetime.fromisoformat(ev["commence_time"].replace("Z", "+00:00"))
                if abs((inicio - fecha).total_seconds()) > 30 * 3600:
                    continue
            except ValueError:
                pass
        return ev
    return None


def resumir(ev: dict, local: str) -> dict:
    """{"casas": [{"casa", "1", "X", "2", "tot": {línea: {"over", "under"}}, "spread": {"1"|"2": (puntos, cuota)}}],
    "vivo": bool, "actualizado": iso}. «1» es siempre NUESTRO local (aunque la API los tenga al revés)."""
    al_reves = not mismo_equipo(local, ev.get("home_team", "")) and mismo_equipo(local, ev.get("away_team", ""))
    lado = {ev.get("home_team"): "2" if al_reves else "1", ev.get("away_team"): "1" if al_reves else "2", "Draw": "X"}
    casas, ultima = [], ""
    for b in ev.get("bookmakers") or []:
        c = {"casa": b.get("title") or b.get("key") or "Casa", "tot": {}, "spread": {}}
        for mk in b.get("markets") or []:
            for o in mk.get("outcomes") or []:
                precio = o.get("price")
                if not isinstance(precio, (int, float)) or precio <= 1:
                    continue
                if mk.get("key") == "h2h" and o.get("name") in lado:
                    c[lado[o["name"]]] = float(precio)
                elif mk.get("key") == "totals" and o.get("point") is not None and o.get("name") in ("Over", "Under"):
                    c["tot"].setdefault(float(o["point"]), {})["over" if o["name"] == "Over" else "under"] = float(precio)
                elif mk.get("key") == "spreads" and o.get("name") in lado and o.get("point") is not None:
                    c["spread"][lado[o["name"]]] = (float(o["point"]), float(precio))
        if any(k in c for k in ("1", "2")) or c["tot"] or c["spread"]:
            casas.append(c)
        ultima = max(ultima, str(b.get("last_update") or ""))
    vivo = False
    try:
        vivo = datetime.fromisoformat(str(ev.get("commence_time")).replace("Z", "+00:00")) <= datetime.now(timezone.utc)
    except ValueError:
        pass
    return {"casas": casas, "vivo": vivo, "actualizado": ultima}


def ofertas(casas: list[dict], mercado: str, linea: float | None = None, n: int = MAX_CASAS) -> list[tuple[str, float]]:
    """[(casa, cuota)] de la mejor a la peor para «1» / «X» / «2», «over» / «under» (con su línea) o «spread1» / «spread2»
    (con los puntos del pick)."""
    out = []
    for c in casas or []:
        if mercado in ("1", "X", "2"):
            v = c.get(mercado)
        elif mercado in ("over", "under"):
            v = (c.get("tot") or {}).get(float(linea), {}).get(mercado) if linea is not None else None
        else:
            pts, v = (c.get("spread") or {}).get(mercado[-1], (None, None))
            v = v if linea is not None and pts is not None and abs(pts - linea) < 1e-9 else None
        if v:
            out.append((c["casa"], float(v)))
    out.sort(key=lambda x: -x[1])
    return out[:n]


@st.cache_data(ttl=90, show_spinner=False)
def _liga(deporte: str, k: str) -> list[dict]:
    mercados = "h2h,totals,spreads" if deporte.startswith("basketball") else "h2h,totals"
    url = f"{_BASE}/{deporte}/odds?" + urllib.parse.urlencode(
        {"apiKey": k, "regions": "eu", "markets": mercados, "oddsFormat": "decimal"})
    try:
        with urllib.request.urlopen(url, timeout=10) as r:
            datos = json.loads(r.read().decode("utf-8"))
        return datos if isinstance(datos, list) else []
    except Exception:  # noqa: BLE001
        return []


def del_partido(m: dict) -> dict | None:
    """Cuotas de las casas para el partido `m` (formato de inicio._extraer_partidos), o None (sin clave, liga no
    cubierta o partido no encontrado)."""
    k = clave()
    if not k:
        return None
    slug = str(m.get("liga_slug") or "").lower()
    if "NBA" in str(m.get("deporte") or ""):
        slug = "nba"
    deporte = DEPORTES.get(slug)
    if not deporte:
        return None
    ev = elegir_evento(_liga(deporte, k), m["home"]["nombre"], m["away"]["nombre"], m.get("fecha") or "")
    return resumir(ev, m["home"]["nombre"]) if ev else None
