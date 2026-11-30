"""Animación de carga de ScoreLine: «ScoreLine AI analizando».

Reemplaza el círculo gris de Streamlit en TODOS los st.spinner (y en los de @st.cache_data(show_spinner=…)) y le da el
mismo estilo a las barras st.progress. Es solo CSS sobre los componentes nativos, así que no hay que tocar las ~50
llamadas repartidas por la app.

  · Icono: anillo con el degradado de la marca (índigo → violeta → rosa) girando alrededor de un núcleo que late, con la
    chispa ✦ de ScoreLine AI.
  · Texto: rótulo «ScoreLine AI · analizando» y el mensaje de cada carga con un brillo que lo recorre.
  · Tarjeta de cristal con una línea de progreso que se desliza debajo.
  · Modo oscuro incluido; con «reducir movimiento» del sistema las animaciones se detienen.

Estructura de Streamlit 1.67: [stSpinner] > div > (span > [stSpinnerIcon]) + (div > [role=status] > markdown > p).
Uso en app.py, después de tema.aplicar() y antes de oscuro.aplicar():
    carga.aplicar()
"""
import streamlit as st

# Chispa ✦ de ScoreLine AI (blanca) para el núcleo del icono
_CHISPA = ("url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Cpath fill='%23fff' "
           "d='M12 2.5c.6 4.3 2.7 6.9 7.5 8-4.8 1.1-6.9 3.7-7.5 8-.6-4.3-2.7-6.9-7.5-8 4.8-1.1 6.9-3.7 7.5-8z'/%3E%3C/svg%3E\")")

_CSS = """
<style>
@keyframes sl-ai-giro { to { transform: rotate(360deg); } }
@keyframes sl-ai-late { 0%, 100% { transform: scale(.82); box-shadow: 0 0 0 0 rgba(139, 92, 246, .45); }
                        50% { transform: scale(1); box-shadow: 0 0 0 6px rgba(139, 92, 246, 0); } }
@keyframes sl-ai-brillo { from { background-position: 120% 0; } to { background-position: -120% 0; } }
@keyframes sl-ai-linea { 0% { left: -40%; } 100% { left: 100%; } }
@keyframes sl-ai-punto { 0%, 100% { opacity: .25; } 50% { opacity: 1; } }
@keyframes sl-ai-entra { from { opacity: 0; transform: translateY(4px); } to { opacity: 1; transform: none; } }

/* ── Tarjeta ── */
html body [data-testid="stSpinner"] { animation: sl-ai-entra .25s ease both; }
html body [data-testid="stSpinner"] > div {
  position: relative; display: inline-flex !important; align-items: center !important; gap: 14px !important; max-width: 100%;
  padding: 12px 20px 14px 14px !important; border-radius: 14px; overflow: hidden;
  background: linear-gradient(135deg, #EEF2FF 0%, #F5F3FF 45%, #FFFFFF 100%); border: 1px solid #C7D2FE;
  box-shadow: 0 10px 28px -16px rgba(79, 70, 229, .55), inset 0 1px 0 rgba(255, 255, 255, .8); }
/* línea de progreso indeterminada */
html body [data-testid="stSpinner"] > div::after { content: ""; position: absolute; bottom: 0; left: -40%; width: 40%; height: 2px;
  border-radius: 2px; background: linear-gradient(90deg, transparent, #6366F1, #A855F7, #EC4899, transparent);
  animation: sl-ai-linea 1.6s cubic-bezier(.45, 0, .2, 1) infinite; }

/* ── Icono: anillo con degradado + núcleo con la chispa ── */
html body [data-testid="stSpinner"] > div > span:first-child { position: relative; flex: none; width: 36px !important; height: 36px !important;
  display: grid !important; place-items: center; }
html body [data-testid="stSpinnerIcon"] { position: absolute !important; inset: 0 !important; width: 36px !important; height: 36px !important;
  margin: 0 !important; border: 0 !important; border-radius: 50% !important;
  background: conic-gradient(from 0deg, rgba(99, 102, 241, 0) 0%, #6366F1 30%, #A855F7 62%, #EC4899 88%, rgba(236, 72, 153, 0) 100%) !important;
  -webkit-mask: radial-gradient(farthest-side, transparent calc(100% - 3.5px), #000 calc(100% - 3px));
  mask: radial-gradient(farthest-side, transparent calc(100% - 3.5px), #000 calc(100% - 3px));
  animation: sl-ai-giro .9s linear infinite !important; }
html body [data-testid="stSpinner"] > div > span:first-child::after { content: ""; width: 22px; height: 22px; border-radius: 50%;
  background: __CHISPA__ center / 13px no-repeat, radial-gradient(circle at 30% 25%, #A5B4FC, #6366F1 55%, #7C3AED);
  animation: sl-ai-late 1.4s ease-in-out infinite; }

/* ── Texto: rótulo + mensaje con brillo ── */
html body [data-testid="stSpinner"] [role="status"] { display: flex; flex-direction: column; gap: 1px; min-width: 0; }
html body [data-testid="stSpinner"] [role="status"]::before { content: "ScoreLine AI · analizando"; font-size: .62rem; font-weight: 800;
  letter-spacing: .09em; text-transform: uppercase; color: #6366F1; }
html body [data-testid="stSpinner"] [role="status"] [data-testid="stMarkdownContainer"] { margin: 0 !important; }
html body [data-testid="stSpinner"] [role="status"] p { margin: 0 !important; font-size: .9rem !important; font-weight: 600 !important;
  line-height: 1.35 !important; color: #312E81 !important;
  background: linear-gradient(100deg, #312E81 0%, #312E81 40%, #8B5CF6 50%, #312E81 60%, #312E81 100%) 0 0 / 250% 100%;
  -webkit-background-clip: text; background-clip: text; -webkit-text-fill-color: transparent !important;
  animation: sl-ai-brillo 2.2s linear infinite; }
/* tiempo transcurrido (st.spinner(show_time=True)) */
html body [data-testid="stSpinner"] [data-testid="stSpinnerTimer"] { color: #6366F1 !important; font-variant-numeric: tabular-nums; }

/* ── Barras st.progress con el mismo estilo ── */
html body [data-testid="stProgressBarTrack"] { height: 8px !important; border-radius: 999px !important;
  background: #E0E7FF !important; overflow: hidden; }
html body [data-testid="stProgressBarTrack"] > div {
  background: linear-gradient(90deg, #6366F1, #A855F7, #EC4899, #6366F1) 0 0 / 300% 100% !important; border-radius: 999px !important;
  animation: sl-ai-brillo 2.4s linear infinite; }
html body [data-testid="stProgress"] [data-testid="stMarkdownContainer"] p { font-weight: 600 !important; color: #312E81 !important; }
html body [data-testid="stProgress"] [data-testid="stMarkdownContainer"] p::before { content: "✦ "; color: #8B5CF6; }

/* ── Barra superior mientras la página se actualiza (movimiento.py: #pl-load) ── */
html body #pl-load { height: 3px !important; }
html body #pl-load::before { width: 38% !important; border-radius: 0 3px 3px 0;
  background: linear-gradient(90deg, rgba(99, 102, 241, 0), #6366F1 30%, #A855F7 65%, #EC4899) !important;
  box-shadow: 0 0 12px rgba(139, 92, 246, .75), 0 0 4px rgba(236, 72, 153, .6); }

/* ── Esqueletos de Inicio (inicio._skeleton_partidos): una tarjeta de partido «dibujándose» ── */
@keyframes sl-ai-barrido { from { transform: translateX(-100%); } to { transform: translateX(100%); } }
html body .sl-skel-card { position: relative; overflow: hidden; border: 1px solid #E0E7FF;
  background:
    radial-gradient(circle at 26px 34px, #E0E7FF 11px, transparent 11.5px),
    radial-gradient(circle at 26px 76px, #E0E7FF 11px, transparent 11.5px),
    linear-gradient(#E0E7FF, #E0E7FF) 48px 28px / 42% 11px no-repeat,
    linear-gradient(#E0E7FF, #E0E7FF) 48px 70px / 34% 11px no-repeat,
    linear-gradient(#EEF2FF, #EEF2FF) right 16px top 28px / 14% 11px no-repeat,
    linear-gradient(#EEF2FF, #EEF2FF) right 16px top 70px / 14% 11px no-repeat,
    #FFFFFF !important;
  animation: none !important; }
html body .sl-skel-card::after { content: ""; position: absolute; inset: 0;
  background: linear-gradient(100deg, transparent 20%, rgba(139, 92, 246, .10) 45%, rgba(236, 72, 153, .08) 55%, transparent 80%);
  animation: sl-ai-barrido 1.5s ease-in-out infinite; }

/* ── Modo oscuro ── */
@media (prefers-color-scheme: dark) {
  html body .sl-skel-card { border-color: rgba(167, 139, 250, .18);
    background:
      radial-gradient(circle at 26px 34px, rgba(255, 255, 255, .09) 11px, transparent 11.5px),
      radial-gradient(circle at 26px 76px, rgba(255, 255, 255, .09) 11px, transparent 11.5px),
      linear-gradient(rgba(255, 255, 255, .09), rgba(255, 255, 255, .09)) 48px 28px / 42% 11px no-repeat,
      linear-gradient(rgba(255, 255, 255, .09), rgba(255, 255, 255, .09)) 48px 70px / 34% 11px no-repeat,
      linear-gradient(rgba(255, 255, 255, .06), rgba(255, 255, 255, .06)) right 16px top 28px / 14% 11px no-repeat,
      linear-gradient(rgba(255, 255, 255, .06), rgba(255, 255, 255, .06)) right 16px top 70px / 14% 11px no-repeat,
      rgba(30, 25, 74, .62) !important; }
  html body .sl-skel-card::after { background: linear-gradient(100deg, transparent 20%, rgba(165, 180, 252, .12) 45%, rgba(240, 171, 252, .1) 55%, transparent 80%); }
  html body [data-testid="stSpinner"] > div { background: linear-gradient(135deg, rgba(99, 102, 241, .2), rgba(139, 92, 246, .1) 55%, rgba(255, 255, 255, .03));
    border-color: rgba(165, 180, 252, .32); box-shadow: 0 14px 32px -18px rgba(99, 102, 241, .9), inset 0 1px 0 rgba(255, 255, 255, .06); }
  html body [data-testid="stSpinner"] [role="status"]::before { color: #A5B4FC; }
  html body [data-testid="stSpinner"] [role="status"] p { color: #E0E7FF !important;
    background-image: linear-gradient(100deg, #E0E7FF 0%, #E0E7FF 40%, #F0ABFC 50%, #E0E7FF 60%, #E0E7FF 100%); }
  html body [data-testid="stProgressBarTrack"] { background: rgba(255, 255, 255, .1) !important; }
  html body [data-testid="stProgress"] [data-testid="stMarkdownContainer"] p { color: #E0E7FF !important; }
}

/* ── Sin animaciones si el sistema pide reducir movimiento ── */
@media (prefers-reduced-motion: reduce) {
  html body [data-testid="stSpinner"] *, html body [data-testid="stSpinner"] > div::after,
  html body [data-testid="stSpinner"] > div > span:first-child::after, html body [data-testid="stProgress"] *,
  html body .sl-skel-card::after { animation: none !important; }
  html body [data-testid="stSpinnerIcon"] { animation: sl-ai-giro 2.4s linear infinite !important; }   /* solo un giro lento */
}
</style>
""".replace("__CHISPA__", _CHISPA)


def aplicar() -> None:
    """Inyecta la animación de carga. Va después de tema.aplicar() y antes de oscuro.aplicar()."""
    st.markdown(_CSS, unsafe_allow_html=True)
