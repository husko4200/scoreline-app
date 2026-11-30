"""Estilos del panel de ScoreLine AI.

Un solo diseño para todos los planes: cristal oscuro desenfocado con detalles dorados.
El panel es una columna de tres partes: cabecera y pie fijos (sin fondo propio: se ven sobre el mismo cristal) y, en medio,
el cuerpo, que es lo único que se desplaza. Tipografía: Plus Jakarta Sans.
El plan se distingue en los detalles: Pro lleva la etiqueta dorada con corona; el plan gratis lleva la etiqueta
«Gratis», el contador de preguntas, el botón «✦ Pro» y la sugerencia marcada «PRO».
(Las reglas %P% definen la base y las %PRO% el tema oscuro; ambas apuntan a todos los paneles.)
"""

# Prefijo con stMain: así le gana a las reglas globales de botones de pulido.py y tema.py (incluido :hover)
_P = 'html body .stApp [data-testid="stMain"] [class*="st-key-sl_ai_drawer"]'
_PRO = _P   # el tema oscuro y dorado, antes solo Pro, ahora es el de todos

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');
/* ═════════ Panel: posición y variables (tema gratis) ═════════ */
@keyframes slc-in { from { opacity: 0; transform: translateY(16px) scale(.97); } to { opacity: 1; transform: none; } }
@keyframes slc-sheet { from { opacity: 0; transform: translateY(100%); } to { opacity: 1; transform: none; } }
@keyframes slc-pop { from { opacity: 0; transform: translateY(6px); } to { opacity: 1; transform: none; } }
@keyframes slc-dot { 0%, 60%, 100% { transform: translateY(0); opacity: .35; } 30% { transform: translateY(-4px); opacity: 1; } }
@keyframes slc-float { 0%, 100% { transform: translateY(0); } 50% { transform: translateY(-6px); } }
@keyframes slc-sheen { 0% { background-position: -160% 0; } 55%, 100% { background-position: 260% 0; } }
@keyframes slc-glow { 0%, 100% { opacity: .55; } 50% { opacity: 1; } }

%P% {
  --ai-bg: #FFFFFF; --ai-text: #18181B; --ai-text-2: #3F3F46; --ai-muted: #71717A; --ai-faint: #A1A1AA;
  --ai-border: #E4E4E7; --ai-surface: #F7F7F8; --ai-accent: #4F46E5; --ai-accent-soft: #EEF2FF; --ai-accent-line: #C7D2FE;
  --ai-user-bg: #4F46E5; --ai-user-text: #FFFFFF; --ai-bot-bg: #F4F4F5; --ai-bot-text: #18181B; --ai-bot-border: #F4F4F5;
  --ai-chip-bg: #FFFFFF; --ai-chip-border: #E4E4E7; --ai-chip-text: #3F3F46; --ai-chip-hover: #EEF2FF; --ai-chip-hover-line: #C7D2FE;
  --ai-input-bg: #FFFFFF; --ai-focus: rgba(79, 70, 229, .16); --ai-send-bg: #4F46E5; --ai-send-text: #FFFFFF;
  --ai-icon-bg: transparent; --ai-icon-hover: #F4F4F5;
  --gold: linear-gradient(135deg, #F8E7AE 0%, #E7BE62 45%, #B98A32 100%);
  --gold-ink: #241A06; --gold-line: rgba(231, 190, 98, .55);
  position: fixed !important; right: 18px !important; bottom: 84px !important; z-index: 1000001 !important;
  width: 404px !important; max-width: calc(100vw - 24px) !important; max-height: min(660px, calc(100vh - 104px)) !important;
  display: flex !important; flex-direction: column !important; gap: 0 !important;
  overflow: hidden !important; padding: 0 !important; border-radius: 22px !important;
  background: var(--ai-bg) !important; color: var(--ai-text) !important;
  border: 1px solid var(--ai-border) !important;
  box-shadow: 0 28px 64px -20px rgba(24, 24, 27, .30), 0 2px 8px rgba(24, 24, 27, .06) !important;
  --ai-font: 'Plus Jakarta Sans', 'Inter', ui-sans-serif, system-ui, -apple-system, 'Segoe UI', sans-serif;
  --ai-line: rgba(231, 190, 98, .16);
  font-family: var(--ai-font) !important; animation: slc-in .24s cubic-bezier(.2, .8, .2, 1) both !important;
  -webkit-font-smoothing: antialiased; -moz-osx-font-smoothing: grayscale;
}
%P% :is(p, span, div, b, strong, h4, li, small, button, input, textarea, label) { font-family: var(--ai-font) !important; }
%P% [data-testid="stIconMaterial"] { font-family: 'Material Symbols Rounded', 'Material Icons' !important; }

/* ═════════ Tres partes: cabecera y pie fijos, el cuerpo se desplaza ═════════ */
%P% > [data-testid="stLayoutWrapper"] { flex: none; min-width: 0; }
%P% > [data-testid="stLayoutWrapper"]:has(> [class*="st-key-sl_ai_body"]) {
  flex: 1 1 auto; min-height: 0; overflow-y: auto; overflow-x: hidden; overscroll-behavior: contain;
  scrollbar-width: thin; scrollbar-color: rgba(231, 190, 98, .28) transparent; }
%P% > [data-testid="stLayoutWrapper"]:has(> [class*="st-key-sl_ai_body"])::-webkit-scrollbar { width: 6px; }
%P% > [data-testid="stLayoutWrapper"]:has(> [class*="st-key-sl_ai_body"])::-webkit-scrollbar-thumb { background: rgba(231, 190, 98, .28); border-radius: 3px; }
/* Bienvenida (sin conversación): todo cabe y no hay barra a la derecha; aparece cuando hay mensajes */
%P% > [data-testid="stLayoutWrapper"]:has(> [class*="st-key-sl_ai_body"] .slc-welcome) { scrollbar-width: none; }
%P% > [data-testid="stLayoutWrapper"]:has(> [class*="st-key-sl_ai_body"] .slc-welcome)::-webkit-scrollbar { display: none; }
%P% [data-testid="stVerticalBlock"][class*="st-key-sl_ai_body"] { padding: 12px 16px 10px !important; gap: 6px !important; }
%P% [data-testid="stVerticalBlock"][class*="st-key-sl_ai_pie"] { padding: 10px 14px 10px !important; gap: 6px !important; border-top: 1px solid var(--ai-line);
  background: linear-gradient(180deg, rgba(0, 0, 0, .10), rgba(0, 0, 0, .26)); }
%P% [data-testid="stVerticalBlock"] { gap: 8px !important; }
%P% [data-testid="stHorizontalBlock"] { gap: 6px !important; align-items: center !important; }
%P% [data-testid="stMarkdownContainer"] { color: inherit !important; }
/* Streamlit apila las columnas en contenedores angostos: dentro del panel siempre van en fila */
%P% [data-testid="stHorizontalBlock"] { flex-wrap: nowrap !important; }
%P% [data-testid="stColumn"] { flex: 1 1 0 !important; min-width: 0 !important; width: auto !important; }
%P% [class*="st-key-sl_ai_head"] [data-testid="stColumn"]:not(:first-child) { flex: 0 0 32px !important; }
%P% [class*="st-key-sl_ai_meter"] [data-testid="stColumn"]:last-child { flex: 0 0 84px !important; }
%P% [data-testid="stForm"] [data-testid="stColumn"]:last-child { flex: 0 0 38px !important; }

/* ═════════ Tema Pro: cristal oscuro, desenfoque y dorado ═════════ */
%PRO% {
  --ai-bg: transparent; --ai-text: #F6F0E1; --ai-text-2: #DDD3BB; --ai-muted: #B5AB93; --ai-faint: #A39983;
  --ai-border: rgba(231, 190, 98, .34); --ai-surface: rgba(255, 255, 255, .04); --ai-accent: #E7BE62;
  --ai-accent-soft: rgba(231, 190, 98, .12); --ai-accent-line: rgba(231, 190, 98, .40);
  --ai-user-bg: linear-gradient(135deg, #F3DC97 0%, #E2B65B 55%, #C3913A 100%); --ai-user-text: #1E1605;
  --ai-bot-bg: rgba(255, 255, 255, .055); --ai-bot-text: #EEE7D5; --ai-bot-border: rgba(231, 190, 98, .16);
  --ai-chip-bg: rgba(255, 255, 255, .04); --ai-chip-border: rgba(231, 190, 98, .26); --ai-chip-text: #E9E1CC;
  --ai-chip-hover: rgba(231, 190, 98, .13); --ai-chip-hover-line: rgba(231, 190, 98, .60);
  --ai-input-bg: rgba(0, 0, 0, .32); --ai-focus: rgba(231, 190, 98, .22);
  --ai-send-bg: linear-gradient(135deg, #F3DC97 0%, #E2B65B 55%, #C3913A 100%); --ai-send-text: #1E1605;
  --ai-icon-bg: rgba(255, 255, 255, .05); --ai-icon-hover: rgba(231, 190, 98, .14);
  background:
    radial-gradient(120% 55% at 100% 0%, rgba(231, 190, 98, .20), transparent 55%),
    radial-gradient(90% 45% at 0% 100%, rgba(150, 110, 45, .16), transparent 60%),
    linear-gradient(165deg, rgba(26, 22, 16, .86), rgba(10, 9, 8, .93)) !important;
  -webkit-backdrop-filter: blur(26px) saturate(160%) !important; backdrop-filter: blur(26px) saturate(160%) !important;
  border: 1px solid rgba(231, 190, 98, .38) !important;
  box-shadow: 0 32px 80px -20px rgba(0, 0, 0, .78), 0 0 48px -12px rgba(231, 190, 98, .28),
              inset 0 1px 0 rgba(255, 236, 179, .16) !important;
}

/* ═════════ Cabecera ═════════ */
%P% [class*="st-key-sl_ai_head"] { padding: 12px 12px 10px 16px !important; border-bottom: 1px solid var(--ai-line);
  background: linear-gradient(180deg, rgba(255, 236, 179, .06), rgba(255, 236, 179, 0)); }
.slc-head { display: flex; align-items: center; gap: 10px; min-width: 0; }
.slc-av { position: relative; width: 40px; height: 40px; flex-shrink: 0; border-radius: 50%; padding: 2px;
  background: var(--ai-accent-soft); }
.slc-av img { width: 100%; height: 100%; border-radius: 50%; object-fit: cover; display: block; background: #fff; }
.slc-av i { position: absolute; right: 0; bottom: 0; width: 10px; height: 10px; border-radius: 50%; background: #16A34A;
  border: 2px solid #fff; }
.slc-hinfo { min-width: 0; line-height: 1.2; }
.slc-title { display: flex; align-items: center; gap: 8px; font-size: 1rem; font-weight: 700; color: var(--ai-text);
  letter-spacing: -.02em; }
.slc-sub { font-size: .74rem; font-weight: 500; color: var(--ai-muted); margin-top: 3px; white-space: nowrap; overflow: hidden;
  text-overflow: ellipsis; letter-spacing: .005em; }
.slc-pill { display: inline-flex; align-items: center; gap: 4px; font-size: .6rem; font-weight: 800; letter-spacing: .09em;
  padding: 3px 8px; border-radius: 999px; text-transform: uppercase; line-height: 1.5; }
.slc-pill.is-free { background: rgba(255, 255, 255, .08); color: #D9D1BD; border: 1px solid rgba(255, 255, 255, .16); }
.slc-pill.is-pro { color: var(--gold-ink); background: var(--gold); background-size: 100% 100%; position: relative; overflow: hidden;
  box-shadow: 0 0 0 1px rgba(255, 236, 179, .35), 0 4px 14px -4px rgba(231, 190, 98, .65); }
.slc-pill.is-pro::after { content: ""; position: absolute; inset: 0;
  background: linear-gradient(110deg, transparent 30%, rgba(255, 255, 255, .65) 50%, transparent 70%) no-repeat;
  background-size: 60% 100%; animation: slc-sheen 3.6s ease-in-out infinite; }
.slc-pill svg { width: 10px; height: 10px; }
%PRO% .slc-av { background: conic-gradient(from 210deg, #F8E7AE, #B98A32, #F3DC97, #8C6420, #F8E7AE); }
%PRO% .slc-av img { background: #15120D; }
%PRO% .slc-av i { border-color: #15120D; background: #E7BE62; box-shadow: 0 0 8px #E7BE62; }
%PRO% .slc-title b { background: linear-gradient(90deg, #FFF4D2, #E7BE62 60%, #F8E7AE); -webkit-background-clip: text;
  background-clip: text; color: transparent; -webkit-text-fill-color: transparent; font-weight: 700; }

/* Botones de icono (nuevo chat, cerrar) */
%P% [class*="st-key-sl_ai_clear"] .stButton button,
%P% [class*="st-key-sl_ai_close"] .stButton button {
  width: 32px !important; height: 32px !important; min-height: 32px !important; padding: 0 !important; margin-left: auto;
  border-radius: 50% !important; background: var(--ai-icon-bg) !important; border: 1px solid rgba(255, 255, 255, .08) !important;
  color: var(--ai-muted) !important; -webkit-text-fill-color: var(--ai-muted) !important; box-shadow: none !important;
  font-size: .95rem !important; display: grid !important; place-items: center !important;
}
%P% [class*="st-key-sl_ai_clear"] .stButton button:hover,
%P% [class*="st-key-sl_ai_close"] .stButton button:hover {
  background: var(--ai-icon-hover) !important; color: var(--ai-text) !important; -webkit-text-fill-color: var(--ai-text) !important;
}
%P% .stButton button :is(p, span, div), %P% .stButton button:hover :is(p, span, div) {
  color: inherit !important; -webkit-text-fill-color: inherit !important; }

/* ═════════ Cupo gratis ═════════ */
%P% [class*="st-key-sl_ai_meter"]:not([class*="st-key-sl_ai_meter_pro"]) { background: var(--ai-surface); border: 1px solid var(--ai-border); border-radius: 14px;
  padding: 9px 10px 9px 12px !important; }
.slc-meter-top { display: flex; justify-content: space-between; align-items: baseline; gap: 8px; font-size: .78rem; color: var(--ai-text-2); }
.slc-meter-top b { font-weight: 650; color: var(--ai-text); font-variant-numeric: tabular-nums; }
.slc-meter-bar { display: grid; grid-template-columns: repeat(var(--n, 10), 1fr); gap: 3px; margin-top: 7px; }
.slc-meter-bar i { height: 5px; border-radius: 3px; background: rgba(255, 255, 255, .12); }
.slc-meter-bar i.on { background: var(--ai-accent); }
.slc-meter.is-low .slc-meter-bar i.on { background: #F59E0B; }
.slc-meter.is-low .slc-meter-top b { color: #FBBF24; }
.slc-meter-note { font-size: .7rem; color: var(--ai-muted); margin-top: 6px; }

/* Botones dorados (Pro) */
%P% [class*="st-key-sl_ai_meter_pro"] .stButton button,
%P% [class*="st-key-sl_ai_go_pro"] .stButton button {
  background: var(--gold) !important; color: var(--gold-ink) !important; -webkit-text-fill-color: var(--gold-ink) !important;
  border: 1px solid rgba(255, 236, 179, .7) !important; font-weight: 700 !important; letter-spacing: .01em;
  box-shadow: 0 6px 18px -6px rgba(185, 138, 50, .65), inset 0 1px 0 rgba(255, 255, 255, .5) !important;
  position: relative; overflow: hidden; transition: transform .15s ease, box-shadow .15s ease, filter .15s ease !important;
}
%P% [class*="st-key-sl_ai_meter_pro"] .stButton button { min-height: 32px !important; height: 32px !important; padding: 0 10px !important;
  border-radius: 999px !important; font-size: .76rem !important; white-space: nowrap; }
%P% [class*="st-key-sl_ai_go_pro"] .stButton button { min-height: 44px !important; border-radius: 12px !important; font-size: .9rem !important; }
%P% [class*="st-key-sl_ai_meter_pro"] .stButton button::after,
%P% [class*="st-key-sl_ai_go_pro"] .stButton button::after {
  content: "" !important; display: block !important; position: absolute; inset: 0; width: auto !important; pointer-events: none;
  transform: none !important;
  background: linear-gradient(110deg, transparent 30%, rgba(255, 255, 255, .55) 50%, transparent 70%) no-repeat;
  background-size: 60% 100%; animation: slc-sheen 3.6s ease-in-out infinite;
}
%P% [class*="st-key-sl_ai_meter_pro"] .stButton button:hover,
%P% [class*="st-key-sl_ai_go_pro"] .stButton button:hover { filter: brightness(1.06); transform: translateY(-1px);
  box-shadow: 0 10px 24px -8px rgba(185, 138, 50, .75), inset 0 1px 0 rgba(255, 255, 255, .5) !important; }

/* ═════════ Mensajes ═════════ */
.slc-msgs { min-height: 180px; padding: 4px 0 2px; }
.slc-row { display: flex; align-items: flex-end; gap: 8px; margin-bottom: 12px; animation: slc-pop .22s ease both; }
.slc-row:last-child { margin-bottom: 2px; }
.slc-row.user { justify-content: flex-end; }
.slc-mav { width: 26px; height: 26px; border-radius: 50%; object-fit: cover; flex-shrink: 0; margin-bottom: 16px;
  background: #fff; border: 1px solid var(--ai-border); }
.slc-bw { display: flex; flex-direction: column; max-width: 84%; }
.slc-row.user .slc-bw { align-items: flex-end; }
.slc-bubble { padding: 10px 13px; border-radius: 16px; font-size: .86rem; line-height: 1.55; word-break: break-word; letter-spacing: .003em; }
.slc-row.user .slc-bubble { background: var(--ai-user-bg); color: var(--ai-user-text); border-bottom-right-radius: 4px; font-weight: 500; }
.slc-row.bot .slc-bubble { background: var(--ai-bot-bg); color: var(--ai-bot-text); border: 1px solid var(--ai-bot-border);
  border-bottom-left-radius: 4px; }
.slc-bubble strong { font-weight: 650; color: inherit; }
.slc-p { margin: 0 0 6px; } .slc-p:last-child { margin-bottom: 0; }
.slc-li { display: flex; gap: 7px; margin: 3px 0; } .slc-li::before { content: ""; flex-shrink: 0; width: 5px; height: 5px;
  border-radius: 50%; background: var(--ai-accent); margin-top: .58em; }
.slc-time { font-size: .66rem; color: var(--ai-faint); margin-top: 3px; padding: 0 4px; font-variant-numeric: tabular-nums; }
.slc-src { display: inline-flex; align-self: flex-start; align-items: center; gap: 4px; font-size: .66rem; color: var(--ai-muted); margin-top: 5px;
  padding: 2px 7px; border-radius: 999px; background: var(--ai-surface); border: 1px solid var(--ai-border); }
.slc-typing { display: inline-flex; align-items: center; gap: 8px; color: var(--ai-muted); font-size: .78rem; }
.slc-typing span { display: inline-flex; gap: 4px; }
.slc-typing span i { width: 6px; height: 6px; border-radius: 50%; background: var(--ai-accent); animation: slc-dot 1.2s ease-in-out infinite; }
.slc-typing span i:nth-child(2) { animation-delay: .18s; } .slc-typing span i:nth-child(3) { animation-delay: .36s; }
%PRO% .slc-row.user .slc-bubble { box-shadow: 0 6px 18px -8px rgba(231, 190, 98, .7), inset 0 1px 0 rgba(255, 255, 255, .45); }
%PRO% .slc-row.bot .slc-bubble { -webkit-backdrop-filter: blur(10px); backdrop-filter: blur(10px);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, .05); }
%PRO% .slc-mav { border-color: rgba(231, 190, 98, .55); background: #15120D; }

/* Bienvenida */
.slc-welcome { text-align: center; padding: 0 10px; }
.slc-welcome img { width: 52px; height: 52px; object-fit: contain; animation: slc-float 3.6s ease-in-out infinite; }
%P% .slc-welcome h4 { margin: 4px 0 3px; font-size: 1.1rem; font-weight: 750; color: var(--ai-text) !important; -webkit-text-fill-color: var(--ai-text) !important; letter-spacing: -.01em; }
%P% .slc-welcome p { margin: 0 auto; max-width: 300px; font-size: .8rem; line-height: 1.5; color: var(--ai-muted); }
%PRO% .slc-welcome { position: relative; }
%PRO% .slc-welcome::before { content: ""; position: absolute; left: 50%; top: -6px; width: 96px; height: 96px; transform: translateX(-50%);
  border-radius: 50%; background: radial-gradient(circle, rgba(231, 190, 98, .35), transparent 68%); filter: blur(6px);
  animation: slc-glow 3.2s ease-in-out infinite; pointer-events: none; }
%PRO% .slc-welcome img { position: relative; filter: drop-shadow(0 10px 22px rgba(231, 190, 98, .35)); }
.slc-perks { display: flex; flex-wrap: wrap; justify-content: center; gap: 5px; margin-top: 7px; }
.slc-perks span { font-size: .68rem; padding: 3px 8px; border-radius: 999px; color: var(--ai-text-2);
  background: var(--ai-surface); border: 1px solid var(--ai-border); }
%PRO% .slc-perks span { color: #F3DC97; border-color: rgba(231, 190, 98, .30); background: rgba(231, 190, 98, .08); }

/* ═════════ Sugerencias, seguimiento y acciones ═════════ */
.slc-label { font-size: .66rem; font-weight: 700; color: var(--ai-faint); letter-spacing: .12em; text-transform: uppercase; margin: 4px 2px -2px; }
%P% :is([class*="st-key-sl_ai_sug_"], [class*="st-key-sl_ai_next_"], [class*="st-key-sl_ai_chip_pro"]) .stButton button {
  justify-content: flex-start !important; text-align: left !important; min-height: 38px !important; padding: 7px 14px !important;
  border-radius: 12px !important; font-size: .82rem !important; font-weight: 500 !important;
  background: var(--ai-chip-bg) !important; color: var(--ai-chip-text) !important; -webkit-text-fill-color: var(--ai-chip-text) !important;
  border: 1px solid var(--ai-chip-border) !important; box-shadow: none !important;
  transition: background .15s ease, border-color .15s ease, transform .15s ease !important;
}
/* El texto del botón va dentro de un div centrado por Streamlit: se alinea a la izquierda */
%P% :is([class*="st-key-sl_ai_sug_"], [class*="st-key-sl_ai_next_"], [class*="st-key-sl_ai_chip_pro"]) .stButton button > div {
  justify-content: flex-start !important; width: 100%; }
%P% :is([class*="st-key-sl_ai_sug_"], [class*="st-key-sl_ai_next_"], [class*="st-key-sl_ai_chip_pro"]) .stButton button p {
  text-align: left !important; }
%P% :is([class*="st-key-sl_ai_sug_"], [class*="st-key-sl_ai_next_"], [class*="st-key-sl_ai_chip_pro"]) .stButton button:hover {
  background: var(--ai-chip-hover) !important; border-color: var(--ai-chip-hover-line) !important; transform: translateX(2px);
}
/* Sugerencia Pro: siempre oscura y dorada, también en el plan gratis */
%P% [class*="st-key-sl_ai_chip_pro"] .stButton button {
  background: linear-gradient(135deg, #1D1912, #0E0C09) !important; color: #F3DC97 !important; -webkit-text-fill-color: #F3DC97 !important;
  border: 1px solid rgba(231, 190, 98, .45) !important; position: relative; padding-right: 54px !important;
}
%P% [class*="st-key-sl_ai_chip_pro"] .stButton button::after {
  content: "PRO" !important; display: block !important; position: absolute; right: 10px; top: 50%; transform: translateY(-50%);
  left: auto !important; bottom: auto !important; width: auto !important; height: auto !important; animation: none !important;
  opacity: 1 !important; filter: none !important;
  font-size: .6rem; font-weight: 800; line-height: 1.4; -webkit-text-fill-color: var(--gold-ink);
  letter-spacing: .08em; padding: 2px 6px; border-radius: 999px; background: var(--gold); color: var(--gold-ink);
}
%P% [class*="st-key-sl_ai_chip_pro"] .stButton button:hover { background: linear-gradient(135deg, #262015, #120F0B) !important;
  border-color: rgba(231, 190, 98, .8) !important; }
%P% [class*="st-key-sl_ai_act_"] .stButton button {
  min-height: 34px !important; padding: 6px 12px !important; border-radius: 999px !important; font-size: .78rem !important;
  font-weight: 600 !important; background: var(--ai-accent-soft) !important; color: var(--ai-accent) !important;
  -webkit-text-fill-color: var(--ai-accent) !important; border: 1px solid var(--ai-accent-line) !important; box-shadow: none !important;
}
%P% [class*="st-key-sl_ai_act_"] .stButton button:hover { filter: brightness(.97); }
%PRO% [class*="st-key-sl_ai_act_"] .stButton button { color: #F3DC97 !important; -webkit-text-fill-color: #F3DC97 !important; }

/* ═════════ Cupo agotado: vista previa desenfocada + tarjeta Pro ═════════ */
.slc-lock { position: relative; border-radius: 16px; overflow: hidden; min-height: 300px; border: 1px solid rgba(231, 190, 98, .45);
  background: #0E0C09; }
.slc-lock-bg { filter: blur(7px); opacity: .45; pointer-events: none; user-select: none; padding: 8px; }
.slc-lock-card { position: absolute; inset: 0; display: flex; flex-direction: column; align-items: center; justify-content: center;
  text-align: center; padding: 18px 20px; color: #F6F0E1;
  background: radial-gradient(90% 60% at 50% 0%, rgba(231, 190, 98, .26), transparent 60%), rgba(14, 12, 9, .74);
  -webkit-backdrop-filter: blur(14px) saturate(150%); backdrop-filter: blur(14px) saturate(150%); animation: slc-pop .35s ease both; }
.slc-crown { width: 46px; height: 46px; border-radius: 50%; display: grid; place-items: center; background: var(--gold);
  color: var(--gold-ink); box-shadow: 0 0 0 4px rgba(231, 190, 98, .15), 0 10px 26px -6px rgba(231, 190, 98, .7); }
.slc-crown svg { width: 22px; height: 22px; }
%P% .slc-lock-card h4 { margin: 10px 0 4px; font-size: 1.02rem; font-weight: 700; letter-spacing: -.01em;
  background: linear-gradient(90deg, #FFF4D2, #E7BE62 70%); -webkit-background-clip: text; background-clip: text;
  color: transparent !important; -webkit-text-fill-color: transparent !important; }
%P% .slc-lock-card p { margin: 0 0 10px; font-size: .8rem; line-height: 1.45; color: #CFC6B0; max-width: 290px; }
.slc-lock-card ul { list-style: none; margin: 0; padding: 0; text-align: left; display: grid; gap: 5px; }
.slc-lock-card li { display: flex; gap: 8px; align-items: center; font-size: .79rem; color: #EEE7D5; }
.slc-lock-card li::before { content: "✓"; flex-shrink: 0; width: 16px; height: 16px; border-radius: 50%; display: grid; place-items: center;
  font-size: .62rem; font-weight: 800; background: rgba(231, 190, 98, .18); color: #F3DC97; border: 1px solid rgba(231, 190, 98, .45); }

/* ═════════ Campo de texto (en el pie) ═════════ */
%P% [data-testid="stForm"] {
  background: var(--ai-input-bg) !important; border: 1px solid rgba(231, 190, 98, .26) !important; border-radius: 16px !important;
  padding: 5px 5px 5px 14px !important; box-shadow: inset 0 1px 2px rgba(0, 0, 0, .25) !important;
  transition: border-color .15s ease, box-shadow .15s ease;
}
%P% [data-testid="stForm"]:focus-within { border-color: var(--ai-accent) !important; box-shadow: 0 0 0 3px var(--ai-focus) !important; }
%P% [data-testid="stForm"] [data-baseweb="input"], %P% [data-testid="stForm"] [data-baseweb="base-input"],
%P% [data-testid="stForm"] [data-testid="stTextInputRootElement"], %P% [data-testid="stForm"] [data-testid="stTextInputRootElement"] > div,
%P% [data-testid="stForm"] input {
  background: transparent !important; border: 0 !important; box-shadow: none !important; color: var(--ai-text) !important;
  -webkit-text-fill-color: var(--ai-text) !important; font-size: .88rem !important; font-weight: 500 !important; padding-left: 0 !important;
}
%P% [data-testid="stForm"] input::placeholder { color: var(--ai-faint) !important; -webkit-text-fill-color: var(--ai-faint) !important; }
%P% [data-testid="stForm"] [data-testid="InputInstructions"] { display: none !important; }
%P% [data-testid="stForm"] :is(button[kind="primaryFormSubmit"], button[kind="secondaryFormSubmit"], button[type="submit"]) {
  width: 38px !important; height: 38px !important; min-height: 38px !important; padding: 0 !important; border-radius: 12px !important;
  background: var(--ai-send-bg) !important; color: var(--ai-send-text) !important; -webkit-text-fill-color: var(--ai-send-text) !important;
  border: 0 !important; box-shadow: none !important; display: grid !important; place-items: center !important; font-size: .95rem !important;
}
%P% [data-testid="stForm"] :is(button[kind="primaryFormSubmit"], button[kind="secondaryFormSubmit"], button[type="submit"]):hover {
  filter: brightness(1.08); }
.slc-foot { text-align: center; font-size: .66rem; font-weight: 500; color: var(--ai-faint); letter-spacing: .01em; margin-top: 0; opacity: .85; }
.slc-lock-card .slc-lock-nota { margin: 10px 0 0; font-size: .74rem; color: var(--ai-faint); }
/* cupo agotado pero con un análisis de partido gratis en pantalla: aviso en lugar del campo para escribir */
.slc-cupo-fin { margin: 2px 0 6px; padding: 10px 12px; border-radius: 12px; font-size: .78rem; line-height: 1.45; text-align: center;
  color: var(--ai-faint); background: rgba(255, 255, 255, .04); border: 1px dashed rgba(231, 190, 98, .35); }

/* Con el panel abierto se oculta el dock flotante (el panel ya tiene su botón cerrar y el dock lo tapaba) */
html:has([class*="st-key-sl_ai_drawer"]) .pl-dock { opacity: 0 !important; pointer-events: none !important; }

/* ═════════ Pantallas bajas: la bienvenida se achica para caber sin barra ═════════ */
@media (max-height: 727px) {   /* la bienvenida completa pide ~604 px de panel: bajo 728 px de alto se acorta, con margen */
  .slc-perks, %P% .slc-welcome p { display: none; }
  .slc-welcome img { width: 44px; height: 44px; }
}
@media (max-height: 600px) {
  .slc-welcome img, %PRO% .slc-welcome::before { display: none; }
  /* con el panel abierto el botón flotante se oculta: el panel puede bajar hasta casi el borde */
  %P% { bottom: 16px !important; max-height: calc(100vh - 32px) !important; }
}

/* ═════════ Móvil: hoja inferior ═════════ */
@media (max-width: 640px) {
  %P% { left: 0 !important; right: 0 !important; bottom: 0 !important; width: 100vw !important; max-width: 100vw !important;
    max-height: 86vh !important; border-radius: 22px 22px 0 0 !important; padding: 0 !important;
    animation: slc-sheet .28s cubic-bezier(.2, .8, .2, 1) both !important; }
  %P% [class*="st-key-sl_ai_pie"] { padding-bottom: calc(12px + env(safe-area-inset-bottom)) !important; }
  .slc-bw { max-width: 88%; }
}
@media (prefers-reduced-motion: reduce) {
  %P%, %P% *, .slc-row, .slc-welcome img, .slc-pill.is-pro::after { animation: none !important; transition: none !important; }
}
</style>
""".replace("%PRO%", _PRO).replace("%P%", _P)
