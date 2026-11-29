"""Fútbol · Líneas: cálculo de las series y dibujo de la tarjeta (con una pantalla falsa, sin Streamlit)."""
import contextlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import ficha_linea as fl  # noqa: E402
import football_extra as fx  # noqa: E402


def _partidos():
    nan = np.nan
    return pd.DataFrame({
        "Date": pd.to_datetime(["2026-01-15", "2026-01-01", "2026-01-08"]),      # a propósito desordenadas
        "Temporada": ["2526"] * 3,
        "HomeTeam": ["Arsenal", "Arsenal", "Chelsea"], "AwayTeam": ["Dover", "Brighton", "Arsenal"],
        "FTHG": [1, 2, 0], "FTAG": [1, 1, 3],
        "HTHG": [nan, 1, 0], "HTAG": [0, 0, 2],
        "HC": [8, 6, 5], "AC": [2, 4, 7], "HY": [2, 1, 3], "AY": [2, 2, 0]})


def _t():
    return fx.largo_ext(_partidos())


def test_largo_ext_trae_amarillas_del_rival():
    t = _t().set_index(["Equipo", "Rival"])
    assert t.loc[("Arsenal", "Brighton"), "AmarillasRival"] == 2      # AY del partido 1







# ------------------------------------------------------------------ ficha_linea.render con pantalla falsa
class _Widget:
    """Cualquier widget o contenedor que la tarjeta pida y que la prueba no necesita mirar."""

    def __call__(self, *a, **k):
        if "value" in k:
            return k["value"]
        return self

    def __getattr__(self, nombre):
        return _Widget()

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def __iter__(self):
        return iter(())

    def __bool__(self):
        return False


class _Col(_Widget):
    def radio(self, etiqueta, opciones, **k):
        i = k.get("index", 0)
        return None if i is None else opciones[i]

    def number_input(self, etiqueta, *a, **k):
        return k["value"] if "value" in k else a[2]

    def markdown(self, texto, **k):
        _PANTALLA_ACTUAL[0].html.append(texto)


_PANTALLA_ACTUAL = [None]


class _Pantalla(_Widget):
    def __init__(self):
        self.html, self.avisos = [], []
        self.session_state = {}
        _PANTALLA_ACTUAL[0] = self

    def columns(self, spec, **k):
        return [_Col() for _ in range(len(spec) if isinstance(spec, (list, tuple)) else spec)]

    def markdown(self, texto, **k):
        self.html.append(texto)

    def caption(self, texto, **k):
        self.avisos.append(texto)

    info = caption

    def container(self, **k):
        return contextlib.nullcontext()


def _dibujar(monkeypatch, **kw):
    pantalla = _Pantalla()
    monkeypatch.setattr(fl, "st", pantalla)
    monkeypatch.setattr(fl.estilos, "cargar", lambda *a: None)
    fl.render(**kw)
    html = "".join(h for h in pantalla.html if not h.lstrip().startswith("<style"))   # solo el contenido, no el CSS
    return html, pantalla


def test_tarjeta_futbol_linea_termina_en_medio(monkeypatch):
    html, _ = _dibujar(monkeypatch, nombre="Arsenal", foto_url=None, contexto="ambos equipos",
                       series={"Goles": [3, 1, 2, 4, 2, 3]}, key="k", medios=True)
    assert 'class="fl-linea">2.5<' in html            # mediana 2.5 -> línea 2.5
    assert "<b>50%</b>" in html and "3 de 6" in html
    assert "<img" not in html                         # sin foto no hay <img>


def test_tarjeta_etiquetas_cortas_y_nombre_completo(monkeypatch):
    series = {"Goles": [3, 1, 2]}
    rivales = {"Goles": [("BRI", "Brighton"), ("CHE", "Chelsea"), ("DOV", "Dover")]}
    html, _ = _dibujar(monkeypatch, nombre="Arsenal", foto_url=None, contexto="x", series=series,
                       rivales=rivales, key="k", medios=True)
    # la sigla va bajo la barra; el nombre completo, en la ayuda emergente y la etiqueta accesible de la barra
    assert "<span>BRI</span>" in html and 'aria-label="Partido 1 de 3 (Brighton)' in html


def test_tarjeta_rivales_desalineados_no_dibujan_etiquetas(monkeypatch):
    html, _ = _dibujar(monkeypatch, nombre="X", foto_url=None, contexto="x", series={"Goles": [3, 1, 2]},
                       rivales=["solo uno"], key="k")
    assert "fl-riv" not in html


def test_tarjeta_nba_sigue_igual(monkeypatch):
    html, _ = _dibujar(monkeypatch, nombre="Kevin Durant", foto_url="https://a.espncdn.com/x.png", contexto="HOU",
                       series={"PTS": [20, 25, 30, 18]}, rivales=["LAL", "DEN", "BOS", "MIA"], key="k")
    assert 'class="fl-linea">22.5<' in html and "<img" in html and "<span>LAL</span>" in html


def test_tarjeta_sin_series_avisa(monkeypatch):
    _, pantalla = _dibujar(monkeypatch, nombre="X", foto_url=None, contexto="x", series={}, key="k")
    assert pantalla.avisos and not pantalla.html
