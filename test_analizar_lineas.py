import analizar_nba as an
import analizar_tenis as at


# ---------------------------------------------------------------- NBA
def _row(gf, gc, pts=None, pts_rv=None, local=True, rival="R"):
    return {"id": f"{gf}-{gc}", "fecha": "2026-11-01", "rival": {"id": rival, "corto": rival}, "local": local,
            "gf": gf, "gc": gc, "yo": {"PTS": pts if pts is not None else gf, "PT1": 55}, "rv": {"PTS": pts_rv if pts_rv is not None else gc, "PT1": 50}}


def test_hándicap_y_total_del_partido():
    rows = [_row(100, 110), _row(120, 100), _row(115, 108), _row(118, 110), _row(121, 109)]
    ev = an.evaluar(rows, "hand", -4.5, 8)                    # gana por 5 o más
    assert ev["oks"] == [False, True, True, True, True] and ev["racha"] == 4
    ev = an.evaluar(rows, "tot_mas", 226.5, 8)                # 210, 220, 223, 228, 230
    assert ev["oks"] == [False, False, False, True, True] and ev["racha"] == 2
    ev = an.evaluar(rows, "gana", None, 8)
    assert ev["racha"] == 4 and ev["hits"] == 4


_ODDS = {"provider": {"name": "DraftKings"},
         "moneyline": {"home": {"close": {"odds": "-154"}}, "away": {"close": {"odds": "+130"}}},
         "pointSpread": {"home": {"close": {"line": "-2.5", "odds": "-120"}}, "away": {"close": {"line": "+2.5", "odds": "-101"}}},
         "total": {"over": {"close": {"line": "o215.5", "odds": "-113"}}, "under": {"close": {"line": "u215.5", "odds": "-107"}}}}


def test_lee_las_cuotas_del_partido():
    cu = an.cuotas(_ODDS)
    assert cu["casa"] == "DraftKings" and cu["ml"]["away"] == 2.3 and cu["sp_line"]["home"] == -2.5
    assert cu["tot_line"] == 215.5 and abs(cu["over"] - (1 + 100 / 113)) < 1e-3


def _prop(tipo, dec, linea, atleta=None, equipo=None):
    it = {"type": {"name": tipo}, "odds": {"decimal": {"value": str(dec)}, "total": {"value": str(linea)}}}
    if atleta:
        it["athlete"] = {"$ref": f"http://x/seasons/2027/athletes/{atleta}?lang=en"}
    if equipo:
        it["team"] = {"$ref": f"http://x/seasons/2027/teams/{equipo}?lang=en"}
    return it


def test_lineas_de_la_casa_primero_mas_despues_menos():
    items = [_prop("Total Points", 1.84, 22.5, atleta="9"), _prop("Total Points", 1.93, 22.5, atleta="9"),
             _prop("Points Milestones", 1.5, 25, atleta="9"),                      # otro tipo: no se lee aquí
             _prop("Team Total Points", 1.98, 105.5, equipo="27"), _prop("Team Total Points", 1.84, 105.5, equipo="27"),
             _prop("1st Half Total", 1.98, 110.5), _prop("1st Half Total", 1.84, 110.5),
             _prop("Total Rebounds", 1.9, 8.5, atleta="7")]                         # sin su pareja: no se usa
    pr = an.props(items)
    assert pr[("Total Points", "9")] == {"linea": 22.5, "mas": 1.84, "menos": 1.93}
    assert pr[("Team Total Points", "27")]["menos"] == 1.84 and pr[("1st Half Total", "")]["linea"] == 110.5
    assert ("Total Rebounds", "7") not in pr and not any(t == "Points Milestones" for t, _ in pr)


def _proximo(local_id="A", visita_id="B"):
    return [{"id": "9", "fecha": "2099-01-01T00:00Z", "local": {"id": local_id, "corto": "Loc", "abbr": "LOC", "nombre": "Local", "logo": ""},
             "visita": {"id": visita_id, "corto": "Vis", "abbr": "VIS", "nombre": "Visita", "logo": ""}, "odds": _ODDS}]


def test_equipos_con_la_linea_de_la_casa():
    eqs = {"A": {"eq": {"id": "A"}, "rows": [_row(120, 100)] * 6}, "B": {"eq": {"id": "B"}, "rows": [_row(100, 104)] * 6}}
    hand = an.opciones_equipos("hand", eqs, _proximo(), {}, 8)
    assert [o["texto"] for o in hand] == ["Loc −2,5 (hándicap)", "Vis +2,5 (hándicap)"]   # A cubre 6/6, B 0/6
    assert hand[0]["linea"] == -2.5 and hand[0]["ev"]["hits"] == 6 and hand[1]["ev"]["hits"] == 0
    tot = an.opciones_equipos("tot_mas", eqs, _proximo(), {}, 8)      # 220 y 204 frente a 215,5: los dos equipos juntos
    assert len(tot) == 1 and tot[0]["ev"]["hits"] == 6 and tot[0]["ev"]["n"] == 12 and tot[0]["ev"]["racha"] == 0
    lineas = {"9": {("Team Total Points", "A"): {"linea": 112.5, "mas": 1.9, "menos": 1.9}}}
    eq = an.opciones_equipos("eq_mas", eqs, _proximo(), lineas, 8)    # solo el equipo con línea
    assert [o["nombre"] for o in eq] == ["Local"] and eq[0]["margen"] == 7.5
    ap = an.apuesta(eq[0])
    assert ap["cuota"] == 1.9 and ap["veredicto"] in ("rentable", "ajustada", "no") and 0 < ap["prob"] < 1


def test_jugadores_ordenados_por_aciertos_rendimiento_y_racha():
    def filas(pts):
        return [{"fecha": f"2026-11-{i:02d}", "MIN": 34, "PTS": p, "REB": 5, "AST": 7, "rival": "BOS", "sede": "Local"}
                for i, p in enumerate(pts, start=1)]
    lineas = {"9": {("Total Points", "1"): {"linea": 24.5, "mas": 1.9, "menos": 1.9},
                    ("Total Points", "2"): {"linea": 24.5, "mas": 1.9, "menos": 1.9},
                    ("Total Points", "3"): {"linea": 9.5, "mas": 1.9, "menos": 1.9}}}
    info = {"1": {"nombre": "Uno", "equipo": "LOC"}, "2": {"nombre": "Dos", "equipo": "VIS"}, "3": {"nombre": "Tres", "equipo": "LOC"}}
    regs = {"1": filas([30, 28, 26, 31, 29]), "2": filas([20, 30, 31, 32, 33]), "3": filas([8, 9, 8, 7, 9])}
    assert an.jugadores_con_linea("PTS", _proximo(), lineas) == ["1", "2", "3"]
    mas = an.opciones_jugadores("PTS", "mas", _proximo(), lineas, info, regs, 10)
    assert [o["nombre"] for o in mas] == ["Uno", "Dos", "Tres"]      # 5/5, después 4/5 y al final 0/5
    assert mas[0]["sub"] == "LOC vs Vis" and mas[1]["sub"] == "VIS @ Loc"
    menos = an.opciones_jugadores("PTS", "menos", _proximo(), lineas, info, regs, 10)
    assert menos[0]["nombre"] == "Tres" and menos[0]["ev"]["racha"] == 5
    assert an.evaluar_jugador(regs["1"], "PRA", "mas", 35.5, 8)["racha"] == 5    # 42, 40, 38, 43, 41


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


def test_tenis_mercados_nuevos_desde_el_marcador():
    f = {"marcador": "6-7 6-3 7-5", "decisivo": 1.0, "hay_tb": 1.0, "gtot": 34}
    ex = at.metricas_extra(f)
    assert ex["pierde_1s"] == 1.0 and ex["tb_1s"] == 1.0 and ex["gana_2s"] == 1.0 and ex["pierde_2s"] == -1.0
    assert ex["no_decisivo"] == -1.0 and ex["no_tb"] == -1.0 and ex["par"] == 1.0 and ex["impar"] == -1.0
    assert at.metricas_extra({"marcador": ""}) == {}
    filas = [dict(f, **at.metricas_extra(f)) for f in (
        {"marcador": "6-4 6-4", "decisivo": -1.0, "hay_tb": -1.0, "gtot": 20},
        {"marcador": "3-6 7-6 6-2", "decisivo": 1.0, "hay_tb": 1.0, "gtot": 30},
        {"marcador": "2-6 6-4 6-3", "decisivo": 1.0, "hay_tb": -1.0, "gtot": 27},
        {"marcador": "4-6 6-1 6-4", "decisivo": 1.0, "hay_tb": -1.0, "gtot": 27})]
    assert at.evaluar(filas, "pierde_1s", None, 8)["racha"] == 3 and at.evaluar(filas, "impar", None, 8)["racha"] == 2


def test_tenis_cada_mercado_una_vez_en_el_menu():
    en_menu = list(at.SUELTOS) + [c for cs in at.GRUPOS.values() for c in cs]
    assert sorted(en_menu) == sorted(at.MERCADOS) and len(en_menu) == len(set(en_menu))
    assert all(at.MERCADOS[c].get("corto") for cs in at.GRUPOS.values() for c in cs)
    assert at.texto_apuesta("remonta", "Sinner", None) == "Sinner pierde el 1.er set y gana el partido"
    assert at.texto_apuesta("gana_algun", "Sinner", None) == "Sinner gana al menos un set (+1,5 sets)"
