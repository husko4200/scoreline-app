"""Calendario: lectura de ESPN, semanas en hora de Chile, favoritos (club, selección y tenistas) y orden de las ligas."""
from datetime import date

import calendario as cal


def _ev(eid, fecha, local, visita, estado="pre", nombre="STATUS_SCHEDULED", liga=None, goles=("", "")):
    ev = {"id": eid, "date": fecha, "competitions": [{
        "date": fecha, "status": {"type": {"state": estado, "name": nombre, "shortDetail": "67'"}},
        "competitors": [
            {"homeAway": "away", "score": goles[1], "winner": False, "team": {"id": visita[0], "displayName": visita[1]}},
            {"homeAway": "home", "score": goles[0], "winner": True, "team": {"id": local[0], "displayName": local[1],
                                                                              "logos": [{"href": "escudo.png"}]}}]}]}
    if liga:
        ev["league"] = {"slug": liga, "shortName": "Copa"}
    return ev


def test_semana_y_meses_a_pedir():
    dias = cal.semana(date(2026, 12, 2))
    assert dias[0] == date(2026, 11, 30) and dias[-1] == date(2026, 12, 6)
    assert cal.meses(dias) == ["202611", "202612"]                     # el lunes 30 obliga a pedir noviembre
    assert cal.meses(cal.semana(date(2026, 12, 9))) == ["202612"]
    assert cal.rango(dias) == "30 nov – 6 dic 2026"
    assert cal.rango(cal.semana(date(2026, 12, 9))) == "7 – 13 dic 2026"


def test_partidos_en_hora_de_chile_con_el_local_primero():
    ps = cal.partidos_eventos([_ev("1", "2026-12-02T20:30Z", ("83", "Barcelona"), ("1068", "Atlético Madrid"))],
                              "esp.1", "LaLiga")
    p = ps[0]
    assert (p["dia"], p["hora"], p["comp_n"]) == ("2026-12-02", "17:30", "LaLiga")
    assert [e["n"] for e in p["equipos"]] == ["Barcelona", "Atlético Madrid"]
    assert p["equipos"][0]["img"] == "escudo.png" and p["equipos"][0]["score"] == ""   # sin marcador antes de jugar
    noche = cal.partidos_eventos([_ev("2", "2026-12-03T02:00Z", ("1", "A"), ("2", "B"))])[0]
    assert (noche["dia"], noche["hora"]) == ("2026-12-02", "23:00")    # en UTC ya es el 3, en Chile sigue el 2


def test_estados_marcador_y_selecciones_en_espanol():
    final = cal.partidos_eventos([_ev("1", "2026-11-29T18:00Z", ("1", "Spain"), ("2", "Argentina"), "post",
                                      "STATUS_FULL_TIME", goles=("2", "1"))])[0]
    assert final["texto"] == "Final" and [e["score"] for e in final["equipos"]] == ["2", "1"]
    assert final["equipos"][0]["n"] == "España"
    vivo = cal.partidos_eventos([_ev("2", "2026-11-30T18:00Z", ("1", "A"), ("2", "B"), "in", "STATUS_IN_PROGRESS")])[0]
    assert (vivo["estado"], vivo["texto"]) == ("in", "67'")
    aplazado = cal.partidos_eventos([_ev("3", "2026-11-30T18:00Z", ("1", "A"), ("2", "B"), "post", "STATUS_POSTPONED")])[0]
    assert aplazado["texto"] == "Aplazado" and aplazado["equipos"][0]["score"] == ""


def test_competicion_de_la_agenda_de_un_equipo():
    p = cal.partidos_eventos([_ev("1", "2026-12-08T20:00Z", ("83", "Barcelona"), ("382", "Man City"), liga="uefa.champions")])[0]
    assert p["comp"] == "uefa.champions" and p["comp_n"] == "Champions League"
    assert cal.nombre_competicion("fifa.worldq.conmebol") == "Eliminatorias al Mundial"
    assert cal.nombre_competicion("xyz.1", {"shortName": "Copa X"}) == "Copa X"


def test_tenis_solo_individuales_y_sin_partidos_por_definir():
    def comp(cid, tipo, a, b, ronda="Quarterfinal"):
        return {"id": cid, "date": "2026-12-09T14:00Z", "type": {"slug": tipo}, "round": {"displayName": ronda},
                "status": {"type": {"state": "post", "name": "STATUS_FINAL"}},
                "competitors": [{"order": 2, "athlete": {"displayName": b}, "linescores": [{"value": 4}, {"value": 6, "tiebreak": 5}]},
                                {"order": 1, "winner": True, "athlete": {"displayName": a, "flag": {"href": "ita.png"}},
                                 "linescores": [{"value": 6}, {"value": 7, "tiebreak": 7}]}]}
    ev = {"id": "865-2026", "name": "Next Gen ATP Finals", "date": "2026-12-08T05:00Z", "endDate": "2026-12-14T04:59Z",
          "groupings": [{"competitions": [comp("1", "mens-singles", "Jannik Sinner", "Carlos Alcaraz"),
                                          comp("2", "mens-doubles", "X / Y", "Z / W"),
                                          comp("3", "mens-singles", "TBD", "TBD", "Final")]}]}
    torneos, ps = cal.partidos_tenis([ev], "ATP")
    assert torneos == [{"id": "ATP:865-2026", "n": "Next Gen ATP Finals", "tour": "ATP", "desde": "2026-12-08", "hasta": "2026-12-13"}]
    assert len(ps) == 1 and ps[0]["ronda"] == "Cuartos de final" and ps[0]["tour"] == "ATP"
    sinner, alcaraz = ps[0]["equipos"]
    assert sinner["n"] == "Jannik Sinner" and sinner["gana"] and sinner["sets"] == [["6", ""], ["7", "7"]]
    assert alcaraz["sets"] == [["4", ""], ["6", "5"]]
    assert cal.ronda("Round of 64") == "Ronda de 64" and cal.ronda("Round 2") == "2.ª ronda"
    assert cal.ronda("Qualifying 1st Round") == "Clasificación"


def test_marcar_favoritos_por_club_seleccion_y_tenista():
    ps = cal.partidos_eventos([_ev("1", "2026-12-02T20:30Z", ("83", "Barcelona"), ("1068", "Atlético Madrid")),
                               _ev("2", "2026-12-02T22:00Z", ("5", "Real Madrid"), ("6", "Sevilla"))])
    marcados = cal.marcar(ps, {"83": ["", "Lamine Yamal"]})             # equipo favorito (sin nombre guardado) + jugador
    assert marcados[0]["fav"] and marcados[0]["por"] == ["Barcelona", "Lamine Yamal"]
    assert [e["fav"] for e in marcados[0]["equipos"]] == [True, False]
    assert not marcados[1]["fav"] and marcados[1]["por"] == []
    tenis = [{"id": "t1", "tour": "ATP", "equipos": [{"n": "Jannik Sinner"}, {"n": "Por definir"}]},
             {"id": "t2", "tour": "WTA", "equipos": [{"n": "Jannik Sinner"}, {"n": "Otra"}]}]
    seg = {("ATP", k): ["Sinner J."] for k in cal.fp._claves_tenis("Sinner J.")}   # «Sinner J.» de tennis-data
    m = cal.marcar(tenis, seg, tenis=True)
    assert m[0]["fav"] and m[0]["por"] == ["Sinner J."] and not m[1]["fav"]      # mismo nombre, pero en otro circuito


def test_proximos_favoritos_ventana_y_el_proximo_de_quien_no_juega():
    def p(pid, dia, por, estado="pre"):
        return {"id": pid, "inicio": f"{dia}T12:00:00-03:00", "dia": dia, "estado": estado, "fav": True, "por": por}
    hoy = date(2026, 11, 30)
    ps = [p("a", "2026-12-02", ["Barcelona"]), p("b", "2026-12-20", ["Barcelona"]), p("c", "2027-01-19", ["Lionel Messi"]),
          p("d", "2027-02-20", ["Lionel Messi"]), p("e", "2026-11-29", ["Barcelona"]), p("f", "2026-12-01", ["Barcelona"], "post")]
    assert [x["id"] for x in cal.proximos_favoritos(ps, hoy)] == ["a", "c"]   # 14 días + el siguiente de Messi
    assert len(cal.proximos_favoritos(ps * 1, hoy, dias=30)) == 3


def test_agrupar_pone_primero_lo_que_sigues_y_luego_el_orden_de_las_ligas():
    def p(pid, comp, fav=False, hora="18:00"):
        return {"id": pid, "comp": comp, "comp_n": comp.upper(), "inicio": f"2026-12-05T{hora}:00-03:00",
                "fav": fav, "equipos": [{"n": pid}]}
    grupos = cal.agrupar([p("1", "esp.1"), p("2", "eng.1", hora="20:00"), p("3", "eng.1", hora="09:00"),
                          p("4", "chi.1", fav=True), p("5", "otra.copa")], ["eng.1", "esp.1", "chi.1"])
    assert [g["comp"] for g in grupos] == ["chi.1", "eng.1", "esp.1", "otra.copa"]
    assert [x["id"] for x in grupos[1]["partidos"]] == ["3", "2"]                # por hora dentro de la liga


def test_conteo_y_cancelados():
    ps = [{"dia": "2026-12-02", "texto": "", "fav": False}, {"dia": "2026-12-02", "texto": "", "fav": True},
          {"dia": "2026-12-03", "texto": "Cancelado", "fav": False}, {"dia": "2026-12-04", "texto": "Cancelado", "fav": True}]
    vis = cal.visibles(ps)
    assert len(vis) == 3                                                          # el cancelado de un favorito se queda
    assert cal.conteo(vis) == {"2026-12-02": (2, True), "2026-12-04": (1, True)}
    assert cal._etiqueta_dia(date(2026, 12, 2), date(2026, 11, 30), 12, True) == "mié **2** *12* `★`"
    assert cal._etiqueta_dia(date(2026, 11, 30), date(2026, 11, 30), 0, False) == "hoy **30** *–*"
