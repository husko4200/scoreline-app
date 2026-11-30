"""Rachas activas: el botón «🔥 Rachas» de la barra superior analiza solo el deporte elegido y muestra las más llamativas.

  · NBA     → jugadores: N partidos seguidos con 30+ puntos, 10+ rebotes, 8+ asistencias, 4+ triples o doble-doble.
              Se revisan los líderes de la liga (ESPN) y su registro partido a partido de la temporada.
  · Fútbol  → equipos: victorias seguidas, invicto, vallas invictas, goles, +2,5, ambos anotan, rachas negativas.
              Se leen los resultados de ESPN de las ligas principales y sus copas/torneos internacionales (últimos 120 días).
  · Tenis   → jugadores: victorias seguidas, victorias sin ceder sets y derrotas seguidas (ATP y WTA).

Solo cuentan rachas ACTIVAS (que llegan hasta el último partido). Cada racha recibe un puntaje de «qué tan llamativa es»
(largo × exigencia de la marca) y se muestran las mejores, con una frase de análisis y el detalle partido a partido.
"""
from __future__ import annotations

import datetime as _dt
from concurrent.futures import ThreadPoolExecutor
from html import escape as _esc

import streamlit as st


# ================================================================ lógica pura
def racha_actual(oks: list[bool]) -> int:
    """Cuántos True seguidos hay al final de la lista (orden: del más antiguo al más reciente)."""
    n = 0
    for ok in reversed(oks):
        if not ok:
            break
        n += 1
    return n


def racha_maxima(oks: list[bool]) -> int:
    mejor = n = 0
    for ok in oks:
        n = n + 1 if ok else 0
        mejor = max(mejor, n)
    return mejor


def _fmt(v: float) -> str:
    return f"{v:.0f}" if float(v).is_integer() else f"{v:.1f}".replace(".", ",")


# ---------------------------------------------------------------- NBA
NBA_MARCAS = {   # estadística: (umbrales de menor a mayor, nombre, referencia «normal» de un titular)
    "PTS": ([20, 25, 30, 35, 40], "puntos", 20.0),
    "REB": ([8, 10, 12, 15], "rebotes", 8.0),
    "AST": ([6, 8, 10, 12], "asistencias", 6.0),
    "3PM": ([3, 4, 5, 6], "triples", 3.0),
}
NBA_MIN = 3


def rachas_jugador_nba(jug: dict, juegos: list[dict]) -> list[dict]:
    """Rachas activas de un jugador. `juegos` del más antiguo al más reciente, con PTS/REB/AST/3PM/MIN/rival/fecha."""
    juegos = [g for g in juegos if (g.get("MIN") or 0) > 0]
    if len(juegos) < NBA_MIN:
        return []
    out = []
    for col, (umbrales, nombre, ref) in NBA_MARCAS.items():
        vals = [float(g.get(col) or 0) for g in juegos]
        mejor = None
        for u in umbrales:
            oks = [v >= u for v in vals]
            largo = racha_actual(oks)
            minimo = NBA_MIN + (1 if u == umbrales[0] else 0)   # la marca más baja exige una racha más larga
            if largo < minimo:
                continue
            puntaje = largo * (u / ref) ** 1.6
            if mejor is None or puntaje > mejor[0]:
                mejor = (puntaje, u, largo, oks)
        if mejor:
            puntaje, u, largo, oks = mejor
            tramo = vals[-largo:]
            out.append(_racha_nba(jug, juegos, col, f"{u}+ {nombre}", u, largo, oks, vals, puntaje,
                                  f"{jug['nombre']} lleva {largo} partidos seguidos con {u} o más {nombre}; "
                                  f"en ese tramo promedia {_fmt(round(sum(tramo) / largo, 1))}."))
    dd = [sum(float(g.get(c) or 0) >= 10 for c in ("PTS", "REB", "AST")) >= 2 for g in juegos]
    largo = racha_actual(dd)
    if largo >= NBA_MIN + 1:
        vals = [float(g.get("PTS") or 0) for g in juegos]
        out.append(_racha_nba(jug, juegos, "DD", "doble-doble", None, largo, dd, vals, largo * 1.5,
                              f"{jug['nombre']} encadena {largo} dobles-dobles seguidos."))
    return out


def _racha_nba(jug, juegos, col, titulo, umbral, largo, oks, vals, puntaje, texto):
    record = largo >= racha_maxima(oks)
    if record and len(juegos) > largo:
        texto += " Es su mejor racha de la temporada."
    serie = []
    n = len(juegos)
    for i, (g, ok, v) in enumerate(list(zip(juegos, oks, vals))[-12:], start=max(0, n - 12)):
        serie.append({"valor": v, "ok": ok, "en_racha": i >= n - largo,
                      "tip": f"{g.get('fecha', '')} · {g.get('sede', '') == 'Visita' and '@' or 'vs'} {g.get('rival', '')}: "
                             f"{_fmt(v)} {col if col != 'DD' else 'pts'}"})
    return {"deporte": "NBA", "tipo": "positiva", "cat": col, "sujeto": jug["nombre"], "sub": jug.get("equipo", ""),
            "img": jug.get("foto", ""), "largo": largo, "titulo": titulo, "unidad": "partidos seguidos",
            "umbral": umbral, "texto": texto, "serie": serie, "record": record, "puntaje": puntaje, "vista": "barras"}


# ---------------------------------------------------------------- fútbol
FUTBOL_TIPOS = [   # clave, unidad, condición(gf, gc), mínimo, peso, categoría
    ("G", "victorias seguidas", lambda f, c: f > c, 3, 1.35, "racha"),
    ("INV", "partidos sin perder", lambda f, c: f >= c, 6, 0.75, "racha"),
    ("VALLA", "vallas invictas seguidas", lambda f, c: c == 0, 3, 1.15, "racha"),
    ("GOL", "partidos seguidos marcando", lambda f, c: f >= 1, 8, 0.45, "racha"),
    ("OVER", "partidos seguidos con +2,5 goles", lambda f, c: f + c >= 3, 4, 0.75, "goles"),
    ("BTTS", "partidos seguidos con gol de ambos", lambda f, c: f > 0 and c > 0, 4, 0.75, "goles"),
    ("UNDER", "partidos seguidos con −2,5 goles", lambda f, c: f + c <= 2, 5, 0.6, "goles"),
    ("P", "derrotas seguidas", lambda f, c: f < c, 3, 1.15, "caida"),
    ("SING", "partidos sin ganar", lambda f, c: f <= c, 5, 0.7, "caida"),
    ("SECO", "partidos seguidos sin marcar", lambda f, c: f == 0, 3, 1.0, "caida"),
]
_CONTIENE = {"INV": "G", "SING": "P"}   # «sin perder» solo se muestra si es más larga que «victorias» (y lo mismo al revés)


def rachas_equipo(eq: dict, partidos: list[dict]) -> list[dict]:
    """Rachas activas de un equipo. `partidos` del más antiguo al más reciente con gf, gc, rival, fecha, comp."""
    if len(partidos) < 3:
        return []
    largos, out = {}, []
    for clave, unidad, cond, minimo, peso, cat in FUTBOL_TIPOS:
        oks = [cond(p["gf"], p["gc"]) for p in partidos]
        largo = racha_actual(oks)
        largos[clave] = largo
        if largo < minimo or largo <= largos.get(_CONTIENE.get(clave, ""), -1):
            continue
        out.append({"clave": clave, "unidad": unidad, "largo": largo, "oks": oks, "peso": peso, "cat": cat})
    res = []
    for r in sorted(out, key=lambda r: -r["largo"] * r["peso"])[:2]:   # máximo dos por equipo: la ficha no se repite
        serie = []
        n = len(partidos)
        for i, p in list(enumerate(partidos))[-10:]:
            letra = "G" if p["gf"] > p["gc"] else ("E" if p["gf"] == p["gc"] else "P")
            serie.append({"letra": letra, "ok": r["oks"][i], "en_racha": i >= n - r["largo"],
                          "tip": f"{p['fecha']} · {_fmt(p['gf'])}-{_fmt(p['gc'])} {'vs' if p.get('local') else '@'} "
                                 f"{p['rival']} ({p.get('comp', '')})"})
        ult = partidos[-1]
        texto = (f"{eq['nombre']} suma {r['largo']} {r['unidad']}. Último partido: {_fmt(ult['gf'])}-{_fmt(ult['gc'])} "
                 f"{'ante' if ult.get('local') else 'en casa de'} {ult['rival']}.")
        record = r["largo"] >= racha_maxima(r["oks"]) and len(partidos) > r["largo"]
        if record:
            texto += " Es su racha más larga de los últimos meses."
        res.append({"deporte": "Fútbol", "tipo": "negativa" if r["cat"] == "caida" else "positiva", "cat": r["cat"],
                    "sujeto": eq["nombre"], "sub": eq.get("liga", ""), "img": eq.get("logo", ""), "largo": r["largo"],
                    "titulo": r["unidad"].replace(" seguidas", "").replace(" seguidos", ""), "unidad": r["unidad"],
                    "texto": texto, "serie": serie, "record": record, "puntaje": r["largo"] * r["peso"], "vista": "fichas"})
    return res


# ---------------------------------------------------------------- tenis
def rachas_tenista(nombre: str, partidos: list[dict], rank=None) -> list[dict]:
    """Rachas activas de un tenista. `partidos` del más antiguo al más reciente con gana, rival, torneo, ronda, sets."""
    if len(partidos) < 4:
        return []
    tipos = [
        ("W", "victorias seguidas", [p["gana"] for p in partidos], 4, 1.0, "racha"),
        ("W0", "victorias seguidas sin ceder un set",
         [p["gana"] and all(a > b for a, b in p.get("sets") or []) for p in partidos], 4, 1.25, "racha"),
        ("L", "derrotas seguidas", [not p["gana"] for p in partidos], 4, 0.8, "caida"),
    ]
    bonus = 1 + max(0, 100 - (rank or 100)) / 120   # el n.° 1 pesa más que el n.° 90
    out = []
    largo_w = racha_actual(tipos[0][2])
    for clave, unidad, oks, minimo, peso, cat in tipos:
        largo = racha_actual(oks)
        if largo < minimo or (clave == "W" and racha_actual(tipos[1][2]) >= largo):
            continue
        if clave == "W0" and largo < largo_w and largo < 6:
            continue   # si ya hay una racha de victorias más larga, la «sin ceder sets» solo vale si es notable
        n = len(partidos)
        serie = [{"letra": "G" if p["gana"] else "P", "ok": oks[i], "en_racha": i >= n - largo,
                  "tip": f"{p['fecha']} · {'venció a' if p['gana'] else 'perdió con'} {p['rival']} · {p['torneo']} ({p['ronda']})"}
                 for i, p in list(enumerate(partidos))[-10:]]
        ult = partidos[-1]
        texto = (f"{nombre} {'ganó' if cat == 'racha' else 'perdió'} sus últimos {largo} partidos"
                 f"{' sin ceder un set' if clave == 'W0' else ''}. Último: "
                 f"{'venció a' if ult['gana'] else 'cayó ante'} {ult['rival']} en {ult['torneo']} ({ult['ronda']}).")
        record = largo >= racha_maxima(oks) and len(partidos) > largo
        if record and cat == "racha":
            texto += " Es su mejor racha del período analizado."
        out.append({"deporte": "Tenis", "tipo": "negativa" if cat == "caida" else "positiva", "cat": cat,
                    "sujeto": nombre, "sub": f"#{int(rank)} del ranking" if rank else "", "img": "", "largo": largo,
                    "titulo": unidad.replace(" seguidas", ""), "unidad": unidad, "texto": texto, "serie": serie,
                    "record": record, "puntaje": largo * peso * bonus, "vista": "fichas"})
    return out


def mejores(rachas: list[dict], n: int = 12, por_sujeto: int = 2) -> list[dict]:
    """Las `n` más llamativas, con a lo más `por_sujeto` de un mismo jugador/equipo (variedad)."""
    cuenta, out = {}, []
    for r in sorted(rachas, key=lambda r: (-r["puntaje"], -r["largo"], r["sujeto"])):
        if cuenta.get(r["sujeto"], 0) >= por_sujeto:
            continue
        cuenta[r["sujeto"]] = cuenta.get(r["sujeto"], 0) + 1
        out.append(r)
        if len(out) >= n:
            break
    return out


# ================================================================ datos (caché compartida: 30 min)
_NBA_LIDERES = "https://site.web.api.espn.com/apis/site/v3/sports/basketball/nba/leaders?limit=25"
_CATS_NBA = ("pointsPerGame", "reboundsPerGame", "assistsPerGame", "3PointsMadePerGame")
# Si ESPN no entrega los líderes (pasa a veces con el servidor recién encendido), se revisan estas estrellas
_NBA_RESPALDO = [("1966", "LeBron James", "LAL"), ("3112335", "Nikola Jokic", "DEN"), ("4278073", "Shai Gilgeous-Alexander", "OKC"),
                 ("3945274", "Luka Doncic", "LAL"), ("4065648", "Jayson Tatum", "BOS"), ("3975", "Stephen Curry", "GS"),
                 ("3032977", "Giannis Antetokounmpo", "MIL"), ("5104157", "Victor Wembanyama", "SA"),
                 ("3136195", "Karl-Anthony Towns", "NY"), ("4222252", "Isaiah Hartenstein", "OKC")]


@st.cache_data(ttl=1800, show_spinner=False)
def rachas_nba() -> list[dict]:
    import nba
    import nba_h2h_jugadores as h
    from common import get_json
    try:
        js = get_json(_NBA_LIDERES, timeout=12)
    except Exception:  # noqa: BLE001
        js = {}
    jugadores = {}
    for cat in (js.get("leaders") or {}).get("categories") or []:
        if cat.get("name") not in _CATS_NBA:
            continue
        for l in cat.get("leaders") or []:
            a = l.get("athlete") or {}
            if a.get("id") and a["id"] not in jugadores:
                jugadores[a["id"]] = {"id": a["id"], "nombre": a.get("displayName") or "?",
                                      "equipo": (l.get("team") or {}).get("abbreviation") or "",
                                      "foto": (a.get("headshot") or {}).get("href")
                                      or f"https://a.espncdn.com/i/headshots/nba/players/full/{a['id']}.png"}
    if not jugadores:
        jugadores = {pid: {"id": pid, "nombre": nom, "equipo": eq,
                           "foto": f"https://a.espncdn.com/i/headshots/nba/players/full/{pid}.png"}
                     for pid, nom, eq in _NBA_RESPALDO}
    temporada = nba.temporada_actual()
    with ThreadPoolExecutor(max_workers=8) as pool:
        logs = list(pool.map(lambda j: h._partidos(j["id"], temporada), jugadores.values()))
    out = []
    for jug, juegos in zip(jugadores.values(), logs):
        try:   # un jugador con datos raros no tumba el análisis de los demás
            juegos = sorted((g for g in juegos or [] if g.get("fecha")), key=lambda g: g["fecha"])
            out += rachas_jugador_nba(jug, juegos)
        except Exception:  # noqa: BLE001
            continue
    if not any(logs):
        raise RuntimeError("ESPN no entregó partidos de la NBA")   # no se guarda en caché un vacío por falla
    return out


FUTBOL_LIGAS = {"eng.1": "Premier League", "esp.1": "LaLiga", "ger.1": "Bundesliga", "ita.1": "Serie A",
                "fra.1": "Ligue 1", "chi.1": "Liga Chilena", "arg.1": "Liga Argentina", "bra.1": "Brasileirão"}


@st.cache_data(ttl=1800, show_spinner=False)
def rachas_futbol() -> list[dict]:
    import football_recientes as fr
    hoy = _dt.date.today()
    desde = hoy - _dt.timedelta(days=120)
    slugs = list(dict.fromkeys(s for liga in FUTBOL_LIGAS for s in fr.competiciones(liga) if s != "club.friendly"))
    tareas = [(s, mes) for s in slugs for mes in fr.meses(desde, hoy)]   # ESPN se consulta por mes
    with ThreadPoolExecutor(max_workers=12) as pool:
        listas = list(pool.map(lambda t: (t[0], fr._eventos(*t)), tareas))
    equipos, partidos, vistos = {}, {}, set()
    for slug, eventos in listas:
        for e in eventos:
            if slug in FUTBOL_LIGAS:   # la liga local define a qué liga pertenece cada equipo
                for t in (e["local"], e["visita"]):
                    equipos.setdefault(t["id"], {"id": t["id"], "nombre": t["nombre"], "liga": FUTBOL_LIGAS[slug],
                                                 "logo": f"https://a.espncdn.com/i/teamlogos/soccer/500/{t['id']}.png"})
            if e["id"] in vistos or str(e.get("fecha") or "")[:10] < desde.isoformat():
                continue
            vistos.add(e["id"])
            fecha = str(e.get("fecha") or "")[:10]
            for yo, rival, gf, gc, local in ((e["local"], e["visita"], e["gl"], e["gv"], True),
                                             (e["visita"], e["local"], e["gv"], e["gl"], False)):
                partidos.setdefault(yo["id"], []).append({"fecha": fecha, "gf": gf, "gc": gc, "rival": rival["nombre"],
                                                          "local": local, "comp": _nombre_comp(slug)})
    limite = (hoy - _dt.timedelta(days=30)).isoformat()
    out = []
    for tid, eq in equipos.items():
        ps = sorted(partidos.get(tid, []), key=lambda p: p["fecha"])
        if len(ps) >= 5 and ps[-1]["fecha"] >= limite:   # equipos con actividad reciente
            out += rachas_equipo(eq, ps)
    if not vistos:
        raise RuntimeError("ESPN no entregó resultados de fútbol")
    return out


def _nombre_comp(slug: str) -> str:
    if slug in FUTBOL_LIGAS:
        return FUTBOL_LIGAS[slug]
    return {"uefa.champions": "Champions", "uefa.europa": "Europa League", "uefa.europa.conf": "Conference",
            "conmebol.libertadores": "Libertadores", "conmebol.sudamericana": "Sudamericana"}.get(slug, "Copa")


@st.cache_data(ttl=1800, show_spinner=False)
def rachas_tenis(tour: str) -> list[dict]:
    import tennis_lineas as tl
    rows = tl._partidos(tour, _dt.date.today().year)
    if rows is None or rows.empty:
        return []
    ultima = rows["Date"].max()
    rows = rows[rows["Date"] >= ultima - _dt.timedelta(days=365)]
    out = []
    for nombre, g in rows.groupby("Jugador"):
        g = g.sort_values("Date")
        if (ultima - g["Date"].iloc[-1]).days > 45 or len(g) < 4:   # solo jugadores en actividad
            continue
        rank = g["Rank"].iloc[-1]
        rank = None if rank != rank or rank is None else float(rank)   # NaN → None
        if rank is not None and rank > 150:
            continue
        ps = [{"fecha": f"{r.Date:%d/%m}", "gana": bool(r.Gana), "rival": str(r.Rival), "torneo": str(r.Torneo),
               "ronda": str(r.Ronda), "sets": list(r.Sets) if isinstance(r.Sets, (list, tuple)) else []}
              for r in g.tail(40).itertuples()]
        out += rachas_tenista(str(nombre), ps, rank)
    return out


# ================================================================ vista
_ICONO = {"positiva": "🔥", "negativa": "🧊"}


def _avatar(r: dict) -> str:
    ini = "".join(p[0] for p in r["sujeto"].replace(".", " ").split()[:2]).upper()
    if r.get("img"):
        cls = "is-escudo" if r["deporte"] == "Fútbol" else "is-foto"
        return (f'<span class="rch-av {cls}"><img src="{_esc(r["img"], quote=True)}" alt="" loading="lazy" '
                f'onerror="this.remove()"><b>{_esc(ini)}</b></span>')
    return f'<span class="rch-av"><b>{_esc(ini)}</b></span>'


def _detalle(r: dict) -> str:
    if r["vista"] == "barras":
        vals = [s["valor"] for s in r["serie"]] or [1]
        tope = max(vals + [float(r.get("umbral") or 0) * 1.15, 1])
        linea = (f'<i class="rch-ln" style="bottom:{100 * float(r["umbral"]) / tope:.0f}%"></i>' if r.get("umbral") else "")
        barras = "".join(
            f'<span class="rch-b{" is-on" if s["en_racha"] else ""}" title="{_esc(s["tip"], quote=True)}">'
            f'<em>{_fmt(s["valor"])}</em><i style="height:{max(6, 100 * s["valor"] / tope):.0f}%"></i></span>'
            for s in r["serie"])
        return f'<div class="rch-barras">{linea}{barras}</div>'
    fichas = "".join(
        f'<span class="rch-f l-{s["letra"]}{" is-on" if s["en_racha"] else ""}" title="{_esc(s["tip"], quote=True)}">'
        f'{s["letra"]}</span>' for s in r["serie"])
    return f'<div class="rch-fichas">{fichas}<small>más reciente →</small></div>'


def tarjeta_html(r: dict) -> str:
    record = ""
    if r.get("record"):   # la racha más larga del período: «mejor» si es buena, «peor» si es mala
        record = ('<span class="rch-rec is-mala">Peor racha</span>' if r["tipo"] == "negativa"
                  else '<span class="rch-rec">★ Mejor racha</span>')
    if r["deporte"] == "NBA":   # «30+ puntos  partidos seguidos»
        titulo = f'<div class="rch-tit">{_esc(r["titulo"])}<span>partidos seguidos</span>{record}</div>'
    else:                       # «Victorias seguidas»
        titulo = f'<div class="rch-tit">{_esc(r["unidad"][:1].upper() + r["unidad"][1:])}{record}</div>'
    return (
        f'<article class="rch-card is-{r["tipo"]}">'
        f'<div class="rch-hd">{_avatar(r)}<div class="rch-id"><b>{_esc(r["sujeto"])}</b><span>{_esc(r["sub"])}</span></div>'
        f'<div class="rch-num"><strong>{r["largo"]}</strong><span>{_ICONO[r["tipo"]]}</span></div></div>'
        f'{titulo}{_detalle(r)}<div class="rch-txt">{_esc(r["texto"])}</div></article>'
    )


_FILTROS = {
    "NBA": {"Todas": None, "Puntos": "PTS", "Rebotes": "REB", "Asistencias": "AST", "Triples": "3PM", "Doble-doble": "DD"},
    "Fútbol": {"En racha": "racha", "Goles": "goles", "En caída": "caida"},
    "Tenis": {"En racha": "racha", "En caída": "caida"},
}


def deporte_corto(deporte: str) -> str:
    """«🏀 NBA» / «⚽ Fútbol» / «Tenis»… → «NBA» / «Fútbol» / «Tenis»."""
    d = str(deporte or "")
    return "Fútbol" if "tbol" in d else ("Tenis" if "enis" in d else "NBA")


@st.dialog("Rachas activas", width="large")
def abrir(deporte: str) -> None:
    panel(deporte, "rch")


def panel(deporte: str, prefijo: str = "rch") -> None:
    """Rachas activas del deporte (las mismas del botón «🔥 Rachas»); `prefijo` separa las claves de los controles
    cuando el panel aparece en más de un lugar (diálogo y pestaña de Destacadas)."""
    st.markdown(CSS, unsafe_allow_html=True)
    dep = deporte_corto(deporte)
    fuente = {"NBA": "Líderes de la NBA · registro partido a partido de la temporada",
              "Fútbol": "Ligas principales y sus copas · últimos 120 días",
              "Tenis": "Circuito ATP/WTA · último año"}[dep]
    st.markdown(f'<div class="rch-head"><span class="rch-pill">{_esc(dep)}</span><div class="rch-intro">'
                '<b>Rachas que siguen vivas:</b> quién lleva varios partidos seguidos cumpliendo algo (ganar, 30+ puntos, '
                'valla invicta, +2,5 goles…). Se calculan solo con partidos <b>ya jugados</b>: un partido de hoy cuenta '
                f'cuando termina. Sirven para ver quién llega en forma, no son un pronóstico. <small>{_esc(fuente)}</small>'
                '</div></div>', unsafe_allow_html=True)
    tour = None
    if dep == "Tenis":
        c1, c2 = st.columns([1, 3])
        tour = c1.segmented_control("Circuito", ["ATP", "WTA"], default="ATP", key=f"{prefijo}_tour",
                                    label_visibility="collapsed")
    else:
        c2 = st.container()
    opciones = list(_FILTROS[dep])
    filtro = c2.segmented_control("Filtro", opciones, default=opciones[0], key=f"{prefijo}_f_{dep}",
                                  label_visibility="collapsed") or opciones[0]
    calcular = (rachas_nba if dep == "NBA" else rachas_futbol if dep == "Fútbol"
                else (lambda: rachas_tenis(tour or "ATP")))
    todas = None
    with st.spinner("Analizando rachas…"):
        for _ in range(2):   # un reintento automático: la primera consulta con el servidor recién encendido a veces falla
            try:
                todas = calcular()
                break
            except Exception:  # noqa: BLE001
                continue
    if todas is None:
        st.warning("No pudimos leer los datos ahora mismo.")
        st.button("Reintentar", key=f"{prefijo}_reintentar")   # al pulsarlo el panel se vuelve a calcular
        return
    clave = _FILTROS[dep][filtro]
    lista = [r for r in todas if clave is None or r["cat"] == clave]
    lista = mejores(lista, 12, 1)   # una tarjeta por jugador/equipo; sus otras rachas aparecen al filtrar
    if dep == "Tenis":   # fotos de Wikipedia solo para los que se muestran (copias: la caché no se modifica)
        lista = [dict(r, img=url) for r, url in zip(lista, _fotos_tenis([r["sujeto"] for r in lista]))]
    if not lista:
        st.info("No hay rachas destacadas de este tipo ahora mismo.")
        return
    st.markdown('<div class="rch-grid">' + "".join(tarjeta_html(r) for r in lista) + "</div>", unsafe_allow_html=True)
    st.markdown('<div class="rch-pie">Las rachas describen lo que ya pasó; no garantizan el próximo resultado. +18</div>',
                unsafe_allow_html=True)


SECCION_DEPORTES = {"Fútbol": "⚽ Fútbol", "NBA": "🏀 NBA", "Tenis": "🎾 Tenis"}


def pagina() -> None:
    """Sección «Rachas» del menú (reemplaza al Analizador): Fútbol, con el botón «Analizar» que busca la mejor racha de
    una liga y la compara con la cuota de la casa, y las rachas activas de Fútbol, NBA y Tenis."""
    import analizar_futbol as af
    st.markdown(CSS + af.CSS, unsafe_allow_html=True)
    st.markdown('<h1 class="rch-h1">Rachas</h1><p class="rch-sub">Quién llega en racha y si la cuota de la casa la paga bien.</p>',
                unsafe_allow_html=True)
    if st.session_state.get("rch_pag_dep") not in SECCION_DEPORTES:
        st.session_state["rch_pag_dep"] = "Fútbol"
    dep = st.segmented_control("Deporte", list(SECCION_DEPORTES), format_func=SECCION_DEPORTES.get, key="rch_pag_dep",
                               label_visibility="collapsed") or "Fútbol"
    abrir = st.session_state.pop("rch_abrir_analizador", None) == dep   # pedido desde las tarjetas de Inicio
    if dep == "Fútbol":
        st.markdown('<div class="af-hero"><div class="af-hero-ico">🔍</div><div><b>Analizador de rachas</b><span>Busca el equipo '
                    'con la mejor racha de lo que elijas (ganar, perder, tarjetas, córners, tiros, fueras de juego, faltas, '
                    'atajadas, saques de puerta) y mira la cuota de la casa para su próximo partido y si es rentable.'
                    '</span></div></div>', unsafe_allow_html=True)
        if st.button("🔍 Analizar", type="primary", use_container_width=True, key="af_abrir") or abrir:
            af.dialogo()
        busqueda = st.session_state.get("af_busqueda")
        if busqueda:
            af.resultados(busqueda)
        st.markdown('<div class="af-sub">Rachas activas · ligas principales y sus copas</div>', unsafe_allow_html=True)
    elif dep == "NBA":
        if st.session_state.get("rch_nba_analizar"):
            _analizador_nba()
            return
        import analizar_nba as anba
        st.markdown('<div class="af-hero"><div class="af-hero-ico">🔍</div><div><b>Analizador de rachas</b><span>Busca el '
                    'equipo o el jugador con la mejor racha de la línea que elijas (ganar, hándicap, más o menos puntos, '
                    '1.ª mitad, triples; puntos, rebotes, asistencias o P+R+A de jugadores) y mira la cuota de la casa para su '
                    'próximo partido y si es rentable.</span></div></div>', unsafe_allow_html=True)
        if st.button("🔍 Analizar rachas", type="primary", use_container_width=True, key="anba_abrir") or abrir:
            anba.dialogo()
        if st.session_state.get("anba_busqueda"):
            anba.resultados(st.session_state["anba_busqueda"])
        st.markdown('<div class="af-hero"><div class="af-hero-ico">🏀</div><div><b>Analizador de partidos</b><span>Los partidos '
                    'de hoy y mañana con su pronóstico, las líneas recomendadas (hándicap, total y jugadores), las casas de '
                    'apuestas frente al modelo, ritmo, fatiga, cara a cara y el historial de cuánto acierta.</span></div></div>',
                    unsafe_allow_html=True)
        if st.button("🔍 Analizar partidos", use_container_width=True, key="rch_nba_abrir"):
            st.session_state["rch_nba_analizar"] = True
            st.rerun()
        st.markdown('<div class="af-sub">Rachas activas · líderes de la NBA</div>', unsafe_allow_html=True)
    elif dep == "Tenis":
        import analizar_tenis as aten
        st.markdown('<div class="af-hero"><div class="af-hero-ico">🔍</div><div><b>Analizador de rachas</b><span>Busca el '
                    'tenista con la mejor racha de la línea que elijas (gana, 1.er set, set decisivo, tie-break, más o menos '
                    'games del partido o del jugador, hándicap de games) en ATP o WTA y por superficie, y su próximo partido '
                    'con la cuota desde la que conviene.</span></div></div>', unsafe_allow_html=True)
        if st.button("🔍 Analizar rachas", type="primary", use_container_width=True, key="aten_abrir") or abrir:
            aten.dialogo()
        if st.session_state.get("aten_busqueda"):
            aten.resultados(st.session_state["aten_busqueda"])
        st.markdown('<div class="af-sub">Rachas activas · ATP y WTA</div>', unsafe_allow_html=True)
    panel(dep, "rpag")


def _cerrar_analizador_nba() -> None:
    st.session_state["rch_nba_analizar"] = False


def _analizador_nba() -> None:
    """Rachas › NBA › Analizar: la pantalla de análisis de próximos partidos (nba_analisis.py) a todo el ancho."""
    import nba_analisis
    st.button("← Volver a las rachas", key="rch_nba_volver", on_click=_cerrar_analizador_nba)
    try:
        nba_analisis.proximos()
    except Exception:  # noqa: BLE001
        import logging
        logging.getLogger(__name__).exception("analizador NBA")
        st.warning("El analizador NBA no pudo cargar los datos ahora mismo. Intenta de nuevo en un momento.")


def _fotos_tenis(nombres: list[str]) -> list[str]:
    try:
        import tennis_lineas as tl
        fotos = tl.foto_tenistas(nombres)
    except Exception:  # noqa: BLE001
        fotos = {}
    return [fotos.get(n, "") for n in nombres]


CSS = """
<style>
.rch-head { display: flex; align-items: flex-start; gap: 10px; margin: -6px 0 10px; }
.rch-intro { margin: 0; color: #52525B; font-size: .86rem !important; line-height: 1.4; }
.rch-head small { display: block; color: #A1A1AA; font-size: .74rem; margin-top: 2px; }
.rch-pill { flex: none; padding: 4px 10px; border-radius: 999px; font-size: .72rem; font-weight: 800; letter-spacing: .04em;
  color: #fff; background: linear-gradient(135deg, #FB923C, #EA580C); }
.rch-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px; margin-top: 4px; }
.rch-card { position: relative; background: #FFFFFF; border: 1px solid #E4E4E7; border-radius: 14px; padding: 14px 14px 12px;
  box-shadow: 0 1px 2px rgba(9, 9, 11, .04); overflow: hidden; }
.rch-card::before { content: ""; position: absolute; inset: 0 0 auto 0; height: 3px;
  background: linear-gradient(90deg, #F97316, #EF4444); }
.rch-card.is-negativa::before { background: linear-gradient(90deg, #38BDF8, #6366F1); }
.rch-hd { display: flex; align-items: center; gap: 10px; min-height: 46px; }
.rch-av { position: relative; flex: none; width: 44px; height: 44px; border-radius: 50%; overflow: hidden; display: grid;
  place-items: center; background: #F4F4F5; color: #52525B; font-size: .8rem; }
.rch-av img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; object-position: 50% 15%; z-index: 1; }
.rch-av.is-escudo { border-radius: 10px; background: #FFFFFF; }
.rch-av.is-escudo img { object-fit: contain; padding: 3px; }
.rch-id { min-width: 0; flex: 1; }
.rch-id b { display: block; color: #18181B; font-size: .95rem; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.rch-id span { color: #71717A; font-size: .76rem; }
.rch-num { display: flex; align-items: center; gap: 2px; }
.rch-num strong { font-size: 2.1rem; line-height: 1; font-weight: 800; letter-spacing: -.03em;
  background: linear-gradient(160deg, #F97316, #DC2626); -webkit-background-clip: text; background-clip: text; color: transparent; }
.rch-card.is-negativa .rch-num strong { background-image: linear-gradient(160deg, #38BDF8, #4F46E5); }
.rch-num span { font-size: 1.15rem; }
.rch-tit { display: flex; flex-wrap: wrap; align-items: baseline; gap: 6px; margin: 10px 0 8px; color: #18181B;
  font-weight: 800; font-size: 1rem; }
.rch-tit span { color: #52525B; font-weight: 500; font-size: .84rem; }
.rch-rec { margin-left: auto; padding: 2px 8px; border-radius: 999px; background: #FEF3C7; color: #92400E;
  font-size: .68rem !important; font-weight: 700 !important; }
.rch-rec.is-mala { background: #E0E7FF; color: #3730A3; }
.rch-barras { position: relative; display: flex; align-items: flex-end; gap: 4px; height: 76px; padding-top: 14px; }
.rch-b { position: relative; flex: 1; height: 100%; display: flex; flex-direction: column; justify-content: flex-end; }
.rch-b i { display: block; border-radius: 4px 4px 2px 2px; background: #E4E4E7; }
.rch-b.is-on i { background: linear-gradient(180deg, #FB923C, #EA580C); }
.rch-b em { position: absolute; left: 0; right: 0; top: -2px; text-align: center; font-style: normal; font-size: .6rem;
  color: #A1A1AA; font-weight: 600; }
.rch-b.is-on em { color: #C2410C; }
.rch-ln { position: absolute; left: 0; right: 0; border-top: 1.5px dashed #F97316; opacity: .55; z-index: 1; }
.rch-fichas { display: flex; align-items: center; gap: 4px 5px; flex-wrap: wrap; }
.rch-f { width: 24px; height: 24px; border-radius: 6px; display: grid; place-items: center; font-size: .72rem; font-weight: 800;
  color: #FFFFFF; opacity: .35; }
.rch-f.is-on { opacity: 1; box-shadow: 0 0 0 2px #FFFFFF, 0 0 0 3.5px #F97316; }
.rch-card.is-negativa .rch-f.is-on { box-shadow: 0 0 0 2px #FFFFFF, 0 0 0 3.5px #6366F1; }
.rch-f.l-G { background: #16A34A; } .rch-f.l-E { background: #A1A1AA; } .rch-f.l-P { background: #DC2626; }
.rch-fichas small { flex-basis: 100%; text-align: right; color: #A1A1AA; font-size: .66rem; margin-top: 2px; }
.rch-txt { margin: 10px 0 0; color: #3F3F46; font-size: .82rem !important; line-height: 1.45; }
.rch-pie { margin: 12px 0 0; color: #A1A1AA; font-size: .72rem; text-align: center; }
.rch-h1 { margin: 0 0 .2rem; font-size: 1.75rem; font-weight: 650; letter-spacing: -.02em; }
.rch-sub { margin: 0 0 .8rem; color: var(--sl-muted, #71717A); font-size: .9rem; }
@media (max-width: 640px) {
  .rch-grid { grid-template-columns: 1fr; }
  .rch-num strong { font-size: 1.8rem; }
}
</style>
"""
