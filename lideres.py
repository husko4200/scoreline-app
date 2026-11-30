"""Rachas › Líderes y rachas de la temporada: tablas de lo mejor de lo que va de temporada (datos de ESPN).

  · Jugadores NBA: los líderes de cada estadística (puntos, rebotes, asistencias, robos, tapones, triples, dobles-dobles,
    tiros libres, % de campo, minutos, eficiencia y puntos totales).
  · Equipos NBA: la racha actual de cada equipo (de la racha de victorias más larga a la de derrotas más larga), con su
    récord y su diferencia de puntos por partido.
  · Fútbol: goleadores y asistidores de cada liga principal.

Va dentro de un fragmento: cambiar de tabla o de categoría no vuelve a ejecutar el resto de la página.
"""
from __future__ import annotations

import re
from html import escape as _esc

import streamlit as st

from common import get_json

_NBA_LIDERES = "https://site.web.api.espn.com/apis/site/v3/sports/basketball/nba/leaders?limit=15"
_NBA_POSICIONES = "https://site.api.espn.com/apis/v2/sports/basketball/nba/standings"
_FUTBOL_STATS = "https://site.api.espn.com/apis/site/v2/sports/soccer/{liga}/statistics"

# categoría de ESPN → (nombre en la lista, qué mide la cifra)
NBA_CATS = {
    "pointsPerGame": ("Puntos", "puntos por partido"),
    "reboundsPerGame": ("Rebotes", "rebotes por partido"),
    "assistsPerGame": ("Asistencias", "asistencias por partido"),
    "stealsPerGame": ("Robos", "robos por partido"),
    "blocksPerGame": ("Tapones", "tapones por partido"),
    "3PointsMadePerGame": ("Triples", "triples por partido"),
    "doubleDouble": ("Dobles-dobles", "dobles-dobles en la temporada"),
    "FreeThrowPct": ("Tiros libres", "% de tiros libres"),
    "fieldGoalPercentage": ("% de campo", "% de tiros de campo"),
    "minutesPerGame": ("Minutos", "minutos por partido"),
    "PER": ("Eficiencia", "índice de eficiencia (PER)"),
    "points": ("Puntos totales", "puntos en la temporada"),
}
FUTBOL_LIGAS = {"eng.1": "Premier League", "esp.1": "LaLiga", "ita.1": "Serie A", "ger.1": "Bundesliga", "fra.1": "Ligue 1",
                "chi.1": "Liga Chilena", "arg.1": "Liga Argentina", "bra.1": "Brasileirão", "mex.1": "Liga MX",
                "uefa.champions": "Champions League", "conmebol.libertadores": "Copa Libertadores"}
FUTBOL_CATS = {"goalsLeaders": ("Goleadores", "goles"), "assistsLeaders": ("Asistidores", "asistencias")}
TABLAS = ["Jugadores NBA", "Equipos NBA", "Fútbol"]
FILAS = 10


def _f(v) -> float | None:
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def _logo(t: dict) -> str:
    logos = t.get("logos") or []
    return str((logos[0] or {}).get("href") or "") if logos else str(t.get("logo") or "")


# ================================================================ lectura (pura: se prueba)
def lideres_nba(js: dict, cat: str, n: int = FILAS) -> list[dict]:
    """Los n primeros de una categoría: [{nombre, equipo, img, valor}]."""
    for c in (js.get("leaders") or {}).get("categories") or []:
        if c.get("name") != cat:
            continue
        out = []
        for lid in (c.get("leaders") or [])[:n]:
            a, t = lid.get("athlete") or {}, lid.get("team") or {}
            if not a.get("displayName"):
                continue
            out.append({"nombre": a["displayName"], "equipo": t.get("displayName") or t.get("abbreviation") or "",
                        "img": (a.get("headshot") or {}).get("href")
                        or (f"https://a.espncdn.com/i/headshots/nba/players/full/{a['id']}.png" if a.get("id") else ""),
                        "valor": str(lid.get("displayValue") or "").replace(".", ",")})   # coma decimal, como el resto
        return out
    return []


def racha_num(txt: str) -> int:
    """«W5» → 5 (victorias seguidas), «L3» → −3 (derrotas), lo demás → 0."""
    m = re.fullmatch(r"\s*([WL])\s*(\d+)\s*", str(txt or ""))
    return 0 if not m else (int(m.group(2)) if m.group(1) == "W" else -int(m.group(2)))


def rachas_equipos(js: dict) -> list[dict]:
    """Los equipos NBA de la racha de victorias más larga a la de derrotas más larga:
    [{nombre, img, racha (con signo), gan, per, dif}]."""
    out = []
    for conf in js.get("children") or []:
        for e in (conf.get("standings") or {}).get("entries") or []:
            t = e.get("team") or {}
            stt = {s.get("name"): s for s in e.get("stats") or []}
            out.append({"nombre": t.get("displayName") or t.get("abbreviation") or "?", "img": _logo(t),
                        "racha": racha_num((stt.get("streak") or {}).get("displayValue")),
                        "gan": int(_f((stt.get("wins") or {}).get("value")) or 0),
                        "per": int(_f((stt.get("losses") or {}).get("value")) or 0),
                        "dif": _f((stt.get("differential") or {}).get("value"))})
    return sorted(out, key=lambda x: (-x["racha"], -(x["gan"] - x["per"])))


def goleadores(js: dict, cat: str, n: int = FILAS) -> list[dict]:
    """Goleadores o asistidores de una liga: [{nombre, equipo, img (escudo), valor, partidos}]."""
    for c in js.get("stats") or []:
        if c.get("name") != cat:
            continue
        out = []
        for lid in (c.get("leaders") or [])[:n]:
            a = lid.get("athlete") or {}
            t = a.get("team") or lid.get("team") or {}
            m = re.search(r"Matches:\s*(\d+)", str(lid.get("displayValue") or ""))
            v = _f(lid.get("value"))
            if not a.get("displayName") or v is None:
                continue
            out.append({"nombre": a["displayName"], "equipo": t.get("displayName") or t.get("name") or "",
                        "img": _logo(t), "valor": f"{v:g}", "partidos": int(m.group(1)) if m else None})
        return out
    return []


# ================================================================ descargas (caché de 30 min; lanzan si fallan)
@st.cache_data(ttl=1800, show_spinner=False)
def _js_nba_lideres() -> dict:
    return get_json(_NBA_LIDERES, timeout=12, retries=1)


@st.cache_data(ttl=1800, show_spinner=False)
def _js_nba_posiciones() -> dict:
    return get_json(_NBA_POSICIONES, timeout=12, retries=1)


@st.cache_data(ttl=1800, show_spinner=False)
def _js_futbol(liga: str) -> dict:
    return get_json(_FUTBOL_STATS.format(liga=liga), timeout=12, retries=1)


# ================================================================ dibujo
def _fila(i: int, img: str, nombre: str, sub: str, valor_html: str, redonda: bool) -> str:
    im = (f'<img class="{"es-foto" if redonda else ""}" src="{_esc(img, quote=True)}" alt="" loading="lazy">' if img
          else '<span class="lid-sin"></span>')
    return (f'<div class="lid-fila"><span class="lid-pos">{i}</span>{im}<span class="lid-nom"><b>{_esc(nombre)}</b>'
            f'<small>{_esc(sub)}</small></span>{valor_html}</div>')


def tabla_html(filas: list[dict], unidad: str, redonda: bool) -> str:
    cuerpo = "".join(_fila(i, f["img"], f["nombre"], f["equipo"] + (f' · {f["partidos"]} partidos' if f.get("partidos") else ""),
                           f'<span class="lid-val"><b>{_esc(f["valor"])}</b></span>', redonda)
                     for i, f in enumerate(filas, start=1))
    return f'<div class="lid-tabla"><div class="lid-cab"><span>{_esc(unidad.capitalize())}</span></div>{cuerpo}</div>'


def tabla_rachas_html(filas: list[dict]) -> str:
    cuerpo = []
    for i, f in enumerate(filas, start=1):
        r = f["racha"]
        txt = (f"{r} {'victoria' if r == 1 else 'victorias'}" if r > 0 else
               f"{-r} {'derrota' if r == -1 else 'derrotas'}" if r < 0 else "sin racha")
        dif = "" if f["dif"] is None else f'{"+" if f["dif"] >= 0 else ""}{f["dif"]:.1f}'.replace(".", ",")
        val = (f'<span class="lid-val"><em class="lid-racha {"gana" if r > 0 else "pierde" if r < 0 else ""}">{txt}</em>'
               f'<small>{dif} por partido</small></span>')
        cuerpo.append(_fila(i, f["img"], f["nombre"], f'{f["gan"]}-{f["per"]}', val, False))
    return ('<div class="lid-tabla"><div class="lid-cab"><span>Racha actual · diferencia de puntos</span></div>'
            + "".join(cuerpo) + "</div>")


def _restaurar(clave: str, respaldo: str, defecto: str) -> None:
    """Tocar la opción ya elegida la desmarca: aquí se vuelve a marcar."""
    if st.session_state.get(clave) is None:
        st.session_state[clave] = st.session_state.get(respaldo, defecto)
    st.session_state[respaldo] = st.session_state[clave]


def _control(tipo, etiqueta: str, opciones: list[str], clave: str, defecto: str, fmt=None) -> str:
    if st.session_state.get(clave) not in opciones:
        st.session_state[clave] = defecto
    st.session_state[f"_{clave}_ok"] = st.session_state[clave]
    tipo(etiqueta, opciones, key=clave, label_visibility="collapsed", format_func=fmt or str,
         on_change=_restaurar, args=(clave, f"_{clave}_ok", defecto))
    return st.session_state[clave]


@st.fragment
def render() -> None:
    st.markdown(CSS, unsafe_allow_html=True)
    st.markdown('<div class="lid-tit" role="heading" aria-level="2">Líderes y rachas de la temporada</div>'
                '<p class="lid-intro">Lo mejor de lo que va de temporada: quién lidera cada estadística y qué equipos '
                'llegan en racha.</p>', unsafe_allow_html=True)
    with st.container(key="lid_caja"):
        tabla = _control(st.segmented_control, "Tabla", TABLAS, "lid_tabla", TABLAS[0])
        try:
            if tabla == "Jugadores NBA":
                cat = _control(st.pills, "Estadística", list(NBA_CATS), "lid_cat_nba", "pointsPerGame",
                               lambda c: NBA_CATS[c][0])
                with st.spinner("Cargando los líderes de la NBA…"):
                    filas = lideres_nba(_js_nba_lideres(), cat)
                html = tabla_html(filas, NBA_CATS[cat][1], True) if filas else ""
            elif tabla == "Equipos NBA":
                with st.spinner("Cargando las rachas de los equipos…"):
                    filas = rachas_equipos(_js_nba_posiciones())   # los 30: arriba las rachas de victorias, abajo las de derrotas
                html = tabla_rachas_html(filas) if filas else ""
            else:
                liga = _control(st.pills, "Liga", list(FUTBOL_LIGAS), "lid_liga", "eng.1", FUTBOL_LIGAS.get)
                cat = _control(st.segmented_control, "Estadística", list(FUTBOL_CATS), "lid_cat_fut", "goalsLeaders",
                               lambda c: FUTBOL_CATS[c][0])
                with st.spinner("Cargando los goleadores…"):
                    filas = goleadores(_js_futbol(liga), cat)
                html = tabla_html(filas, FUTBOL_CATS[cat][1], False) if filas else ""
        except Exception:  # noqa: BLE001
            html = None
        if html is None:
            st.markdown('<p class="lid-nota">No pudimos leer los datos de ESPN ahora mismo. Inténtalo de nuevo en un '
                        'momento.</p>', unsafe_allow_html=True)
        elif not html:
            st.markdown('<p class="lid-nota">ESPN todavía no publica esta tabla para la temporada en curso.</p>',
                        unsafe_allow_html=True)
        else:
            st.markdown(html, unsafe_allow_html=True)


CSS = """<style>
html body .lid-tit { margin: 30px 0 0; font-family: 'Archivo', var(--sl-font); font-stretch: 112%; font-weight: 700;
  font-size: 1.2rem; letter-spacing: -.015em; color: var(--sl-text); }
html body .lid-intro { margin: 4px 0 10px !important; font-size: .9rem; color: var(--sl-muted); }
html body .stApp .st-key-lid_caja { gap: 12px !important; }
html body .stApp .st-key-lid_caja [data-testid="stMarkdownContainer"] { margin-bottom: 0 !important; }
html body .lid-tabla { border: 1px solid var(--sl-border); border-radius: 14px; overflow: hidden; background: var(--sl-surface); }
html body .lid-cab { display: flex; justify-content: flex-end; padding: 8px 16px; font-size: .72rem; font-weight: 600;
  color: var(--sl-muted); background: var(--sl-surface-2); }
html body .lid-fila { display: grid; grid-template-columns: 22px 34px minmax(0, 1fr) auto; align-items: center; gap: 12px;
  padding: 9px 16px; border-top: 1px solid var(--sl-border); }
html body .lid-fila > img { width: 32px; height: 32px; object-fit: contain; }
html body .lid-fila > img.es-foto { border-radius: 50%; object-fit: cover; object-position: 50% 15%; background: var(--sl-surface-2); }
html body .lid-sin { width: 32px; height: 32px; border-radius: 50%; background: var(--sl-surface-2); }
html body .lid-pos { text-align: center; font-size: .8rem; font-weight: 600; color: var(--sl-muted); font-variant-numeric: tabular-nums; }
html body .lid-fila:nth-child(2) .lid-pos { color: var(--sl-accent); }
html body .lid-nom { min-width: 0; display: flex; flex-direction: column; }
html body .lid-nom b { font-size: .92rem; font-weight: 600; color: var(--sl-text); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
html body .lid-nom small { font-size: .76rem; color: var(--sl-muted); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
html body .lid-val { display: flex; flex-direction: column; align-items: flex-end; text-align: right; font-variant-numeric: tabular-nums; }
html body .lid-val b { font-size: 1.08rem; font-weight: 700; color: var(--sl-text); }
html body .lid-val small { font-size: .72rem; color: var(--sl-muted); }
html body .lid-racha { font-style: normal; font-size: .84rem; font-weight: 600; padding: 2px 9px; border-radius: 999px;
  color: var(--sl-muted); background: var(--sl-surface-2); }
html body .lid-racha.gana { color: #15803D; background: rgba(22, 163, 74, .12); }
html body .lid-racha.pierde { color: #B91C1C; background: rgba(220, 38, 38, .10); }
@media (prefers-color-scheme: dark) { html:root body .lid-racha.gana { color: #4ADE80; } html:root body .lid-racha.pierde { color: #F87171; } }
html body .lid-nota { margin: 0 !important; padding: 18px; text-align: center; font-size: .88rem; color: var(--sl-muted);
  border: 1px solid var(--sl-border); border-radius: 14px; background: var(--sl-surface); }
@media (max-width: 640px) { html body .lid-fila { gap: 10px; padding: 9px 12px; } }
</style>"""
