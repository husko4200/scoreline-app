"""Pestañas del Centro del partido: estadísticas por grupos, jugadores, H2H y clasificación.

Todo sale del «summary» de ESPN que ya descarga inicio.py, más dos consultas con caché:
el calendario de cada equipo (últimos partidos) y la tabla de posiciones de la liga.

Uso (dentro del diálogo de inicio._mostrar_detalle_partido):
    centro_partido.estadisticas(resumen_json, m)
    centro_partido.jugadores(resumen_json, m)
    centro_partido.h2h(resumen_json, m)
    centro_partido.clasificacion(m)
"""
from datetime import datetime
from html import escape as _esc

import streamlit as st

from common import _session

try:
    from zoneinfo import ZoneInfo
    _TZ = ZoneInfo("America/Santiago")
except Exception:  # noqa: BLE001
    from datetime import timedelta, timezone
    _TZ = timezone(timedelta(hours=-3))

_SITE = "https://site.api.espn.com/apis/site/v2/sports"
_V2 = "https://site.api.espn.com/apis/v2/sports"


# --------------------------------------------------------------------------- utilidades
def _get(url):
    try:
        r = _session.get(url, timeout=12)
        r.raise_for_status()
        return r.json()
    except Exception:  # noqa: BLE001
        return None


def _ruta(m):
    """'basketball/nba' o 'soccer/<liga>' según el partido."""
    if "NBA" in str(m.get("deporte", "")):
        return "basketball/nba"
    return f"soccer/{m.get('liga_slug') or 'eng.1'}"


def _es_nba(m):
    return "NBA" in str(m.get("deporte", ""))


def _num(v):
    try:
        return float(str(v).replace("%", "").replace("+", "").strip())
    except (TypeError, ValueError):
        return None


def _luminancia(hexa):
    try:
        r, g, b = (int(hexa[i:i + 2], 16) / 255 for i in (0, 2, 4))
    except (ValueError, TypeError):
        return 0.5
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def colores(resumen, m):
    """Color de cada equipo (local, visita) desde ESPN; si son ilegibles o iguales, se usan dos neutros."""
    ch, ca = "", ""
    hid, aid = str(m["home"].get("id") or ""), str(m["away"].get("id") or "")
    comps = ((resumen or {}).get("header") or {}).get("competitions") or []
    for c in (comps[0].get("competitors") or []) if comps else []:
        t = c.get("team") or {}
        tid = str(t.get("id") or "")
        col = str(t.get("color") or "").lstrip("#")
        alt = str(t.get("alternateColor") or "").lstrip("#")
        if _luminancia(col) > 0.82:      # blanco o casi blanco: no se ve sobre fondo claro
            col = alt
        if tid == hid:
            ch = col
        elif tid == aid:
            ca = col
    if not ch or _luminancia(ch) > 0.82:
        ch = "1E1B4B"
    if not ca or _luminancia(ca) > 0.82 or ca.lower() == ch.lower():
        ca = "DC2626" if ch.lower() != "dc2626" else "0F766E"
    return f"#{ch}", f"#{ca}"


def _fecha_corta(iso):
    try:
        f = datetime.fromisoformat(str(iso).replace("Z", "+00:00")).astimezone(_TZ)
    except ValueError:
        return ""
    return f"{f:%d.%m.}"


def _filtro(etiqueta, opciones, key):
    return st.radio(etiqueta, opciones, horizontal=True, label_visibility="collapsed", key=key)


# --------------------------------------------------------------------------- calificación del jugador
def _par(v):
    """'7-15' → (7, 15)."""
    try:
        a, b = str(v).split("-", 1)
        return float(a), float(b)
    except ValueError:
        return 0.0, 0.0


def nota_nba(fila):
    """Nota del partido (3,0 a 10,0) a partir del Game Score de John Hollinger.

    GmSc = PTS + 0,4·TC anotados − 0,7·TC intentados − 0,4·(TL intentados − TL anotados) + 0,7·REB of + 0,3·REB def
           + ROB + 0,7·AST + 0,7·TAP − 0,4·FAL − PÉRD
    Un GmSc de 10 es una actuación promedio (nota 6,5); cada 4 puntos de GmSc suma o resta un punto de nota.
    `fila` es el diccionario {columna del boxscore en mayúsculas: valor}. Devuelve None si no jugó.
    """
    if not fila or str(fila.get("MIN", "0")).strip() in ("", "0", "00", "--"):
        return None
    n = lambda k: _num(fila.get(k)) or 0.0   # noqa: E731
    tcm, tci = _par(fila.get("FG"))
    tlm, tli = _par(fila.get("FT"))
    gmsc = (n("PTS") + 0.4 * tcm - 0.7 * tci - 0.4 * (tli - tlm) + 0.7 * n("OREB") + 0.3 * n("DREB")
            + n("STL") + 0.7 * n("AST") + 0.7 * n("BLK") - 0.4 * n("PF") - n("TO"))
    return round(max(3.0, min(10.0, 6.5 + (gmsc - 10) / 4)), 1)


def nota_futbol(stats, pos=""):
    """Nota ScoreLine de un futbolista (3,0 a 10,0) con las estadísticas que publica ESPN.

    Parte de 6,0 (partido correcto) y suma o resta por lo que se puede medir:
      gol +1,1 · asistencia +0,7 · tiro al arco +0,25 · falta recibida +0,1 · atajada (arquero) +0,3
      falta cometida −0,1 · fuera de juego −0,1 · amarilla −0,4 · roja −2,0 · autogol −1,2 · gol recibido (arquero) −0,4
    `stats` es {nombre ESPN: valor}. Devuelve None si no jugó.
    """
    s = {k: float(v or 0) for k, v in (stats or {}).items()}
    if not s.get("appearances") and not s.get("subIns"):
        return None
    nota = (6.0 + 1.1 * s.get("totalGoals", 0) + 0.7 * s.get("goalAssists", 0) + 0.25 * s.get("shotsOnTarget", 0)
            + 0.1 * s.get("foulsSuffered", 0) - 0.1 * s.get("foulsCommitted", 0) - 0.1 * s.get("offsides", 0)
            - 0.4 * s.get("yellowCards", 0) - 2.0 * s.get("redCards", 0) - 1.2 * s.get("ownGoals", 0))
    if str(pos or "").upper() in ("G", "GK"):
        nota += 0.3 * s.get("saves", 0) - 0.4 * s.get("goalsConceded", 0)
    return round(max(3.0, min(10.0, nota)), 1)


def nota_equipo(resumen, team_id):
    """Nota del equipo: promedio de las notas de sus jugadores ponderado por los minutos jugados."""
    total = peso = 0.0
    for pb in ((resumen or {}).get("boxscore") or {}).get("players") or []:
        if str((pb.get("team") or {}).get("id") or "") != str(team_id or ""):
            continue
        bloque = (pb.get("statistics") or [{}])[0]
        cols = [str(c).upper() for c in bloque.get("names") or []]
        for ath in bloque.get("athletes") or []:
            fila = dict(zip(cols, ath.get("stats") or []))
            nota, minutos = nota_nba(fila), _num(fila.get("MIN")) or 0
            if nota is not None and minutos > 0:
                total += nota * minutos
                peso += minutos
    return round(total / peso, 1) if peso else None


def nivel_nota(nota):
    """Clase de color de la nota: excelente, muy buena, buena, regular o floja."""
    if nota is None:
        return ""
    if nota >= 8.5:
        return "n-top"
    if nota >= 7.5:
        return "n-alta"
    if nota >= 6.5:
        return "n-media"
    if nota >= 5.5:
        return "n-baja"
    return "n-floja"


def nota_html(nota, cls_extra=""):
    if nota is None:
        return ""
    return f'<span class="sl-nota {nivel_nota(nota)} {cls_extra}" title="Nota ScoreLine del partido">{nota:.1f}</span>'


# --------------------------------------------------------------------------- estadísticas por grupos
_GRUPOS_NBA = [
    ("Anotación", [
        ("fieldGoalsMade-fieldGoalsAttempted", "Tiros de campo"),
        ("fieldGoalPct", "% Tiros de campo"),
        ("threePointFieldGoalsMade-threePointFieldGoalsAttempted", "Triples"),
        ("threePointFieldGoalPct", "% Triples"),
        ("freeThrowsMade-freeThrowsAttempted", "Tiros libres"),
        ("freeThrowPct", "% Tiros libres"),
        ("pointsInPaint", "Puntos en la pintura"),
        ("fastBreakPoints", "Puntos al contraataque"),
        ("turnoverPoints", "Puntos tras pérdida"),
    ]),
    ("Rebotes", [
        ("totalRebounds", "Rebotes"),
        ("offensiveRebounds", "Rebotes ofensivos"),
        ("defensiveRebounds", "Rebotes defensivos"),
    ]),
    ("Juego", [
        ("assists", "Asistencias"),
        ("steals", "Robos"),
        ("blocks", "Tapones"),
        ("totalTurnovers", "Pérdidas"),
        ("fouls", "Faltas"),
        ("technicalFouls", "Faltas técnicas"),
    ]),
    ("Desarrollo del partido", [
        ("largestLead", "Mayor ventaja"),
        ("leadChanges", "Cambios de líder"),
        ("timesTied", "Empates"),
    ]),
]
_GRUPOS_FUTBOL = [
    ("Ataque", [
        ("possessionPct", "Posesión %"),
        ("totalShots", "Tiros"),
        ("shotsOnTarget", "Tiros al arco"),
        ("blockedShots", "Tiros bloqueados"),
        ("wonCorners", "Córners"),
        ("offsides", "Fueras de juego"),
    ]),
    ("Pases", [
        ("totalPasses", "Pases"),
        ("accuratePasses", "Pases precisos"),
        ("passPct", "Precisión de pases %"),
        ("totalCrosses", "Centros"),
    ]),
    ("Defensa y disciplina", [
        ("totalTackles", "Entradas"),
        ("interceptions", "Intercepciones"),
        ("totalClearance", "Despejes"),
        ("saves", "Atajadas"),
        ("foulsCommitted", "Faltas"),
        ("yellowCards", "Tarjetas amarillas"),
        ("redCards", "Tarjetas rojas"),
    ]),
]
# «Menos es mejor»: la barra destacada va para el que tiene menos
_MENOS_ES_MEJOR = {"totalTurnovers", "fouls", "technicalFouls", "foulsCommitted", "yellowCards", "redCards", "offsides"}


def _stats_equipo(resumen, m):
    hid, aid = str(m["home"].get("id") or ""), str(m["away"].get("id") or "")
    out = {"h": {}, "a": {}}
    for tb in ((resumen or {}).get("boxscore") or {}).get("teams") or []:
        tid = str((tb.get("team") or {}).get("id") or "")
        lado = "h" if tid == hid else ("a" if tid == aid else None)
        if not lado:
            continue
        for s in tb.get("statistics") or []:
            if s.get("name"):
                out[lado][s["name"]] = str(s.get("displayValue") or "")
    return out


def _fila_stat(etiqueta, vh, va, menos_mejor, ch, ca):
    nh, na = _num(vh), _num(va)
    tope = max(abs(nh or 0), abs(na or 0))
    wh = 100 * abs(nh or 0) / tope if tope else 0
    wa = 100 * abs(na or 0) / tope if tope else 0
    lider = ""
    if nh is not None and na is not None and nh != na:
        lider = ("h" if nh < na else "a") if menos_mejor else ("h" if nh > na else "a")
    return (
        '<div class="cp-st">'
        f'<div class="cp-st-v"><b class="{"is-lead" if lider == "h" else ""}">{_esc(vh)}</b>'
        f'<span>{_esc(etiqueta)}</span><b class="{"is-lead" if lider == "a" else ""}">{_esc(va)}</b></div>'
        '<div class="cp-st-b">'
        f'<div class="cp-st-l"><i style="width:{wh:.0f}%;background:{ch};opacity:{1 if lider != "a" else .45}"></i></div>'
        f'<div class="cp-st-r"><i style="width:{wa:.0f}%;background:{ca};opacity:{1 if lider != "h" else .45}"></i></div>'
        '</div></div>'
    )


def estadisticas(resumen, m):
    datos = _stats_equipo(resumen, m)
    if not datos["h"] or not datos["a"]:
        st.info("Las estadísticas aparecen cuando empieza el partido.")
        return
    ch, ca = colores(resumen, m)
    grupos = _GRUPOS_NBA if _es_nba(m) else _GRUPOS_FUTBOL
    usados = set()
    bloques = []
    for titulo, items in grupos:
        filas = []
        for clave, etiqueta in items:
            vh, va = datos["h"].get(clave), datos["a"].get(clave)
            if not vh or not va:
                continue
            usados.add(clave)
            if "-" in clave and "-" in vh[1:] and "-" in va[1:]:      # «28-79» → anotados e intentados por separado
                mh, ih = vh.split("-", 1)
                ma, ia = va.split("-", 1)
                filas.append(_fila_stat(f"{etiqueta} anotados", mh, ma, False, ch, ca))
                filas.append(_fila_stat(f"{etiqueta} intentados", ih, ia, False, ch, ca))
            else:
                filas.append(_fila_stat(etiqueta, vh, va, clave in _MENOS_ES_MEJOR, ch, ca))
        if filas:
            bloques.append(f'<section class="cp-grupo"><h4>{_esc(titulo)}</h4>{"".join(filas)}</section>')
    leyenda = (
        '<div class="cp-leyenda">'
        f'<span><i style="background:{ch}"></i>{_esc(m["home"]["nombre"])}</span>'
        f'<span><i style="background:{ca}"></i>{_esc(m["away"]["nombre"])}</span>'
        '</div>'
    )
    st.markdown(f'<div class="cp-stats">{leyenda}{"".join(bloques)}</div>', unsafe_allow_html=True)


# --------------------------------------------------------------------------- jugadores
def _jugadores_de(resumen, m):
    hid = str(m["home"].get("id") or "")
    filas = []
    for pb in ((resumen or {}).get("boxscore") or {}).get("players") or []:
        team = pb.get("team") or {}
        ab = team.get("abbreviation") or ""
        lado = "h" if str(team.get("id") or "") == hid else "a"
        bloque = (pb.get("statistics") or [{}])[0]
        nombres = [str(n).upper() for n in bloque.get("names") or []]
        for ath in bloque.get("athletes") or []:
            vals = ath.get("stats") or []
            if not vals or ath.get("didNotPlay"):
                continue
            fila = dict(zip(nombres, vals))
            info = ath.get("athlete") or {}
            filas.append({
                "lado": lado, "equipo": ab, "nombre": info.get("shortName") or info.get("displayName") or "",
                "foto": (info.get("headshot") or {}).get("href") or "", "titular": bool(ath.get("starter")),
                "pts": _num(fila.get("PTS")) or 0, "reb": _num(fila.get("REB")) or 0, "ast": _num(fila.get("AST")) or 0,
                "min": fila.get("MIN", ""), "tc": fila.get("FG", ""), "t3": fila.get("3PT", ""), "mas_menos": fila.get("+/-", ""),
                "nota": nota_nba(fila),
            })
    return filas


def jugadores(resumen, m):
    filas = _jugadores_de(resumen, m)
    if not filas:
        st.info("Las estadísticas de los jugadores aparecen cuando empieza el partido.")
        return
    h_ab = m["home"].get("abrev") or m["home"]["nombre"][:3].upper()
    a_ab = m["away"].get("abrev") or m["away"]["nombre"][:3].upper()
    sel = _filtro("Equipo", ["Total", h_ab, a_ab], key=f"cp_jug_{m.get('id')}")
    if sel == h_ab:
        filas = [f for f in filas if f["lado"] == "h"]
    elif sel == a_ab:
        filas = [f for f in filas if f["lado"] == "a"]
    orden = _filtro("Ordenar por", ["Nota", "Puntos"], key=f"cp_jug_ord_{m.get('id')}")
    if orden == "Nota":
        filas.sort(key=lambda f: (-(f["nota"] or 0), -f["pts"]))
    else:
        filas.sort(key=lambda f: (-f["pts"], -f["reb"], -f["ast"]))
    cuerpo = []
    for f in filas:
        foto = (f'<img src="{_esc(f["foto"])}" alt="" loading="lazy"/>' if f["foto"] else '<span class="cp-j-sin"></span>')
        det = " ".join(x for x in (f"{f['min']} min" if f["min"] else "", f"TC {f['tc']}" if f["tc"] else "",
                                    f"3P {f['t3']}" if f["t3"] else "") if x)
        cuerpo.append(
            '<tr>'
            f'<th scope="row"><div class="cp-j">{foto}<div><b>{_esc(f["nombre"])}</b>'
            f'<span>{_esc(f["equipo"])}{" · titular" if f["titular"] else ""}{" · " + _esc(det) if det else ""}</span></div></div></th>'
            f'<td class="cp-pts">{f["pts"]:.0f}</td><td>{f["reb"]:.0f}</td><td>{f["ast"]:.0f}</td>'
            f'<td class="cp-nota-c">{nota_html(f["nota"])}</td>'
            '</tr>'
        )
    st.markdown(
        '<div class="cp-tabla cp-jug"><table><thead><tr><th>Jugador</th><th>PTS</th><th>REB</th><th>AST</th><th>Nota</th></tr></thead>'
        f'<tbody>{"".join(cuerpo)}</tbody></table></div>'
        '<div class="cp-nota">La nota (3 a 10) se calcula con el Game Score de Hollinger: puntos, tiros, rebotes, '
        'asistencias, robos, tapones, faltas y pérdidas.</div>',
        unsafe_allow_html=True,
    )


# --------------------------------------------------------------------------- H2H y últimos partidos
@st.cache_data(ttl=1800, show_spinner=False)
def _calendario(ruta, team_id):
    j = _get(f"{_SITE}/{ruta}/teams/{team_id}/schedule")
    salida = []
    for e in (j or {}).get("events") or []:
        comp = (e.get("competitions") or [{}])[0]
        if not ((comp.get("status") or {}).get("type") or {}).get("completed"):
            continue
        lados = {}
        for c in comp.get("competitors") or []:
            t = c.get("team") or {}
            logos = t.get("logos") or []
            sc = c.get("score")
            sc = sc.get("displayValue") if isinstance(sc, dict) else sc
            lados[c.get("homeAway")] = {"id": str(t.get("id") or ""), "nombre": t.get("displayName") or t.get("shortDisplayName") or "",
                                        "logo": (logos[0].get("href") if logos else t.get("logo")) or "",
                                        "score": str(sc or ""), "gana": bool(c.get("winner"))}
        if "home" in lados and "away" in lados:
            salida.append({"id": str(e.get("id") or ""), "fecha": e.get("date") or comp.get("date") or "", **lados})
    salida.sort(key=lambda p: p["fecha"], reverse=True)
    return salida


def _fila_partido(p, foco_id, marcar_id=""):
    def eq(t):
        logo = f'<img src="{_esc(t["logo"])}" alt="" loading="lazy"/>' if t["logo"] else '<span class="cp-p-sin"></span>'
        return f'<div class="cp-p-eq{" is-win" if t["gana"] else ""}">{logo}<span>{_esc(t["nombre"])}</span><b>{_esc(t["score"])}</b></div>'
    foco = p["home"] if p["home"]["id"] == foco_id else p["away"]
    empate = not p["home"]["gana"] and not p["away"]["gana"]
    res = ("E", "is-e") if empate else (("G", "is-g") if foco["gana"] else ("P", "is-p"))
    cls = "cp-p is-actual" if marcar_id and p["id"] == marcar_id else "cp-p"
    return (f'<div class="{cls}"><span class="cp-p-f">{_fecha_corta(p["fecha"])}</span>'
            f'<div class="cp-p-eqs">{eq(p["home"])}{eq(p["away"])}</div>'
            f'<span class="cp-res {res[1]}" title="{"Empate" if empate else ("Ganó" if foco["gana"] else "Perdió")}">{res[0]}</span></div>')


def h2h(resumen, m):
    ruta = _ruta(m)
    h, a = m["home"], m["away"]
    h_ab = h.get("abrev") or h["nombre"][:3].upper()
    a_ab = a.get("abrev") or a["nombre"][:3].upper()
    sel = _filtro("Vista", ["General", f"{h_ab} local", f"{a_ab} visitante"], key=f"cp_h2h_{m.get('id')}")
    with st.spinner("Cargando últimos partidos…"):
        cal_h = _calendario(ruta, h.get("id")) if h.get("id") else []
        cal_a = _calendario(ruta, a.get("id")) if a.get("id") else []

    def bloque(titulo, partidos, foco_id):
        if not partidos:
            return f'<section class="cp-grupo"><h4>{_esc(titulo)}</h4><div class="cp-vacio">Sin partidos terminados.</div></section>'
        filas = "".join(_fila_partido(p, foco_id, m.get("id")) for p in partidos[:5])
        return f'<section class="cp-grupo"><h4>{_esc(titulo)}</h4><div class="cp-ps">{filas}</div></section>'

    hid, aid = str(h.get("id") or ""), str(a.get("id") or "")
    if sel.endswith("local"):
        html = bloque(f"Últimos partidos de local: {h['nombre']}", [p for p in cal_h if p["home"]["id"] == hid], hid)
    elif sel.endswith("visitante"):
        html = bloque(f"Últimos partidos de visita: {a['nombre']}", [p for p in cal_a if p["away"]["id"] == aid], aid)
    else:
        entre = [p for p in cal_h if {p["home"]["id"], p["away"]["id"]} == {hid, aid}]
        html = (bloque(f"Últimos partidos: {h['nombre']}", cal_h, hid)
                + bloque(f"Últimos partidos: {a['nombre']}", cal_a, aid)
                + bloque("Enfrentamientos directos", entre, hid))
        serie = ((resumen or {}).get("seasonseries") or [{}])[0].get("summary") if _es_nba(m) else ""
        if serie:
            html += f'<div class="cp-nota">{_esc(serie.replace("leads series", "lidera la serie").replace("series tied", "serie empatada"))}</div>'
    st.markdown(f'<div class="cp-h2h">{html}</div>', unsafe_allow_html=True)


# --------------------------------------------------------------------------- clasificación
@st.cache_data(ttl=3600, show_spinner=False)
def _tabla(ruta):
    j = _get(f"{_V2}/{ruta}/standings")
    grupos = []
    for g in (j or {}).get("children") or []:
        filas = []
        for e in (g.get("standings") or {}).get("entries") or []:
            t = e.get("team") or {}
            s = {x.get("name") or x.get("type"): x.get("displayValue") for x in e.get("stats") or []}
            logos = t.get("logos") or []
            filas.append({"id": str(t.get("id") or ""), "nombre": t.get("displayName") or "", "logo": logos[0].get("href") if logos else "",
                          "s": s})
        grupos.append({"nombre": g.get("name") or "", "filas": filas})
    return grupos


def _pct(rec):
    try:
        g, p = (int(x) for x in str(rec).split("-")[:2])
        return g / (g + p) if g + p else 0.0
    except ValueError:
        return 0.0


def clasificacion(m):
    ruta = _ruta(m)
    with st.spinner("Cargando clasificación…"):
        grupos = _tabla(ruta)
    if not grupos:
        st.info("La clasificación de esta liga no está disponible.")
        return
    ids = {str(m["home"].get("id") or ""), str(m["away"].get("id") or "")}
    nba = _es_nba(m)
    vista = _filtro("Vista", ["En general", "Casa", "Visitante"] if nba else ["En general"], key=f"cp_cla_{m.get('id')}")
    bloques = []
    for g in grupos:
        filas = list(g["filas"])
        if nba:
            if vista == "Casa":
                filas.sort(key=lambda f: -_pct(f["s"].get("Home")))
            elif vista == "Visitante":
                filas.sort(key=lambda f: -_pct(f["s"].get("Road")))
            else:
                filas.sort(key=lambda f: int(_num(f["s"].get("playoffSeed")) or 99))
            cab = "<th>#</th><th>Equipo</th><th>PJ</th><th>G</th><th>P</th><th>%PG</th>"
        else:
            filas.sort(key=lambda f: int(_num(f["s"].get("rank")) or 99))
            cab = "<th>#</th><th>Equipo</th><th>PJ</th><th>DG</th><th>PTS</th>"
        if not any(f["id"] in ids for f in filas) and len(grupos) > 1:
            continue                       # solo las conferencias donde juegan estos equipos
        cuerpo = []
        for i, f in enumerate(filas, 1):
            s = f["s"]
            logo = f'<img src="{_esc(f["logo"])}" alt="" loading="lazy"/>' if f["logo"] else ""
            equipo = f'<div class="cp-t-eq">{logo}<span>{_esc(f["nombre"])}</span></div>'
            if nba:
                rec = s.get("Home") if vista == "Casa" else (s.get("Road") if vista == "Visitante" else s.get("overall"))
                try:
                    gg, pp = (int(x) for x in str(rec).split("-")[:2])
                except ValueError:
                    gg, pp = int(_num(s.get("wins")) or 0), int(_num(s.get("losses")) or 0)
                pct = f"{gg / (gg + pp):.3f}".lstrip("0") if gg + pp else "-"
                celdas = f"<td>{gg + pp}</td><td>{gg}</td><td>{pp}</td><td>{pct}</td>"
            else:
                celdas = f"<td>{_esc(s.get('gamesPlayed', ''))}</td><td>{_esc(s.get('pointDifferential', ''))}</td><td class='cp-pts'>{_esc(s.get('points', ''))}</td>"
            cls = ' class="is-foco"' if f["id"] in ids else ""
            cuerpo.append(f'<tr{cls}><td><span class="cp-pos">{i}</span></td><th scope="row">{equipo}</th>{celdas}</tr>')
        nombre = g["nombre"].replace("Eastern Conference", "Conferencia Este").replace("Western Conference", "Conferencia Oeste")
        bloques.append(f'<section class="cp-grupo"><h4>{_esc(nombre)}</h4><div class="cp-tabla cp-cla"><table>'
                       f'<thead><tr>{cab}</tr></thead><tbody>{"".join(cuerpo)}</tbody></table></div></section>')
    st.markdown("".join(bloques), unsafe_allow_html=True)
