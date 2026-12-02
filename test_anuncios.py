import anuncios


class _Secrets(dict):
    def get(self, k, d=None):
        return super().get(k, d)


def test_por_defecto_es_simulacion(monkeypatch):
    monkeypatch.setattr(anuncios.st, "secrets", _Secrets())
    cfg = anuncios.configuracion()
    assert cfg["modo"] == "simulacion"
    assert "anuncio de prueba" in anuncios.creativo_html(cfg)


def test_no_hay_demo_de_apuestas():
    assert "apuestas" not in anuncios.DEMOS
    vueltas = {anuncios.demo_actual(t * anuncios._SEG_ROTACION) for t in range(8)}
    assert vueltas == {"tienda", "streaming"}
    # fijar «apuestas» en los secretos ya no muestra una casa de apuestas ficticia
    html = anuncios.creativo_html({"modo": "simulacion", "demo": "apuestas"})
    assert "apuesta" not in html.lower()


def test_anuncio_de_apuestas_exige_licencia_y_aviso(monkeypatch):
    base = {"modo": "propio", "titulo": "Casa X", "url": "https://x.cl", "categoria": "apuestas"}
    monkeypatch.setattr(anuncios.st, "secrets", _Secrets(ANUNCIOS={"superior": base}))
    assert anuncios.configuracion()["modo"] == "simulacion"           # sin autorización no se publica
    monkeypatch.setattr(anuncios.st, "secrets",
                        _Secrets(ANUNCIOS={"superior": {**base, "licencia": "Autorización N° 123"}}))
    html = anuncios.creativo_html(anuncios.configuracion())
    assert 'href="https://x.cl"' in html and "+18" in html and "Juega con responsabilidad" in html
    assert "Autorización N° 123" in html


def test_simulacion_solo_la_ve_el_administrador(monkeypatch):
    llamadas = []
    monkeypatch.setattr(anuncios.st, "secrets", _Secrets())
    monkeypatch.setattr(anuncios, "_sin_anuncios", lambda: False)
    monkeypatch.setattr(anuncios.st, "markdown", lambda *a, **k: llamadas.append(a))
    monkeypatch.setattr(anuncios, "_es_admin", lambda: False)
    anuncios.banner_superior()
    assert llamadas == []


def test_desactivado_y_propio(monkeypatch):
    monkeypatch.setattr(anuncios.st, "secrets", _Secrets(ANUNCIOS={"superior": {"activo": False}}))
    assert anuncios.configuracion() is None

    propio = {"modo": "propio", "titulo": "Zapatillas -30%", "url": "https://ejemplo.cl", "cta": "Ver oferta"}
    monkeypatch.setattr(anuncios.st, "secrets", _Secrets(ANUNCIOS={"superior": propio}))
    html = anuncios.creativo_html(anuncios.configuracion())
    assert 'href="https://ejemplo.cl"' in html and 'rel="sponsored' in html and "Ver oferta" in html


def test_propio_incompleto_vuelve_a_la_simulacion(monkeypatch):
    monkeypatch.setattr(anuncios.st, "secrets", _Secrets(ANUNCIOS={"superior": {"modo": "propio", "titulo": "Sin url"}}))
    assert anuncios.configuracion()["modo"] == "simulacion"


def test_pro_no_ve_anuncios(monkeypatch):
    llamadas = []
    monkeypatch.setattr(anuncios, "_sin_anuncios", lambda: True)
    monkeypatch.setattr(anuncios.st, "markdown", lambda *a, **k: llamadas.append(a))
    anuncios.banner_superior()
    assert llamadas == []
