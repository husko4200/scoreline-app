import chatbot_ai
import inicio

PARTIDO = {"id": "401", "state": "post", "hora": "Finalizado", "liga": "NBA", "prob_h": 8, "prob_a": 92,
           "home": {"nombre": "Wizards", "score": "91"}, "away": {"nombre": "Magic", "score": "116"}}


def test_contexto_del_partido_a_analizar(monkeypatch):
    monkeypatch.setattr(inicio, "_resumen_dia", lambda: ({}, [PARTIDO]))
    ctx, local = chatbot_ai._contexto_partido("401")
    assert ctx.startswith("PARTIDO A ANALIZAR: Wizards (local) vs Magic (visita)")
    assert "finalizado 91-116" in ctx and "Wizards 8% / Magic 92%" in ctx
    assert "**Wizards vs Magic**" in local and "favorito: **Magic**" in local


def test_partido_desconocido_no_agrega_nada(monkeypatch):
    monkeypatch.setattr(inicio, "_resumen_dia", lambda: ({}, [PARTIDO]))
    assert chatbot_ai._contexto_partido("999") == ("", "")
