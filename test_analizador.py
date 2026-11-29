"""Analizador: cálculo del veredicto, línea sugerida y formato con coma decimal (sin red ni pantalla)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import analizador as az  # noqa: E402
import ficha_equipos as fe  # noqa: E402

PTS = fe.MERCADOS["Puntos del equipo"]
HAND = fe.MERCADOS["Hándicap"]
SERIE = [{"pf": 113, "sede": "away"}, {"pf": 118, "sede": "away"}, {"pf": 104, "sede": "home"},
         {"pf": 109, "sede": "home"}, {"pf": 101, "sede": "away"}]   # del más antiguo al más reciente


def test_veredicto_mas_de():
    c = az.calcular(SERIE, PTS, 111.5, True)
    assert (c["k"], c["n"], c["pct"]) == (2, 5, 40)
    assert c["racha"] == (3, False)                 # los 3 últimos no cumplieron
    assert c["loc"] == 106.5 and round(c["vis"], 1) == 110.7


def test_veredicto_menos_de_es_el_complemento():
    c = az.calcular(SERIE, PTS, 111.5, False)
    assert (c["k"], c["n"]) == (3, 5)


def test_linea_entera_que_empata_no_cuenta():
    c = az.calcular(SERIE, PTS, 109, True)
    assert c["n"] == 4                               # el 109 es empate: queda fuera


def test_handicap_cubre_solo_si_gana_por_mas_de_la_linea():
    serie = [{"margen": 5}, {"margen": -3}, {"margen": 10}]
    assert az.calcular(serie, HAND, -6.5, True)["k"] == 1
    assert az.calcular(serie, HAND, 3.5, True)["k"] == 3   # +3,5: pierde por 3 y aun así cubre


def test_linea_sugerida_siempre_termina_en_media():
    assert az.linea_sugerida([113, 118, 104, 109, 101], PTS) == 109.5
    assert az.linea_sugerida([5, -3, 10], HAND) == -4.5   # mediana 5 → hándicap −4,5


def test_formato_coma_decimal():
    assert az.coma(111.5) == "111,5"
    assert az.coma(12.0) == "12"
    assert az._signo(-6.5) == "−6,5" and az._signo(3.5) == "+3,5"


def test_serie_jugador_queda_en_orden_y_formato_de_equipos(monkeypatch):
    import nba_jugadores as nj
    hist = [  # del más reciente al más antiguo, como lo entrega nba_jugadores
        {"fecha": "2026-11-29", "rival": "PHI", "sede": "Local", "PTS": 21},
        {"fecha": "2026-11-26", "rival": "PHX", "sede": "Local", "PTS": 23},
        {"fecha": "2026-11-24", "rival": "DEN", "sede": "Visita", "PTS": 28},
    ]
    monkeypatch.setattr(nj, "_historial_ordenado", lambda pid, t, p: hist)
    serie = az._serie_jugador("1", (2027,), 2)
    assert [g["PTS"] for g in serie] == [23, 21]               # los 2 últimos, del más antiguo al más reciente
    assert serie[1]["etq"] == "vs PHI" and serie[1]["sede"] == "home"
    c = az.calcular(serie, fe.Mercado(az.MERCADOS_JUGADOR["Puntos"]), 21.5, True)
    assert (c["k"], c["n"]) == (1, 2)


def test_futbol_si_no_muestra_si_y_no_en_las_barras():
    import football_lineas as fl
    m = fl.MERCADOS["Ambos anotan: Sí"]
    serie = [{"btts_si": 1.0, "etq": "vs EVE", "sede": "home"}, {"btts_si": -1.0, "etq": "@ LIV", "sede": "away"}]
    c = az.calcular(serie, m, 0.0, True)
    assert (c["k"], c["n"]) == (1, 2)
    html = az._barras_html(c, m, 0.0)
    assert "<b>Sí</b>" in html and "<b>No</b>" in html


def test_nombres_de_mercado_sin_mas_menos():
    assert az._nombre_mercado("Total de goles del partido (más/menos)") == "Total de goles del partido"


def test_tenis_apellido_en_ambos_formatos():
    assert az._apellido_tenis("Ben Shelton") == "Shelton"
    assert az._apellido_tenis("Sinner J.") == "Sinner"
    assert az._apellido_tenis("De Minaur A.") == "De Minaur"


def test_tenis_mercados_se_convierten_y_separa_ganados_perdidos():
    import tennis_lineas as tl
    m = az._mercado_tenis(tl.MERCADOS["Total de games del partido (más/menos)"])
    assert m.tipo == "over" and m.campo == "gtot"
    assert az._mercado_tenis(tl.MERCADOS["Gana el partido"]).tipo == "ganador"
    assert az._mercado_tenis(tl.MERCADOS["Hándicap de games"]).campo == "gm"
    serie = [{"gtot": 23, "gana": 1.0, "sede": "neutral"}, {"gtot": 17, "gana": -1.0, "sede": "neutral"}]
    c = az.calcular(serie, m, 21.5, True)
    assert (c["k"], c["loc"], c["vis"]) == (1, 23, 17) and c["split"][0] == "Ganados / perdidos"
