import fotos_jugadores as fj


def _p(title, desc, foto=True):
    return {"title": title, "description": desc, "thumbnail": {"source": "x.jpg"} if foto else {}}


def test_partes_nombre_tenis_y_futbol():
    assert fj.partes_nombre("Sinner J.", "tenis") == ("Sinner J", "Sinner")
    assert fj.partes_nombre("Cerundolo J.M.", "tenis") == ("Cerundolo JM", "Cerundolo")
    assert fj.partes_nombre("De Minaur A.", "tenis") == ("De Minaur A", "De Minaur")
    assert fj.partes_nombre("Erling Haaland", "futbol") == ("Erling Haaland", "Haaland")


def test_valida_tenis_exige_apellido_al_final_e_inicial():
    assert fj._es_valida(_p("Tommy Paul", "American tennis player"), "Paul", "tenis", "Paul T")
    assert not fj._es_valida(_p("Paul Hanley", "Australian tennis player"), "Paul", "tenis", "Paul T")
    assert not fj._es_valida(_p("Francisco Cerúndolo", "Argentine tennis player"), "Cerundolo", "tenis", "Cerundolo JM")
    assert fj._es_valida(_p("Alex de Minaur", "Australian tennis player"), "De Minaur", "tenis", "De Minaur A")
    assert fj._es_valida(_p("Alexander Zverev", "German tennis player"), "Zverev", "tenis", "Alexander Zverev")
    assert not fj._es_valida(_p("Mischa Zverev", "German tennis player"), "Zverev", "tenis", "Alexander Zverev")


def test_valida_futbol_deporte_apellido_y_foto():
    assert fj._es_valida(_p("David Raya", "Spanish footballer (born 1995)"), "Raya", "futbol")
    assert not fj._es_valida(_p("David Raya", "Spanish politician"), "Raya", "futbol")
    assert not fj._es_valida(_p("Erling Haaland", "Norwegian footballer", foto=False), "Haaland", "futbol")
    assert not fj._es_valida(_p("Kai Havertz", "German footballer"), "Haaland", "futbol")
