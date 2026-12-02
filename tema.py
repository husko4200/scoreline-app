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
@import url('https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@100..125,600..800&display=swap');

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
  /* botones cuadrados de la barra superior (lupa, cuenta, menú) */
  --sl-ib-bg: #FFFFFF; --sl-ib-bd: #E4E4E7; --sl-ib-hover: #F4F4F5; --sl-ib-solid: #FFFFFF;
  /* gráfico «Así acierta ScoreLine» (validado: daltonismo y contraste en claro) */
  --sl-chart-ok: #15803D; --sl-chart-no: #818CF8;
  /* barra de probabilidad local / empate / visita (divergente: dos tonos + gris neutro al medio; validada) */
  --sl-p-home: #4F46E5; --sl-p-away: #EA580C; --sl-p-draw: #A1A1AA;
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
  --sb-text: #F1EFFC; --sb-muted: #A6A1CC; --sb-faint: #706B9A; --sb-accent: #B4A5FF; --sb-live: #FF6B6B;
  --sb-pink: #A5B4FC;   /* acento claro (índigo de la portada) */
  border-right: 0 !important;
  /* Mismo fondo que el panel de bienvenida (bienvenida.py): luz índigo arriba a la izquierda,
     violeta abajo a la derecha, un toque celeste arriba a la derecha y base 160° #15103F → #0D0A26. */
  background-color: #0D0A26 !important;
  background-image:
    radial-gradient(110% 40% at 8% 0%, rgba(99, 102, 241, .42) 0%, transparent 62%),
    radial-gradient(100% 38% at 100% 100%, rgba(139, 92, 246, .40) 0%, transparent 62%),
    radial-gradient(70% 26% at 85% 8%, rgba(56, 189, 248, .10) 0%, transparent 70%),
    linear-gradient(160deg, #15103F 0%, #0D0A26 100%) !important;
  box-shadow: 18px 0 50px -16px rgba(4, 2, 18, .85) !important;
}
html body [data-testid="stSidebar"] > div:first-child, html body [data-testid="stSidebarContent"] {
  background: transparent !important; background-image: none !important; position: relative; z-index: 1;
}
/* Retícula de puntos y filo luminoso a la derecha (decoración, sin eventos) */
html body [data-testid="stSidebar"]::before {
  content: ""; position: absolute; inset: 0; z-index: 0; pointer-events: none;
  opacity: .4;
  background-image: linear-gradient(rgba(255, 255, 255, .045) 1px, transparent 1px), linear-gradient(90deg, rgba(255, 255, 255, .045) 1px, transparent 1px);
  background-size: 40px 40px;
  -webkit-mask-image: radial-gradient(120% 60% at 30% 20%, #000, transparent);
  mask-image: radial-gradient(120% 60% at 30% 20%, #000, transparent);
}
html body [data-testid="stSidebar"]::after {
  content: ""; position: absolute; top: 0; right: 0; bottom: 0; width: 1px; z-index: 2; pointer-events: none;
  background: linear-gradient(180deg, rgba(165, 180, 252, .08) 0%, rgba(165, 180, 252, .35) 20%, rgba(255, 255, 255, .08) 55%, rgba(167, 139, 250, .30) 90%, rgba(167, 139, 250, .05) 100%);
}
html body [data-testid="stSidebarContent"] { scrollbar-color: rgba(255, 255, 255, .14) transparent !important; }
html body [data-testid="stSidebar"] [data-testid="stSidebarUserContent"] { padding: 18px 14px 20px !important; }
html body [data-testid="stSidebar"] [data-testid="stVerticalBlock"] { gap: 4px !important; }
html body [data-testid="stSidebar"] [data-testid="stElementContainer"]:has(> div > div > .sl-nav-label),
html body [data-testid="stSidebar"] [data-testid="stElementContainer"]:has(.sl-nav-label) { margin: 0 !important; }
html body [data-testid="stSidebar"] :is(p, span, label, div, small, strong, b) { color: var(--sb-text); }
html body [data-testid="stSidebar"] [data-testid="stSidebarHeader"] button,
html body [data-testid="stSidebar"] [data-testid="stSidebarCollapseButton"] button,
html body [data-testid="stSidebar"] [data-testid="stSidebarHeader"] [data-testid="stIconMaterial"] { color: var(--sb-muted) !important; -webkit-text-fill-color: var(--sb-muted) !important; }

/* Marca: logo con resplandor lavanda que respira y un reflejo que lo cruza de vez en cuando */
html body .sl-brand-wrap { position: relative; padding: 8px 12px 22px !important; margin: 0 0 8px !important; border: 0 !important; background: none !important; }
html body .sl-brand-wrap::after { content: ""; position: absolute; left: 12px; right: 12px; bottom: 0; height: 1px;
  background: linear-gradient(90deg, rgba(167, 139, 250, .55), rgba(165, 180, 252, .30) 45%, transparent 90%); }
html body .sl-brand-card { background: none !important; border: 0 !important; box-shadow: none !important; padding: 0 !important; overflow: visible !important; }
html body .sl-brand-logo-wrap { position: relative; display: block; width: 100%; max-width: 172px; isolation: isolate; transform: none !important; }
html body .sl-brand-img { position: relative; z-index: 1; display: block; width: 100%; max-width: 172px; height: auto;
  filter: drop-shadow(0 0 .5px rgba(255, 255, 255, .6)) drop-shadow(0 0 6px rgba(196, 181, 253, .65)) drop-shadow(0 4px 18px rgba(99, 102, 241, .55)) !important; }
html body .sl-brand-halo { position: absolute; z-index: 0; left: -12%; right: -6%; top: -70%; bottom: -70%; pointer-events: none; border-radius: 50%;
  background: radial-gradient(closest-side, rgba(99, 102, 241, .50), rgba(165, 180, 252, .16) 55%, transparent 100%);
  filter: blur(16px); animation: sl-logo-respira 5s ease-in-out infinite; }
html body .sl-brand-sheen { position: absolute; inset: 0; z-index: 2; pointer-events: none;
  -webkit-mask-image: var(--sl-logo-mask); mask-image: var(--sl-logo-mask);
  -webkit-mask-size: 100% 100%; mask-size: 100% 100%; -webkit-mask-repeat: no-repeat; mask-repeat: no-repeat;
  background: linear-gradient(105deg, transparent 0%, transparent 40%, rgba(255, 255, 255, .95) 50%, transparent 60%, transparent 100%);
  background-size: 300% 100%; background-repeat: no-repeat; background-position: 130% 0;
  mix-blend-mode: screen; animation: sl-logo-reflejo 6.5s cubic-bezier(.45, 0, .2, 1) 1.2s infinite; }
@keyframes sl-logo-respira { 0%, 100% { opacity: .7; transform: scale(.97); } 50% { opacity: 1; transform: scale(1.05); } }
@keyframes sl-logo-reflejo { 0% { background-position: 130% 0; } 30%, 100% { background-position: -30% 0; } }
@media (prefers-reduced-motion: reduce) { html body :is(.sl-brand-halo, .sl-brand-sheen) { animation: none !important; } html body .sl-brand-sheen { display: none; } }
html body .sl-brand-sub { margin: 12px 0 0 !important; padding: 0 !important; font-size: .66rem !important; font-weight: 600 !important;
  letter-spacing: .14em !important; text-transform: uppercase !important; color: var(--sb-muted) !important; }
html body .sl-brand-sub span { background: linear-gradient(90deg, #A5B4FC 0%, #C4B5FD 45%, #F0ABFC 100%); -webkit-background-clip: text; background-clip: text;
  color: transparent !important; -webkit-text-fill-color: transparent !important; }

/* Grupos de navegación */
/* Streamlit pone margin-bottom negativo a los bloques de texto: en el menú eso pegaba las etiquetas a los botones */
html body [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] { margin-bottom: 0 !important; }
html body [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] > div:first-child { margin-bottom: 0 !important; }
html body .sl-nav-label { display: flex; align-items: center; gap: 10px; font-size: .64rem !important; font-weight: 600 !important; letter-spacing: .16em !important; text-transform: uppercase !important;
  color: var(--sb-faint) !important; margin: 24px 12px 10px !important; padding: 0 !important; line-height: 1 !important; }
html body .sl-nav-label::after { content: ""; flex: 1; height: 1px; background: linear-gradient(90deg, rgba(167, 139, 250, .28), transparent); }

/* Botones del menú */
html body [data-testid="stSidebar"] .stButton > button,
html body [data-testid="stSidebar"] [class*="st-key-_nav_btn_"] .stButton > button[kind="secondary"] {
  position: relative; background: transparent !important; background-image: none !important;
  color: var(--sb-muted) !important; -webkit-text-fill-color: var(--sb-muted) !important;
  border: 1px solid transparent !important; border-radius: 12px !important; box-shadow: none !important;
  font-weight: 500 !important; font-size: .9rem !important; letter-spacing: .005em !important; min-height: 42px !important; padding: .5rem .8rem !important; gap: 12px !important;
  justify-content: flex-start !important; transition: background-color .2s ease, color .2s ease, transform .2s cubic-bezier(.22, 1, .36, 1), border-color .2s ease !important;
}
html body [data-testid="stSidebar"] .stButton > button :is(p, span, div) { color: inherit !important; -webkit-text-fill-color: inherit !important; }
html body [data-testid="stSidebar"] .stButton > button:hover { background: rgba(255, 255, 255, .045) !important; border-color: rgba(255, 255, 255, .06) !important;
  color: var(--sb-text) !important; -webkit-text-fill-color: var(--sb-text) !important; }
html body [data-testid="stSidebar"] [class*="st-key-_nav_btn_"] .stButton > button[kind="secondary"]:hover { transform: translateX(3px); }
html body [data-testid="stSidebar"] .stButton > button svg.sl-icon { color: var(--sb-faint) !important; transition: color .2s ease, transform .2s ease; }
html body [data-testid="stSidebar"] .stButton > button:hover svg.sl-icon { color: var(--sb-pink) !important; transform: scale(1.08); }
/* Sección activa: píldora con degradado violeta → rosa, borde degradado y un punto de luz a la derecha */
html body [data-testid="stSidebar"] [class*="st-key-_nav_btn_"] .stButton > button[kind="primary"],
html body [data-testid="stSidebar"] [class*="st-key-_nav_btn_"] button[kind="primary"] {
  background:
    linear-gradient(100deg, rgba(99, 102, 241, .34) 0%, rgba(168, 85, 247, .16) 100%) padding-box,
    linear-gradient(#130F38, #130F38) padding-box,
    linear-gradient(100deg, rgba(196, 181, 253, .75) 0%, rgba(165, 180, 252, .55) 100%) border-box !important;
  border: 1px solid transparent !important; border-left: 1px solid transparent !important;
  color: #FFFFFF !important; -webkit-text-fill-color: #FFFFFF !important; font-weight: 600 !important;
  box-shadow: 0 8px 22px -10px rgba(168, 85, 247, .55), 0 4px 14px -6px rgba(99, 102, 241, .55), inset 0 1px 0 rgba(255, 255, 255, .10) !important;
}
html body [data-testid="stSidebar"] [class*="st-key-_nav_btn_"] button[kind="primary"]::after {
  content: "" !important; display: block !important; position: absolute; right: 14px; top: 50%; width: 6px; height: 6px; margin-top: -3px; border-radius: 50%;
  background: var(--sb-pink); box-shadow: 0 0 0 3px rgba(165, 180, 252, .18), 0 0 10px rgba(165, 180, 252, .9);
}
html body [data-testid="stSidebar"] [class*="st-key-_nav_btn_"] button[kind="primary"] :is(p, span) { color: #FFFFFF !important; -webkit-text-fill-color: #FFFFFF !important; }
html body [data-testid="stSidebar"] [class*="st-key-_nav_btn_"] button[kind="primary"] svg.sl-icon { color: #C7D2FE !important; filter: drop-shadow(0 0 6px rgba(165, 180, 252, .6)); }
html body [data-testid="stSidebar"] [class*="st-key-_nav_btn_"] button[kind="primary"]:hover {
  background:
    linear-gradient(100deg, rgba(99, 102, 241, .42) 0%, rgba(168, 85, 247, .22) 100%) padding-box,
    linear-gradient(#130F38, #130F38) padding-box,
    linear-gradient(100deg, rgba(196, 181, 253, .9) 0%, rgba(165, 180, 252, .7) 100%) border-box !important; }
html body [data-testid="stSidebar"] .stButton > button:focus-visible { outline: 2px solid var(--sb-accent) !important; outline-offset: 1px !important; }
html body [data-testid="stSidebar"] .stButton > button::before, html body [data-testid="stSidebar"] .stButton > button::after { content: none !important; display: none !important; }
html body [data-testid="stSidebar"] .stButton > button:focus:not(:focus-visible) { outline: none !important; box-shadow: none !important; }
html body [data-testid="stSidebar"] [class*="st-key-_nav_btn_"] button[kind="primary"]:focus:not(:focus-visible) {
  box-shadow: 0 8px 22px -10px rgba(168, 85, 247, .55), 0 4px 14px -6px rgba(99, 102, 241, .55), inset 0 1px 0 rgba(255, 255, 255, .10) !important; }

/* Submenú «Estadísticas» (app.py): una flecha a la derecha que gira al abrirse; Equipos y Jugadores van sangrados, más
   bajos y colgados de una línea guía. Dentro de la sección, «Estadísticas» queda en blanco y la píldora marca el grupo. */
html body [data-testid="stSidebar"] .st-key-sl_nav_est { gap: 3px !important; }
html body [data-testid="stSidebar"] .st-key-_nav_btn_herr .stButton > button::after {
  content: "" !important; display: block !important; position: absolute !important; left: auto !important; right: 17px !important; top: 50% !important;
  width: 7px; height: 7px; margin-top: -4px;
  border-right: 1.6px solid currentColor; border-bottom: 1.6px solid currentColor; border-radius: 1px; background: none !important;
  opacity: .75; transform: rotate(-45deg); transition: transform .25s cubic-bezier(.22, 1, .36, 1), margin-top .25s ease; }
html body [data-testid="stSidebar"] .st-key-sl_nav_est:has([class*="st-key-_nav_btn_est_"]) .st-key-_nav_btn_herr .stButton > button::after {
  transform: rotate(45deg); margin-top: -6px; }
html body [data-testid="stSidebar"] .st-key-sl_nav_est:has([class*="st-key-_nav_btn_est_"] button[kind="primary"]) .st-key-_nav_btn_herr .stButton > button {
  color: var(--sb-text) !important; -webkit-text-fill-color: var(--sb-text) !important; }
html body [data-testid="stSidebar"] .st-key-sl_nav_est:has([class*="st-key-_nav_btn_est_"] button[kind="primary"]) .st-key-_nav_btn_herr svg.sl-icon { color: #C7D2FE !important; }
html body [data-testid="stSidebar"] .st-key-sl_nav_est [class*="st-key-_nav_btn_est_"] {
  position: relative; margin-left: 24px !important; width: calc(100% - 24px) !important; animation: sl-submenu-entra .28s cubic-bezier(.22, 1, .36, 1) both; }
html body [data-testid="stSidebar"] .st-key-sl_nav_est [class*="st-key-_nav_btn_est_"]::before {
  content: ""; position: absolute; left: -11px; top: -3px; bottom: -3px; width: 1px; background: rgba(167, 139, 250, .30); }
html body [data-testid="stSidebar"] .st-key-sl_nav_est [class*="st-key-_nav_btn_est_"] .stButton > button {
  min-height: 36px !important; padding: .35rem .75rem !important; font-size: .86rem !important; }
@keyframes sl-submenu-entra { from { opacity: 0; transform: translateY(-4px); } to { opacity: 1; transform: none; } }
@media (prefers-reduced-motion: reduce) {
  html body [data-testid="stSidebar"] .st-key-sl_nav_est [class*="st-key-_nav_btn_est_"] { animation: none !important; }
  html body [data-testid="stSidebar"] .st-key-_nav_btn_herr .stButton > button::after { transition: none !important; } }

/* Notificaciones (expander) */
html body [data-testid="stSidebar"] [data-testid="stExpander"] { background: transparent !important; border: 0 !important; border-radius: 8px !important; box-shadow: none !important; }
html body [data-testid="stSidebar"] [data-testid="stExpander"] details, html body [data-testid="stSidebar"] [data-testid="stExpander"] summary { background: transparent !important; border: 0 !important; }
html body [data-testid="stSidebar"] [data-testid="stExpander"] { margin-top: 22px !important; padding-top: 0 !important; border-top: 0 !important; border-radius: 14px !important; overflow: hidden; }
html body [data-testid="stSidebar"] [data-testid="stExpander"] details {
  background: linear-gradient(135deg, rgba(99, 102, 241, .14), rgba(165, 180, 252, .06)) padding-box,
              linear-gradient(135deg, rgba(196, 181, 253, .35), rgba(165, 180, 252, .18) 60%, rgba(255, 255, 255, .04)) border-box !important;
  border: 1px solid transparent !important; border-radius: 14px !important; }
html body [data-testid="stSidebar"] [data-testid="stExpander"] summary { padding: .6rem .85rem !important; border-radius: 14px !important; min-height: 44px; }
html body [data-testid="stSidebar"] [data-testid="stExpander"] summary:hover { background: rgba(255, 255, 255, .04) !important; }
html body [data-testid="stSidebar"] [data-testid="stExpander"] summary :is(p, span) { color: var(--sb-text) !important; -webkit-text-fill-color: var(--sb-text) !important; font-size: .875rem !important; font-weight: 600 !important; }
html body [data-testid="stSidebar"] [data-testid="stExpander"] summary :is(svg.sl-icon, [data-testid="stIconMaterial"]) { color: #C7D2FE !important; -webkit-text-fill-color: #C7D2FE !important; }
html body [data-testid="stSidebar"] [data-testid="stExpander"] [data-testid="stExpanderDetails"] :is(p, li, span, label) { color: var(--sb-muted) !important; -webkit-text-fill-color: var(--sb-muted) !important; }
html body [data-testid="stSidebar"] [data-testid="stExpander"] .stButton > button { justify-content: center !important; background: var(--sb-surface) !important; color: var(--sb-text) !important; -webkit-text-fill-color: var(--sb-text) !important; }

/* Pro: una fila sobria, sin dorados */
html body .sl-sb-pro { margin: 20px 0 0; padding: 20px 12px 4px; border-top: 1px solid var(--sb-line); }
html body .sl-sb-pro-t { display: flex; align-items: center; gap: 8px; font-size: .875rem; font-weight: 600; color: var(--sb-text) !important; }
html body .sl-sb-pro-t svg { color: var(--sb-accent); flex: none; }
html body .sl-sb-pro-d { margin-top: 6px; font-size: .78rem; line-height: 1.55; color: var(--sb-muted) !important; }
html body [data-testid="stSidebar"] .st-key-sb_btn_mejorar_pro .stButton > button,
html body [data-testid="stSidebar"] .st-key-sb_btn_mejorar_pro button[kind] {
  margin-top: 12px !important; min-height: 40px !important; justify-content: center !important; background: var(--sb-accent) !important; background-image: none !important;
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
html body .sl-sb-sep { height: 1px !important; background: linear-gradient(90deg, rgba(167, 139, 250, .35), rgba(165, 180, 252, .18) 50%, transparent) !important; margin: 18px 0 14px !important; border: 0 !important; }
html body .sl-sb-foot { margin-top: 20px !important; padding: 0 12px !important; background: none !important; border: 0 !important; }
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
html body .sl-prob-home { background: var(--sl-p-home) !important; }
html body .sl-prob-away { background: var(--sl-p-away) !important; }   /* antes gris: con 100 % de la visita la barra parecía vacía */
html body .sl-prob-draw { background: var(--sl-p-draw) !important; }   /* empate: tramo central del 1X2 */
html body .sl-prob-dot { display: inline-block; width: 8px; height: 8px; border-radius: 50%; margin-right: 5px; vertical-align: 1px; }
html body .sl-prob-dot.is-home { background: var(--sl-p-home); }
html body .sl-prob-dot.is-draw { background: var(--sl-p-draw); }
html body .sl-prob-dot.is-away { background: var(--sl-p-away); margin: 0 0 0 5px; }
/* Botones de voto del «Partido del día»: siempre en una fila (también en móvil). Solo el bloque que los contiene
   directamente: un selector de descendiente también atrapaba las tres columnas de la portada y no se apilaban. */
html body .stApp [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"] > [data-testid="stVerticalBlock"] > :is([class*="st-key-btn_potd_1"], [class*="st-key-btn_potd_x"], [class*="st-key-btn_potd_2"])) { flex-wrap: nowrap !important; gap: 8px !important; }
html body .stApp [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"] > [data-testid="stVerticalBlock"] > :is([class*="st-key-btn_potd_1"], [class*="st-key-btn_potd_x"], [class*="st-key-btn_potd_2"])) > [data-testid="stColumn"] {
  flex: 1 1 0 !important; min-width: 0 !important; width: auto !important; }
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
/* Títulos de sección de Inicio («Partidos de hoy», «Jugadores destacados»): la voz de la cabecera de página
   (cabecera_html: Archivo expandido), un escalón más chica. Solo el nombre: sin emoji ni texto secundario. */
html body .stApp .sl-sec-title { display: block !important; margin: 0 !important; padding: 0 !important; background: none !important;
  font-family: 'Archivo', var(--sl-font) !important; font-stretch: 115%; font-weight: 700 !important;
  font-size: clamp(1.35rem, 1.15rem + .55vw, 1.6rem) !important; line-height: 1.1 !important; letter-spacing: -.025em !important;
  color: var(--sl-text) !important; -webkit-text-fill-color: var(--sl-text) !important; text-transform: none !important; }
@media (max-width: 640px) { html body .stApp .sl-sec-title { font-stretch: 110%; } }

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

/* ═════════ Centro del partido: pestañas (centro_partido.py) ═════════ */
html body .cp-grupo { margin: 6px 0 18px; }
html body .cp-grupo h4 { margin: 0 0 12px !important; padding: 0 !important; font-size: 1rem !important; font-weight: 650 !important; color: var(--sl-text) !important; }
html body .cp-leyenda { display: flex; justify-content: space-between; gap: 12px; margin: 2px 0 14px; padding-bottom: 10px; border-bottom: 1px solid var(--sl-border); }
html body .cp-leyenda span { display: inline-flex; align-items: center; gap: 8px; font-size: .82rem; font-weight: 600; color: var(--sl-text); }
html body .cp-leyenda i { width: 12px; height: 12px; border-radius: 3px; }

html body .cp-st { padding: 8px 0; border-bottom: 1px solid #F1F1F4; }
html body .cp-st-v { display: grid; grid-template-columns: 76px 1fr 76px; align-items: baseline; margin-bottom: 7px; }
html body .cp-st-v b { font-size: .95rem; font-weight: 500; color: var(--sl-text-2); font-variant-numeric: tabular-nums; }
html body .cp-st-v b:last-child { text-align: right; }
html body .cp-st-v b.is-lead { font-weight: 700; color: var(--sl-text); }
html body .cp-st-v span { text-align: center; font-size: .9rem; font-weight: 600; color: var(--sl-text); }
html body .cp-st-b { display: grid; grid-template-columns: 1fr 1fr; gap: 3px; }
html body .cp-st-l, html body .cp-st-r { height: 8px; background: #EEEEF1; overflow: hidden; display: flex; }
html body .cp-st-l { justify-content: flex-end; border-radius: 999px 0 0 999px; }
html body .cp-st-r { border-radius: 0 999px 999px 0; }
html body .cp-st-b i { display: block; height: 100%; }

/* Tablas: jugadores y clasificación */
html body .cp-tabla { overflow-x: auto; }
html body .cp-tabla table { width: 100%; border-collapse: collapse; font-variant-numeric: tabular-nums; }
html body .cp-tabla thead th { padding: 9px 10px; font-size: .74rem; font-weight: 600; letter-spacing: .02em; color: var(--sl-muted);
  background: var(--sl-hover); text-align: right; border: 0 !important; }
html body .cp-tabla thead th:first-child, html body .cp-tabla thead th:nth-child(2) { text-align: left; }
html body .cp-tabla tbody th, html body .cp-tabla tbody td { padding: 10px; border: 0 !important; border-bottom: 1px solid #F1F1F4 !important; }
html body .cp-tabla tbody td { text-align: right; color: var(--sl-text-2); font-size: .92rem; }
html body .cp-tabla tbody th { text-align: left; font-weight: 500; }
html body .cp-tabla td.cp-pts { font-weight: 700; color: var(--sl-text); }
html body .cp-jug thead th:first-child { text-align: left; }
html body .cp-j { display: flex; align-items: center; gap: 10px; min-width: 0; }
html body .cp-j img, html body .cp-j-sin { width: 34px; height: 34px; border-radius: 50%; object-fit: cover; object-position: 50% 12%; background: var(--sl-hover); flex: none; }
html body .cp-j b { display: block; font-size: .92rem; font-weight: 600; color: var(--sl-text); }
html body .cp-j span { display: block; font-size: .74rem; color: var(--sl-muted); white-space: nowrap; }
html body .cp-t-eq { display: flex; align-items: center; gap: 10px; }
html body .cp-t-eq img { width: 24px; height: 24px; object-fit: contain; }
html body .cp-t-eq span { font-size: .92rem; color: var(--sl-text); white-space: nowrap; }
html body .cp-pos { display: inline-grid; place-items: center; min-width: 26px; height: 26px; border-radius: 7px; background: #1E1B4B; color: #FFFFFF;
  font-size: .78rem; font-weight: 700; }
html body .cp-cla tbody td:first-child { text-align: left; width: 40px; }
html body .cp-cla tr.is-foco th, html body .cp-cla tr.is-foco td { background: var(--sl-accent-soft); }
html body .cp-cla tr.is-foco .cp-t-eq span { font-weight: 700; }

/* H2H: últimos partidos */
html body .cp-ps { border: 1px solid var(--sl-border); border-radius: 12px; overflow: hidden; }
html body .cp-p { display: grid; grid-template-columns: 58px 1fr 34px; align-items: center; gap: 10px; padding: 10px 14px; border-bottom: 1px solid #F1F1F4; }
html body .cp-p:last-child { border-bottom: 0; }
html body .cp-p.is-actual { background: var(--sl-accent-soft); }
html body .cp-p-f { font-size: .82rem; color: var(--sl-muted); font-variant-numeric: tabular-nums; }
html body .cp-p-eqs { display: flex; flex-direction: column; gap: 6px; min-width: 0; }
html body .cp-p-eq { display: grid; grid-template-columns: 22px 1fr auto; align-items: center; gap: 10px; }
html body .cp-p-eq img, html body .cp-p-sin { width: 22px; height: 22px; object-fit: contain; }
html body .cp-p-eq span { font-size: .9rem; color: var(--sl-text-2); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
html body .cp-p-eq b { font-size: .92rem; font-weight: 500; color: var(--sl-text-2); font-variant-numeric: tabular-nums; }
html body .cp-p-eq.is-win span, html body .cp-p-eq.is-win b { font-weight: 700; color: var(--sl-text); }
html body .cp-res { display: inline-grid; place-items: center; width: 26px; height: 26px; border-radius: 6px; font-size: .78rem; font-weight: 700; color: #FFFFFF; justify-self: end; }
html body .cp-res.is-g { background: #16A34A; }
html body .cp-res.is-p { background: #DC2626; }
html body .cp-res.is-e { background: #A1A1AA; }
html body .cp-vacio, html body .cp-nota { font-size: .85rem; color: var(--sl-muted); }
html body .cp-nota { margin-top: -6px; }

@media (max-width: 640px) {
  html body .cp-st-v { grid-template-columns: 58px 1fr 58px; }
  html body .cp-st-v span { font-size: .82rem; }
  html body .cp-p { grid-template-columns: 46px 1fr 30px; padding: 10px; }
}

/* Filtros del Centro del partido: píldoras (Total / equipo, General / local / visitante…) */
html body [role="dialog"] [data-testid="stRadioGroup"][aria-orientation="horizontal"] {
  display: flex !important; flex-wrap: wrap; gap: 8px !important; background: none !important; border: 0 !important; padding: 0 !important; box-shadow: none !important;
  margin-bottom: 6px;
}
html body [role="dialog"] [data-testid="stRadioGroup"][aria-orientation="horizontal"] > div { margin: 0 !important; padding: 0 !important; background: none !important; }
html body [role="dialog"] [data-testid="stRadioGroup"][aria-orientation="horizontal"] [data-testid="stRadioOption"] {
  background: var(--sl-hover) !important; background-image: none !important; border: 1px solid transparent !important; border-radius: 8px !important;
  box-shadow: none !important; padding: .42rem .9rem !important; margin: 0 !important; min-height: 0 !important; animation: none !important; transform: none !important;
}
html body [role="dialog"] [data-testid="stRadioGroup"][aria-orientation="horizontal"] [data-testid="stRadioOption"] > div > div:first-child:not([data-testid]) { display: none !important; }
html body [role="dialog"] [data-testid="stRadioGroup"][aria-orientation="horizontal"] [data-testid="stRadioOption"] :is(p, span, div) {
  color: var(--sl-text-2) !important; -webkit-text-fill-color: var(--sl-text-2) !important; font-weight: 600 !important; font-size: .82rem !important;
}
html body [role="dialog"] [data-testid="stRadioGroup"][aria-orientation="horizontal"] [data-testid="stRadioOption"]:hover { border-color: var(--sl-border-strong) !important; }
html body [role="dialog"] [data-testid="stRadioGroup"][aria-orientation="horizontal"] [data-testid="stRadioOption"][data-selected="true"] { background: #1E1B4B !important; }
html body [role="dialog"] [data-testid="stRadioGroup"][aria-orientation="horizontal"] [data-testid="stRadioOption"][data-selected="true"] :is(p, span, div) {
  color: #FFFFFF !important; -webkit-text-fill-color: #FFFFFF !important;
}
/* Pestañas dentro del diálogo, con subrayado como en la página */
html body [role="dialog"] [data-baseweb="tab-list"] { gap: 4px !important; border-bottom: 1px solid var(--sl-border) !important; background: none !important; overflow-x: auto; }
html body [role="dialog"] button[data-baseweb="tab"] { background: none !important; border: 0 !important; border-bottom: 2px solid transparent !important; border-radius: 0 !important;
  margin-bottom: -1px !important; padding: .6rem .85rem !important; box-shadow: none !important; }
html body [role="dialog"] button[data-baseweb="tab"] :is(p, span) { color: var(--sl-muted) !important; -webkit-text-fill-color: var(--sl-muted) !important; font-weight: 600 !important; font-size: .86rem !important; }
html body [role="dialog"] button[data-baseweb="tab"][aria-selected="true"] { border-bottom-color: var(--sl-accent) !important; }
html body [role="dialog"] button[data-baseweb="tab"][aria-selected="true"] :is(p, span) { color: var(--sl-accent) !important; -webkit-text-fill-color: var(--sl-accent) !important; }
html body [role="dialog"] [data-baseweb="tab-highlight"], html body [role="dialog"] [data-baseweb="tab-border"] { display: none !important; }

/* ═════════ Nota del jugador (Game Score → 3 a 10) ═════════ */
html body .sl-nota { display: inline-grid; place-items: center; min-width: 38px; height: 24px; padding: 0 7px; border-radius: 7px;
  font-size: .8rem; font-weight: 700; line-height: 1; color: #FFFFFF; font-variant-numeric: tabular-nums; letter-spacing: -.01em; }
html body .sl-nota.n-top { background: #2563EB; }
html body .sl-nota.n-alta { background: #16A34A; }
html body .sl-nota.n-media { background: #65A30D; }
html body .sl-nota.n-baja { background: #D97706; }
html body .sl-nota.n-floja { background: #DC2626; }
html body .sl-nota.en-lista { margin-left: auto; min-width: 34px; height: 22px; font-size: .74rem; }
html body .cp-tabla td.cp-nota-c { width: 62px; }

/* ═════════ Cancha: jugadores grandes con aro del color del equipo ═════════ */
html body .sl-al-court-box { max-width: 560px !important; }
html body .sl-al-player { width: 124px !important; gap: 5px !important; }
html body .sl-al-avatar-wrap { position: relative; }
/* Sin círculo: el jugador recortado (PNG transparente de ESPN) parado sobre la cancha */
html body .sl-al-avatar {
  width: 104px !important; height: 76px !important; border: 0 !important; border-radius: 0 !important;
  background: none !important; box-shadow: none !important; overflow: visible !important;
}
html body .sl-al-avatar img {
  width: 100% !important; height: 100% !important; object-fit: contain !important; object-position: 50% 100% !important;
  filter: drop-shadow(0 6px 6px rgba(40, 22, 6, .45)) drop-shadow(0 1px 1px rgba(40, 22, 6, .3));
}
/* Si no hay foto: iniciales en un disco del color del equipo */
html body .sl-al-avatar:not(:has(img)) { width: 52px !important; height: 52px !important; border-radius: 50% !important;
  background: var(--eq, #1E1B4B) !important; box-shadow: 0 6px 14px -6px rgba(15, 23, 42, .6) !important; }
html body .sl-al-avatar:not(:has(img)) .sl-al-init { color: #FFFFFF !important; }
html body .sl-al-player.is-bot .sl-al-avatar { border: 0 !important; }
html body .sl-al-init { font-size: .9rem !important; }
html body .sl-nota.en-cancha { position: absolute; top: 4px; right: 6px; min-width: 34px; height: 22px; font-size: .76rem;
  box-shadow: 0 0 0 2px #FFFFFF, 0 4px 10px -2px rgba(15, 23, 42, .45); }
html body .sl-al-player .sl-al-pill { margin-top: -4px; position: relative; z-index: 1; }
html body .sl-al-pill {
  padding: 3px 10px !important; gap: 6px !important; background: #FFFFFF !important; border: 0 !important;
  box-shadow: 0 4px 12px -4px rgba(15, 23, 42, .5) !important; font-size: .8rem !important;
}
html body .sl-al-num { font-family: var(--sl-font) !important; font-size: .76rem !important; font-weight: 700 !important; color: var(--eq, #1E1B4B) !important; }
html body .sl-al-player.is-bot .sl-al-num { color: var(--eq, #DC2626) !important; }
html body .sl-al-name { font-weight: 700 !important; color: #18181B !important; }
html body .sl-al-team-logo { width: 40px !important; height: 40px !important; }
html body .sl-al-row { align-items: center; }
@media (max-width: 640px) {
  html body .sl-al-player { width: 92px !important; }
  html body .sl-al-avatar { width: 66px !important; height: 48px !important; }
  html body .sl-nota.en-cancha { right: 2px; top: 2px; min-width: 30px; height: 20px; font-size: .7rem; }
  html body .sl-al-pill { font-size: .7rem !important; padding: 2px 7px !important; }
}

/* ═════════ Cancha NBA estilo transmisión (alineaciones.py) ═════════ */
html body .sl-al-court-box:not(.is-futbol) {
  max-width: 580px !important; border-radius: 12px !important; border: 0 !important;
  /* banda exterior oscura (fuera de cancha) + parqué de arce con tablas finas de tono irregular */
  padding: 0 !important; outline: 14px solid #1F1A17; outline-offset: -14px;
  background:
    linear-gradient(90deg, rgba(255, 255, 255, .05), rgba(0, 0, 0, .04) 50%, rgba(255, 255, 255, .05)),
    repeating-linear-gradient(90deg, rgba(92, 52, 20, .16) 0 1px, transparent 1px 9px),
    repeating-linear-gradient(90deg, transparent 0 27px, rgba(120, 70, 28, .07) 27px 36px, transparent 36px 63px, rgba(255, 236, 200, .08) 63px 72px),
    repeating-linear-gradient(0deg, transparent 0 140px, rgba(92, 52, 20, .10) 140px 141px, transparent 141px 230px),
    #D9AE7E !important;
  box-shadow: 0 24px 48px -24px rgba(15, 23, 42, .6) !important;
}
html body .sl-al-court-box:not(.is-futbol) .sl-al-svg { inset: 14px !important; width: calc(100% - 28px) !important; height: calc(100% - 28px) !important; }
html body .sl-al-wm { display: none !important; }

/* Escudo + nota de cada equipo en su esquina (visita arriba a la izquierda, local abajo a la derecha).
   Tarjeta blanca sólida para que todo escudo se lea bien; se apoya sobre la banda oscura de fuera de cancha. */
html body .sl-al-team {
  position: absolute; z-index: 5; display: flex; align-items: center; gap: 6px; padding: 4px 6px 4px 4px; border-radius: 10px;
  background: #FFFFFF; border: 1px solid rgba(15, 23, 42, .08);
  box-shadow: 0 6px 14px -6px rgba(0, 0, 0, .55), 0 1px 2px rgba(0, 0, 0, .12);
}
html body .sl-al-team.top { top: 6px; left: 6px; }
html body .sl-al-team.bot { bottom: 6px; right: 6px; flex-direction: row-reverse; padding: 4px 4px 4px 6px; }
html body .sl-al-team img { width: 46px; height: 46px; object-fit: contain; display: block; }
html body .sl-al-team b { min-width: 46px; text-align: center; font-size: .74rem; color: var(--sl-text); }
html body .sl-nota.en-equipo { min-width: 32px; height: 22px; font-size: .74rem; border-radius: 6px; box-shadow: none; }
html body .sl-al-team-logo { display: none !important; }

/* Jugadores: más grandes, apoyados en una sombra de piso, nombre sobre los hombros */
html body .sl-al-player { width: 120px !important; gap: 0 !important; }
html body .sl-al-avatar-wrap { position: relative; width: 116px; display: flex; flex-direction: column; align-items: center; }
html body .sl-al-avatar-wrap::after { content: ""; position: absolute; left: 14%; right: 14%; bottom: -6px; height: 12px; border-radius: 50%;
  background: radial-gradient(closest-side, rgba(40, 22, 6, .45), transparent); z-index: 0; }
html body .sl-al-avatar { width: 116px !important; height: 85px !important; position: relative; z-index: 1; }
html body .sl-al-avatar img { filter: drop-shadow(0 3px 4px rgba(40, 22, 6, .35)) !important; }
html body .sl-nota.en-cancha { top: 2px !important; right: 8px !important; z-index: 3; }
/* La pastilla mide lo mismo que los hombros de la foto (~74% del ancho) y se apoya en el pecho */
html body .sl-al-player .sl-al-pill {
  position: absolute !important; left: 50%; bottom: -8px; transform: translateX(-50%); z-index: 2; margin: 0 !important;
  width: 74% !important; max-width: 74% !important; box-sizing: border-box; justify-content: center !important;
  padding: 3px 6px !important; gap: 4px !important; border-radius: 6px !important;
  background: rgba(255, 255, 255, .97) !important; box-shadow: 0 3px 8px -2px rgba(15, 23, 42, .45) !important;
  font-size: .72rem !important; line-height: 1.2 !important;
}
html body .sl-al-player .sl-al-pill .sl-al-name { min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
html body .sl-al-player .sl-al-pill .sl-al-num { flex: none; }
html body .sl-al-player.is-bot .sl-al-avatar { border: 0 !important; }

@media (max-width: 640px) {
  html body .sl-al-court-box:not(.is-futbol) { outline-width: 8px; outline-offset: -8px; }
  html body .sl-al-court-box:not(.is-futbol) .sl-al-svg { inset: 8px !important; width: calc(100% - 16px) !important; height: calc(100% - 16px) !important; }
  html body .sl-al-player { width: 84px !important; }
  html body .sl-al-avatar-wrap { width: 80px; }
  html body .sl-al-avatar { width: 80px !important; height: 59px !important; }
  html body .sl-al-player .sl-al-pill { font-size: .62rem !important; padding: 2px 4px !important; bottom: -6px; }
  html body .sl-al-team { padding: 2px 3px 2px 2px; gap: 3px; border-radius: 7px; }
  html body .sl-al-team.top { top: 3px; left: 3px; }
  html body .sl-al-team.bot { bottom: 3px; right: 3px; padding: 2px 2px 2px 3px; }
  html body .sl-al-team img { width: 30px; height: 30px; }
  html body .sl-nota.en-equipo { min-width: 24px; height: 16px; font-size: .6rem; border-radius: 4px; }
}

/* ═════════ Inicio sin marcadores: una sola tarjeta ═════════ */
html body .stApp [class*="st-key-sl_vacio_inicio"] { background: var(--sl-surface); border: 1px solid var(--sl-border);
  border-radius: 14px; padding: 34px 20px 26px !important; box-shadow: var(--sl-shadow); gap: 6px !important; }
html body .sl-vacio { text-align: center; }
html body .stApp [class*="st-key-sl_vacio_inicio"] .stButton { display: flex; justify-content: center; margin-top: 8px; }
html body .stApp [class*="st-key-sl_vacio_inicio"] [data-testid="stElementContainer"]:has(.stButton) { align-self: center !important; width: auto !important; }
html body .stApp [class*="st-key-sl_vacio_inicio"] .stButton > button { width: auto !important; min-width: 200px; padding: 0 22px !important; }
html body .sl-vacio-ico { width: 48px; height: 48px; margin: 0 auto 12px; border-radius: 14px; display: grid; place-items: center;
  background: var(--sl-accent-soft); color: var(--sl-accent); }
html body .sl-vacio-ico.is-error { background: var(--sl-warn-soft); color: var(--sl-warn); }
html body .sl-vacio-ico svg { width: 24px; height: 24px; }
html body .stApp .sl-vacio h3 { margin: 0 0 6px !important; padding: 0 !important; font-size: 1.08rem !important; font-weight: 650 !important; }
html body .sl-vacio p { margin: 0 auto !important; max-width: 440px; font-size: .88rem; line-height: 1.5; color: var(--sl-muted); }
html body .sl-respaldo { display: flex; align-items: center; gap: 8px; margin: 0 0 4px; font-size: .8rem; color: var(--sl-warn); }
html body .sl-respaldo i { flex: none; width: 7px; height: 7px; border-radius: 50%; background: currentColor; }

/* ═════════ Scripts invisibles ═════════
   Los scripts de components.html (iframes de alto 0) no deben sumar separación arriba de la página */
html body [data-testid="stMain"] [data-testid="stElementContainer"]:has(> iframe[data-testid="stIFrame"][srcdoc*="<script"]),
html body .stApp .st-key-sl_tema_puente,   /* botones ocultos que guardan el modo en la cuenta (modo_tema.py) */
html body .stApp .st-key-sl_almacen_box {   /* componente invisible de sesiones.py (lo que guarda el navegador) */
  position: absolute !important; width: 0 !important; height: 0 !important; overflow: hidden !important; margin: 0 !important; }

/* ═════════ Inicio: «Partido del día» destacado ═════════ */
@keyframes potd-pulso { 0%, 100% { box-shadow: 0 0 0 0 rgba(220, 38, 38, .35); } 50% { box-shadow: 0 0 0 6px rgba(220, 38, 38, 0); } }
html body .dash-panel-box.potd-hero { position: relative; overflow: hidden; border: 1px solid var(--sl-accent-line) !important;
  background: radial-gradient(130% 70% at 50% -10%, rgba(79, 70, 229, .13), transparent 62%), var(--sl-surface) !important;
  box-shadow: 0 16px 36px -18px rgba(79, 70, 229, .55), 0 1px 2px rgba(9, 9, 11, .04) !important; }
html body .dash-panel-box.potd-hero::before { content: "" !important; display: block !important; position: absolute; inset: 0 0 auto 0; height: 3px;
  background: linear-gradient(90deg, #4F46E5, #8B5CF6, #4F46E5) !important; }
html body .potd-hero .dp-kicker { display: inline-flex !important; align-items: center; gap: 6px; padding: 4px 10px; border-radius: 999px;
  background: var(--sl-accent) !important; color: #FFFFFF !important; letter-spacing: .07em !important; box-shadow: 0 4px 12px -4px rgba(79, 70, 229, .6); }
html body .potd-hero .dp-kicker svg { color: #FDE68A !important; }
html body .potd-hero.is-live .dp-kicker { background: var(--sl-live) !important; animation: potd-pulso 1.8s ease-in-out infinite; }
html body .potd-hero .dp-title { font-size: 1.3rem !important; font-weight: 700 !important; letter-spacing: -.02em !important; margin-top: 6px; }
html body .potd-hero .potd-matchup { background: var(--sl-surface) !important; border: 1px solid var(--sl-accent-line) !important;
  padding: 18px 10px !important; border-radius: 12px !important; }
html body .potd-hero .potd-side img { width: 62px !important; height: 62px !important; filter: drop-shadow(0 8px 12px rgba(9, 9, 11, .14));
  transition: transform .2s ease; }
html body .potd-hero .potd-side.is-fav img { transform: scale(1.08); }
html body .potd-hero .potd-name { font-size: 1.02rem !important; font-weight: 700 !important; margin-top: 6px; }
html body .potd-hero .potd-side.is-fav .potd-name::after { content: "Favorito"; display: block; margin: 4px auto 0; width: max-content; padding: 1px 7px;
  border-radius: 999px; background: var(--sl-accent-soft); color: var(--sl-accent); font-size: .62rem; font-weight: 700; letter-spacing: .04em; }
html body .potd-hero .potd-vs { width: 36px; height: 36px; border-radius: 50% !important; display: grid !important; place-items: center;
  background: var(--sl-accent-soft) !important; color: var(--sl-accent) !important; font-weight: 800 !important; font-size: .72rem !important;
  text-transform: uppercase; }
html body .potd-hero .sl-prob-labels { font-size: 1rem !important; }
html body .potd-hero .sl-prob-labels small { font-size: .68rem; font-weight: 600; color: var(--sl-muted); }
html body .potd-hero .sl-prob-bar { height: 10px; margin-top: 8px; }
html body .potd-hero .sl-prob-home { background: var(--sl-p-home) !important; }

/* Fútbol: fotos con fondo (Wikipedia) en retrato redondo con aro del color del equipo */
html body .sl-al-avatar-wrap.is-retrato::after { display: none; }
html body .sl-al-avatar-wrap.is-retrato .sl-al-avatar { width: 62px !important; height: 62px !important; border-radius: 50% !important;
  overflow: hidden !important; background: #FFFFFF !important; border: 3px solid var(--eq, #1E1B4B) !important;
  box-shadow: 0 0 0 2px rgba(255, 255, 255, .9), 0 10px 18px -8px rgba(0, 0, 0, .65) !important; }
html body .sl-al-avatar-wrap.is-retrato .sl-al-avatar img { object-fit: cover !important; object-position: 50% 18% !important; filter: none !important; }
html body .sl-al-avatar-wrap.is-retrato .sl-al-pill { position: relative !important; left: auto; bottom: auto; transform: none; margin-top: -8px !important;
  width: auto !important; max-width: 100% !important; }
html body .sl-al-avatar-wrap.is-retrato .sl-nota.en-cancha { top: -4px !important; right: 18px !important; }
@media (max-width: 640px) {
  html body .sl-al-avatar-wrap.is-retrato .sl-al-avatar { width: 44px !important; height: 44px !important; border-width: 2px !important; }
  html body .sl-al-avatar-wrap.is-retrato .sl-nota.en-cancha { right: 8px !important; }
}

/* ═════════ Pronósticos ScoreLine (Inicio) ═════════ */
html body .spr-card { margin-top: 12px; padding: 16px !important; }
html body .spr-card .dp-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px; }
html body .spr-kicker { color: var(--sl-accent) !important; display: inline-flex; align-items: center; gap: 6px; }
html body .spr-kicker svg { color: var(--sl-accent) !important; }
html body .spr-chip { display: inline-flex; align-items: center; gap: 4px; padding: 3px 9px; border-radius: 999px; font-size: .72rem; font-weight: 700;
  background: var(--sl-win-soft); color: var(--sl-win); }
html body .spr-stat { display: flex; align-items: center; gap: 12px; padding: 12px; border-radius: var(--sl-r-sm); margin-bottom: 12px;
  background: linear-gradient(135deg, var(--sl-accent-soft), #F5F3FF); border: 1px solid var(--sl-accent-line); }
html body .spr-stat b { display: block; color: var(--sl-text); font-size: .9rem; font-weight: 700; }
html body .spr-stat small { display: block; color: var(--sl-muted); font-size: .74rem; margin-top: 2px; line-height: 1.35; }
html body .spr-stat.is-new { padding: 10px 12px; }
html body .spr-stat.is-new b { font-size: .82rem; }
html body .spr-ring { --p: 0; flex: 0 0 auto; width: 52px; height: 52px; border-radius: 50%; display: grid; place-items: center;
  background: conic-gradient(var(--sl-accent) calc(var(--p) * 1%), var(--sl-accent-line) 0); }
html body .spr-ring span { width: 40px; height: 40px; border-radius: 50%; background: var(--sl-surface); display: grid; place-items: center;
  font-size: .8rem; font-weight: 800; color: var(--sl-accent); font-variant-numeric: tabular-nums; }
html body .spr-list { display: flex; flex-direction: column; gap: 6px; max-height: 430px; overflow-y: auto; }
html body .spr-row { display: flex; align-items: center; justify-content: space-between; gap: 10px; padding: 9px 10px; border-radius: var(--sl-r-sm);
  background: var(--sl-surface-2); border: 1px solid var(--sl-border); border-left: 3px solid var(--sl-accent-line); }
html body .spr-row.is-cumplido { border-left-color: var(--sl-win); }
html body .spr-row.is-fallado { border-left-color: var(--sl-loss); opacity: .82; }
html body .spr-row.is-locked { border-left-color: #E7BE62; }
html body .spr-teams { display: flex; flex-direction: column; gap: 4px; min-width: 0; }
html body .spr-t { display: flex; align-items: center; gap: 6px; font-size: .8rem; font-weight: 600; color: var(--sl-text); min-width: 0; }
html body .spr-t > span { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
html body .spr-t img, html body .spr-t i { width: 18px; height: 18px; object-fit: contain; flex: 0 0 18px; }
html body .spr-t i { font-style: normal; font-size: .5rem; font-weight: 800; display: grid; place-items: center; border-radius: 50%; background: var(--sl-hover); color: var(--sl-muted); }
html body .spr-right { display: flex; flex-direction: column; align-items: flex-end; gap: 4px; flex: 0 0 auto; text-align: right; }
html body .spr-pickline { display: flex; align-items: center; gap: 6px; }
html body .spr-pick { font-size: .78rem; font-weight: 700; color: var(--sl-text); max-width: 150px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
html body .spr-prob { font-size: .7rem; font-weight: 800; padding: 2px 7px; border-radius: 999px; background: var(--sl-accent-soft); color: var(--sl-accent); font-variant-numeric: tabular-nums; }
html body .spr-pick.is-lock { display: inline-flex; align-items: center; gap: 4px; color: #8A6514; filter: none; }
html body .spr-prob.is-lock { background: #FBF3DC; color: #B98A32; filter: blur(2.5px); }
html body .spr-st { display: inline-flex; align-items: center; gap: 4px; font-size: .7rem; font-weight: 600; color: var(--sl-muted); }
html body .spr-st.is-ok { color: var(--sl-win); }
html body .spr-st.is-no { color: var(--sl-loss); }
html body .spr-st.is-live, html body .spr-st.is-live-ok { color: var(--sl-live); }
html body .spr-st.is-live-ok { color: var(--sl-win); }
html body .spr-st b { width: 6px; height: 6px; border-radius: 50%; background: currentColor; animation: spr-pulso 1.4s ease-in-out infinite; }
@keyframes spr-pulso { 50% { opacity: .3; } }
html body .spr-empty { padding: 14px; text-align: center; font-size: .8rem; color: var(--sl-muted); }
html body .stApp [data-testid="stMain"] [class*="st-key-btn_prono_pro"] { margin-top: -2px; }

/* Botón «Analizar partido con IA» (gratis para todos) y «Pronóstico Pro»: oscuro y dorado; solo el de Pronóstico lleva la etiqueta PRO */
@keyframes potd-brillo { 0% { background-position: -160% 0; } 55%, 100% { background-position: 260% 0; } }
html body .stApp [data-testid="stMain"] :is([class*="st-key-btn_potd_ia"], [class*="st-key-btn_prono_pro"]) .stButton button,
html body .stApp [data-testid="stMain"] :is([class*="st-key-btn_potd_ia"], [class*="st-key-btn_prono_pro"]) .stButton button:hover {
  min-height: 48px !important; border-radius: 12px !important; position: relative; overflow: hidden;
  border: 1px solid rgba(231, 190, 98, .6) !important;
  background: radial-gradient(120% 160% at 0% 0%, rgba(231, 190, 98, .28), transparent 55%), linear-gradient(135deg, #1D1912, #0B0A08) !important;
  color: #F3DC97 !important; -webkit-text-fill-color: #F3DC97 !important; font-weight: 700 !important; font-size: .95rem !important;
  box-shadow: 0 12px 26px -14px rgba(185, 138, 50, .9), inset 0 1px 0 rgba(255, 236, 179, .16) !important;
  transition: transform .15s ease, border-color .15s ease !important; }
html body .stApp [data-testid="stMain"] :is([class*="st-key-btn_potd_ia"], [class*="st-key-btn_prono_pro"]) .stButton button:hover { transform: translateY(-1px); border-color: #E7BE62 !important; }
html body .stApp [data-testid="stMain"] :is([class*="st-key-btn_potd_ia"], [class*="st-key-btn_prono_pro"]) .stButton button :is(p, span, div),
html body .stApp [data-testid="stMain"] :is([class*="st-key-btn_potd_ia"], [class*="st-key-btn_prono_pro"]) .stButton button:hover :is(p, span, div) {
  color: inherit !important; -webkit-text-fill-color: inherit !important; }
html body .stApp [data-testid="stMain"] :is([class*="st-key-btn_potd_ia"], [class*="st-key-btn_prono_pro"]) .stButton button::after {
  content: "" !important; display: block !important; position: absolute; inset: 0; width: auto !important; transform: none !important; pointer-events: none;
  background: linear-gradient(110deg, transparent 30%, rgba(255, 236, 179, .28) 50%, transparent 70%) no-repeat !important;
  background-size: 60% 100% !important; animation: potd-brillo 3.8s ease-in-out infinite !important; }
html body .stApp [data-testid="stMain"] [class*="st-key-btn_prono_pro"] .stButton button { padding-right: 58px !important; }
html body .stApp [data-testid="stMain"] [class*="st-key-btn_prono_pro"] .stButton button::before {
  content: "PRO" !important; display: block !important; position: absolute; right: 12px; top: 50%; transform: translateY(-50%);
  padding: 2px 7px; border-radius: 999px; font-size: .62rem; font-weight: 800; letter-spacing: .08em; line-height: 1.4;
  background: linear-gradient(135deg, #F8E7AE, #E7BE62 45%, #B98A32) !important; color: #241A06; -webkit-text-fill-color: #241A06;
  width: auto !important; height: auto !important; -webkit-mask: none !important; mask: none !important; }

/* ═════════ Inicio: «Analizadores» (bajo Marcadores) y «Así acierta ScoreLine» (bajo Resumen de hoy) ═════════ */
html body .stApp :is(.st-key-sl_an_card, .st-key-sl_rd_card) {
  background: var(--sl-surface); border: 1px solid var(--sl-border); border-radius: var(--sl-r); box-shadow: var(--sl-shadow);
  padding: 16px 18px 18px; gap: 10px !important; }
html body .stApp :is(.st-key-sl_an_card, .st-key-sl_rd_card) [data-testid="stMarkdownContainer"] { margin-bottom: 0 !important; }
html body .stApp :is(.st-key-sl_an_card, .st-key-sl_rd_card) .dp-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px; }
html body .stApp :is(.st-key-sl_an_card, .st-key-sl_rd_card) .dp-kicker { display: inline-flex; align-items: center; gap: 6px; }
html body .an-titulo { font-size: 1.08rem !important; line-height: 1.25; }
html body .an-sub { margin: 4px 0 2px; font-size: .8rem; line-height: 1.45; color: var(--sl-muted); }
html body .an-gratis { font-size: .66rem; font-weight: 700; letter-spacing: .04em; padding: 3px 8px; border-radius: 999px;
  color: var(--sl-accent); background: var(--sl-accent-soft); }

/* Tarjetas de deporte: toda la tarjeta es el botón (el botón real va encima, invisible) */
html body .stApp [class*="st-key-sl_an_an-"] { position: relative; gap: 0 !important; }
html body .stApp [class*="st-key-sl_an_an-"] [data-testid="stElementContainer"]:has(.stButton) {
  position: absolute !important; inset: 0; z-index: 2; margin: 0 !important; width: 100% !important; height: 100% !important; }
html body .stApp [class*="st-key-sl_an_an-"] .stButton, html body .stApp [class*="st-key-sl_an_an-"] .stButton > button,
html body .stApp [class*="st-key-sl_an_an-"] [data-testid="stTooltipHoverTarget"] { width: 100% !important; height: 100% !important; }
html body .stApp [class*="st-key-sl_an_an-"] .stButton > button {
  opacity: 0 !important; min-height: 0 !important; padding: 0 !important; border: 0 !important; cursor: pointer; border-radius: 14px !important; }
html body .stApp [class*="st-key-sl_an_an-"] .stButton > button:focus-visible { opacity: 1 !important; background: transparent !important;
  outline: 2px solid var(--an-c) !important; outline-offset: 2px; }
html body .an-tile { --an-c: #F97316; --an-g: linear-gradient(135deg, #FDBA74, #F97316 45%, #C2410C); --an-soft: rgba(249, 115, 22, .10);
  position: relative; display: grid; grid-template-columns: 46px 1fr auto; grid-template-areas: "ico txt go" "ico meta go";
  align-items: center; column-gap: 12px; row-gap: 2px; padding: 12px 14px; border-radius: 14px; overflow: hidden;
  background: linear-gradient(100deg, var(--an-soft), transparent 70%), var(--sl-surface-2); border: 1px solid var(--sl-border);
  transition: transform .18s cubic-bezier(.22, 1, .36, 1), border-color .18s ease, box-shadow .18s ease; }
html body .an-tile.an-fut { --an-c: #10B981; --an-g: linear-gradient(135deg, #6EE7B7, #10B981 45%, #047857); --an-soft: rgba(16, 185, 129, .10); }
html body .an-tile.an-ten { --an-c: #65A30D; --an-g: linear-gradient(135deg, #ECFCCB, #A3E635 45%, #4D7C0F); --an-soft: rgba(132, 204, 22, .12); }
html body .an-ico { grid-area: ico; width: 46px; height: 46px; border-radius: 13px; display: grid; place-items: center; color: #FFFFFF;
  background: var(--an-g); box-shadow: 0 8px 18px -10px var(--an-c), inset 0 1px 0 rgba(255, 255, 255, .35); transition: transform .3s cubic-bezier(.2, .8, .2, 1); }
html body .an-ten .an-ico { color: #1A2E05; }
html body .an-txt { grid-area: txt; display: flex; flex-direction: column; min-width: 0; }
html body .an-txt b { font-size: .95rem; font-weight: 700; color: var(--sl-text); letter-spacing: -.01em; }
html body .an-txt small { font-size: .76rem; line-height: 1.35; color: var(--sl-muted); }
html body .an-meta { grid-area: meta; justify-self: start; font-size: .68rem; font-weight: 700; letter-spacing: .02em; padding: 2px 8px; border-radius: 999px;
  color: var(--sl-text-2); background: var(--sl-hover); }
html body .an-go { grid-area: go; width: 30px; height: 30px; border-radius: 50%; display: grid; place-items: center; color: var(--sl-muted);
  background: var(--sl-hover); transition: transform .18s ease, background .18s ease, color .18s ease; }
html body .stApp [class*="st-key-sl_an_an-"]:hover .an-tile { transform: translateY(-2px); border-color: var(--an-c);
  box-shadow: 0 14px 28px -18px var(--an-c); }
html body .stApp [class*="st-key-sl_an_an-"]:hover .an-ico { transform: rotate(-14deg) scale(1.05); }
html body .stApp [class*="st-key-sl_an_an-"]:hover .an-go { transform: translateX(3px); background: var(--an-c); color: #FFFFFF; }

/* Así acierta ScoreLine: barras por día (verde = cumplidos desde la base, índigo = fallados encima) */
html body .rd-cab { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
html body .rd-racha { flex: none; font-size: .72rem; font-weight: 700; padding: 4px 10px; border-radius: 999px; color: var(--sl-text);
  background: linear-gradient(135deg, rgba(251, 146, 60, .18), rgba(239, 68, 68, .12)); border: 1px solid rgba(251, 146, 60, .35); }
html body .rd-resumen { display: flex; align-items: baseline; gap: 8px; margin: 6px 0 2px; }
html body .rd-resumen b { font-size: 1.9rem; font-weight: 750; line-height: 1; letter-spacing: -.03em; color: var(--sl-text); font-variant-numeric: tabular-nums; }
html body .rd-resumen span { font-size: .8rem; color: var(--sl-muted); }
html body .rd-chart { display: flex; align-items: stretch; gap: 6px; height: 118px; margin: 10px 0 4px; padding-bottom: 2px;
  background: linear-gradient(var(--sl-border), var(--sl-border)) 0 calc(100% - 20px) / 100% 1px no-repeat; }
html body .rd-col { position: relative; flex: 1; display: flex; flex-direction: column; align-items: center; gap: 6px; cursor: default; outline: none; }
html body .rd-pila { flex: 1; width: 100%; display: flex; align-items: flex-end; justify-content: center; }
html body .rd-bar { width: min(22px, 70%); display: flex; flex-direction: column; gap: 2px; border-radius: 4px 4px 0 0; overflow: hidden;
  transition: filter .15s ease; }
html body .rd-bar i { display: block; min-height: 3px; }
html body .rd-ok { background: var(--sl-chart-ok); }
html body .rd-no { background: var(--sl-chart-no); }
html body .rd-vacia { height: 3px; background: var(--sl-border-strong); border-radius: 2px; }
html body .rd-lbl { font-size: .66rem; font-weight: 600; color: var(--sl-muted); line-height: 14px; }
html body .rd-col.es-hoy .rd-lbl { color: var(--sl-accent); }
html body .rd-col:is(:hover, :focus-visible) .rd-bar { filter: brightness(1.12); }
html body .rd-col::after { content: attr(data-tip); position: absolute; bottom: calc(100% + 6px); left: 50%; transform: translate(-50%, 4px);
  white-space: nowrap; pointer-events: none; opacity: 0; z-index: 3; padding: 5px 9px; border-radius: 8px; font-size: .72rem; font-weight: 600;
  color: var(--sl-text); background: var(--sl-ib-solid, var(--sl-surface)); border: 1px solid var(--sl-border-strong); box-shadow: var(--sl-shadow-md);
  transition: opacity .12s ease, transform .12s ease; }
html body .rd-col:first-child::after { left: 0; transform: translate(0, 4px); }
html body .rd-col:last-child::after { left: auto; right: 0; transform: translate(0, 4px); }
html body .rd-col:is(:hover, :focus-visible)::after { opacity: 1; transform: translate(-50%, 0); }
html body .rd-col:first-child:is(:hover, :focus-visible)::after, html body .rd-col:last-child:is(:hover, :focus-visible)::after { transform: none; }
html body .rd-leyenda { display: flex; gap: 14px; font-size: .72rem; color: var(--sl-muted); }
html body .rd-leyenda span { display: inline-flex; align-items: center; gap: 6px; }
html body .rd-leyenda i { width: 10px; height: 10px; border-radius: 3px; }
html body .rd-deps { margin-top: 10px; padding-top: 10px; border-top: 1px dashed var(--sl-border-strong); display: flex; flex-direction: column; gap: 8px; }
html body .rd-deps-t { font-size: .68rem; font-weight: 700; letter-spacing: .06em; text-transform: uppercase; color: var(--sl-muted); }
html body .rd-dep { display: grid; grid-template-columns: 78px 1fr auto; align-items: center; gap: 10px; }
html body .rd-dep-n { display: inline-flex; align-items: center; gap: 6px; font-size: .8rem; font-weight: 600; color: var(--sl-text-2); }
html body .rd-dep-n svg { color: var(--sl-muted); }
html body .rd-dep-track { height: 6px; border-radius: 999px; background: var(--sl-hover); overflow: hidden; }
html body .rd-dep-track i { display: block; height: 100%; border-radius: 999px; background: var(--sl-accent); }
html body .rd-dep-v { font-size: .74rem; color: var(--sl-muted); font-variant-numeric: tabular-nums; }
html body .rd-dep-v b { color: var(--sl-text); }
html body .sl-sr { position: absolute !important; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap; }
/* botón «Ver pronósticos destacados» */
@media (prefers-reduced-motion: reduce) { html body :is(.an-tile, .an-ico, .an-go, .rd-col::after) { transition: none !important; } }

/* ═════════ Inicio: en pantallas angostas «Partido del día» va antes que «Marcadores» ═════════ */
@media (max-width: 768px) {
  html body .stApp [class*="st-key-sl_paneles_inicio"] [data-testid="stHorizontalBlock"]:not([data-testid="stColumn"] [data-testid="stHorizontalBlock"]) > [data-testid="stColumn"]:nth-child(2) { order: -1; }
}
/* Anchos medianos: «Partido del día» a todo el ancho arriba; Marcadores y Resumen lado a lado debajo */
@media (min-width: 769px) and (max-width: 1280px) {
  html body .stApp [class*="st-key-sl_paneles_inicio"] [data-testid="stHorizontalBlock"]:not([data-testid="stColumn"] [data-testid="stHorizontalBlock"]) { flex-wrap: wrap !important; }
  html body .stApp [class*="st-key-sl_paneles_inicio"] [data-testid="stHorizontalBlock"]:not([data-testid="stColumn"] [data-testid="stHorizontalBlock"]) > [data-testid="stColumn"] { flex: 1 1 calc(50% - 1rem) !important; width: auto !important; min-width: 0 !important; }
  html body .stApp [class*="st-key-sl_paneles_inicio"] [data-testid="stHorizontalBlock"]:not([data-testid="stColumn"] [data-testid="stHorizontalBlock"]) > [data-testid="stColumn"]:nth-child(2) { order: -1; flex-basis: 100% !important; }
}

/* ═════════ Favoritos: «Tus deportes» + Personalizar en una fila flexible ═════════ */
html body .stApp [class*="st-key-sl_fav_prefs_fila"] { flex-direction: row !important; flex-wrap: wrap; align-items: center !important; justify-content: space-between;
  gap: 8px 12px !important; padding: 10px 12px !important; margin-bottom: 6px; border-radius: 14px;
  background: radial-gradient(120% 140% at 0% 0%, rgba(99, 102, 241, .12), transparent 60%), var(--sl-surface);
  border: 1px solid var(--sl-accent-line); }
html body .stApp [class*="st-key-sl_fav_prefs_fila"] > [data-testid="stElementContainer"] { width: auto !important; flex: 0 1 auto; min-width: 0; }
html body .sl-invita { font-size: .88rem; color: var(--sl-text-2); line-height: 1.45; }
html body .sl-invita b { color: var(--sl-text); font-weight: 650; }

/* ═════════ Botón principal dentro de diálogos (quedan fuera de stMain y un estilo global los dejaba en blanco) ═════════ */
html body [role="dialog"] .stButton > button[kind="primary"] { background: linear-gradient(135deg, #4F46E5, #7C3AED) !important;
  border: 0 !important; color: #FFFFFF !important; -webkit-text-fill-color: #FFFFFF !important; font-weight: 600 !important;
  box-shadow: 0 10px 22px -12px rgba(79, 70, 229, .8) !important; }
html body [role="dialog"] .stButton > button[kind="primary"] :is(p, span) { color: #FFFFFF !important; -webkit-text-fill-color: #FFFFFF !important; }
html body [role="dialog"] .stButton > button[kind="primary"]:hover { filter: brightness(1.06); }

/* ═════════ Centro en vivo: partido destacado con escudos grandes ═════════ */
@keyframes vh-pulso { 0%, 100% { opacity: 1; } 50% { opacity: .35; } }
html body .sl-vhero { position: relative; overflow: hidden; margin: 2px 0 16px; padding: 16px 18px 20px; border-radius: 16px;
  border: 1px solid var(--sl-accent-line);
  background: radial-gradient(120% 80% at 50% -25%, rgba(79, 70, 229, .15), transparent 62%), var(--sl-surface);
  box-shadow: 0 18px 38px -22px rgba(79, 70, 229, .6), 0 1px 2px rgba(9, 9, 11, .04); }
html body .sl-vhero::before { content: ""; position: absolute; inset: 0 0 auto 0; height: 3px; background: linear-gradient(90deg, #4F46E5, #8B5CF6, #4F46E5); }
html body .sl-vhero.is-in::before { background: linear-gradient(90deg, #DC2626, #F97316, #DC2626); }
html body .sl-vh-top { display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px; }
html body .sl-vh-kicker { display: inline-flex; align-items: center; gap: 6px; padding: 4px 10px; border-radius: 999px; font-size: .66rem;
  font-weight: 700; letter-spacing: .07em; text-transform: uppercase; color: #FFFFFF; background: var(--sl-accent);
  box-shadow: 0 4px 12px -4px rgba(79, 70, 229, .6); }
html body .sl-vh-kicker i { width: 6px; height: 6px; border-radius: 50%; background: #FDE68A; }
html body .sl-vhero.is-in .sl-vh-kicker { background: var(--sl-live); box-shadow: 0 4px 12px -4px rgba(220, 38, 38, .6); }
html body .sl-vhero.is-in .sl-vh-kicker i { background: #FFFFFF; animation: vh-pulso 1.4s ease-in-out infinite; }
html body .sl-vhero.is-post .sl-vh-kicker { background: var(--sl-text-2); box-shadow: none; }
html body .sl-vh-liga { font-size: .72rem; font-weight: 600; letter-spacing: .05em; color: var(--sl-muted); }
html body .sl-vh-grid { display: grid; grid-template-columns: 1fr auto 1fr; align-items: center; gap: 12px; }
html body .sl-vh-eq { display: flex; flex-direction: column; align-items: center; text-align: center; gap: 6px; min-width: 0; }
html body .sl-vh-escudo { width: 92px; height: 92px; border-radius: 50%; display: grid; place-items: center; background: #FFFFFF;
  box-shadow: 0 14px 28px -14px rgba(15, 23, 42, .4), 0 0 0 1px var(--sl-border), 0 0 0 6px rgba(79, 70, 229, .05);
  transition: transform .2s ease; }
html body .sl-vh-escudo img { width: 70px; height: 70px; object-fit: contain; }
html body .sl-vh-sigla { font-size: 1.2rem; font-weight: 800; color: var(--sl-accent); }
html body .sl-vh-eq b { font-size: 1.05rem; font-weight: 700; color: var(--sl-text); line-height: 1.2; }
html body .sl-vh-eq small { font-size: .74rem; color: var(--sl-muted); font-variant-numeric: tabular-nums; }
html body .sl-vh-eq.is-lead .sl-vh-escudo { transform: scale(1.06); box-shadow: 0 16px 30px -14px rgba(79, 70, 229, .55), 0 0 0 2px var(--sl-accent-line); }
html body .sl-vh-centro { display: flex; flex-direction: column; align-items: center; gap: 8px; text-align: center; }
html body .sl-vh-hora { padding: 6px 14px; border-radius: 999px; font-size: .9rem; font-weight: 700; color: var(--sl-accent);
  background: var(--sl-accent-soft); border: 1px solid var(--sl-accent-line); white-space: nowrap; }
html body .sl-vh-score { display: flex; align-items: center; gap: 10px; font-variant-numeric: tabular-nums; }
html body .sl-vh-score b { font-size: 2.3rem; font-weight: 800; letter-spacing: -.03em; color: var(--sl-faint); line-height: 1; }
html body .sl-vh-score b.is-lead { color: var(--sl-text); }
html body .sl-vh-score i { font-style: normal; color: var(--sl-faint); font-size: 1.2rem; }
html body .sl-vh-estado { font-size: .72rem; font-weight: 700; letter-spacing: .04em; color: var(--sl-muted); }
html body .sl-vhero.is-in .sl-vh-estado { color: var(--sl-live); }
html body .sl-vh-linea { font-size: .76rem; font-weight: 600; color: var(--sl-text-2); padding: 3px 10px; border-radius: 999px;
  background: var(--sl-surface-2); border: 1px solid var(--sl-border); white-space: nowrap; }
html body .sl-vh-prob { margin-top: 14px; }
html body .sl-vh-prob > div:first-child { display: flex; justify-content: space-between; font-size: .8rem; font-weight: 700; color: var(--sl-text);
  font-variant-numeric: tabular-nums; }
html body .sl-vh-prob .t { font-size: .68rem; font-weight: 500; color: var(--sl-muted); text-transform: uppercase; letter-spacing: .05em; }
html body .sl-vh-prob .bar { display: flex; gap: 2px; height: 8px; margin-top: 6px; border-radius: 999px; overflow: hidden; background: var(--sl-hover); }
html body .sl-vh-prob .bar i:first-child { background: var(--sl-border-strong); }
html body .sl-vh-prob .bar i:last-child { background: linear-gradient(90deg, #4F46E5, #7C3AED); }
@media (max-width: 640px) {
  html body .sl-vhero { padding: 14px 12px 16px; }
  html body .sl-vh-grid { gap: 6px; }
  html body .sl-vh-escudo { width: 68px; height: 68px; }
  html body .sl-vh-escudo img { width: 52px; height: 52px; }
  html body .sl-vh-eq b { font-size: .9rem; }
  html body .sl-vh-score b { font-size: 1.8rem; }
  html body .sl-vh-hora { font-size: .8rem; padding: 5px 10px; }
  html body .sl-vh-linea { font-size: .7rem; white-space: normal; }
}

/* ═════════ Centro en vivo: «Centro del partido» (una sola tarjeta: selector, enfrentamiento y análisis) ═════════ */
html body .stApp [class*="st-key-nba_panel_partido"] { position: relative; overflow: hidden; margin: 2px 0 16px; padding: 16px 16px 14px !important; gap: 10px !important;
  border-radius: 18px; border: 1px solid var(--sl-accent-line);
  background: radial-gradient(120% 55% at 50% -8%, rgba(79, 70, 229, .13), transparent 62%), var(--sl-surface);
  box-shadow: 0 18px 38px -22px rgba(79, 70, 229, .55), 0 1px 2px rgba(9, 9, 11, .04); }
html body .stApp [class*="st-key-nba_panel_partido"]::before { content: ""; position: absolute; inset: 0 0 auto 0; height: 3px; z-index: 1;
  background: linear-gradient(90deg, #4F46E5, #8B5CF6, #4F46E5); }
html body .stApp [class*="st-key-nba_panel_partido"]:has(.sl-vhero.is-in)::before { background: linear-gradient(90deg, #DC2626, #F97316, #DC2626); }
html body .stApp [class*="st-key-nba_panel_partido"] [data-baseweb="select"] > div { min-height: 42px; border-radius: 12px !important; border: 1px solid var(--sl-border) !important;
  background: rgba(255, 255, 255, .85) !important; font-weight: 600; font-size: .9rem; }
/* Streamlit pone margin-bottom:-1rem a cada bloque de texto (compensa el margen de los <p>). Nuestros bloques son
   HTML sin <p>: sin esto el siguiente elemento se sube y tapa la última línea. */
html body .stApp :is([class*="st-key-nba_panel_partido"], [class*="st-key-sl_fav_prefs_fila"], [class*="st-key-sl_vacio_inicio"],
  [class*="st-key-sl_ai_drawer"]) [data-testid="stMarkdownContainer"]:has(> div:last-child) { margin-bottom: 0 !important; }
/* el enfrentamiento se funde con el panel: sin borde, sombra ni fondo propios */
html body .stApp [class*="st-key-nba_panel_partido"] .sl-vhero { margin: 0; padding: 4px 0 2px; background: none; border: 0; border-radius: 0; box-shadow: none; overflow: visible; }
html body .stApp [class*="st-key-nba_panel_partido"] .sl-vhero::before { display: none; }
/* separación entre el enfrentamiento y el análisis */
html body .sl-pp-nota { display: flex; gap: 9px; align-items: flex-start; padding: 12px 2px 0; border-top: 1px dashed var(--sl-border-strong);
  font-size: .8rem; line-height: 1.45; color: var(--sl-muted); }
html body .sl-pp-nota span { flex: none; width: 18px; height: 18px; margin-top: 1px; border-radius: 50%; display: grid; place-items: center;
  background: var(--sl-accent-soft); color: var(--sl-accent); font-size: .7rem; font-weight: 800; font-style: italic; }
html body .sl-vh-kpis { padding-top: 12px; border-top: 1px dashed var(--sl-border-strong); }
html body .sl-vh-kpis > div { margin-top: 0 !important; padding-top: 0 !important; border-top: 0 !important; }
html body .stApp [class*="st-key-nba_panel_partido"] [data-testid="stExpander"] details { border-radius: 12px !important; background: var(--sl-surface) !important; }

/* ═════════ Cabecera de página (cabecera_html): En vivo, Rachas, Favoritos y Calendario ═════════
   El nombre de la página en Archivo expandido, con aire de rótulo de transmisión deportiva (sin cursivas ni degradados),
   y una línea de descripción en Inter. Lo único llamativo es esa tipografía; el resto es sobrio. */
html body .stApp .sl-cab { margin: 2px 0 16px; }
html body .stApp [data-testid="stMain"] .sl-cab h1 { display: flex !important; align-items: center; gap: 14px; margin: 0 !important;
  padding: 0 !important; border: 0 !important; background: none !important; animation: none !important; text-transform: none !important;
  font-family: 'Archivo', var(--sl-font) !important; font-stretch: 118%; font-weight: 700 !important;
  font-size: clamp(2rem, 1.5rem + 1.4vw, 2.65rem) !important; line-height: 1.04 !important; letter-spacing: -.03em !important;
  color: var(--sl-text) !important; -webkit-text-fill-color: var(--sl-text) !important; }
html body .stApp [data-testid="stMain"] .sl-cab h1::after { content: none !important; display: none !important; }
html body .stApp .sl-cab h1 :is([data-testid="stHeaderActionElements"], a) { display: none !important; }
html body .stApp [data-testid="stMain"] .sl-cab p { margin: 10px 0 0 !important; max-width: 62ch; font-size: .97rem !important;
  line-height: 1.5 !important; font-weight: 400 !important; color: var(--sl-muted) !important; -webkit-text-fill-color: var(--sl-muted) !important; }
/* En vivo: punto de directo fijo (marca la sección, no dice que haya partidos en juego). Streamlit envuelve el texto del
   título en [data-heading-text]: el punto va dentro, así que esa envoltura alinea texto y punto. */
html body .stApp .sl-cab h1 [data-heading-text] { display: inline-flex; align-items: center; gap: 16px; }
html body .stApp .sl-cab-vivo { display: inline-block; flex: none; width: 11px; height: 11px; margin-top: .12em; border-radius: 50%;
  background: var(--sl-live); box-shadow: 0 0 0 5px color-mix(in srgb, var(--sl-live) 18%, transparent); }
@media (max-width: 640px) {
  html body .stApp [data-testid="stMain"] .sl-cab h1 { font-stretch: 112%; }
  html body .stApp [data-testid="stMain"] .sl-cab p { font-size: .92rem !important; }
}

/* ═════════ Favoritos (favoritos_pagina.py): buscador con estrellas y «Siguiendo» ═════════
   Sobrio a propósito: tipografía, líneas finas y escudos reales; el único color es la estrella (ámbar). */

/* pestañas de deporte (Favoritos, Calendario, En vivo, Estadísticas y Rachas): texto con subrayado, sin cápsulas;
   la línea fina recorre todo el ancho y separa la cabecera del contenido */
html body .stApp :is(.st-key-fv_dep, .st-key-cal_dep, .st-key-vivo_dep, .st-key-herr_dep, .st-key-sim_vista), html body .stApp :is(.st-key-fv_dep, .st-key-cal_dep, .st-key-vivo_dep, .st-key-herr_dep, .st-key-sim_vista) [data-testid="stButtonGroup"] { width: 100% !important; }
html body .stApp :is(.st-key-fv_dep, .st-key-cal_dep, .st-key-vivo_dep, .st-key-herr_dep, .st-key-sim_vista) [role="radiogroup"] > button:focus-visible { outline: 2px solid var(--sl-accent) !important;
  outline-offset: 3px; border-radius: 4px !important; }
html body .stApp :is(.st-key-fv_dep, .st-key-cal_dep, .st-key-vivo_dep, .st-key-herr_dep, .st-key-sim_vista) [role="radiogroup"] { display: flex !important; gap: 28px !important; padding: 0 !important; background: none !important;
  border: 0 !important; border-bottom: 1px solid var(--sl-border) !important; border-radius: 0 !important; box-shadow: none !important; width: 100% !important; max-width: 100% !important; }
html body .stApp :is(.st-key-fv_dep, .st-key-cal_dep, .st-key-vivo_dep, .st-key-herr_dep, .st-key-sim_vista) [role="radiogroup"] > button { position: relative; display: inline-flex !important; align-items: center !important; gap: 8px !important;
  height: 44px !important; min-height: 44px !important; padding: 0 2px !important; margin: 0 0 -1px !important; border: 0 !important; border-radius: 0 !important;
  background: none !important; box-shadow: none !important; color: var(--sl-muted) !important; transition: color .15s ease !important; }
html body .stApp :is(.st-key-fv_dep, .st-key-cal_dep, .st-key-vivo_dep, .st-key-herr_dep, .st-key-sim_vista) [role="radiogroup"] > button :is(p, span, div) { color: inherit !important; -webkit-text-fill-color: inherit !important;
  font-size: .95rem !important; font-weight: 600 !important; margin: 0 !important; }
html body .stApp :is(.st-key-fv_dep, .st-key-cal_dep, .st-key-vivo_dep, .st-key-herr_dep, .st-key-sim_vista) [role="radiogroup"] > button::before { content: ""; width: 17px; height: 17px; flex: none; background: currentColor;
  -webkit-mask: var(--fv-ico) center / contain no-repeat; mask: var(--fv-ico) center / contain no-repeat; }
html body .stApp :is(.st-key-fv_dep, .st-key-cal_dep, .st-key-vivo_dep, .st-key-herr_dep, .st-key-sim_vista) [role="radiogroup"] > button:nth-child(1) { --fv-ico: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23000' stroke-width='1.9' stroke-linecap='round' stroke-linejoin='round'%3E%3Ccircle cx='12' cy='12' r='9'/%3E%3Cpath d='M12 7.5l3.8 2.8-1.4 4.4H9.6l-1.4-4.4z'/%3E%3Cpath d='M12 3v4.5M15.8 10.3l4.4-1.6M14.4 14.7l2.7 3.9M9.6 14.7l-2.7 3.9M8.2 10.3L3.8 8.7'/%3E%3C/svg%3E"); }
html body .stApp :is(.st-key-fv_dep, .st-key-cal_dep, .st-key-vivo_dep, .st-key-herr_dep, .st-key-sim_vista) [role="radiogroup"] > button:nth-child(2) { --fv-ico: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23000' stroke-width='1.9' stroke-linecap='round' stroke-linejoin='round'%3E%3Ccircle cx='12' cy='12' r='9'/%3E%3Cpath d='M3 12h18M12 3v18M5.7 5.7c3.4 3.4 3.4 9.2 0 12.6M18.3 5.7c-3.4 3.4-3.4 9.2 0 12.6'/%3E%3C/svg%3E"); }
html body .stApp :is(.st-key-fv_dep, .st-key-cal_dep, .st-key-vivo_dep, .st-key-herr_dep, .st-key-sim_vista) [role="radiogroup"] > button:nth-child(3) { --fv-ico: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23000' stroke-width='1.9' stroke-linecap='round' stroke-linejoin='round'%3E%3Ccircle cx='12' cy='12' r='9'/%3E%3Cpath d='M5.6 5.6a9 9 0 0 1 0 12.8M18.4 5.6a9 9 0 0 0 0 12.8'/%3E%3C/svg%3E"); }
/* Simulaciones IA: «Simulaciones» y «Analizador de partidos» van con el mismo subrayado, sin ícono de deporte */
html body .stApp .st-key-sim_vista [role="radiogroup"] > button::before { content: none !important; display: none !important; }
html body .stApp .st-key-sim_vista { margin-bottom: 6px; }
/* Favoritos tiene «Todos» primero: cuadrícula para «Todos» y los íconos de deporte corridos un lugar */
html body .stApp .st-key-fv_dep [role="radiogroup"] > button:nth-child(1) { --fv-ico: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23000' stroke-width='1.9' stroke-linecap='round' stroke-linejoin='round'%3E%3Crect x='4' y='4' width='7' height='7' rx='1.5'/%3E%3Crect x='13' y='4' width='7' height='7' rx='1.5'/%3E%3Crect x='4' y='13' width='7' height='7' rx='1.5'/%3E%3Crect x='13' y='13' width='7' height='7' rx='1.5'/%3E%3C/svg%3E"); }
html body .stApp .st-key-fv_dep [role="radiogroup"] > button:nth-child(2) { --fv-ico: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23000' stroke-width='1.9' stroke-linecap='round' stroke-linejoin='round'%3E%3Ccircle cx='12' cy='12' r='9'/%3E%3Cpath d='M12 7.5l3.8 2.8-1.4 4.4H9.6l-1.4-4.4z'/%3E%3Cpath d='M12 3v4.5M15.8 10.3l4.4-1.6M14.4 14.7l2.7 3.9M9.6 14.7l-2.7 3.9M8.2 10.3L3.8 8.7'/%3E%3C/svg%3E"); }
html body .stApp .st-key-fv_dep [role="radiogroup"] > button:nth-child(3) { --fv-ico: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23000' stroke-width='1.9' stroke-linecap='round' stroke-linejoin='round'%3E%3Ccircle cx='12' cy='12' r='9'/%3E%3Cpath d='M3 12h18M12 3v18M5.7 5.7c3.4 3.4 3.4 9.2 0 12.6M18.3 5.7c-3.4 3.4-3.4 9.2 0 12.6'/%3E%3C/svg%3E"); }
html body .stApp .st-key-fv_dep [role="radiogroup"] > button:nth-child(4) { --fv-ico: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23000' stroke-width='1.9' stroke-linecap='round' stroke-linejoin='round'%3E%3Ccircle cx='12' cy='12' r='9'/%3E%3Cpath d='M5.6 5.6a9 9 0 0 1 0 12.8M18.4 5.6a9 9 0 0 0 0 12.8'/%3E%3C/svg%3E"); }
html body .stApp :is(.st-key-fv_dep, .st-key-cal_dep, .st-key-vivo_dep, .st-key-herr_dep, .st-key-sim_vista) [role="radiogroup"] > button:hover { color: var(--sl-text) !important; background: none !important; }
html body .stApp :is(.st-key-fv_dep, .st-key-cal_dep, .st-key-vivo_dep, .st-key-herr_dep, .st-key-sim_vista) [role="radiogroup"] > button:is([aria-checked="true"], [data-selected="true"]) { color: var(--sl-text) !important;
  box-shadow: inset 0 -2px 0 var(--sl-text) !important; background: none !important; }
html body .stApp :is(.st-key-fv_dep, .st-key-cal_dep, .st-key-vivo_dep, .st-key-herr_dep, .st-key-sim_vista) [role="radiogroup"] > button::after { content: none !important; display: none !important; }

/* buscador */
html body .stApp .st-key-fv_q [data-testid="stTextInputRootElement"] { height: 50px !important; border-radius: 12px !important; border: 1px solid var(--sl-border-strong) !important;
  background: var(--sl-surface) !important; box-shadow: none !important; transition: border-color .15s ease; }
html body .stApp .st-key-fv_q:focus-within [data-testid="stTextInputRootElement"] { border-color: var(--sl-text-2) !important; }
html body .stApp .st-key-fv_q input { font-size: .98rem !important; color: var(--sl-text) !important; -webkit-text-fill-color: var(--sl-text) !important; background: transparent !important; }
html body .stApp .st-key-fv_q [data-testid="stTextInputIcon"] [data-testid="stIconMaterial"] { color: var(--sl-muted) !important; font-size: 1.3rem !important; }

/* tarjetas: resultados y «Siguiendo» */
html body .stApp :is(.st-key-fv_resultados, .st-key-fv_panel, .st-key-cal_lista, .st-key-cal_panel) { background: var(--sl-surface); border: 1px solid var(--sl-border); border-radius: 14px;
  padding: 6px 0 8px; gap: 0 !important; box-shadow: none; }
html body .stApp :is(.st-key-fv_resultados, .st-key-fv_panel, .st-key-cal_lista, .st-key-cal_panel) [data-testid="stMarkdownContainer"] { margin-bottom: 0 !important; }
html body .fv-rotulo { padding: 12px 18px 8px; font-size: .72rem; font-weight: 600; letter-spacing: .08em; text-transform: uppercase; color: var(--sl-muted); }
html body .fv-nota { margin: 0; padding: 10px 18px 12px; font-size: .84rem; line-height: 1.5; color: var(--sl-muted); }
html body .fv-nota.fv-error { color: var(--sl-loss); }
html body .fv-panel-cab { display: flex; align-items: baseline; justify-content: space-between; padding: 12px 18px 6px; }
html body .fv-panel-cab b { font-size: 1.02rem; font-weight: 700; color: var(--sl-text); letter-spacing: -.01em; }
html body .fv-panel-cab span { font-size: .82rem; font-weight: 600; color: var(--sl-muted); font-variant-numeric: tabular-nums; }
html body .fv-grupo { display: flex; align-items: center; gap: 8px; padding: 16px 18px 6px; font-size: .72rem; font-weight: 600; letter-spacing: .08em;
  text-transform: uppercase; color: var(--sl-muted); }
html body .fv-grupo i { font-style: normal; font-variant-numeric: tabular-nums; color: var(--sl-faint); }
html body .fv-grupo::after { content: ""; flex: 1; height: 1px; background: var(--sl-border); }

/* filas: escudo o foto, nombre, subtítulo y estrella */
html body .stApp [class*="st-key-fv_fila_"] { flex-wrap: nowrap !important; align-items: center !important; gap: 8px !important;
  padding: 6px 10px 6px 18px; border-top: 1px solid var(--sl-border); transition: background-color .12s ease; }
html body .stApp [class*="st-key-fv_fila_"]:hover { background: var(--sl-hover); }
html body .stApp [class*="st-key-fv_fila_"] > [data-testid="stElementContainer"]:first-child { flex: 1 1 auto !important; min-width: 0 !important; width: auto !important; }
html body .stApp [class*="st-key-fv_fila_"] > [data-testid="stElementContainer"]:last-child { flex: 0 0 auto !important; width: auto !important; }
html body .fv-fila { display: flex; align-items: center; gap: 12px; min-width: 0; }
html body .fv-img { flex: none; width: 36px; height: 36px; border-radius: 8px; display: grid; place-items: center; overflow: hidden;
  background: var(--sl-surface-2); border: 1px solid var(--sl-border); }
html body .fv-img img { width: 26px; height: 26px; object-fit: contain; }
html body .fv-img.es-persona { border-radius: 50%; }
html body .fv-img.es-persona img { width: 100%; height: 100%; object-fit: cover; object-position: top; }
html body .fv-img span { font-size: .74rem; font-weight: 700; color: var(--sl-muted); }
html body .fv-txt { display: flex; flex-direction: column; min-width: 0; }
html body .fv-txt b { font-size: .92rem; font-weight: 600; color: var(--sl-text); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
html body .fv-txt small { font-size: .76rem; color: var(--sl-muted); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
html body .st-key-fv_panel .fv-img { width: 30px; height: 30px; }
html body .st-key-fv_panel .fv-img img { width: 22px; height: 22px; }
html body .st-key-fv_panel .fv-img.es-persona img { width: 100%; height: 100%; }

/* estrella: gris sin marcar, ámbar marcada; el texto del botón queda solo para lectores de pantalla */
html body .stApp :is([class*="st-key-fv_no_"], [class*="st-key-fv_si_"]) .stButton > button {
  position: relative; width: 38px !important; height: 38px !important; min-height: 38px !important; padding: 0 !important; border-radius: 50% !important;
  border: 0 !important; background: transparent !important; box-shadow: none !important; transition: background-color .12s ease, transform .12s ease !important; }
html body .stApp :is([class*="st-key-fv_no_"], [class*="st-key-fv_si_"]) .stButton > button > div { position: absolute !important; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); }
html body .stApp :is([class*="st-key-fv_no_"], [class*="st-key-fv_si_"]) .stButton > button::before { content: "" !important; display: block !important; position: absolute; inset: 0; margin: auto;
  width: 21px; height: 21px; -webkit-mask: var(--fv-estrella) center / contain no-repeat; mask: var(--fv-estrella) center / contain no-repeat; }
html body .stApp :is([class*="st-key-fv_no_"], [class*="st-key-fv_si_"]) .stButton > button::after { content: none !important; display: none !important; }
html body .stApp [class*="st-key-fv_no_"] .stButton > button::before { --fv-estrella: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Cpath d='M12 3.6l2.6 5.3 5.8.8-4.2 4.1 1 5.8L12 16.9l-5.2 2.7 1-5.8L3.6 9.7l5.8-.8z' fill='none' stroke='%23000' stroke-width='1.7' stroke-linejoin='round'/%3E%3C/svg%3E"); background: var(--sl-faint); }
html body .stApp [class*="st-key-fv_no_"] .stButton > button:hover::before { background: #E0A400; }
html body .stApp [class*="st-key-fv_si_"] .stButton > button::before { --fv-estrella: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Cpath d='M12 3.6l2.6 5.3 5.8.8-4.2 4.1 1 5.8L12 16.9l-5.2 2.7 1-5.8L3.6 9.7l5.8-.8z' fill='%23000'/%3E%3C/svg%3E"); background: #F2B705; animation: fv-estrella .32s cubic-bezier(.3, 1.6, .5, 1); }
html body .stApp :is([class*="st-key-fv_no_"], [class*="st-key-fv_si_"]) .stButton > button:hover { background: var(--sl-hover) !important; }
html body .stApp :is([class*="st-key-fv_no_"], [class*="st-key-fv_si_"]) .stButton > button:active { transform: scale(.9); }
html body .stApp :is([class*="st-key-fv_no_"], [class*="st-key-fv_si_"]) .stButton > button:focus-visible { outline: 2px solid var(--sl-text-2) !important; outline-offset: 1px; }
@keyframes fv-estrella { 0% { transform: scale(.6); } 100% { transform: scale(1); } }
@media (prefers-reduced-motion: reduce) { html body .stApp [class*="st-key-fv_si_"] .stButton > button::before { animation: none; } }

/* ═════════ Calendario (calendario.py): semana, tira de días, ligas, partidos del día y «De tus favoritos» ═════════
   Mismo lenguaje que Favoritos (pestañas, tarjetas y textos de arriba): superficies, líneas finas y escudos reales.
   El ámbar marca solo lo que sigues; el índigo, el día elegido. Todo con variables --sl-*: vale en claro y en oscuro. */
html body .stApp .st-key-cal_nav { flex-wrap: nowrap !important; gap: 6px !important; margin-top: 4px; }
html body .stApp .st-key-cal_nav > [data-testid="stElementContainer"] { width: auto !important; flex: 0 0 auto !important; }
html body .stApp .st-key-cal_nav > [data-testid="stElementContainer"]:has(.cal-rango) { flex: 1 1 auto !important; min-width: 0 !important; }
html body .cal-rango { font-size: 1.02rem; font-weight: 650; color: var(--sl-text); letter-spacing: -.01em; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
html body .stApp :is(.st-key-cal_prev, .st-key-cal_next, .st-key-cal_hoy) .stButton > button { height: 36px !important; min-height: 36px !important;
  border-radius: 10px !important; box-shadow: none !important; }
html body .stApp :is(.st-key-cal_prev, .st-key-cal_next) .stButton > button { width: 36px !important; min-width: 36px !important; padding: 0 !important; }
html body .stApp :is(.st-key-cal_prev, .st-key-cal_next) .stButton > button [data-testid="stMarkdownContainer"] {
  position: absolute !important; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); }
html body .stApp .st-key-cal_hoy .stButton > button { padding: 0 14px !important; }
html body .stApp .st-key-cal_hoy .stButton > button p { font-size: .86rem !important; font-weight: 600 !important; }

/* tira de días: «lun / 30 / 12» en cada casilla; ★ arriba a la derecha si juega algo que sigues */
html body .stApp [class*="st-key-cal_dia_"], html body .stApp [class*="st-key-cal_dia_"] [data-testid="stButtonGroup"] { width: 100% !important; }
html body .stApp [class*="st-key-cal_dia_"] [role="radiogroup"] { display: flex !important; flex-wrap: nowrap !important; gap: 6px !important;
  width: 100% !important; max-width: 100% !important; padding: 0 !important; background: none !important; border: 0 !important;
  box-shadow: none !important; overflow-x: auto; scrollbar-width: none; }
html body .stApp [class*="st-key-cal_dia_"] [role="radiogroup"] > button { position: relative; flex: 1 1 0 !important; min-width: 48px !important;
  height: auto !important; min-height: 0 !important; padding: 9px 2px 8px !important; margin: 0 !important; border-radius: 12px !important;
  border: 1px solid var(--sl-border) !important; background: var(--sl-surface) !important; box-shadow: none !important;
  transition: border-color .12s ease, background-color .12s ease !important; }
html body .stApp [class*="st-key-cal_dia_"] [role="radiogroup"] > button:hover { border-color: var(--sl-border-strong) !important; background: var(--sl-hover) !important; }
html body .stApp [class*="st-key-cal_dia_"] [role="radiogroup"] > button p { display: flex !important; flex-direction: column; align-items: center; gap: 1px;
  margin: 0 !important; font-size: .66rem !important; font-weight: 600 !important; letter-spacing: .08em; text-transform: uppercase;
  line-height: 1.25 !important; color: var(--sl-muted) !important; -webkit-text-fill-color: var(--sl-muted) !important; }
html body .stApp [class*="st-key-cal_dia_"] [role="radiogroup"] > button strong { font-size: 1.22rem; font-weight: 700; letter-spacing: -.02em;
  text-transform: none; color: var(--sl-text) !important; -webkit-text-fill-color: var(--sl-text) !important; font-variant-numeric: tabular-nums; }
html body .stApp [class*="st-key-cal_dia_"] [role="radiogroup"] > button em { font-style: normal; font-size: .7rem; font-weight: 500; letter-spacing: 0;
  color: var(--sl-faint) !important; -webkit-text-fill-color: var(--sl-faint) !important; font-variant-numeric: tabular-nums; }
html body .stApp [class*="st-key-cal_dia_"] [role="radiogroup"] { padding: 7px 7px 1px 0 !important; }   /* sitio para la insignia ★ */
html body .stApp [class*="st-key-cal_dia_"] [role="radiogroup"] > button { overflow: visible !important; }
html body .stApp [class*="st-key-cal_dia_"] [role="radiogroup"] > button code { position: absolute; top: -7px; right: -7px; width: 18px; height: 18px;
  display: grid; place-items: center; padding: 0 !important; border: 0 !important; border-radius: 50%; background: #F2B705 !important;
  box-shadow: 0 0 0 2px var(--sl-bg); font-family: inherit !important; font-size: .6rem !important; line-height: 1;
  color: #FFFFFF !important; -webkit-text-fill-color: #FFFFFF !important; }
html body .stApp [class*="st-key-cal_dia_"] [role="radiogroup"] > button:is([aria-checked="true"], [data-selected="true"]) {
  background: var(--sl-accent-soft) !important; border-color: var(--sl-accent) !important; box-shadow: inset 0 0 0 1px var(--sl-accent) !important; }
html body .stApp [class*="st-key-cal_dia_"] [role="radiogroup"] > button:is([aria-checked="true"], [data-selected="true"]) :is(p, strong) {
  color: var(--sl-accent) !important; -webkit-text-fill-color: var(--sl-accent) !important; }
html body .stApp [class*="st-key-cal_dia_"] [role="radiogroup"] > button::after { content: none !important; display: none !important; }

/* ligas de la semana */
html body .stApp .st-key-cal_liga [data-testid="stButtonGroup"] { flex-wrap: wrap; gap: 6px; }
html body .stApp .st-key-cal_liga [data-testid="stButtonGroup"] button { min-height: 30px !important; height: 30px !important; padding: 0 12px !important;
  border-radius: 999px !important; }
html body .stApp .st-key-cal_liga [data-testid="stButtonGroup"] button p { font-size: .8rem !important; font-weight: 550 !important; }

/* partidos del día, agrupados por liga o torneo */
html body .cal-dia-cab { display: flex; align-items: baseline; justify-content: space-between; gap: 12px; padding: 12px 18px 2px; }
html body .cal-dia-cab b { font-size: 1.02rem; font-weight: 700; color: var(--sl-text); letter-spacing: -.01em; }
html body .cal-dia-cab span { font-size: .82rem; font-weight: 600; color: var(--sl-muted); font-variant-numeric: tabular-nums; white-space: nowrap; }
html body .cal-grupo { display: flex; align-items: center; gap: 8px; padding: 16px 18px 6px; font-size: .72rem; font-weight: 600; letter-spacing: .08em;
  text-transform: uppercase; color: var(--sl-muted); }
html body .cal-grupo img { flex: none; width: 18px; height: 18px; object-fit: contain; }
html body .cal-grupo i { font-style: normal; font-variant-numeric: tabular-nums; color: var(--sl-faint); }
html body .cal-grupo::after { content: ""; flex: 1; height: 1px; background: var(--sl-border); }
html body .cal-tour { flex: none; padding: 1px 6px; border-radius: 5px; font-size: .62rem; font-weight: 700; letter-spacing: .06em; text-transform: uppercase;
  color: var(--sl-text-2); background: var(--sl-hover); border: 1px solid var(--sl-border); }
html body .cal-p { position: relative; display: flex; align-items: center; gap: 14px; padding: 9px 18px; border-top: 1px solid var(--sl-border);
  transition: background-color .12s ease; }
html body .cal-p:hover { background: var(--sl-hover); }
html body .cal-p.es-fav { background: linear-gradient(90deg, rgba(242, 183, 5, .11), transparent 60%); }
html body .cal-p.es-fav::before { content: ""; position: absolute; left: 0; top: 7px; bottom: 7px; width: 3px; border-radius: 0 3px 3px 0; background: #F2B705; }
html body .cal-h { flex: none; width: 60px; display: flex; flex-direction: column; gap: 2px; font-size: .84rem; font-weight: 600; line-height: 1.2;
  color: var(--sl-text-2); font-variant-numeric: tabular-nums; }
html body .cal-h small { font-size: .68rem; font-weight: 500; color: var(--sl-muted); }
html body .cal-p.es-vivo .cal-h { color: var(--sl-live); }
html body .cal-p.es-final .cal-h { color: var(--sl-muted); font-weight: 500; }
html body .cal-sinhora { font-size: .68rem; font-weight: 500; color: var(--sl-muted); }
html body .cal-largo { font-size: .7rem; font-weight: 600; letter-spacing: -.01em; }
html body .cal-eqs { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 5px; }
html body .cal-eq { display: flex; align-items: center; gap: 10px; min-width: 0; }
html body .cal-eq b { min-width: 0; font-size: .9rem; font-weight: 550; color: var(--sl-text); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
html body .cal-eq.gana b { font-weight: 700; }
html body .cal-eq.pierde b { color: var(--sl-muted); }
html body .cal-eq em { flex: none; font-style: normal; font-size: .78rem; color: #F2B705; }
html body .cal-img { flex: none; width: 22px; height: 22px; display: grid; place-items: center; }
html body .cal-img img { width: 22px; height: 22px; object-fit: contain; }
html body .cal-img > span { width: 22px; height: 22px; border-radius: 6px; display: grid; place-items: center; font-size: .56rem; font-weight: 700;
  color: var(--sl-muted); background: var(--sl-surface-2); border: 1px solid var(--sl-border); }
html body .cal-img.es-bandera img { width: 20px; height: 14px; object-fit: cover; border-radius: 2px; box-shadow: 0 0 0 1px var(--sl-border); }
html body .cal-sc { flex: none; margin-left: auto; display: flex; gap: 10px; }
html body .cal-sc i { min-width: 12px; font-style: normal; text-align: right; font-size: .92rem; font-weight: 700; color: var(--sl-text); font-variant-numeric: tabular-nums; }
html body .cal-sc sup { margin-left: 1px; font-size: .6rem; font-weight: 600; color: var(--sl-muted); }
html body .cal-eq.pierde .cal-sc i { color: var(--sl-muted); font-weight: 600; }
html body .cal-p.es-vivo .cal-sc i { color: var(--sl-live); }
html body .cal-nota { margin: 0; padding: 9px 18px 12px; font-size: .84rem; color: var(--sl-muted); border-top: 1px solid var(--sl-border); }
html body .cal-vacio { display: flex; flex-direction: column; gap: 4px; padding: 26px 18px 24px; text-align: center; border-top: 1px solid var(--sl-border); margin-top: 10px; }
html body .cal-vacio b { font-size: .95rem; font-weight: 600; color: var(--sl-text); }
html body .cal-vacio span { font-size: .84rem; color: var(--sl-muted); }
html body .cal-torneo { display: flex; align-items: center; gap: 10px; padding: 10px 18px; border-top: 1px solid var(--sl-border); }
html body .cal-torneo b { flex: 1; min-width: 0; font-size: .9rem; font-weight: 600; color: var(--sl-text); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
html body .cal-torneo small { flex: none; font-size: .8rem; color: var(--sl-muted); font-variant-numeric: tabular-nums; }

/* «De tus favoritos»: fecha en una casilla, partido, hora y liga, a quién sigues ahí y la flecha que salta a ese día */
html body .stApp [class*="st-key-cal_fv_"] { flex-wrap: nowrap !important; align-items: center !important; gap: 6px !important;
  padding: 8px 8px 8px 16px; border-top: 1px solid var(--sl-border); transition: background-color .12s ease; }
html body .stApp [class*="st-key-cal_fv_"]:hover { background: var(--sl-hover); }
html body .stApp [class*="st-key-cal_fv_"] > [data-testid="stElementContainer"]:first-child { flex: 1 1 auto !important; min-width: 0 !important; width: auto !important; }
html body .stApp [class*="st-key-cal_fv_"] > [data-testid="stElementContainer"]:last-child { flex: 0 0 auto !important; width: auto !important; }
html body .cal-fv { display: flex; align-items: center; gap: 12px; min-width: 0; }
html body .cal-fv-dia { flex: none; width: 42px; padding: 4px 0 5px; border-radius: 10px; display: flex; flex-direction: column; align-items: center;
  line-height: 1.15; background: var(--sl-surface-2); border: 1px solid var(--sl-border); }
html body .cal-fv-dia small { font-size: .58rem; font-weight: 600; letter-spacing: .08em; text-transform: uppercase; color: var(--sl-muted); }
html body .cal-fv-dia b { font-size: 1.02rem; font-weight: 700; color: var(--sl-text); font-variant-numeric: tabular-nums; }
html body .cal-fv-dia.es-hoy { background: var(--sl-accent-soft); border-color: var(--sl-accent-line); }
html body .cal-fv-dia.es-hoy :is(small, b) { color: var(--sl-accent); }
html body .cal-fv-txt { display: flex; flex-direction: column; gap: 1px; min-width: 0; }
html body .cal-fv-txt b { font-size: .88rem; font-weight: 600; color: var(--sl-text); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
html body .cal-fv-txt b i { margin: 0 2px; font-style: normal; font-weight: 500; color: var(--sl-faint); }
html body .cal-fv-txt small { font-size: .76rem; color: var(--sl-muted); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
html body .cal-fv-txt small.cal-fv-por { color: var(--sl-warn); font-weight: 500; }
html body .cal-fv-vivo { color: var(--sl-live); font-weight: 600; }
html body .stApp [class*="st-key-cal_ver_"] .stButton > button { width: 34px !important; height: 34px !important; min-height: 34px !important; padding: 0 !important;
  border-radius: 50% !important; border: 0 !important; background: transparent !important; box-shadow: none !important; color: var(--sl-muted) !important; }
html body .stApp [class*="st-key-cal_ver_"] .stButton > button:hover { background: var(--sl-hover) !important; color: var(--sl-text) !important; }
html body .stApp [class*="st-key-cal_ver_"] .stButton > button [data-testid="stMarkdownContainer"] {
  position: absolute !important; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); }
html body .stApp .st-key-cal_ir_fav { padding: 0 18px 12px; }
@media (max-width: 640px) {
  html body .stApp [class*="st-key-cal_dia_"] [role="radiogroup"] { gap: 4px !important; }
  html body .stApp [class*="st-key-cal_dia_"] [role="radiogroup"] > button { min-width: 42px !important; padding: 8px 0 7px !important; border-radius: 10px !important; }
  html body .cal-p { gap: 10px; padding: 9px 12px; }
  html body .cal-h { width: 50px; }
}

/* ═════════ En vivo (en_vivo.py): resumen por deporte y una tarjeta por deporte con sus partidos en juego ═════════
   Las filas son las del Calendario (cal-p); el rojo de directo (--sl-live) es el único color fuerte. */
html body .ev-resumen { display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 12px 20px; margin: 2px 0 14px; }
html body .ev-chips { display: flex; flex-wrap: wrap; gap: 8px; }
html body .stApp a.ev-chip { display: inline-flex; align-items: center; gap: 8px; padding: 7px 10px 7px 12px; border-radius: 999px;
  border: 1px solid var(--sl-border); background: var(--sl-surface); color: var(--sl-text-2) !important; text-decoration: none !important;
  font-size: .86rem; transition: background-color .12s ease, border-color .12s ease; }
html body .stApp a.ev-chip:hover { background: var(--sl-hover); border-color: var(--sl-border-strong, var(--sl-border)); }
html body .ev-chip svg { flex: none; color: var(--sl-muted); }
html body .ev-chip b { font-weight: 600; color: var(--sl-text); }
html body .ev-chip span { min-width: 24px; padding: 1px 7px; border-radius: 999px; text-align: center; font-size: .76rem; font-weight: 700;
  font-variant-numeric: tabular-nums; color: var(--sl-muted); background: var(--sl-surface-2); }
html body .ev-chip.hay span { color: #FFFFFF; background: var(--sl-live); }
html body .ev-act { display: flex; flex-direction: column; align-items: flex-end; gap: 2px; text-align: right; }
html body .ev-act b { font-size: .9rem; font-weight: 600; color: var(--sl-text); }
html body .ev-act span { font-size: .76rem; color: var(--sl-muted); font-variant-numeric: tabular-nums; }
html body .stApp [class*="st-key-ev_sec_"] { background: var(--sl-surface); border: 1px solid var(--sl-border); border-radius: 14px;
  padding: 4px 0 8px; gap: 0 !important; margin-bottom: 14px; }
html body .stApp [class*="st-key-ev_sec_"] [data-testid="stMarkdownContainer"] { margin-bottom: 0 !important; }
html body .ev-cab { display: flex; align-items: center; gap: 10px; padding: 14px 18px 4px; scroll-margin-top: 90px; }
html body .ev-cab svg { flex: none; color: var(--sl-text-2); }
html body .ev-cab b { font-size: 1.05rem; font-weight: 700; letter-spacing: -.01em; color: var(--sl-text); }
html body .ev-pill { display: inline-flex; align-items: center; gap: 6px; margin-left: auto; padding: 3px 10px; border-radius: 999px;
  font-size: .74rem; font-weight: 700; color: var(--sl-live); background: color-mix(in srgb, var(--sl-live) 11%, transparent); }
html body .ev-pill i { width: 7px; height: 7px; border-radius: 50%; background: currentColor; animation: ev-late 1.6s ease-in-out infinite; }
html body .ev-pill.apagada { color: var(--sl-muted); background: var(--sl-surface-2); font-weight: 600; }
@keyframes ev-late { 0%, 100% { opacity: 1; } 50% { opacity: .35; } }
@media (prefers-reduced-motion: reduce) { html body .ev-pill i { animation: none; } }
@media (max-width: 640px) { html body .ev-act { align-items: flex-start; text-align: left; } }

/* ═════════ Opiniones (opiniones_pagina.py): nota promedio, formulario y tarjetas ═════════
   Mismas superficies que Favoritos y Calendario; el ámbar de las estrellas es el único color fuerte. */
html body { --op-amber: #F59E0B; --op-star: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Cpath d='M12 2.6l2.85 6.1 6.65.75-4.95 4.55 1.35 6.6L12 17.3l-5.9 3.3 1.35-6.6L2.5 9.45l6.65-.75z'/%3E%3C/svg%3E"); }
html body .stApp :is(.st-key-op_resumen, .st-key-op_form) { background: var(--sl-surface); border: 1px solid var(--sl-border); border-radius: 14px;
  box-shadow: var(--sl-shadow); padding: 18px 20px !important; gap: 10px !important; }
html body .stApp .st-key-op_form { margin-top: 14px; }
html body .stApp :is(.st-key-op_resumen, .st-key-op_form, [class*="st-key-op_it_"]) [data-testid="stMarkdownContainer"] { margin-bottom: 0 !important; }
/* estrellas: una tira de 5 con la parte llena en ámbar (--p = % lleno) */
html body .op-est { display: inline-block; flex: none; width: 90px; height: 18px; vertical-align: middle;
  background: linear-gradient(90deg, var(--op-amber) var(--p), var(--sl-border-strong) var(--p));
  -webkit-mask: var(--op-star) left center / 18px 18px repeat-x; mask: var(--op-star) left center / 18px 18px repeat-x; }
html body .op-est.es-grande { width: 120px; height: 24px; -webkit-mask-size: 24px 24px; mask-size: 24px 24px; }
/* resumen */
html body .op-res { display: flex; align-items: center; gap: 22px; }
html body .op-res-nota { display: flex; flex-direction: column; align-items: center; gap: 6px; flex: none; min-width: 124px; }
html body .op-res-nota b { font-size: 3rem; line-height: 1; font-weight: 800; letter-spacing: -.03em; color: var(--sl-text); font-variant-numeric: tabular-nums; }
html body .op-res-nota small { font-size: .8rem; color: var(--sl-muted); }
html body .op-barras { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 6px; }
html body .op-barra { display: grid; grid-template-columns: 12px 1fr 26px; align-items: center; gap: 10px; font-size: .8rem; color: var(--sl-muted); font-variant-numeric: tabular-nums; }
html body .op-barra span { font-weight: 600; color: var(--sl-text-2); text-align: center; }
html body .op-barra i { height: 8px; border-radius: 999px; background: linear-gradient(90deg, var(--op-amber) var(--p), var(--sl-hover) var(--p)); }
html body .op-barra em { font-style: normal; text-align: right; }
/* formulario */
html body .op-form-cab { display: flex; flex-direction: column; gap: 3px; }
html body .op-form-cab b { font-size: 1.02rem; font-weight: 700; color: var(--sl-text); letter-spacing: -.01em; }
html body .op-form-cab span { font-size: .84rem; line-height: 1.45; color: var(--sl-muted); }
html body .op-form-rot { margin-top: 4px; font-size: .72rem; font-weight: 600; letter-spacing: .08em; text-transform: uppercase; color: var(--sl-muted); }
html body .stApp .st-key-op_estrellas button [data-testid="stIconMaterial"] { font-size: 1.9rem !important; }
html body .stApp .st-key-op_estrellas button { padding: 2px !important; }
html body .stApp .st-key-op_estrellas button[aria-checked="true"] [data-testid="stIconMaterial"],
html body .stApp .st-key-op_estrellas button:has(~ button[aria-checked="true"]) [data-testid="stIconMaterial"] { color: var(--op-amber) !important; }
html body .stApp .st-key-op_texto textarea { font-size: .9rem !important; line-height: 1.5 !important; }
html body .op-confirma { margin: 0 0 8px; font-size: .86rem; line-height: 1.45; color: var(--sl-text-2); }
/* lista */
html body .stApp .st-key-op_barra_lista { flex-wrap: wrap !important; justify-content: space-between !important; margin-bottom: 4px; }
html body .stApp .st-key-op_barra_lista > * { width: auto !important; flex: 0 0 auto !important; }
html body .stApp .st-key-op_barra_lista .st-key-op_orden { min-width: 180px !important; }
html body .stApp [class*="st-key-op_it_"] { align-items: flex-start !important; flex-wrap: nowrap !important; background: var(--sl-surface);
  border: 1px solid var(--sl-border); border-radius: 14px; box-shadow: var(--sl-shadow); padding: 16px 16px 16px 18px; margin-bottom: 10px;
  transition: border-color .15s ease; }
html body .stApp [class*="st-key-op_it_"]:hover { border-color: var(--sl-border-strong); }
html body .stApp [class*="st-key-op_it_"] > [data-testid="stElementContainer"]:first-child { flex: 1 1 auto !important; min-width: 0 !important; width: auto !important; }
html body .stApp [class*="st-key-op_it_"] > :not(:first-child) { flex: 0 0 auto !important; width: auto !important; }
html body .op-item { display: flex; gap: 14px; min-width: 0; }
html body .op-av { flex: none; width: 40px; height: 40px; border-radius: 50%; display: grid; place-items: center; font-size: .82rem; font-weight: 700;
  color: hsl(var(--h) 55% 32%); background: hsl(var(--h) 70% 92%); letter-spacing: .02em; }
html[data-sl-tema="oscuro"] body .op-av { color: hsl(var(--h) 80% 82%); background: hsl(var(--h) 35% 24%); }
html body .op-cuerpo { display: flex; flex-direction: column; gap: 6px; min-width: 0; flex: 1; }
html body .op-cab { display: flex; align-items: baseline; flex-wrap: wrap; gap: 4px 10px; }
html body .op-cab b { font-size: .95rem; font-weight: 650; color: var(--sl-text); }
html body .op-cab small { font-size: .78rem; color: var(--sl-muted); }
html body .op-tag { font-size: .68rem; font-weight: 700; letter-spacing: .04em; padding: 2px 8px; border-radius: 999px; }
html body .op-tag.es-tuya { color: var(--sl-accent); background: var(--sl-accent-soft); }
html body .op-cuerpo p { margin: 0; font-size: .9rem; line-height: 1.55; color: var(--sl-text-2); overflow-wrap: anywhere; }
html body .op-mail { font-size: .74rem; color: var(--sl-faint); }
html body .stApp [class*="st-key-op_del_"] button { height: 32px !important; min-height: 32px !important; padding: 0 10px !important; border-radius: 9px !important;
  font-size: .8rem !important; color: var(--sl-loss) !important; background: transparent !important; border: 1px solid var(--sl-border) !important; box-shadow: none !important; }
html body .stApp [class*="st-key-op_del_"] button:hover { background: var(--sl-loss-soft) !important; border-color: var(--sl-loss) !important; }
html body .stApp [class*="st-key-op_del_"] button :is(p, span) { color: inherit !important; -webkit-text-fill-color: inherit !important; }
html body .stApp [class*="st-key-op_del_"] button > div > div[aria-hidden="true"] { display: none !important; }
html body .stApp .st-key-op_borrar_mia button { color: var(--sl-muted) !important; }
/* «Sí, eliminar»: rojo, porque borra para siempre (va en el panel del popover, fuera de la tarjeta) */
html:root body [class*="st-key-op_si_"] .stButton > button[kind] {
  background: #DC2626 !important; background-image: none !important; border-color: #DC2626 !important; box-shadow: none !important;
  color: #FFFFFF !important; -webkit-text-fill-color: #FFFFFF !important; }
html:root body [class*="st-key-op_si_"] .stButton > button[kind]:hover { background: #B91C1C !important; border-color: #B91C1C !important; }
html:root body [class*="st-key-op_si_"] .stButton > button[kind] :is(p, span) { color: inherit !important; -webkit-text-fill-color: inherit !important; }
html body .op-vacio { padding: 36px 24px; text-align: center; font-size: .9rem; color: var(--sl-muted); background: var(--sl-surface);
  border: 1px dashed var(--sl-border-strong); border-radius: 14px; }
html body .op-admin { margin: 0 0 14px; padding: 10px 14px; border-radius: 12px; font-size: .84rem; line-height: 1.45; color: var(--sl-warn);
  background: var(--sl-warn-soft); border: 1px solid color-mix(in srgb, var(--sl-warn) 30%, transparent); }
html body .op-admin b { font-weight: 700; }
@media (max-width: 640px) {
  html body .op-res { gap: 16px; }
  html body .op-res-nota { min-width: 100px; }
  html body .op-res-nota b { font-size: 2.4rem; }
  html body .op-est.es-grande { width: 100px; height: 20px; -webkit-mask-size: 20px 20px; mask-size: 20px 20px; }
  /* «Eliminar» solo con el ícono */
  html body .stApp [class*="st-key-op_del_"] button [data-testid="stMarkdownContainer"] { display: none !important; }
}

/* ═════════ Barra superior: lupa, cuenta y menú ☰ a la derecha (el deporte se elige en cada página) ═════════
   Los tres botones son cuadrados de 40 px con la misma superficie que las tarjetas (--sl-surface / --sl-border),
   así funcionan en claro y en oscuro sin reglas aparte. */
html body .sl-filtro { font-size: .86rem; color: var(--sl-text-2); }
html body .sl-filtro b { color: var(--sl-text); font-weight: 600; }
html body .stApp [class*="st-key-sl_topbar"] { margin: 0 0 2px !important; }
html body .stApp .st-key-sl_top_acc { gap: 8px !important; flex-wrap: nowrap !important; justify-content: flex-end !important; align-items: center !important; }
html body .stApp .st-key-sl_top_acc > * { flex: 0 0 auto !important; width: auto !important; min-width: 0 !important; }
/* «Estadísticas»: las pestañas Fútbol · NBA · Tenis a la izquierda de la misma fila, centradas en alto con los
   botones; la línea fina que las subraya pasa a recorrer toda la fila */
html body .stApp .st-key-sl_top_acc:has(.st-key-herr_dep, .st-key-sim_vista) { border-bottom: 1px solid var(--sl-border); }
html body .stApp .st-key-sl_top_acc > :has(.st-key-herr_dep, .st-key-sim_vista) { flex: 1 1 auto !important; min-width: 0 !important; margin-right: auto !important; }
html body .stApp .st-key-sl_top_acc .st-key-herr_dep [role="radiogroup"] { border-bottom: 0 !important; flex-wrap: nowrap !important; }
html body .stApp .st-key-sl_top_acc .st-key-herr_dep [role="radiogroup"] > button { margin: 0 !important; flex: none !important; }
/* si la barra no alcanza para pestañas y botones (ventana angosta, menú lateral abierto o móvil), las pestañas bajan a
   su propia fila, debajo de los botones: se mide el ancho de la barra, no el de la pantalla */
html body .stApp .st-key-sl_topbar:has(.st-key-herr_dep, .st-key-sim_vista) { container-type: inline-size; }
@container (max-width: 720px) {
  html body .stApp .st-key-sl_top_acc:has(.st-key-herr_dep, .st-key-sim_vista) { flex-wrap: wrap !important; row-gap: 4px !important; }
  html body .stApp .st-key-sl_top_acc > :has(.st-key-herr_dep, .st-key-sim_vista) { order: 2; flex: 1 1 100% !important; width: 100% !important; margin-right: 0 !important; }
}

/* Botón base (Conectar, cuenta y menú) */
html body .stApp .st-key-sl_top_acc :is(.st-key-sl_top_login, .st-key-sl_top_cuenta, .st-key-sl_top_notif, .st-key-sl_top_menu) button {
  position: relative; display: inline-flex !important; align-items: center !important; justify-content: center !important; gap: 8px !important;
  height: 40px !important; min-height: 40px !important; padding: 0 14px !important; border-radius: 11px !important;
  background: var(--sl-ib-bg) !important; background-image: none !important; border: 1px solid var(--sl-ib-bd) !important;
  box-shadow: var(--sl-shadow) !important; color: var(--sl-text) !important; -webkit-text-fill-color: var(--sl-text) !important; filter: none !important;
  transition: background-color .15s ease, border-color .15s ease, transform .12s ease !important; overflow: visible !important; }
html body .stApp .st-key-sl_top_acc :is(.st-key-sl_top_login, .st-key-sl_top_cuenta, .st-key-sl_top_notif, .st-key-sl_top_menu) button::before,
html body .stApp .st-key-sl_top_acc :is(.st-key-sl_top_login, .st-key-sl_top_cuenta, .st-key-sl_top_notif, .st-key-sl_top_menu) button::after { content: none !important; display: none !important; animation: none !important; }
html body .stApp .st-key-sl_top_acc :is(.st-key-sl_top_login, .st-key-sl_top_cuenta, .st-key-sl_top_notif, .st-key-sl_top_menu) button:hover {
  background: var(--sl-ib-hover) !important; border-color: var(--sl-border-strong) !important; transform: none !important; }
html body .stApp .st-key-sl_top_acc :is(.st-key-sl_top_login, .st-key-sl_top_cuenta, .st-key-sl_top_notif, .st-key-sl_top_menu) button:active { transform: scale(.96) !important; }
html body .stApp .st-key-sl_top_acc :is(.st-key-sl_top_login, .st-key-sl_top_cuenta, .st-key-sl_top_notif, .st-key-sl_top_menu) button[aria-expanded="true"] {
  background: var(--sl-ib-hover) !important; border-color: var(--sl-accent) !important; }
html body .stApp .st-key-sl_top_acc :is(.st-key-sl_top_login, .st-key-sl_top_cuenta, .st-key-sl_top_notif, .st-key-sl_top_menu) button :is(p, span, div) {
  color: inherit !important; -webkit-text-fill-color: inherit !important; }
html body .stApp .st-key-sl_top_acc :is(.st-key-sl_top_login, .st-key-sl_top_cuenta, .st-key-sl_top_notif, .st-key-sl_top_menu) button p {
  margin: 0 !important; font-size: .78rem !important; font-weight: 750 !important; letter-spacing: .06em !important; text-transform: uppercase; line-height: 1 !important; white-space: nowrap; }
html body .stApp .st-key-sl_top_acc :is(.st-key-sl_top_login, .st-key-sl_top_cuenta, .st-key-sl_top_notif, .st-key-sl_top_menu) button [data-testid="stIconMaterial"] {
  font-size: 1.3rem !important; color: inherit !important; }
/* sin la flecha ▾ de los popovers */
html body .stApp .st-key-sl_top_acc :is(.st-key-sl_top_cuenta, .st-key-sl_top_notif, .st-key-sl_top_menu) button > div > div[aria-hidden="true"] { display: none !important; }
/* Menú: solo el ícono ☰ (el texto «Menú» queda para lectores de pantalla) */
html body .stApp .st-key-sl_top_acc :is(.st-key-sl_top_menu, .st-key-sl_top_notif) button { width: 40px !important; padding: 0 !important; }
html body .stApp .st-key-sl_top_acc :is(.st-key-sl_top_menu, .st-key-sl_top_notif) button [data-testid="stMarkdownContainer"] {
  position: absolute !important; width: 1px !important; height: 1px !important; overflow: hidden !important; clip: rect(0 0 0 0) !important; }
/* Cuenta con sesión: el nombre completo sin mayúsculas, con el ícono en un círculo de acento */
html body .stApp .st-key-sl_top_acc .st-key-sl_top_cuenta button { padding: 0 14px 0 6px !important; max-width: none !important; }
html body .stApp .st-key-sl_top_acc .st-key-sl_top_cuenta button p { text-transform: none !important; letter-spacing: .01em !important; font-size: .84rem !important; font-weight: 650 !important; }
html body .stApp .st-key-sl_top_acc .st-key-sl_top_cuenta button :is([data-testid="stMarkdownContainer"], p) {
  max-width: none !important; overflow: visible !important; text-overflow: clip !important; }
/* el ícono va dentro de un <span> de Streamlit de 1em de ancho: sin soltarlo, el círculo quedaba aplastado en óvalo */
html body .stApp .st-key-sl_top_acc .st-key-sl_top_cuenta button span:has(> [data-testid="stIconMaterial"]) {
  width: auto !important; height: auto !important; flex: none !important; }
html body .stApp .st-key-sl_top_acc .st-key-sl_top_cuenta button [data-testid="stIconMaterial"] {
  width: 28px !important; height: 28px !important; min-width: 28px !important; flex: none !important; line-height: 1 !important;
  display: grid !important; place-items: center; border-radius: 50%; font-size: 1.05rem !important;
  background: linear-gradient(135deg, #6366F1, #8B5CF6); color: #FFFFFF !important; -webkit-text-fill-color: #FFFFFF !important; }

/* Lupa: un cuadrado de 40 px que se abre hacia la izquierda en el buscador al tocarlo (o mientras tenga texto) */
html body .stApp .st-key-sl_top_acc .st-key-sl_q { flex: 0 0 40px !important; width: 40px !important; min-width: 40px !important; max-width: 100% !important;
  transition: flex-basis .3s cubic-bezier(.22, 1, .36, 1), width .3s cubic-bezier(.22, 1, .36, 1) !important; }
/* abierto: por encima del selector de deporte si no cabe (fondo sólido, sin transparencias) */
html body .stApp .st-key-sl_top_acc .st-key-sl_q:is(:focus-within, :has(input:not(:placeholder-shown))) { flex-basis: 290px !important; width: 290px !important; position: relative; z-index: 5; }
html body .stApp .st-key-sl_top_acc .st-key-sl_q:is(:focus-within, :has(input:not(:placeholder-shown))) [data-testid="stTextInputRootElement"] { background: var(--sl-ib-solid) !important; }
html body .stApp .st-key-sl_top_acc .st-key-sl_q [data-testid="stTextInputRootElement"] {
  height: 40px !important; min-height: 40px !important; border-radius: 11px !important; background: var(--sl-ib-bg) !important;
  border: 1px solid var(--sl-ib-bd) !important; box-shadow: var(--sl-shadow) !important; overflow: hidden; cursor: pointer; transition: border-color .15s ease, background-color .15s ease; }
html body .stApp .st-key-sl_top_acc .st-key-sl_q [data-testid="stTextInputRootElement"]:hover { background: var(--sl-ib-hover) !important; border-color: var(--sl-border-strong) !important; }
html body .stApp .st-key-sl_top_acc .st-key-sl_q:focus-within [data-testid="stTextInputRootElement"] { cursor: text; border-color: var(--sl-accent) !important; background: var(--sl-ib-solid) !important;
  box-shadow: 0 0 0 3px color-mix(in srgb, var(--sl-accent) 22%, transparent) !important; }
html body .stApp .st-key-sl_top_acc .st-key-sl_q [data-testid="stTextInputRootElement"] > div:has(> [data-testid="stTextInputIcon"]) {
  position: absolute !important; left: 0; top: 0; bottom: 0; width: 38px; display: grid !important; place-items: center; padding: 0 !important; margin: 0 !important; pointer-events: none; z-index: 1; }
html body .stApp .st-key-sl_top_acc .st-key-sl_q [data-testid="stTextInputIcon"] [data-testid="stIconMaterial"] { font-size: 1.3rem !important; color: var(--sl-text) !important; }
html body .stApp .st-key-sl_top_acc .st-key-sl_q input { height: 38px !important; padding: 0 30px 0 38px !important; background: transparent !important; cursor: inherit;
  color: var(--sl-text) !important; -webkit-text-fill-color: var(--sl-text) !important; font-size: .88rem !important; }
html body .stApp .st-key-sl_top_acc .st-key-sl_q:not(:focus-within):not(:has(input:not(:placeholder-shown))) input { caret-color: transparent; }
html body .stApp .st-key-sl_top_acc .st-key-sl_q:not(:focus-within):not(:has(input:not(:placeholder-shown))) input::placeholder { color: transparent !important; -webkit-text-fill-color: transparent !important; }
html body .stApp .st-key-sl_top_acc .st-key-sl_q:not(:focus-within):not(:has(input:not(:placeholder-shown))) .sl-ac-clear { display: none !important; }

/* Menú ☰ y cuenta: el panel desplegable */
html body [data-testid="stPopoverBody"]:has(:is(.sl-tema-sw, .sl-cuenta-cab, .sl-notif-cab)) { min-width: 250px !important; padding: 8px !important; border-radius: 14px !important;
  max-height: none !important; overflow: visible !important; }
html body [data-testid="stPopoverBody"]:has(:is(.sl-tema-sw, .sl-cuenta-cab, .sl-notif-cab)) [data-testid="stVerticalBlock"] { gap: 2px !important; }
/* Streamlit pone margin-bottom:-1rem a cada bloque de texto: la fila «Modo oscuro» se salía 7 px por debajo del panel */
html body [data-testid="stPopoverBody"]:has(:is(.sl-tema-sw, .sl-cuenta-cab, .sl-notif-cab)) [data-testid="stMarkdownContainer"] { margin-bottom: 0 !important; }
html:root body [data-testid="stPopoverBody"] :is(.st-key-sl_top_ajustes, .st-key-sl_top_legal) .stButton > button[kind], html:root body .sl-menu-fila {
  display: flex !important; align-items: center !important; justify-content: flex-start !important; gap: 14px !important; width: 100% !important;
  min-height: 46px !important; padding: 0 12px !important; border-radius: 10px !important; border: 0 !important; box-shadow: none !important;
  background: transparent !important; color: var(--sl-text) !important; -webkit-text-fill-color: var(--sl-text) !important; cursor: pointer; text-align: left;
  font-size: .9rem !important; font-weight: 650 !important; transition: background-color .15s ease; user-select: none; }
html:root body [data-testid="stPopoverBody"] :is(.st-key-sl_top_ajustes, .st-key-sl_top_legal) .stButton > button[kind]:hover, html:root body .sl-menu-fila:hover { background: var(--sl-hover) !important; }
html:root body [data-testid="stPopoverBody"] :is(.st-key-sl_top_ajustes, .st-key-sl_top_legal) .stButton > button[kind] :is(p, span, div) { color: inherit !important; -webkit-text-fill-color: inherit !important; font-weight: 650 !important; font-size: .9rem !important; }
html:root body [data-testid="stPopoverBody"] :is(.st-key-sl_top_ajustes, .st-key-sl_top_legal) .stButton > button[kind] [data-testid="stIconMaterial"] { font-size: 1.3rem !important; }
html:root body [data-testid="stPopoverBody"] :is(.st-key-sl_top_ajustes, .st-key-sl_top_legal) .stButton > button[kind] > div { flex: 1 1 auto; min-width: 0; width: auto !important; justify-content: flex-start !important; }
/* flecha › a la derecha de «Ajustes» */
html:root body [data-testid="stPopoverBody"] .st-key-sl_top_ajustes .stButton > button[kind]::after { content: "" !important; display: block !important; position: static !important; inset: auto !important; opacity: 1 !important; transform: none !important; margin-left: auto; width: 16px; height: 16px; flex: none; background: var(--sl-muted);
  -webkit-mask: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23000' stroke-width='2.2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M9 6l6 6-6 6'/%3E%3C/svg%3E") center / contain no-repeat;
  mask: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23000' stroke-width='2.2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M9 6l6 6-6 6'/%3E%3C/svg%3E") center / contain no-repeat; }
html:root body .sl-menu-fila:focus-visible { outline: 2px solid var(--sl-accent) !important; outline-offset: 1px; }
html body .sl-menu-ico { display: grid; place-items: center; width: 20px; flex: none; }
html body .sl-menu-txt { flex: 1; }
/* interruptor: gris en claro, índigo → violeta en oscuro (el estado sale de <html data-sl-tema>) */
html body .sl-sw { position: relative; flex: none; width: 42px; height: 24px; border-radius: 999px; background: var(--sl-border-strong); transition: background .2s ease; }
html body .sl-sw i { position: absolute; top: 3px; left: 3px; width: 18px; height: 18px; border-radius: 50%; background: #FFFFFF;
  box-shadow: 0 1px 3px rgba(0, 0, 0, .3); transition: transform .22s cubic-bezier(.22, 1, .36, 1); }
html[data-sl-tema="oscuro"] body .sl-sw { background: linear-gradient(135deg, #6366F1, #8B5CF6); }
html[data-sl-tema="oscuro"] body .sl-sw i { transform: translateX(18px); }
/* Campana de notificaciones: punto rojo cuando llegan avisos nuevos (lo enciende alertas.py y se apaga al abrirla) */
html[data-sl-notif-nuevas] body .stApp .st-key-sl_top_acc .st-key-sl_top_notif button::after {
  content: "" !important; display: block !important; position: absolute; top: 7px; right: 8px; width: 8px; height: 8px; border-radius: 50%;
  background: #EF4444; box-shadow: 0 0 0 2px var(--sl-ib-solid, #FFFFFF); animation: none !important; }
html body .stApp .st-key-sl_top_acc .st-key-sl_top_notif button:hover [data-testid="stIconMaterial"] { animation: sl-campana .5s ease; }
@keyframes sl-campana { 0%, 100% { transform: rotate(0); } 25% { transform: rotate(14deg); } 50% { transform: rotate(-10deg); } 75% { transform: rotate(5deg); } }
/* panel de la campana */
html body [data-testid="stPopoverBody"]:has(.sl-notif-cab) { width: 320px !important; max-width: calc(100vw - 24px) !important; }
html body [data-testid="stPopoverBody"]:has(.sl-notif-cab) [data-testid="stVerticalBlock"] { gap: 6px !important; }
html body .sl-notif-cab { display: flex; flex-direction: column; gap: 2px; padding: 6px 4px 10px; border-bottom: 1px solid var(--sl-border); }
html body .sl-notif-cab b { font-size: .98rem; color: var(--sl-text); }
html body .sl-notif-cab span { font-size: .76rem; color: var(--sl-muted); }
html body .sl-notif-lista { display: flex; flex-direction: column; gap: 2px; max-height: 240px; overflow-y: auto; }
html body .sl-notif-item { display: flex; gap: 10px; align-items: flex-start; padding: 8px 6px; border-radius: 10px; }
html body .sl-notif-item:hover { background: var(--sl-hover); }
html body .sl-notif-emo { flex: none; width: 30px; height: 30px; display: grid; place-items: center; border-radius: 50%; background: var(--sl-accent-soft); font-size: .95rem; }
html body .sl-notif-item p { margin: 0; font-size: .82rem; line-height: 1.35; color: var(--sl-text-2); }
html body .sl-notif-item small { font-size: .7rem; color: var(--sl-muted); }
html body .sl-notif-vacio { display: flex; gap: 12px; align-items: center; padding: 12px 8px; border-radius: 12px; background: var(--sl-surface-2); }
html body .sl-notif-vacio span { flex: none; width: 34px; height: 34px; display: grid; place-items: center; border-radius: 50%; background: var(--sl-accent-soft); }
html body .sl-notif-vacio p { margin: 0; font-size: .8rem; line-height: 1.4; color: var(--sl-muted); }
html body .sl-notif-sub { margin: 6px 4px 0; padding-top: 10px; border-top: 1px solid var(--sl-border); font-size: .68rem; font-weight: 700;
  letter-spacing: .1em; text-transform: uppercase; color: var(--sl-muted); }
html body [data-testid="stPopoverBody"]:has(.sl-notif-cab) [data-testid="stCheckbox"] { padding: 4px 4px; }
html body [data-testid="stPopoverBody"]:has(.sl-notif-cab) [data-testid="stCheckbox"] p { font-size: .86rem !important; color: var(--sl-text) !important; }
html body [data-testid="stPopoverBody"]:has(.sl-notif-cab) .st-key-al_minutos { padding-left: 4px; }
html body [data-testid="stPopoverBody"]:has(.sl-notif-cab) iframe { display: block; margin-top: 4px; }
/* cabecera del panel de cuenta */
html body .sl-cuenta-cab { display: flex; flex-direction: column; gap: 2px; padding: 8px 12px 10px; margin-bottom: 4px; border-bottom: 1px solid var(--sl-border); }
html body .sl-cuenta-cab b { font-size: .95rem; color: var(--sl-text); }
html body .sl-cuenta-cab span { font-size: .78rem; color: var(--sl-muted); }
/* cuánto le queda a la suscripción Pro (app.py) */
html body .sl-cuenta-vence { display: flex; align-items: center; gap: 10px; padding: 6px 12px 10px; margin-bottom: 4px;
  border-bottom: 1px solid var(--sl-border); }
html body .sl-cuenta-vence svg { flex: none; color: #A78BFA; }
html body .sl-cuenta-vence div { display: flex; flex-direction: column; gap: 1px; min-width: 0; }
html body .sl-cuenta-vence b { font-size: .86rem; font-weight: 600; color: var(--sl-text); }
html body .sl-cuenta-vence span { font-size: .74rem; color: var(--sl-muted); }
html body [data-testid="stPopoverBody"]:has(.sl-cuenta-vence) .sl-cuenta-cab { border-bottom: 0; margin-bottom: 0; padding-bottom: 4px; }

@media (max-width: 768px) {
  /* lupa, cuenta y menú a la derecha; el buscador abierto ocupa el ancho que quede */
  html body .stApp .st-key-sl_top_acc .st-key-sl_q:is(:focus-within, :has(input:not(:placeholder-shown))) { flex: 1 1 auto !important; width: auto !important; }
}
@media (max-width: 480px) {
  /* un nombre muy largo no empuja los botones fuera de la pantalla */
  html body .stApp .st-key-sl_top_acc .st-key-sl_top_cuenta button :is([data-testid="stMarkdownContainer"], p) {
    max-width: 40vw !important; overflow: hidden !important; text-overflow: ellipsis !important; }
}

@media (prefers-reduced-motion: reduce) {
  html body *, html body *::before, html body *::after { animation-duration: .001ms !important; transition-duration: .001ms !important; }
}
</style>
"""


def cabecera_html(titulo: str, descripcion: str = "", vivo: bool = False) -> str:
    """Cabecera de página (En vivo, Rachas, Favoritos, Calendario): nombre en Archivo expandido y una línea de
    descripción. `vivo` agrega el punto rojo de directo junto al nombre."""
    from html import escape
    punto = '<span class="sl-cab-vivo" aria-hidden="true"></span>' if vivo else ""
    texto = f"<p>{escape(descripcion)}</p>" if descripcion else ""
    return f'<div class="sl-cab"><h1>{escape(titulo)}{punto}</h1>{texto}</div>'


def aplicar() -> None:
    """Inyecta el tema claro. Debe ir después de pulido.aplicar() y antes de movimiento.aplicar()."""
    st.markdown(_CSS, unsafe_allow_html=True)
