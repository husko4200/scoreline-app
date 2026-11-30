import analizar_futbol as af


def _row(gf, gc, yo=None, rv=None, rid="9", fecha="2026-11-01"):
    return {"id": f"e{fecha}{gf}{gc}", "fecha": fecha, "rival": {"id": rid, "corto": "Rival", "nombre": "Rival"},
            "local": True, "gf": gf, "gc": gc, "yo": yo or {}, "rv": rv or {}}


def test_valor_equipo_partido_tarjetas_y_saques_de_puerta():
    r = _row(1, 0, yo={"CO": 6, "AM": 2, "RO": 1, "TI": 10, "TP": 4, "BL": 2},
             rv={"CO": 3, "AM": 1, "TI": 14, "TP": 5, "BL": 3})
    assert af.valor(r, "CO", "equipo") == 6 and af.valor(r, "CO", "partido") == 9
    assert af.valor(r, "TA", "equipo") == 3 and af.valor(r, "TA", "partido") == 4      # roja cuenta como tarjeta
    assert af.valor(r, "SP", "equipo") == 14 - 5 - 3                                  # remates del rival afuera
    assert af.valor(r, "SP", "partido") == (14 - 5 - 3) + (10 - 4 - 2)
    assert af.valor(_row(0, 0, yo={"CO": 4}), "CO", "partido") is None                # falta el dato del rival
    assert af.valor(_row(0, 0), "TA", "equipo") is None


def test_evaluar_racha_actual_aciertos_y_promedio():
    rows = [_row(0, 0, yo={"CO": v}, fecha=f"2026-11-{i:02d}") for i, v in enumerate([7, 3, 5, 6, 8], start=1)]
    ev = af.evaluar(rows, "corn_mas", "equipo", 4.5, 8)
    assert ev["racha"] == 3 and ev["hits"] == 4 and ev["n"] == 5 and ev["prom"] == 29 / 5
    menos = af.evaluar(rows, "corn_menos", "equipo", 5.5, 8)
    assert menos["racha"] == 0 and menos["hits"] == 2
    assert af.evaluar(rows[:3], "corn_mas", "equipo", 4.5, 8) is None                 # menos de 4 partidos con dato
    res = [_row(g, c, fecha=f"2026-10-{i:02d}") for i, (g, c) in enumerate([(0, 0), (0, 1), (2, 0), (3, 1), (1, 0)], start=1)]
    assert af.evaluar(res, "gana", "equipo", None, 8)["racha"] == 3
    assert af.evaluar(res, "pierde", "equipo", None, 8)["racha"] == 0
    assert af.evaluar(res, "gana", "equipo", None, 4)["n"] == 4                       # solo los últimos n
    assert af.evaluar(res, "gana", "equipo", None, 3) is None                         # con menos de 4 no opina


def test_ranking_ordena_por_racha_y_luego_aciertos():
    def eq(tid, vals):
        return {"eq": {"id": tid, "corto": tid, "nombre": tid, "logo": ""},
                "rows": [_row(0, 0, yo={"CO": v}, fecha=f"2026-11-{i:02d}") for i, v in enumerate(vals, start=1)]}
    equipos = {"A": eq("A", [2, 6, 6, 6]), "B": eq("B", [6, 6, 2, 6]), "C": eq("C", [6, 2, 6, 6])}
    assert [r["tid"] for r in af.ranking(equipos, "corn_mas", "equipo", 4.5, 8)] == ["A", "C", "B"]
    menos = af.ranking(equipos, "corn_menos", "equipo", 4.5, 8)
    assert menos[0]["racha"] == 0                                                    # nadie viene con menos de 4,5


def test_probabilidad_valor_esperado_y_veredicto():
    assert af.probabilidad(8, 8) == 9 / 10                                            # Laplace: nunca 100 %
    p = af.probabilidad(6, 8, 0.5)
    assert p == (6 + af.K_MERCADO * 0.5) / (8 + af.K_MERCADO)
    assert af.veredicto(0.10) == "rentable" and af.veredicto(0.0) == "ajustada" and af.veredicto(-0.2) == "no"


def _prop(tipo, linea, precio, equipo=None):
    i = {"type": {"name": tipo}, "current": {"over": {"decimal": precio}, "target": {"value": linea}}}
    if equipo:
        i["team"] = {"$ref": f"http://x/leagues/eng.1/seasons/2026/teams/{equipo}?lang=en"}
    return i


def test_lineas_corners_mas_y_menos_y_orden_invertido():
    items = [_prop("Total Corners", 9.5, 1.83), _prop("Total Corners", 10.5, 2.35), _prop("Total Corners", 9.5, 1.86),
             _prop("Total Corners", 10.5, 1.54), _prop("Total Corners", 7.5, 3.3),               # sola: se descarta
             _prop("Team Total Corners", 4.5, 1.68, "373"), _prop("Team Total Corners", 4.5, 2.05, "373"),
             _prop("Team Total Corners", 5.5, 1.40, "373"), _prop("Team Total Corners", 5.5, 2.80, "373"),
             _prop("To Receive a Card", 0, 7.0)]
    out = af.lineas_corners(items)
    assert out["partido"] == {9.5: (1.83, 1.86), 10.5: (2.35, 1.54)}
    # equipo 373 vino al revés (la cuota del primero BAJA al subir la línea): se invierte
    assert out["equipo"]["373"] == {4.5: (2.05, 1.68), 5.5: (2.80, 1.40)}
    assert af.elegir_linea(out["partido"], 9.5) == 9.5 and af.elegir_linea(out["partido"], 12.5) == 10.5
    assert af.elegir_linea({}, 4.5) is None


def _equipo(tid, vals, prox_rival="R"):
    return {"eq": {"id": tid, "corto": tid, "nombre": tid, "logo": ""},
            "rows": [_row(0, 0, yo={"CO": v}, rv={"CO": 4}, rid=prox_rival, fecha=f"2026-11-{i:02d}")
                     for i, v in enumerate(vals, start=1)]}


def test_apuesta_usa_la_linea_y_la_cuota_de_la_casa():
    equipos = {"A": _equipo("A", [6, 7, 6, 8, 7, 6])}
    mejor = af.ranking(equipos, "corn_mas", "equipo", 4.5, 8)[0]
    prox = [{"id": "77", "fecha": "2099-01-01T15:00Z", "local": {"id": "A", "corto": "A"}, "visita": {"id": "R", "corto": "Rival"},
             "odds": {}}]
    props = {"casa": "DraftKings", "partido": {}, "equipo": {"A": {5.5: (1.80, 1.95), 6.5: (2.40, 1.55)}}}
    ap = af.apuesta("eng.1", mejor, equipos, prox, "corn_mas", "equipo", 4.5, 8, props=props)
    assert ap["linea"] == 5.5 and ap["cuota"] == 1.80 and ap["casa"] == "DraftKings"    # la línea de la casa más cercana
    assert ap["texto"] == "Más de 5,5 córners de A"
    p_mkt = (1 / 1.80) / (1 / 1.80 + 1 / 1.95)
    assert ap["hits"] == 6 and abs(ap["prob"] - af.probabilidad(6, 6, p_mkt)) < 1e-9  # recalculado a 5,5
    assert abs(ap["ve"] - (ap["prob"] * 1.80 - 1)) < 1e-9 and ap["veredicto"] == "rentable"
    sin = af.apuesta("eng.1", mejor, equipos, prox, "corn_mas", "equipo", 4.5, 8, props={})
    assert sin["cuota"] is None and abs(sin["minima"] - 1 / af.probabilidad(6, 6)) < 1e-9
    nada = af.apuesta("eng.1", mejor, equipos, [], "corn_mas", "equipo", 4.5, 8, props={})
    assert nada["partido"] is None and "Sin próximo partido" in nada["nota"]


def test_apuesta_ganador_con_cuota_1x2_y_el_rival():
    gana = {"eq": {"id": "A", "corto": "A", "nombre": "A", "logo": ""},
            "rows": [_row(2, 0, fecha=f"2026-11-{i:02d}") for i in range(1, 6)]}
    rival = {"eq": {"id": "R", "corto": "Rival", "nombre": "Rival", "logo": ""},
             "rows": [_row(0, 1, fecha=f"2026-11-{i:02d}") for i in range(1, 6)]}
    equipos = {"A": gana, "R": rival}
    mejor = af.ranking(equipos, "gana", "equipo", None, 8)[0]
    odds = {"provider": {"name": "DraftKings"},
            "moneyline": {"home": {"close": {"odds": "-150"}}, "away": {"close": {"odds": "+400"}},
                          "draw": {"close": {"odds": "+270"}}}}
    prox = [{"id": "5", "fecha": "2099-01-01T15:00Z", "local": {"id": "R", "corto": "Rival"}, "visita": {"id": "A", "corto": "A"},
             "odds": odds}]
    ap = af.apuesta("eng.1", mejor, equipos, prox, "gana", "equipo", None, 8)
    assert mejor["tid"] == "A" and ap["texto"] == "Gana A" and ap["cuota"] == 5.0          # A juega de visita: +400
    assert ap["hits"] == 10 and ap["n"] == 10 and ap["con_rival"]                          # 5 victorias + 5 derrotas del rival
    html = af.tarjeta_mejor(mejor, ap, {"liga": "eng.1", "mercado": "gana", "alcance": "equipo", "linea": None, "n": 8})
    assert "\n" not in html and "Gana A" in html and "5,00" in html and "DraftKings" in html


def test_menu_cada_estadistica_con_mas_y_menos():
    assert af.texto_menu("gana") == "Equipo ganador" and af.texto_menu("pierde") == "Equipo perdedor"
    assert af.texto_menu("tarj_mas") == "Equipo con más tarjetas"
    assert af.texto_menu("tarj_menos") == "Equipo con menos tarjetas"
    for grupo, (mas, menos) in af.GRUPOS.items():
        assert af.MERCADOS[mas]["sentido"] == "mas" and af.MERCADOS[menos]["sentido"] == "menos"
        assert af.MERCADOS[mas]["est"] == af.MERCADOS[menos]["est"] and af.grupo_de(menos) == grupo
    todos = set(af.SUELTOS) | {k for par in af.GRUPOS.values() for k in par}
    assert todos == set(af.MERCADOS)                    # ninguna racha queda fuera del menú
    assert af.PARTIDOS_OPCIONES == [5, 10, 15, 20, 25]


def _eq(liga, ultima):
    return {"eq": {"id": ultima}, "liga": liga, "rows": [{"fecha": "2026-01-01"}, {"fecha": ultima}]}


def test_activos_saca_a_los_que_descendieron_pero_no_en_el_receso():
    equipos = {"a": _eq("eng.1", "2026-11-29"), "b": _eq("eng.1", "2026-11-22"),
               "baja": _eq("eng.1", "2026-05-24"),                 # última vez en la liga: la temporada pasada
               "c": _eq("chi.1", "2026-05-20"), "d": _eq("chi.1", "2026-05-18")}   # liga en receso: siguen todos
    assert set(af.activos(equipos)) == {"a", "b", "c", "d"}


def test_tarjetas_desde_los_eventos_del_scoreboard():
    st_eq = {"1": {"CO": 5.0}, "2": {}}
    j = [{"displayName": "Jugador"}]
    eventos = [{"team": {"id": "1"}, "yellowCard": True, "athletesInvolved": j},
               {"team": {"id": "1"}, "yellowCard": True, "athletesInvolved": j},
               {"team": {"id": "1"}, "yellowCard": True, "athletesInvolved": []},       # al cuerpo técnico: no cuenta
               {"team": {"id": "2"}, "redCard": True, "yellowCard": True, "athletesInvolved": j},
               {"team": {"id": "2"}, "scoringPlay": True, "athletesInvolved": j},
               {"team": {"id": "9"}, "yellowCard": True, "athletesInvolved": j}]
    af.tarjetas_de_eventos(eventos, st_eq)
    assert st_eq == {"1": {"CO": 5.0, "AM": 2.0, "RO": 0.0}, "2": {"AM": 0.0, "RO": 1.0}}
    sin = {"1": {}}
    af.tarjetas_de_eventos(None, sin)          # sin lista de eventos: sin dato (se pedirá al resumen)
    assert sin == {"1": {}}


def _fila(eid, fecha, yo=None, rv=None):
    return {"id": eid, "fecha": fecha, "rival": {"id": "x"}, "yo": dict(yo or {}), "rv": dict(rv or {})}


def test_solo_se_piden_los_resumenes_que_faltan_y_los_recientes_primero(monkeypatch):
    equipos = {"a": {"eq": {"id": "a"}, "liga": "eng.1",
                     "rows": [_fila("1", "2026-10-01"), _fila("2", "2026-11-01", {"AM": 1, "RO": 0}, {"AM": 2, "RO": 0}),
                              _fila("3", "2026-11-20")]},
               "b": {"eq": {"id": "b"}, "liga": "esp.1", "rows": [_fila("4", "2026-11-25"), _fila("3", "2026-11-20")]}}
    faltan = af.resumenes_faltantes(equipos, 3, "TA")
    assert faltan == [("esp.1", "4"), ("eng.1", "3"), ("eng.1", "1")]   # el 2 ya tiene tarjetas; el 3 una sola vez
    pedidos = []
    monkeypatch.setattr(af, "_RES_MEM", {})
    monkeypatch.setattr(af, "_guardar_res_disco", lambda: None)
    monkeypatch.setattr(af, "MAX_RESUMENES", 2)
    monkeypatch.setattr(af, "_resumen", lambda liga, e: pedidos.append(e) or {"a": {"AM": 3.0, "RO": 0.0}})
    info = af.completar_resumenes(None, equipos, 3, "TA")
    assert sorted(pedidos) == ["3", "4"] and info == {"faltaban": 3, "pedidos": 2, "pendientes": 1}
    assert equipos["a"]["rows"][2]["yo"]["AM"] == 3.0 and equipos["a"]["rows"][1]["yo"]["AM"] == 1   # no se pisa
