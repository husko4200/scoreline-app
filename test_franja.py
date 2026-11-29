import franja


def _m(pid, state, fecha, hs="-", as_="-", hora=""):
    return {"id": pid, "state": state, "fecha": fecha, "hora": hora, "deporte": "🏀 NBA", "liga": "NBA",
            "home": {"nombre": "Hornets", "abrev": "CHA", "logo": "x.png", "score": hs},
            "away": {"nombre": "Nets", "abrev": "BKN", "logo": "", "score": as_}}


def test_orden_vivo_luego_por_jugar_luego_finalizados():
    ps = [_m("1", "post", "2026-11-29T01:00"), _m("2", "pre", "2026-11-29T23:00"), _m("3", "in", "2026-11-29T20:00"),
          _m("4", "pre", "2026-11-29T21:00"), _m("5", "post", "2026-11-29T03:00")]
    assert [m["id"] for m in franja.ordenar(ps)] == ["3", "4", "2", "5", "1"]


def test_tarjeta_marca_al_ganador_y_estado():
    html = franja.tarjeta_html(_m("401", "post", "", "116", "118"))
    assert 'data-go="401"' in html and "Final" in html
    assert html.count("is-lead") == 1 and html.index("is-lead") > html.index("CHA")   # gana la visita (BKN)
    pre = franja.tarjeta_html(_m("402", "pre", "", hora="Hoy 20:30"))
    assert "Hoy 20:30" in pre and "slt-pts" not in pre and "is-lead" not in pre


def test_franja_resumen():
    html = franja.franja_html([_m("1", "in", "", "50", "48", "3er C · 5:21"), _m("2", "pre", "")])
    assert "En vivo · 1" in html and "2 partidos" in html and "1 por jugar" in html
    assert "Todos finalizados" in franja.franja_html([_m("1", "post", "", "1", "0")])
