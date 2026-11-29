import franja
import preferencias as pf


def _m(pid, deporte, state, fecha=""):
    return {"id": pid, "deporte": deporte, "state": state, "fecha": fecha, "home": {"nombre": "A"}, "away": {"nombre": "B"}}


PARTIDOS = [
    _m("f1", "⚽ Fútbol", "post", "2026-11-29T01:00"), _m("n1", "🏀 NBA", "post", "2026-11-29T00:00"),
    _m("f2", "⚽ Fútbol", "pre", "2026-11-29T20:00"), _m("n2", "🏀 NBA", "pre", "2026-11-29T22:00"),
    _m("f3", "⚽ Fútbol", "in", "2026-11-29T18:00"),
]


def test_normalizar():
    assert pf.normalizar(["Tenis", "NBA", "Golf"], "vivo") == {"deportes": ["NBA", "Tenis"], "objetivo": "vivo"}
    assert pf.normalizar([], None) == {"deportes": ["NBA", "Fútbol", "Tenis"], "objetivo": "pronosticos"}


def test_ordenar_partidos_pone_primero_sus_deportes_sin_romper_el_estado():
    ids = [m["id"] for m in pf.ordenar_partidos(PARTIDOS, ["NBA"])]
    assert ids == ["f3", "n2", "f2", "n1", "f1"]          # en vivo sigue primero aunque sea fútbol
    assert pf.ordenar_partidos(PARTIDOS, list(pf.DEPORTES)) == PARTIDOS   # todos los deportes: sin cambios


def test_franja_ordena_con_preferidos():
    assert [m["id"] for m in franja.ordenar(PARTIDOS)] == ["f3", "f2", "n2", "f1", "n1"]
    assert [m["id"] for m in franja.ordenar(PARTIDOS, ["NBA"])] == ["f3", "n2", "f2", "n1", "f1"]


def test_al_salir_de_la_portada_siempre_abre_inicio():
    for objetivo in pf.OBJETIVOS:
        pf.aplicar(pf.normalizar(["NBA"], objetivo))
        assert pf.st.session_state["seccion"] == "🏠 Inicio"
        assert pf.st.session_state["sl_deporte"] == "NBA"
