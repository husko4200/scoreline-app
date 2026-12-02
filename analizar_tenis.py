"""Rachas › Tenis › Analizar rachas: busca el tenista con la mejor racha de la línea que pida el usuario (games, sets,
tie-breaks, hándicap…) y su próximo partido, igual que analizar_futbol.py para el fútbol.

Datos: los partidos del último año de tennis-data.co.uk (tennis_lineas._partidos), con el marcador de cada set; las
métricas de cada partido salen de tennis_lineas._metricas. Próximo partido: el marcador de ESPN (ATP/WTA). ESPN no publica
cuotas de tenis, así que se informa la cuota mínima desde la que la apuesta sería rentable.
"""
from __future__ import annotations

import datetime as _dt
import re
import unicodedata

import streamlit as st

import analizar_comun as ac

CIRCUITOS = ["ATP", "WTA"]
SUPERFICIES = {"": "Todas", "Dura": "Dura", "Arcilla": "Arcilla", "Césped": "Césped"}
# Los mercados que ofrecen las casas para un partido de tenis. clave → etiqueta, tipo (sino = sí/no; num = más/menos de
# una línea; hand = hándicap), dato de la fila (tennis_lineas._metricas o metricas_extra), sentido, línea por defecto,
# unidad (para las frases), y «corto»: lo que se lee en la cápsula del grupo cuando está elegido («1.er set · gana»).
MERCADOS = {
    "gana":       {"etiqueta": "Gana el partido", "tipo": "sino", "dato": "gana", "unidad": "victorias seguidas"},
    "pierde":     {"etiqueta": "Pierde el partido", "tipo": "sino", "dato": "pierde", "unidad": "derrotas seguidas"},
    "hc_games":   {"etiqueta": "Hándicap de games", "tipo": "hand", "dato": "gm", "linea": -3.5, "unidad": "games"},
    "gana_1s":    {"etiqueta": "Gana el 1.er set", "tipo": "sino", "dato": "gana_1s", "corto": "gana",
                   "unidad": "partidos seguidos ganando el 1.er set"},
    "pierde_1s":  {"etiqueta": "Pierde el 1.er set", "tipo": "sino", "dato": "pierde_1s", "corto": "pierde",
                   "unidad": "partidos seguidos perdiendo el 1.er set"},
    "gana_2s":    {"etiqueta": "Gana el 2.º set", "tipo": "sino", "dato": "gana_2s", "corto": "gana",
                   "unidad": "partidos seguidos ganando el 2.º set"},
    "pierde_2s":  {"etiqueta": "Pierde el 2.º set", "tipo": "sino", "dato": "pierde_2s", "corto": "pierde",
                   "unidad": "partidos seguidos perdiendo el 2.º set"},
    "gana_1s_partido": {"etiqueta": "Gana el 1.er set y el partido", "tipo": "sino", "dato": "gana_1s_partido",
                        "corto": "gana los dos", "unidad": "partidos seguidos ganando el 1.er set y el partido"},
    "remonta":    {"etiqueta": "Pierde el 1.er set y gana el partido", "tipo": "sino", "dato": "remonta", "corto": "remontada",
                   "unidad": "remontadas seguidas"},
    "sin_ceder":  {"etiqueta": "Gana sin ceder sets (−1,5 sets)", "tipo": "sino", "dato": "sin_ceder", "corto": "−1,5",
                   "unidad": "victorias seguidas sin ceder sets"},
    "gana_algun": {"etiqueta": "Gana al menos un set (+1,5 sets)", "tipo": "sino", "dato": "gana_algun", "corto": "+1,5",
                   "unidad": "partidos seguidos ganando al menos un set"},
    "decisivo":   {"etiqueta": "Va a set decisivo", "tipo": "sino", "dato": "decisivo", "corto": "con set decisivo",
                   "unidad": "partidos seguidos a set decisivo"},
    "no_decisivo": {"etiqueta": "Se define sin set decisivo", "tipo": "sino", "dato": "no_decisivo", "corto": "sin set decisivo",
                    "unidad": "partidos seguidos sin set decisivo"},
    "gtot_mas":   {"etiqueta": "Más games en el partido", "tipo": "num", "dato": "gtot", "sentido": "mas", "linea": 22.5,
                   "unidad": "games en el partido", "corto": "más"},
    "gtot_menos": {"etiqueta": "Menos games en el partido", "tipo": "num", "dato": "gtot", "sentido": "menos", "linea": 21.5,
                   "unidad": "games en el partido", "corto": "menos"},
    "gw_mas":     {"etiqueta": "Más games del jugador", "tipo": "num", "dato": "gw", "sentido": "mas", "linea": 12.5,
                   "unidad": "games ganados", "corto": "más"},
    "gw_menos":   {"etiqueta": "Menos games del jugador", "tipo": "num", "dato": "gw", "sentido": "menos", "linea": 10.5,
                   "unidad": "games ganados", "corto": "menos"},
    "g1_mas":     {"etiqueta": "Más games en el 1.er set", "tipo": "num", "dato": "g1tot", "sentido": "mas", "linea": 9.5,
                   "unidad": "games en el 1.er set", "corto": "más"},
    "g1_menos":   {"etiqueta": "Menos games en el 1.er set", "tipo": "num", "dato": "g1tot", "sentido": "menos", "linea": 9.5,
                   "unidad": "games en el 1.er set", "corto": "menos"},
    "hay_tb":     {"etiqueta": "Hay tie-break en el partido", "tipo": "sino", "dato": "hay_tb", "corto": "hay",
                   "unidad": "partidos seguidos con tie-break"},
    "no_tb":      {"etiqueta": "No hay tie-break", "tipo": "sino", "dato": "no_tb", "corto": "no hay",
                   "unidad": "partidos seguidos sin tie-break"},
    "tb_1s":      {"etiqueta": "Hay tie-break en el 1.er set", "tipo": "sino", "dato": "tb_1s", "corto": "en el 1.er set",
                   "unidad": "partidos seguidos con tie-break en el 1.er set"},
    "impar":      {"etiqueta": "Total de games impar", "tipo": "sino", "dato": "impar", "corto": "impar",
                   "unidad": "partidos seguidos con un total de games impar"},
    "par":        {"etiqueta": "Total de games par", "tipo": "sino", "dato": "par", "corto": "par",
                   "unidad": "partidos seguidos con un total de games par"},
}
# En el menú, igual que en fútbol y NBA: ganador, perdedor y hándicap sueltos; el resto agrupado con su mini menú.
SUELTOS = ("gana", "pierde", "hc_games")
GRUPOS = {"1.er set": ("gana_1s", "pierde_1s"), "2.º set": ("gana_2s", "pierde_2s"),
          "1.er set y partido": ("gana_1s_partido", "remonta"), "Hándicap de sets": ("sin_ceder", "gana_algun"),
          "Total de sets": ("decisivo", "no_decisivo"), "Total de games": ("gtot_mas", "gtot_menos"),
          "Games del jugador": ("gw_mas", "gw_menos"), "Games del 1.er set": ("g1_mas", "g1_menos"),
          "Tie-break": ("hay_tb", "no_tb", "tb_1s"), "Games par o impar": ("impar", "par")}
PARTIDOS_OPCIONES = [5, 10, 15, 20, 25]
PARTIDOS_DEFECTO = 10
MIN_PARTIDOS = 4
RANKING_MAX = 150      # solo tenistas activos del top 150
DIAS_ACTIVO = 45


# ================================================================ lógica pura
def signo(x: float) -> str:
    return f"{x:+g}".replace(".", ",").replace("-", "−")


def cumple(v: float, mk: dict, linea: float | None) -> bool:
    if mk["tipo"] == "sino":
        return v > 0                   # _metricas: +1 si se cumplió, −1 si no
    if mk["tipo"] == "hand":
        return v + linea > 0           # `linea` = hándicap del jugador (−3,5: gana por 4 games o más)
    return v > linea if mk["sentido"] == "mas" else v < linea


def evaluar(filas: list[dict], mercado: str, linea: float | None, n: int) -> dict | None:
    mk = MERCADOS[mercado]
    pares = [(f, f.get(mk["dato"])) for f in filas]
    pares = [(f, float(v)) for f, v in pares if v is not None][-n:]
    vals = [v for _, v in pares]
    return ac.evaluar_vals(vals, [cumple(v, mk, linea) for v in vals], [f for f, _ in pares], MIN_PARTIDOS)


def ranking(tenistas: dict[str, dict], mercado: str, linea: float | None, n: int) -> list[dict]:
    out = []
    for nombre, d in tenistas.items():
        ev = evaluar(d["filas"], mercado, linea, n)
        if ev:
            out.append(dict(ev, nombre=nombre, rank=d.get("rank")))
    mk = MERCADOS[mercado]
    return ac.ordenar(out, mk.get("sentido") == "menos")


def _norm(nombre: str) -> str:
    s = unicodedata.normalize("NFKD", str(nombre)).encode("ascii", "ignore").decode().lower()
    return " ".join(s.replace("-", " ").replace(".", " ").split())


def mismo_jugador(a: str, b: str) -> bool:
    """«Carlos Alcaraz» = «Carlos Alcaraz Garfia» = «C. Alcaraz»: mismo apellido y misma inicial del nombre."""
    na, nb = _norm(a).split(), _norm(b).split()
    if not na or not nb:
        return False
    if na == nb:
        return True
    apellido_comun = set(na[1:]) & set(nb[1:]) or ({na[-1]} & set(nb)) or ({nb[-1]} & set(na))
    return bool(apellido_comun) and na[0][0] == nb[0][0]


def metricas_extra(f: dict) -> dict:
    """Lo que falta para los mercados nuevos, desde el marcador («6-4 3-6 7-6», games del jugador primero): 1.er set
    perdido, 2.º set, tie-break en el 1.er set, sin set decisivo, sin tie-break y total de games par o impar."""
    sets = [tuple(int(x) for x in s.split("-")) for s in str(f.get("marcador") or "").split()
            if re.fullmatch(r"\d+-\d+", s)]
    sn = lambda c: 1.0 if c else -1.0   # noqa: E731  (+1 se cumplió, −1 no: lo mismo que _metricas)
    out = {}
    if sets:
        a1, b1 = sets[0]
        out.update(pierde_1s=sn(b1 > a1), tb_1s=sn({a1, b1} == {6, 7}))
    if len(sets) >= 2:
        a2, b2 = sets[1]
        out.update(gana_2s=sn(a2 > b2), pierde_2s=sn(b2 > a2))
    if f.get("decisivo") is not None:
        out["no_decisivo"] = -float(f["decisivo"])
    if f.get("hay_tb") is not None:
        out["no_tb"] = -float(f["hay_tb"])
    if f.get("gtot") is not None:
        out["impar"] = sn(int(f["gtot"]) % 2 == 1)
        out["par"] = -out["impar"]
    return out


# ================================================================ datos
@st.cache_data(ttl=1800, show_spinner=False)
def tenistas(tour: str, superficie: str = "") -> dict[str, dict]:
    """{nombre: {"rank", "filas"}}: tenistas activos (top 150, con partidos en los últimos 45 días del circuito) y sus
    partidos del último año (opcionalmente solo en una superficie), del más antiguo al más reciente, con sus métricas."""
    import tennis_lineas as tl
    rows = tl._partidos(tour, _dt.date.today().year)
    if rows is None or rows.empty:
        raise RuntimeError("Sin datos de tenis")
    ultima = rows["Date"].max()
    rows = rows[rows["Date"] >= ultima - _dt.timedelta(days=365)]
    out = {}
    for nombre, g in rows.groupby("Jugador"):
        g = g.sort_values("Date")
        if (ultima - g["Date"].iloc[-1]).days > DIAS_ACTIVO:
            continue
        rank = g["Rank"].iloc[-1]
        rank = None if rank != rank or rank is None else int(rank)   # NaN → None
        if rank is None or rank > RANKING_MAX:
            continue
        if superficie:
            g = g[g["Superficie"] == superficie]
        if len(g) < MIN_PARTIDOS:
            continue
        filas = tl._serie(g.tail(30))
        for f in filas:
            f["fecha_txt"] = f"{f['fecha']:%d/%m}"
            f.update(metricas_extra(f))
        out[str(nombre)] = {"rank": rank, "filas": filas}
    return out


@st.cache_data(ttl=600, show_spinner=False)
def proximos_tenis(tour: str) -> list[dict]:
    """Partidos por jugar del marcador de ESPN: [{"jugadores", "fecha", "torneo", "ronda"}]."""
    from common import get_json
    try:
        js = get_json(f"https://site.api.espn.com/apis/site/v2/sports/tennis/{tour.lower()}/scoreboard", timeout=12, retries=1)
    except Exception:  # noqa: BLE001
        return []
    out = []
    for e in (js or {}).get("events") or []:
        for g in e.get("groupings") or []:
            for c in g.get("competitions") or []:
                if ((c.get("status") or {}).get("type") or {}).get("state") != "pre":
                    continue
                nombres = [str((x.get("athlete") or {}).get("displayName") or "") for x in c.get("competitors") or []]
                if len(nombres) == 2 and all(nombres):
                    out.append({"jugadores": nombres, "fecha": str(c.get("date") or e.get("date") or ""),
                                "torneo": str(e.get("name") or ""), "ronda": str((c.get("round") or {}).get("displayName") or "")})
    return sorted(out, key=lambda x: x["fecha"])


def proximo(proximos: list[dict], nombre: str) -> dict | None:
    for p in proximos:
        for i, j in enumerate(p["jugadores"]):
            if mismo_jugador(j, nombre):
                return dict(p, rival=p["jugadores"][1 - i])
    return None


# ================================================================ apuesta sugerida
def texto_apuesta(mercado: str, nombre: str, linea: float | None) -> str:
    mk = MERCADOS[mercado]
    if mk["tipo"] == "hand":
        return f"{nombre} {signo(linea)} games (hándicap)"
    if mk["tipo"] == "num":
        quien = f" de {nombre}" if mk["dato"] == "gw" else ""
        return f"{'Más' if mk['sentido'] == 'mas' else 'Menos'} de {ac.n(linea)} {mk['unidad']}{quien}"
    return {"gana": f"Gana {nombre}", "pierde": f"Pierde {nombre}", "gana_1s": f"{nombre} gana el 1.er set",
            "pierde_1s": f"{nombre} pierde el 1.er set", "gana_2s": f"{nombre} gana el 2.º set",
            "pierde_2s": f"{nombre} pierde el 2.º set", "gana_1s_partido": f"{nombre} gana el 1.er set y el partido",
            "remonta": f"{nombre} pierde el 1.er set y gana el partido",
            "gana_algun": f"{nombre} gana al menos un set (+1,5 sets)", "sin_ceder": f"{nombre} gana sin ceder sets (−1,5 sets)",
            "decisivo": "El partido va a set decisivo", "no_decisivo": "El partido se define sin set decisivo",
            "hay_tb": "Hay al menos un tie-break", "no_tb": "No hay tie-break", "tb_1s": "Hay tie-break en el 1.er set",
            "impar": "Total de games impar", "par": "Total de games par"}[mercado]


def apuesta(mejor: dict, proximos: list[dict], mercado: str, linea: float | None) -> dict:
    e = proximo(proximos, mejor["nombre"])
    ap = {"partido": e, "cuota": None, "casa": "", "linea": linea, "nota": ""}
    if not e:
        ap["nota"] = "Sin partido programado en el circuito por ahora."
        return ap
    torneo = " · ".join(x for x in (e["torneo"], e["ronda"]) if x)
    ap.update(prox_txt=f"vs {e['rival']}", fecha_txt=" · ".join(x for x in (ac.fecha_txt(e["fecha"]), torneo) if x),
              texto=texto_apuesta(mercado, mejor["nombre"], linea),
              nota="ESPN no publica cuotas de tenis: compara la de tu casa con la cuota mínima con valor a favor.")
    return ac.cerrar_apuesta(ap, mejor["hits"], mejor["n"], None)


# ================================================================ vista
def _fichas(ev: dict, mercado: str) -> str:
    mk = MERCADOS[mercado]
    items = []
    for f, v, ok in zip(ev["rows"], ev["vals"], ev["oks"]):
        tip = f"{f['fecha_txt']} · vs {f['rival']} · {f['marcador']} · {f['torneo']}"
        txt = ("✓" if ok else "✗") if mk["tipo"] == "sino" else (signo(v) if mk["tipo"] == "hand" else ac.n(v, 0))
        items.append((txt, ok, tip))
    return ac.fichas(items)


def _frase(mercado: str, linea) -> str:
    mk = MERCADOS[mercado]
    if mk["tipo"] == "sino":
        return mk["unidad"]
    if mk["tipo"] == "hand":
        return f"partidos seguidos cubriendo {signo(linea)} games"
    return f"partidos seguidos con {'más' if mk['sentido'] == 'mas' else 'menos'} de {ac.n(linea)} {mk['unidad']}"


_K_TIPO = "aten_tipo"


@st.dialog("Analizar rachas de tenis", width="large")
def dialogo() -> None:
    """Menú del botón «Analizar rachas»: circuito, superficie, línea y partidos a revisar."""
    st.markdown('<div class="af-dlg-intro">Elige qué racha quieres encontrar. ScoreLine revisa a los tenistas activos del '
                'top 150, te muestra el que mejor la cumple y su próximo partido con la cuota desde la que conviene.</div>',
                unsafe_allow_html=True)
    previo = st.session_state.get("aten_busqueda") or {}
    c1, c2 = st.columns(2)
    tour = c1.segmented_control("Circuito", CIRCUITOS, default=previo.get("tour", "ATP"), key="aten_tour") or "ATP"
    sup = c2.selectbox("Superficie", list(SUPERFICIES), format_func=SUPERFICIES.get,
                       index=list(SUPERFICIES).index(previo.get("sup", "")), key="aten_sup")
    if st.session_state.get(_K_TIPO) not in MERCADOS:
        st.session_state[_K_TIPO] = previo.get("mercado") if previo.get("mercado") in MERCADOS else "gana"
    mercado = st.session_state[_K_TIPO]
    import analizar_futbol as af
    st.markdown(f"<style>{af.css_menu('aten')}</style>", unsafe_allow_html=True)
    ac.selector("aten", _K_TIPO, [(c, MERCADOS[c]["etiqueta"]) for c in SUELTOS],
                [(g, [(c, MERCADOS[c]["etiqueta"]) for c in cs]) for g, cs in GRUPOS.items()], mercado,
                lambda c: MERCADOS[c].get("corto", ""), titulo="¿Qué racha buscas?")
    mk = MERCADOS[mercado]
    linea = None
    if mk["tipo"] == "hand":
        linea = st.number_input("Hándicap de games del jugador", min_value=-12.5, max_value=12.5, value=mk["linea"], step=1.0,
                                format="%+.1f", key="aten_hand")
        st.caption("−3,5 = gana por 4 games o más en total · +2,5 = puede perder por hasta 2 games.")
    elif mk["tipo"] == "num":
        linea = st.number_input(f"Línea ({mk['unidad']})", min_value=0.5, max_value=65.5, value=mk["linea"], step=1.0,
                                format="%.1f", key=f"aten_linea_{mercado}")
    previo_n = previo.get("n") if previo.get("n") in PARTIDOS_OPCIONES else PARTIDOS_DEFECTO
    n = st.segmented_control("Partidos a revisar", PARTIDOS_OPCIONES, default=previo_n, key="aten_n",
                             format_func=lambda x: f"Últimos {x}") or previo_n
    if st.button("🔍 Buscar la mejor racha", type="primary", use_container_width=True, key="aten_buscar"):
        st.session_state["aten_busqueda"] = {"tour": tour, "sup": sup, "mercado": mercado,
                                             "linea": float(linea) if linea is not None else None, "n": int(n)}
        st.rerun()


def resultados(params: dict) -> None:
    import tennis_lineas as tl
    st.markdown(ac.CSS, unsafe_allow_html=True)
    mk = MERCADOS[params["mercado"]]
    try:
        with st.spinner(f"Revisando los partidos del circuito {params['tour']}…"):
            jugadores = tenistas(params["tour"], params.get("sup") or "")
            top = ranking(jugadores, params["mercado"], params.get("linea"), params["n"])
            proximos = proximos_tenis(params["tour"])
            ap = apuesta(top[0], proximos, params["mercado"], params.get("linea")) if top else None
    except Exception:  # noqa: BLE001
        st.warning("No pudimos leer los datos de tenis ahora mismo. Intenta de nuevo en un momento.")
        return
    if not top:
        st.info("No hay suficientes partidos con ese filtro para buscar la racha.")
        return
    try:
        fotos = tl.foto_tenistas([r["nombre"] for r in top[:10]])
    except Exception:  # noqa: BLE001
        fotos = {}
    mejor = top[0]
    sup_txt = f" · {SUPERFICIES[params['sup']].lower()}" if params.get("sup") else ""
    rank = f" · n.º {mejor['rank']}" if mejor.get("rank") else ""
    stats = ("Ganó " + f"{sum(1 for f in mejor['rows'] if (f.get('gana') or 0) > 0)} de {mejor['n']}" if mk["tipo"] == "sino"
             else (f"Diferencia media {signo(round(mejor['prom'], 1))} games" if mk["tipo"] == "hand"
                   else f"Promedio {ac.n(mejor['prom'])} {mk['unidad']}"))
    st.markdown(ac.tarjeta(f"{mk['etiqueta']} · {params['tour']}{sup_txt}", fotos.get(mejor["nombre"], ""),
                           f"{mejor['nombre']}{rank}", _frase(params["mercado"], params.get("linea")), mejor, stats,
                           _fichas(mejor, params["mercado"]), ac.bloque_apuesta(ap), foto=True), unsafe_allow_html=True)
    st.markdown(f'<div class="af-sub">Ranking · {params["tour"]}{_esc_sup(params)} · últimos {params["n"]} partidos</div>',
                unsafe_allow_html=True)
    filas = []
    for r in top[:10]:
        e = proximo(proximos, r["nombre"])
        filas.append({"img": fotos.get(r["nombre"], ""), "nombre": r["nombre"], "racha": r["racha"], "hits": r["hits"],
                      "n": r["n"], "prom_txt": (f"{round(100 * r['hits'] / r['n'])}%" if mk["tipo"] == "sino"
                                                else signo(round(r["prom"], 1)) if mk["tipo"] == "hand" else ac.n(r["prom"])),
                      "prox": f"vs {e['rival']}" if e else "—"})
    st.markdown(ac.tabla(filas, "Tenista", "Prom." if mk["tipo"] != "sino" else "%", foto=True), unsafe_allow_html=True)
    st.markdown(ac.PIE, unsafe_allow_html=True)


def _esc_sup(params: dict) -> str:
    return f" · {SUPERFICIES[params['sup']].lower()}" if params.get("sup") else ""
