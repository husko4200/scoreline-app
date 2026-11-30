"""Líderes y rachas de la temporada: lectura de los líderes NBA, las rachas de los equipos y los goleadores."""
import lideres as li


def test_lideres_nba_de_una_categoria():
    js = {"leaders": {"categories": [
        {"name": "reboundsPerGame", "leaders": [{"displayValue": "13.6", "athlete": {"id": "1", "displayName": "D. Sabonis"},
                                                 "team": {"displayName": "Sacramento Kings"}}]},
        {"name": "pointsPerGame", "leaders": [
            {"displayValue": "36.4", "athlete": {"id": "3945274", "displayName": "Luka Doncic", "headshot": {"href": "h.png"}},
             "team": {"displayName": "Los Angeles Lakers"}},
            {"displayValue": "31.0", "athlete": {"id": "2", "displayName": "Otro"}, "team": {"abbreviation": "OKC"}}]}]}}
    filas = li.lideres_nba(js, "pointsPerGame")
    assert [f["nombre"] for f in filas] == ["Luka Doncic", "Otro"] and filas[0]["valor"] == "36,4"
    assert filas[0]["img"] == "h.png" and filas[1]["img"].endswith("/full/2.png") and filas[1]["equipo"] == "OKC"
    assert li.lideres_nba(js, "blocksPerGame") == []


def test_rachas_de_los_equipos_de_mas_victorias_a_mas_derrotas():
    def eq(nombre, racha, g, p):
        return {"team": {"displayName": nombre}, "stats": [{"name": "streak", "displayValue": racha},
                                                           {"name": "wins", "value": g}, {"name": "losses", "value": p},
                                                           {"name": "differential", "value": 1.5}]}
    js = {"children": [{"standings": {"entries": [eq("A", "L3", 5, 10), eq("B", "W5", 12, 3)]}},
                       {"standings": {"entries": [eq("C", "W1", 9, 6), eq("D", "", 7, 7)]}}]}
    filas = li.rachas_equipos(js)
    assert [(f["nombre"], f["racha"]) for f in filas] == [("B", 5), ("C", 1), ("D", 0), ("A", -3)]
    assert li.racha_num("W12") == 12 and li.racha_num("L2") == -2 and li.racha_num(None) == 0
    html = li.tabla_rachas_html(filas)
    assert "5 victorias" in html and "3 derrotas" in html and "1 victoria<" in html and "12-3" in html


def test_goleadores_con_partidos_y_escudo():
    js = {"stats": [{"name": "goalsLeaders", "leaders": [
        {"displayValue": "Matches: 13, Goals: 18", "value": 18.0,
         "athlete": {"displayName": "Raphinha", "team": {"displayName": "Barcelona", "logos": [{"href": "bar.png"}]}}}]}]}
    filas = li.goleadores(js, "goalsLeaders")
    assert filas == [{"nombre": "Raphinha", "equipo": "Barcelona", "img": "bar.png", "valor": "18", "partidos": 13}]
    assert li.goleadores(js, "assistsLeaders") == []
