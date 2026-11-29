import cancha_futbol as cf

ARS = [("1", "G", "Raya"), ("6", "CD-L", "Gabriel"), ("5", "CD-R", "Konsa"), ("3", "LB", "Calafiori"), ("2", "RB", "Timber"),
       ("10", "AM", "Odegaard"), ("4", "LM", "Merino"), ("8", "RM", "Guimaraes"), ("9", "F", "Havertz"),
       ("11", "AM-L", "Tzolis"), ("7", "AM-R", "Madueke")]


def _jug(lista):
    return [{"fp": fp, "pos": pos, "nom": n, "dorsal": fp} for fp, pos, n in lista]


def _filas(ub):
    filas = {}
    for j, x, y in ub:
        filas.setdefault(round(y, 1), []).append((x, j["nom"]))
    return [[n for _, n in sorted(v)] for _, v in sorted(filas.items())]


def test_4231_local_ordena_lineas_y_lados():
    filas = _filas(cf.ubicar(_jug(ARS), "bot", "4-2-3-1"))
    # abajo (local): de adelante (y menor) hacia el arco (y mayor); izquierda del equipo = izquierda de la pantalla
    assert filas == [["Havertz"], ["Tzolis", "Odegaard", "Madueke"], ["Merino", "Guimaraes"],
                     ["Calafiori", "Gabriel", "Konsa", "Timber"], ["Raya"]]


def test_visita_arriba_en_espejo():
    filas = _filas(cf.ubicar(_jug(ARS), "top", "4-2-3-1"))
    assert filas[0] == ["Raya"] and filas[1] == ["Timber", "Konsa", "Gabriel", "Calafiori"]
    assert filas[-1] == ["Havertz"]


def test_352_y_sin_formacion():
    dep = [("1", "G", "Roman"), ("5", "CD", "Loureiro"), ("4", "CD-L", "Gimenez"), ("6", "CD-R", "Altimira"),
           ("8", "CM-L", "Yeremay"), ("7", "CM-R", "Amatucci"), ("11", "AM", "Casado"), ("3", "LM", "Quagliata"),
           ("2", "RM", "Mella"), ("9", "CF-L", "Auba"), ("10", "CF-R", "Nsongo")]
    filas = _filas(cf.ubicar(_jug(dep), "bot", "3-5-2"))
    assert filas[0] == ["Auba", "Nsongo"] and filas[-2] == ["Gimenez", "Loureiro", "Altimira"]
    assert filas[1] == ["Quagliata", "Yeremay", "Casado", "Amatucci", "Mella"]
    assert len(cf.ubicar(_jug(dep), "bot", "")) == 11   # sin formación también ubica a los 11


def test_figura_busto_nota_y_eventos():
    j = {"pos": "LB", "dorsal": "33", "nom": "R. Calafiori", "amarillas": 1, "goles": 1, "sale": True,
         "foto_recorte": "data:image/png;base64,AAA"}
    html = cf.figura_html(j, 20, 30, '<span class="sl-nota">6.3</span>')
    assert "<span>33</span>Calafiori" in html and "sl-fp-img" in html and "sl-fp-sil" not in html
    assert "sl-fp-tarj" in html and "is-roja" not in html and "6.3" in html
    sin_foto = cf.figura_html({"pos": "G", "dorsal": "1", "nom": "D. Raya"}, 50, 5)
    assert "sl-fp-sil" in sin_foto and "sl-fp-tarj" not in sin_foto   # silueta mientras no hay recorte


def test_nota_media_y_apellido():
    assert cf.nota_media([{"nota": 6.2}, {"nota": 6.4}, {"nota": None}]) == 6.3
    assert cf.nota_media([{}]) is None
    assert cf._apellido("G. Magalhães") == "Magalhães" and cf._apellido("Vitor Reis") == "Vitor Reis"


def test_nota_futbol():
    import centro_partido as cp
    assert cp.nota_futbol({"appearances": 1}) == 6.0
    assert cp.nota_futbol({"appearances": 1, "totalGoals": 2, "goalAssists": 1}) == 8.9
    assert cp.nota_futbol({"appearances": 1, "yellowCards": 1, "foulsCommitted": 2}) == 5.4
    assert cp.nota_futbol({"appearances": 1, "saves": 4, "goalsConceded": 1}, "G") == 6.8
    assert cp.nota_futbol({"appearances": 0}) is None
