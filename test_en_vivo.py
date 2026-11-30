"""En vivo: de cada deporte, los partidos en juego agrupados por competición; si no hay, lo que queda por jugar hoy."""
import en_vivo as ev


def _p(pid, estado, comp="eng.1", dia="2026-11-30", inicio="2026-11-30T12:00:00-03:00", texto="", sc=("", "")):
    return {"id": pid, "estado": estado, "texto": texto, "comp": comp, "comp_n": {"eng.1": "Premier League", "chi.1": "Liga Chilena"}.get(comp, comp),
            "logo": "", "dia": dia, "inicio": inicio, "hora": inicio[11:16],
            "equipos": [{"n": f"Local {pid}", "score": sc[0], "img": ""}, {"n": f"Visita {pid}", "score": sc[1], "img": ""}]}


def test_solo_en_vivo_agrupados_y_sin_repetir():
    partidos = [_p("1", "in", "chi.1", texto="67'", sc=("1", "0")), _p("2", "in", "eng.1", texto="12'", sc=("0", "0")),
                _p("2", "in", "eng.1", texto="12'", sc=("0", "0")),                 # la misma liga lo trajo dos veces
                _p("3", "post", texto="Final", sc=("2", "1")), _p("4", "pre")]
    s = ev.armar(partidos, "2026-11-30", orden=["eng.1", "chi.1"])
    assert s["n"] == 2
    assert [g["n"] for g in s["vivos"]] == ["Premier League", "Liga Chilena"]     # en el orden de las ligas
    assert [p["id"] for g in s["vivos"] for p in g["partidos"]] == ["2", "1"]


def test_sin_vivos_muestra_lo_que_queda_hoy():
    partidos = [_p("1", "post", texto="Final"), _p("2", "pre", inicio="2026-11-30T21:00:00-03:00"),
                _p("3", "pre", inicio="2026-11-30T18:00:00-03:00"), _p("4", "pre", dia="2026-12-01"),
                _p("5", "pre", texto="Cancelado")]
    s = ev.armar(partidos, "2026-11-30", n_proximos=5)
    assert s["n"] == 0 and s["vivos"] == []
    assert [p["id"] for p in s["proximos"]] == ["3", "2"]                          # de hoy, por hora; sin mañana ni cancelados


def test_marcas_para_celebrar_goles_y_canastas():
    s = ev.armar([_p("9", "in", sc=("1", "0")), _p("8", "in", sc=("", ""))], "2026-11-30")
    html = ev.marcas_html("Fútbol", s)
    assert 'data-pl-id="fut:9"' in html and ">1 - 0<" in html and "fut:8" not in html   # sin marcador aún: no se marca
    assert 'data-pl-id="nba:9"' in ev.marcas_html("NBA", s)
    assert ev.marcas_html("Tenis", s) == ""
