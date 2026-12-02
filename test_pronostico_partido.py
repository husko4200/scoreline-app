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


def test_panel_gratis_no_filtra_marcadores_y_marca_voto(monkeypatch):
    import planes
    m = _m()
    r = pp.calcular(m)
    sin_promo = pp.panel_html(m, r, "X", es_pro=False)
    assert "pp-blur" not in sin_promo and "✦ Pro" not in sin_promo and "Más de 2,5 goles</span>" not in sin_promo
    monkeypatch.setattr(planes, "PROMOCIONAR_PRO", True)
    gratis = pp.panel_html(m, r, "X", es_pro=False)
    assert "pp-blur" in gratis and "Más de 2,5 goles</span>" not in gratis
    assert "Vas contra la corriente" in gratis and "al empate" in gratis and "Tu voto" in gratis
    pro = pp.panel_html(m, r, "1", es_pro=True)
    assert "Más de 2,5 goles" in pro and "Coincides con ScoreLine" in pro and "pp-blur" not in pro
    assert pp.cuota_justa(0.5) == "2,00"


# ---------------------------------------------------------------- cuotas reales de la casa
def _odds_espn(vivo=True):
    fase = lambda pre, cur: {"close": {"odds": pre}, **({"current": {"odds": cur}} if vivo else {})}  # noqa: E731
    return {"provider": {"name": "DraftKings"},
            "moneyline": {"home": fase("+105", "+620"), "draw": fase("+270", "+265"), "away": fase("+240", "-192")},
            "total": {"over": {"close": {"line": "o2.5", "odds": "-160"}}, "under": {"close": {"line": "u2.5", "odds": "+130"}}}}


def test_americana_a_decimal():
    assert pp._decimal("+105") == 2.05 and pp._decimal("-112") == round(1 + 100 / 112, 3)
    assert pp._decimal("EVEN") == 2.0 and pp._decimal("OFF") is None and pp._decimal(None) is None


def test_lee_cuotas_previas_y_en_vivo_de_espn():
    c = pp.cuotas_de_espn(_odds_espn())
    assert c["casa"] == "DraftKings"
    assert c["pre"]["1"] == 2.05 and c["pre"]["X"] == 3.7 and c["pre"]["2"] == 3.4
    assert c["pre"]["under"] == 2.3 and c["pre"]["linea_ou"] == 2.5
    assert c["vivo"]["1"] == 7.2 and c["vivo"]["X"] == 3.65 and abs(c["vivo"]["2"] - 1.521) < 1e-3
    assert pp.cuotas_de_espn({}) is None and pp.cuotas_de_espn(None) is None
    viejo = {"homeTeamOdds": {"moneyLine": 105}, "awayTeamOdds": {"moneyLine": 240}, "drawOdds": {"moneyLine": 270.0}}
    assert pp.cuotas_de_espn(viejo)["pre"] == {"1": 2.05, "2": 3.4, "X": 3.7}


def test_modelo_en_vivo_calibrado_con_mercado_real():
    """Arsenal 1-2 Man City al 59' (cuotas en vivo reales 7,20 / 3,65 / 1,52 → 13 / 26 / 61 % sin margen)."""
    m = _m("in", "1", "2", "59'")
    m["cuotas"] = pp.cuotas_de_espn(_odds_espn(vivo=False))
    r = pp.calcular(m)
    assert abs(r["p"]["1"] - 0.13) < 0.025 and abs(r["p"]["X"] - 0.256) < 0.025 and abs(r["p"]["2"] - 0.614) < 0.025
    assert "cuotas 1X2 de DraftKings" in r["fuente"]


def test_prepartido_reproduce_las_cuotas_1x2():
    m = _m()
    m["cuotas"] = pp.cuotas_de_espn(_odds_espn(vivo=False))
    r = pp.calcular(m)
    q = pp.sin_margen(m["cuotas"]["pre"], "1X2")
    assert all(abs(r["p"][k] - q[k]) < 1e-4 for k in "1X2")


def test_panel_muestra_cuotas_reales_en_vivo():
    m = _m("in", "1", "2", "59'")
    m["cuotas"] = {"casa": "DraftKings", "pre": None, "vivo": {"1": 7.2, "X": 3.65, "2": 1.52}}
    html = pp.panel_html(m, pp.calcular(m), "1", es_pro=True)
    assert "DraftKings <b>7,20</b>" in html and "<b>3,65</b>" in html and "<b>1,52</b>" in html
    assert "Cuota justa" not in html and "en vivo" in html


def test_panel_sin_cuotas_reales_las_rotula_estimadas_con_margen():
    m = _m("in", "1", "2", "59'")
    r = pp.calcular(m)
    c = pp.cuotas_panel(m, r)
    assert not c["real"] and abs(c["margen"] - 0.08) < 1e-9       # 6 % típico + 2 % en vivo
    assert all(abs(c["c"][k] - 1 / (r["p"][k] * 1.08)) < 1e-9 for k in "1X2")
    html = pp.panel_html(m, r, "1", es_pro=True)
    assert "Cuota est." in html and "Cuotas estimadas" in html


# ---------------------------------------------------------------- línea recomendada (más / menos y hándicap)
def test_mas_de_goles_con_cualquier_linea_y_en_vivo():
    r = pp.calcular(_m())
    assert abs(pp.prob_mas_de(r, 2.5) - r["over25"]) < 1e-5          # 2,5 coincide con el «más de 2,5» del modelo
    assert pp.prob_mas_de(r, 1.5) > pp.prob_mas_de(r, 2.5) > pp.prob_mas_de(r, 3.5)
    vivo = pp.calcular(_m("in", "2", "1", "60'"))
    assert pp.prob_mas_de(vivo, 2.5) == 1.0                          # ya van 3 goles: más de 2,5 está hecho
    assert 0.5 < pp.prob_mas_de(vivo, 3.5) < 0.85                    # falta 1 gol en ~35 min


def test_linea_futbol_dice_mas_o_menos_y_no_llama_handicap_a_la_cuota():
    m = _m()
    filas = pp.lineas(m, pp.calcular(m))
    assert filas[0]["titulo"] == "Ganador · 1X2" and "Hándicap" not in pp.lineas_html(m, pp.calcular(m))
    tot = filas[1]
    assert tot["titulo"] == "Total de goles · línea 2,5"
    assert tot["pick"] in ("Más de 2,5 goles", "Menos de 2,5 goles")
    assert "Más de 2,5:" in tot["detalle"] and "Menos de 2,5:" in tot["detalle"]


def test_linea_futbol_en_vivo_usa_la_linea_actual_y_su_cuota():
    m = _m("in", "1", "1", "48'")
    m["cuotas"] = {"casa": "DraftKings", "pre": {"1": 2.5, "X": 3.4, "2": 2.85},
                   "vivo": {"1": 2.35, "X": 2.6, "2": 4.0, "over": 2.04, "under": 1.81, "linea_ou": 3.5}}
    tot = pp.lineas(m, pp.calcular(m))[1]
    assert tot["titulo"] == "Total de goles · línea 3,5" and tot["pick"] == "Menos de 3,5 goles"
    assert tot["cuota"] == "DraftKings 1,81"


def test_linea_terminada_dice_lo_que_paso():
    m = _m("post", "1", "2")
    filas = pp.lineas(m, pp.calcular(m))
    assert filas[0]["pick"] == "Ganó Man City 1-2"
    assert filas[1]["pick"] == "Se dio Más de 2,5" and filas[1]["prob"] is None


def test_linea_nba_handicap_y_total():
    m = _m(linea="LAL -4.5", total=230.5, deporte="🏀 NBA")
    m["home"].update(nombre="Grizzlies", abrev="MEM")
    m["away"].update(nombre="Lakers", abrev="LAL")
    hand, tot = pp.lineas(m, pp.calcular(m))
    assert hand["titulo"] == "Hándicap de puntos" and hand["pick"] in ("LAL -4,5", "MEM +4,5")
    assert abs(hand["prob"] - 0.5) < 0.02                            # antes del partido la línea está pareja
    assert tot["titulo"] == "Total de puntos · línea 230,5" and tot["pick"] in ("Más de 230,5 puntos", "Menos de 230,5 puntos")
    m2 = dict(m, state="in", hora="2:00 · Cuarto 4")
    m2["home"] = dict(m["home"], score="100")
    m2["away"] = dict(m["away"], score="112")
    hand2 = pp.lineas(m2, pp.calcular(m2))[0]
    assert hand2["pick"] == "LAL -4,5" and hand2["prob"] > 0.9          # LAL gana por 12 a 2 minutos del final


def test_linea_superada_en_vivo_pasa_a_la_siguiente():
    tot = pp.lineas(_m("in", "2", "1", "70'"), pp.calcular(_m("in", "2", "1", "70'")))[1]
    assert tot["titulo"] == "Total de goles · línea 3,5" and 0 < tot["prob"] < 1   # ya no «Más de 2,5 · 100 %»


# ---------------------------------------------------------------- bloque «Línea recomendada»: estado y cuotas de las casas
def test_bloque_dice_si_esta_en_vivo_y_muestra_las_cuotas_de_las_casas():
    m = _m("in", "0", "2", "63'")
    m["cuotas"] = {"casa": "DraftKings", "pre": None, "vivo": {"1": 9.0, "X": 5.0, "2": 1.30}}
    casas = {"vivo": True, "casas": [{"casa": "Betano", "1": 8.5, "X": 5.2, "2": 1.33, "tot": {}, "spread": {}},
                                     {"casa": "bet365", "1": 8.0, "X": 5.0, "2": 1.28, "tot": {}, "spread": {}}]}
    r = pp.calcular(m)
    ganador = pp.lineas(m, r, casas)[0]
    assert ganador["pick"] == "Gana Man City"
    assert ganador["ofertas"] == [("Betano", 1.33), ("DraftKings", 1.30), ("bet365", 1.28)]   # la mejor primero
    html = pp.lineas_html(m, r, casas)
    assert "En vivo · 63&#x27;" in html and "Cuotas en vivo" in html and "es-mejor" in html
    assert html.index("Betano") < html.index("DraftKings") < html.index("bet365")


def test_bloque_antes_del_partido_y_sin_cuotas_lo_dice():
    m = _m()
    html = pp.lineas_html(m, pp.calcular(m))
    assert "Antes del partido · Hoy 17:00" in html
    assert "Ninguna casa publica esta cuota" in html and "estimada" in html   # el ganador lleva la cuota estimada


def test_bloque_terminado_sin_cuotas():
    m = _m("post", "1", "5")
    html = pp.lineas_html(m, pp.calcular(m))
    assert "Final" in html and "Resultado frente a las líneas" in html and "Cuotas" not in html


def test_barra_no_dibuja_tramos_de_cero_y_la_visita_tiene_su_color():
    m = _m("post", "1", "5")
    html = pp.barra_html(m, pp.calcular(m))
    assert 'class="sl-prob-away" style="width:100.0%"' in html
    assert "sl-prob-home" not in html.split("sl-prob-bar")[1] and "sl-prob-draw" not in html.split("sl-prob-bar")[1]
