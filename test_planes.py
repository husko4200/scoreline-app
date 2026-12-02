"""Pruebas unitarias para planes.py (Freemium, seguridad anti-HTML-leak y placeholder de pago)."""
import planes


def _setup_memoria(monkeypatch):
    mem = {}
    monkeypatch.setattr(planes, "_MEMORIA_TESTS", mem)
    monkeypatch.setattr(planes, "_obtener_firestore", lambda: None)
    monkeypatch.setattr(planes.auth, "usuario_actual", lambda: None)
    return mem


def test_visitante_y_usuario_nuevo_son_gratis(monkeypatch):
    _setup_memoria(monkeypatch)
    assert planes.obtener_plan(None) == "gratis"
    assert planes.es_pro(None) is False
    assert planes.obtener_plan("nuevo@test.com") == "gratis"
    assert planes.es_pro("nuevo@test.com") is False


def test_usuario_pro_en_servidor(monkeypatch):
    _setup_memoria(monkeypatch)
    uid = "vip@test.com"
    planes.actualizar_plan_servidor(uid, "pro")
    assert planes.obtener_plan(uid) == "pro"
    assert planes.es_pro(uid) is True


def test_sin_promocion_el_gratis_no_ve_el_pro(monkeypatch):
    _setup_memoria(monkeypatch)
    assert planes.PROMOCIONAR_PRO is False and planes.promocionar() is False   # ScoreLine no vende ni muestra el Pro
    html = planes.html_bloque_pro("Línea recomendada", "LAL -6.5 · 68%", "EQU -3.5 · 55%", uid="gratis@test.com")
    assert html == ""                                                          # ni candado ni dato real
    llamadas = []
    monkeypatch.setattr(planes, "_modal_pro", lambda *a: llamadas.append(a))
    planes.modal_pro("motivo")
    assert llamadas == []                                                      # la ventana de planes no se abre


def test_seguridad_html_gratis_no_filtra_dato_real(monkeypatch):
    _setup_memoria(monkeypatch)
    monkeypatch.setattr(planes, "PROMOCIONAR_PRO", True)                       # el modo con el Pro a la venta
    uid = "gratis@test.com"
    real = "LAL -6.5 · 68% · Cuota 1.91"
    falso = "EQU -3.5 · 55% · Cuota 1.85"
    html = planes.html_bloque_pro("Línea recomendada", real, falso, uid=uid)
    assert "LAL -6.5" not in html
    assert "68%" not in html
    assert "1.91" not in html
    assert falso in html
    assert "Solo con plan Pro" in html
    assert "sl-pro-blur" in html


def test_html_pro_muestra_dato_real_sin_candado(monkeypatch):
    _setup_memoria(monkeypatch)
    uid = "pro@test.com"
    planes.actualizar_plan_servidor(uid, "pro")
    real = "LAL -6.5 · 68% · Cuota 1.91"
    falso = "EQU -3.5 · 55% · Cuota 1.85"
    html = planes.html_bloque_pro("Línea recomendada", real, falso, uid=uid)
    assert real in html
    assert falso not in html
    assert "Solo con plan Pro" not in html


def test_funciones_pro_y_placeholder_pago(monkeypatch):
    _setup_memoria(monkeypatch)
    assert len(planes.FUNCIONES_PRO) >= 5
    url = planes.iniciar_pago("cliente@test.com")
    assert "cliente@test.com" in url


def test_tiempo_restante_de_la_suscripcion():
    from datetime import date
    hoy = date(2026, 11, 30)
    assert planes.tiempo_restante("2026-11-30", hoy) == "Vence hoy"           # el último día todavía es Pro
    assert planes.tiempo_restante("2026-12-01", hoy) == "Te queda 1 día"
    assert planes.tiempo_restante("2026-12-12", hoy) == "Te quedan 12 días"
    assert planes.tiempo_restante("2027-02-04", hoy) == "Te quedan 2 meses y 5 días"
    assert planes.tiempo_restante("2027-11-30", hoy) == "Te queda 1 año"
    assert planes.tiempo_restante("2028-02-15", hoy) == "Te quedan 1 año, 2 meses y 16 días"
    assert planes.tiempo_restante("2026-11-29", hoy) is None                 # ya venció
    assert planes.tiempo_restante(None, hoy) is None                         # sin vencimiento
    assert planes.tiempo_restante("no-es-fecha", hoy) is None
    assert planes.fecha_vence_txt("2027-02-04", hoy) == "Vence el 4 de febrero de 2027"
    assert planes.fecha_vence_txt("2026-11-30", hoy) == "Vence el 30 de noviembre de 2026"
    assert planes.fecha_vence_txt("2026-11-29", hoy) == "Venció el 29 de noviembre de 2026"
    assert planes.fecha_vence_txt(None, hoy) is None
