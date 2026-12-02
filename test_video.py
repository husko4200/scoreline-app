"""Creador de video: solo administradores, voz natural con subtítulos sincronizados y sin fotos ni logos sin licencia."""
import re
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


def _pr_falso():
    return {"pts_l": 112.0, "pts_v": 104.0, "margen": 8.0, "total": 216.0, "p_local": 0.74,
            "hist_l": {"ats": (8, 10), "over": (3, 10)}, "hist_v": {"ats": (5, 10), "over": (4, 10)},
            "jug_l": {"jt": {"nombre": "Jayson Tatum", "ppg": 27.2}, "jb": {"nombre": "Jaylen Brown", "ppg": 23.0}},
            "jug_v": {"ld": {"nombre": "Luka Dončić", "ppg": 33.0}, "lj": {"nombre": "LeBron James", "ppg": 24.0}},
            "raw_bajas_l": [], "raw_bajas_v": [{"Jugador": "Luka Dončić", "Estado": "Out"}],
            "mh_l": [{"m": m, "fecha": "2026-11-30"} for m in (5, 9, -2, 12, 7)], "mh_v": [{"m": m} for m in (-3, 4, -8, 2, -1)],
            "fat_l": {"b2b": False, "tres4": False, "gira": 0}, "fat_v": {"b2b": True, "tres4": False, "gira": 2},
            "h2h": [{"pl": 110, "pv": 101}], "duelo": [("Triples", 16.0, 12.0, True)]}


def test_guion_automatico_con_datos(monkeypatch):
    import analisis_auto as A
    import video_pro as VP
    monkeypatch.setattr(A, "_pronostico", lambda *a: _pr_falso())
    monkeypatch.setattr(A, "_ids_plantel", lambda tid: {})
    v = {"id": "13", "nombre": "Los Angeles Lakers"}
    l = {"id": "2", "nombre": "Boston Celtics"}
    picks = [{"mercado": "Handicap", "seleccion": "Boston Celtics", "linea": "-4.5"},
             {"mercado": "Total", "seleccion": "Menos de", "linea": "221.5"}]
    r = A.generar(v, l, picks, None)
    lineas = r["texto"].splitlines()
    assert lineas[0].startswith("HANDICAP: Proyectamos a los Celtics ganando por 8: cubre el -4.5")
    assert any(x.startswith("BAJA: Dončić (Lakers) no juega") for x in lineas)
    assert any("Los Lakers juegan su segundo partido en dos noches" in x for x in lineas)
    assert r["gancho"] == "Los Lakers sin Dončić: ¿les alcanza?"
    assert r["cierre"].startswith("Mi lectura")                       # el modelo respalda las dos jugadas
    assert {(j["rol"], j["nombre"]) for j in r["jugadores"]} >= {("figura", "Jayson Tatum"), ("figura", "LeBron James"),
                                                                 ("baja", "Luka Dončić")}
    assert r["proyeccion"]["prob_l"] == 74.0
    # cada punto tiene su versión hablada, sin símbolos: es la que lee la voz del video
    c = VP._CtxP({"explicacion": r["texto"], "voz_map": r["voz_map"]})
    hablada = c.voz_map["proyectamos a los celtics ganando por 8: cubre el -4.5"]
    assert hablada == "Nuestro modelo ve a los Celtics ganando por 8, y eso cubre el menos 4 y medio."
    assert all(not re.search(r"[-+%]\d|\d\.\d", h) for h in r["voz_map"].values())


def test_la_voz_no_se_traba_con_nombres_ni_siglas():
    import video_pro as VP
    t = VP._limpio_voz("Jokić vs Šengün: Moneyline y handicap")
    assert t == "Jokich contra Shengün: ganador y hándicap."
    subs = VP._bien_escritas([(0.0, 0.4, "JOKICH"), (0.4, 0.8, "contra")])
    assert subs[0][2] == "JOKIĆ" and subs[1][2] == "contra"        # en pantalla, el nombre bien escrito


def test_deepgram_y_cupo_de_gemini(monkeypatch, tmp_path):
    import requests

    class R:
        def __init__(self, code, content=b"", text=""):
            self.status_code, self.content, self.text = code, content, text
    llamadas = []
    monkeypatch.setattr(requests, "post", lambda url, **k: llamadas.append((url, k)) or (
        R(429, text='{"error": {"message": "Quota exceeded for metric: generate_requests_per_model_per_day, PerDay"}}')
        if "generativelanguage" in url else R(200, b"\xff" * 4000)))
    monkeypatch.setattr(voz, "_modelo_gemini", lambda c: "gemini-tts")
    monkeypatch.setattr(voz, "estimar_palabras", lambda ruta, texto: [(0.0, 0.5, "hola")])
    monkeypatch.setattr(voz, "clave_gemini", lambda: "g")
    monkeypatch.setattr(voz, "clave_deepgram", lambda: "d")
    monkeypatch.setattr(voz, "clave_chirp", lambda: "")
    monkeypatch.setattr(voz, "clave_eleven", lambda: "")
    monkeypatch.setattr(voz, "clave_openai", lambda: "")
    monkeypatch.setattr(voz, "_GEMINI_AGOTADO", {"hasta": 0.0})
    import time
    t0 = time.time()
    motor, pal = voz.sintetizar("hola", tmp_path / "a.mp3", "Gemini · Fenrir (enérgico, locutor) ★")
    assert motor == "Deepgram Aura-2" and time.time() - t0 < 5          # sin esperar: el cupo del día no vuelve en 40 s
    assert voz.gemini_agotado() and next(iter(voz.voces().values()))[0] == "deepgram"
    url, k = llamadas[-1]
    assert url.endswith("/v1/speak") and k["params"]["model"] == "aura-2-luciano-es" and k["headers"]["Authorization"] == "Token d"


def _datos_arena():
    return {"formato": (1080, 1920), "mundo": True, "cine": False, "gancho": "Los Lakers sin Dončić: ¿les alcanza?",
            "picks": [{"mercado": "Handicap", "seleccion": "Boston Celtics", "linea": "-4.5", "cuota": "1.91"}],
            "explicacion": "FORMA: Los Celtics ganaron 7 de sus últimos 10.",
            "proyeccion": {"pts_v": 105, "pts_l": 110, "prob_l": 66},
            "visita": {"nombre": "Los Angeles Lakers", "abbr": "LAL", "color": "552583"},
            "local": {"nombre": "Boston Celtics", "abbr": "BOS", "color": "007A33"},
            "jugadores": [{"nombre": "Luka Dončić", "ppg": 33.0, "rol": "baja", "fuera": True, "lado": "v", "equipo": "Lakers"}]}


def test_arena_animada_lo_dicho_ocurre_en_pantalla():
    import video_pro as VP
    import video_mundo as VM
    c = VP._CtxP(_datos_arena())
    assert c.usa_mundo
    esc = VP._armar(c, False)
    baja = next(e for e in esc if e.nombre == "baja")
    # la voz dice «Ojo: Dončić no juega. Menos 33 puntos.»: la etiqueta, la caída y el contador caen en esas palabras
    baja.chunks = [(0.0, 0.6, ("OJO", "DONČIĆ"), (0.1, 0.4)), (0.6, 1.4, ("NO", "JUEGA"), (0.7, 0.95)),
                   (1.4, 2.2, ("MENOS", "33", "PUNTOS"), (1.5, 1.7, 1.9))]
    baja.palabras_voz = [(0.1, 0.3, "Ojo"), (0.4, 0.6, "Donchich")]
    VP._limpio_voz("Ojo: Dončić no juega.")                        # así lo prepara el video antes de mandarlo a la voz
    VM.preparar(c, [baja])
    assert baja.ev["nombre"] == 0.4 and baja.ev["cae"] == 0.95 and baja.ev["num"] == 1.7
    assert any(abs(t - 0.95) < 0.01 and s == "drop" for t, s in baja.sfx)
    assert VM._mostrar("DONČIĆ", baja.caso) == "Dončić" and VM._mostrar("JUEGA.", baja.caso) == "juega."


def test_arena_dibuja_todas_las_escenas():
    import video_pro as VP
    c = VP._CtxP(_datos_arena())
    esc = VP._armar(c, False)
    VP._fijar(c, esc)
    assert {"hook", "baja", "clave", "picks", "cta"} <= {e.nombre for e in esc}
    for e in esc:
        for t in (0.0, e.dur * 0.6):
            im = VP._cuadro(c, e, t, t)
            assert im.size == (1080, 1920) and im.mode == "RGB"


def test_tiros_reparten_aciertos():
    import video_mundo as VM
    assert VM._tiros(7, 10).count(True) == 7 and len(VM._tiros(7, 10)) == 10
    assert VM._tiros(62, 100).count(True) == 6                    # un porcentaje se muestra en 10 tiros
    assert VM._tiros(8, 10)[-1] is True


def test_cache_de_la_arena_tiene_tope_de_memoria():
    import video_mundo as VM
    from PIL import Image

    @VM._cache_mb(1)
    def hoja(i):
        return Image.new("RGBA", (256, 256))           # 256 KB cada una

    for i in range(10):
        hoja(i)
    aciertos, fallos, mb = hoja.cache_info()
    assert fallos == 10 and mb <= 1                     # nunca pasa de 1 MB: suelta las más viejas
    hoja(9)
    assert hoja.cache_info()[0] == 1                    # la reciente sigue guardada
    VM.limpiar()
    assert hoja.cache_info()[2] == 0
