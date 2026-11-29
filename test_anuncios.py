import anuncios


class _Secrets(dict):
    def get(self, k, d=None):
        return super().get(k, d)


def test_por_defecto_es_simulacion(monkeypatch):
    monkeypatch.setattr(anuncios.st, "secrets", _Secrets())
    cfg = anuncios.configuracion()
    assert cfg["modo"] == "simulacion"
    assert "anuncio de prueba" in anuncios.creativo_html(cfg)


def test_demo_de_apuestas_lleva_aviso_18_y_se_puede_fijar(monkeypatch):
    monkeypatch.setattr(anuncios.st, "secrets", _Secrets(ANUNCIOS={"superior": {"demo": "apuestas"}}))
    html = anuncios.creativo_html(anuncios.configuracion())
    assert "is-apuestas" in html and "+18" in html and "Juega con responsabilidad" in html
    assert "Marca ficticia" not in html and 'class="sl-ad-prueba">anuncio de prueba' in html
    assert 'aria-label="2bet"' in html
    for clave in ("tienda", "streaming"):
        assert "+18" not in anuncios.creativo_html({"modo": "simulacion", "demo": clave})


def test_rotacion_da_mas_vueltas_a_la_casa_de_apuestas():
    vueltas = [anuncios.demo_actual(t * anuncios._SEG_ROTACION) for t in range(8)]
    assert vueltas.count("apuestas") == 4 and {"tienda", "streaming"} <= set(vueltas)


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
