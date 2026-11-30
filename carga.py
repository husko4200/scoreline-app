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


# --------------------------------------------------------------------------- pantalla de carga al cambiar de pantalla
# Cubre el área principal mientras se arma una pantalla nueva (portada → app, «Entrar», cambio de sección). Así no se
# ve el destello claro que había mientras llegaban las capas de estilo (tema claro antes que el oscuro) ni el hueco en
# blanco mientras la página cargaba sus datos.
#
#   · Fondo fijo del color del tema (claro, oscuro con el degradado de la portada, o «marca»: siempre oscuro, para la
#     portada y «Entrar», que son oscuras). Sigue al dispositivo, a la elección del menú ☰ (html[data-sl-tema], que
#     pone modo_tema.py) y a «reducir movimiento».
#   · Al centro del área principal: el anillo de ScoreLine AI, la marca con brillo, el texto y una línea de progreso.
#     El contenido aparece tras 150 ms: un cambio rápido solo muestra el fondo, sin parpadear la animación.
#   · El menú lateral y la cabecera quedan encima (van en otra capa), así que se puede seguir navegando.
#   · Red de seguridad: si la ejecución termina sin quitarla (error, st.stop), se oculta sola cuando Streamlit deja de
#     trabajar (.stApp[data-test-script-state]).
# El CSS va en un bloque aparte: diseno.py oculta los bloques de markdown que contienen <style> (su CSS sigue valiendo).
_PANTALLA_CSS = """<style>
@keyframes sl-pc-giro { to { transform: rotate(360deg); } }
@keyframes sl-pc-late { 0%, 100% { transform: scale(.84); } 50% { transform: scale(1); } }
@keyframes sl-pc-linea { 0% { left: -45%; } 100% { left: 100%; } }
@keyframes sl-pc-entra { from { opacity: 0; transform: translateY(6px); } to { opacity: 1; transform: none; } }
@keyframes sl-pc-brillo { from { background-position: 130% 0; } to { background-position: -130% 0; } }
html body .sl-pc { display: block; }
html body .stApp:is([data-test-script-state="notRunning"], [data-test-script-state="stopRequested"],
  [data-test-script-state="compilationError"]) .sl-pc { display: none; }
html body .sl-pc-fondo { position: fixed; inset: 0; z-index: 99990; background: #F7F7F8; }
html body .sl-pc-centro { position: relative; z-index: 99991; min-height: 72vh; display: flex; flex-direction: column;
  align-items: center; justify-content: center; gap: 12px; text-align: center; font-family: 'Inter', ui-sans-serif, system-ui, sans-serif;
  animation: sl-pc-entra .35s ease .15s both; }
html body .sl-pc-anillo { position: relative; width: 64px; height: 64px; display: grid; place-items: center; margin-bottom: 4px; }
html body .sl-pc-anillo::before { content: ""; position: absolute; inset: 0; border-radius: 50%;
  background: conic-gradient(from 0deg, rgba(99, 102, 241, 0) 0%, #6366F1 30%, #A855F7 62%, #EC4899 88%, rgba(236, 72, 153, 0) 100%);
  -webkit-mask: radial-gradient(farthest-side, transparent calc(100% - 4.5px), #000 calc(100% - 4px));
  mask: radial-gradient(farthest-side, transparent calc(100% - 4.5px), #000 calc(100% - 4px));
  animation: sl-pc-giro .9s linear infinite; }
html body .sl-pc-anillo::after { content: ""; width: 38px; height: 38px; border-radius: 50%;
  background: __CHISPA__ center / 19px no-repeat, radial-gradient(circle at 30% 25%, #A5B4FC, #6366F1 55%, #7C3AED);
  box-shadow: 0 10px 26px -10px rgba(99, 102, 241, .8); animation: sl-pc-late 1.4s ease-in-out infinite; }
html body .sl-pc-marca { font-size: 1.7rem; font-weight: 800; font-style: italic; letter-spacing: -.02em; line-height: 1.1;
  background: linear-gradient(100deg, #312E81 0%, #4F46E5 40%, #A855F7 50%, #4F46E5 60%, #312E81 100%) 0 0 / 250% 100%;
  -webkit-background-clip: text; background-clip: text; -webkit-text-fill-color: transparent; color: #312E81;
  animation: sl-pc-brillo 2.4s linear infinite; }
html body .sl-pc-texto { font-size: .88rem; font-weight: 500; color: #71717A; }
html body .sl-pc-barra { position: relative; width: 168px; height: 3px; margin-top: 4px; border-radius: 3px; overflow: hidden;
  background: rgba(99, 102, 241, .14); }
html body .sl-pc-barra::after { content: ""; position: absolute; top: 0; bottom: 0; left: -45%; width: 45%; border-radius: 3px;
  background: linear-gradient(90deg, transparent, #6366F1, #A855F7, #EC4899, transparent);
  animation: sl-pc-linea 1.5s cubic-bezier(.45, 0, .2, 1) infinite; }
/* oscuro: la portada y «Entrar» siempre; la app según el menú ☰ o el dispositivo (salvo que el menú pida claro) */
html body .sl-pc.es-marca .sl-pc-fondo, html[data-sl-tema="oscuro"] body .sl-pc-fondo {
  background: radial-gradient(110% 60% at 12% 0%, rgba(99, 102, 241, .38), transparent 60%),
              radial-gradient(90% 70% at 100% 100%, rgba(168, 85, 247, .26), transparent 60%), #0F0C2B; }
html body .sl-pc.es-marca .sl-pc-marca, html[data-sl-tema="oscuro"] body .sl-pc-marca {
  background-image: linear-gradient(100deg, #FFFFFF 0%, #E0E7FF 40%, #C4B5FD 50%, #E0E7FF 60%, #FFFFFF 100%); color: #FFFFFF; }
html body .sl-pc.es-marca .sl-pc-texto, html[data-sl-tema="oscuro"] body .sl-pc-texto { color: #BDB8E3; }
html body .sl-pc.es-marca .sl-pc-barra, html[data-sl-tema="oscuro"] body .sl-pc-barra { background: rgba(255, 255, 255, .1); }
@media (prefers-color-scheme: dark) {
  html:not([data-sl-tema="claro"]) body .sl-pc-fondo {
    background: radial-gradient(110% 60% at 12% 0%, rgba(99, 102, 241, .38), transparent 60%),
                radial-gradient(90% 70% at 100% 100%, rgba(168, 85, 247, .26), transparent 60%), #0F0C2B; }
  html:not([data-sl-tema="claro"]) body .sl-pc-marca {
    background-image: linear-gradient(100deg, #FFFFFF 0%, #E0E7FF 40%, #C4B5FD 50%, #E0E7FF 60%, #FFFFFF 100%); color: #FFFFFF; }
  html:not([data-sl-tema="claro"]) body .sl-pc-texto { color: #BDB8E3; }
  html:not([data-sl-tema="claro"]) body .sl-pc-barra { background: rgba(255, 255, 255, .1); }
}
@media (prefers-reduced-motion: reduce) {
  html body .sl-pc-centro, html body .sl-pc-marca, html body .sl-pc-anillo::after,
  html body .sl-pc-barra::after { animation: none !important; }
  html body .sl-pc-anillo::before { animation: sl-pc-giro 2.4s linear infinite !important; }   /* solo un giro lento */
}
</style>""".replace("__CHISPA__", _CHISPA)


def pantalla_html(texto: str = "Cargando…", marca: bool = False) -> str:
    """HTML de la pantalla de carga (sin el CSS). `marca`: siempre oscura, para la portada y «Entrar»."""
    from html import escape
    return (f'<div class="sl-pc{" es-marca" if marca else ""}" role="status" aria-live="polite">'
            '<div class="sl-pc-fondo"></div><div class="sl-pc-centro">'
            '<div class="sl-pc-anillo" aria-hidden="true"></div><div class="sl-pc-marca">ScoreLine</div>'
            f'<div class="sl-pc-texto">{escape(texto)}</div><div class="sl-pc-barra" aria-hidden="true"></div>'
            '</div></div>')


def pantalla(lugar, texto: str = "Cargando…", marca: bool = False) -> None:
    """Muestra la pantalla de carga en `lugar`: un st.empty() que debe ser el PRIMER elemento del área principal
    (así aparece antes que todo lo demás). Se quita con `lugar.empty()` cuando la página ya se dibujó."""
    with lugar.container():
        st.markdown(_PANTALLA_CSS, unsafe_allow_html=True)
        st.markdown(pantalla_html(texto, marca), unsafe_allow_html=True)
