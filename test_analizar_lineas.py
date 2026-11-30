import analizar_nba as an
import analizar_tenis as at


# ---------------------------------------------------------------- NBA
def _row(gf, gc, pts=None, pts_rv=None, local=True, rival="R"):
    return {"id": f"{gf}-{gc}", "fecha": "2026-11-01", "rival": {"id": rival, "corto": rival}, "local": local,
            "gf": gf, "gc": gc, "yo": {"PTS": pts if pts is not None else gf, "PT1": 55}, "rv": {"PTS": pts_rv if pts_rv is not None else gc, "PT1": 50}}


def test_hándicap_y_total_del_partido():
    rows = [_row(100, 110), _row(120, 100), _row(115, 108), _row(118, 110), _row(121, 109)]
    ev = an.evaluar(rows, "hand", "equipo", -4.5, 8)          # gana por 5 o más
    assert ev["oks"] == [False, True, True, True, True] and ev["racha"] == 4
    ev = an.evaluar(rows, "pts_mas", "partido", 226.5, 8)     # 210, 220, 223, 228, 230
    assert ev["oks"] == [False, False, False, True, True] and ev["racha"] == 2
    ev = an.evaluar(rows, "gana", "equipo", None, 8)
    assert ev["racha"] == 4 and ev["hits"] == 4


def test_ranking_ordena_por_racha_y_luego_por_aciertos():
    eqs = {"A": {"eq": {"id": "A"}, "rows": [_row(110, 100)] * 5},
           "B": {"eq": {"id": "B"}, "rows": [_row(90, 100)] + [_row(110, 100)] * 4}}
    top = an.ranking(eqs, "gana", "equipo", None, 8)
    assert [t["tid"] for t in top] == ["A", "B"]


_ODDS = {"provider": {"name": "DraftKings"},
         "moneyline": {"home": {"close": {"odds": "-154"}}, "away": {"close": {"odds": "+130"}}},
         "pointSpread": {"home": {"close": {"line": "-2.5", "odds": "-120"}}, "away": {"close": {"line": "+2.5", "odds": "-101"}}},
         "total": {"over": {"close": {"line": "o215.5", "odds": "-113"}}, "under": {"close": {"line": "u215.5", "odds": "-107"}}}}


def test_lee_las_cuotas_del_partido():
    cu = an.cuotas(_ODDS)
    assert cu["casa"] == "DraftKings" and cu["ml"]["away"] == 2.3 and cu["sp_line"]["home"] == -2.5
    assert cu["tot_line"] == 215.5 and abs(cu["over"] - (1 + 100 / 113)) < 1e-3


def _proximo(local_id="A", visita_id="B"):
    return [{"id": "9", "fecha": "2099-01-01T00:00Z", "local": {"id": local_id, "corto": "Loc", "abbr": "LOC"},
             "visita": {"id": visita_id, "corto": "Vis", "abbr": "VIS"}, "odds": _ODDS}]


def test_apuesta_usa_la_linea_de_la_casa_y_avisa():
    eqs = {"A": {"eq": {"id": "A", "corto": "Loc"}, "rows": [_row(120, 100)] * 6}}
    mejor = an.ranking(eqs, "hand", "equipo", -4.5, 8)[0]
    ap = an.apuesta_equipo(mejor, eqs, _proximo(), "hand", "equipo", -4.5, 8)
    assert ap["linea"] == -2.5 and ap["cuota"] == round(1 + 100 / 120, 3) and "−2,5" in ap["nota"]
    assert ap["texto"] == "Loc −2,5 (hándicap)" and ap["veredicto"] in ("rentable", "ajustada", "no")
    ap = an.apuesta_equipo(an.ranking(eqs, "pts_mas", "partido", 226.5, 8)[0], eqs, _proximo(), "pts_mas", "partido", 226.5, 8)
    assert ap["linea"] == 215.5 and ap["texto"] == "Más de 215,5 puntos en el partido"


def test_jugador_mas_de_usa_el_milestone_y_menos_de_no():
    filas = [{"fecha": f"2026-11-0{i}", "MIN": 34, "PTS": p, "REB": 5, "AST": 7, "rival": "BOS", "sede": "Local"}
             for i, p in enumerate([30, 28, 26, 31, 29], start=1)]
    jug = {"id": "123", "nombre": "Jugador", "equipo": "LOC", "foto": "", "filas": filas}
    mejor = an.ranking_jugadores([jug], "PTS", "mas", 24.5, 8)[0]
    assert mejor["racha"] == 5
    ap = an.apuesta_jugador(mejor, _proximo(), "PTS", "mas", 24.5, cuotas_props={("Points Milestones", "123", 25): 1.5})
    assert ap["cuota"] == 1.5 and ap["casa"] == "DraftKings" and 0 < ap["prob"] < 1
    pra = an.evaluar_jugador(filas, "PRA", "mas", 35.5, 8)    # 42, 40, 38, 43, 41
    assert pra["racha"] == 5
    menos = an.apuesta_jugador(mejor, _proximo(), "PTS", "menos", 24.5, cuotas_props={})
    assert menos["cuota"] is None and menos["minima"] > 1


# ---------------------------------------------------------------- Tenis
def _fila(gana, gtot, gm, tb=0):
    return {"fecha_txt": "01/11", "rival": "X", "marcador": "6-4 6-4", "torneo": "T", "gana": gana,
            "gana_1s": 1.0 if gana else -1.0, "gtot": gtot, "gm": gm, "hay_tb": 1.0 if tb else -1.0, "gana": 1.0 if gana else -1.0}


def test_tenis_mercados_sino_numero_y_handicap():
    filas = [_fila(False, 18, -4), _fila(True, 24, 4, tb=1), _fila(True, 26, 2, tb=1), _fila(True, 23, 5, tb=1)]
    assert at.evaluar(filas, "gana", None, 8)["racha"] == 3
    assert at.evaluar(filas, "gtot_mas", 22.5, 8)["racha"] == 3
    assert at.evaluar(filas, "hc_games", -3.5, 8)["oks"] == [False, True, False, True]
    assert at.evaluar(filas, "hay_tb", None, 8)["racha"] == 3


def test_tenis_mismo_jugador_y_texto():
    assert at.mismo_jugador("Carlos Alcaraz", "Carlos Alcaraz Garfia")
    assert at.mismo_jugador("C. Alcaraz", "Carlos Alcaraz")
    assert not at.mismo_jugador("Jannik Sinner", "Jack Sock")
    assert at.texto_apuesta("hc_games", "Alcaraz", -3.5) == "Alcaraz −3,5 games (hándicap)"
    assert at.texto_apuesta("gtot_mas", "Alcaraz", 22.5) == "Más de 22,5 games en el partido"
    prox = [{"jugadores": ["Carlos Alcaraz", "Jannik Sinner"], "fecha": "2099-01-01T00:00Z", "torneo": "Final", "ronda": "F"}]
    ap = at.apuesta({"nombre": "Jannik Sinner", "hits": 6, "n": 8}, prox, "gana", None)
    assert ap["prox_txt"] == "vs Carlos Alcaraz" and ap["cuota"] is None and abs(ap["prob"] - 0.7) < 1e-9
