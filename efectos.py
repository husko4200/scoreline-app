"""Utilidades visuales mínimas por sección (antes: color por deporte y balones animados).

Se usa desde app.py (después de diseno.aplicar_estilos y estilos.cargar):
    efectos.aplicar(seccion)   # recolorea la app según el deporte y añade fondos, cargas y destellos
    efectos.pista(seccion)     # franja animada con balones al inicio de la página

Cómo se integra con lo que ya tienes:
  · NBA, Fútbol y En vivo redefinen --indigo / --violeta (y los tonos fijos rgba(79,70,229,…)) con su color;
    así botones, pestañas, tablas, título, barra superior y menú cambian de color solos.
  · Inicio y Diagnóstico conservan tu paleta índigo original.
  · No repite nada que diseno.py ya hace (entradas, tarjetas, métricas, tablas...). Todos los nombres
    propios llevan el prefijo «ef-» para no chocar con tus @keyframes.

Clases listas para usar en cualquier panel:
    .ef-flash   destello al cambiar un marcador (añádela al elemento que cambió)
    .ef-latido  latido suave para algo «en juego»
"""
import streamlit as st

from secciones import DIAGNOSTICO, FUTBOL, INICIO, NBA, VIVO

try:  # para saber si el tema ya usa índigo y calcular bien el giro de color de sliders/casillas
    import diseno
    _BASE_HUE = 243 if diseno._tema_ya_es_indigo() else 0
except Exception:  # noqa: BLE001
    _BASE_HUE = 0

# Tema por sección. rgb = acento, rgb2 = secundario (para sombras y brillos), hue = tono destino de sliders.
TEMAS = {
    NBA: dict(ac="#F26B21", ac2="#1D428A", rgb="242,107,33", rgb2="29,66,138", hue=24, emoji="🏀",
              suelo="repeating-linear-gradient(90deg, rgba(242,107,33,.055) 0 2px, transparent 2px 64px)"),   # tablones
    FUTBOL: dict(ac="#16A34A", ac2="#0B5D36", rgb="22,163,74", rgb2="11,93,54", hue=142, emoji="⚽",
                 suelo="repeating-linear-gradient(90deg, rgba(22,163,74,.07) 0 90px, transparent 90px 180px)"),  # césped segado
    VIVO: dict(ac="#E5334B", ac2="#F26B21", rgb="229,51,75", rgb2="242,107,33", hue=0, emoji="🔴",
               suelo="repeating-linear-gradient(115deg, rgba(229,51,75,.04) 0 2px, transparent 2px 46px)"),
}

_BASQUET = (
    '<svg viewBox="0 0 48 48"><circle cx="24" cy="24" r="22" fill="#F26B21" stroke="#6b2a09" stroke-width="2"/>'
    '<path d="M24 2v44M2 24h44M8 8c10 9 10 23 0 32M40 8c-10 9-10 23 0 32" fill="none" stroke="#6b2a09" stroke-width="2"/></svg>'
)
_FUTBOL = (
    '<svg viewBox="0 0 48 48"><circle cx="24" cy="24" r="22" fill="#fff" stroke="#16231b" stroke-width="2"/>'
    '<polygon points="24,14 33,20.5 29.5,31 18.5,31 15,20.5" fill="#16231b"/>'
    '<path d="M24 14V3M33 20.5l10-3.5M29.5 31l6.5 8.5M18.5 31L12 39.5M15 20.5L5 17" stroke="#16231b" stroke-width="2" fill="none"/></svg>'
)
# Líneas de cancha / campo, dibujadas con poca opacidad al fondo de la franja.
_LINEAS = (
    '<svg class="ef-lineas" viewBox="0 0 800 80" preserveAspectRatio="xMidYMid slice"><g fill="none" stroke="#fff" stroke-width="2">'
    '<circle cx="400" cy="40" r="26"/><path d="M400 0v80"/>'
    '<path d="M0 14h110v52H0M800 14H690v52h110"/><path d="M110 28a16 16 0 0 1 0 24M690 28a16 16 0 0 0 0 24"/></g></svg>'
)

# ---------------------------------------------------------------------------
# Diseño sobrio: un solo color de acento para toda la app. El deporte solo se
# insinúa en detalles pequeños (var(--pl-sport) en insignias), nunca en el fondo,
# los botones o las pestañas. Sin balones que botan ni reflejos animados.
# ---------------------------------------------------------------------------
_CSS_BASE = """
<style>
@keyframes ef-destello { 0% { background: rgba(250, 204, 21, .28); } 100% { background: transparent; } }
.ef-flash { animation: ef-destello 1.2s ease-out 1; }
.ef-latido { animation: none; }
</style>
"""


def aplicar(seccion):  # noqa: ARG001 - se mantiene la firma por compatibilidad
    """Inyecta las utilidades mínimas (.ef-flash). Ya no recolorea la app por deporte."""
    st.markdown(_CSS_BASE, unsafe_allow_html=True)


def pista(seccion):  # noqa: ARG001
    """Antes dibujaba una franja con balones animados. Retirada en el diseño sobrio."""
    return
