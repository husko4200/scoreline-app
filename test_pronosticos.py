import pronosticos as pr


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
    assert pr.lineas_previas(dict(_m("9", "pre", "LAL -4.5", deporte="🏀 NBA"), cuotas=_CUOTAS)) is None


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
