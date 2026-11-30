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
