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


def test_modo_oscuro_por_defecto_y_guardado_en_la_cuenta(monkeypatch):
    import auth
    import modo_tema
    cuentas = {"ana@test.com": {"email": "ana@test.com", "password_hash": "x"}}
    monkeypatch.setattr(auth, "_obtener_usuario", lambda email: cuentas.get(email))
    monkeypatch.setattr(auth, "_guardar_usuario", lambda email, datos: cuentas.__setitem__(email, dict(datos)) or True)
    pf.st.session_state.pop(pf._K_TEMA, None)
    monkeypatch.setattr(pf, "_email", lambda: None)
    assert pf.tema() is None and pf.guardar_tema("claro") is False          # sin sesión: lo recuerda el navegador
    monkeypatch.setattr(pf, "_email", lambda: "ana@test.com")
    assert pf.tema() is None                                                  # nunca eligió: oscuro por defecto
    assert modo_tema.DEFECTO == "oscuro" and pf.TEMA_DEFECTO == "oscuro"
    assert pf.guardar_tema("claro") is True and cuentas["ana@test.com"]["tema"] == "claro"
    pf.st.session_state.pop(pf._K_TEMA, None)                                 # otra sesión: se lee de la cuenta
    assert pf.tema() == "claro"
    assert pf.guardar_tema("azul") is False and cuentas["ana@test.com"]["tema"] == "claro"
    pf.st.session_state.pop(pf._K_TEMA, None)
