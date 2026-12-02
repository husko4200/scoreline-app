"""Portada de bienvenida: qué es ScoreLine a la izquierda y, a la derecha, un recorrido de 3 pasos.

1. ¿Qué deportes sigues?  (NBA, Fútbol, Tenis o todos)
2. ¿Qué buscas en ScoreLine?  (en vivo, estadísticas o pronósticos)
3. Crear cuenta, iniciar sesión o entrar sin cuenta.

Las respuestas se guardan con preferencias.py y ordenan lo que muestra la app (no ocultan nada). Se puede omitir.
Se muestra al entrar sin sesión; quien quiera mirar primero puede pulsar «Explorar sin cuenta».

Diseño: pantalla completa y FIJA (la página no se desplaza con la rueda), con el degradado oscuro de ScoreLine.
Todo se dimensiona con el alto de la ventana; en pantallas bajas se quitan primero los adornos (ejemplo, detalles),
nunca el recorrido. En el teléfono va en una columna y, desde el paso 2, la tarjeta ocupa toda la pantalla.

Uso en app.py (antes de construir el menú lateral):
    if bienvenida.debe_mostrarse():
        bienvenida.render(partidos_de_hoy)
        st.stop()
"""
import base64
import functools
import os
import urllib.parse
from html import escape as _esc

import streamlit as st

import auth
import auth_google
import preferencias as pf

CLAVE_VISTA = "_bienvenida_vista"
_K_PASO, _K_DEPS, _K_OBJ, _K_OMITIO = "bv_paso", "bv_deps", "bv_obj", "bv_omitio"
_CLAVE_DEP = {"NBA": "nba", "Fútbol": "futbol", "Tenis": "tenis"}

# Ejemplo ilustrativo de la tarjeta de análisis (no son datos reales: así se rotula en pantalla).
_EJEMPLO_LINEA = 24.5
_EJEMPLO_VALORES = [28, 22, 31, 26, 19, 27, 30, 25, 24, 29]

_CSS = """
<style>
/* ═══ Portada a pantalla completa, FIJA (sin scroll de la página) y con el degradado oscuro de ScoreLine ═══ */
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"], [data-testid="collapsedControl"],
[data-testid="stExpandSidebarButton"], [data-testid="stHeader"], [data-testid="stToolbar"], [data-testid="stDecoration"] { display: none !important; }
html, body { overflow: hidden !important; overscroll-behavior: none; height: 100%; }
html body .stApp, html body [data-testid="stAppViewContainer"], html body [data-testid="stMain"] { overflow: hidden !important; height: 100dvh !important; }
html body .stApp { color: #EDEBFA;
  background: radial-gradient(55% 60% at 8% 0%, rgba(99, 102, 241, .42) 0%, transparent 62%),
              radial-gradient(50% 55% at 100% 100%, rgba(139, 92, 246, .40) 0%, transparent 62%),
              radial-gradient(35% 40% at 85% 10%, rgba(56, 189, 248, .10) 0%, transparent 70%),
              linear-gradient(160deg, #15103F 0%, #0D0A26 100%) !important; }
html body .stApp::before { content: ""; position: fixed; inset: 0; pointer-events: none; z-index: 0; opacity: .4;
  background-image: linear-gradient(rgba(255, 255, 255, .045) 1px, transparent 1px), linear-gradient(90deg, rgba(255, 255, 255, .045) 1px, transparent 1px);
  background-size: 40px 40px; -webkit-mask-image: radial-gradient(75% 65% at 40% 35%, #000, transparent); mask-image: radial-gradient(75% 65% at 40% 35%, #000, transparent); }
html body [data-testid="stMain"], html body [data-testid="stAppViewContainer"] { background: transparent !important; }
html body .stApp [data-testid="stMainBlockContainer"] { position: relative; z-index: 1; box-sizing: border-box; max-width: 1480px !important; width: 100%;
  height: 100dvh !important; margin: 0 auto !important;
  /* +12 px abajo: en scoreline-ai.web.app el marco que esconde la barra de Streamlit Cloud deja los últimos 12 px bajo el borde */
  padding: clamp(12px, 2.2vh, 26px) clamp(16px, 3.2vw, 56px) calc(clamp(8px, 1.4vh, 16px) + 12px) !important;
  display: flex; flex-direction: column; }
html body .stApp [data-testid="stMainBlockContainer"] > div,
html body .stApp [data-testid="stMainBlockContainer"] > div > [data-testid="stVerticalBlock"],
html body .stApp [data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"] { flex: 1 1 auto; min-height: 0; display: flex; flex-direction: column;
  gap: clamp(6px, 1.4vh, 16px) !important; }
html body .stApp [data-testid="stMainBlockContainer"] [data-testid="stElementContainer"]:has(style) { display: none !important; }
/* Streamlit pone margin-bottom: -1rem a cada markdown: aquí descuadraba las alturas (título encima de la tarjeta, pie fuera) */
html body .stApp [data-testid="stMainBlockContainer"] [data-testid="stMarkdownContainer"]:has(> :is(.bv-hero, .bv-pie, .bv-logo, .bv-logo-txt, .bv-pasos)) { margin-bottom: 0 !important; }

@keyframes bv-flota { 0%, 100% { transform: translateY(0); } 50% { transform: translateY(-5px); } }
@keyframes bv-pulso { 0%, 100% { opacity: 1; } 50% { opacity: .35; } }
@keyframes bv-entra { from { opacity: 0; transform: translateY(8px); } to { opacity: 1; transform: none; } }

/* ── Barra superior: logo + «Explorar sin cuenta» ── */
html body .stApp .st-key-bv_top { flex: none !important; display: flex !important; flex-direction: row !important; align-items: center !important;
  justify-content: space-between !important; flex-wrap: nowrap !important; gap: 12px !important; }
html body .stApp .st-key-bv_top > div { width: auto !important; flex: none !important; }
.bv-logo { height: clamp(26px, 3.6vh, 38px); width: auto; display: block; }
.bv-logo-txt { font-size: 1.3rem; color: #FFFFFF; font-weight: 800; }
html body .stApp [data-testid="stMain"] :is(.st-key-bv_saltar_top, .st-key-bv_volver_top) .stButton > button { min-height: 40px !important; padding: 0 18px !important;
  border-radius: 999px !important; background: rgba(255, 255, 255, .07) !important; border: 1px solid rgba(167, 139, 250, .35) !important;
  color: #EDEBFA !important; -webkit-text-fill-color: #EDEBFA !important; font-weight: 600 !important; backdrop-filter: blur(10px);
  white-space: nowrap; }
html body .stApp [data-testid="stMain"] .st-key-bv_volver_top .stButton > button { box-shadow: none !important; }
/* Al pasar el mouse (o al enfocar / pulsar): cristal algo más claro y texto blanco, como los demás botones de la portada.
   Sin el color explícito heredaba el texto oscuro del hover del tema claro (tema.py). */
html body .stApp [data-testid="stMain"] .st-key-bv_volver_top .stButton > button:is(:hover, :focus, :focus-visible, :active) { background: rgba(255, 255, 255, .12) !important;
  border-color: rgba(165, 180, 252, .65) !important; color: #FFFFFF !important; -webkit-text-fill-color: #FFFFFF !important; }
html body .stApp [data-testid="stMain"] :is(.st-key-bv_saltar_top, .st-key-bv_volver_top) .stButton > button * { color: inherit !important;
  -webkit-text-fill-color: inherit !important; }   /* «*»: también el div intermedio que pulido.py pintaba de oscuro */

/* «Explorar sin cuenta»: el botón que más debe verse para un usuario nuevo. Degradado de la marca, halo que late y un
   destello que lo cruza cada pocos segundos (con «reducir movimiento» queda brillante pero quieto). */
@keyframes bv-explorar-halo { 0%, 100% { box-shadow: 0 0 0 0 rgba(168, 85, 247, .55), 0 8px 24px -10px rgba(139, 92, 246, .8); }
                              50% { box-shadow: 0 0 0 7px rgba(168, 85, 247, 0), 0 10px 32px -6px rgba(236, 72, 153, .7); } }
@keyframes bv-explorar-destello { 0%, 58% { transform: translateX(-140%) skewX(-20deg); } 88%, 100% { transform: translateX(330%) skewX(-20deg); } }
html body .stApp [data-testid="stMain"] .st-key-bv_saltar_top .stButton > button { position: relative; overflow: hidden;
  background: linear-gradient(135deg, rgba(99, 102, 241, .62) 0%, rgba(168, 85, 247, .52) 55%, rgba(236, 72, 153, .46) 100%) !important;
  border-color: rgba(216, 180, 254, .75) !important; color: #FFFFFF !important; -webkit-text-fill-color: #FFFFFF !important;
  text-shadow: 0 1px 8px rgba(0, 0, 0, .25); animation: bv-explorar-halo 2.4s ease-in-out infinite;
  transition: transform .18s ease, filter .18s ease; }
html body .stApp [data-testid="stMain"] .st-key-bv_saltar_top .stButton > button::after { content: ""; position: absolute; top: 0; bottom: 0; left: 0; width: 38%; pointer-events: none;
  background: linear-gradient(90deg, transparent, rgba(255, 255, 255, .5), transparent); animation: bv-explorar-destello 3.6s ease-in-out infinite; }
html body .stApp [data-testid="stMain"] .st-key-bv_saltar_top .stButton > button:is(:hover, :focus-visible) { filter: brightness(1.14); transform: translateY(-1px);
  border-color: #F5D0FE !important; color: #FFFFFF !important; -webkit-text-fill-color: #FFFFFF !important; }
html body .stApp [data-testid="stMain"] .st-key-bv_saltar_top .stButton > button:active { transform: scale(.97); }
@media (prefers-reduced-motion: reduce) {
  html body .stApp [data-testid="stMain"] .st-key-bv_saltar_top .stButton > button, html body .stApp [data-testid="stMain"] .st-key-bv_saltar_top .stButton > button::after { animation: none !important; }
  html body .stApp [data-testid="stMain"] .st-key-bv_saltar_top .stButton > button { box-shadow: 0 0 0 3px rgba(168, 85, 247, .35), 0 10px 28px -8px rgba(139, 92, 246, .8) !important; }
}

/* ── Cuerpo: dos columnas centradas en el alto disponible ── */
html body .stApp .st-key-bv_main { flex: 1 1 0% !important; min-height: 0; display: flex !important; flex-direction: column; justify-content: center; }
/* Streamlit 1.67 envuelve cada contenedor en un stLayoutWrapper: también deben estirarse para llenar el alto */
html body .stApp [data-testid="stLayoutWrapper"]:has(> .st-key-bv_main) { flex: 1 1 0% !important; min-height: 0; display: flex; flex-direction: column; }
html body .stApp .st-key-bv_main > [data-testid="stLayoutWrapper"] { flex: 0 1 auto; min-height: 0; display: flex; flex-direction: column; justify-content: center; }
html body .stApp .st-key-bv_main [data-testid="stHorizontalBlock"]:not(.st-key-bv_cuenta [data-testid="stHorizontalBlock"]) { align-items: center !important; gap: clamp(24px, 4vw, 72px) !important; min-height: 0; }

/* Presentación (columna izquierda) */
.bv-hero { display: flex; flex-direction: column; gap: clamp(10px, 2vh, 22px); }
.bv-ceja { align-self: flex-start; display: inline-flex; align-items: center; gap: 8px; padding: 6px 13px; border-radius: 999px;
  font-size: clamp(.7rem, 1.35vh, .8rem); font-weight: 600; color: #DCD7FF; background: rgba(255, 255, 255, .07);
  border: 1px solid rgba(167, 139, 250, .35); backdrop-filter: blur(10px); }
.bv-ceja i { width: 7px; height: 7px; border-radius: 50%; background: #F87171; box-shadow: 0 0 0 3px rgba(248, 113, 113, .25); animation: bv-pulso 1.6s ease-in-out infinite; }
.bv-ceja i.off { background: #A5B4FC; box-shadow: 0 0 0 3px rgba(165, 180, 252, .25); animation: none; }
html body .stApp .bv-hero h1 { margin: 0 !important; padding: 0 !important; color: #FFFFFF !important; -webkit-text-fill-color: #FFFFFF !important;
  font-size: clamp(1.9rem, min(4.3vw, 6.6vh), 4.4rem) !important; line-height: 1.03 !important; font-weight: 800 !important; letter-spacing: -.04em !important; }
html body .stApp .bv-hero h1 span { background: linear-gradient(100deg, #A5B4FC 0%, #C4B5FD 45%, #F0ABFC 100%); -webkit-background-clip: text; background-clip: text;
  color: transparent !important; -webkit-text-fill-color: transparent !important; }
.bv-lead { margin: 0 !important; max-width: 58ch; font-size: clamp(.92rem, 1.85vh, 1.16rem) !important; line-height: 1.55; color: #BDB8E3; }
.bv-lead b { color: #FFFFFF; font-weight: 600; }
.bv-hero .bv-lead-m { display: none; }
.bv-feats { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: clamp(8px, 1.4vh, 14px); }
.bv-feat { display: flex; gap: 12px; align-items: flex-start; padding: clamp(10px, 1.6vh, 15px) 14px; border-radius: 14px;
  background: rgba(255, 255, 255, .05); border: 1px solid rgba(255, 255, 255, .09); backdrop-filter: blur(10px); }
.bv-feat .bv-ico { flex: none; width: 34px; height: 34px; border-radius: 10px; display: grid; place-items: center; font-size: 1rem;
  background: linear-gradient(135deg, rgba(99, 102, 241, .55), rgba(139, 92, 246, .55)); box-shadow: inset 0 1px 0 rgba(255, 255, 255, .2); }
/* Icono con imagen (ScoreLine AI): ocupa exactamente la caja del icono (34 px; 28 px en el teléfono), sin recortarse ni
   deformarse, y sin el degradado de fondo porque la imagen trae el suyo */
.bv-feat .bv-ico.is-img { background: none; box-shadow: 0 6px 14px -6px rgba(94, 234, 212, .45); border-radius: 50%; overflow: hidden; }
.bv-feat .bv-ico.is-img img { width: 100%; height: 100%; object-fit: contain; display: block; }
/* Iconos de línea (assets/icono_*.svg): blancos sobre el degradado de la caja */
.bv-feat .bv-ico.is-svg { color: #FFFFFF; }
.bv-feat .bv-ico.is-svg svg { width: 19px; height: 19px; display: block; }
.bv-feat b { display: block; font-size: clamp(.84rem, 1.6vh, .95rem); font-weight: 700; color: #FFFFFF; margin-bottom: 2px; }
.bv-feat p { margin: 0 !important; font-size: clamp(.74rem, 1.4vh, .82rem) !important; line-height: 1.4; color: #A9A4D3; }
.bv-stats { display: flex; flex-wrap: wrap; gap: 8px 22px; font-size: clamp(.76rem, 1.45vh, .86rem); color: #A9A4D3; }
.bv-stats b { color: #FFFFFF; font-size: 1.05em; font-weight: 700; margin-right: 4px; font-variant-numeric: tabular-nums; }

/* Ejemplo de análisis (cristal) */
.bv-demo { border-radius: 16px; padding: clamp(10px, 1.6vh, 16px) 18px; background: rgba(255, 255, 255, .06); border: 1px solid rgba(255, 255, 255, .12);
  backdrop-filter: blur(14px); box-shadow: 0 18px 40px -24px rgba(0, 0, 0, .7), inset 0 1px 0 rgba(255, 255, 255, .08);
  animation: bv-flota 7s ease-in-out infinite; max-width: 620px; }
.bv-demo-top { display: flex; justify-content: space-between; align-items: flex-start; gap: 16px; }
.bv-demo-q { font-size: .76rem; color: #A9A4D3; line-height: 1.4; }
.bv-demo-q b { display: block; margin-top: 2px; font-size: .98rem; font-weight: 600; color: #FFFFFF; }
.bv-demo-pct { text-align: right; flex: none; }
.bv-demo-pct b { display: block; font-size: 1.8rem; line-height: 1; font-weight: 800; letter-spacing: -.03em;
  background: linear-gradient(180deg, #A5B4FC, #818CF8); -webkit-background-clip: text; background-clip: text; color: transparent; }
.bv-demo-pct span { font-size: .72rem; color: #A9A4D3; }
.bv-barras { position: relative; display: flex; align-items: flex-end; gap: 6px; height: clamp(54px, 9vh, 96px); margin: 10px 0 0 36px; }
.bv-barras i { flex: 1; border-radius: 6px 6px 2px 2px; display: flex; justify-content: center; padding-top: 4px; font-style: normal;
  font-size: .64rem; font-weight: 600; }
.bv-barras i.si { background: linear-gradient(180deg, #818CF8, #6366F1); color: #FFFFFF; }
.bv-barras i.no { background: rgba(255, 255, 255, .1); color: #C9C5E8; }
.bv-corte { position: absolute; left: -4px; right: 0; border-top: 1.5px dashed #F5C542; pointer-events: none; }
.bv-corte span { position: absolute; left: -34px; top: -9px; font-size: .66rem; font-weight: 600; color: #F5C542; }

/* ── Tarjeta del recorrido: cristal oscuro ── */
html body .stApp .st-key-bv_cuenta { position: relative; background: rgba(20, 16, 54, .62) !important; border: 1px solid rgba(167, 139, 250, .28) !important;
  border-radius: 22px !important; padding: clamp(16px, 2.6vh, 28px) clamp(18px, 2vw, 28px) !important; backdrop-filter: blur(18px); -webkit-backdrop-filter: blur(18px);
  box-shadow: 0 40px 80px -40px rgba(0, 0, 0, .8), inset 0 1px 0 rgba(255, 255, 255, .08) !important;
  max-height: calc(100dvh - clamp(110px, 16vh, 170px)); overflow-y: auto !important; overscroll-behavior: contain; scrollbar-width: thin;
  scrollbar-color: rgba(167, 139, 250, .4) transparent; gap: clamp(6px, 1.1vh, 12px) !important; }
html body .stApp .st-key-bv_cuenta::before { content: ""; position: absolute; inset: 0 0 auto 0; height: 3px; border-radius: 22px 22px 0 0;
  background: linear-gradient(90deg, #6366F1, #A855F7, #EC4899); }
.bv-pasos { display: flex; align-items: center; gap: 8px; margin-bottom: 10px; }
.bv-pasos i { height: 5px; flex: 1; border-radius: 999px; background: rgba(255, 255, 255, .12); }
.bv-pasos i.on { background: linear-gradient(90deg, #818CF8, #C084FC); }
.bv-pasos span { flex: none; font-size: .72rem; font-weight: 600; color: #A9A4D3; margin-left: 4px; }
.bv-c-k { font-size: .72rem; font-weight: 700; letter-spacing: .06em; text-transform: uppercase; color: #A5B4FC; margin-bottom: 4px; }
.bv-c-t { font-size: clamp(1.2rem, 2.6vh, 1.55rem); font-weight: 800; letter-spacing: -.02em; color: #FFFFFF; animation: bv-entra .3s ease both; }
.bv-c-d { margin-top: 4px; font-size: clamp(.8rem, 1.6vh, .9rem); line-height: 1.5; color: #BDB8E3; animation: bv-entra .3s ease both; }
.bv-resumen { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 8px; }
.bv-resumen span svg { width: 13px; height: 13px; vertical-align: -2px; margin-right: 5px; }
.bv-resumen span { font-size: .74rem; font-weight: 600; padding: 4px 10px; border-radius: 999px; color: #E0E7FF; background: rgba(99, 102, 241, .25);
  border: 1px solid rgba(165, 180, 252, .35); }

/* Opciones del cuestionario */
html body .stApp .st-key-bv_cuenta :is([class*="st-key-bv_dep_"], [class*="st-key-bv_obj_"]) button {
  border-radius: 14px !important; border: 1.5px solid rgba(167, 139, 250, .25) !important; background: rgba(255, 255, 255, .05) !important;
  color: #EDEBFA !important; -webkit-text-fill-color: #EDEBFA !important; box-shadow: none !important; font-weight: 600 !important;
  transition: transform .15s ease, border-color .15s ease, background .15s ease, box-shadow .15s ease !important; }
html body .stApp .st-key-bv_cuenta [class*="st-key-bv_dep_"] button { min-height: clamp(64px, 9vh, 92px) !important; font-size: 1rem !important;
  flex-direction: column !important; gap: 7px !important; }
/* Icono de cada deporte sobre su nombre (máscara con el SVG de assets/, en el color del deporte; blanco si está elegido).
   La URL de cada máscara (--bv-dep-ico) la agrega _css_deportes(). */
html body .stApp .st-key-bv_cuenta [class*="st-key-bv_dep_"] button::before { content: ""; flex: none; width: 24px; height: 24px;
  background: var(--bv-dep-c, #A5B4FC); -webkit-mask: var(--bv-dep-ico) center / contain no-repeat; mask: var(--bv-dep-ico) center / contain no-repeat;
  transition: transform .35s cubic-bezier(.2, .8, .2, 1); }
html body .stApp .st-key-bv_cuenta [class*="st-key-bv_dep_"] button:hover::before { transform: rotate(-20deg) scale(1.06); }
html body .stApp .st-key-bv_cuenta [class*="st-key-bv_dep_"] button[kind="primary"]::before { background: #FFFFFF; }
html body .stApp .st-key-bv_dep_nba { --bv-dep-c: #FB923C; }
html body .stApp .st-key-bv_dep_futbol { --bv-dep-c: #34D399; }
html body .stApp .st-key-bv_dep_tenis { --bv-dep-c: #BEF264; }
html body .stApp .st-key-bv_cuenta [class*="st-key-bv_obj_"] button { min-height: clamp(44px, 6vh, 54px) !important; justify-content: flex-start !important; padding: 0 16px !important; }
html body .stApp .st-key-bv_cuenta [class*="st-key-bv_obj_"] button > div { justify-content: flex-start !important; }
html body .stApp .st-key-bv_cuenta [class*="st-key-bv_obj_"] button::before { content: ""; flex: none; width: 20px; height: 20px; margin-right: 12px;
  background: #A5B4FC; -webkit-mask: var(--bv-dep-ico) center / contain no-repeat; mask: var(--bv-dep-ico) center / contain no-repeat; }
html body .stApp .st-key-bv_cuenta [class*="st-key-bv_obj_"] button[kind="primary"]::before { background: #FFFFFF; }
html body .stApp .st-key-bv_cuenta :is([class*="st-key-bv_dep_"], [class*="st-key-bv_obj_"]) button:hover {
  border-color: #A5B4FC !important; background: rgba(255, 255, 255, .1) !important; transform: translateY(-2px); }
html body .stApp .st-key-bv_cuenta :is([class*="st-key-bv_dep_"], [class*="st-key-bv_obj_"]) button[kind="primary"] {
  border-color: transparent !important; color: #FFFFFF !important; -webkit-text-fill-color: #FFFFFF !important;
  background: radial-gradient(120% 140% at 0% 0%, rgba(165, 180, 252, .5), transparent 55%), linear-gradient(135deg, #4F46E5, #7C3AED) !important;
  box-shadow: 0 14px 30px -14px rgba(124, 58, 237, .95), inset 0 1px 0 rgba(255, 255, 255, .25) !important; }
html body .stApp .st-key-bv_cuenta button :is(p, span) { color: inherit !important; -webkit-text-fill-color: inherit !important; }
html body .stApp .st-key-bv_cuenta :is(.st-key-bv_todos, .st-key-bv_omitir, .st-key-bv_atras, .st-key-bv_saltar_pie) button {
  min-height: 34px !important; background: transparent !important; border: 0 !important; box-shadow: none !important; color: #A5B4FC !important;
  -webkit-text-fill-color: #A5B4FC !important; font-weight: 600 !important; }
html body .stApp .st-key-bv_cuenta :is(.st-key-bv_todos, .st-key-bv_omitir, .st-key-bv_atras, .st-key-bv_saltar_pie) button:hover {
  background: rgba(255, 255, 255, .07) !important; color: #FFFFFF !important; -webkit-text-fill-color: #FFFFFF !important; }
html body .stApp .st-key-bv_cuenta :is(.st-key-bv_siguiente button, button[kind="primaryFormSubmit"], [data-testid="stBaseButton-primaryFormSubmit"]) {
  min-height: clamp(42px, 5.4vh, 50px) !important; border: 0 !important; border-radius: 12px !important; font-weight: 700 !important;
  color: #FFFFFF !important; -webkit-text-fill-color: #FFFFFF !important; background: linear-gradient(135deg, #6366F1, #8B5CF6 55%, #A855F7) !important;
  box-shadow: 0 14px 30px -14px rgba(139, 92, 246, .95) !important; }
html body .stApp .st-key-bv_cuenta :is(.st-key-bv_siguiente button, button[kind="primaryFormSubmit"]):hover { filter: brightness(1.08); }
/* Formularios en oscuro */
html body .stApp .st-key-bv_cuenta [data-testid="stForm"] { border: 0 !important; padding: 0 !important; background: none !important; }
/* Campos: un color sólido (--bv-campo), el mismo con el que se tapa el autocompletado del navegador (abajo) */
html body .stApp .st-key-bv_cuenta { --bv-campo: #221E4B; }
html body .stApp .st-key-bv_cuenta :is([data-baseweb="input"], [data-baseweb="base-input"], [data-testid="stTextInputRootElement"]) {
  background: var(--bv-campo) !important; border-color: rgba(255, 255, 255, .14) !important; border-radius: 10px !important; }
/* Autocompletado (Chrome, Edge, Safari): al rellenar el correo y la contraseña el navegador pinta el campo celeste claro y el
   texto blanco no se leía. Ese color no se cambia con «background»: se tapa con una sombra interior del color del campo.
   Cada regla va sola: un pseudo que el navegador no conoce anularía la regla entera. */
html body .stApp .st-key-bv_cuenta input:-webkit-autofill,
html body .stApp .st-key-bv_cuenta input:-webkit-autofill:hover,
html body .stApp .st-key-bv_cuenta input:-webkit-autofill:focus,
html body .stApp .st-key-bv_cuenta input:-webkit-autofill:active {
  -webkit-box-shadow: 0 0 0 1000px var(--bv-campo) inset !important; box-shadow: 0 0 0 1000px var(--bv-campo) inset !important;
  -webkit-text-fill-color: #FFFFFF !important; caret-color: #FFFFFF !important; transition: background-color 600000s 0s, color 600000s 0s; }
html body .stApp .st-key-bv_cuenta input:autofill {
  box-shadow: 0 0 0 1000px var(--bv-campo) inset !important; -webkit-text-fill-color: #FFFFFF !important; caret-color: #FFFFFF !important; }
html body .stApp .st-key-bv_cuenta [data-testid="stTextInputRootElement"] > div { background: transparent !important; }
/* el formulario va más apretado que el resto (la portada es fija) */
html body .stApp .st-key-bv_cuenta [data-testid="stForm"] [data-testid="stVerticalBlock"] { gap: 8px !important; }
html body .stApp .st-key-bv_cuenta [data-testid="stTabs"] [data-baseweb="tab-panel"] { padding-top: 10px !important; }
html body .stApp .st-key-bv_cuenta input { background: transparent !important; color: #FFFFFF !important; -webkit-text-fill-color: #FFFFFF !important; }
html body .stApp .st-key-bv_cuenta input::placeholder { color: #8F8ABB !important; -webkit-text-fill-color: #8F8ABB !important; opacity: 1; }
html body .stApp .st-key-bv_cuenta :is([data-baseweb="input"], [data-testid="stTextInputRootElement"]):focus-within { border-color: #A5B4FC !important; box-shadow: 0 0 0 3px rgba(165, 180, 252, .2) !important; }
html body .stApp .st-key-bv_cuenta [data-baseweb="input"] button svg { fill: #A9A4D3 !important; color: #A9A4D3 !important; }
html body .stApp .st-key-bv_cuenta [data-testid="stCheckbox"] label :is(p, span, div) { color: #C9C5E8 !important; -webkit-text-fill-color: #C9C5E8 !important; font-size: .78rem !important; }
html body .stApp .st-key-bv_cuenta [data-testid="stWidgetLabel"] :is(p, span) { color: #C9C5E8 !important; -webkit-text-fill-color: #C9C5E8 !important; }
html body .stApp .st-key-bv_cuenta [data-baseweb="tab-list"] { background: transparent !important; border-bottom: 1px solid rgba(255, 255, 255, .12) !important; gap: 18px; }
html body .stApp .st-key-bv_cuenta [data-baseweb="tab"] { background: transparent !important; }
html body .stApp .st-key-bv_cuenta :is([data-baseweb="tab"], [role="tab"]) :is(p, span) { color: #A9A4D3 !important; -webkit-text-fill-color: #A9A4D3 !important; font-weight: 600 !important; }
html body .stApp .st-key-bv_cuenta :is([data-baseweb="tab"], [role="tab"]):hover :is(p, span) { color: #E0E7FF !important; -webkit-text-fill-color: #E0E7FF !important; }
html body .stApp .st-key-bv_cuenta :is([data-baseweb="tab"], [role="tab"])[aria-selected="true"] :is(p, span) { color: #FFFFFF !important; -webkit-text-fill-color: #FFFFFF !important; }
html body .stApp .st-key-bv_cuenta [role="tab"] { background: transparent !important; }
html body .stApp .st-key-bv_cuenta [role="tab"][aria-selected="true"] { box-shadow: inset 0 -2px 0 #A78BFA !important; }
html body .stApp .st-key-bv_cuenta [role="tablist"] { border-bottom: 1px solid rgba(255, 255, 255, .12) !important; background: transparent !important; }
html body .stApp .st-key-bv_cuenta [data-baseweb="tab-highlight"] { background: linear-gradient(90deg, #818CF8, #C084FC) !important; }
html body .stApp .st-key-bv_cuenta [data-baseweb="tab-border"] { display: none !important; }
html body .stApp .st-key-bv_cuenta [data-testid="stAlert"] { background: rgba(239, 68, 68, .12) !important; border: 1px solid rgba(248, 113, 113, .35) !important; }
html body .stApp .st-key-bv_cuenta [data-testid="stAlert"] :is(p, div) { color: #FECACA !important; -webkit-text-fill-color: #FECACA !important; }

/* Pie: aviso responsable */
.bv-pie { flex: none; display: flex; align-items: center; justify-content: center; gap: 10px; font-size: clamp(.68rem, 1.3vh, .76rem); color: #8F8ABB; text-align: center; }
.bv-pie span.e { flex: none; font-size: .64rem; font-weight: 800; padding: 1px 5px; border-radius: 4px; border: 1px solid #8F8ABB; color: #C9C5E8; }
.bv-pie b { color: #C9C5E8; font-weight: 600; }

/* ── Pantallas bajas de escritorio: se quitan primero los adornos, nunca el recorrido ── */
@media (min-width: 901px) and (max-height: 900px) { .bv-demo { display: none; } }
@media (min-width: 901px) and (max-height: 700px) { .bv-stats { display: none; } }
@media (min-width: 901px) and (max-height: 620px) { .bv-feat p { display: none; } }
@media (min-width: 901px) and (max-height: 540px) { .bv-feats { display: none; } }
@media (min-width: 901px) and (max-height: 640px) {
  html:has(.bv-paso-3) .st-key-bv_cuenta .bv-c-d { display: none; }   /* registro en pantallas bajas: sin desplazar */
}

/* ── Teléfonos y tablets angostas: una columna; la tarjeta ocupa el alto que queda ── */
@media (max-width: 900px) {
  html body .stApp .st-key-bv_main { justify-content: flex-start; }
  html body .stApp .st-key-bv_main [data-testid="stHorizontalBlock"]:not(.st-key-bv_cuenta [data-testid="stHorizontalBlock"]) { flex-direction: column !important; flex-wrap: nowrap !important; align-items: stretch !important;
    gap: clamp(10px, 2vh, 18px) !important; flex: 1 1 auto; min-height: 0; }
  html body .stApp .st-key-bv_main [data-testid="stHorizontalBlock"]:not(.st-key-bv_cuenta [data-testid="stHorizontalBlock"]) > [data-testid="stColumn"] { width: 100% !important; flex: none !important; min-width: 0 !important; }
  /* la columna de la presentación mide lo que su contenido (Streamlit le da base 0 y el título se montaba sobre la tarjeta) */
  html body .stApp .st-key-bv_main [data-testid="stHorizontalBlock"]:not(.st-key-bv_cuenta [data-testid="stHorizontalBlock"]) > [data-testid="stColumn"]:first-child > [data-testid="stVerticalBlock"] { flex: none !important; min-height: auto !important; }
  html body .stApp .st-key-bv_main [data-testid="stHorizontalBlock"]:not(.st-key-bv_cuenta [data-testid="stHorizontalBlock"]) > [data-testid="stColumn"]:last-child { flex: 1 1 auto !important; min-height: 0; display: flex; flex-direction: column; }
  html body .stApp .st-key-bv_main [data-testid="stHorizontalBlock"]:not(.st-key-bv_cuenta [data-testid="stHorizontalBlock"]) > [data-testid="stColumn"]:last-child > [data-testid="stVerticalBlock"] { flex: 1 1 auto; min-height: 0; }
  html body .stApp .st-key-bv_main > [data-testid="stLayoutWrapper"] { flex: 1 1 0%; }
  html body .stApp [data-testid="stLayoutWrapper"]:has(> .st-key-bv_cuenta) { flex: 1 1 auto; min-height: 0; display: flex; flex-direction: column; }
  html body .stApp .st-key-bv_cuenta { flex: 0 1 auto; min-height: 0; max-height: 100% !important; border-radius: 18px !important; }
  .bv-hero { gap: 8px; }
  html body .stApp .bv-hero h1 { font-size: clamp(1.55rem, 7.2vw, 2.4rem) !important; }
  .bv-hero .bv-lead { display: none; }
  .bv-hero .bv-lead-m { display: block; font-size: .9rem !important; }
  .bv-feats, .bv-stats, .bv-demo { display: none; }
  .bv-ceja { font-size: .7rem; padding: 4px 10px; }
  /* en los pasos 2 y 3 la presentación se oculta: todo el espacio para elegir o registrarse */
  html:has(.bv-paso-2) .st-key-bv_main [data-testid="stHorizontalBlock"]:not(.st-key-bv_cuenta [data-testid="stHorizontalBlock"]) > [data-testid="stColumn"]:first-child,
  html:has(.bv-paso-3) .st-key-bv_main [data-testid="stHorizontalBlock"]:not(.st-key-bv_cuenta [data-testid="stHorizontalBlock"]) > [data-testid="stColumn"]:first-child { display: none !important; }
  /* las tres opciones de deporte siguen en una fila */
  html body .stApp .st-key-bv_cuenta [class*="st-key-bv_deps_fila"] [data-testid="stHorizontalBlock"] { flex-wrap: nowrap !important; gap: 8px !important; }
  html body .stApp .st-key-bv_cuenta [class*="st-key-bv_deps_fila"] [data-testid="stColumn"] { flex: 1 1 0 !important; min-width: 0 !important; width: auto !important; }
  html body .stApp .st-key-bv_cuenta [class*="st-key-bv_dep_"] button { min-height: 66px !important; font-size: .86rem !important; padding: 0 4px !important; gap: 5px !important; }
  html body .stApp .st-key-bv_cuenta [class*="st-key-bv_dep_"] button::before { width: 21px; height: 21px; }
  /* filas de dos campos del registro: también lado a lado */
  html body .stApp .st-key-bv_cuenta [data-testid="stForm"] [data-testid="stHorizontalBlock"] { flex-wrap: nowrap !important; gap: 8px !important; }
  html body .stApp .st-key-bv_cuenta [data-testid="stForm"] [data-testid="stColumn"] { flex: 1 1 0 !important; min-width: 0 !important; width: auto !important; }
  html body .stApp [data-testid="stMain"] :is(.st-key-bv_saltar_top, .st-key-bv_volver_top) .stButton > button { min-height: 36px !important; padding: 0 12px !important; font-size: .8rem !important; }
  .bv-pie { font-size: .62rem; gap: 6px; }
  .bv-pie .bv-pie-largo { display: none; }
}
@media (max-width: 900px) and (max-height: 640px) { .bv-hero .bv-lead-m { display: none; } }
/* tablets en vertical: el bloque va centrado en la pantalla (no pegado arriba con un vacío abajo) */
@media (min-width: 600px) and (max-width: 900px) {
  html body .stApp .st-key-bv_main { justify-content: center; }
  html body .stApp .st-key-bv_main > [data-testid="stLayoutWrapper"] { flex: 0 1 auto; }
  html body .stApp .st-key-bv_main [data-testid="stHorizontalBlock"]:not(.st-key-bv_cuenta [data-testid="stHorizontalBlock"]) { flex: 0 1 auto; }
  html body .stApp .st-key-bv_main [data-testid="stHorizontalBlock"]:not(.st-key-bv_cuenta [data-testid="stHorizontalBlock"]) > [data-testid="stColumn"]:last-child { flex: 0 1 auto !important; }
}
/* teléfonos altos: hay espacio para los cuatro beneficios en versión compacta (solo título) */
@media (max-width: 900px) and (min-height: 760px) {
  .bv-hero .bv-feats { display: grid; gap: 8px; margin-top: 4px; }
  .bv-hero .bv-feat { padding: 9px 10px; gap: 8px; align-items: center; border-radius: 12px; }
  .bv-hero .bv-feat p { display: none; }
  .bv-hero .bv-feat .bv-ico { width: 28px; height: 28px; font-size: .85rem; border-radius: 8px; }
  .bv-hero .bv-feat .bv-ico.is-svg svg { width: 16px; height: 16px; }
  .bv-hero .bv-feat b { font-size: .78rem; margin: 0; }
}
/* teléfonos bajos: en el registro se omite la descripción (el título ya lo dice) para que todo quepa sin desplazar */
@media (max-width: 900px) and (max-height: 720px) {
  html:has(.bv-paso-3) .st-key-bv_cuenta .bv-c-d { display: none; }
  html:has(.bv-paso-3) .st-key-bv_cuenta .bv-pasos { margin-bottom: 6px; }
}
@media (prefers-reduced-motion: reduce) { .bv-demo, .bv-c-t, .bv-c-d, .bv-ceja i { animation: none !important; } }
</style>
"""


def debe_mostrarse() -> bool:
    """Al entrar sin sesión, salvo que ya la saltó o llega por un enlace directo a una sección o partido."""
    if auth.esta_autenticado() or st.session_state.get(CLAVE_VISTA):
        return False
    if st.query_params.get("sec") or st.query_params.get("partido"):
        st.session_state[CLAVE_VISTA] = True
        return False
    return True


# --------------------------------------------------------------------------- recorrido
def _paso() -> int:
    return int(st.session_state.get(_K_PASO, 1))


def _ir(paso: int) -> None:
    st.session_state[_K_PASO] = paso


def _alternar_deporte(dep: str) -> None:
    elegidos = set(st.session_state.get(_K_DEPS, []))
    elegidos ^= {dep}
    st.session_state[_K_DEPS] = [d for d in pf.DEPORTES if d in elegidos]


def _todos() -> None:
    st.session_state[_K_DEPS] = list(pf.DEPORTES)


def _elegir_objetivo(obj: str) -> None:
    st.session_state[_K_OBJ] = obj


def _omitir() -> None:
    st.session_state[_K_OMITIO] = True
    _ir(3)


def _prefs_elegidas() -> dict | None:
    if st.session_state.get(_K_OMITIO):
        return None
    deps, obj = st.session_state.get(_K_DEPS), st.session_state.get(_K_OBJ)
    return pf.normalizar(deps, obj) if (deps or obj) else None


def _finalizar() -> None:
    """Cierra la portada y aplica las preferencias (las recién elegidas o, si las omitió, las guardadas en su cuenta)."""
    prefs = _prefs_elegidas()
    if prefs:
        pf.guardar(prefs)          # con sesión iniciada también quedan en la cuenta
        pf.aplicar(prefs)
    else:
        st.session_state.pop(pf.CLAVE, None)   # vuelve a leerlas (p. ej. de la cuenta recién iniciada)
        guardadas = pf.obtener()
        if guardadas:
            pf.aplicar(guardadas)
    st.session_state[CLAVE_VISTA] = True
    st.session_state[auth.MODAL_KEY] = False   # si venía de «Entrar», también se cierra la vista de acceso


def _cerrar_acceso() -> None:
    st.session_state[auth.MODAL_KEY] = False


# --------------------------------------------------------------------------- HTML de la presentación
def _demo_html() -> str:
    vals = _EJEMPLO_VALORES
    alto = max(vals) * 1.08
    cumple = sum(1 for v in vals if v > _EJEMPLO_LINEA)
    barras = "".join(f'<i class="{"si" if v > _EJEMPLO_LINEA else "no"}" style="height:{100 * v / alto:.0f}%">{v}</i>' for v in vals)
    corte = 100 * _EJEMPLO_LINEA / alto
    linea_txt = f"{_EJEMPLO_LINEA:.1f}".replace(".", ",")
    return (
        '<div class="bv-demo" role="img" aria-label="Ejemplo: superó los '
        f'{linea_txt} puntos en {cumple} de {len(vals)} partidos">'
        '<div class="bv-demo-top">'
        f'<div class="bv-demo-q">Así se ve un análisis (ejemplo)<b>¿Más de {linea_txt} puntos? · últimos {len(vals)} partidos</b></div>'
        f'<div class="bv-demo-pct"><b>{round(100 * cumple / len(vals))}%</b><span>se cumplió {cumple} de {len(vals)}</span></div>'
        '</div>'
        f'<div class="bv-barras">{barras}<div class="bv-corte" style="bottom:{corte:.0f}%"><span>{linea_txt}</span></div></div>'
        '</div>'
    )


def _ceja_html(partidos) -> str:
    """Chip con lo que pasa HOY (datos reales): partidos del día y cuántos se están jugando."""
    total = len(partidos)
    vivos = sum(1 for m in partidos if m.get("state") == "in")
    if vivos:
        return f'<span class="bv-ceja"><i></i>{vivos} en vivo ahora · {total} partidos hoy para analizar</span>'
    if total:
        return f'<span class="bv-ceja"><i class="off"></i>Hoy hay {total} partidos para analizar</span>'
    return '<span class="bv-ceja"><i class="off"></i>NBA · Fútbol · Tenis</span>'


_FEATS = [
    ("svg:icono_en_vivo.svg", "En vivo", "Marcadores y estadísticas de NBA, fútbol y tenis mientras se juegan."),
    ("svg:icono_rachas.svg", "Rachas que importan", "Quién llega encendido: 30+ puntos seguidos, invictos y victorias en fila."),
    ("svg:icono_pronosticos.svg", "Pronósticos con %", "Probabilidad estimada de cada resultado, cuota justa y aciertos y fallos que puedes revisar."),
    ("img:robot_ai_icono.png", "ScoreLine AI", "Pregunta por un equipo o jugador y recibe un análisis en segundos."),
]
_ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")


def _version(nombre: str) -> float:
    """Fecha de modificación del archivo de assets/: la caché se renueva sola si se reemplaza la imagen."""
    try:
        return os.path.getmtime(os.path.join(_ASSETS, nombre))
    except OSError:
        return 0.0


@functools.lru_cache(maxsize=16)
def _leer_img(nombre: str, _ver: float) -> str:
    try:
        with open(os.path.join(_ASSETS, nombre), "rb") as f:
            return "data:image/png;base64," + base64.b64encode(f.read()).decode("ascii")
    except OSError:
        return ""


def _img_data(nombre: str) -> str:
    """data URI de una imagen de assets/ (en caché mientras el archivo no cambie); '' si no existe."""
    return _leer_img(nombre, _version(nombre))


# Respaldo si falta algún archivo de assets/ (así la portada nunca queda con una caja vacía)
_EMOJI_RESPALDO = {"icono_en_vivo.svg": "📡", "icono_rachas.svg": "🔥", "icono_pronosticos.svg": "🎯",
                   "icono_analizar.svg": "📊", "icono_nba.svg": "🏀", "icono_futbol.svg": "⚽", "icono_tenis.svg": "🎾", "robot_ai_icono.png": "🤖"}
_ICONO_DEP = {"NBA": "icono_nba.svg", "Fútbol": "icono_futbol.svg", "Tenis": "icono_tenis.svg"}
_ICONO_OBJ = {"vivo": "icono_en_vivo.svg", "analizar": "icono_analizar.svg", "pronosticos": "icono_pronosticos.svg"}


@functools.lru_cache(maxsize=32)
def _leer_svg(nombre: str, _ver: float) -> str:
    try:
        with open(os.path.join(_ASSETS, nombre), encoding="utf-8") as f:
            txt = f.read()
    except OSError:
        return ""
    return txt[txt.find("<svg"):].strip().replace("\n", "")


def _svg(nombre: str) -> str:
    """Marcado de un icono SVG de assets/ (trazo en currentColor: toma el color del texto); '' si no existe."""
    return _leer_svg(nombre, _version(nombre))


def _svg_mascara(nombre: str) -> str:
    """El mismo SVG como url(data:…) para usarlo de máscara en CSS (la máscara solo usa la forma, no el color)."""
    marcado = _svg(nombre).replace("currentColor", "#000")
    return f'url("data:image/svg+xml,{urllib.parse.quote(marcado)}")' if marcado else "none"


def _css_iconos() -> str:
    """Máscara (icono) de cada botón de deporte (paso 1) y de objetivo (paso 2)."""
    reglas = [f"html body .stApp .st-key-bv_dep_{_CLAVE_DEP[d]} {{ --bv-dep-ico: {_svg_mascara(f)}; }}" for d, f in _ICONO_DEP.items()]
    reglas += [f"html body .stApp .st-key-bv_obj_{k} {{ --bv-dep-ico: {_svg_mascara(f)}; }}" for k, f in _ICONO_OBJ.items()]
    return f"<style>{''.join(reglas)}</style>"


def _icono_html(ico: str) -> str:
    """Caja del icono de una tarjeta: SVG de línea («svg:archivo»), imagen («img:archivo») o emoji de respaldo."""
    if ico.startswith("svg:"):
        marcado = _svg(ico[4:])
        if marcado:
            return f'<span class="bv-ico is-svg">{marcado}</span>'
        ico = _EMOJI_RESPALDO.get(ico[4:], "•")
    elif ico.startswith("img:"):
        src = _img_data(ico[4:])
        if src:
            return f'<span class="bv-ico is-img"><img src="{src}" alt=""></span>'
        ico = _EMOJI_RESPALDO.get(ico[4:], "🤖")
    return f'<span class="bv-ico">{ico}</span>'


def _chip_deporte(d: str) -> str:
    """«NBA», «Fútbol», «Tenis» con su icono de línea (para el resumen del paso 3)."""
    return f"{_svg(_ICONO_DEP.get(d, '')) or _esc(pf.ICONOS.get(d, ''))}{_esc(d)}"


def _hero(partidos) -> str:
    feats = "".join(f'<div class="bv-feat">{_icono_html(ico)}<div><b>{t}</b><p>{d}</p></div></div>'
                    for ico, t, d in _FEATS)
    return (
        '<section class="bv-hero">'
        f'{_ceja_html(partidos)}'
        '<h1>Anticipa cada partido con <span>datos reales</span></h1>'
        '<p class="bv-lead">ScoreLine es tu centro de análisis deportivo en español: <b>marcadores en vivo</b>, '
        '<b>estadísticas</b> de jugadores y equipos, <b>rachas</b> y <b>pronósticos con probabilidades</b> para la NBA, '
        'más de 20 ligas de fútbol y el tenis ATP/WTA. Decide con información, no con corazonadas.</p>'
        '<p class="bv-lead bv-lead-m">Marcadores en vivo, estadísticas, rachas y pronósticos con probabilidades '
        'de NBA, fútbol y tenis.</p>'
        f'<div class="bv-feats">{feats}</div>'
        '<div class="bv-stats"><span><b>3</b>deportes</span><span><b>+20</b>ligas de fútbol</span>'
        '<span><b>ATP</b>y WTA</span><span><b>Gratis</b>para empezar · sin tarjeta</span></div>'
        f'{_demo_html()}'
        '</section>'
    )


def _logo_html(logo_b64: str) -> str:
    return (f'<img class="bv-logo" src="data:image/png;base64,{logo_b64}" alt="ScoreLine"/>' if logo_b64
            else '<b class="bv-logo-txt">ScoreLine</b>')


_PIE = ('<div class="bv-pie"><span class="e">+18</span><span><b>ScoreLine analiza, no apuesta por ti.</b> '
        '<span class="bv-pie-largo">Los pronósticos son estimaciones estadísticas, no certezas. </span>'
        'Juega con responsabilidad.</span></div>')


def _barra_pasos(paso: int) -> str:
    # «bv-paso-N»: en el teléfono, desde el paso 2 se oculta la presentación (ver CSS)
    return (f'<div class="bv-pasos bv-paso-{paso}">' + "".join(f'<i class="{"on" if i <= paso else ""}"></i>' for i in (1, 2, 3))
            + f'<span>Paso {paso} de 3</span></div>')


# --------------------------------------------------------------------------- pasos
def _paso_deportes() -> None:
    st.markdown(_barra_pasos(1) + '<div class="bv-c-k">Personaliza tu ScoreLine · 20 segundos</div>'
                '<div class="bv-c-t">¿Qué deportes sigues?</div>'
                '<div class="bv-c-d">Elige uno o varios y armamos tu portada con sus partidos, rachas y pronósticos.</div>',
                unsafe_allow_html=True)
    st.markdown(_css_iconos(), unsafe_allow_html=True)   # la máscara (icono) de cada botón de deporte
    elegidos = st.session_state.get(_K_DEPS, [])
    with st.container(key="bv_deps_fila"):
        for col, dep in zip(st.columns(3), pf.DEPORTES):
            col.button(dep, key=f"bv_dep_{_CLAVE_DEP[dep]}", use_container_width=True,
                       type="primary" if dep in elegidos else "secondary", on_click=_alternar_deporte, args=(dep,))
    st.button("Me gustan todos", key="bv_todos", on_click=_todos, use_container_width=True)
    st.button("Siguiente →", key="bv_siguiente", on_click=_ir, args=(2,), use_container_width=True)
    st.button("Omitir por ahora", key="bv_omitir", on_click=_omitir, use_container_width=True)


def _paso_objetivo() -> None:
    st.markdown(_barra_pasos(2) + '<div class="bv-c-k">Casi listo</div><div class="bv-c-t">¿Qué buscas en ScoreLine?</div>'
                '<div class="bv-c-d">Pondremos eso primero cuando entres. Puedes cambiarlo cuando quieras.</div>',
                unsafe_allow_html=True)
    st.markdown(_css_iconos(), unsafe_allow_html=True)   # icono de cada objetivo
    actual = st.session_state.get(_K_OBJ)
    for clave, (_ico, titulo, _desc) in pf.OBJETIVOS.items():   # el icono lo pone el CSS (assets/icono_*.svg)
        st.button(titulo, key=f"bv_obj_{clave}", use_container_width=True,
                  type="primary" if actual == clave else "secondary", on_click=_elegir_objetivo, args=(clave,))
    st.button("Siguiente →", key="bv_siguiente", on_click=_ir, args=(3,), use_container_width=True)
    st.button("← Atrás", key="bv_atras", on_click=_ir, args=(1,), use_container_width=True)


def _paso_cuenta() -> None:
    prefs = _prefs_elegidas()
    if prefs:
        chips = [_chip_deporte(d) for d in prefs["deportes"]]   # ya escapados (llevan su icono SVG)
        chips.append(_svg(_ICONO_OBJ.get(prefs["objetivo"], "")) + _esc(pf.OBJETIVOS[prefs["objetivo"]][1]))
        resumen = '<div class="bv-resumen">' + "".join(f"<span>{c}</span>" for c in chips) + "</div>"
        titulo, desc = "¡Tu ScoreLine está listo!", "Crea tu cuenta gratis para guardar tus preferencias y tus favoritos."
    else:
        resumen = ""
        titulo, desc = ("Crea tu cuenta gratis",
                        "Guarda tus favoritos, recibe alertas de sus partidos y lleva tus pronósticos contigo. Sin tarjeta.")
    st.markdown(_barra_pasos(3) + f'<div class="bv-c-t">{titulo}</div><div class="bv-c-d">{desc}</div>{resumen}',
                unsafe_allow_html=True)
    auth_google.boton("portada")   # «Continuar con Google» (solo si está configurado)
    t_reg, t_login = st.tabs(["Crear cuenta", "Iniciar sesión"])
    with t_reg:
        _form_registro()
    with t_login:
        _form_login()
    st.button("Prefiero mirar primero · entrar sin cuenta", key="bv_saltar_pie", on_click=_finalizar, use_container_width=True)
    if not st.session_state.get(_K_OMITIO):
        st.button("← Atrás", key="bv_atras", on_click=_ir, args=(2,), use_container_width=True)


def _form_registro():
    oculto = "collapsed"   # la portada es fija: el nombre de cada campo va como texto de ayuda dentro del campo
    with st.form("bv_form_reg", border=False):
        c1, c2 = st.columns(2)
        nom = c1.text_input("Nombre de usuario", placeholder="Nombre de usuario", key="bv_nom", label_visibility=oculto)
        mail = c2.text_input("Correo electrónico", placeholder="Correo electrónico", key="bv_mail", label_visibility=oculto)
        c3, c4 = st.columns(2)
        tel = c3.text_input("Teléfono", placeholder="Teléfono (+56 9…)", key="bv_tel", label_visibility=oculto)
        pwd = c4.text_input("Contraseña", type="password", placeholder="Contraseña", key="bv_pwd", label_visibility=oculto)
        terminos = st.checkbox("Acepto los [Términos y Condiciones](?sec=terminos) y la "
                               "[Política de Privacidad](?sec=privacidad)", key="bv_terminos")
        mayor = st.checkbox("Confirmo que soy mayor de 18 años", key="bv_mayor")
        novedades = st.checkbox("Quiero recibir novedades y promociones (opcional)", key="bv_novedades")
        if st.form_submit_button("Crear cuenta gratis", type="primary", use_container_width=True):
            if len("".join(c for c in tel if c.isdigit())) < 7:
                st.error("Ingresa un número de teléfono válido.")
                return
            ok, msg = auth.registrar_usuario(nom, mail, pwd, telefono=tel, acepta_terminos=terminos,
                                             mayor_18=mayor, recibir_novedades=novedades)
            if not ok:
                st.error(msg)
                return
            auth.iniciar_sesion(mail, pwd)   # quien se registra entra directamente
            _finalizar()                     # y sus preferencias quedan en la cuenta nueva
            st.rerun()


def _form_login():
    with st.form("bv_form_login", border=False):
        mail = st.text_input("Correo electrónico", placeholder="Correo electrónico", key="bv_l_mail", label_visibility="collapsed")
        pwd = st.text_input("Contraseña", type="password", placeholder="Contraseña", key="bv_l_pwd", label_visibility="collapsed")
        if st.form_submit_button("Iniciar sesión", type="primary", use_container_width=True):
            ok, msg = auth.iniciar_sesion(mail, pwd)
            if not ok:
                st.error(msg)
                return
            _finalizar()
            st.rerun()


def render(partidos=None, logo_b64: str = ""):
    """Dibuja la portada completa (fija, a pantalla completa). Quien llama debe hacer st.stop() después."""
    partidos = list(partidos or [])
    st.markdown(_CSS, unsafe_allow_html=True)

    with st.container(key="bv_top"):
        st.markdown(_logo_html(logo_b64), unsafe_allow_html=True)
        st.button("Explorar sin cuenta →", key="bv_saltar_top", on_click=_finalizar)

    with st.container(key="bv_main"):
        izq, der = st.columns([1.25, 1], gap="large", vertical_alignment="center")
        with izq:
            st.markdown(_hero(partidos), unsafe_allow_html=True)
        with der:
            with st.container(key="bv_cuenta"):
                {1: _paso_deportes, 2: _paso_objetivo}.get(_paso(), _paso_cuenta)()

    st.markdown(_PIE, unsafe_allow_html=True)


def render_acceso(partidos=None, logo_b64: str = ""):
    """Vista de «Entrar» (botón de la barra superior): iniciar sesión o crear cuenta, con el mismo diseño de la portada.

    Pantalla completa y FIJA (sin scroll), sin publicidad, buscador ni franja de partidos. Quien llama debe hacer
    st.stop() después. El marcador «bv-paso-3» reutiliza las reglas del paso de registro de la portada: en el teléfono
    se oculta la presentación y en pantallas bajas la descripción, para que el formulario quepa sin desplazar."""
    partidos = list(partidos or [])
    st.markdown(_CSS, unsafe_allow_html=True)

    with st.container(key="bv_top"):
        st.markdown(_logo_html(logo_b64), unsafe_allow_html=True)
        st.button("← Volver a ScoreLine", key="bv_volver_top", on_click=_cerrar_acceso)   # discreto: sin el brillo de «Explorar»

    with st.container(key="bv_main"):
        izq, der = st.columns([1.25, 1], gap="large", vertical_alignment="center")
        with izq:
            st.markdown(_hero(partidos), unsafe_allow_html=True)
        with der:
            with st.container(key="bv_cuenta"):
                st.markdown('<span class="bv-paso-3" hidden></span>'
                            '<div class="bv-c-k">Tu cuenta ScoreLine</div>'
                            '<div class="bv-c-t">Entra a tu ScoreLine</div>'
                            '<div class="bv-c-d">Guarda tus favoritos, recibe alertas de sus partidos y lleva tus '
                            'pronósticos contigo. Crear tu cuenta es gratis y sin tarjeta.</div>',
                            unsafe_allow_html=True)
                auth_google.boton("acceso")   # «Continuar con Google» (solo si está configurado)
                t_login, t_reg = st.tabs(["Iniciar sesión", "Crear cuenta gratis"])
                with t_login:
                    _form_login()
                with t_reg:
                    _form_registro()

    st.markdown(_PIE, unsafe_allow_html=True)


# --------------------------------------------------------------------------- después de entrar
@st.dialog("Personaliza tu ScoreLine")
def dialogo_preferencias():
    """Cambiar las preferencias más tarde (desde Favoritos o el menú de la cuenta)."""
    prefs = pf.obtener() or pf.normalizar(None, None)
    deps = st.pills("¿Qué deportes sigues?", pf.DEPORTES, selection_mode="multi", default=prefs["deportes"],
                    format_func=lambda d: f"{pf.ICONOS[d]} {d}", key="pf_dlg_deps")
    obj = st.radio("¿Qué buscas en ScoreLine?", list(pf.OBJETIVOS), index=list(pf.OBJETIVOS).index(prefs["objetivo"]),
                   format_func=lambda o: f"{pf.OBJETIVOS[o][0]} {pf.OBJETIVOS[o][1]}", key="pf_dlg_obj")
    st.caption("Las preferencias ordenan lo que ves primero; no ocultan nada.")
    st.button("Guardar preferencias", type="primary", use_container_width=True, key="pf_dlg_ok", on_click=_guardar_dialogo)
    if st.session_state.pop("_pf_dlg_listo", False):
        st.rerun()   # recarga completa: cierra el diálogo y aplica el nuevo orden


def _guardar_dialogo() -> None:
    """Callback (corre antes de dibujar): así puede cambiar el deporte de la barra superior sin error."""
    nuevas = pf.normalizar(st.session_state.get("pf_dlg_deps"), st.session_state.get("pf_dlg_obj"))
    en_cuenta = pf.guardar(nuevas)
    pf.aplicar(nuevas, abrir_seccion=False)
    st.toast("Preferencias guardadas en tu cuenta." if en_cuenta else "Preferencias guardadas para esta sesión.")
    st.session_state["_pf_dlg_listo"] = True
