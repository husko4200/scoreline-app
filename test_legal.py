"""Privacidad y créditos: fotos libres con su crédito, la página legal y la opción de quitar las fotos de ESPN."""
import fotos_espn
import fotos_jugadores as fj
import legal


def _info(repo, licencia="CC BY-SA 4.0", autor='<a href="x">Barcex</a>', no_libre=None):
    meta = {"LicenseShortName": {"value": licencia}, "Artist": {"value": autor}, "LicenseUrl": {"value": "https://cc/by-sa"}}
    if no_libre:
        meta["NonFree"] = {"value": no_libre}
    return {"title": "File:Carlos Alcaraz.jpg", "imagerepository": repo,
            "imageinfo": [{"extmetadata": meta, "descriptionurl": "https://commons.wikimedia.org/wiki/File:Carlos_Alcaraz.jpg"}]}


def test_solo_fotos_libres_de_commons_con_autor_y_licencia():
    c = fj.credito_de(_info("shared"))
    assert c == {"autor": "Barcex", "licencia": "CC BY-SA 4.0", "url_licencia": "https://cc/by-sa",
                 "archivo": "Carlos Alcaraz.jpg", "pagina": "https://commons.wikimedia.org/wiki/File:Carlos_Alcaraz.jpg"}
    assert fj.credito_de(_info("local")) is None                      # archivo de Wikipedia en inglés («uso legítimo»)
    assert fj.credito_de(_info("shared", no_libre="true")) is None
    assert fj.credito_de(_info("shared", licencia="")) is None        # sin licencia conocida no se usa
    assert fj.credito_de(_info("shared", autor=""))["autor"] == "Autor no indicado"


def test_pagina_de_privacidad_y_creditos(monkeypatch):
    monkeypatch.setattr(legal, "_config", lambda n: {"LEGAL_RESPONSABLE": "Axel V.", "LEGAL_CORREO": "hola@x.cl"}.get(n, ""))
    priv = legal.privacidad_html()
    for clave in ("Ley 21.719", "Mayores de 18", "Estados Unidos", "Groq", "no tu IP", "30 días", "mailto:hola@x.cl", "Axel V."):
        assert clave in priv, clave
    monkeypatch.setattr(legal, "_config", lambda n: "")
    assert "se publicará en esta página" in legal.contacto_html()
    foto = {"nombre": "Carlos Alcaraz", "autor": "Barcex", "licencia": "CC BY-SA 4.0", "url_licencia": "https://cc/by-sa",
            "pagina": "https://commons.wikimedia.org/wiki/File:Carlos_Alcaraz.jpg"}
    cred = legal.creditos_html([foto])
    assert "no está afiliado" in cred and "Barcex" in cred and "Ver en Commons" in cred
    assert "Sackmann" not in cred and "BY-NC" not in cred              # licencia no comercial: no se usa
    assert "retire un contenido" in cred and "silueta" in cred
    assert "Todavía no se ha mostrado" in legal.creditos_html([])


def test_terminos_y_condiciones(monkeypatch):
    monkeypatch.setattr(legal, "_config", lambda n: {"LEGAL_RESPONSABLE": "Axel V.", "LEGAL_CORREO": "hola@x.cl"}.get(n, ""))
    t = legal.terminos_html()
    for clave in ("No es una casa de apuestas", "no son asesoría", "Mayores de 18", "Servicio gratuito",
                  "no vendemos planes", "acceso ampliado", "por invitación", "Sin publicidad", "Ley 19.496", "SERNAC",
                  "Axel V.", "mailto:hola@x.cl", "inteligencia artificial", legal.PLAZO_RETIRO):
        assert clave in t, clave
    assert "9.990" not in t and "retracto" not in t                    # sin venta no hay precio ni retracto
    import planes
    monkeypatch.setattr(planes, "PROMOCIONAR_PRO", True)
    con_venta = legal.terminos_html()
    assert "9.990 CLP" in con_venta and "retracto" in con_venta and "3 bis" in con_venta
    assert "Términos" in legal.VISTAS


def test_fotos_de_espn_apagadas_por_defecto(monkeypatch):
    monkeypatch.delenv("FOTOS_JUGADORES", raising=False)
    assert fotos_espn.activas() is False                              # sin licencia no se muestran
    monkeypatch.setenv("FOTOS_JUGADORES", "si")
    assert fotos_espn.activas() is True
    monkeypatch.setenv("FOTOS_JUGADORES", "no")
    assert fotos_espn.activas() is False
    import recorte
    assert recorte.cabezas(["https://a.espncdn.com/i/headshots/nba/players/full/1.png"]) == ({}, 0)
    assert fotos_espn.PATRON in "https://a.espncdn.com/i/headshots/nba/players/full/1.png"


def test_filtro_del_servidor_cambia_las_fotos_por_la_silueta():
    nba = "https://a.espncdn.com/i/headshots/nba/players/full/3202.png"
    futbol = "https://a.espncdn.com/i/headshots/soccer/players/full/1.png"
    combiner = "https://a.espncdn.com/combiner/i?img=/i/headshots/nba/players/full/1.png&w=96"
    logo = "https://a.espncdn.com/i/teamlogos/nba/500/lal.png"
    html = (f'<img src="{nba}"><img src=\'{futbol}\'><div style="background:url({combiner})"></div>'
            f'<img src="{logo}">')
    limpio = fotos_espn.limpiar(html)
    assert "headshots" not in limpio and limpio.count(fotos_espn.SILUETA) == 3
    assert logo in limpio                                             # los escudos no cambian
    assert "'" not in fotos_espn.SILUETA and '"' not in fotos_espn.SILUETA
    assert fotos_espn.limpiar(None) is None and fotos_espn.limpiar(b"x") == b"x"
    vistos = []
    envuelta = fotos_espn._envolver(lambda yo, body, **k: vistos.append((body, k)), idx_texto=1)
    envuelta(object(), f'<img src="{nba}">', unsafe_allow_html=True)
    envuelta(object(), body=nba)
    assert all("headshots" not in b for b, _ in vistos)
    assert fotos_espn._envolver(envuelta) is envuelta                 # no se envuelve dos veces
