import inicio

RESUMEN_OK = {"nba": {"vivo": 0, "pre": 1, "post": 0, "ok": 1, "total": 1}}
RESUMEN_MAL = {"nba": {"vivo": 0, "pre": 0, "post": 0, "ok": 0, "total": 1}}
PARTIDOS = [{"id": "1", "state": "pre", "home": {"nombre": "A"}, "away": {"nombre": "B"}}]


def _preparar(monkeypatch, tmp_path):
    monkeypatch.setattr(inicio, "_RESPALDO_PATH", str(tmp_path / "_resumen_dia.json"))
    monkeypatch.setattr(inicio, "_RESPALDO", {"dia": "", "ts": 0.0, "datos": None})
    monkeypatch.setattr(inicio, "_ESTADO", {"respaldo": False, "ts": 0.0, "error": False})


def _falla():
    raise inicio._SinMarcadores(RESUMEN_MAL)


def test_sin_conexion_usa_los_ultimos_datos_buenos(monkeypatch, tmp_path):
    _preparar(monkeypatch, tmp_path)
    monkeypatch.setattr(inicio, "_resumen_dia_red", lambda: (RESUMEN_OK, PARTIDOS))
    assert inicio._resumen_dia()[1] == PARTIDOS
    assert inicio.estado_marcadores()["respaldo"] is False

    monkeypatch.setattr(inicio, "_resumen_dia_red", _falla)
    _, partidos = inicio._resumen_dia()
    assert partidos == PARTIDOS
    est = inicio.estado_marcadores()
    assert est["respaldo"] is True and est["error"] is False


def test_respaldo_sobrevive_a_un_reinicio(monkeypatch, tmp_path):
    _preparar(monkeypatch, tmp_path)
    monkeypatch.setattr(inicio, "_resumen_dia_red", lambda: (RESUMEN_OK, PARTIDOS))
    inicio._resumen_dia()
    monkeypatch.setattr(inicio, "_RESPALDO", {"dia": "", "ts": 0.0, "datos": None})   # memoria vacía, queda el disco
    monkeypatch.setattr(inicio, "_resumen_dia_red", _falla)
    assert inicio._resumen_dia()[1] == PARTIDOS


def test_sin_conexion_ni_respaldo_marca_error(monkeypatch, tmp_path):
    _preparar(monkeypatch, tmp_path)
    monkeypatch.setattr(inicio, "_resumen_dia_red", _falla)
    resumen, partidos = inicio._resumen_dia()
    assert partidos == [] and resumen == RESUMEN_MAL
    assert inicio.estado_marcadores()["error"] is True
