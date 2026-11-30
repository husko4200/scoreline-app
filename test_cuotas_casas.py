"""Cuotas de varias casas (The Odds API): emparejar el partido y leer 1X2, totales y hándicap, sin red."""
import cuotas_casas as cc


def test_mismo_equipo_con_nombres_distintos_pero_no_confunde_rivales():
    assert cc.mismo_equipo("U. de Chile", "Universidad de Chile")
    assert cc.mismo_equipo("Man City", "Manchester City")
    assert cc.mismo_equipo("LA Clippers", "Los Angeles Clippers")
    assert cc.mismo_equipo("Colo-Colo", "Colo Colo")
    assert cc.mismo_equipo("Brighton & Hove Albion", "Brighton and Hove Albion")
    assert not cc.mismo_equipo("Universidad Católica", "Universidad de Chile")
    assert not cc.mismo_equipo("Manchester City", "Manchester United")
    assert not cc.mismo_equipo("Real Madrid", "Atlético Madrid")


EVENTO = {
    "home_team": "Universidad de Chile", "away_team": "Deportes Concepcion", "commence_time": "2026-11-29T20:00:00Z",
    "bookmakers": [
        {"title": "Betano", "last_update": "2026-11-29T21:10:00Z", "markets": [
            {"key": "h2h", "outcomes": [{"name": "Universidad de Chile", "price": 1.05}, {"name": "Deportes Concepcion", "price": 21},
                                        {"name": "Draw", "price": 9.5}]},
            {"key": "totals", "outcomes": [{"name": "Over", "point": 4.5, "price": 1.30}, {"name": "Under", "point": 4.5, "price": 3.40}]}]},
        {"title": "bet365", "last_update": "2026-11-29T21:11:00Z", "markets": [
            {"key": "h2h", "outcomes": [{"name": "Universidad de Chile", "price": 1.04}, {"name": "Deportes Concepcion", "price": 19},
                                        {"name": "Draw", "price": 10}]},
            {"key": "totals", "outcomes": [{"name": "Over", "point": 5.5, "price": 2.1}, {"name": "Under", "point": 5.5, "price": 1.7}]}]},
    ],
}


def test_elige_el_partido_aunque_la_api_tenga_los_equipos_al_reves():
    otro = dict(EVENTO, home_team="Colo Colo", away_team="Everton")
    assert cc.elegir_evento([otro, EVENTO], "Concepción", "U. de Chile", "2026-11-29T20:00Z") is EVENTO
    assert cc.elegir_evento([EVENTO], "Concepción", "U. de Chile", "2026-12-05T20:00Z") is None   # otra fecha


def test_resume_y_ordena_las_ofertas_de_mejor_a_peor():
    r = cc.resumir(EVENTO, "Concepción")                 # nuestro local es Concepción: «1» y «2» se invierten
    assert r["vivo"] is True and r["actualizado"] == "2026-11-29T21:11:00Z"
    assert cc.ofertas(r["casas"], "2") == [("Betano", 1.05), ("bet365", 1.04)]
    assert cc.ofertas(r["casas"], "1") == [("Betano", 21.0), ("bet365", 19.0)]
    assert cc.ofertas(r["casas"], "over", 4.5) == [("Betano", 1.30)]   # solo las casas con esa misma línea
    assert cc.ofertas(r["casas"], "under", 3.5) == []


def test_handicap_nba_solo_con_los_mismos_puntos():
    ev = {"home_team": "Memphis Grizzlies", "away_team": "Los Angeles Lakers", "commence_time": "2099-01-01T00:00:00Z",
          "bookmakers": [{"title": "Pinnacle", "markets": [{"key": "spreads", "outcomes": [
              {"name": "Los Angeles Lakers", "point": -4.5, "price": 1.91}, {"name": "Memphis Grizzlies", "point": 4.5, "price": 1.95}]}]}]}
    r = cc.resumir(ev, "Grizzlies")
    assert r["vivo"] is False
    assert cc.ofertas(r["casas"], "spread2", -4.5) == [("Pinnacle", 1.91)]
    assert cc.ofertas(r["casas"], "spread2", -5.5) == []


def test_sin_clave_no_llama_a_la_api(monkeypatch):
    monkeypatch.delenv("ODDS_API_KEY", raising=False)
    monkeypatch.setattr(cc, "clave", lambda: "")
    assert cc.del_partido({"liga_slug": "chi.1", "deporte": "⚽ Fútbol", "home": {"nombre": "A"}, "away": {"nombre": "B"}}) is None
