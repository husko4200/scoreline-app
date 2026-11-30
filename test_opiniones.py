"""Opiniones: validación, una opinión por cuenta, permisos para borrar, resumen y orden."""
from datetime import datetime, timedelta, timezone

import pytest

import opiniones as op


@pytest.fixture(autouse=True)
def memoria(monkeypatch):
    monkeypatch.setattr(op, "_MEMORIA_TESTS", {})
    yield


def test_validar_estrellas_y_largo():
    assert op.validar(0, "Muy buena app, la uso a diario") == "Elige de 1 a 5 estrellas."
    assert op.validar(6, "Muy buena app, la uso a diario") == "Elige de 1 a 5 estrellas."
    assert op.validar(None, "Muy buena app, la uso a diario") == "Elige de 1 a 5 estrellas."
    assert "al menos" in op.validar(5, "   corta   ")
    assert "hasta" in op.validar(5, "x" * (op.MAX_LETRAS + 1))
    assert op.validar(4, "Muy buena app, la uso a diario") is None


def test_limpiar_texto_quita_espacios_y_lineas_de_mas():
    assert op.limpiar_texto("  Hola   mundo \r\n\n\n\n  chao  ") == "Hola mundo\n\nchao"


def test_una_opinion_por_cuenta_que_se_edita():
    ok, msg = op.publicar("Ana@Mail.com", "Ana", 4, "Me gustan mucho las rachas de la NBA")
    assert ok and "Gracias" in msg
    creado = op.de_usuario("ana@mail.com")["creado"]
    ok, msg = op.publicar("ana@mail.com", "Ana", 5, "Ahora con Simulaciones IA es todavía mejor")
    assert ok and msg.startswith("Actualizamos")
    todas = op.listar()
    assert len(todas) == 1
    assert todas[0]["estrellas"] == 5 and todas[0]["creado"] == creado and todas[0]["editado"]


def test_publicar_sin_sesion_o_invalido_no_guarda():
    assert op.publicar("", "Nadie", 5, "Texto suficientemente largo")[0] is False
    assert op.publicar("b@mail.com", "B", 5, "corta")[0] is False
    assert op.listar() == []


def test_solo_el_autor_o_un_admin_pueden_borrar():
    op.publicar("autor@mail.com", "Autor", 1, "No me cargan los marcadores en vivo")
    oid = op.id_de("autor@mail.com")
    ok, msg = op.eliminar(oid, "otro@mail.com", es_admin=False)
    assert not ok and "administrador" in msg and len(op.listar()) == 1
    assert op.eliminar(oid, "admin@deporte.com", es_admin=True)[0] is True
    assert op.listar() == []
    op.publicar("autor@mail.com", "Autor", 2, "Otra vez probando la caja de opiniones")
    assert op.eliminar(oid, "AUTOR@mail.com", es_admin=False)[0] is True


def test_resumen_promedio_y_reparto():
    lista = [{"estrellas": 5}, {"estrellas": 5}, {"estrellas": 4}, {"estrellas": 1}]
    r = op.resumen(lista)
    assert r["total"] == 4 and r["promedio"] == 3.8 and r["por_estrella"] == {5: 2, 4: 1, 3: 0, 2: 0, 1: 1}
    assert op.resumen([])["promedio"] == 0.0


def test_ordenar_y_filtrar():
    lista = [{"id": "a", "estrellas": 3, "creado": "2026-11-01T10:00:00+00:00"},
             {"id": "b", "estrellas": 5, "creado": "2026-11-20T10:00:00+00:00"},
             {"id": "c", "estrellas": 5, "creado": "2026-11-25T10:00:00+00:00"},
             {"id": "d", "estrellas": 1, "creado": "2026-11-10T10:00:00+00:00", "editado": "2026-11-29T10:00:00+00:00"}]
    assert [o["id"] for o in op.ordenar(lista)] == ["d", "c", "b", "a"]
    assert [o["id"] for o in op.ordenar(lista, "mejores")] == ["c", "b", "a", "d"]
    assert [o["id"] for o in op.ordenar(lista, "peores")] == ["d", "a", "c", "b"]
    assert [o["id"] for o in op.ordenar(lista, estrellas=5)] == ["c", "b"]


def test_hace_en_palabras():
    ahora = datetime(2026, 11, 30, 12, 0, tzinfo=timezone.utc)
    assert op.hace((ahora - timedelta(seconds=20)).isoformat(), ahora) == "hace un momento"
    assert op.hace((ahora - timedelta(minutes=5)).isoformat(), ahora) == "hace 5 min"
    assert op.hace((ahora - timedelta(hours=1)).isoformat(), ahora) == "hace 1 hora"
    assert op.hace((ahora - timedelta(days=1)).isoformat(), ahora) == "ayer"
    assert op.hace((ahora - timedelta(days=3)).isoformat(), ahora) == "hace 3 días"
    assert op.hace("2026-03-12T09:00:00+00:00", ahora) == "12 mar 2026"
    assert op.hace("no es fecha", ahora) == ""
