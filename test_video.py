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
    monkeypatch.setattr(voz, "clave_gemini", lambda: "")
    monkeypatch.setattr(voz, "clave_openai", lambda: "")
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


def test_edge_junta_palabras_y_se_separan():
    out = voz.palabras_pantalla([(1.0, 1.5, "3 coma"), (1.5, 2.4, "57")])
    assert out == [(1.0, 2.4, "3,57")]


def test_gemini_es_la_primera_voz_si_hay_clave(monkeypatch):
    monkeypatch.setattr(voz, "clave_gemini", lambda: "k")
    monkeypatch.setattr(voz, "clave_eleven", lambda: "")
    monkeypatch.setattr(voz, "clave_openai", lambda: "")
    monkeypatch.setattr(voz, "edge_disponible", lambda: True)
    ops = voz.voces()
    assert next(iter(ops.values()))[0] == "gemini" and voz.premium()
    assert any(v[0] == "edge" for v in ops.values())                  # el respaldo sigue en la lista


def test_si_gemini_falla_usa_el_respaldo(monkeypatch, tmp_path):
    monkeypatch.setattr(voz, "clave_gemini", lambda: "k")
    monkeypatch.setattr(voz, "clave_eleven", lambda: "")
    monkeypatch.setattr(voz, "clave_openai", lambda: "")
    monkeypatch.setattr(voz, "edge_disponible", lambda: True)

    def falla(*a):
        raise RuntimeError("cupo agotado")

    def edge(texto, ruta, *a):
        open(ruta, "wb").write(b"x" * 900)
        return [(0.0, 0.3, "hola")]
    monkeypatch.setattr(voz, "_gemini", falla)
    monkeypatch.setattr(voz, "_edge", edge)
    motor, pal = voz.sintetizar("hola", tmp_path / "a.mp3", "Gemini · Puck (alegre, juvenil)")
    assert motor == "voz neuronal de Microsoft" and pal and "cupo agotado" in voz.sintetizar.error


def test_dato_protagonista_de_cada_clave():
    import video_pro as VP
    assert VP.dato_clave("Boston gana 7 de sus últimos 10 contra el handicap") == (7, 10, "/10")
    assert VP.dato_clave("Récord de 8-2 en casa") == (8, 10, "-2")
    assert VP.dato_clave("Anotan el 62% de sus tiros") == (62, 100, "%")
    assert VP.dato_clave("Juegan el segundo día de un back-to-back") is None


def test_camara_y_latigazo_mantienen_el_tamano():
    from PIL import Image
    import video_fx as FX
    a, b = Image.new("RGB", (108, 192), (200, 0, 0)), Image.new("RGB", (108, 192), (0, 0, 200))
    im, vel = FX.camara(a, 0.05, 2.0, 1.0, 0.5, 1)
    assert im.size == a.size and vel > 0                               # al entrar la cámara se mueve rápido
    assert FX.camara(a, 1.0, 2.0, 1.0)[1] == 0                         # a mitad de escena, sin desenfoque
    for k in (0.0, 0.5, 1.0):
        for d in range(4):
            assert FX.latigazo(a, b, k, d).size == a.size
    assert FX.latigazo(a, b, 1.0, 0).getpixel((50, 90))[2] > 150       # al terminar se ve la escena nueva


def test_la_clave_se_encuentra_aunque_quede_dentro_de_una_seccion(monkeypatch):
    import streamlit as st
    falsos = {"FIREBASE_CREDENTIALS": "{...}", "auth": {"redirect_uri": "x", "google": {"client_id": "y",
                                                                                         "GEMINI_API_KEY": " 'AIza-123' "}}}
    monkeypatch.setattr(st, "secrets", falsos)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    assert voz.clave_gemini() == "AIza-123"
    assert voz.clave_openai() == ""


def test_foto_libre_se_vuelve_tarjeta_con_credito():
    import io
    from PIL import Image
    import video_analisis as V
    buf = io.BytesIO()
    Image.new("RGB", (400, 300), (200, 30, 30)).save(buf, "JPEG")
    png = V.foto_tarjeta(buf.getvalue(), "007A33", "Foto: Autor · CC BY-SA 4.0")
    im = Image.open(io.BytesIO(png))
    assert im.mode == "RGBA" and im.height > im.width                 # vertical y con transparencia (esquinas)
    assert im.getpixel((0, 0))[3] == 0 and im.getpixel((im.width // 2, im.height // 2))[3] == 255


def test_portada_golpea_desde_el_primer_cuadro():
    import video_pro as VP
    datos = {"formato": (1080, 1920), "cine": False, "movimiento": False, "picks": [{"mercado": "Total", "seleccion": "Más de", "linea": "220.5"}],
             "visita": {"nombre": "Los Angeles Lakers", "abbr": "LAL", "color": "552583"},
             "local": {"nombre": "Boston Celtics", "abbr": "BOS", "color": "007A33"}}
    c = VP._CtxP(datos)
    esc = VP._armar(c, False)
    VP._fijar(c, esc)
    hook = esc[0]
    assert hook.nombre == "hook"
    from PIL import ImageChops
    cuadro0 = VP._cuadro(c, hook, 0.0, 0.0)
    dif = ImageChops.difference(cuadro0, c.bg(0.0)).convert("L").point(lambda v: 255 if v > 40 else 0)
    assert dif.getbbox() is not None and sum(dif.histogram()[255:]) > 0.05 * 1080 * 1920   # ya hay mucho en pantalla
    assert any(n == "hit" and abs(tt - VP.CHOQUE) < 0.01 for tt, n in hook.sfx)          # el golpe suena en el choque


def test_nba_en_el_buscador_de_fotos_libres():
    import fotos_jugadores as FJ
    assert "nba" in FJ._CLAVES and FJ.credito("Nadie Inexistente", "nba") is None


def test_con_jugadores_sigue_entrando_una_clave():
    import video_pro as VP
    datos = {"formato": (1080, 1920), "max_s": 30, "gancho": "Celtics contra Lakers",
             "picks": [{"mercado": "Handicap", "seleccion": "Boston Celtics", "linea": "-4.5", "cuota": "1.91"}],
             "explicacion": "Boston gana 7 de sus últimos 10.\nLos Lakers juegan un back-to-back.",
             "proyeccion": {"pts_v": 108, "pts_l": 115, "prob_l": None},
             "visita": {"nombre": "Los Angeles Lakers", "abbr": "LAL", "color": "552583"},
             "local": {"nombre": "Boston Celtics", "abbr": "BOS", "color": "007A33"},
             "jugadores": [{"nombre": "Jayson Tatum", "ppg": 27.4, "rol": "figura", "lado": "l", "equipo": "Celtics"},
                           {"nombre": "LeBron James", "ppg": 24.1, "rol": "figura", "lado": "v", "equipo": "Lakers"},
                           {"nombre": "Luka Doncic", "ppg": 28.9, "rol": "baja", "fuera": True, "lado": "v", "equipo": "Lakers"}]}
    c = VP._CtxP(datos)
    nombres = [e.nombre for e in VP._armar(c, True)]
    assert {"baja", "duelo", "clave"} <= set(nombres) and c.puntos_usados >= 1
