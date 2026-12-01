"""Inicio › La línea del día: qué línea se elige y cómo se dibuja."""
import destacado as dz


def _op(nombre, hits, n, racha, ve, cuota=1.9, pid=None):
    return {"nombre": nombre, "pid": pid, "cuota": cuota, "ev": {"hits": hits, "n": n, "racha": racha},
            "ap": {"ve": ve}}


def test_elige_la_de_mas_valor_entre_las_que_van_en_racha():
    ops = [_op("A", 9, 10, 3, 0.20), _op("B", 8, 10, 5, 0.35), _op("C", 6, 10, 6, 0.50),   # C: 60 %, no alcanza
           _op("D", 9, 10, 0, 0.40),                                                          # D: sin racha
           _op("E", 9, 10, 4, -0.05),                                                         # E: sin valor
           _op("F", 8, 10, 3, 0.30, cuota=None),                                              # F: sin cuota
           _op("B2", 10, 10, 9, 0.30, pid="7"), _op("B3", 10, 10, 9, 0.25, pid="7")]           # mismo jugador dos veces
    assert [o["nombre"] for o in dz.candidatas(ops)] == ["B", "B2", "A"]


def test_barras_con_la_linea_de_la_casa():
    html = dz.barras_html([10, 30, 20], [False, True, True], 15.5)
    assert html.count('class="dz-b si"') == 2 and html.count('class="dz-b"') == 1
    assert "<b>15,5</b>" in html and "--h:100%" not in html                  # escala con un poco de aire arriba
    assert 'aria-label="Sus últimos 3 partidos frente a la línea de 15,5"' in html


def test_titular_y_reemplazo_sin_lineas():
    d = {"nombre": "Walker Kessler", "sub": "LAL @ Rockets", "fecha": "hoy 21:30", "img": "k.png", "foto": True,
         "texto": "Más de 9,5 rebotes", "linea": 9.5, "cuota": 1.86, "casa": "DraftKings", "hits": 9, "n": 10, "racha": 3,
         "ve": 0.35, "vals": [12.0, 8.0], "oks": [True, False]}
    html = dz.principal_html(d)
    assert "La línea del día" in html and "Más de 9,5 rebotes" in html and "<b>90%</b>" in html and "+35%" in html
    assert "1,86" in html and "Walker Kessler" in html
    racha = {"nombre": "Atlanta Hawks", "img": "", "racha": 6, "gan": 13, "per": 6}
    assert "6 victorias seguidas" in dz.sin_lineas_html(racha) and "Encuentra quién llega en racha" in dz.sin_lineas_html(None)
    assert dz.acierto_html({"cumplidos": 19, "total": 27}).count("70%") == 2 and dz.acierto_html({"total": 0}) == ""
