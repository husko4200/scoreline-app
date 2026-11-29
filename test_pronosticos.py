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
