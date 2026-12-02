"""Creador de video: solo administradores, voz natural con subtítulos sincronizados y sin fotos ni logos sin licencia."""
import voz


def test_palabras_pantalla_deshace_la_pronunciacion():
    p = [(0.0, 0.2, "Scor"), (0.2, 0.4, "Láin"), (0.5, 0.6, "8"), (0.6, 0.7, "y"), (0.7, 0.9, "medio"),
         (1.0, 1.1, "60"), (1.1, 1.2, "por"), (1.2, 1.4, "ciento"), (1.5, 1.6, "3"), (1.6, 1.7, "coma"), (1.7, 1.8, "6")]
    out = voz.palabras_pantalla(p)
    assert [w for _, _, w in out] == ["SCORELINE", "8,5", "60%", "3,6"]
    assert out[0][:2] == (0.0, 0.4)


def test_trozos_cortos_y_en_las_pausas():
    p = [(0.0, 0.2, "ESTA"), (0.2, 0.4, "NOCHE"), (1.0, 1.2, "CELTICS"), (1.2, 1.4, "CONTRA"), (1.4, 1.6, "LAKERS"),
         (1.6, 1.8, "Y"), (1.8, 2.0, "OJO")]
    tr = voz.trozos(p)
    assert tr[0][2] == ("ESTA", "NOCHE")                        # la pausa antes de «Celtics» corta el trozo
    assert all(len(t[2]) <= 3 for t in tr)
    assert tr[0][1] == 1.0 and tr[0][3] == (0.0, 0.2)           # dura hasta el siguiente y guarda el inicio de cada palabra


def test_resolver_voces():
    assert voz.resolver("es-MX-JorgeNeural")[0] == "edge"
    assert voz.resolver("nPczCjzI2devNBz4zQrH")[0] == "eleven"
    assert voz.resolver(("edge", "x", "+0%", "+0Hz")) == ("edge", "x", "+0%", "+0Hz")


def test_sin_motor_no_usa_gtts(monkeypatch, tmp_path):
    monkeypatch.setattr(voz, "clave_eleven", lambda: "")
    monkeypatch.setattr(voz, "edge_disponible", lambda: False)
    assert voz.sintetizar("hola", tmp_path / "a.mp3", "es-MX-JorgeNeural") == (None, [])
    assert "edge-tts" in voz.sintetizar.error


def test_subtitulos_sincronizados_con_la_voz():
    import video_pro as VP

    class E:
        audio, dur_a, lead, dur, min, caption = "x.wav", 2.0, 0.0, 2.5, 2.5, "texto de pantalla"
        palabras_voz = [(0.1, 0.3, "Boston"), (0.3, 0.6, "gana"), (0.9, 1.2, "siete")]

        def fijar(self, d):
            pass

    class Ctx:
        pass
    e = E()
    VP._fijar(Ctx(), [e])
    assert e.chunks[0][2] == ("BOSTON", "GANA") and e.chunks[0][3] == (0.1, 0.3)
    assert e.chunks[1][2] == ("SIETE",)


def test_sin_licencia_no_hay_fotos_ni_escudos(monkeypatch):
    import fotos_espn
    import video_analisis as V
    monkeypatch.setattr(fotos_espn, "activas", lambda: False)
    llamadas = []
    monkeypatch.setattr(V, "_bajar_logo", lambda url: llamadas.append(url) or b"img")
    assert V._foto_jugador(1966) is None
    eq = {"nombre": "Boston Celtics", "abbr": "BOS", "color": "007A33", "escudo": "https://x/bos.png"}
    assert V._info_equipo(eq)["logo"] is None
    assert llamadas == []                                       # ni siquiera se descargan
    assert V._info_equipo(eq, escudo=True)["logo"] == b"img"


def test_solo_el_admin_ve_el_creador(monkeypatch):
    import auth
    import video_analisis as V
    vistos = []
    monkeypatch.setattr(auth, "es_admin", lambda: False)
    monkeypatch.setattr(V.st, "info", lambda m, *a, **k: vistos.append(m))
    monkeypatch.setattr(V.st, "title", lambda *a, **k: vistos.append("TITULO"))
    V.render()
    assert vistos == ["Esta sección es solo para administradores."]


def test_app_esconde_la_seccion_a_quien_no_es_admin():
    src = open("app.py", encoding="utf-8").read()
    assert 'in (DIAGNOSTICO, VIDEO) and not auth.es_admin()' in src
    i = src.index('key="sb_admin_video"')
    assert "if auth.es_admin():" in src[i - 400:i]             # el botón del menú solo se dibuja para administradores
