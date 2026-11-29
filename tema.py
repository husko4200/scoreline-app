"""Tema visual ScoreLine: claro, sobrio y consistente. Es la capa de estilo FINAL.

Se inyecta en app.py después de diseno / estilos / efectos / pulido y antes de movimiento:
    tema.aplicar()

Principios
  1. Un solo color de acento (índigo) para acciones y estados activos. Nada de degradados decorativos.
  2. Superficies blancas sobre un fondo gris muy claro, bordes de 1 px y sombras casi imperceptibles.
  3. Tipografía Inter con cifras tabulares; jerarquía por peso y tamaño, no por color.
  4. Colores semánticos solo donde aportan significado: rojo = en vivo / derrota, verde = victoria.
  5. Movimiento mínimo: transiciones de 150 ms en hover y foco; sin animaciones infinitas.

Las capas anteriores (pulido.py sobre todo) tienen muchas reglas con !important; por eso aquí los
selectores van precedidos de `html body` para ganar en especificidad sin tener que reescribirlas.
"""
import streamlit as st

_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

:root, .stApp {
  --sl-bg: #F7F7F8;
  --sl-surface: #FFFFFF;
  --sl-surface-2: #FAFAFA;
  --sl-hover: #F4F4F5;
  --sl-border: #E4E4E7;
  --sl-border-strong: #D4D4D8;
  --sl-text: #18181B;
  --sl-text-2: #3F3F46;
  --sl-muted: #71717A;
  --sl-faint: #A1A1AA;
  --sl-accent: #4F46E5;
  --sl-accent-hover: #4338CA;
  --sl-accent-soft: #EEF2FF;
  --sl-accent-line: #C7D2FE;
  --sl-live: #DC2626;
  --sl-live-soft: #FEF2F2;
  --sl-win: #15803D;
  --sl-win-soft: #F0FDF4;
  --sl-loss: #B91C1C;
  --sl-loss-soft: #FEF2F2;
  --sl-warn: #B45309;
  --sl-warn-soft: #FFFBEB;
  --sl-r: 10px;
  --sl-r-sm: 8px;
  --sl-shadow: 0 1px 2px rgba(9, 9, 11, .04);
  --sl-shadow-md: 0 4px 16px -4px rgba(9, 9, 11, .08), 0 1px 2px rgba(9, 9, 11, .04);
  --sl-font: 'Inter', ui-sans-serif, system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif;

  /* Las capas anteriores leen estas variables: se alinean con el tema claro */
  --pl-bg: var(--sl-bg); --pl-bg-2: var(--sl-bg); --pl-fondo: var(--sl-bg); --pl-fondo2: var(--sl-bg);
  --pl-sidebar: var(--sl-surface); --pl-surface: var(--sl-surface); --pl-surface-2: var(--sl-surface-2); --pl-card: var(--sl-surface);
  --pl-ink: var(--sl-text); --pl-texto: var(--sl-text-2); --pl-suave: var(--sl-muted);
  --pl-linea: var(--sl-border); --pl-borde: var(--sl-border); --pl-pista: var(--sl-hover);
  --pl-acc: var(--sl-accent); --pl-acc-osc: var(--sl-accent-hover); --pl-acc-sua: var(--sl-accent-soft);
  --pl-sombra: var(--sl-shadow); --pl-sombra-sm: var(--sl-shadow);
  --pl-font: var(--sl-font); --pl-font-cond: var(--sl-font);
  --pl-sport: var(--sl-accent); --pl-vivo: var(--sl-live);
  --indigo: var(--sl-accent); --violeta: var(--sl-accent-hover);
  --primary-color: var(--sl-accent);
}

/* ═════════ Base ═════════ */
html body, html body .stApp {
  background: var(--sl-bg) !important;
  background-image: none !important;
  font-family: var(--sl-font) !important;
  color: var(--sl-text-2);
  -webkit-font-smoothing: antialiased;
  font-feature-settings: "cv11", "ss01";
}
html body .stApp::before, html body .stApp::after { display: none !important; }
html body .stApp :is(p, li, span, label, input, textarea, button, td, th, div) { font-family: var(--sl-font); }
html body [data-testid="stIconMaterial"], html body .material-symbols-rounded, html body [class*="material-icons"] {
  font-family: 'Material Symbols Rounded', 'Material Icons' !important;
}
html body .stApp :is(code, pre, kbd) { font-family: ui-monospace, 'SF Mono', Menlo, Consolas, monospace; }
html body [data-testid="stMain"] { background: transparent !important; }
html body [data-testid="stMain"] :is(h1, h2, h3, h4) {
  font-family: var(--sl-font) !important;
  color: var(--sl-text) !important;
  -webkit-text-fill-color: var(--sl-text) !important;
  letter-spacing: -.015em !important;
}
html body [data-testid="stMain"] h1 { font-size: 1.6rem !important; font-weight: 650 !important; }
html body [data-testid="stMain"] h2 { font-size: 1.25rem !important; font-weight: 600 !important; }
html body [data-testid="stMain"] h3 { font-size: 1.05rem !important; font-weight: 600 !important; }
html body [data-testid="stCaptionContainer"], html body .stCaption { color: var(--sl-muted) !important; }
html body ::selection { background: var(--sl-accent-soft); color: var(--sl-text); }
html body :focus-visible { outline: 2px solid var(--sl-accent) !important; outline-offset: 2px !important; }
html body .stApp :is([class*="tabular"], .ticker-score, [data-testid="stMetricValue"]) { font-variant-numeric: tabular-nums; }
html body ::-webkit-scrollbar { width: 10px; height: 10px; }
html body ::-webkit-scrollbar-thumb { background: #D4D4D8 !important; border-radius: 999px; border: 3px solid transparent; background-clip: content-box !important; }
html body ::-webkit-scrollbar-track { background: transparent; }

/* Sin animaciones infinitas de decoración */
html body .stApp :is(.punto-vivo, .sl-sp-live-dot, .ticker-live-dot, .sl-brand-gleam, .pl-punto)::after { animation: none !important; }
html body .sl-brand-gleam { display: none !important; }
html body .sl-watermark, html body [class*="watermark"] { display: none !important; }
html body :is([data-testid="stMainBlockContainer"], [data-testid="stAppViewBlockContainer"], .block-container)::before { content: none !important; display: none !important; }

/* Anuncios */
html body .ad-sidebar, html body .ad-banner {
  background: var(--sl-surface) !important; border: 1px dashed var(--sl-border-strong) !important; border-radius: var(--sl-r) !important;
  box-shadow: none !important; background-image: none !important;
}
html body .ad-sidebar::before, html body .ad-sidebar::after, html body .ad-banner::before, html body .ad-banner::after { display: none !important; }
html body :is(.ad-sidebar, .ad-banner) .ad-tag { background: var(--sl-hover) !important; color: var(--sl-muted) !important; border: 0 !important;
  font-size: .62rem !important; font-weight: 600 !important; letter-spacing: .06em !important; }
html body :is(.ad-sidebar, .ad-banner) .ad-title { color: var(--sl-text) !important; font-weight: 600 !important; }
html body :is(.ad-sidebar, .ad-banner) .ad-text, html body :is(.ad-sidebar, .ad-banner) .ad-pro-note { color: var(--sl-muted) !important; }
html body :is(.ad-sidebar, .ad-banner) .ad-cta {
  background: var(--sl-surface) !important; color: var(--sl-text-2) !important; border: 1px solid var(--sl-border) !important;
  box-shadow: none !important; background-image: none !important; font-weight: 500 !important;
}

/* ═════════ Franja superior (partidos de hoy) ═════════ */
html body .top-ticker-bar {
  background: var(--sl-surface) !important; background-image: none !important;
  border: 1px solid var(--sl-border) !important; border-radius: var(--sl-r) !important; box-shadow: var(--sl-shadow) !important;
}
html body .top-ticker-bar::before, html body .top-ticker-bar::after { display: none !important; }
html body .ticker-badge-live {
  background: var(--sl-live-soft) !important; color: var(--sl-live) !important; border: 0 !important; box-shadow: none !important;
  font-size: .66rem !important; font-weight: 600 !important; letter-spacing: .05em !important; border-radius: 6px !important;
}
html body .ticker-badge-live.is-off { background: var(--sl-hover) !important; color: var(--sl-muted) !important; }
html body .ticker-live-dot { background: currentColor !important; box-shadow: none !important; animation: none !important; }
html body .ticker-chip {
  background: transparent !important; border: 0 !important; border-right: 1px solid var(--sl-border) !important; border-radius: 0 !important;
  box-shadow: none !important; color: var(--sl-text-2) !important; text-decoration: none !important;
}
html body .ticker-chip:hover { background: var(--sl-hover) !important; }
html body .ticker-chip .ticker-teams { color: var(--sl-text) !important; font-weight: 600 !important; }
html body .ticker-chip .ticker-score { background: none !important; color: var(--sl-text) !important; border: 0 !important; font-weight: 600 !important; }
html body .ticker-chip .ticker-time { color: var(--sl-muted) !important; }
html body .ticker-chip.is-live .ticker-time { color: var(--sl-live) !important; font-weight: 600 !important; }
html body .ticker-chip .ticker-sport { color: var(--sl-faint) !important; }
html body .ticker-summary { background: var(--sl-hover) !important; color: var(--sl-muted) !important; border: 0 !important; box-shadow: none !important; font-weight: 500 !important; }
html body .ticker-viewport { -webkit-mask-image: linear-gradient(90deg, transparent, #000 24px, #000 calc(100% - 24px), transparent) !important;
  mask-image: linear-gradient(90deg, transparent, #000 24px, #000 calc(100% - 24px), transparent) !important; }

/* ═════════ Botones ═════════ */
html body [data-testid="stMain"] .stButton > button,
html body [data-testid="stMain"] .stDownloadButton > button,
html body [data-testid="stMain"] [data-testid="stPopover"] > div > button,
html body [data-testid="stMain"] [data-testid="stPopoverButton"],
html body [data-testid="stMain"] [data-testid="stBaseButton-secondary"] {
  background: var(--sl-surface) !important; background-image: none !important;
  color: var(--sl-text-2) !important; -webkit-text-fill-color: var(--sl-text-2) !important;
  border: 1px solid var(--sl-border) !important; border-radius: var(--sl-r-sm) !important;
  box-shadow: var(--sl-shadow) !important; font-weight: 500 !important; transform: none !important;
}
html body [data-testid="stMain"] .stButton > button :is(p, span),
html body [data-testid="stMain"] [data-testid="stBaseButton-secondary"] :is(p, span) { color: inherit !important; -webkit-text-fill-color: inherit !important; }
html body [data-testid="stMain"] .stButton > button:hover,
html body [data-testid="stMain"] .stDownloadButton > button:hover,
html body [data-testid="stMain"] [data-testid="stBaseButton-secondary"]:hover {
  background: var(--sl-hover) !important; border-color: var(--sl-border-strong) !important; color: var(--sl-text) !important;
  -webkit-text-fill-color: var(--sl-text) !important; box-shadow: var(--sl-shadow) !important;
}
html body .stApp button[kind="primary"], html body .stApp [data-testid="stBaseButton-primary"] {
  background: var(--sl-accent) !important; background-image: none !important;
  color: #FFFFFF !important; -webkit-text-fill-color: #FFFFFF !important;
  border: 1px solid var(--sl-accent) !important; box-shadow: 0 1px 2px rgba(79, 70, 229, .25) !important; font-weight: 600 !important;
}
html body .stApp button[kind="primary"] :is(p, span), html body .stApp [data-testid="stBaseButton-primary"] :is(p, span) {
  color: #FFFFFF !important; -webkit-text-fill-color: #FFFFFF !important;
}
html body .stApp button[kind="primary"]:hover, html body .stApp [data-testid="stBaseButton-primary"]:hover {
  background: var(--sl-accent-hover) !important; border-color: var(--sl-accent-hover) !important; box-shadow: 0 1px 2px rgba(79, 70, 229, .25) !important;
}
html body .stApp button:disabled { opacity: .5 !important; }

/* ═════════ Pestañas, segmentos y radios ═════════ */
html body [data-testid="stMain"] [data-baseweb="tab-list"] {
  gap: 4px !important; background: transparent !important; border: 0 !important; border-bottom: 1px solid var(--sl-border) !important;
  box-shadow: none !important; padding: 0 !important; border-radius: 0 !important;
}
html body [data-testid="stMain"] button[data-baseweb="tab"] {
  background: transparent !important; color: var(--sl-muted) !important; border: 0 !important; border-radius: 0 !important;
  box-shadow: none !important; font-weight: 500 !important; padding: .55rem .8rem !important; margin-bottom: -1px !important;
  border-bottom: 2px solid transparent !important;
}
html body [data-testid="stMain"] button[data-baseweb="tab"] :is(p, span) { color: inherit !important; -webkit-text-fill-color: inherit !important; }
html body [data-testid="stMain"] button[data-baseweb="tab"]:hover { color: var(--sl-text) !important; background: transparent !important; }
html body [data-testid="stMain"] button[data-baseweb="tab"][aria-selected="true"] {
  color: var(--sl-text) !important; border-bottom-color: var(--sl-accent) !important; font-weight: 600 !important; background: transparent !important;
}
html body [data-testid="stMain"] button[data-baseweb="tab"]::after,
html body [data-testid="stMain"] [data-baseweb="tab-highlight"],
html body [data-testid="stMain"] [data-baseweb="tab-border"] { display: none !important; }

/* Radio horizontal y st.segmented_control / pills como control segmentado */
html body [data-testid="stMain"] [role="radiogroup"]:has(> label[data-baseweb="radio"]) {
  gap: 2px !important; background: var(--sl-hover) !important; border: 1px solid var(--sl-border) !important;
  border-radius: var(--sl-r-sm) !important; padding: 3px !important; box-shadow: none !important; width: fit-content; max-width: 100%;
}
html body [data-testid="stMain"] [role="radiogroup"] > label[data-baseweb="radio"] {
  background: transparent !important; border: 0 !important; border-radius: 6px !important; box-shadow: none !important;
  padding: .3rem .8rem !important; margin: 0 !important; min-height: 0 !important; animation: none !important;
}
html body [data-testid="stMain"] [role="radiogroup"] > label[data-baseweb="radio"] :is(p, span, div) { color: var(--sl-muted) !important; -webkit-text-fill-color: var(--sl-muted) !important; font-weight: 500 !important; }
html body [data-testid="stMain"] [role="radiogroup"] > label[data-baseweb="radio"]:hover :is(p, span, div) { color: var(--sl-text) !important; -webkit-text-fill-color: var(--sl-text) !important; }
html body [data-testid="stMain"] [role="radiogroup"] > label[data-baseweb="radio"]:has(input:checked) {
  background: var(--sl-surface) !important; box-shadow: 0 1px 2px rgba(9, 9, 11, .08), 0 0 0 1px var(--sl-border) !important;
}
html body [data-testid="stMain"] [role="radiogroup"] > label[data-baseweb="radio"]:has(input:checked) :is(p, span, div) {
  color: var(--sl-text) !important; -webkit-text-fill-color: var(--sl-text) !important; font-weight: 600 !important;
}
html body [data-testid="stButtonGroup"] button {
  background: var(--sl-surface) !important; color: var(--sl-text-2) !important; border: 1px solid var(--sl-border) !important; box-shadow: none !important; background-image: none !important;
}
html body [data-testid="stButtonGroup"] button :is(p, span) { color: inherit !important; -webkit-text-fill-color: inherit !important; }
html body [data-testid="stButtonGroup"] button[kind*="Active"], html body [data-testid="stButtonGroup"] button[aria-checked="true"], html body [data-testid="stButtonGroup"] button[aria-pressed="true"] {
  background: var(--sl-accent-soft) !important; color: var(--sl-accent) !important; border-color: var(--sl-accent-line) !important;
}

/* ═════════ Entradas ═════════ */
html body .stApp [data-baseweb="input"], html body .stApp [data-baseweb="base-input"],
html body .stApp [data-baseweb="select"] > div, html body .stApp [data-baseweb="textarea"] {
  background: var(--sl-surface) !important; border-color: var(--sl-border) !important; border-radius: var(--sl-r-sm) !important; box-shadow: none !important;
}
html body .stApp [data-baseweb="input"] input, html body .stApp [data-baseweb="textarea"] textarea { color: var(--sl-text) !important; -webkit-text-fill-color: var(--sl-text) !important; }
html body .stApp :is([data-baseweb="input"], [data-baseweb="select"] > div, [data-baseweb="textarea"]):focus-within {
  border-color: var(--sl-accent) !important; box-shadow: 0 0 0 3px rgba(79, 70, 229, .12) !important;
}
html body .stApp input::placeholder, html body .stApp textarea::placeholder { color: var(--sl-faint) !important; -webkit-text-fill-color: var(--sl-faint) !important; }
html body .stApp [data-baseweb="slider"], html body .stApp [data-baseweb="checkbox"] { filter: none !important; }
html body [data-testid="stWidgetLabel"] :is(p, label) { color: var(--sl-text-2) !important; font-weight: 500 !important; font-size: .85rem !important; }

/* ═════════ Superficies ═════════ */
html body [data-testid="stMain"] [data-testid="stVerticalBlockBorderWrapper"]:has(> div > [data-testid="stVerticalBlock"]) ,
html body [data-testid="stMain"] [data-testid="stExpander"] {
  border-color: var(--sl-border) !important; border-radius: var(--sl-r) !important;
}
html body [data-testid="stMain"] [data-testid="stExpander"] { background: var(--sl-surface) !important; box-shadow: none !important; }
html body [data-testid="stMain"] [data-testid="stExpander"] summary { background: transparent !important; color: var(--sl-text-2) !important; }
html body [data-testid="stMain"] [data-testid="stExpander"] summary:hover { background: var(--sl-hover) !important; }
html body [data-testid="stMetric"] {
  background: var(--sl-surface) !important; background-image: none !important; border: 1px solid var(--sl-border) !important;
  border-radius: var(--sl-r) !important; box-shadow: var(--sl-shadow) !important; padding: 14px 16px !important;
}
html body [data-testid="stMetric"]::before, html body [data-testid="stMetric"]::after { display: none !important; }
html body [data-testid="stMetricLabel"] :is(p, div) { color: var(--sl-muted) !important; font-size: .78rem !important; font-weight: 500 !important; }
html body [data-testid="stMetricValue"] { color: var(--sl-text) !important; font-weight: 600 !important; animation: none !important; }
html body .stApp [data-testid="stAlert"] { border-radius: var(--sl-r) !important; box-shadow: none !important; }
html body .stApp [data-testid="stAlert"] > div { border-radius: var(--sl-r) !important; }
html body [data-testid="stMain"] hr { border-color: var(--sl-border) !important; background: var(--sl-border) !important; opacity: 1 !important; }

/* Tarjetas genéricas de las vistas (inicio, tarjetas de partido, paneles) */
html body .stApp :is(.tarjeta, .hoy-card, .sl-card, .sl-panel, .sl-hero, .pl-card, .fav-card, .pt-card, .ex-card, .rc-card) {
  background: var(--sl-surface) !important; background-image: none !important;
  border: 1px solid var(--sl-border) !important; border-radius: var(--sl-r) !important;
  box-shadow: var(--sl-shadow) !important; transform: none !important;
}
html body .stApp :is(.tarjeta, .hoy-card, .sl-card, .sl-panel, .pl-card, .fav-card, .pt-card, .ex-card, .rc-card):hover {
  border-color: var(--sl-border-strong) !important; box-shadow: var(--sl-shadow-md) !important;
}
html body .stApp :is(.tarjeta, .hoy-card)::before, html body .stApp :is(.tarjeta, .hoy-card)::after { display: none !important; }

/* Insignias */
html body .badge-vivo {
  background: var(--sl-live-soft) !important; color: var(--sl-live) !important; border: 0 !important; box-shadow: none !important;
  font-weight: 600 !important; letter-spacing: .04em !important; animation: none !important;
}
html body .punto-vivo { background: currentColor !important; box-shadow: none !important; animation: none !important; }

/* ═════════ Diálogos ═════════ */
html body [role="dialog"] { border-radius: 14px !important; border: 1px solid var(--sl-border) !important; box-shadow: 0 24px 48px -12px rgba(9, 9, 11, .18) !important; }

/* ═════════ Panel flotante y avisos (movimiento.py) ═════════ */
html body .pl-dock { background: rgba(255, 255, 255, .94) !important; border: 1px solid var(--sl-border) !important; box-shadow: var(--sl-shadow-md) !important; animation: none !important; }
html body .pl-dock button:hover { background: var(--sl-hover) !important; color: var(--sl-text) !important; transform: none !important; }
html body .sl-ai-dock-badge { border-color: #FFFFFF !important; box-shadow: none !important; }
html body .pl-toast, html body .pl-toast.pl-rica {
  background: var(--sl-surface) !important; color: var(--sl-text-2) !important; border: 1px solid var(--sl-border) !important;
  box-shadow: 0 12px 32px -8px rgba(9, 9, 11, .16), 0 2px 4px rgba(9, 9, 11, .04) !important; backdrop-filter: none !important;
}
html body .pl-rica::before { background: rgb(var(--acr)) !important; }
html body .pl-rica::after { display: none !important; }
html body .pl-toast :is(.pl-h, .pl-jn, .pl-tp, .pl-a, b) { color: var(--sl-text) !important; }
html body .pl-toast :is(.pl-tk, .pl-tk em, .pl-sub, .pl-js, .pl-tx, .pl-de, .pl-tp i) { color: var(--sl-muted) !important; }
html body .pl-toast :is(.pl-mk, .pl-eq, .pl-ch, .pl-at) { background: var(--sl-hover) !important; color: var(--sl-text-2) !important; border-color: var(--sl-border) !important; }
html body .pl-toast .pl-ti { background: var(--sl-hover) !important; box-shadow: none !important; }
html body .pl-toast .pl-duelo, html body .pl-toast .pl-mv { background: var(--sl-surface-2) !important; border-color: var(--sl-border) !important; }
html body .pl-toast .pl-crest-ring { background: var(--sl-surface) !important; border-color: var(--sl-border) !important; box-shadow: none !important; }
html body .pl-toast .pl-eqb b { color: var(--sl-text-2) !important; }
html body .pl-x { background: var(--sl-surface) !important; color: var(--sl-muted) !important; border-color: var(--sl-border) !important; box-shadow: none !important; }
html body .pl-x:hover { background: var(--sl-hover) !important; color: var(--sl-text) !important; }
html body .pl-todo { background: var(--sl-surface) !important; color: var(--sl-text-2) !important; border-color: var(--sl-border) !important; box-shadow: var(--sl-shadow-md) !important; }

/* ═════════ Menú lateral oscuro («medianoche de cancha») ═════════
   Base índigo profundo de la marca, un único indicador lavanda para la sección activa
   y el estado del día como mini marcador. Sin degradados ni mayúsculas decorativas. */
html body [data-testid="stSidebar"] {
  --sb-bg: #141033; --sb-surface: #1C1745; --sb-hover: rgba(255, 255, 255, .05); --sb-line: rgba(255, 255, 255, .07);
  --sb-text: #EDEBFA; --sb-muted: #9C97C2; --sb-faint: #6E6A96; --sb-accent: #A99BFF; --sb-live: #FF6B6B;
  border-right: 1px solid var(--sb-line) !important;
}
html body [data-testid="stSidebar"], html body [data-testid="stSidebar"] > div:first-child, html body [data-testid="stSidebarContent"] {
  background: var(--sb-bg) !important; background-image: none !important;
}
html body [data-testid="stSidebarContent"] { scrollbar-color: rgba(255, 255, 255, .14) transparent !important; }
html body [data-testid="stSidebar"] [data-testid="stSidebarUserContent"] { padding: 18px 14px 20px !important; }
html body [data-testid="stSidebar"] [data-testid="stVerticalBlock"] { gap: 2px !important; }
html body [data-testid="stSidebar"] :is(p, span, label, div, small, strong, b) { color: var(--sb-text); }
html body [data-testid="stSidebar"] [data-testid="stSidebarHeader"] button,
html body [data-testid="stSidebar"] [data-testid="stSidebarCollapseButton"] button,
html body [data-testid="stSidebar"] [data-testid="stSidebarHeader"] [data-testid="stIconMaterial"] { color: var(--sb-muted) !important; -webkit-text-fill-color: var(--sb-muted) !important; }

/* Marca: el logo original, sin brillo animado */
html body .sl-brand-wrap { padding: 2px 8px 18px !important; margin: 0 0 6px !important; border: 0 !important; border-bottom: 1px solid var(--sb-line) !important; background: none !important; }
html body .sl-brand-card { background: none !important; border: 0 !important; box-shadow: none !important; padding: 0 !important; }
html body .sl-brand-logo-wrap { position: relative; display: block; }
html body .sl-brand-img { display: block; width: 100%; max-width: 172px; height: auto; filter: none !important; }
html body .sl-brand-sub { margin: 8px 0 0 !important; padding: 0 !important; font-size: .74rem !important; font-weight: 400 !important;
  letter-spacing: 0 !important; text-transform: none !important; color: var(--sb-muted) !important; }
html body .sl-brand-sub span { color: var(--sb-muted) !important; }

/* Grupos de navegación */
html body .sl-nav-label { font-size: .72rem !important; font-weight: 500 !important; letter-spacing: 0 !important; text-transform: none !important;
  color: var(--sb-faint) !important; margin: 14px 10px 4px !important; padding: 0 !important; }

/* Botones del menú */
html body [data-testid="stSidebar"] .stButton > button,
html body [data-testid="stSidebar"] [class*="st-key-_nav_btn_"] .stButton > button[kind="secondary"] {
  position: relative; background: transparent !important; background-image: none !important;
  color: var(--sb-muted) !important; -webkit-text-fill-color: var(--sb-muted) !important;
  border: 0 !important; border-left: 0 !important; border-radius: 8px !important; box-shadow: none !important;
  font-weight: 500 !important; font-size: .875rem !important; min-height: 36px !important; padding: .4rem .7rem !important;
  justify-content: flex-start !important; transition: background-color .15s ease, color .15s ease !important;
}
html body [data-testid="stSidebar"] .stButton > button :is(p, span, div) { color: inherit !important; -webkit-text-fill-color: inherit !important; }
html body [data-testid="stSidebar"] .stButton > button:hover { background: var(--sb-hover) !important; color: var(--sb-text) !important; -webkit-text-fill-color: var(--sb-text) !important; }
html body [data-testid="stSidebar"] .stButton > button svg.sl-icon { color: var(--sb-faint) !important; transition: color .15s ease; }
html body [data-testid="stSidebar"] .stButton > button:hover svg.sl-icon { color: var(--sb-muted) !important; }
html body [data-testid="stSidebar"] [class*="st-key-_nav_btn_"] .stButton > button[kind="primary"],
html body [data-testid="stSidebar"] [class*="st-key-_nav_btn_"] button[kind="primary"] {
  background: rgba(169, 155, 255, .12) !important; background-image: none !important;
  color: #FFFFFF !important; -webkit-text-fill-color: #FFFFFF !important;
  border: 0 !important; border-left: 0 !important; box-shadow: inset 2px 0 0 var(--sb-accent) !important; font-weight: 600 !important;
}
html body [data-testid="stSidebar"] [class*="st-key-_nav_btn_"] button[kind="primary"] :is(p, span) { color: #FFFFFF !important; -webkit-text-fill-color: #FFFFFF !important; }
html body [data-testid="stSidebar"] [class*="st-key-_nav_btn_"] button[kind="primary"] svg.sl-icon { color: var(--sb-accent) !important; }
html body [data-testid="stSidebar"] [class*="st-key-_nav_btn_"] button[kind="primary"]:hover { background: rgba(169, 155, 255, .16) !important; }
html body [data-testid="stSidebar"] .stButton > button:focus-visible { outline: 2px solid var(--sb-accent) !important; outline-offset: 1px !important; }
html body [data-testid="stSidebar"] .stButton > button::before, html body [data-testid="stSidebar"] .stButton > button::after { content: none !important; display: none !important; }
html body [data-testid="stSidebar"] .stButton > button:focus:not(:focus-visible) { outline: none !important; box-shadow: none !important; }
html body [data-testid="stSidebar"] [class*="st-key-_nav_btn_"] button[kind="primary"]:focus:not(:focus-visible) { box-shadow: inset 2px 0 0 var(--sb-accent) !important; }

/* Hoy: mini marcador con la proporción real de partidos */
html body .sl-today { margin: 16px 0 8px; padding: 14px 10px 12px; border-top: 1px solid var(--sb-line); }
html body .sl-today-head { display: flex; align-items: baseline; justify-content: space-between; gap: 8px; }
html body .sl-today-total { font-size: 1.5rem; font-weight: 600; line-height: 1; letter-spacing: -.02em; color: var(--sb-text) !important; font-variant-numeric: tabular-nums; }
html body .sl-today-total small { margin-left: 6px; font-size: .78rem; font-weight: 400; letter-spacing: 0; color: var(--sb-muted) !important; }
html body .sl-today-live { display: inline-flex; align-items: center; gap: 6px; font-size: .75rem; font-weight: 600; color: var(--sb-live) !important; }
html body .sl-today-live i { width: 6px; height: 6px; border-radius: 50%; background: var(--sb-live); box-shadow: 0 0 0 3px rgba(255, 107, 107, .18); }
html body .sl-today-strip { display: flex; gap: 2px; height: 4px; margin: 12px 0 10px; border-radius: 999px; overflow: hidden; background: rgba(255, 255, 255, .06); }
html body .sl-today-strip i { display: block; height: 100%; }
html body .sl-today-strip .is-in { background: var(--sb-live); }
html body .sl-today-strip .is-pre { background: var(--sb-accent); }
html body .sl-today-strip .is-post { background: #4A4675; }
html body .sl-today-legend { display: grid; grid-template-columns: repeat(3, 1fr); gap: 6px; }
html body .sl-today-legend span { display: flex; flex-direction: column; gap: 2px; font-size: .7rem; color: var(--sb-muted) !important; white-space: nowrap; }
html body .sl-today-legend span b { display: inline-flex; align-items: center; gap: 6px; font-size: .95rem; font-weight: 600; color: var(--sb-text) !important; font-variant-numeric: tabular-nums; }
html body .sl-today-legend span b::before { content: ""; width: 6px; height: 6px; border-radius: 2px; flex: none; }
html body .sl-today-legend .is-in b::before { background: var(--sb-live); }
html body .sl-today-legend .is-pre b::before { background: var(--sb-accent); }
html body .sl-today-legend .is-post b::before { background: #6B6699; }
html body .sl-today-strip .is-post { background: #6B6699 !important; }
html body .sl-today-empty { font-size: .8rem; color: var(--sb-muted) !important; }

/* Notificaciones (expander) */
html body [data-testid="stSidebar"] [data-testid="stExpander"] { background: transparent !important; border: 0 !important; border-radius: 8px !important; box-shadow: none !important; }
html body [data-testid="stSidebar"] [data-testid="stExpander"] details, html body [data-testid="stSidebar"] [data-testid="stExpander"] summary { background: transparent !important; border: 0 !important; }
html body [data-testid="stSidebar"] [data-testid="stExpander"] summary { padding: .45rem .7rem !important; border-radius: 8px !important; }
html body [data-testid="stSidebar"] [data-testid="stExpander"] summary:hover { background: var(--sb-hover) !important; }
html body [data-testid="stSidebar"] [data-testid="stExpander"] summary :is(p, span) { color: var(--sb-muted) !important; -webkit-text-fill-color: var(--sb-muted) !important; font-size: .875rem !important; font-weight: 500 !important; }
html body [data-testid="stSidebar"] [data-testid="stExpander"] summary :is(svg.sl-icon, [data-testid="stIconMaterial"]) { color: var(--sb-faint) !important; -webkit-text-fill-color: var(--sb-faint) !important; }
html body [data-testid="stSidebar"] [data-testid="stExpander"] [data-testid="stExpanderDetails"] :is(p, li, span, label) { color: var(--sb-muted) !important; -webkit-text-fill-color: var(--sb-muted) !important; }
html body [data-testid="stSidebar"] [data-testid="stExpander"] .stButton > button { justify-content: center !important; background: var(--sb-surface) !important; color: var(--sb-text) !important; -webkit-text-fill-color: var(--sb-text) !important; }

/* Pro: una fila sobria, sin dorados */
html body .sl-sb-pro { margin: 10px 0 0; padding: 14px 10px 2px; border-top: 1px solid var(--sb-line); }
html body .sl-sb-pro-t { display: flex; align-items: center; gap: 8px; font-size: .875rem; font-weight: 600; color: var(--sb-text) !important; }
html body .sl-sb-pro-t svg { color: var(--sb-accent); flex: none; }
html body .sl-sb-pro-d { margin-top: 4px; font-size: .76rem; line-height: 1.45; color: var(--sb-muted) !important; }
html body [data-testid="stSidebar"] .st-key-sb_btn_mejorar_pro .stButton > button,
html body [data-testid="stSidebar"] .st-key-sb_btn_mejorar_pro button[kind] {
  margin-top: 8px !important; justify-content: center !important; background: var(--sb-accent) !important; background-image: none !important;
  color: #141033 !important; -webkit-text-fill-color: #141033 !important; border: 0 !important; box-shadow: none !important; font-weight: 600 !important;
}
html body [data-testid="stSidebar"] .st-key-sb_btn_mejorar_pro .stButton > button :is(p, span, div) { color: #141033 !important; -webkit-text-fill-color: #141033 !important; justify-content: center !important; }
html body [data-testid="stSidebar"] .st-key-sb_btn_mejorar_pro .stButton > button:hover { background: #BBB0FF !important; }
html body .sl-plan-pill { background: rgba(169, 155, 255, .12) !important; color: var(--sb-text) !important; border: 1px solid rgba(169, 155, 255, .24) !important; box-shadow: none !important; }

/* Cuenta y perfil */
html body [data-testid="stSidebar"] .st-key-sb_login_btn .stButton > button {
  justify-content: center !important; border: 1px solid rgba(255, 255, 255, .12) !important; color: var(--sb-text) !important; -webkit-text-fill-color: var(--sb-text) !important;
}
html body [data-testid="stSidebar"] .st-key-sb_login_btn .stButton > button :is(p, div) { justify-content: center !important; }
html body .sl-profile-card { background: var(--sb-surface) !important; border: 1px solid var(--sb-line) !important; box-shadow: none !important; }
html body .sl-profile-name { color: var(--sb-text) !important; }
html body .sl-profile-role { color: var(--sb-muted) !important; }
html body .sl-profile-avatar { background: rgba(169, 155, 255, .18) !important; color: var(--sb-accent) !important; box-shadow: none !important; border: 0 !important; }
html body .sl-sb-sep { height: 1px !important; background: var(--sb-line) !important; margin: 10px 0 !important; border: 0 !important; }
html body .sl-sb-foot { margin-top: 14px !important; padding: 0 10px !important; background: none !important; border: 0 !important; }
html body .sl-sb-foot, html body .sl-sb-foot * { color: var(--sb-faint) !important; font-size: .7rem !important; line-height: 1.5 !important; }

/* ═════════ Inicio ═════════ */
html body .dash-panel-box, html body .potd2 {
  background: var(--sl-surface) !important; background-image: none !important; border: 1px solid var(--sl-border) !important;
  border-radius: var(--sl-r) !important; box-shadow: var(--sl-shadow) !important; color: var(--sl-text-2) !important;
}
html body .dash-panel-box::before, html body .dash-panel-box::after { display: none !important; }
html body .dp-kicker { color: var(--sl-muted) !important; font-size: .68rem !important; font-weight: 600 !important; letter-spacing: .06em !important; }
html body .dp-kicker svg { color: var(--sl-faint) !important; }
html body .dp-title { color: var(--sl-text) !important; font-weight: 600 !important; font-size: 1rem !important; letter-spacing: -.01em !important; }
html body :is(.dp-link, .dp-time-tag) { color: var(--sl-muted) !important; background: none !important; border: 0 !important; font-weight: 500 !important; }
html body .dp-match-row { background: var(--sl-surface-2) !important; border: 1px solid var(--sl-border) !important; box-shadow: none !important; }
html body .dp-score { color: var(--sl-text) !important; font-weight: 600 !important; font-variant-numeric: tabular-nums; }
html body .dp-time { color: var(--sl-muted) !important; background: none !important; border: 0 !important; }
html body .dp-tag-live { background: var(--sl-live-soft) !important; color: var(--sl-live) !important; border: 0 !important; }
html body .potd-matchup { background: var(--sl-surface-2) !important; border: 1px solid var(--sl-border) !important; box-shadow: none !important; }
html body .potd-name { color: var(--sl-text) !important; font-weight: 600 !important; }
html body .potd-vs { color: var(--sl-faint) !important; background: none !important; border: 0 !important; }
html body .potd-prob { margin-top: 12px; }
html body .sl-prob-labels { display: flex; justify-content: space-between; align-items: center; color: var(--sl-text) !important; font-size: .8rem !important; font-weight: 600 !important; font-variant-numeric: tabular-nums; }
html body .sl-prob-labels .sl-prob-title { color: var(--sl-muted) !important; font-size: .7rem !important; font-weight: 500 !important; }
html body .sl-prob-bar { display: flex; gap: 2px; height: 6px; border-radius: 999px; overflow: hidden; background: var(--sl-hover) !important; margin-top: 6px; }
html body .sl-prob-home { background: var(--sl-accent) !important; }
html body .sl-prob-away { background: var(--sl-border-strong) !important; }
html body .potd-pick-msg { color: var(--sl-muted) !important; background: none !important; border: 0 !important; font-size: .8rem !important; text-align: center; }
html body .potd2 { margin-top: 12px; padding: 14px; }
html body .potd2-head { display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px; }
html body .potd2-match { display: flex; align-items: center; justify-content: space-between; gap: 8px; padding: 8px 10px; border-radius: var(--sl-r-sm);
  background: var(--sl-surface-2); border: 1px solid var(--sl-border); }
html body .potd2-side { display: flex; align-items: center; gap: 8px; min-width: 0; font-size: .85rem; font-weight: 600; color: var(--sl-text); }
html body .potd2-side span { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
html body .potd2-side.is-away { justify-content: flex-end; }
html body .potd2-vs { font-size: .72rem; color: var(--sl-faint); }
html body .potd2-res { margin-top: 10px; display: flex; justify-content: space-between; align-items: center; font-size: .82rem; color: var(--sl-text-2); }
html body .potd2-res b { color: var(--sl-text); }
html body .potd2-pct { color: var(--sl-accent); font-weight: 600; }
html body .potd2-res.is-locked { color: var(--sl-muted); justify-content: center; }
html body .pulse-name { color: var(--sl-text-2) !important; font-weight: 500 !important; }
html body .pulse-val { color: var(--sl-text) !important; font-weight: 600 !important; font-variant-numeric: tabular-nums; }
html body .pulse-bar-track { background: var(--sl-hover) !important; height: 4px !important; border-radius: 999px !important; }
html body .pulse-bar-fill { background: var(--sl-accent) !important; background-image: none !important; box-shadow: none !important; border-radius: 999px !important; }
html body .pulse-foot { margin-top: 12px; padding-top: 10px; border-top: 1px solid var(--sl-border); font-size: .78rem; color: var(--sl-muted); }
html body .sl-live-band {
  background: var(--sl-surface) !important; background-image: none !important; border: 1px solid var(--sl-border) !important;
  border-left: 3px solid var(--sl-live) !important; border-radius: var(--sl-r) !important; box-shadow: none !important; padding: 10px 14px !important;
}
html body .sl-live-band.is-empty { border-left-color: var(--sl-border-strong) !important; }
html body .sl-live-pill { background: var(--sl-live-soft) !important; color: var(--sl-live) !important; border: 0 !important; box-shadow: none !important; font-weight: 600 !important; }
html body .sl-live-meta { color: var(--sl-muted) !important; font-size: .85rem !important; }
html body .sl-empty { padding: 28px 16px; text-align: center; color: var(--sl-muted); background: var(--sl-surface); border: 1px dashed var(--sl-border-strong); border-radius: var(--sl-r); }
html body .sl-sec-title, html body .sl-sec-title > span:first-child { color: var(--sl-text) !important; font-weight: 600 !important; }
html body .sl-sec-sub { color: var(--sl-muted) !important; font-weight: 400 !important; }

/* Tarjetas de partido, contenido Pro y portada */
html body .sl-mcard { background: var(--sl-surface) !important; border: 1px solid var(--sl-border) !important; box-shadow: var(--sl-shadow) !important; background-image: none !important; }
html body .sl-mcard.is-fav { box-shadow: var(--sl-shadow) !important; }
html body .sl-mcard:hover { border-color: var(--sl-border-strong) !important; }
html body .sl-lock-pill, html body .sl-gold-tag {
  display: inline-flex; align-items: center; gap: 4px; padding: 2px 8px !important; border-radius: 999px !important;
  background: var(--sl-surface) !important; background-image: none !important; color: var(--sl-text-2) !important; -webkit-text-fill-color: var(--sl-text-2) !important;
  border: 1px solid var(--sl-border) !important; box-shadow: none !important; font-size: .68rem !important; font-weight: 600 !important; letter-spacing: .02em;
}
html body .sl-lock-pill::before { content: ""; width: 10px; height: 10px; background: currentColor; opacity: .7;
  -webkit-mask: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Cpath d='M7 11V7a5 5 0 0 1 10 0v4h1a1 1 0 0 1 1 1v9a1 1 0 0 1-1 1H6a1 1 0 0 1-1-1v-9a1 1 0 0 1 1-1zm2 0h6V7a3 3 0 0 0-6 0z'/%3E%3C/svg%3E") center/contain no-repeat;
          mask: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Cpath d='M7 11V7a5 5 0 0 1 10 0v4h1a1 1 0 0 1 1 1v9a1 1 0 0 1-1 1H6a1 1 0 0 1-1-1v-9a1 1 0 0 1 1-1zm2 0h6V7a3 3 0 0 0-6 0z'/%3E%3C/svg%3E") center/contain no-repeat; }
html body .sl-pro-locked { background: var(--sl-surface-2) !important; background-image: none !important; border: 1px solid var(--sl-border) !important; box-shadow: none !important; }
html body .sl-pro-overlay, html body .sl-pro-overlay span { color: var(--sl-muted) !important; background: none !important; }
html body .sl-pav-wrap { background: var(--sl-hover) !important; box-shadow: none !important; }
html body .sl-pav-wrap::after { display: none !important; }
html body .sl-top-ico { background: var(--sl-accent-soft) !important; border: 0 !important; box-shadow: none !important; color: var(--sl-accent) !important; }
html body .pt-kpi { background: var(--sl-surface) !important; background-image: none !important; border: 1px solid var(--sl-border) !important; box-shadow: var(--sl-shadow) !important; transform: none !important; }
html body .pt-kpi::before { display: none !important; }
html body .pt-kpi-pill { background: var(--sl-hover) !important; color: var(--sl-text-2) !important; border-color: var(--sl-border) !important; }

/* Radios horizontales (Streamlit >= 1.50: stRadioGroup > div > label[stRadioOption]) como control segmentado */
html body [data-testid="stMain"] [data-testid="stRadioGroup"][aria-orientation="horizontal"] {
  display: inline-flex !important; flex-wrap: wrap; gap: 2px !important; width: fit-content !important; max-width: 100%;
  background: var(--sl-hover) !important; background-image: none !important; border: 1px solid var(--sl-border) !important;
  border-radius: var(--sl-r-sm) !important; padding: 3px !important; box-shadow: none !important;
}
html body [data-testid="stMain"] [data-testid="stRadioGroup"][aria-orientation="horizontal"] > div { margin: 0 !important; padding: 0 !important; background: none !important; }
html body [data-testid="stMain"] [data-testid="stRadioGroup"][aria-orientation="horizontal"] [data-testid="stRadioOption"] {
  background: transparent !important; background-image: none !important; border: 0 !important; border-radius: 6px !important;
  box-shadow: none !important; padding: .32rem .8rem !important; margin: 0 !important; min-height: 0 !important; animation: none !important; transform: none !important;
}
html body [data-testid="stMain"] [data-testid="stRadioGroup"][aria-orientation="horizontal"] [data-testid="stRadioOption"] > div > div:first-child:not([data-testid]) { display: none !important; }
html body [data-testid="stMain"] [data-testid="stRadioGroup"][aria-orientation="horizontal"] [data-testid="stRadioOption"] :is(p, span, div) {
  color: var(--sl-muted) !important; -webkit-text-fill-color: var(--sl-muted) !important; font-weight: 500 !important;
}
html body [data-testid="stMain"] [data-testid="stRadioGroup"][aria-orientation="horizontal"] [data-testid="stRadioOption"]:hover :is(p, span, div) {
  color: var(--sl-text) !important; -webkit-text-fill-color: var(--sl-text) !important;
}
html body [data-testid="stMain"] [data-testid="stRadioGroup"][aria-orientation="horizontal"] [data-testid="stRadioOption"][data-selected="true"] {
  background: var(--sl-surface) !important; box-shadow: 0 1px 2px rgba(9, 9, 11, .08), 0 0 0 1px var(--sl-border) !important;
}
html body [data-testid="stMain"] [data-testid="stRadioGroup"][aria-orientation="horizontal"] [data-testid="stRadioOption"][data-selected="true"] :is(p, span, div) {
  color: var(--sl-text) !important; -webkit-text-fill-color: var(--sl-text) !important; font-weight: 600 !important;
}
html body [data-testid="stMain"] [data-testid="stRadioOption"] svg { color: currentColor !important; opacity: .7; }
/* Radios verticales: punto con el acento, sin rellenos */
html body [data-testid="stMain"] [data-testid="stRadioGroup"]:not([aria-orientation="horizontal"]) [data-testid="stRadioOption"] { background: none !important; box-shadow: none !important; }

/* Etiquetas de selección múltiple */
html body .stApp [data-baseweb="tag"] { background: var(--sl-accent-soft) !important; background-image: none !important; color: var(--sl-accent) !important; border: 0 !important; }
html body .stApp [data-baseweb="tag"] :is(span, svg) { color: var(--sl-accent) !important; -webkit-text-fill-color: var(--sl-accent) !important; }

/* Avisos del plan gratuito */
html body .sl-free-banner { background: var(--sl-surface) !important; background-image: none !important; border: 1px solid var(--sl-border) !important; box-shadow: none !important; border-radius: var(--sl-r) !important; }
html body .sl-free-banner::before, html body .sl-free-banner::after { display: none !important; }
html body .sl-free-tag { background: var(--sl-accent-soft) !important; background-image: none !important; color: var(--sl-accent) !important; border: 0 !important; box-shadow: none !important; font-weight: 600 !important; }
html body .sl-free-msg { color: var(--sl-text-2) !important; }
html body .sl-free-msg b, html body .sl-free-msg strong { color: var(--sl-text) !important; }

/* Tarjetas de líneas (ficha_linea / ficha_equipos): grafito liso, sin luces ni neón.
   Se mantiene oscura a propósito: es la pieza que se exporta como imagen y destaca los datos. */
html body .stApp [class*="st-key-flc"], html body .stApp .fl.eq, html body .stApp [class*="st-key-fl_caja"] {
  background: #18181B !important; background-image: none !important; border: 1px solid #27272A !important;
  box-shadow: 0 12px 32px -16px rgba(9, 9, 11, .45) !important; border-radius: 16px !important; transform: none !important; animation: none !important;
}
html body .stApp .fl.eq::before, html body .stApp [class*="st-key-flc"]::before { display: none !important; }
html body .stApp .fl-b.ok, html body .stApp .fl.eq .fl-b.ok { background: #22C55E !important; background-image: none !important; box-shadow: none !important; color: #052E16 !important; }
html body .stApp .fl.eq .fl-b:not(.ok):not(.push) { background: #EF4444 !important; background-image: none !important; color: #FFFFFF !important; }
html body .stApp .fl-b:hover, html body .stApp .fl.eq .fl-b:hover { transform: none !important; filter: brightness(1.08) !important; }

/* Barra inferior móvil: clara, con borde superior fino */
html body .stApp [class*="st-key-sl_mob_bar"] {
  background: rgba(255, 255, 255, .96) !important; border-top: 1px solid var(--sl-border) !important; border-radius: 0 !important;
  box-shadow: 0 -4px 16px -8px rgba(9, 9, 11, .10) !important; -webkit-backdrop-filter: blur(12px) !important; backdrop-filter: blur(12px) !important;
}
html body .stApp [data-testid="stMain"] [class*="st-key-sl_mob_bar"] .stButton > button,
html body .stApp [data-testid="stMain"] [class*="st-key-sl_mob_bar"] .stButton > button[kind="secondary"] {
  background: transparent !important; border: 0 !important; box-shadow: none !important;
  color: var(--sl-muted) !important; -webkit-text-fill-color: var(--sl-muted) !important;
}
html body .stApp [data-testid="stMain"] [class*="st-key-sl_mob_bar"] .stButton > button[kind="primary"] {
  background: transparent !important; border: 0 !important; box-shadow: none !important;
  color: var(--sl-accent) !important; -webkit-text-fill-color: var(--sl-accent) !important;
}
html body .stApp [data-testid="stMain"] [class*="st-key-sl_mob_bar"] .stButton > button :is(p, span) { color: inherit !important; -webkit-text-fill-color: inherit !important; }
html body .stApp [data-testid="stMain"] [class*="st-key-sl_mob_bar"] .stButton > button[kind="primary"] :is(p, span) { color: var(--sl-accent) !important; -webkit-text-fill-color: var(--sl-accent) !important; }
html body .stApp [data-testid="stMain"] [class*="st-key-sl_mob_bar"] .stButton > button::before { background-color: currentColor !important; }

/* ═════════ Franja superior: escudos de los equipos ═════════ */
html body .ticker-chip { gap: 7px !important; align-items: center !important; }
html body .ticker-logo { width: 20px; height: 20px; object-fit: contain; flex: none; display: inline-block; }
html body .ticker-logo.is-txt { width: auto; min-width: 20px; height: 20px; padding: 0 4px; border-radius: 5px; background: var(--sl-hover);
  font-size: .6rem; font-weight: 700; line-height: 20px; text-align: center; color: var(--sl-muted); }
html body .ticker-chip .ticker-vs { font-size: .72rem; color: var(--sl-faint); }
html body .ticker-chip .ticker-sport { display: none !important; }

/* ═════════ Centro del partido ═════════ */
html body [role="dialog"] .mc-head { margin: -4px -4px 14px; padding: 16px 12px 20px; border-radius: 14px; background: var(--sl-surface-2); border: 1px solid var(--sl-border); }
html body .mc-liga { font-size: .78rem; font-weight: 600; color: var(--sl-muted); padding: 0 6px 12px; border-bottom: 1px solid var(--sl-border); margin-bottom: 16px; }
html body .mc-duelo { display: grid; grid-template-columns: 1fr auto 1fr; align-items: center; gap: 12px; }
html body .mc-eq { display: flex; flex-direction: column; align-items: center; gap: 10px; min-width: 0; text-align: center; }
html body .mc-escudo { width: 84px; height: 84px; border-radius: 16px; background: #FFFFFF; border: 1px solid var(--sl-border);
  box-shadow: 0 1px 2px rgba(9, 9, 11, .05); display: grid; place-items: center; }
html body .mc-escudo img { width: 60px; height: 60px; object-fit: contain; }
html body .mc-escudo span { font-size: 1.1rem; font-weight: 700; color: var(--sl-text-2); }
html body .mc-nom { font-size: 1.02rem; font-weight: 500; line-height: 1.25; color: var(--sl-text); }
html body .mc-eq.is-win .mc-nom { font-weight: 700; }
html body .mc-eq.is-lose .mc-nom { color: var(--sl-text-2); }
html body .mc-centro { display: flex; flex-direction: column; align-items: center; gap: 6px; padding: 0 8px; }
html body .mc-fecha { font-size: .8rem; color: var(--sl-muted); font-variant-numeric: tabular-nums; white-space: nowrap; }
html body .mc-marc { display: flex; align-items: center; gap: 8px; font-size: 3rem; font-weight: 700; line-height: 1; letter-spacing: -.03em;
  color: var(--sl-text); font-variant-numeric: tabular-nums; white-space: nowrap; }
html body .mc-marc i { font-style: normal; font-weight: 500; color: var(--sl-faint); }
html body .mc-marc.is-pre { font-size: 1.4rem; font-weight: 600; color: var(--sl-faint); }
html body .mc-estado { font-size: .8rem; font-weight: 500; color: var(--sl-muted); }
html body .mc-estado.is-live { color: var(--sl-live); font-weight: 600; }
html body .mc-estado.is-live::before { content: ""; display: inline-block; width: 6px; height: 6px; margin-right: 6px; border-radius: 50%; background: currentColor; vertical-align: 1px; }

/* Parciales */
html body .mc-parciales { margin: 0 0 14px; overflow-x: auto; }
html body .mc-parciales table { width: 100%; border-collapse: collapse; font-variant-numeric: tabular-nums; font-size: .9rem; }
html body .mc-parciales thead th { padding: 6px 10px; font-size: .75rem; font-weight: 600; color: var(--sl-muted); text-align: right; background: var(--sl-hover); border: 0 !important; }
html body .mc-parciales thead th:first-child { border-radius: 8px 0 0 8px; }
html body .mc-parciales thead th:last-child { border-radius: 0 8px 8px 0; }
html body .mc-parciales tbody th { padding: 10px; text-align: left; font-weight: 500; color: var(--sl-text); border: 0 !important; white-space: nowrap; }
html body .mc-parciales td { padding: 10px; width: 44px; text-align: right; color: var(--sl-muted); border: 0 !important; }
html body .mc-parciales td.mc-tot, html body .mc-parciales th.mc-tot { color: var(--sl-text); font-weight: 600; }
html body .mc-parciales tbody tr + tr { border-top: 1px solid var(--sl-border); }
html body .mc-parciales tr.is-win th, html body .mc-parciales tr.is-win td.mc-tot { font-weight: 700; }

/* Estadísticas comparadas */
html body .mc-stats { display: flex; flex-direction: column; gap: 14px; padding: 4px 2px; }
html body .mc-st-v { display: grid; grid-template-columns: 70px 1fr 70px; align-items: baseline; margin-bottom: 6px; }
html body .mc-st-v b { font-size: .92rem; font-weight: 500; color: var(--sl-text-2); font-variant-numeric: tabular-nums; }
html body .mc-st-v b:last-child { text-align: right; }
html body .mc-st-v b.is-lead { font-weight: 700; color: var(--sl-text); }
html body .mc-st-v span { text-align: center; font-size: .85rem; color: var(--sl-muted); }
html body .mc-st-b { display: grid; grid-template-columns: 1fr 1fr; gap: 6px; }
html body .mc-st-l, html body .mc-st-r { height: 6px; border-radius: 999px; background: var(--sl-hover); overflow: hidden; display: flex; }
html body .mc-st-l { justify-content: flex-end; }
html body .mc-st-b i { display: block; height: 100%; border-radius: 999px; background: #C4C4CC; }
html body .mc-st-b i.is-lead { background: var(--sl-accent); }

@media (max-width: 640px) {
  html body .mc-escudo { width: 64px; height: 64px; border-radius: 14px; }
  html body .mc-escudo img { width: 44px; height: 44px; }
  html body .mc-marc { font-size: 2.2rem; }
  html body .mc-nom { font-size: .9rem; }
  html body .mc-st-v { grid-template-columns: 56px 1fr 56px; }
}

@media (prefers-reduced-motion: reduce) {
  html body *, html body *::before, html body *::after { animation-duration: .001ms !important; transition-duration: .001ms !important; }
}
</style>
"""


def aplicar() -> None:
    """Inyecta el tema claro. Debe ir después de pulido.aplicar() y antes de movimiento.aplicar()."""
    st.markdown(_CSS, unsafe_allow_html=True)
