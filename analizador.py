"""Analizador: elegir equipo, mercado y línea, y ver el veredicto en 3 segundos.

Primera versión: equipos NBA (los mismos datos y mercados de ficha_equipos.py). El resultado se actualiza al cambiar
cualquier control; no hay botón «Ver stats». Modo «Comparar» con dos tarjetas lado a lado.

Plan gratuito: mercado «Puntos del equipo» y últimos 5 partidos (igual que antes). Pro: todos los mercados y ventanas.
"""
from __future__ import annotations

import statistics
from html import escape as _esc

import streamlit as st

import ficha_equipos as fe
import planes

VENTANAS = [5, 10, 15, 20, 25]
MERCADO_GRATIS = "Puntos del equipo"
TIPOS = ["NBA equipos", "NBA jugadores", "Fútbol", "Tenis"]
_SUPERFICIES = {"Todas": None, "Dura": "Dura", "Arcilla": "Arcilla", "Césped": "Césped"}
_FORMATOS = {"Todos": None, "Mejor de 3": 3, "Mejor de 5": 5}
MERCADO_FUTBOL_GRATIS = "Total de goles del partido (más/menos)"

# Mercados de jugador: nombre visible -> columna del registro de partidos (nba_h2h_jugadores / nba_jugadores)
MERCADOS_JUGADOR = {
    "Puntos": "PTS", "Rebotes": "REB", "Asistencias": "AST", "Triples": "3PM",
    "Puntos + rebotes + asistencias": "P+R+A", "Puntos + rebotes": "PTS+REB", "Puntos + asistencias": "PTS+AST",
    "Rebotes + asistencias": "REB+AST", "Robos": "STL", "Tapones": "BLK", "Pérdidas": "TO", "Minutos": "MIN",
}
MERCADO_JUGADOR_GRATIS = "Puntos"
_FOTO = "https://a.espncdn.com/i/headshots/nba/players/full/{pid}.png"
_SEDES = {"Todas": None, "Local": "home", "Visita": "away"}


# --------------------------------------------------------------------------- formato
def coma(x, dec=1):
    """111.5 → '111,5'; 12.0 → '12'. Nunca punto decimal."""
    if x is None:
        return "–"
    if float(x).is_integer() and dec <= 1:
        return f"{int(x)}"
    return f"{x:.{dec}f}".replace(".", ",")


def _signo(x):
    """Hándicap con signo tipográfico: −6,5 / +3,5."""
    return ("+" if x > 0 else "−" if x < 0 else "") + coma(abs(x))


@st.cache_data(ttl=3600, show_spinner=False)
def _jugadores():
    import nba_h2h_jugadores as h
    return h._jugadores()


def _serie_jugador(pid, temporadas, n):
    """Últimos n partidos del jugador, del más antiguo al más reciente, en el mismo formato que la serie de equipos."""
    import datetime as _dt

    import nba_jugadores as nj
    juegos = nj._historial_ordenado(pid, list(temporadas), True)[:n]
    out = []
    for g in reversed(juegos):
        local = g.get("sede") == "Local"
        try:
            dia = _dt.date.fromisoformat(str(g.get("fecha", ""))[:10])
        except ValueError:
            dia = None
        out.append({**g, "sede": "home" if local else "away", "dia": dia,
                    "etq": f'{"vs" if local else "@"} {g.get("rival", "?")}'})
    return out


def _nombre_mercado(n):
    """Quita el «(más/menos)» de los nombres heredados: la dirección ya se elige con «Más de / Menos de»."""
    return n.replace(" (más/menos)", "")


def _ligas_futbol():
    import football as fb
    return list(fb.LIGAS) + list(fb.LIGAS_AMERICA)


@st.cache_data(ttl=1800, show_spinner=False)
def _liga_futbol(liga_n):
    """Partidos por equipo (temporada en curso y anterior) y equipos con escudo. Lanza si no hay datos."""
    import pandas as pd

    import football as fb
    import football_lineas as fl
    if liga_n in fb.LIGAS_AMERICA:
        base = fb.descargar_america(fb.LIGAS_AMERICA[liga_n])
        temps = sorted(base["Temporada"].unique(), reverse=True)[:2]
        frames = [base[base["Temporada"].isin(temps)].copy()]
    else:
        frames = []
        for tn in fb._temporadas_por_defecto():
            try:
                d = fb.descargar(fb.TEMPORADAS[tn], fb.LIGAS[liga_n])
            except Exception:  # noqa: BLE001
                continue
            if not d.empty:
                frames.append(d.assign(Temporada=tn))
    frames = [f for f in frames if not f.empty]
    if not frames:
        raise RuntimeError("sin datos de la liga")
    df = pd.concat(frames, ignore_index=True).sort_values("Date").reset_index(drop=True)
    t = fb.partidos_por_equipo(df)
    nombres = tuple(sorted(t.Equipo.unique()))
    return t, fl._equipos_liga(nombres, fl.ESPN_LIGA.get(liga_n))


def _serie_futbol(t, eq, n, liga_n, sede_txt, equipos):
    """Últimos n partidos en todas las competiciones (ESPN; si no, los de liga), en el formato de las tarjetas."""
    import football_lineas as fl
    sede = sede_txt if sede_txt in ("Local", "Visita") else None
    d, _ = fl._recientes(t, eq, n, fl.ESPN_LIGA.get(liga_n), sede)
    return fl._serie(d, {e["nombre"]: e["abbr"] for e in equipos})


@st.cache_data(ttl=1800, show_spinner=False)
def _tenis(tour):
    """Partidos del circuito y lista de jugadores (con ranking), del mejor ranking hacia abajo."""
    import datetime as _dt

    import tennis_lineas as tl
    rows = tl._partidos(tour, _dt.date.today().year)
    jugadores, rankings = tl._lista_jugadores(rows)
    return rows, jugadores, {k: int(v) for k, v in rankings.items()}


def _mercado_tenis(m):
    """Mercado de tennis_lineas → el mismo Mercado que usan NBA y fútbol."""
    if m.tipo == "sino":
        return fe.Mercado(m.clave, "ganador")
    if m.tipo == "handicap":
        return fe.Mercado(m.clave, "handicap", dato=m.dato, rango=m.rango)
    return fe.Mercado(m.clave)


def _apellido_tenis(nombre):
    """«Ben Shelton» → «Shelton»; «Sinner J.» → «Sinner»; «De Minaur A.» → «De Minaur»."""
    partes = str(nombre).split()
    if len(partes) > 1 and partes[-1].endswith("."):
        return " ".join(partes[:-1])
    return partes[-1] if partes else "?"


def _serie_tenis(rows, nombre, n, sup, mejor):
    import tennis_lineas as tl
    out = []
    for g in tl._serie(tl._ventana(rows, nombre, n, None, sup, mejor)):
        rival = str(g.get("rival") or "?")
        f = g.get("fecha")
        out.append({**g, "sede": "neutral", "dia": f.date() if hasattr(f, "date") else None,
                    "etq": f"vs {_apellido_tenis(rival)}",
                    "pie": tl.SUPERFICIES.get(g.get("sup"), g.get("sup") or "")})
    return out


def _mercados_disponibles():
    """[(nombre, Mercado)] ordenados por grupo; los «ganador» quedan al final."""
    out = []
    for grupo in fe.GRUPOS_MERCADO.values():
        for nombre, m in grupo.items():
            out.append((nombre, m))
    return out


# --------------------------------------------------------------------------- cálculo
def _cumple(v, linea, mercado, mas):
    """True / False / None (empate exacto con la línea: no cuenta)."""
    if v is None:
        return None
    if mercado.tipo == "ganador":
        return v > 0 if v != 0 else False
    if mercado.tipo == "handicap":
        r = v + linea
        return None if r == 0 else r > 0
    if v == linea:
        return None
    return v > linea if mas else v < linea


def _racha(resultados):
    """Racha desde el partido más reciente: (n, cumplida)."""
    seguidos, estado = 0, None
    for r in reversed(resultados):
        if r is None:
            continue
        if estado is None:
            estado = r
        if r != estado:
            break
        seguidos += 1
    return seguidos, estado


def calcular(serie, mercado, linea, mas):
    juegos = [g for g in serie if g.get(mercado.campo) is not None]
    vals = [float(g[mercado.campo]) for g in juegos]
    res = [_cumple(v, linea, mercado, mas) for v in vals]
    validos = [r for r in res if r is not None]
    k, n = sum(1 for r in validos if r), len(validos)
    tenis = bool(juegos) and juegos[0].get("sede") == "neutral"
    if tenis:   # sin sede: se separa por partidos ganados y perdidos
        loc = [v for g, v in zip(juegos, vals) if (g.get("gana") or 0) > 0]
        vis = [v for g, v in zip(juegos, vals) if (g.get("gana") or 0) <= 0]
    else:
        loc = [v for g, v in zip(juegos, vals) if g.get("sede") == "home"]
        vis = [v for g, v in zip(juegos, vals) if g.get("sede") != "home"]
    return {
        "juegos": juegos, "vals": vals, "res": res, "k": k, "n": n,
        "pct": round(100 * k / n) if n else None,
        "prom": statistics.fmean(vals) if vals else None,
        "loc": statistics.fmean(loc) if loc else None,
        "vis": statistics.fmean(vis) if vis else None,
        "racha": _racha(res),
        "split": ("Ganados / perdidos", "Promedio según el resultado") if tenis else ("Local / visita", "Promedio según la sede"),
        "mediana": statistics.median(vals) if vals else None,
        "desv": statistics.pstdev(vals) if len(vals) > 1 else None,
        "pond": (sum(v * (i + 1) for i, v in enumerate(vals)) / sum(range(1, len(vals) + 1))) if vals else None,
    }


def linea_sugerida(vals, mercado):
    if not vals or mercado.tipo == "ganador":
        return 0.0
    med = statistics.median(vals)
    if mercado.tipo == "handicap":
        med = -med
    base = round(med * 2) / 2
    return base if base % 1 else base + 0.5   # siempre .5: nunca empata con un resultado entero


# --------------------------------------------------------------------------- HTML de la tarjeta
def _barras_html(c, mercado, linea):
    vals, juegos, res = c["vals"], c["juegos"], c["res"]
    corte = -linea if mercado.tipo == "handicap" else (0 if mercado.tipo == "ganador" else linea)
    lo, hi = min(vals + [corte]), max(vals + [corte])
    span = (hi - lo) or 1
    lo -= span * 0.45
    hi += span * 0.12
    alto = lambda v: max(4.0, 100 * (v - lo) / (hi - lo))   # noqa: E731
    pos = 100 * (corte - lo) / (hi - lo)
    barras, ejes = [], []
    sino = mercado.tipo == "ganador" and set(vals) <= {1.0, -1.0}
    for g, v, r in zip(juegos, vals, res):
        cls = "s" if r else ("p" if r is None else "n")
        if sino:
            txt = "Sí" if v > 0 else "No"
        else:
            txt = _signo(v) if mercado.tipo in ("handicap", "ganador") else coma(v)
        barras.append(f'<div class="vc-bar"><b>{txt}</b><i class="{cls}" style="height:{alto(v):.0f}%"></i></div>')
        marca = '<em class="ok">✓</em>' if r else ('<em class="ko">✕</em>' if r is False else '<em class="eq">=</em>')
        d = g.get("dia")
        fecha = f" · {d:%d/%m}" if d else ""
        pie = g.get("pie") or ("Local" if g.get("sede") == "home" else "Visita")
        ejes.append(f'<span>{marca}{_esc(g.get("etq", ""))}<br>{_esc(pie)}{fecha}</span>')
    rot = "Gana" if mercado.tipo == "ganador" else ("Línea " + (_signo(linea) if mercado.tipo == "handicap" else coma(linea)))
    return (
        f'<div class="vc-chart" role="img" aria-label="Últimos {len(vals)} partidos frente a la línea">'
        f'<div class="vc-corte" style="bottom:{pos:.1f}%"></div><span class="vc-corte-t" style="bottom:calc({pos:.1f}% + 6px)">{rot}</span>'
        f'{"".join(barras)}</div><div class="vc-axis">{"".join(ejes)}</div>'
    )


def tarjeta_html(eq, nombre_mercado, mercado, linea, mas, c, ventana, contexto="", compacta=False, etiqueta=""):
    if not c["n"]:
        return ('<div class="vc vc-vacio"><b>Sin partidos con este dato</b>'
                '<p>Prueba otro mercado o quita el filtro de sede.</p></div>')
    nombre_mercado = _nombre_mercado(nombre_mercado)
    if mercado.tipo == "ganador":
        titulo = mercado.grande + " el partido" if mercado.clave == "ganador" else nombre_mercado
    elif mercado.tipo == "handicap":
        titulo = f"Hándicap {_signo(linea)}"
    else:
        titulo = f'{"Más" if mas else "Menos"} de {coma(linea)}'
    favor = c["pct"] is not None and c["pct"] >= 60
    contra = c["pct"] is not None and c["pct"] <= 40
    pill = ('<span class="vc-pill ok">✓ Historial a favor</span>' if favor else
            '<span class="vc-pill ko">✕ Historial en contra</span>' if contra else
            '<span class="vc-pill eq">Historial parejo</span>')
    poca = '<span class="vc-badge" title="Con pocos partidos un solo resultado mueve mucho el porcentaje">Muestra pequeña</span>' if c["n"] < 8 else ""
    if eq.get("logo"):
        logo = f'<img src="{_esc(eq["logo"])}" alt=""/>'
    else:
        logo = (f'<b class="vc-ini" style="background:{_esc(eq.get("color") or "#1E1B4B")}">'
                f'{_esc(eq.get("abbr", ""))}</b>')
    sub = f'{_esc(eq["sub"])} · ' if eq.get("sub") else ""
    n_r, ok_r = c["racha"]
    if not n_r:
        racha = "–"
    elif ok_r:
        racha = f"{n_r} cumplida{'s' if n_r != 1 else ''}"
    else:
        racha = f"{n_r} sin cumplir"
    prom_txt = coma(c["prom"])
    dif = ""
    if mercado.tipo == "over" and c["prom"] is not None:
        d = c["prom"] - linea
        dif = f'{coma(abs(d))} {"sobre" if d > 0 else "bajo"} la línea'
    tag = f'<span class="vc-tag">{_esc(etiqueta)}</span>' if etiqueta else ""
    return (
        f'<article class="vc{" is-compacta" if compacta else ""}">'
        f'<header class="vc-head">{tag}<span class="vc-logo{" is-foto" if eq.get("foto") else ""}">{logo}</span>'
        f'<div><b>{_esc(eq["nombre"])}</b><span>{sub}{_esc(nombre_mercado)} · últimos {ventana} partidos</span></div>{poca}</header>'
        f'<div class="vc-ver"><div class="vc-ver-l"><span class="vc-big">{titulo}</span>{pill}</div>'
        f'<div class="vc-ver-r"><span class="vc-big">{c["k"]} de {c["n"]}</span><span class="vc-sub">se cumplió el {c["pct"]}% de las veces</span></div></div>'
        f'{_barras_html(c, mercado, linea)}'
        f'<div class="vc-mets">'
        f'<div><span>Promedio</span><b>{prom_txt}</b><small>{dif}</small></div>'
        f'<div><span>{c["split"][0]}</span><b>{coma(c["loc"])} / {coma(c["vis"])}</b><small>{c["split"][1]}</small></div>'
        f'<div><span>Racha</span><b>{racha}</b><small>Desde el último partido</small></div>'
        f'</div>{contexto}</article>'
    )


def _contexto_html(eq, serie, temporada):
    try:
        ctx = fe._contexto_hoy(eq["id"], temporada, serie)
    except Exception:  # noqa: BLE001
        ctx = None
    try:
        bajas = fe._bajas_hoy(eq["id"], eq["nombre"]) or []
    except Exception:  # noqa: BLE001
        bajas = []
    partes = []
    if ctx:
        partes.append(f'<b>{_esc(ctx["cuando"].capitalize())} {_esc(ctx["etq"])}</b>')
        if ctx.get("b2b"):
            partes.append("segundo partido en dos días")
        elif ctx.get("desc") is not None:
            partes.append(f'{ctx["desc"]} día{"s" if ctx["desc"] != 1 else ""} de descanso')
    if bajas:
        partes.append(f'{len(bajas)} baja{"s" if len(bajas) != 1 else ""} en el parte médico')
    if not partes:
        return ""
    detalle = ""
    if bajas:
        filas = "".join(f'<li><b>{_esc(b.get("Jugador", ""))}</b> <span>{_esc(str(b.get("Estado", "")))}</span></li>' for b in bajas[:8])
        detalle = f'<ul class="vc-bajas">{filas}</ul>'
    return (f'<details class="vc-ctx"><summary>{" · ".join(partes)}</summary>{detalle or "<p>Sin bajas informadas.</p>"}</details>')


def _contexto_jugador(jug, equipos, temporada):
    """Próximo partido de su equipo y su estado en el parte médico."""
    eq = next((e for e in equipos if e["abbr"].upper() == str(jug.get("equipo", "")).upper()), None)
    if not eq:
        return ""
    try:
        ctx = fe._contexto_hoy(eq["id"], temporada, [])
    except Exception:  # noqa: BLE001
        ctx = None
    try:
        bajas = fe._bajas_hoy(eq["id"], eq["nombre"]) or []
    except Exception:  # noqa: BLE001
        bajas = []
    partes = []
    if ctx:
        partes.append(f'<b>{_esc(ctx["cuando"].capitalize())} {_esc(ctx["etq"])}</b>')
        if ctx.get("b2b"):
            partes.append("segundo partido en dos días")
    propio = next((b for b in bajas if str(b.get("Jugador", "")).lower() == jug["nombre"].lower()), None)
    if propio:
        partes.append(f'en el parte médico: {_esc(str(propio.get("Estado", "")))}')
    otros = [b for b in bajas if b is not propio]
    if otros:
        partes.append(f'{len(otros)} compañero{"s" if len(otros) != 1 else ""} de baja')
    if not partes:
        return ""
    filas = "".join(f'<li><b>{_esc(b.get("Jugador", ""))}</b> <span>{_esc(str(b.get("Estado", "")))}</span></li>' for b in bajas[:8])
    detalle = f'<ul class="vc-bajas">{filas}</ul>' if filas else "<p>Sin bajas informadas en su equipo.</p>"
    return f'<details class="vc-ctx"><summary>{" · ".join(partes)}</summary>{detalle}</details>'


# --------------------------------------------------------------------------- controles
def _ajustar_linea(clave, delta):
    st.session_state[clave] = round(st.session_state.get(clave, 0.0) + delta, 1)


def _control_linea(col, clave, mercado):
    if mercado.tipo == "ganador":
        col.markdown('<div class="az-lbl">Línea</div><div class="az-linea is-off">Sin línea</div>', unsafe_allow_html=True)
        return
    paso = 1.0 if mercado.tipo == "handicap" or abs(st.session_state.get(clave, 0)) >= 20 else 0.5
    col.markdown('<div class="az-lbl">Línea</div>', unsafe_allow_html=True)
    a, b, c = col.columns([1, 1.6, 1], gap="small")
    a.button("−", key=f"{clave}_m", on_click=_ajustar_linea, args=(clave, -paso), use_container_width=True, help="Bajar la línea")
    v = st.session_state.get(clave, 0.0)
    b.markdown(f'<div class="az-linea">{_signo(v) if mercado.tipo == "handicap" else coma(v)}</div>', unsafe_allow_html=True)
    c.button("+", key=f"{clave}_p", on_click=_ajustar_linea, args=(clave, paso), use_container_width=True, help="Subir la línea")


def _linea_casa(eq, mercado):
    """Línea de hoy de la casa (ESPN) para total o hándicap del equipo, si juega hoy."""
    if mercado.clave not in ("total", "margen"):
        return None
    try:
        import inicio
        _, partidos = inicio._resumen_dia()
    except Exception:  # noqa: BLE001
        return None
    for m in partidos:
        abrs = {str(m["home"].get("abrev") or "").upper(), str(m["away"].get("abrev") or "").upper()}
        if eq["abbr"].upper() not in abrs or m.get("state") == "post":
            continue
        if mercado.clave == "total" and m.get("linea_total"):
            try:
                return float(m["linea_total"])
            except (TypeError, ValueError):
                return None
        if mercado.clave == "margen" and m.get("linea_txt"):
            partes = str(m["linea_txt"]).split()
            try:
                num = float(partes[-1])
            except (ValueError, IndexError):
                return None
            fav = partes[0].upper()
            return num if fav == eq["abbr"].upper() else -num
    return None


def _rival_hoy(team_id):
    try:
        ctx = fe._contexto_hoy(team_id, fe._temporada_actual(), [])
    except Exception:  # noqa: BLE001
        return None
    return ctx["rival_id"] if ctx and ctx.get("cuando") in ("hoy", "mañana") else None


def _consulta(prefijo, equipos, por_id, es_pro, etiqueta=""):
    """Barra de consulta. Devuelve (eq, nombre_mercado, mercado, mas, linea, clave_linea) o None."""
    ids = [e["id"] for e in equipos]
    mercados = _mercados_disponibles()
    nombres = [n for n, _ in mercados]
    if es_pro:
        opciones = nombres
    else:
        opciones = [MERCADO_GRATIS]
    col_eq, col_m, col_l, col_d = st.columns([1.5, 1.6, 1.3, 1.25], vertical_alignment="bottom")
    if etiqueta:
        col_eq.markdown(f'<span class="az-tag">{etiqueta}</span>', unsafe_allow_html=True)
    if prefijo == "az_b" and f"{prefijo}_eq" not in st.session_state:
        # B parte con el rival de hoy de A (o simplemente otro equipo) para que la comparación tenga sentido
        a_id = st.session_state.get("az_a_eq", ids[0])
        st.session_state[f"{prefijo}_eq"] = _rival_hoy(a_id) or next(i for i in ids if i != a_id)
    tid = col_eq.selectbox("Equipo", ids, key=f"{prefijo}_eq", format_func=lambda i: por_id[i]["nombre"])
    nombre_m = col_m.selectbox("Mercado", opciones, key=f"{prefijo}_merc",
                               help=None if es_pro or not planes.promocionar() else "Con Pro: hándicap, totales, cuartos, rebotes, triples y más.")
    mercado = dict(mercados)[nombre_m]
    mas = True
    if mercado.tipo == "over":
        dirc = col_d.segmented_control("Apuesta", ["Más de", "Menos de"], default="Más de", key=f"{prefijo}_dir")
        mas = (dirc or "Más de") == "Más de"
    else:
        col_d.markdown('<div class="az-lbl">Apuesta</div><div class="az-linea is-off">'
                       f'{"Cubre el hándicap" if mercado.tipo == "handicap" else "Gana"}</div>', unsafe_allow_html=True)
    return por_id[tid], nombre_m, mercado, mas, col_l


def _consulta_jugador(prefijo, jugadores, por_id, es_pro, etiqueta=""):
    """Barra de consulta de jugador: (entidad, nombre_mercado, mercado, mas, columna_linea)."""
    ids = list(por_id)
    try:
        import nba_jugadores as nj
        ids = nj._orden_favoritos(por_id)          # favoritos primero
    except Exception:  # noqa: BLE001
        pass
    opciones = list(MERCADOS_JUGADOR) if es_pro else [MERCADO_JUGADOR_GRATIS]
    col_eq, col_m, col_l, col_d = st.columns([1.5, 1.6, 1.3, 1.25], vertical_alignment="bottom")
    if etiqueta:
        col_eq.markdown(f'<span class="az-tag">{etiqueta}</span>', unsafe_allow_html=True)
    if prefijo == "az_b" and f"{prefijo}_jug" not in st.session_state:
        a_id = st.session_state.get("az_a_jug", ids[0])
        st.session_state[f"{prefijo}_jug"] = next(i for i in ids if i != a_id)
    pid = col_eq.selectbox("Jugador", ids, key=f"{prefijo}_jug",
                           format_func=lambda i: f'{por_id[i]["nombre"]} · {por_id[i].get("equipo", "")}')
    nombre_m = col_m.selectbox("Mercado", opciones, key=f"{prefijo}_merc_j",
                               help=None if es_pro or not planes.promocionar() else "Con Pro: rebotes, asistencias, triples, combinadas y más.")
    dirc = col_d.segmented_control("Apuesta", ["Más de", "Menos de"], default="Más de", key=f"{prefijo}_dir_j")
    j = por_id[pid]
    ent = {"id": pid, "nombre": j["nombre"], "abbr": j.get("equipo", ""), "sub": j.get("equipo", ""),
           "logo": _FOTO.format(pid=pid), "foto": True, "equipo": j.get("equipo", "")}
    return ent, nombre_m, fe.Mercado(MERCADOS_JUGADOR[nombre_m]), (dirc or "Más de") == "Más de", col_l


def _consulta_futbol(prefijo, t, equipos, es_pro, etiqueta="", col_liga=None):
    """Barra de consulta de fútbol: (entidad, nombre_mercado, mercado, mas, columna_linea)."""
    import football_lineas as fl
    por_id = {e["id"]: e for e in equipos}
    ids = list(por_id)
    opciones = list(fl.MERCADOS) if es_pro else [MERCADO_FUTBOL_GRATIS]
    if col_liga is None:
        col_eq, col_m, col_l, col_d = st.columns([1.5, 1.6, 1.3, 1.25], vertical_alignment="bottom")
    else:
        col_eq, col_m, col_l, col_d = col_liga
    if etiqueta:
        col_eq.markdown(f'<span class="az-tag">{etiqueta}</span>', unsafe_allow_html=True)
    clave = f"{prefijo}_fut_eq"
    if st.session_state.get(clave) not in por_id:
        st.session_state.pop(clave, None)
        if prefijo == "az_b":
            a_id = st.session_state.get("az_a_fut_eq")
            st.session_state[clave] = next((i for i in ids if i != a_id), ids[0])
    tid = col_eq.selectbox("Equipo", ids, key=clave, format_func=lambda i: por_id[i]["nombre"])
    nombre_m = col_m.selectbox("Mercado", opciones, key=f"{prefijo}_merc_f", format_func=_nombre_mercado,
                               help=None if es_pro or not planes.promocionar() else "Con Pro: ambos anotan, resultado, tiempos, córners, tarjetas y más.")
    mercado = fl.MERCADOS[nombre_m]
    mas = True
    if mercado.tipo == "over":
        dirc = col_d.segmented_control("Apuesta", ["Más de", "Menos de"], default="Más de", key=f"{prefijo}_dir_f")
        mas = (dirc or "Más de") == "Más de"
    else:
        col_d.markdown('<div class="az-lbl">Apuesta</div><div class="az-linea is-off">'
                       f'{"Cubre el hándicap" if mercado.tipo == "handicap" else "Sí"}</div>', unsafe_allow_html=True)
    return por_id[tid], nombre_m, mercado, mas, col_l


def _consulta_tenis(prefijo, jugadores, rankings, etiqueta="", cols=None):
    """Barra de consulta de tenis: (entidad, nombre_mercado, mercado, mas, columna_linea)."""
    import tennis_lineas as tl
    col_eq, col_m, col_l, col_d = cols if cols is not None else st.columns([1.5, 1.6, 1.3, 1.25], vertical_alignment="bottom")
    if etiqueta:
        col_eq.markdown(f'<span class="az-tag">{etiqueta}</span>', unsafe_allow_html=True)
    clave = f"{prefijo}_ten"
    if st.session_state.get(clave) not in jugadores:
        st.session_state.pop(clave, None)
        if prefijo == "az_b":
            st.session_state[clave] = next((j for j in jugadores if j != st.session_state.get("az_a_ten")), jugadores[0])
    nombre = col_eq.selectbox("Jugador", jugadores, key=clave,
                              format_func=lambda n: f"{n} · #{rankings[n]}" if n in rankings else n)
    nombre_m = col_m.selectbox("Mercado", list(tl.MERCADOS), key=f"{prefijo}_merc_t", format_func=_nombre_mercado)
    mercado = _mercado_tenis(tl.MERCADOS[nombre_m])
    mas = True
    if mercado.tipo == "over":
        dirc = col_d.segmented_control("Apuesta", ["Más de", "Menos de"], default="Más de", key=f"{prefijo}_dir_t")
        mas = (dirc or "Más de") == "Más de"
    else:
        col_d.markdown('<div class="az-lbl">Apuesta</div><div class="az-linea is-off">'
                       f'{"Cubre el hándicap" if mercado.tipo == "handicap" else "Sí"}</div>', unsafe_allow_html=True)
    ini = "".join(p[0] for p in nombre.replace(".", " ").split()[:2]).upper()
    ent = {"id": nombre, "nombre": nombre, "abbr": ini, "color": tl._color_jugador(nombre),
           "sub": f"#{rankings[nombre]} del ranking" if nombre in rankings else ""}
    foto = tl.foto_tenistas([nombre]).get(nombre)
    if foto:   # misma cabecera con foto redonda que los jugadores NBA
        ent.update(logo=foto, foto=True)
    return ent, nombre_m, mercado, mas, col_l


def render():
    st.markdown(_CSS, unsafe_allow_html=True)
    import planes
    es_pro = planes.es_pro()

    cab_l, cab_r = st.columns([2, 1.6], vertical_alignment="center")
    cab_l.markdown('<h1 class="az-h1">Analizador</h1><p class="az-sub">Elige equipo, mercado y línea. '
                   'El resultado se actualiza solo.</p>', unsafe_allow_html=True)
    with cab_r:
        deporte = st.session_state.get("sl_deporte", "NBA")
        if deporte == "NBA":
            sub = st.segmented_control("Analizar", ["Equipos", "Jugadores"], default="Equipos", key="az_nba_tipo",
                                       label_visibility="collapsed") or "Equipos"
            tipo = "NBA equipos" if sub == "Equipos" else "NBA jugadores"
        else:
            tipo = deporte
        comparar = st.toggle("Comparar", key="az_cmp", help="Agrega un segundo selector y muestra las dos tarjetas lado a lado.")
    es_jug = tipo == "NBA jugadores"
    es_fut = tipo == "Fútbol"
    es_ten = tipo == "Tenis"
    if es_ten:
        es_pro = True   # el tenis ya era libre en la vista anterior: se mantiene sin límites

    equipos = fe._equipos()
    if not equipos:
        st.markdown('<div class="vc vc-vacio"><b>No pudimos cargar los equipos</b><p>Reintenta en unos segundos.</p></div>',
                    unsafe_allow_html=True)
        if st.button("Reintentar", key="az_retry"):
            fe._equipos.clear()
            st.rerun()
        return
    por_id = {e["id"]: e for e in equipos}
    actual = fe._temporada_actual()
    temporadas = (actual, actual - 1)
    t_f, equipos_f, liga_n = None, [], None
    rows_t, jug_t, rank_t = None, [], {}
    por_id_j = {}
    if es_jug:
        try:
            por_id_j = {j["id"]: j for j in _jugadores()}
        except Exception:  # noqa: BLE001
            por_id_j = {}
        if not por_id_j:
            st.markdown('<div class="vc vc-vacio"><b>No pudimos cargar la lista de jugadores</b>'
                        '<p>Reintenta en unos segundos.</p></div>', unsafe_allow_html=True)
            return

    with st.container(border=True, key="az_barra"):
        if es_ten:
            c_tour, *resto = st.columns([1.2, 1.5, 1.6, 1.3, 1.25], vertical_alignment="bottom")
            tour = c_tour.segmented_control("Circuito", ["ATP", "WTA"], default="ATP", key="az_tour") or "ATP"
            try:
                with st.spinner(f"Cargando partidos de la {tour}…"):
                    rows_t, jug_t, rank_t = _tenis(tour)
            except Exception:  # noqa: BLE001
                rows_t, jug_t = None, []
            if not jug_t:
                st.markdown('<div class="vc vc-vacio"><b>No pudimos cargar los partidos de tenis</b>'
                            '<p>La fuente de resultados no respondió. Reintenta en unos minutos.</p></div>', unsafe_allow_html=True)
                return
            a = _consulta_tenis("az_a", jug_t, rank_t, "A" if comparar else "", cols=resto)
            if comparar:
                _, *resto_b = st.columns([1.2, 1.5, 1.6, 1.3, 1.25], vertical_alignment="bottom")
                b = _consulta_tenis("az_b", jug_t, rank_t, "B", cols=resto_b)
            else:
                b = None
        elif es_fut:
            c_liga, *resto = st.columns([1.2, 1.5, 1.6, 1.3, 1.25], vertical_alignment="bottom")
            liga_n = c_liga.selectbox("Liga", _ligas_futbol(), key="az_liga")
            try:
                with st.spinner("Cargando la liga…"):
                    t_f, equipos_f = _liga_futbol(liga_n)
            except Exception:  # noqa: BLE001
                t_f, equipos_f = None, []
            if not equipos_f:
                st.markdown('<div class="vc vc-vacio"><b>No pudimos cargar esta liga</b>'
                            '<p>La fuente de resultados no respondió o aún no publica la temporada. Prueba otra liga.</p></div>',
                            unsafe_allow_html=True)
                return
            a = _consulta_futbol("az_a", t_f, equipos_f, es_pro, "A" if comparar else "", col_liga=resto)
            if comparar:
                c_vacia, *resto_b = st.columns([1.2, 1.5, 1.6, 1.3, 1.25], vertical_alignment="bottom")
                b = _consulta_futbol("az_b", t_f, equipos_f, es_pro, "B", col_liga=resto_b)
            else:
                b = None
        elif es_jug:
            a = _consulta_jugador("az_a", None, por_id_j, es_pro, "A" if comparar else "")
            b = _consulta_jugador("az_b", None, por_id_j, es_pro, "B") if comparar else None
        else:
            a = _consulta("az_a", equipos, por_id, es_pro, "A" if comparar else "")
            b = _consulta("az_b", equipos, por_id, es_pro, "B") if comparar else None
        c_n, c_f, c_casa = st.columns([4, 1.1, 2.4], vertical_alignment="bottom")
        # Sin promoción del Pro, el usuario gratis solo ve la ventana que tiene (5), sin opciones «10 Pro», «15 Pro»…
        ventanas = VENTANAS if (es_pro or planes.promocionar()) else [v for v in VENTANAS if v == 5]
        ventana = c_n.segmented_control("Últimos partidos", ventanas, default=5, key="az_n",
                                        format_func=lambda v: f"{v}" if (es_pro or v == 5) else f"{v} Pro",
                                        help=None if es_pro or not planes.promocionar() else
                                        "Las ventanas de 10 a 25 partidos son parte de Pro.") or 5
        if not es_pro and ventana != 5:
            st.session_state["az_pide_pro"] = True
            ventana = 5
        with c_f.popover("Filtros", use_container_width=True):
            sup_txt, formato_txt = "Todas", "Todos"
            if es_ten:
                sede_txt = "Todas"
                sup_txt = st.segmented_control("Superficie", list(_SUPERFICIES), default="Todas", key="az_sup") or "Todas"
                formato_txt = st.segmented_control("Formato", list(_FORMATOS), default="Todos", key="az_formato") or "Todos"
            else:
                sede_txt = st.segmented_control("Sede", list(_SEDES), default="Todas", key="az_sede") or "Todas"
            sin_ot = False if (es_jug or es_fut or es_ten) else st.toggle("Excluir partidos con tiempo extra", key="az_sin_ot")

    sede = _SEDES[sede_txt]
    consultas = [x for x in (a, b) if x]
    tarjetas = []
    for i, (eq, nombre_m, mercado, mas, col_l) in enumerate(consultas):
        pref = "az_a" if i == 0 else "az_b"
        n_pedir = min(2 * ventana + 4, 30) if sede else ventana
        with st.spinner(f"Cargando partidos de {eq['nombre']}…"):
            try:
                if es_ten:
                    serie = _serie_tenis(rows_t, eq["nombre"], ventana, _SUPERFICIES[sup_txt], _FORMATOS[formato_txt])
                elif es_fut:
                    serie = _serie_futbol(t_f, eq, ventana, liga_n, sede_txt, equipos_f)
                elif es_jug:
                    serie = _serie_jugador(eq["id"], temporadas, 60 if sede else ventana)
                else:
                    serie = fe._serie_equipo(eq["id"], temporadas, n=n_pedir, sin_ot=sin_ot)
            except Exception:  # noqa: BLE001
                serie = None
        if serie is None:
            tarjetas.append(('<div class="vc vc-vacio"><b>No pudimos cargar los datos</b>'
                             '<p>La fuente de resultados no respondió. Reintenta en unos segundos.</p></div>', eq))
            continue
        if sede:
            serie = [g for g in serie if g.get("sede") == sede][-ventana:]
        clave_l = f"{pref}_linea_" + ("t" if es_ten else "f" if es_fut else "j" if es_jug else "e")
        origen = (eq["id"], nombre_m)
        if st.session_state.get(f"{clave_l}_src") != origen:
            vals0 = [float(g[mercado.campo]) for g in serie if g.get(mercado.campo) is not None]
            st.session_state[clave_l] = linea_sugerida(vals0, mercado)
            st.session_state[f"{clave_l}_src"] = origen
        _control_linea(col_l, clave_l, mercado)
        casa = None if (es_jug or es_fut or es_ten) else _linea_casa(eq, mercado)
        if casa is not None and i == 0:
            c_casa.button(f"Línea de la casa: {_signo(casa) if mercado.clave == 'margen' else coma(casa)} · usar",
                          key=f"{pref}_casa", on_click=lambda c=casa, k=clave_l: st.session_state.__setitem__(k, c))
        linea = st.session_state[clave_l]
        calc = calcular(serie, mercado, linea, mas)
        if comparar or es_fut or es_ten:
            ctx = ""
        else:
            ctx = _contexto_jugador(eq, equipos, actual) if es_jug else _contexto_html(eq, serie, actual)
        html = tarjeta_html(eq, nombre_m, mercado, linea, mas, calc, ventana, contexto=ctx, compacta=comparar,
                            etiqueta=("A" if i == 0 else "B") if comparar else "")
        tarjetas.append((html, eq, calc))

    if comparar and len(tarjetas) == 2:
        cols = st.columns(2, gap="medium")
        for col, t in zip(cols, tarjetas):
            col.markdown(t[0], unsafe_allow_html=True)
    else:
        izq, der = st.columns([2.6, 1], gap="medium")
        for t in tarjetas:
            izq.markdown(t[0], unsafe_allow_html=True)
        if tarjetas and len(tarjetas[0]) > 2:
            calc = tarjetas[0][2]
            with izq.expander("Análisis avanzado"):
                st.markdown(
                    '<div class="vc-adv">'
                    f'<div><span title="Los partidos más recientes pesan más">Promedio ponderado</span><b>{coma(calc["pond"])}</b></div>'
                    f'<div><span title="La mitad de los partidos quedó por encima y la mitad por debajo">Mediana</span><b>{coma(calc["mediana"])}</b></div>'
                    f'<div><span title="Cuánto varía de un partido a otro">Variación (±)</span><b>{coma(calc["desv"])}</b></div>'
                    f'<div><span>Mínimo / máximo</span><b>{coma(min(calc["vals"]) if calc["vals"] else None)} / {coma(max(calc["vals"]) if calc["vals"] else None)}</b></div>'
                    '</div>', unsafe_allow_html=True)
        with der:
            if not es_pro and planes.promocionar():
                st.markdown('<div class="az-pro"><b>Mira 10, 15, 20 o 25 partidos</b>'
                            '<p>Con 5 partidos un solo resultado cambia el porcentaje en 20 puntos. '
                            'Pro abre todas las ventanas y todos los mercados.</p></div>', unsafe_allow_html=True)
                if st.button("Ver Pro", key="az_ver_pro", use_container_width=True, type="primary"):
                    planes.modal_pro("Analiza hasta 25 partidos y todos los mercados con ScoreLine Pro.")
            st.markdown('<p class="az-nota">La frecuencia es histórica, no una predicción. +18 · Juega con responsabilidad.</p>',
                        unsafe_allow_html=True)

    if st.session_state.pop("az_pide_pro", False):
        planes.modal_pro("Las ventanas de 10 a 25 partidos son parte de ScoreLine Pro.")


_CSS = """
<style>
.az-h1{margin:0 !important;font-size:1.75rem !important;font-weight:650 !important;letter-spacing:-.02em !important}
.az-sub{margin:.2rem 0 0;font-size:.9rem;color:var(--sl-muted)}
.az-lbl{font-size:.8rem;font-weight:500;color:var(--sl-muted);margin-bottom:.35rem}
.az-linea{height:42px;display:flex;align-items:center;justify-content:center;font-size:1.05rem;font-weight:650;
  font-variant-numeric:tabular-nums;color:var(--sl-text);border:1px solid var(--sl-border);border-radius:10px;background:#fff}
.az-linea.is-off{font-size:.85rem;font-weight:500;color:var(--sl-muted);background:var(--sl-surface-2)}
.az-tag{display:inline-grid;place-items:center;width:24px;height:24px;border-radius:7px;background:#0E0B2B;color:#fff;
  font-size:.75rem;font-weight:700;margin-bottom:.3rem}
[class*="st-key-az_n"] button,[class*="st-key-az_a_dir"] button,[class*="st-key-az_b_dir"] button{padding:0 12px !important;min-width:0 !important}
[class*="st-key-az_n"] [data-testid="stButtonGroup"] > div{flex-wrap:nowrap !important}
.az-pro{background:#0E0B2B;border-radius:16px;padding:18px 20px;color:#EDEBFA}
.az-pro b{display:block;color:#fff;font-size:1rem;margin-bottom:6px}
.az-pro p{margin:0;font-size:.85rem;line-height:1.5;color:#B9B4DD}
.az-nota{font-size:.75rem;color:var(--sl-muted);margin-top:12px;line-height:1.5}

.vc{background:#fff;border:1px solid var(--sl-border);border-radius:16px;padding:24px;display:flex;flex-direction:column;gap:20px;color:var(--sl-text)}
.vc.is-compacta{padding:20px;gap:16px}
.vc-vacio{align-items:center;text-align:center;padding:40px 24px}
.vc-vacio b{font-size:1rem}.vc-vacio p{margin:0;color:var(--sl-muted);font-size:.9rem}
.vc-head{display:flex;align-items:center;gap:12px}
.vc-head > div{display:flex;flex-direction:column;min-width:0}
.vc-head > div b{font-size:1.05rem}
.vc-head > div span{font-size:.85rem;color:var(--sl-muted)}
.vc-logo{width:44px;height:44px;display:grid;place-items:center;flex:none}
.vc-logo img{width:44px;height:44px;object-fit:contain}
.vc-ini{width:44px;height:44px;border-radius:50%;display:grid;place-items:center;color:#fff;font-size:.85rem;font-weight:700}
.vc-logo.is-foto{width:52px;height:52px;border-radius:50%;overflow:hidden;background:#F0EFF5}
.vc-logo.is-foto img{width:68px;height:52px;object-fit:cover;object-position:50% 12%}
.vc-tag{display:grid;place-items:center;width:24px;height:24px;border-radius:7px;background:#0E0B2B;color:#fff;font-size:.75rem;font-weight:700;flex:none}
.vc-badge{margin-left:auto;height:26px;padding:0 10px;border-radius:999px;background:#F0EFF5;color:var(--sl-muted);font-size:.75rem;
  font-weight:500;display:inline-flex;align-items:center;white-space:nowrap}
.vc-ver{display:flex;align-items:flex-end;justify-content:space-between;gap:20px;flex-wrap:wrap}
.vc-ver-l,.vc-ver-r{display:flex;flex-direction:column;gap:10px}
.vc-ver-r{text-align:right;gap:4px}
.vc-big{font-size:2.6rem;font-weight:650;letter-spacing:-.03em;line-height:1;font-variant-numeric:tabular-nums}
.vc.is-compacta .vc-big{font-size:2rem}
.vc-sub{font-size:.9rem;color:var(--sl-muted)}
.vc-pill{align-self:flex-start;display:inline-flex;align-items:center;gap:6px;height:28px;padding:0 12px;border-radius:999px;font-size:.8rem;font-weight:600}
.vc-pill.ok{background:#E6F4EC;color:#0E6B3C}.vc-pill.ko{background:#FBECEC;color:#9A262B}.vc-pill.eq{background:#F0EFF5;color:var(--sl-muted)}
.vc-chart{position:relative;height:220px;display:flex;gap:10px;align-items:flex-end;padding-right:76px}
.vc.is-compacta .vc-chart{height:180px}
.vc-corte{position:absolute;left:0;right:0;border-top:2px dashed #E0A22B;z-index:1}
.vc-corte-t{position:absolute;right:0;transform:translateY(50%);margin-bottom:-6px;z-index:2;font-size:.72rem;font-weight:700;color:#875A07;background:#FDF4E3;padding:2px 8px;
  border-radius:6px;font-variant-numeric:tabular-nums}
.vc-bar{flex:1;min-width:0;height:100%;display:flex;flex-direction:column;align-items:center;justify-content:flex-end}
.vc-bar b{font-size:.75rem;font-weight:600;margin-bottom:5px;font-variant-numeric:tabular-nums;white-space:nowrap}
.vc-bar i{display:block;width:74%;max-width:56px;border-radius:7px 7px 2px 2px}
.vc-bar i.s{background:#13824A}.vc-bar i.n{background:#DAD7E7}.vc-bar i.p{background:#F0E2C2}
.vc-axis{display:flex;gap:10px;margin-top:-10px;padding-right:76px}
.vc-axis span{flex:1;min-width:0;text-align:center;font-size:.72rem;color:var(--sl-muted);line-height:1.35;overflow:hidden;text-overflow:ellipsis}
.vc-axis em{display:block;font-style:normal;font-weight:700;font-size:.85rem}
.vc-axis .ok{color:#13824A}.vc-axis .ko{color:#B42F35}.vc-axis .eq{color:#875A07}
.vc-mets{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px}
.vc-mets > div{display:flex;flex-direction:column;gap:4px;padding:14px;border-radius:12px;background:#F7F7FA}
.vc-mets span{font-size:.75rem;color:var(--sl-muted)}
.vc-mets b{font-size:1.15rem;font-weight:650;font-variant-numeric:tabular-nums}
.vc-mets small{font-size:.72rem;color:var(--sl-muted)}
.vc-ctx{border-top:1px solid #EFEEF5;padding-top:14px}
.vc-ctx summary{cursor:pointer;font-size:.9rem;color:var(--sl-muted);list-style:none}
.vc-ctx summary b{color:var(--sl-text)}
.vc-ctx p{margin:.6rem 0 0;font-size:.85rem;color:var(--sl-muted)}
.vc-bajas{margin:.6rem 0 0;padding:0;list-style:none;display:flex;flex-direction:column;gap:6px;font-size:.85rem}
.vc-bajas span{color:var(--sl-muted)}
.vc-adv{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px}
.vc-adv > div{display:flex;flex-direction:column;gap:4px}
.vc-adv span{font-size:.75rem;color:var(--sl-muted);cursor:help}
.vc-adv b{font-size:1.05rem;font-variant-numeric:tabular-nums}
@media (max-width:640px){
  .vc{padding:18px;gap:16px}
  .vc-big{font-size:2rem}
  .vc-chart{height:170px;gap:6px;padding-right:58px}
  .vc-axis{gap:6px;padding-right:58px}
  .vc-mets{grid-template-columns:repeat(3,minmax(0,1fr));gap:8px}
  .vc-mets > div{padding:10px}
  .vc-mets b{font-size:.95rem}
  .vc-adv{grid-template-columns:repeat(2,minmax(0,1fr))}
}
</style>
"""
