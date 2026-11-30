import pytest

import pronosticos as pr


@pytest.fixture(autouse=True)
def _sin_red(monkeypatch):
    monkeypatch.setattr(pr, "promedios_nba", lambda: {})   # los tests no consultan ESPN


def _m(pid, state, linea, hs="-", as_="-", deporte="⚽ Fútbol", liga="Premier League"):
    return {"id": pid, "state": state, "fecha": "2026-11-29T20:00Z", "hora": "20:00", "deporte": deporte, "liga": liga,
            "liga_slug": "eng.1", "linea_txt": linea,
            "home": {"nombre": "Arsenal", "abrev": "ARS", "logo": "", "score": hs},
            "away": {"nombre": "Man City", "abrev": "MNC", "logo": "", "score": as_}}


def test_pick_moneyline_futbol():
    assert pr.calcular_pick(_m("1", "pre", "ARS -220")) == {"tipo": "gana", "lado": "home", "prob": 65}
    assert pr.calcular_pick(_m("1", "pre", "ARS +105"))["tipo"] == "doble"          # ~46%: Arsenal o empate
    sin_fav = pr.calcular_pick(_m("1", "pre", "ARS +300"))
    assert sin_fav["tipo"] == "doble" and sin_fav["lado"] == "away"               # City o empate
    assert pr.calcular_pick(_m("1", "pre", "")) is None
    assert pr.calcular_pick(_m("1", "pre", "XYZ -150")) is None                  # no se sabe a quién nombra


def test_pick_nba_handicap_y_nombre_largo():
    m = _m("2", "pre", "MNC -6.5", deporte="🏀 NBA", liga="NBA")
    assert pr.calcular_pick(m) == {"tipo": "gana", "lado": "away", "prob": 70}
    m2 = _m("3", "pre", "Arsenal -115")
    m2["home"]["nombre"] = "Arsenal"
    assert pr.calcular_pick(m2)["lado"] == "home"


def test_cumple():
    assert pr.cumple({"tipo": "gana", "lado": "home"}, "2", "1") is True
    assert pr.cumple({"tipo": "gana", "lado": "home"}, "1", "1") is False
    assert pr.cumple({"tipo": "doble", "lado": "away"}, "1", "1") is True
    assert pr.cumple({"tipo": "doble", "lado": "away"}, "2", "0") is False
    assert pr.cumple({"tipo": "gana", "lado": "home"}, "-", "-") is None


def test_registra_antes_y_califica_despues_sin_inventar():
    regs = {}
    assert len(pr.actualizar(regs, [_m("1", "pre", "ARS -220")])) == 1
    assert pr.actualizar(regs, [_m("9", "post", "", "3", "0")]) == []           # terminado sin pick previo: no cuenta
    cambios = pr.actualizar(regs, [_m("1", "post", "", "2", "0")])
    assert cambios[0]["estado"] == "cumplido" and cambios[0]["marcador"] == "2-0"
    assert pr.actualizar(regs, [_m("1", "post", "", "2", "0")]) == []           # ya calificado
    res = pr.resumen(regs, "2026-11-29")
    assert res == {"total": 1, "cumplidos": 1, "pct": 100}


def test_filas_bloqueadas_no_filtran_el_pick():
    regs = {}
    partidos = [_m(str(i), "pre", "ARS -220") for i in range(5)]
    pr.actualizar(regs, partidos)
    por_id = {pr._clave(m): m for m in partidos}
    html = pr.tarjeta_html(list(regs.values()), por_id, pr.resumen(regs, "2026-11-29"), es_pro=False)
    assert html.count("Gana Arsenal") == pr.GRATIS_VISIBLES and html.count("Pronóstico Pro") == 2
    muchos = {}
    ps = [_m(str(i), "pre", "ARS -220") for i in range(10)]
    pr.actualizar(muchos, ps)
    corto = pr.tarjeta_html(list(muchos.values()), {pr._clave(m): m for m in ps}, pr.resumen(muchos, "2026-11-29"), es_pro=False)
    assert corto.count("Pronóstico Pro") == pr.GRATIS_VISIBLES
    pro = pr.tarjeta_html(list(regs.values()), por_id, pr.resumen(regs, "2026-11-29"), es_pro=True)
    assert pro.count("Gana Arsenal") == 5 and "Pronóstico Pro" not in pro


_CUOTAS = {"casa": "DraftKings", "pre": {"1": 2.6, "X": 3.4, "2": 2.7, "over": 1.9, "under": 1.95, "linea_ou": 2.5},
           "vivo": {"1": 6.0, "X": 3.1, "2": 1.6, "over": 1.4, "under": 2.9, "linea_ou": 2.5}}


def test_lineas_previas_no_miran_el_marcador_ni_las_cuotas_en_vivo():
    previo = dict(_m("7", "pre", "ARS +160"), cuotas=_CUOTAS, linea_total=2.5)
    en_vivo = dict(_m("7", "in", "ARS +160", "0", "3"), hora="70'", cuotas=_CUOTAS, linea_total=2.5)
    a, b = pr.lineas_previas(previo), pr.lineas_previas(en_vivo)
    assert a == b                                            # mismo resultado con o sin marcador
    assert a["casa"] == "DraftKings" and a["total"]["linea"] == 2.5
    assert a["total"]["cuota"] == (1.9 if a["total"]["mas"] else 1.95)   # cuota REAL previa de esa opción
    assert a["ganador"]["cuota"] == _CUOTAS["pre"][a["ganador"]["lado"]]
    assert pr.lineas_previas(dict(_m("8", "pre", ""), cuotas=None, linea_total=None)) is None


def test_califica_linea():
    menos = {"linea": 2.5, "mas": False}
    assert pr.califica_linea("total", menos, "1", "1") is True
    assert pr.califica_linea("total", menos, "2", "1") is False
    assert pr.califica_linea("total", {"linea": 2.0, "mas": True}, "1", "1") is None      # push
    assert pr.califica_linea("ganador", {"lado": "X"}, "1", "1") is True
    assert pr.califica_linea("ganador", {"lado": "1"}, "0", "1") is False
    assert pr.califica_linea("total", menos, "-", "-") is None


def test_actualizar_guarda_lineas_antes_y_no_despues():
    regs = {}
    pr.actualizar(regs, [dict(_m("10", "pre", "ARS +160"), cuotas=_CUOTAS, linea_total=2.5)])
    assert regs[pr._clave(_m("10", "pre", ""))]["lineas"]["total"]["linea"] == 2.5
    regs2 = {}
    pr.actualizar(regs2, [dict(_m("11", "post", "", "2", "1"), cuotas=None)])
    assert regs2 == {}                                      # terminado sin registro previo: no se inventa


def test_fila_acierto_sin_lineas_en_blanco():
    import expected
    html = expected._fila_acierto("Total de goles · línea 2,5", "Menos de 2,5 goles", 58, None, "", True, "· 2 goles")
    assert "\n" not in html and "sin publicar" in html and "sl-exp-ver ok" in html
    con = expected._fila_acierto("Ganador · 1X2", "Gana Arsenal", 46, 2.6, "DraftKings", False, "")
    assert "2,60" in con and "DraftKings" in con and "sl-exp-ver no" in con


def test_proximos_muestran_mas_o_menos_con_cuota():
    import expected
    m = dict(_m("12", "pre", "ARS +160"), cuotas=_CUOTAS, linea_total=2.5)
    m["home"]["logo"] = m["away"]["logo"] = ""
    filas = expected._filas_proximo(m)
    html = "".join(filas)
    assert len(filas) == 2 and "\n" not in html
    assert ("Más de 2,5 goles" in html) != ("Menos de 2,5 goles" in html)   # una sola dirección, explícita
    lin = pr.lineas_previas(m)
    assert f'{lin["total"]["prob"]}%' in html and "DraftKings" in html     # mismo % y casa que se califica luego
    assert expected._cuota_txt(lin["total"]["cuota"]) in html
    nba = dict(_m("13", "pre", "MNC -4.5", deporte="🏀 NBA", liga="NBA"), linea_total=225.5, cuotas=None)
    html_nba = "".join(expected._filas_proximo(nba))
    assert "Más de 225,5 puntos" in html_nba or "Menos de 225,5 puntos" in html_nba


# ---------------------------------------------------------------- NBA: ganador, total y líneas de jugadores
_CUOTAS_NBA = {"casa": "DraftKings", "pre": {"1": 1.58, "2": 2.45, "over": 1.87, "under": 1.94, "linea_ou": 206.5,
                                             "sp1": 1.88, "linea_sp1": -3.5, "sp2": 1.94, "linea_sp2": 3.5}, "vivo": None}


def _nba(pid="20", state="pre", hs="-", as_="-"):
    m = dict(_m(pid, state, "ARS -3.5" if state == "pre" else "", hs, as_, deporte="🏀 NBA", liga="NBA"),
             liga_slug="nba", linea_total=206.5 if state == "pre" else None, cuotas=_CUOTAS_NBA if state == "pre" else None)
    m["home"] = dict(m["home"], id="8")
    m["away"] = dict(m["away"], id="19")
    return m


def test_lineas_nba_explicitas_con_cuota_y_solo_antes_del_partido(monkeypatch):
    # ataque y defensa de cada equipo: (puntos a favor, puntos en contra)
    monkeypatch.setattr(pr, "promedios_nba", lambda: {"8": (114.0, 108.0), "19": (113.0, 110.0)})
    lin = pr.lineas_previas(_nba())
    assert lin["casa"] == "DraftKings" and lin["ganador"] == {"lado": "1", "prob": lin["ganador"]["prob"], "cuota": 1.58}
    t = lin["total"]
    assert t["linea"] == 206.5 and t["mas"] is True and t["cuota"] == 1.87   # modelo 222,5 > 206,5: Más
    assert t["proy"] == round(206.5 + 0.5 * (222.5 - 206.5)) and 50 < t["prob"] < 80
    monkeypatch.setattr(pr, "promedios_nba", lambda: {"8": (101.0, 99.0), "19": (100.0, 102.0)})
    bajo = pr.lineas_previas(_nba())["total"]
    assert bajo["mas"] is False and bajo["cuota"] == 1.94                     # modelo 201: Menos
    monkeypatch.setattr(pr, "promedios_nba", lambda: {})
    sin = pr.lineas_previas(_nba())["total"]                                  # sin tabla: el mercado sin margen
    assert sin["mas"] is True and sin["prob"] == round(100 * (1 / 1.87) / (1 / 1.87 + 1 / 1.94))
    assert pr.lineas_previas(_nba(state="in", hs="50", as_="40")) is None    # en juego no se elige nada


def _prop(pid, tipo, linea, precio):
    return {"athlete": {"$ref": f"http://x/seasons/2027/athletes/{pid}?lang=en"}, "type": {"name": tipo},
            "odds": {"decimal": {"value": str(precio)}}, "current": {"target": {"value": linea}}}


def test_mercado_props_primero_mas_y_luego_menos():
    items = [_prop("1", "Total Points", 21.5, 1.97), _prop("1", "Total Points", 21.5, 1.81),
             _prop("1", "Points Milestones", 22.0, 1.97),
             _prop("2", "Total Assists", 6.5, 1.70), _prop("2", "Total Assists", 6.5, 2.10),
             _prop("2", "Assists Milestones", 7.0, 2.10),        # el hito «7+» paga como el segundo: orden invertido
             _prop("3", "Total Blocks", 1.5, 1.9), _prop("3", "Total Blocks", 1.5, 1.9)]
    mk = pr.mercado_props(items)
    assert mk[("1", "PTS")] == {"linea": 21.5, "over": 1.97, "under": 1.81}
    assert mk[("2", "AST")] == {"linea": 6.5, "over": 2.10, "under": 1.70}
    assert ("3", "BLK") not in mk and len(mk) == 2


def test_elegir_props_solo_partidos_previos_y_lado_mas_probable():
    cands = {"1": {"nombre": "J. Brunson", "equipo": "NY"}, "2": {"nombre": "K. Towns", "equipo": "NY"}}
    mercado = {("1", "PTS"): {"linea": 25.5, "over": 1.9, "under": 1.9, "casa": "DraftKings"},
               ("1", "AST"): {"linea": 6.5, "over": 1.9, "under": 1.9, "casa": "DraftKings"},
               ("2", "REB"): {"linea": 12.5, "over": 1.9, "under": 1.9, "casa": "DraftKings"},
               ("9", "PTS"): {"linea": 10.5, "over": 1.9, "under": 1.9}}           # no es candidato
    juegos = lambda vals, stat: [{"event": str(i), "fecha": f"2026-11-{i:02d}", "MIN": 30, stat: v}  # noqa: E731
                                 for i, v in enumerate(vals, start=1)]
    logs = {"1": juegos([30, 28, 31, 27, 29, 33, 26, 30, 22, 31], "PTS") + [{"event": "99", "fecha": "2026-11-29",
                                                                              "MIN": 30, "PTS": 0, "AST": 0}],
            "2": juegos([8, 9, 10, 7, 11, 9, 8, 10], "REB") + [{"event": "50", "fecha": "2026-11-20", "MIN": 0, "REB": 0}]}
    for g in logs["1"][:10]:
        g["AST"] = 7
    el = pr.elegir_props(cands, mercado, logs, evento="99", maximo=3)
    assert [(e["pid"], e["stat"], e["mas"]) for e in el[:2]] == [("1", "AST", True), ("2", "REB", False)]
    assert el[0]["hits"] == 10 and el[0]["n"] == 10            # el partido 99 (el de hoy) no cuenta
    assert el[1]["n"] == 8                                     # el partido con 0 minutos no cuenta
    assert el[0]["prob"] == round(100 * (10 + 5 * 0.5) / 15) and el[0]["cuota"] == 1.9
    assert len(el) == 3 and {e["pid"] for e in el[:2]} == {"1", "2"}   # primero uno por jugador
    pocos = pr.elegir_props(cands, mercado, {"1": juegos([30, 31, 32], "PTS")}, evento="99")
    assert pocos == []                                          # menos de 5 partidos: no opina


def test_califica_prop():
    mas = {"stat": "PTS", "linea": 21.5, "mas": True}
    assert pr.califica_prop(mas, {"MIN": "34", "PTS": "25"}) is True
    assert pr.califica_prop(mas, {"MIN": "34", "PTS": "18"}) is False
    assert pr.califica_prop(dict(mas, mas=False), {"MIN": "34", "PTS": "18"}) is True
    assert pr.califica_prop(mas, {"MIN": "0"}) is None and pr.califica_prop(mas, None) is None   # no jugó: anulada


def test_props_se_guardan_antes_y_se_califican_con_el_boxscore(monkeypatch):
    prop = {"pid": "1", "nombre": "J. Brunson", "equipo": "NY", "stat": "PTS", "linea": 25.5, "mas": True, "prob": 64,
            "cuota": 1.9, "casa": "DraftKings", "hits": 9, "n": 15, "prom": 27.0}
    monkeypatch.setattr(pr, "props_previas", lambda m: [dict(prop)] if m["state"] == "pre" else None)
    regs = {}
    pr.actualizar(regs, [_nba("30")])
    assert len(pr.registrar_props(regs, [_nba("30")])) == 1
    reg = regs[pr._clave(_nba("30"))]
    assert reg["props"][0]["linea"] == 25.5 and "ok" not in reg["props"][0]
    assert pr.registrar_props(regs, [_nba("30")]) == []                      # ya guardadas: no se recalculan
    fin = _nba("30", state="post", hs="110", as_="100")
    monkeypatch.setattr(pr, "boxscore_nba", lambda e: {"1": {"MIN": "36", "PTS": "31"}})
    assert len(pr.calificar_props(regs, [fin])) == 1
    assert reg["props"][0]["ok"] is True and reg["props"][0]["real"] == 31 and reg["props_cal"]
    assert pr.calificar_props(regs, [fin]) == []                             # ya calificado
    regs2 = {}
    pr.actualizar(regs2, [_nba("31", state="post", hs="1", as_="2")])
    assert pr.registrar_props(regs2, [_nba("31", state="post", hs="1", as_="2")]) == [] and regs2 == {}


def test_proximos_y_aciertos_nba_muestran_las_mismas_lineas():
    import expected
    m = _nba("40")
    regs = {}
    pr.actualizar(regs, [m])
    reg = regs[pr._clave(m)]
    reg["props"] = [{"pid": "1", "nombre": "J. Brunson", "equipo": "NY", "stat": "PTS", "linea": 25.5, "mas": False,
                     "prob": 61, "cuota": 1.86, "casa": "DraftKings", "hits": 9, "n": 15, "prom": 24.1}]
    filas = expected._filas_proximo(m, reg)
    html = "".join(filas)
    assert len(filas) == 3 and "\n" not in html
    assert "Más de 206,5 puntos" in html and "Gana Arsenal" in html and "Menos de 25,5 pts" in html
    assert "1,87" in html and "1,86" in html and "DraftKings" in html and "headshots/nba/players/full/1.png" in html
    fin = _nba("40", state="post", hs="120", as_="101")
    items = expected._items_linea(fin, reg["lineas"], reg["props"])
    assert [i["pick"] for i in items] == ["Más de 206,5 puntos", "Gana Arsenal", "Menos de 25,5 pts"]
    assert expected._calificar_item(items[0], fin) == (True, "· terminó con 221 pts")
    assert expected._calificar_item(items[2], fin) is None                  # sin boxscore todavía: pendiente
    reg["props"][0].update(ok=False, real=28.0)
    assert expected._calificar_item(items[2], fin) == (False, "· logró 28")


def test_rendimiento_por_dia_deporte_y_racha():
    """Tarjeta «Así acierta ScoreLine» de Inicio: solo calificados de los últimos 7 días."""
    def reg(i, dia, estado, deporte, hora):
        return {"id": f"r{i}", "dia": dia, "fecha": f"{dia}T{hora}", "estado": estado, "deporte": deporte, "liga": ""}
    regs = {r["id"]: r for r in [
        reg(1, "2026-11-22", "cumplido", "🏀 NBA", "20:00"),      # fuera de la ventana (hace 8 días)
        reg(2, "2026-11-27", "fallado", "⚽ Fútbol", "15:00"),
        reg(3, "2026-11-28", "cumplido", "🏀 NBA", "20:00"),
        reg(4, "2026-11-29", "cumplido", "⚽ Fútbol", "12:00"),
        reg(5, "2026-11-29", "cumplido", "🏀 NBA", "21:00"),
        reg(6, "2026-11-29", "pendiente", "🏀 NBA", "23:00"),     # sin calificar: no cuenta
    ]}
    r = pr.rendimiento(regs, "2026-11-29")
    assert [d["dia"] for d in r["dias"]][0] == "2026-11-23" and r["dias"][-1]["dia"] == "2026-11-29"
    assert r["dias"][-1] == {"dia": "2026-11-29", "cumplidos": 2, "fallados": 0}
    assert (r["total"], r["cumplidos"], r["racha"]) == (4, 3, 3)          # racha: 29 (x2) y 28, cortada por el fallo del 27
    assert r["deportes"] == [{"nombre": "NBA", "cumplidos": 2, "total": 2, "pct": 100},
                             {"nombre": "Fútbol", "cumplidos": 1, "total": 2, "pct": 50}]
    assert pr.rendimiento({}, "2026-11-29")["total"] == 0
