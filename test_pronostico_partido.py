import pronostico_partido as pp


def _m(state="pre", hs="-", as_="-", hora="Hoy 17:00", linea="ARS +105", total=2.5, deporte="⚽ Fútbol"):
    return {"id": "1", "state": state, "hora": hora, "deporte": deporte, "liga": "Premier League", "linea_txt": linea,
            "linea_total": total, "home": {"nombre": "Arsenal", "abrev": "ARS", "logo": "", "score": hs},
            "away": {"nombre": "Man City", "abrev": "MNC", "logo": "", "score": as_}}


def test_poisson_suma_uno_y_empate_razonable():
    r = pp.futbol_1x2(1.3, 1.3)
    assert abs(r["1"] + r["X"] + r["2"] - 1) < 1e-9
    assert abs(r["1"] - r["2"]) < 1e-9 and 0.22 < r["X"] < 0.32


def test_reparto_respeta_la_cuota():
    yo, rival = pp.repartir_goles(2.65, 0.46)
    assert abs(yo + rival - 2.65) < 1e-6
    assert abs(pp.futbol_1x2(yo, rival)["1"] - 0.46) < 0.005


def test_prepartido_futbol_usa_la_cuota():
    r = pp.calcular(_m())
    assert abs(r["p"]["1"] - 100 / 205 * 0.95) < 0.01          # ARS +105 → ~46 % para Arsenal
    assert abs(sum(r["p"].values()) - 1) < 1e-9 and r["fav"] == "1"
    assert "cuota ARS +105" in r["fuente"] and len(r["marcadores"]) == 5


def test_en_vivo_no_es_cincuenta_y_cincuenta():
    r = pp.calcular(_m("in", "1", "1", "47'"))
    assert r["p"]["X"] > 0.33 and r["minuto"] == 47
    tarde = pp.calcular(_m("in", "1", "1", "88'"))
    assert tarde["p"]["X"] > 0.7                                    # 1-1 al 88': casi seguro empate
    assert pp.calcular(_m("in", "2", "0", "80'"))["p"]["1"] > 0.9


def test_minuto_y_tiempo_nba():
    assert pp.minuto_futbol("45'+1'") == 46 and pp.minuto_futbol("HT") == 45 and pp.minuto_futbol("Hoy 17:00") is None
    assert pp.jugado_nba("Descanso") == 0.5
    assert abs(pp.jugado_nba("6:00 · Cuarto 3") - 0.625) < 1e-9


def test_nba_handicap_y_proyeccion():
    m = _m(linea="LAL -4.5", total=230.5, deporte="🏀 NBA")
    m["home"].update(nombre="Grizzlies", abrev="MEM")
    m["away"].update(nombre="Lakers", abrev="LAL")
    r = pp.calcular(m)
    assert r["fav"] == "2" and 0.6 < r["p"]["2"] < 0.7 and "X" not in r["p"]
    assert abs(sum(r["proy"]) - 230.5) < 1e-6 and r["proy"][1] - r["proy"][0] == 4.5


def test_terminado_y_veredicto():
    r = pp.calcular(_m("post", "2", "1"))
    assert r["p"]["1"] == 1.0 and r["fav"] == "1"
    html = pp.panel_html(_m("post", "2", "1"), r, "1", es_pro=True)
    assert "Acertaste" in html


def test_panel_gratis_no_filtra_marcadores_y_marca_voto():
    m = _m()
    r = pp.calcular(m)
    gratis = pp.panel_html(m, r, "X", es_pro=False)
    assert "pp-blur" in gratis and "Más de 2,5 goles</span>" not in gratis
    assert "Vas contra la corriente" in gratis and "al empate" in gratis and "Tu voto" in gratis
    pro = pp.panel_html(m, r, "1", es_pro=True)
    assert "Más de 2,5 goles" in pro and "Coincides con ScoreLine" in pro and "pp-blur" not in pro
    assert pp.cuota_justa(0.5) == "2,00"
