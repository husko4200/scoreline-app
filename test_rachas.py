"""Página Rachas: solo el analizador; la tira del encabezado y las tres fichas de deporte."""
import rachas as r


def test_la_tira_termina_en_la_racha_que_se_enciende_en_orden():
    html = r.encabezado_html()
    assert html.count('class="racha"') == 9
    assert [f"--n:{i}" in html for i in range(9)] == [True] * 9      # se encienden una tras otra
    assert html.rindex('class="no"') < html.index('class="racha"')    # la racha va al final, sin cortes
    assert 'aria-hidden="true"' in html                                # es un dibujo, no datos


def test_una_ficha_por_deporte_con_lo_que_se_puede_medir():
    assert list(r.DEPORTES) == ["Fútbol", "NBA", "Tenis"]
    ficha = r.ficha_html("NBA")
    assert "<b>NBA</b>" in ficha and "puntos, rebotes" in ficha and "<svg" in ficha
