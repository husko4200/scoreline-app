"""Página Favoritos: búsqueda sin tildes ni signos y sugerencias con los que juegan hoy primero."""
import favoritos_pagina as fp


def _it(tipo, ident, nombre, extra=""):
    return {"tipo": tipo, "id": ident, "n": nombre, "s": "", "img": "", "busca": fp._norm(f"{nombre} {extra}")}


FUTBOL = [_it("futbol", "chi.1:1", "Colo-Colo"), _it("futbol", "chi.1:2", "Universidad de Chile"),
          _it("futbol", "chi.1:3", "Universidad Católica"), _it("futbol", "esp.1:83", "Barcelona", "FC Barcelona BAR")]


def test_buscar_ignora_tildes_mayusculas_y_signos():
    assert [x["n"] for x in fp.buscar(FUTBOL, "colo colo")] == ["Colo-Colo"]
    assert [x["n"] for x in fp.buscar(FUTBOL, "CATOLICA")] == ["Universidad Católica"]
    assert fp.buscar(FUTBOL, "   ") == []


def test_buscar_pone_primero_lo_que_empieza_por_lo_escrito():
    items = [_it("futbol", "1", "Barracas Central"), _it("futbol", "2", "Racing Club")]
    assert [x["id"] for x in fp.buscar(items, "rac")] == ["2", "1"]           # «Racing» empieza así; «Barracas» solo lo contiene


def test_sugerencias_con_los_que_juegan_hoy_primero():
    nba = [_it("equipos", "1", "Atlanta Hawks"), _it("equipos", "2", "Sacramento Kings"),
           _it("jugadores", "9", "LeBron James")]
    sug = fp.sugerencias("NBA", nba, ["Kings", "Timberwolves"])               # Inicio usa nombres cortos
    assert [x["n"] for x in sug] == ["Sacramento Kings", "Atlanta Hawks"]   # sin jugadores en las sugerencias


def test_sugerencias_de_tenis_intercalan_atp_y_wta():
    tenis = [_it("tenis", "ATP:A", "A"), _it("tenis", "ATP:B", "B"), _it("tenis", "WTA:C", "C"), _it("tenis", "WTA:D", "D")]
    assert [x["id"] for x in fp.sugerencias("Tenis", tenis, [])] == ["ATP:A", "WTA:C", "ATP:B", "WTA:D"]


def test_buscar_por_palabras_en_cualquier_orden_y_con_nombre_de_pila():
    tenis = [_it("tenis", "ATP:Sinner J.", "Sinner J."), _it("tenis", "ATP:Alcaraz C.", "Alcaraz C."),
             _it("tenis", "ATP:Cerundolo F.", "Cerundolo F.")]
    assert [x["id"] for x in fp.buscar(tenis, "Jannik Sinner")] == ["ATP:Sinner J."]
    assert [x["id"] for x in fp.buscar(tenis, "carlos alcaraz")] == ["ATP:Alcaraz C."]
    assert fp.buscar(tenis, "carlos") == []                                  # una inicial sola no basta
    assert [x["n"] for x in fp.buscar(FUTBOL, "chile universidad")] == ["Universidad de Chile"]


def test_buscar_perdona_erratas():
    nba = [_it("jugadores", "1966", "LeBron James"), _it("equipos", "2", "Boston Celtics")]
    assert [x["id"] for x in fp.buscar(nba, "lebrom")] == ["1966"]
    assert [x["n"] for x in fp.buscar(FUTBOL, "barcelna")] == ["Barcelona"]


_ESPN = [
    {"uid": "s:600~a:362150", "displayName": "Lamine Yamal", "description": "LALIGA", "subtitle": "Barcelona",
     "defaultLeagueSlug": "esp.1", "sport": "soccer"},
    {"uid": "s:600~t:83", "displayName": "Barcelona", "subtitle": "LALIGA", "defaultLeagueSlug": "esp.1", "sport": "soccer",
     "image": {"default": "https://x/83.png"}},
    {"uid": "s:40~l:41~a:5108101", "displayName": "Lamine Niang", "defaultLeagueSlug": "mens-college-basketball",
     "sport": "basketball"},
    {"uid": "s:40~l:46~a:1966", "displayName": "LeBron James", "subtitle": "Los Angeles Lakers", "defaultLeagueSlug": "nba",
     "sport": "basketball"},
    {"uid": "s:850~l:851~a:3623", "displayName": "Jannik Sinner", "defaultLeagueSlug": "atp", "sport": "tennis"},
    {"uid": "s:850~l:851~a:9999", "displayName": "Joao Fonseca", "defaultLeagueSlug": "atp", "sport": "tennis"},
]


def test_espn_suma_jugadores_de_futbol_y_filtra_por_deporte():
    futbol = fp.desde_espn("Fútbol", _ESPN)
    assert [(x["tipo"], x["id"]) for x in futbol] == [("futbol_jug", "362150"), ("futbol", "esp.1:83")]
    nba = fp.desde_espn("NBA", _ESPN)                                         # sin universitarios
    assert [(x["tipo"], x["id"], x["s"]) for x in nba] == [("jugadores", "1966", "Jugador · Los Angeles Lakers")]


def test_combinar_no_repite_y_usa_la_version_del_catalogo():
    res = fp.combinar("Fútbol", [], fp.desde_espn("Fútbol", _ESPN), FUTBOL)
    assert [x["id"] for x in res] == ["362150", "esp.1:83"] and res[1] is FUTBOL[3]
    tenis = [_it("tenis", "ATP:Sinner J.", "Sinner J.")]
    res = fp.combinar("Tenis", tenis, fp.desde_espn("Tenis", _ESPN), tenis)
    assert [x["id"] for x in res] == ["ATP:Sinner J.", "ATP:Joao Fonseca"]
