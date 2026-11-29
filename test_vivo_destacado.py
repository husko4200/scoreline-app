import nba


def _j(estado, fecha, pv=None, pl=None):
    return {"estado": estado, "fecha": fecha, "detalle": "3er C · 5:21", "linea_txt": "MIA -1.5", "linea_total": 239.5,
            "visita": {"nombre": "Miami Heat", "abrev": "MIA", "record": "11-7", "puntos": pv},
            "local": {"nombre": "Cleveland Cavaliers", "abrev": "CLE", "record": "9-10", "puntos": pl}}


def test_elige_en_vivo_luego_proximo_luego_ultimo():
    post1, post2 = _j("post", "2026-11-28T23:00Z", 100, 90), _j("post", "2026-11-29T01:00Z", 99, 101)
    pre1, pre2 = _j("pre", "2026-11-29T22:00Z"), _j("pre", "2026-11-29T20:30Z")
    vivo = _j("in", "2026-11-29T19:00Z", 50, 48)
    assert nba.elegir_destacado([post1, pre1, vivo, pre2]) is vivo
    assert nba.elegir_destacado([post1, pre1, pre2]) is pre2          # el próximo en empezar
    assert nba.elegir_destacado([post1, post2]) is post2              # el último en terminar
    assert nba.elegir_destacado([]) is None


def test_tarjeta_por_jugar_muestra_records_y_linea(monkeypatch):
    import favoritos_datos as fd
    monkeypatch.setattr(fd, "escudo", lambda ab: f"https://e/{ab}.png")
    monkeypatch.setattr(fd, "cuando", lambda f: ("hoy 17:30", None))
    html = nba._tarjeta_destacada_html([_j("pre", "2026-11-29T20:30Z")])
    assert "Próximo partido" in html and "Hoy 17:30" in html and "MIA -1.5 · Total 239.5" in html
    assert "11-7 · Visita" in html and "9-10 · Local" in html and "https://e/MIA.png" in html


def test_tarjeta_final_marca_al_ganador(monkeypatch):
    import favoritos_datos as fd
    monkeypatch.setattr(fd, "escudo", lambda ab: "")
    html = nba._tarjeta_destacada_html([_j("post", "2026-11-29T01:00Z", 99, 101)])
    assert "Último resultado" in html and ">Final<" in html
    assert '<b class="">99</b>' in html and '<b class="is-lead">101</b>' in html
