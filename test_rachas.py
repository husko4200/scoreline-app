import rachas as r


def _juegos(pts, reb=None, ast=None):
    reb = reb or [5] * len(pts)
    ast = ast or [4] * len(pts)
    return [{"PTS": p, "REB": b, "AST": a, "3PM": 1, "MIN": 34, "fecha": f"2026-11-{i + 1:02d}", "rival": "MIL",
             "sede": "Local"} for i, (p, b, a) in enumerate(zip(pts, reb, ast))]


def test_racha_actual_y_maxima():
    assert r.racha_actual([True, False, True, True]) == 2
    assert r.racha_actual([True, True, False]) == 0
    assert r.racha_maxima([True, True, True, False, True]) == 3


def test_nba_elige_la_marca_mas_exigente_y_detecta_record():
    jug = {"nombre": "Shai Gilgeous-Alexander", "equipo": "OKC"}
    res = r.rachas_jugador_nba(jug, _juegos([18, 22, 31, 33, 35, 30, 32, 34]))
    pts = next(x for x in res if x["cat"] == "PTS")
    assert pts["titulo"] == "30+ puntos" and pts["largo"] == 6 and pts["record"]
    assert "6 partidos seguidos con 30 o más puntos" in pts["texto"] and "mejor racha" in pts["texto"]
    assert sum(1 for b in pts["serie"] if b["en_racha"]) == 6


def test_nba_sin_racha_corta_ni_partidos_sin_minutos():
    jug = {"nombre": "X"}
    assert not [x for x in r.rachas_jugador_nba(jug, _juegos([31, 12, 31, 30])) if x["cat"] == "PTS"]
    juegos = _juegos([30, 30, 30, 30])
    juegos[1]["MIN"] = 0   # no jugó: no corta ni suma
    assert next(x for x in r.rachas_jugador_nba(jug, juegos) if x["cat"] == "PTS")["largo"] == 3


def test_nba_doble_doble():
    res = r.rachas_jugador_nba({"nombre": "Jokic"}, _juegos([25] * 5, reb=[12] * 5, ast=[3, 11, 10, 12, 9]))
    assert next(x for x in res if x["cat"] == "DD")["largo"] == 5


def _p(gf, gc, i=0):
    return {"gf": gf, "gc": gc, "rival": "Sevilla", "fecha": f"2026-11-{i + 1:02d}", "local": True, "comp": "LaLiga"}


def test_futbol_victorias_y_sin_perder_no_se_duplican():
    eq = {"nombre": "Barcelona", "liga": "LaLiga"}
    res = r.rachas_equipo(eq, [_p(*x, i) for i, x in enumerate([(0, 1), (2, 0), (3, 1), (1, 0), (4, 2), (2, 1)])])
    assert res[0]["unidad"] == "victorias seguidas" and res[0]["largo"] == 5
    assert all(x["unidad"] != "partidos sin perder" for x in res)   # igual de larga que las victorias: sobra
    res2 = r.rachas_equipo(eq, [_p(*x, i) for i, x in enumerate([(1, 1), (2, 2), (1, 0), (0, 0), (2, 1), (1, 1), (3, 0)])])
    assert any(x["unidad"] == "partidos sin perder" and x["largo"] == 7 for x in res2)


def test_futbol_racha_negativa_y_maximo_dos_por_equipo():
    res = r.rachas_equipo({"nombre": "Equipo"}, [_p(0, 2, i) for i in range(6)])
    assert res[0]["tipo"] == "negativa" and len(res) <= 2


def test_tenis_victorias_y_sin_ceder_sets():
    ps = [{"gana": g, "rival": "Rival", "torneo": "Paris", "ronda": "QF", "fecha": "01/11",
           "sets": [(6, 3), (6, 4)] if g else [(3, 6), (4, 6)]} for g in [False] + [True] * 6]
    ps[2]["sets"] = [(6, 3), (3, 6), (6, 4)]   # una victoria cediendo un set
    res = r.rachas_tenista("Carlos Alcaraz", ps, rank=1)
    w = next(x for x in res if x["unidad"] == "victorias seguidas")
    assert w["largo"] == 6 and "ganó sus últimos 6 partidos" in w["texto"]


def test_mejores_limita_por_sujeto():
    lista = [{"sujeto": "A", "puntaje": 9, "largo": 9}, {"sujeto": "A", "puntaje": 8, "largo": 8},
             {"sujeto": "A", "puntaje": 7, "largo": 7}, {"sujeto": "B", "puntaje": 5, "largo": 5}]
    assert [x["sujeto"] for x in r.mejores(lista, 10, 2)] == ["A", "A", "B"]


def test_tarjeta_html_escapa_y_marca_record():
    jug = {"nombre": "<Shai>", "equipo": "OKC"}
    res = r.rachas_jugador_nba(jug, _juegos([18, 31, 33, 35, 30]))
    html = r.tarjeta_html(next(x for x in res if x["cat"] == "PTS"))
    assert "&lt;Shai&gt;" in html and "<Shai>" not in html and "rch-barras" in html


def test_nba_usa_respaldo_si_espn_no_entrega_lideres(monkeypatch):
    import common
    import nba_h2h_jugadores as h

    def falla(*a, **k):
        raise TimeoutError("ESPN lento")

    pedidos = []

    def partidos(pid, temporada):
        pedidos.append(pid)
        return [dict(g, fecha=g["fecha"]) for g in _juegos([31, 32, 33, 34])] if pid == "4278073" else []

    monkeypatch.setattr(common, "get_json", falla)
    monkeypatch.setattr(h, "_partidos", partidos)
    r.rachas_nba.clear()
    res = r.rachas_nba()
    r.rachas_nba.clear()
    assert "4278073" in pedidos and len(pedidos) == len(r._NBA_RESPALDO)
    assert any(x["sujeto"] == "Shai Gilgeous-Alexander" and x["cat"] == "PTS" for x in res)
