"""Modo oscuro de ScoreLine: la app entera con el degradado de la portada de bienvenida. Es la ÚLTIMA capa de estilo.

Se activa sola cuando el dispositivo está en modo oscuro (@media (prefers-color-scheme: dark)), igual que los widgets
nativos de Streamlit, que siguen al sistema gracias a [theme.light] y [theme.dark] en .streamlit/config.toml.
Si el usuario elige oscuro o claro en el menú ☰ de la barra superior, modo_tema.py reescribe esa condición al vuelo
(y hace que los widgets nativos lo sigan), así que esta hoja no necesita saber nada de esa elección.
En modo claro esta hoja no hace nada.

Cómo está hecha
  1. Variables: tema.py pinta casi todo con --sl-* (y las capas anteriores con --pl-*). Aquí se redefinen para el
     oscuro, así que la mayoría de los componentes cambian sin tocarlos. --sl-accent pasa a un índigo claro (#818CF8)
     porque se usa sobre todo como color de TEXTO; donde va de fondo con texto blanco se usa --sl-accent-bg.
  2. Fondo: el degradado índigo/violeta y la cuadrícula de la portada (bienvenida.py), fijo al desplazar.
  3. Superficies: cristal oscuro sobre el degradado, con bordes violeta suaves.
  4. Correcciones por pantalla: colores escritos a mano en otros módulos (fondos blancos, textos casi negros) que
     quedaban ilegibles. Cada bloque dice a qué pantalla pertenece. Contraste mínimo WCAG AA (4,5:1 en texto normal).

Los selectores empiezan por «html:root body» para ganar en especificidad a las capas anteriores (también dentro de
los diálogos, que no cuelgan de .stApp).

Uso en app.py (después de movimiento.aplicar(), para que gane a todas las capas):
    oscuro.aplicar()
"""
import colorsys
import importlib
import re

import streamlit as st

_CSS = """
<style>
@media (prefers-color-scheme: dark) {

/* ═════════ 1. Variables ═════════ */
:root, html body .stApp, html:root body [role="dialog"] {
  color-scheme: dark;
  --sl-bg: #0F0C2B;
  --sl-surface: rgba(30, 25, 74, .62);
  --sl-surface-2: rgba(255, 255, 255, .04);
  --sl-hover: rgba(255, 255, 255, .07);
  --sl-border: rgba(167, 139, 250, .18);
  --sl-border-strong: rgba(167, 139, 250, .34);
  --sl-text: #FFFFFF;
  --sl-text-2: #E4E1FA;
  --sl-muted: #BDB8E3;
  --sl-faint: #9F9ACB;
  --sl-accent: #818CF8;
  --sl-accent-hover: #A5B4FC;
  --sl-accent-bg: #6366F1;
  --sl-accent-soft: rgba(99, 102, 241, .22);
  --sl-accent-line: rgba(165, 180, 252, .38);
  --sl-live: #F87171;
  --sl-live-bg: #DC2626;
  --sl-live-soft: rgba(248, 113, 113, .15);
  --sl-win: #4ADE80;
  --sl-win-soft: rgba(74, 222, 128, .13);
  --sl-loss: #F87171;
  --sl-loss-soft: rgba(248, 113, 113, .13);
  --sl-warn: #FBBF24;
  --sl-warn-soft: rgba(251, 191, 36, .13);
  --sl-gold: #F3DC97;
  --sl-shadow: 0 1px 2px rgba(0, 0, 0, .35);
  --sl-ib-bg: rgba(255, 255, 255, .075); --sl-ib-bd: rgba(167, 139, 250, .26); --sl-ib-hover: rgba(255, 255, 255, .13); --sl-ib-solid: #1C1748;
  --sl-chart-ok: #16A34A; --sl-chart-no: #6366F1;   /* validados sobre la superficie oscura */
  --sl-shadow-md: 0 24px 48px -28px rgba(0, 0, 0, .85), inset 0 1px 0 rgba(255, 255, 255, .05);
  --sl-pop: #1C1848;
}

/* ═════════ 2. Fondo: degradado y cuadrícula de la portada ═════════ */
html body, html body .stApp {
  background:
    radial-gradient(55% 60% at 8% 0%, rgba(99, 102, 241, .34) 0%, transparent 62%),
    radial-gradient(50% 55% at 100% 100%, rgba(139, 92, 246, .30) 0%, transparent 62%),
    radial-gradient(35% 40% at 85% 10%, rgba(56, 189, 248, .08) 0%, transparent 70%),
    linear-gradient(160deg, #15103F 0%, #0D0A26 100%) !important;
  background-attachment: fixed !important;
  color: var(--sl-text-2);
}
html body [data-testid="stAppViewContainer"], html body [data-testid="stMain"], html body [data-testid="stHeader"],
html body [data-testid="stBottom"] > div, html body [data-testid="stBottomBlockContainer"] { background: transparent !important; }
html body [data-testid="stAppViewContainer"]::before { content: ""; position: fixed; inset: 0; pointer-events: none; z-index: 0; opacity: .35;
  background-image: linear-gradient(rgba(255, 255, 255, .045) 1px, transparent 1px), linear-gradient(90deg, rgba(255, 255, 255, .045) 1px, transparent 1px);
  background-size: 40px 40px; -webkit-mask-image: radial-gradient(75% 65% at 40% 35%, #000, transparent);
  mask-image: radial-gradient(75% 65% at 40% 35%, #000, transparent); }
html body [data-testid="stMain"] { position: relative; z-index: 1; }

/* ═════════ 3. Base: texto, títulos, enlaces, botones ═════════ */
html body [data-testid="stMain"] :is(h1, h2, h3, h4, h5, h6) { color: var(--sl-text) !important; -webkit-text-fill-color: var(--sl-text) !important; }
html body [data-testid="stMarkdownContainer"] :is(p, li) { color: var(--sl-text-2); }
html body [data-testid="stMarkdownContainer"] :is(strong, b) { color: var(--sl-text); }
html body [data-testid="stMarkdownContainer"] a { color: var(--sl-accent-hover) !important; }
html body ::selection { background: rgba(129, 140, 248, .45); color: #FFFFFF; }
html body ::-webkit-scrollbar-thumb { background: rgba(167, 139, 250, .35) !important; background-clip: content-box !important; }
html:root body [data-testid="stWidgetLabel"] :is(p, span, label) { color: var(--sl-text-2) !important; -webkit-text-fill-color: var(--sl-text-2) !important; }
html:root body [data-testid="stCaptionContainer"] { color: var(--sl-muted) !important; }

/* Botón principal: el degradado de la portada (en el área principal, diálogos y formularios) */
html:root body :is(button[kind="primary"], [data-testid="stBaseButton-primary"], button[kind="primaryFormSubmit"], [data-testid="stBaseButton-primaryFormSubmit"]) {
  background: linear-gradient(135deg, #6366F1, #8B5CF6 55%, #A855F7) !important; border-color: transparent !important;
  color: #FFFFFF !important; -webkit-text-fill-color: #FFFFFF !important; box-shadow: 0 12px 26px -14px rgba(139, 92, 246, .95) !important; }
html:root body :is(button[kind="primary"], [data-testid="stBaseButton-primary"], button[kind="primaryFormSubmit"]) :is(p, span) {
  color: #FFFFFF !important; -webkit-text-fill-color: #FFFFFF !important; }
html:root body :is(button[kind="primary"], [data-testid="stBaseButton-primary"]):hover { filter: brightness(1.08); }
/* Menús desplegables (selectbox, multiselect, popover) */
html:root body [data-baseweb="popover"] :is([data-baseweb="menu"], ul[role="listbox"]),
html:root body [data-testid="stSelectboxVirtualDropdown"] { background: var(--sl-pop) !important; border: 1px solid var(--sl-border) !important; }
html:root body [data-baseweb="popover"] :is(li, [role="option"]), html:root body [data-baseweb="popover"] :is(li, [role="option"]) * {
  color: var(--sl-text-2) !important; -webkit-text-fill-color: var(--sl-text-2) !important; }
html:root body [data-baseweb="popover"] :is([role="option"]:hover, [role="option"][aria-selected="true"], li:hover) { background: rgba(255, 255, 255, .08) !important; }
html:root body [data-testid="stPopoverBody"] { background: var(--sl-pop) !important; border: 1px solid var(--sl-border) !important; }
/* Avisos nativos (st.info / st.success / st.error…) */
html:root body [data-testid="stAlert"] [data-testid="stAlertContainer"] { background: rgba(99, 102, 241, .14) !important; border: 1px solid var(--sl-accent-line) !important; }
html:root body [data-testid="stAlert"] [data-testid="stAlertContainer"] :is(p, div, span) { color: var(--sl-text-2) !important; -webkit-text-fill-color: var(--sl-text-2) !important; }
html:root body [data-testid="stExpander"] details { background: var(--sl-surface) !important; border-color: var(--sl-border) !important; }
html:root body [data-testid="stExpander"] summary :is(p, span) { color: var(--sl-text) !important; }
html:root body [data-testid="stToast"] { background: var(--sl-pop) !important; color: var(--sl-text) !important; border: 1px solid var(--sl-border) !important; }

/* Botones secundarios del área principal: pulido.py los pinta de blanco con este mismo selector; repetirlo aquí
   (después y con la misma especificidad) los oscurece justo donde él ganaba, sin tocar los botones con estilo propio. */
body .stApp [data-testid="stMain"] .stButton > button,
body .stApp [data-testid="stMain"] .stButton > button * { color: var(--sl-text-2) !important; -webkit-text-fill-color: var(--sl-text-2) !important; }
body .stApp [data-testid="stMain"] .stButton > button:hover,
body .stApp [data-testid="stMain"] .stButton > button:hover * { color: #FFFFFF !important; -webkit-text-fill-color: #FFFFFF !important; }
body .stApp [data-testid="stMain"] .stButton > button { background: var(--sl-surface) !important; border-color: var(--sl-border) !important; }
body .stApp [data-testid="stMain"] .stButton > button:hover { background: rgba(255, 255, 255, .1) !important; border-color: var(--sl-border-strong) !important; }

/* Formularios (st.form): venían en blanco sólido */
html:root body [data-testid="stForm"] { background: rgba(255, 255, 255, .04) !important; border-color: var(--sl-border) !important; }
html:root body [data-testid="stForm"] :is(p, label) { color: var(--sl-text-2); }

/* Diálogos (st.dialog): cristal sobre el degradado */
html:root body [role="dialog"] { background: linear-gradient(160deg, #1D1850 0%, #130F35 100%) !important; border: 1px solid var(--sl-border-strong) !important;
  color: var(--sl-text-2) !important; box-shadow: 0 40px 80px -30px rgba(0, 0, 0, .9) !important; }
html:root body [role="dialog"] :is(h1, h2, h3, h4) { color: #FFFFFF !important; -webkit-text-fill-color: #FFFFFF !important; }
html:root body [role="dialog"] .stButton > button[kind="secondary"] { background: rgba(255, 255, 255, .06) !important; border: 1px solid var(--sl-border-strong) !important;
  color: var(--sl-text-2) !important; -webkit-text-fill-color: var(--sl-text-2) !important; box-shadow: none !important; }
html:root body [role="dialog"] .stButton > button[kind="secondary"] :is(p, span) { color: inherit !important; -webkit-text-fill-color: inherit !important; }
html:root body [role="dialog"] .stButton > button[kind="secondary"]:hover { background: rgba(255, 255, 255, .11) !important; color: #FFFFFF !important; -webkit-text-fill-color: #FFFFFF !important; }
/* …salvo los botones dorados de Pro, que conservan su estilo */
html:root body [role="dialog"] [class*="st-key-pp_pro"] .stButton > button { background: linear-gradient(135deg, #1D1912, #0B0A08) !important;
  color: #F3DC97 !important; -webkit-text-fill-color: #F3DC97 !important; border: 1px solid rgba(231, 190, 98, .6) !important; }
html:root body [role="dialog"] button[aria-label="Close"] svg { color: var(--sl-muted) !important; fill: currentColor; }

/* Menú lateral (ya era oscuro): rótulos y pie con más contraste */
html:root body [data-testid="stSidebar"] :is(.sl-nav-label, .sl-sb-foot, .sl-sb-foot span) { color: #A9A4D3 !important; }
html:root body [data-testid="stSidebar"] summary [data-testid="stIconMaterial"] { color: #A9A4D3 !important; }

/* ═════════ 3b. HTML con estilos en línea (style="…"): modal Pro, cuenta, tablas NBA, etc. ═════════
   Varios módulos escriben colores fijos de la paleta clara directamente en el HTML. React los normaliza a la forma
   «propiedad: rgb(r, g, b)», así que se reconocen por ese texto. En oscuro se traducen a la paleta oscura (un estilo
   en línea sin !important pierde ante !important de una hoja). */
html:root body :is([style*="background: rgb(255, 255, 255)"], [style*="background: rgb(248, 250, 252)"], [style*="background: rgb(241, 245, 249)"],
  [style*="background: rgb(245, 247, 255)"], [style*="background: rgb(226, 232, 240)"], [style*="gradient(rgb(245, 247, 255)"],
  [style*="rgb(248, 250, 252), rgb(224, 231, 255)"], [style*="background-color: rgb(255, 255, 255)"]) {
  background: rgba(255, 255, 255, .05) !important; border-color: var(--sl-border) !important; }
html:root body [style*="background: rgb(238, 242, 255)"] { background: var(--sl-accent-soft) !important; border-color: var(--sl-accent-line) !important; }
html:root body [style*="background: rgb(255, 241, 242)"] { background: var(--sl-live-soft) !important; }
html:root body [style*="background: rgb(236, 253, 245)"] { background: var(--sl-win-soft) !important; }
html:root body [style*="rgb(255, 251, 235), rgb(238, 242, 255)"] { background: linear-gradient(90deg, rgba(251, 191, 36, .12), rgba(99, 102, 241, .16)) !important;
  border-color: rgba(251, 191, 36, .35) !important; }
html:root body :is([style*="solid rgb(226, 232, 240)"], [style*="dashed rgb(226, 232, 240)"], [style*="border-color: rgb(226, 232, 240)"], [style*="solid rgb(229, 231, 235)"]) {
  border-color: var(--sl-border) !important; }
html:root body [style*="dashed rgb(199, 210, 254)"] { border-color: var(--sl-accent-line) !important; }
html:root body :is([style*="color: rgb(15, 23, 42)"], [style*="color: rgb(30, 27, 75)"], [style*="color: rgb(17, 24, 39)"], [style*="color: rgb(24, 24, 27)"]) {
  color: #FFFFFF !important; -webkit-text-fill-color: #FFFFFF !important; }
html:root body :is([style*="color: rgb(30, 41, 59)"], [style*="color: rgb(51, 65, 85)"]) { color: var(--sl-text-2) !important; -webkit-text-fill-color: var(--sl-text-2) !important; }
html:root body :is([style*="color: rgb(71, 85, 105)"], [style*="color: rgb(100, 116, 139)"], [style*="color: rgb(148, 163, 184)"]) {
  color: var(--sl-muted) !important; -webkit-text-fill-color: var(--sl-muted) !important; }
html:root body :is([style*="color: rgb(79, 70, 229)"], [style*="color: rgb(67, 56, 202)"]) { color: #A5B4FC !important; -webkit-text-fill-color: #A5B4FC !important; }
html:root body [style*="color: rgb(4, 120, 87)"] { color: #6EE7B7 !important; -webkit-text-fill-color: #6EE7B7 !important; }
html:root body [style*="color: rgb(225, 29, 72)"] { color: #FDA4AF !important; }
/* …pero el texto blanco sobre fondo de color (p. ej. «RECOMENDADO») sigue blanco */
html:root body [style*="background: rgb(79, 70, 229)"] { color: #FFFFFF !important; }

/* Barra inferior móvil y botón para abrir el menú (»): venían en blanco */
html:root body .stApp [class*="st-key-sl_mob_bar"] { background: rgba(17, 13, 46, .92) !important; border-top: 1px solid var(--sl-border-strong) !important;
  box-shadow: 0 -10px 28px -14px rgba(0, 0, 0, .9) !important; }
html:root body [data-testid="stExpandSidebarButton"] { background: rgba(30, 25, 74, .85) !important; border-color: var(--sl-border-strong) !important;
  color: #E4E1FA !important; }
html:root body [data-testid="stExpandSidebarButton"] svg { color: #E4E1FA !important; fill: currentColor; }

/* ═════════ 4. Barra superior, franja de partidos y anuncios ═════════ */
html:root body a.slt-all { color: var(--sl-accent-hover) !important; }
html:root body .slt-nav { color: var(--sl-muted) !important; }
html:root body .slt-badge.is-live { color: #FCA5A5 !important; }
html:root body .sl-ad-creativo .sl-ad-prueba { color: currentColor !important; opacity: .75 !important; }
html:root body .sl-ad-creativo.is-tienda { background: linear-gradient(100deg, rgba(234, 88, 12, .22), rgba(251, 146, 60, .12)) !important; border-color: rgba(251, 146, 60, .4) !important; color: #FED7AA !important; }
html:root body .sl-ad-creativo.is-tienda .sl-ad-txt b { color: #FFEDD5 !important; }
html:root body .sl-ad-creativo.is-tienda .sl-ad-txt span { color: #FDBA74 !important; }
html:root body .sl-ad-creativo.is-tienda .sl-ad-prueba { color: rgba(255, 237, 213, .6) !important; }
html:root body .sl-ad-creativo.is-tienda .sl-ad-cta { background: #C2410C !important; color: #FFFFFF !important; }
html:root body .stApp [class*="st-key-sl_ad_quitar"] button { color: var(--sl-gold) !important; -webkit-text-fill-color: var(--sl-gold) !important;
  border-color: rgba(231, 190, 98, .45) !important; background: rgba(231, 190, 98, .07) !important; }
html:root body .stApp [class*="st-key-sl_ad_quitar"] button:hover { background: rgba(231, 190, 98, .14) !important; }
/* Autocompletado del buscador */
html:root body .sl-ac-drop { background: var(--sl-pop) !important; border-color: var(--sl-border-strong) !important; box-shadow: 0 24px 48px -16px rgba(0, 0, 0, .8) !important; }
html:root body :is(.sl-ac-head, .sl-ac-foot) { background: rgba(255, 255, 255, .04) !important; border-color: var(--sl-border) !important; color: var(--sl-muted) !important; }
html:root body .sl-ac-item { border-color: var(--sl-border) !important; }
html:root body :is(.sl-ac-item:hover, .sl-ac-item.active) { background: rgba(255, 255, 255, .07) !important; }
html:root body .sl-ac-name { color: #FFFFFF !important; }
html:root body .sl-ac-name mark { background: var(--sl-accent-soft) !important; color: #C7D2FE !important; }
html:root body .sl-ac-sub { color: var(--sl-muted) !important; }
html:root body :is(.sl-ac-av.eq, .sl-ac-av.liga, .sl-ac-av.jug) { background: rgba(255, 255, 255, .08) !important; border-color: var(--sl-border) !important; }
html:root body .sl-ac-tag { background: rgba(255, 255, 255, .06) !important; border-color: var(--sl-border) !important; color: var(--sl-muted) !important; }
html:root body .sl-ac-tag.vivo { background: var(--sl-live-soft) !important; color: #FCA5A5 !important; border-color: rgba(248, 113, 113, .35) !important; }
html:root body :is(.sl-ac-tag.eq, .sl-ac-tag.hoy) { background: var(--sl-accent-soft) !important; color: #C7D2FE !important; border-color: var(--sl-accent-line) !important; }
html:root body .sl-ac-tag.jug { background: rgba(167, 139, 250, .18) !important; color: #DDD6FE !important; border-color: rgba(167, 139, 250, .35) !important; }
html:root body .sl-ac-clear { background: rgba(255, 255, 255, .07) !important; color: var(--sl-muted) !important; }

/* ═════════ 5. Inicio ═════════ */
/* Paneles (Partido del día, Partidos destacados, Resumen) */
html:root body .dash-panel-box { background: var(--sl-surface) !important; border-color: var(--sl-border) !important; }
html:root body .dash-panel-box.potd-hero { background: radial-gradient(130% 70% at 50% -10%, rgba(99, 102, 241, .28), transparent 62%), var(--sl-surface) !important;
  border-color: var(--sl-accent-line) !important; box-shadow: 0 24px 48px -26px rgba(99, 102, 241, .7) !important; }
html:root body .potd-hero .dp-kicker { background: var(--sl-accent-bg) !important; color: #FFFFFF !important; }
html:root body .potd-hero.is-live .dp-kicker { background: var(--sl-live-bg) !important; }
html:root body :is(.potd-matchup, .potd-hero .potd-matchup) { background: rgba(255, 255, 255, .04) !important; border-color: var(--sl-border) !important; }
html:root body .potd-vs { color: var(--sl-muted) !important; }
html:root body .potd-hero .potd-side.is-fav .potd-name ~ *, html:root body .potd-fav-tag { color: #C7D2FE !important; }
html:root body :is(.dp-title, .dp-team-line, .dp-score) { color: #FFFFFF !important; }
html:root body :is(.dp-team-line.muted, .dp-time, .dp-link, .dp-time-tag, .dp-dots) { color: var(--sl-muted) !important; }
html:root body .dp-match-row { background: rgba(255, 255, 255, .04) !important; border-color: var(--sl-border) !important; }
html:root body .dp-tag-live { color: #FCA5A5 !important; }
html:root body .potd-pick-msg { color: var(--sl-muted) !important; }
html:root body .sl-prob-title { color: var(--sl-muted) !important; }
html:root body .sl-prob-bar { background: rgba(255, 255, 255, .1) !important; }
html:root body .sl-prob-away { background: rgba(255, 255, 255, .28) !important; }
html:root body .sl-prob-draw { background: #A5B4FC !important; }
html:root body :is(.sl-sec-title) { color: #FFFFFF !important; }
html:root body :is(.sl-sec-sub, .sl-live-meta) { color: var(--sl-muted) !important; }
html:root body .sl-live-pill { color: #FCA5A5 !important; background: var(--sl-live-soft) !important; }
/* Pronósticos ScoreLine */
html:root body .spr-stat { background: linear-gradient(135deg, rgba(99, 102, 241, .2), rgba(139, 92, 246, .12)) !important; }
html:root body .spr-ring span { background: #1C1848 !important; color: #FFFFFF !important; }
html:root body .spr-row { background: rgba(255, 255, 255, .04) !important; border-color: var(--sl-border) !important; }
html:root body .spr-prob { background: var(--sl-accent-soft) !important; color: #C7D2FE !important; }
html:root body .spr-pick.is-lock { color: var(--sl-gold) !important; }
html:root body .spr-prob.is-lock { background: rgba(231, 190, 98, .18) !important; color: var(--sl-gold) !important; }
html:root body .spr-st.is-ok { color: var(--sl-win) !important; }
/* Tarjetas de partido (En vivo / Inicio) */
html:root body .sl-mcard, html:root body .sl-mcard.is-pre { background: var(--sl-surface) !important; border-color: var(--sl-border) !important; }
html:root body :is(.sl-mcard.is-in, .sl-mcard.is-live) { background: linear-gradient(180deg, rgba(248, 113, 113, .14) 0%, var(--sl-surface) 55%) !important;
  border-color: rgba(248, 113, 113, .35) !important; }
html:root body .sl-mcard.is-post { background: rgba(255, 255, 255, .03) !important; border-color: var(--sl-border) !important; }
html:root body :is(.sl-mname, .sl-mscore, .sl-mscore-big, .sl-mcard.is-in .sl-mname, .sl-mcard.is-in .sl-mscore-big) { color: #FFFFFF !important; }
html:root body :is(.sl-mtop, .sl-mcard.is-in .sl-mtop, .sl-mscore-big.muted, .sl-mcard.is-post .sl-mscore-big, .sl-pre-info-sub) { color: var(--sl-muted) !important; }
html:root body .sl-pre-info { color: #C7D2FE !important; border-top-color: var(--sl-border) !important; }
html:root body :is(.sl-prob-wrap, .sl-mcard.is-in .sl-prob-wrap) { border-top-color: var(--sl-border) !important; }
html:root body :is(.sl-prob-labels, .sl-mcard.is-in .sl-prob-labels) { color: var(--sl-text-2) !important; }
html:root body .sl-mcard.is-in .sl-prob-bar { background: rgba(255, 255, 255, .1) !important; }
html:root body .sl-mcard.is-in .sl-prob-home { background: var(--sl-accent) !important; }
html:root body .sl-mstate.pre { background: var(--sl-accent-soft) !important; color: #C7D2FE !important; }
html:root body .sl-mstate.post { background: rgba(255, 255, 255, .08) !important; color: var(--sl-muted) !important; }
html:root body .sl-pcard { background: var(--sl-surface) !important; border-color: var(--sl-border) !important; }
html:root body .sl-pmeta-row { color: var(--sl-muted) !important; }
html:root body .sl-pmeta-row b { color: #FFFFFF !important; }
/* Jugadores favoritos / destacados (tarjeta con mini-gráfico) */
html:root body .sl-pname { color: #FFFFFF !important; }
html:root body .sl-pkicker { color: #C4B5FD !important; }
html:root body .sl-pspark-val { color: var(--sl-muted) !important; }
html:root body .sl-pspark-val.last { color: #A5B4FC !important; }
html:root body .sl-pspark i { background: rgba(165, 180, 252, .45) !important; }
html:root body .sl-pav-wrap { background: radial-gradient(circle at 50% 20%, rgba(255, 255, 255, .2) 0%, rgba(99, 102, 241, .35) 60%, rgba(139, 92, 246, .45) 100%) !important; }
html:root body .sl-pav { border-color: rgba(255, 255, 255, .25) !important; }
html:root body .sl-ptrend.up { background: var(--sl-win-soft) !important; color: #86EFAC !important; border-color: rgba(74, 222, 128, .32) !important; }
html:root body .sl-ptrend.down { background: var(--sl-loss-soft) !important; color: #FCA5A5 !important; border-color: rgba(248, 113, 113, .35) !important; }
html:root body .sl-ptrend.flat { background: var(--sl-accent-soft) !important; color: #C7D2FE !important; border-color: var(--sl-accent-line) !important; }
/* «Próximo partido» / héroe de En vivo */
html:root body .sl-vh-kicker { background: var(--sl-accent-bg) !important; color: #FFFFFF !important; }
html:root body .sl-vhero.is-in .sl-vh-kicker { background: var(--sl-live-bg) !important; }
html:root body .sl-vh-hora { color: #C7D2FE !important; }
html:root body .sl-pp-nota span { color: #C7D2FE !important; }

/* ═════════ 6. Bloques Pro bloqueados y banners del plan gratis ═════════ */
html:root body :is(.sl-pro-locked, .sl-pro-box) { background: linear-gradient(135deg, rgba(231, 190, 98, .12), rgba(30, 25, 74, .55)) !important;
  border-color: rgba(231, 190, 98, .4) !important; }
html:root body .sl-pro-blur { color: var(--sl-text-2) !important; }
html:root body .sl-pro-overlay { color: var(--sl-gold) !important; }
html:root body .sl-pro-overlay span:not(.sl-gold-tag) { color: var(--sl-gold) !important; }
html:root body .sl-gold-tag { background: linear-gradient(135deg, #F8E7AE, #E7BE62 45%, #B98A32) !important; color: #241A06 !important; -webkit-text-fill-color: #241A06 !important; }
html:root body :is(.sl-pro-box-title, .sl-pro-open) { color: #FFFFFF !important; }
html:root body .sl-pro-tag { color: var(--sl-gold) !important; }
html:root body .sl-free-banner { background: linear-gradient(90deg, rgba(251, 191, 36, .1) 0%, rgba(99, 102, 241, .16) 100%) !important;
  border-color: rgba(251, 191, 36, .32) !important; color: var(--sl-text-2) !important; }
html:root body .sl-free-tag { color: #C7D2FE !important; }
html:root body .sl-free-msg { color: var(--sl-text-2) !important; }
html:root body :is(.sl-free-msg b, .sl-free-msg strong) { color: #C7D2FE !important; }
html:root body .sl-chip-blur-wrap { background: rgba(255, 255, 255, .04) !important; border-color: var(--sl-border) !important; }
html:root body .sl-chip-blur-txt { color: var(--sl-text-2) !important; }
/* .sl-skel-card (esqueletos de Inicio): su versión oscura está en carga.py */

/* ═════════ 7. Analizador (tarjeta de veredicto) ═════════ */
html:root body :is(.vc, .az-linea) { background: var(--sl-surface) !important; border-color: var(--sl-border) !important; color: var(--sl-text-2) !important; }
html:root body .vc :is(b, .vc-big) { color: #FFFFFF !important; }
html:root body .vc :is(span, small, summary, .vc-sub, .vc-axis span) { color: var(--sl-muted); }
html:root body .az-linea { color: #FFFFFF !important; }
html:root body :is(.vc-badge, .vc-logo.is-foto, .vc-pill.eq) { background: rgba(255, 255, 255, .08) !important; color: var(--sl-text-2) !important; }
html:root body .vc-pill.ok { background: var(--sl-win-soft) !important; color: #86EFAC !important; }
html:root body .vc-pill.ko { background: var(--sl-loss-soft) !important; color: #FCA5A5 !important; }
html:root body .vc-corte-t { background: rgba(251, 191, 36, .15) !important; color: #FCD34D !important; }
html:root body .vc-bar i.n { background: rgba(255, 255, 255, .14) !important; }
html:root body .vc-bar i.p { background: rgba(251, 191, 36, .3) !important; }
html:root body .vc-axis .ok { color: #86EFAC !important; }
html:root body .vc-axis .ko { color: #FCA5A5 !important; }
html:root body .vc-axis .eq { color: #FCD34D !important; }
html:root body .vc-mets > div { background: rgba(255, 255, 255, .05) !important; }
html:root body .vc-ctx { border-top-color: var(--sl-border) !important; }
html:root body .vc-bajas li span { color: var(--sl-muted) !important; }

/* ═════════ 8. Destacadas (Top Expected) ═════════ */
html:root body .sl-exp-hero { background: radial-gradient(120% 140% at 0% 0%, rgba(165, 180, 252, .25), transparent 55%), linear-gradient(135deg, rgba(79, 70, 229, .35), rgba(124, 58, 237, .25)) !important;
  border-color: var(--sl-accent-line) !important; }
html:root body .sl-exp-hero-badge { color: #C7D2FE !important; border-color: var(--sl-accent-line) !important; background: rgba(255, 255, 255, .06) !important; }
html:root body .sl-exp-hero-title, html:root body .sl-exp-hero-title span { color: #FFFFFF !important; -webkit-text-fill-color: #FFFFFF !important; }
html:root body .sl-exp-hero-sub { color: #C7D2FE !important; }
html:root body :is(.sl-exp-card, .sl-exp-lockbox) { background: var(--sl-surface) !important; border-color: var(--sl-border) !important; color: var(--sl-text-2) !important; }
html:root body .sl-exp-card:hover { border-color: var(--sl-accent-line) !important; }
html:root body :is(.sl-exp-match, .sl-exp-match b, .sl-exp-pline, .sl-exp-lockbox h4) { color: #FFFFFF !important; }
html:root body :is(.sl-exp-meta, .sl-exp-preal, .sl-exp-lockbox p, .sl-exp-vs) { color: var(--sl-muted) !important; }
html:root body .sl-exp-pprob { color: var(--sl-text-2) !important; }
html:root body .sl-exp-pcat { color: #C7D2FE !important; }
html:root body .sl-exp-rank { background: rgba(251, 191, 36, .14) !important; color: #FCD34D !important; border-color: rgba(251, 191, 36, .35) !important; }
html:root body :is(.sl-exp-badge-ok, .sl-exp-odds) { background: var(--sl-win-soft) !important; color: #86EFAC !important; border-color: rgba(74, 222, 128, .32) !important; }
html:root body .sl-exp-prow { background: rgba(255, 255, 255, .04) !important; border-color: var(--sl-border) !important; }
html:root body .sl-exp-av { background: radial-gradient(circle at 50% 25%, rgba(255, 255, 255, .14), rgba(99, 102, 241, .25)) !important; border-color: var(--sl-accent-line) !important; }
html:root body .sl-exp-bar { background: rgba(255, 255, 255, .1) !important; }
html:root body .sl-exp-lock-ico { background: rgba(251, 191, 36, .14) !important; border-color: rgba(251, 191, 36, .35) !important; }

/* ═════════ 9. Favoritos ═════════ */
html:root body :is(.pt-kpi, .pt-card, .tarjeta.pt-card) { background: var(--sl-surface) !important; border-color: var(--sl-border) !important; color: var(--sl-text-2) !important; }
html:root body :is(.pt-kpi:hover, .pt-card:hover) { border-color: var(--sl-accent-line) !important; }
html:root body .pt-kpi-ico { background: rgba(255, 255, 255, .08) !important; }
html:root body .pt-kpi--indigo .pt-kpi-ico { background: rgba(99, 102, 241, .22) !important; }
html:root body .pt-kpi--violet .pt-kpi-ico { background: rgba(167, 139, 250, .2) !important; }
html:root body .pt-kpi--live .pt-kpi-ico { background: rgba(248, 113, 113, .18) !important; }
html:root body .pt-kpi--gold .pt-kpi-ico { background: rgba(251, 191, 36, .16) !important; }
html:root body :is(.pt-kpi-val, .pt-kpi-name, .pt-nom, .pt-prox b, .pt-stats b, .pt-bajas b, .pt-vacio b) { color: #FFFFFF !important; }
html:root body .pt-kpi--live .pt-kpi-val { color: #FCA5A5 !important; }
html:root body :is(.pt-kpi-lbl, .pt-kpi-sub, .pt-sub, .pt-forma small, .pt-stats span, .pt-linea span i) { color: var(--sl-muted) !important; }
html:root body :is(.pt-prox, .pt-racha, .pt-bajas) { color: var(--sl-text-2) !important; }
html:root body .pt-kpi-pill { background: rgba(251, 191, 36, .14) !important; border-color: rgba(251, 191, 36, .35) !important; color: #FCD34D !important; }
html:root body .pt-foto { background: radial-gradient(circle at 50% 22%, rgba(255, 255, 255, .16), rgba(99, 102, 241, .3)) !important; border-color: rgba(255, 255, 255, .2) !important; }
html:root body .pt-tag { color: #C7D2FE !important; background: var(--sl-accent-soft) !important; border-color: var(--sl-accent-line) !important; }
html:root body .pt-tag.pronto { color: #FCD34D !important; background: rgba(251, 191, 36, .14) !important; border-color: rgba(251, 191, 36, .35) !important; }
html:root body :is(.pt-linea span, .pt-stats div) { background: rgba(255, 255, 255, .05) !important; border-color: var(--sl-border) !important; color: #FFFFFF !important; }
html:root body .tarjeta .pt-f.g { background: #15803D !important; color: #FFFFFF !important; -webkit-text-fill-color: #FFFFFF !important; }
html:root body .tarjeta .pt-f.p { background: #B91C1C !important; color: #FFFFFF !important; -webkit-text-fill-color: #FFFFFF !important; }
html:root body .pt-chip.out { color: #FCA5A5 !important; background: rgba(248, 113, 113, .14) !important; border-color: rgba(248, 113, 113, .35) !important; }
html:root body .pt-chip.dudoso { color: #FDBA74 !important; background: rgba(251, 146, 60, .14) !important; border-color: rgba(251, 146, 60, .35) !important; }
html:root body .pt-chip.duda { color: #FDE047 !important; background: rgba(250, 204, 21, .12) !important; border-color: rgba(250, 204, 21, .32) !important; }
html:root body :is(.pt-chip.probable, .pt-chip.ok) { color: #86EFAC !important; background: var(--sl-win-soft) !important; border-color: rgba(74, 222, 128, .32) !important; }
html:root body .pt-vacio { background: rgba(255, 255, 255, .04) !important; border-color: var(--sl-border-strong) !important; color: var(--sl-muted) !important; }

/* ═════════ 10. Herramientas: líneas (barras verdes/rojas) y tenis ═════════ */
html:root body .stApp .fl-b.ok, html:root body .stApp .fl.eq .fl-b.ok { color: #052E16 !important; }
html:root body .tl { background: var(--sl-surface) !important; border-color: var(--sl-border) !important; color: var(--sl-text-2) !important; }
html:root body .tl :is(b, strong) { color: #FFFFFF !important; }
html:root body .tl-f { color: var(--sl-muted) !important; }
html:root body :is(.tl-m, .tlt-bar) { background: rgba(255, 255, 255, .1) !important; }
html:root body :is(.tlt, .tl-ver) { background: rgba(255, 255, 255, .05) !important; border-color: var(--sl-border) !important; color: var(--sl-text-2) !important; }
html:root body .tlt-pct { color: #86EFAC !important; }

/* Fichas de equipos (NBA): cabecera de equipo y panel bloqueado */
html:root body .sl-team-pill { background: var(--sl-surface) !important; border-color: var(--sl-border) !important; color: #FFFFFF !important; }
html:root body .sl-team-name { color: #FFFFFF !important; }
html:root body .sl-team-badge.local { background: var(--sl-accent-soft) !important; color: #C7D2FE !important; border-color: var(--sl-accent-line) !important; }
html:root body .sl-team-badge.visita { background: rgba(255, 255, 255, .07) !important; color: var(--sl-muted) !important; border-color: var(--sl-border) !important; }
html:root body .sl-lock-panel { background: var(--sl-surface) !important; border-color: var(--sl-border) !important; color: var(--sl-text-2) !important; }
html:root body .sl-lock-panel :is(h3, h4, b, strong) { color: #FFFFFF !important; }
html:root body .sl-lock-lbl { color: var(--sl-muted) !important; }

/* Tenis: su hoja (tennis_lineas.THEME) define sus propias variables en :root; aquí ganan por especificidad */
html:root { --surf: rgba(30, 25, 74, .62); --surf2: rgba(255, 255, 255, .05); --bd: rgba(167, 139, 250, .22); --tx: #E4E1FA; }
html:root body [data-testid="stMain"] div[data-testid="stRadio"] [role="radiogroup"] { background: rgba(255, 255, 255, .05) !important; box-shadow: none !important; }
html:root body [data-testid="stMain"] div[data-testid="stNumberInput"] :is(div[data-baseweb="input"], input) { background: rgba(255, 255, 255, .06) !important; color: #FFFFFF !important; }
html:root body ul[role="listbox"] li:hover { background: rgba(255, 255, 255, .08) !important; }
html:root body div[data-testid="stFileUploaderDropzone"] { background: rgba(255, 255, 255, .04) !important; }

/* ═════════ 11. Diálogo «Pronóstico ScoreLine» ═════════ */
html:root body .pp-head { background: linear-gradient(135deg, rgba(99, 102, 241, .22), rgba(255, 255, 255, .03) 60%) !important; border-color: var(--sl-border-strong) !important; }
html:root body :is(.pp-eq span, .pp-mid strong, .pp-op strong, .pp-op small b, .pp-chip b, .pp-mk b) { color: #FFFFFF !important; }
html:root body .pp-eq b { background: var(--sl-accent-soft) !important; color: #C7D2FE !important; }
html:root body .pp-mid small { color: var(--sl-faint) !important; }
html:root body .pp-live { color: #FCA5A5 !important; background: var(--sl-live-soft) !important; }
html:root body .pp-fin { color: var(--sl-muted) !important; background: rgba(255, 255, 255, .08) !important; }
html:root body .pp-pre { color: #C7D2FE !important; background: var(--sl-accent-soft) !important; }
html:root body .pp-ver.is-ok { background: var(--sl-win-soft) !important; color: #BBF7D0 !important; border-color: rgba(74, 222, 128, .32) !important; }
html:root body .pp-ver.is-contra { background: rgba(251, 191, 36, .12) !important; color: #FDE68A !important; border-color: rgba(251, 191, 36, .35) !important; }
html:root body .pp-ver.is-no { background: var(--sl-loss-soft) !important; color: #FECACA !important; border-color: rgba(248, 113, 113, .35) !important; }
html:root body .pp-op { background: rgba(255, 255, 255, .04) !important; border-color: var(--sl-border) !important; }
html:root body .pp-op.is-voto { border-color: #818CF8 !important; box-shadow: 0 0 0 3px rgba(129, 140, 248, .22), 0 14px 28px -16px rgba(99, 102, 241, .9) !important; }
html:root body .pp-op.is-fav strong { color: #A5B4FC !important; }
html:root body .pp-op-top > span { color: var(--sl-muted) !important; }
html:root body .pp-op-top em.is-voto { background: var(--sl-accent-soft) !important; color: #C7D2FE !important; }
html:root body .pp-op-top em.is-fav { background: rgba(251, 191, 36, .16) !important; color: #FCD34D !important; }
html:root body .pp-op-bar { background: rgba(255, 255, 255, .1) !important; }
html:root body :is(.pp-op small, .pp-mk span, .pp-fuente, .pp-sec h5) { color: var(--sl-muted) !important; }
html:root body .pp-fuente b { color: var(--sl-text-2) !important; }
html:root body .pp-pie { color: var(--sl-faint) !important; }
html:root body .pp-sec { background: rgba(255, 255, 255, .04) !important; border-color: var(--sl-border) !important; }
html:root body .pp-chip { background: rgba(255, 255, 255, .06) !important; border-color: var(--sl-border) !important; color: var(--sl-muted) !important; }

/* Línea recomendada (centro del partido) */
html:root body .ln { background: rgba(255, 255, 255, .04) !important; border-color: var(--sl-border) !important; }
html:root body .ln-row { border-top-color: var(--sl-border) !important; }
html:root body :is(.ln-h, .ln-k, .ln-d, .ln-c) { color: var(--sl-muted) !important; }
html:root body .ln-pick b { color: #FFFFFF !important; }
html:root body .ln-p { background: var(--sl-accent-soft) !important; color: #C7D2FE !important; }
html:root body .ln-pie { color: var(--sl-faint) !important; }

/* ═════════ 11b. Centro del partido: estadísticas, alineaciones, H2H, tabla ═════════ */
html:root body :is(.cp-st-l, .cp-st-r) { background: rgba(255, 255, 255, .1) !important; }
html:root body :is(.cp-st, .cp-p, .cp-tabla tbody th, .cp-tabla tbody td) { border-color: var(--sl-border) !important; }
html:root body .cp-pos { background: rgba(255, 255, 255, .1) !important; }
/* Cancha de fútbol: de lámina blanca a cristal oscuro con líneas suaves */
html:root body .sl-al-court-box.is-futbol { background: radial-gradient(90% 60% at 50% 50%, rgba(99, 102, 241, .14), transparent 70%), rgba(255, 255, 255, .03) !important;
  border-color: var(--sl-border) !important; }
html:root body .sl-al-court-box.is-futbol svg g[stroke="#E4E4E7"] { stroke: rgba(255, 255, 255, .16); }
html:root body .sl-fp-nom { color: #FFFFFF !important; text-shadow: 0 1px 2px rgba(0, 0, 0, .6); }
html:root body .sl-fp-nom span { color: var(--sl-muted) !important; }
html:root body .sl-fp-sil circle, html:root body .sl-fp-sil path { fill: rgba(255, 255, 255, .22); }
/* Listas de titulares / suplentes */
html:root body .sl-al-wrap { color: var(--sl-text-2) !important; }
html:root body .sl-al-sec { background: var(--sl-surface) !important; border-color: var(--sl-border) !important; }
html:root body .sl-al-sec-head { border-bottom-color: var(--sl-border) !important; }
html:root body :is(.sl-al-sec-title, .sl-al-rnom, .sl-al-col.right .sl-al-rnum) { color: #FFFFFF !important; }
html:root body .sl-al-teams-hdr { color: var(--sl-muted) !important; }
html:root body .sl-al-row { background: rgba(255, 255, 255, .05) !important; }
html:root body .sl-al-rnum { color: #A5B4FC !important; }
html:root body .sl-al-rpos { color: var(--sl-muted) !important; background: rgba(255, 255, 255, .08) !important; }

/* ═════════ 12. Rachas: analizadores (fútbol, NBA, tenis) y tarjetas de rachas activas ═════════ */
/* El número grande de la racha es texto con degradado: la regla general de <strong> lo dejaba blanco */
html:root body :is(.af-num strong, .rch-num strong) { color: transparent !important; -webkit-text-fill-color: transparent !important; }
html:root body .af-r strong { color: #FB923C !important; -webkit-text-fill-color: #FB923C !important; }
html:root body .af-kick { color: #FDBA74 !important; }
html:root body :is(.af-prox span, .af-bet-t span, .af-bet-t em, .af-prox em, .af-cab, .af-r, .af-pos, .af-nota, .af-sub) { color: var(--sl-muted) !important; }
html:root body .af-pie { color: var(--sl-faint) !important; }

/* ═════════ 12b. Diálogo de Rachas ═════════ */
html:root body .rch-intro, html:root body .rch-txt { color: var(--sl-text-2) !important; }
html:root body .rch-card { background: rgba(255, 255, 255, .04) !important; border-color: var(--sl-border) !important; }
html:root body .rch-av { background: rgba(255, 255, 255, .08) !important; color: var(--sl-text-2) !important; }
html:root body .rch-av.is-escudo { background: rgba(255, 255, 255, .92) !important; }
html:root body :is(.rch-id b, .rch-tit) { color: #FFFFFF !important; }
html:root body :is(.rch-id span, .rch-tit span) { color: var(--sl-muted) !important; }
html:root body .rch-rec { background: rgba(251, 191, 36, .15) !important; color: #FCD34D !important; }
html:root body .rch-rec.is-mala { background: var(--sl-accent-soft) !important; color: #C7D2FE !important; }
html:root body .rch-b:not(.is-on) i { background: rgba(255, 255, 255, .12) !important; }
html:root body .rch-b.is-on em { color: #FDBA74 !important; }

/* ═════════ 13. Ficha de jugador y alertas ═════════ */
html:root body .sl-fj-wrap { color: var(--sl-text-2) !important; }
html:root body :is(.sl-fj-hero, .sl-fj-card) { background: var(--sl-surface) !important; border-color: var(--sl-border) !important; }
html:root body :is(.sl-fj-nom, .sl-fj-team-l, .sl-fj-eq, .sl-fj-rat.mid, .sl-fj-tr-yr, .sl-fj-tbl td:first-child) { color: #FFFFFF !important; }
html:root body :is(.sl-fj-nat, .sl-fj-meta, .sl-fj-tr-sub) { color: var(--sl-muted) !important; }
html:root body .sl-fj-pos { color: var(--sl-muted) !important; background: rgba(255, 255, 255, .07) !important; }
html:root body .sl-fj-foto { background: linear-gradient(135deg, rgba(99, 102, 241, .3), rgba(255, 255, 255, .06)) !important; border-color: var(--sl-border) !important; }
html:root body .sl-fj-tbl th { background: rgba(255, 255, 255, .05) !important; color: var(--sl-muted) !important; border-color: var(--sl-border) !important; }
html:root body .sl-fj-tbl td { color: var(--sl-text-2) !important; border-color: var(--sl-border) !important; }
html:root body .sl-fj-tbl tr.is-tot td { background: rgba(255, 255, 255, .05) !important; color: #FFFFFF !important; }
html:root body .sl-fj-pts { color: #A5B4FC !important; }
html:root body :is(.sl-fj-team, .sl-fj-tr-row) { border-color: var(--sl-border) !important; }

/* ═════════ 14. Generado: hojas claras de «Próximos» (NBA y fútbol), simulación y superficies del panel NBA ═════════ */
html:root body :is([class*="st-key-nba_prox_fila_"], [class*="st-key-ana_prox_fila_"], [class*="st-key-fut_prox_fila_"]) { background-color: #1C1848 !important; border-color: var(--sl-border) !important; }
html:root body .px-at { background: rgba(255, 255, 255, .1) !important; color: var(--sl-muted) !important; }
/* Analizador NBA (Rachas › NBA › Analizar): encabezados de las tablas de cuartos con algo más de contraste */
html:root body .cq-t .h { color: var(--sl-muted) !important; }
html:root body .cq-t .h.t, html:root body .cq-pill { color: #E0E7FF !important; }
/*__GENERADO__*/

}
</style>
"""


# --------------------------------------------------------------------------- traductor claro → oscuro
_HEX = re.compile(r"#([0-9a-fA-F]{6}|[0-9a-fA-F]{3})\b")
_TEXTO = ("color", "-webkit-text-fill-color")
_SALTAR = re.compile(r"^\s*(from|to|\d+%|@)", re.I)


def _rgb(h: str) -> tuple[float, float, float]:
    h = h.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def _hex(r: float, g: float, b: float) -> str:
    return "#%02X%02X%02X" % tuple(round(max(0.0, min(1.0, v)) * 255) for v in (r, g, b))


def _fondo(h: str) -> str | None:
    """Fondo claro → cristal (neutro) o tinte translúcido del mismo tono. Los fondos de color fuerte se dejan."""
    r, g, b = _rgb(h)
    hue, light, sat = colorsys.rgb_to_hls(r, g, b)
    if light < 0.82:
        return None
    if max(r, g, b) - min(r, g, b) < 0.05:
        return "rgba(255, 255, 255, .05)"
    r2, g2, b2 = colorsys.hls_to_rgb(hue, 0.6, max(0.55, min(1.0, sat)))
    return f"rgba({round(r2 * 255)}, {round(g2 * 255)}, {round(b2 * 255)}, .16)"


def _texto(h: str) -> str | None:
    """Texto oscuro → claro del mismo tono (grises a blanco/lavanda; colores a su versión clara). El claro se deja."""
    r, g, b = _rgb(h)
    if 0.2126 * r + 0.7152 * g + 0.0722 * b > 0.7:
        return None
    hue, light, sat = colorsys.rgb_to_hls(r, g, b)
    if max(r, g, b) - min(r, g, b) < 0.12:
        return _hex(*colorsys.hls_to_rgb(0.69, max(0.8, min(0.96, 0.93 - 0.35 * light)), min(sat, 0.35)))
    return _hex(*colorsys.hls_to_rgb(hue, max(0.77, min(0.9, 1 - 0.5 * light)), min(0.9, sat)))


def _borde(h: str) -> str | None:
    r, g, b = _rgb(h)
    hue, light, sat = colorsys.rgb_to_hls(r, g, b)
    if light < 0.75:
        return None
    if max(r, g, b) - min(r, g, b) < 0.06:
        return "rgba(167, 139, 250, .2)"
    r2, g2, b2 = colorsys.hls_to_rgb(hue, 0.65, max(0.55, sat))
    return f"rgba({round(r2 * 255)}, {round(g2 * 255)}, {round(b2 * 255)}, .35)"


def oscurecer(css: str) -> str:
    """Reglas oscuras para una hoja clara: solo las declaraciones de color que cambian, con !important y el prefijo
    «html:root body» para ganar en especificidad. Las reglas de @keyframes se ignoran; las de @media quedan sin la
    condición (son de color, así que da igual el ancho)."""
    salida = []
    for sel, cuerpo in re.findall(r"([^{}]+)\{([^{}]*)\}", css):
        sel = " ".join(sel.split())
        if not sel or _SALTAR.match(sel) or "<style" in sel:
            continue
        decls = []
        for prop, val in re.findall(r"([\w-]+)\s*:\s*([^;]+)", cuerpo):
            prop = prop.lower()
            val = val.replace("!important", "").strip()
            if prop in _TEXTO:
                f = _texto
            elif prop.startswith("background"):
                f = _fondo
            elif prop.startswith("border") or prop == "outline-color":
                f = _borde
            else:
                continue
            cambio = [False]

            def sub(m, f=f, cambio=cambio):
                nuevo = f(m.group(0))
                if nuevo is None:
                    return m.group(0)
                cambio[0] = True
                return nuevo
            nuevo_val = _HEX.sub(sub, val)
            if re.search(r"\bwhite\b", nuevo_val) and prop.startswith("background"):
                nuevo_val, cambio[0] = re.sub(r"\bwhite\b", "rgba(255, 255, 255, .05)", nuevo_val), True
            if cambio[0]:
                decls.append(f"{prop}: {nuevo_val} !important")
        if decls:
            partes = [x.strip() for x in sel.split(",") if x.strip()]
            sel2 = ", ".join(x if x.startswith(("html", ":root")) else f"html:root body {x}" for x in partes)
            salida.append(f"{sel2} {{ {'; '.join(decls)}; }}")
    return "\n".join(salida)


def _generado() -> str:
    """Hojas claras de otros módulos que se traducen automáticamente (si un módulo falla, se omite)."""
    fuentes = []
    for modulo, nombres in (("nba_hoy", ("_CSS_PROX", "_CSS_VIVO")), ("nba_sim_jugadores", ("CSS",)),
                            ("nba_analisis", ("_CSS_PROX", "_CSS_VIVO")), ("nba_analisis_sim", ("CSS",)),   # Rachas › NBA › Analizar
                            ("football_proximos", ("_CSS",)), ("nba_panel", ("_CSS_SUPERFICIES",))):
        try:
            mod = importlib.import_module(modulo)
            fuentes += [str(getattr(mod, n, "") or "") for n in nombres]
        except Exception:  # noqa: BLE001
            continue
    return oscurecer("\n".join(fuentes))


_CSS = _CSS.replace("/*__GENERADO__*/", _generado())


def aplicar() -> None:
    """Inyecta el modo oscuro (solo actúa si el dispositivo está en oscuro). Va después de movimiento.aplicar()."""
    st.markdown(_CSS, unsafe_allow_html=True)
