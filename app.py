"""Análisis deportivo: NBA, fútbol y tenis con datos reales y marcadores en vivo.

Cómo ejecutarlo:  streamlit run app.py

Este archivo solo arma el menú y enruta a cada página:
  efectos.py     colores por deporte y animaciones
  secciones.py   nombres y descripciones del menú          inicio.py        página de Inicio
  nba_panel.py   sección NBA (grupos y vistas)             diagnostico.py   prueba de las fuentes de datos
  football.py    sección de fútbol                         diseno.py        estilos globales
  tennis_lineas.py  sección de tenis (líneas de jugadores)
  pulido.py      identidad visual ScoreLine (navegación en tres niveles)
  favoritos_pagina.py  página Favoritos (buscar y seguir)  alertas.py    avisos de favoritos
  calendario.py  página Calendario (partidos por día de fútbol, NBA y tenis ATP/WTA, con tus favoritos)
  nba_hoy.py     página Simulaciones IA (partidos NBA de hoy y mañana, pronóstico y simulación de jugadores)
  opiniones_pagina.py / opiniones.py   página Opiniones (estrellas y comentarios; los administradores las moderan)
  sesiones.py    la sesión sigue al recargar la página (token guardado en el navegador) e id del navegador
  auth_google.py «Continuar con Google» (st.login): entra o crea la cuenta con el correo de Google
  favoritos.py / favoritos_datos.py   favoritos globales y sus datos
  tema.py        tema claro y sobrio (capa de estilo final)
  modo_tema.py   interruptor de modo oscuro/claro del menú ☰ de la barra superior
  movimiento.py  barra de carga, panel flotante y avisos
"""
import base64
import html
import os
import textwrap
import streamlit as st

_ICONO_APP = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "scoreline_icon.png")

# set_page_config debe ser lo PRIMERO que Streamlit ejecuta, por eso va antes de importar los módulos.
st.set_page_config(
    page_title="ScoreLine · Inteligencia Deportiva",
    page_icon=_ICONO_APP if os.path.isfile(_ICONO_APP) else "⚡",
    layout="wide",
    initial_sidebar_state="auto",  # abierto en escritorio, cerrado en móvil (el script de abajo lo abre en escritorio)
)

import fotos_espn  # noqa: E402
fotos_espn.filtrar()   # antes de dibujar nada: sin licencia, las fotos de ESPN no salen del servidor (derechos de autor e imagen)

import streamlit.components.v1 as _comp  # noqa: E402

import alertas  # noqa: E402
import anuncios  # noqa: E402
import analizador  # noqa: E402
import auth  # noqa: E402
import bienvenida  # noqa: E402
import calendario  # noqa: E402
import carga  # noqa: E402
import chatbot_ai  # noqa: E402
import pronostico_partido  # noqa: E402
import rachas  # noqa: E402
import diagnostico  # noqa: E402
import diseno  # noqa: E402
import en_vivo  # noqa: E402
import efectos  # noqa: E402
import estilos  # noqa: E402
import franja  # noqa: E402
import favoritos  # noqa: E402
import football  # noqa: E402
import inicio  # noqa: E402
import modo_tema  # noqa: E402
import movimiento  # noqa: E402

import nba_equipos  # noqa: E402
import nba_hoy  # noqa: E402
import opiniones_pagina  # noqa: E402
import legal  # noqa: E402
import sesiones  # noqa: E402
import auth_google  # noqa: E402
import nba_panel  # noqa: E402
import oscuro  # noqa: E402
import planes  # noqa: E402
import preferencias  # noqa: E402
import favoritos_pagina  # noqa: E402
import pulido  # noqa: E402
import tema  # noqa: E402
import tennis_lineas  # noqa: E402
from secciones import (DESCRIPCIONES, DIAGNOSTICO, EST_EQUIPOS, EST_GRUPO, EST_JUGADORES, FUTBOL, INICIO,  # noqa: E402
                       NBA, VIVO)
import recarga  # noqa: E402

# Tras un push, Streamlit Cloud relee app.py pero puede dejar en memoria la versión vieja de los módulos
# (p. ej. «rachas» sin pagina() → AttributeError). Se recargan aquí los que cambiaron en disco, antes de usarlos.
recarga.modulos_cambiados()

diseno.instalar_estilo_tablas()

# Secciones que no están en secciones.py: se agregan aquí.
TENIS = "🎾 Tenis"
ANALIZADOR = "📈 Analizador"   # ya no está en el menú (lo abre el buscador con equipos y jugadores NBA)
RACHAS = "🔥 Rachas"
FAVORITOS = "★ Favoritos"
CALENDARIO = "📅 Calendario"
SIMULACIONES = "🧠 Simulaciones IA"   # antes era la vista «Próximos» de NBA en Estadísticas
PLANTELES = "👥 Planteles"            # antes era la vista «Planteles» de NBA › Equipos (nba_equipos.py)
OPINIONES = "💬 Opiniones"            # estrellas y comentarios de los usuarios registrados (opiniones_pagina.py)
LEGAL = "📄 Privacidad y créditos"     # política de privacidad, aviso de no afiliación y fuentes (legal.py)
VIDEO = "🎬 Creador de video"          # solo administradores: videos para TikTok/Reels con voz natural (video_analisis.py)
DEPORTES = ["NBA", "Fútbol", "Tenis"]
# «sl_deporte»: el último deporte elegido (en las pestañas de En vivo y Estadísticas, en las preferencias o al buscar).
# Ya no hay selector en la barra superior; lo leen En vivo, Estadísticas, el Analizador, Favoritos y Calendario.
if st.session_state.get("sl_deporte") not in DEPORTES:
    st.session_state["sl_deporte"] = "NBA"

SECCIONES = {}
for _nombre, _desc in DESCRIPCIONES.items():
    SECCIONES[_nombre] = _desc
    if _nombre == VIVO:
        SECCIONES[RACHAS] = "Rachas activas y analizador de rachas de fútbol con la cuota de la casa."
        SECCIONES[ANALIZADOR] = "Elige equipo, mercado y línea y mira cuántas veces se cumplió."
        SECCIONES[FAVORITOS] = "Tus equipos y jugadores guardados."
        SECCIONES[CALENDARIO] = "Partidos por día de las ligas más populares, la NBA y el tenis ATP/WTA."
        SECCIONES[SIMULACIONES] = "Partidos NBA de hoy y mañana: pronóstico, simulación de jugadores y rotaciones."
        SECCIONES[PLANTELES] = "Los 30 equipos de la NBA y el plantel actual de cada uno."
        SECCIONES[OPINIONES] = "Puntuaciones y comentarios de quienes usan ScoreLine."
        SECCIONES[LEGAL] = "Qué datos guardamos, tus derechos y de dónde vienen los datos e imágenes."
        SECCIONES[VIDEO] = "Videos verticales con voz natural para redes. Solo administradores."
    if _nombre == FUTBOL:
        SECCIONES[TENIS] = "Líneas ATP/WTA: games, tie-breaks, superficie y desgaste físico."


_LOGO_APP = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "scoreline_logo.png")


@st.cache_data(show_spinner=False)
def _logo_base64(_mtime=0.0):
    """Logo reducido a 2× su tamaño en pantalla (~172 px): pesa ~10 veces menos y se envía dos veces
    (imagen + máscara del reflejo) en cada recarga del menú."""
    try:
        from PIL import Image
        import io
        with Image.open(_LOGO_APP) as im:
            im = im.convert("RGBA")
            ancho = 360
            if im.width > ancho:
                im = im.resize((ancho, round(im.height * ancho / im.width)), Image.LANCZOS)
            buf = io.BytesIO()
            im.save(buf, format="PNG", optimize=True)
            return base64.b64encode(buf.getvalue()).decode("ascii")
    except Exception:
        try:
            with open(_LOGO_APP, "rb") as f:
                return base64.b64encode(f.read()).decode("ascii")
        except OSError:
            return ""


def _marca_sidebar():
    try:
        mtime = os.path.getmtime(_LOGO_APP)
    except OSError:
        mtime = 0.0
    b64 = _logo_base64(mtime)
    media = (f'<div class="sl-brand-logo-wrap" style="--sl-logo-mask:url(data:image/png;base64,{b64})">'
             f'<span class="sl-brand-halo" aria-hidden="true"></span>'
             f'<img class="sl-brand-img" src="data:image/png;base64,{b64}" alt="ScoreLine"/>'
             f'<span class="sl-brand-sheen" aria-hidden="true"></span></div>'
             if b64 else '<span class="sl-brand-fallback">ScoreLine</span>')
    st.sidebar.markdown(
        f'<div class="sl-brand-wrap"><div class="sl-brand-card">{media}</div>'
        '<div class="sl-brand-sub"><span>Análisis y líneas deportivas</span></div></div>',
        unsafe_allow_html=True,
    )


def _auto_abrir_sidebar_escritorio():
    """Resetea estado colapsado en localStorage y abre el sidebar una sola vez al cargar en escritorio."""
    _comp.html(
        """<script>
(function() {
  try {
    var P = window.parent;
    if (!P || !P.document) return;
    if (!P.document.getElementById('sl-hide-st-badges')) {
      var stStyle = P.document.createElement('style');
      stStyle.id = 'sl-hide-st-badges';
      stStyle.textContent = '[data-testid="manage-app-button"],[class*="viewerBadge"],[class*="profileContainer"],[class*="profilePreview"],[class*="embeddedAppMetaInfoBar"],[class*="embedFooter"],[data-testid="stEmbedFooter"],[data-testid="stStatusWidget"],[data-testid="stToolbarActions"],footer,a[href*="streamlit.io"],a[href*="share.streamlit.io"]{display:none!important;visibility:hidden!important;opacity:0!important;pointer-events:none!important;height:0!important;max-height:0!important;margin:0!important;padding:0!important;overflow:hidden!important;}';
      (P.document.head || P.document.documentElement).appendChild(stStyle);
    }
    var oldMobNav = P.document.getElementById('sl-mobile-nav-root');
    if (oldMobNav) oldMobNav.remove();
    if (P.__slSbInit) return;
    P.__slSbInit = true;
    for (var i = P.localStorage.length - 1; i >= 0; i--) {
      var k = P.localStorage.key(i);
      if (k && k.indexOf('stSidebarCollapsed') === 0) {
        P.localStorage.setItem(k, 'false');
      }
    }
    function expandIfNeeded() {
      if (P.innerWidth < 768) return;
      var sb = P.document.querySelector('[data-testid="stSidebar"]');
      if (sb && sb.getAttribute('aria-expanded') === 'false') {
        var btn = P.document.querySelector('[data-testid="stExpandSidebarButton"], button[aria-label="Expand sidebar"], [data-testid="stSidebarCollapsedControl"] button');
        if (btn) btn.click();
      }
    }
    setTimeout(expandIfNeeded, 80);
    setTimeout(expandIfNeeded, 300);
    setTimeout(expandIfNeeded, 750);
  } catch(e) {}
})();
</script>""",
        height=0,
        width=0,
    )


def _auto_cerrar_sidebar_login():
    """Cierra el menú lateral automáticamente cuando el usuario pulsa Iniciar sesión."""
    if not st.session_state.pop("_cerrar_sidebar_login", False):
        return
    _comp.html(
        """<script>
(function() {
  try {
    var P = window.parent;
    if (!P || !P.document) return;
    function collapseIfOpen() {
      var sb = P.document.querySelector('[data-testid="stSidebar"]');
      if (sb && sb.getAttribute('aria-expanded') !== 'false') {
        var btn = P.document.querySelector(
          '[data-testid="stSidebarCollapseButton"] button, ' +
          '[data-testid="stSidebarHeader"] button, ' +
          '[data-testid="stSidebar"] button[aria-label*="Collapse" i], ' +
          '[data-testid="stSidebar"] button[aria-label*="Close" i]'
        );
        if (btn) btn.click();
      }
      var main = P.document.querySelector('[data-testid="stAppViewContainer"], [data-testid="stMain"]');
      if (main) main.scrollTop = 0;
      if (P.scrollTo) P.scrollTo({ top: 0, behavior: 'smooth' });
    }
    setTimeout(collapseIfOpen, 40);
    setTimeout(collapseIfOpen, 180);
    setTimeout(collapseIfOpen, 450);
  } catch(e) {}
})();
</script>""",
        height=0,
        width=0,
    )


def _abrir_acceso():
    """«Conectar»: abre la vista «Entrar» (iniciar sesión o crear cuenta)."""
    st.session_state[auth.MODAL_KEY] = True


def _pedir_preferencias():
    st.session_state["_abrir_prefs"] = True


def pagina_inicio():
    """Inicio: panel principal (la franja de partidos de hoy va bajo la barra superior, solo en esta sección)."""
    inicio.pagina_inicio()   # la portada de favoritos ahora vive en su propia sección (pagina_favoritos)


_PESTANAS = ["Fútbol", "NBA", "Tenis"]   # mismo orden (e íconos, en tema.py) que las pestañas del Calendario


def _elegir_deporte(clave, al_elegir=None):
    """Al tocar una pestaña de deporte: queda como el último deporte elegido. Si se toca la que ya estaba elegida (el
    control la desmarca), no cambia nada: la página vuelve a marcarla al dibujarse."""
    dep = st.session_state.get(clave)
    if dep not in _PESTANAS:
        return
    st.session_state["sl_deporte"] = st.session_state["_sl_deporte_prev"] = dep
    if al_elegir:
        al_elegir(dep)


def _pestanas_deporte(clave, actual, al_elegir=None):
    """Pestañas Fútbol · NBA · Tenis de una página (reemplazan al selector que había en la barra superior).
    `actual` es el deporte marcado; `al_elegir(deporte)` se llama al cambiar de pestaña. Devuelve `actual`."""
    st.session_state[clave] = actual
    st.segmented_control("Deporte", _PESTANAS, key=clave, label_visibility="collapsed",
                         on_change=_elegir_deporte, args=(clave, al_elegir))
    return actual


def pagina_vivo():
    """Todos los partidos en vivo de las ligas más populares, en secciones Fútbol · NBA · Tenis (en_vivo.py)."""
    en_vivo.render()


def pagina_favoritos():
    """Favoritos por deporte: buscar, marcar con la estrella y ver lo que sigues (favoritos_pagina.py)."""
    favoritos_pagina.render()


# Simulaciones IA tiene dos vistas de los partidos NBA de hoy y mañana: {nombre: descripción de la cabecera}
_SIM_VISTAS = {
    "Simulaciones": "Partidos NBA de hoy y mañana: pronóstico del modelo, simulación de jugadores y rotaciones y cómo "
                    "sería la paliza más probable.",
    "Analizador de partidos": "Partidos NBA de hoy y mañana con su pronóstico, las líneas recomendadas (hándicap, total "
                              "y jugadores), las casas de apuestas frente al modelo, ritmo, fatiga, cara a cara y cuánto "
                              "acierta el modelo.",
}


def _sim_restaurar():
    """Tocar la vista que ya estaba elegida la desmarca: aquí se vuelve a marcar."""
    if st.session_state.get("sim_vista") not in _SIM_VISTAS:
        st.session_state["sim_vista"] = st.session_state.get("_sim_vista_ok", "Simulaciones")
    st.session_state["_sim_vista_ok"] = st.session_state["sim_vista"]


def pagina_simulaciones():
    """Simulaciones IA, con dos vistas de los partidos NBA de hoy y mañana:
    · Simulaciones (nba_hoy.proximos): pronóstico, simulación de jugadores y rotaciones y la paliza más probable;
      «Analizar» lleva a NBA › Líneas con los dos equipos cargados.
    · Analizador de partidos (nba_analisis.proximos): líneas recomendadas, casas frente al modelo, ritmo, fatiga, cara a
      cara e historial de aciertos (antes estaba en Rachas › NBA)."""
    if st.session_state.get("sim_vista") not in _SIM_VISTAS:
        st.session_state["sim_vista"] = st.session_state.get("_sim_vista_ok", "Simulaciones")
    vista = st.session_state["sim_vista"]
    st.markdown(tema.cabecera_html("Simulaciones IA", _SIM_VISTAS[vista]), unsafe_allow_html=True)
    st.markdown(f"<style>{nba_panel._CSS_SUPERFICIES}</style>", unsafe_allow_html=True)   # tablas como en NBA
    st.segmented_control("Vista", list(_SIM_VISTAS), key="sim_vista", label_visibility="collapsed",
                         on_change=_sim_restaurar)
    if vista == "Simulaciones":
        nba_hoy.proximos()
        return
    import nba_analisis
    try:
        nba_analisis.proximos()
    except Exception:  # noqa: BLE001
        import logging
        logging.getLogger(__name__).exception("analizador de partidos NBA")
        st.warning("El analizador de partidos no pudo cargar los datos ahora mismo. Inténtalo de nuevo en un momento.")


def pagina_planteles():
    """Planteles: los escudos de los 30 equipos NBA y, al tocar uno, su plantel actual con la ficha de cada jugador."""
    st.markdown(f"<style>{nba_panel._CSS_SUPERFICIES}</style>", unsafe_allow_html=True)   # tablas como en NBA
    nba_equipos.render()


def _abrir_favoritos(deporte):
    """«Ir a Favoritos» del Calendario: abre Favoritos en el mismo deporte."""
    st.session_state["fv_dep"] = deporte
    st.session_state["seccion"] = FAVORITOS


def pagina_calendario():
    """Calendario por día: fútbol (ligas populares), NBA y tenis ATP/WTA, con lo que sigues destacado (calendario.py)."""
    calendario.render(ir_a_favoritos=_abrir_favoritos)


_ETIQUETAS_MENU = {
    INICIO: "Inicio",
    VIVO: "En vivo",
    RACHAS: "Rachas",
    ANALIZADOR: "Analizador",
    FAVORITOS: "Favoritos",
    CALENDARIO: "Calendario",
    SIMULACIONES: "Simulaciones IA",
    PLANTELES: "Planteles",
    OPINIONES: "Opiniones",
    LEGAL: "Privacidad y créditos",
    VIDEO: "Creador de video",
    NBA: "NBA",
    FUTBOL: "Fútbol",
    TENIS: "Tenis",
}
# Seis destinos. Las herramientas propias de cada deporte (líneas, combinadas…) siguen disponibles en
# «Estadísticas»: un submenú del menú lateral con Equipos y Jugadores, que abre ese grupo en el último deporte elegido;
# arriba, unas pestañas pasan a otro deporte. El tenis no tiene equipos: siempre va en Jugadores.
_SECCIONES_NAV = [INICIO, VIVO, RACHAS, FAVORITOS, CALENDARIO, SIMULACIONES]
_HERRAMIENTAS = {"NBA": NBA, "Fútbol": FUTBOL, "Tenis": TENIS}
_EST_ABIERTO = "_sl_est_abierto"   # submenú «Estadísticas»: None = abierto solo dentro de la sección; True/False = a mano


def _ir_a(seccion_destino):
    st.session_state["seccion"] = seccion_destino
    st.session_state.pop(_EST_ABIERTO, None)   # al cambiar de sección el submenú vuelve a abrirse o cerrarse solo


def _alternar_estadisticas(abierto):
    """«Estadísticas» del menú lateral: abre o cierra su submenú (Equipos y Jugadores) sin cambiar de página."""
    st.session_state[_EST_ABIERTO] = not abierto


def _abrir_estadisticas(grupo):
    """Equipos o Jugadores del submenú: ese grupo en el deporte abierto (o el último elegido). Equipos en tenis → NBA."""
    deporte = next((d for d, s in _HERRAMIENTAS.items() if s == st.session_state.get("seccion")),
                   st.session_state.get("sl_deporte", "NBA"))
    if grupo == EST_EQUIPOS and deporte == "Tenis":
        deporte = "NBA"
    st.session_state[EST_GRUPO] = grupo
    _ir_a(_HERRAMIENTAS.get(deporte, NBA))


def _abrir_herramientas(deporte):
    """Pestaña de «Estadísticas»: pasa a las herramientas de ese deporte (el tenis solo tiene Jugadores)."""
    st.session_state["seccion"] = _HERRAMIENTAS[deporte]
    if deporte == "Tenis":
        st.session_state[EST_GRUPO] = EST_JUGADORES


@st.cache_data(ttl=3600, show_spinner=False)
def _indice_busqueda():
    """[(texto normalizado, etiqueta, tipo, id)] con los equipos y jugadores NBA para la búsqueda global."""
    import ficha_equipos as _fe
    out = []
    for e in _fe._equipos():
        out.append((e["nombre"].lower(), e["nombre"], "equipo", e["id"]))
        out.append((e["abbr"].lower(), e["nombre"], "equipo", e["id"]))
    try:
        for j in analizador._jugadores():
            out.append((j["nombre"].lower(), j["nombre"], "jugador", j["id"]))
    except Exception:  # noqa: BLE001
        pass
    return out


def _buscar():
    """Buscador único de la barra superior.

    - Equipo o jugador NBA: lo abre en el Analizador.
    - Si no, y coincide con algún partido de hoy (equipo de fútbol, liga…): filtra Inicio con ese texto.
    - Vacío: quita el filtro de Inicio."""
    q = str(st.session_state.get("sl_q", "") or "").strip().lower()
    if not q:
        st.session_state["sl_filtro_inicio"] = ""
        return
    try:
        indice = _indice_busqueda()
    except Exception:  # noqa: BLE001
        indice = []
    hit = next((x for x in indice if x[0] == q), None) or next((x for x in indice if q in x[0]), None)
    if hit:
        _, etiqueta, tipo, ident = hit
        st.session_state["sl_deporte"] = "NBA"
        st.session_state["az_nba_tipo"] = "Equipos" if tipo == "equipo" else "Jugadores"
        st.session_state["az_a_eq" if tipo == "equipo" else "az_a_jug"] = ident
        st.session_state["seccion"] = ANALIZADOR
        st.session_state["sl_q"] = ""
        st.session_state["sl_filtro_inicio"] = ""
        return
    try:
        _, hoy = inicio._resumen_dia()
    except Exception:  # noqa: BLE001
        hoy = []
    if any(q in f"{(m.get('home') or {}).get('nombre', '')} {(m.get('away') or {}).get('nombre', '')} {m.get('liga', '')}".lower()
           for m in hoy):
        st.session_state["sl_filtro_inicio"] = q
        st.session_state["seccion"] = INICIO
        return
    st.session_state["_sl_busqueda_sin"] = q


def _barra_superior(seccion_actual):
    """Botones cuadrados a la derecha: lupa (se despliega en el buscador al tocarla), campana de notificaciones
    (alertas.py), cuenta («Conectar» o el nombre completo del usuario) y menú ☰ (Ajustes y el interruptor de modo
    oscuro). En «Estadísticas» las pestañas Fútbol · NBA · Tenis van a la izquierda de la misma fila, alineadas con
    los botones (en el móvil bajan a una fila propia). Las demás páginas ponen sus pestañas en su contenido."""
    with st.container(key="sl_topbar"):
        with st.container(key="sl_top_acc", horizontal=True, horizontal_alignment="right",
                          vertical_alignment="center", gap="small"):
            if seccion_actual in _HERRAMIENTAS.values():
                with st.container(key="sl_top_izq"):
                    _pestanas_deporte("herr_dep", next(d for d, s in _HERRAMIENTAS.items() if s == seccion_actual),
                                      _abrir_herramientas)
            # Buscador plegado: solo se ve la lupa; al tocarla se abre a la izquierda (CSS en tema.py).
            st.text_input("Buscar", key="sl_q", placeholder="Buscar equipo, liga o jugador", label_visibility="collapsed",
                          on_change=_buscar, icon=":material/search:")
            alertas.boton_barra()   # campana: avisos de favoritos (gratis) y su vigilancia cada 60 s
            if auth.esta_autenticado():
                usr = auth.usuario_actual() or {}
                nombre = " ".join(str(usr.get("nombre") or "Cuenta").split())
                with st.popover(nombre, icon=":material/person:", key="sl_top_cuenta"):
                    es_pro = planes.es_pro()
                    st.markdown(f'<div class="sl-cuenta-cab"><b>{html.escape(nombre)}</b>'
                                f'<span>{"Plan Pro" if es_pro else "Plan gratuito"}</span></div>',
                                unsafe_allow_html=True)
                    if es_pro:   # cuánto le queda a la suscripción (campo «vence» de la cuenta, auth.py)
                        vence = usr.get("vence")
                        detalle = planes.fecha_vence_txt(vence)
                        resta = planes.tiempo_restante(vence) or ("Suscripción vencida" if detalle else "Sin vencimiento")
                        st.markdown('<div class="sl-cuenta-vence"><svg viewBox="0 0 24 24" width="18" height="18" fill="none" '
                                    'stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" '
                                    'aria-hidden="true"><rect x="3.5" y="5" width="17" height="15.5" rx="2.5"/>'
                                    '<path d="M3.5 10h17M8 3v4M16 3v4"/></svg>'
                                    f'<div><b>{resta}</b><span>{detalle or "Tu plan Pro no tiene fecha de término"}</span>'
                                    '</div></div>', unsafe_allow_html=True)
                    if not es_pro and planes.promocionar() and st.button("Hazte Pro", key="sl_top_pro", type="primary",
                                                         icon=":material/workspace_premium:", use_container_width=True):
                        st.session_state["_abrir_modal_pro"] = "Analiza hasta 25 partidos y todos los mercados con ScoreLine Pro."
                        st.rerun()
                    if st.button("Cerrar sesión", key="sl_top_logout", icon=":material/logout:", use_container_width=True):
                        auth.cerrar_sesion()
            else:   # callback: la ejecución del clic ya abre «Entrar» (con la pantalla de carga desde el principio)
                st.button("Conectar", key="sl_top_login", icon=":material/person:", on_click=_abrir_acceso,
                          help="Inicia sesión o crea tu cuenta gratis para guardar favoritos y preferencias")
            with st.popover("Menú", icon=":material/menu:", key="sl_top_menu", help="Ajustes y modo oscuro"):
                st.button("Ajustes", key="sl_top_ajustes", icon=":material/settings:", on_click=_pedir_preferencias,
                          use_container_width=True)
                st.markdown(modo_tema.interruptor_html(), unsafe_allow_html=True)
                st.button("Privacidad y créditos", key="sl_top_legal", icon=":material/policy:", on_click=_ir_a,
                          args=(LEGAL,), use_container_width=True)
    sin = st.session_state.pop("_sl_busqueda_sin", None)
    if sin:
        st.toast(f"No encontramos «{sin}» entre los equipos y jugadores NBA ni en los partidos de hoy.")


# ---------------------------------------------------------------------------
# MENÚ LATERAL Y NAVEGACIÓN
# ---------------------------------------------------------------------------
# Pantalla de carga ScoreLine (carga.py). Su lugar es SIEMPRE el primer elemento del área principal, se use o no:
# así aparece antes que todo lo demás y las posiciones de los otros elementos no cambian entre ejecuciones.
# Se muestra al cambiar de pantalla (portada, «Entrar» o una sección) y se quita cuando la página ya se dibujó; tapa el
# destello claro (el tema claro llega antes que el oscuro) y el hueco en blanco mientras la página carga sus datos.
_pantalla_carga = st.empty()
_vista_previa = st.session_state.get("_sl_vista")


def _mostrar_carga(vista, texto, marca=False):
    if _vista_previa != vista:
        carga.pantalla(_pantalla_carga, texto, marca=marca)


def _fin_carga(vista):
    _pantalla_carga.empty()
    st.session_state["_sl_vista"] = vista


# Recargar la página es una sesión nueva de Streamlit: si el navegador guarda una sesión vigente (sesiones.py) o la
# persona entró con Google (auth_google.py), se vuelve a entrar solo. Va antes de decidir si se muestra la portada.
# En la primera ejecución el navegador aún no dijo qué guarda: se espera con la pantalla de carga (una fracción de
# segundo), así no se ve la portada antes de que vuelva a entrar.
sesiones.restaurar()
if sesiones.esperando():
    _mostrar_carga("espera", "Preparando tu ScoreLine…", marca=True)
    modo_tema.instalar()
    sesiones.esperar_navegador()
    st.stop()
auth_google.sincronizar()
if (_aviso_google := auth_google.aviso()):
    st.toast(_aviso_google, icon=":material/error:")

# Portada de bienvenida: al entrar sin sesión se presenta la app y se invita a crear cuenta (se puede saltar).
if bienvenida.debe_mostrarse():
    _mostrar_carga("bienvenida", "Preparando tu ScoreLine…", marca=True)
    modo_tema.instalar()   # el tema elegido en el menú ☰ queda puesto antes de entrar a la app
    tema.aplicar()
    try:
        _, _partidos_bv = inicio._resumen_dia()
    except Exception:  # noqa: BLE001
        _partidos_bv = []
    try:
        _logo_bv = _logo_base64(os.path.getmtime(_LOGO_APP))
    except OSError:
        _logo_bv = ""
    bienvenida.render(_partidos_bv, _logo_bv)
    _fin_carga("bienvenida")
    st.stop()

# Si quedó guardada una sección que ya no existe, se vuelve al inicio.
_MAP_QUERY = {"inicio": INICIO, "vivo": VIVO, "analizador": RACHAS, "rachas": RACHAS,
              "favoritos": FAVORITOS, "calendario": CALENDARIO, "simulaciones": SIMULACIONES, "planteles": PLANTELES, "opiniones": OPINIONES, "privacidad": LEGAL, "terminos": LEGAL, "nba": NBA, "futbol": FUTBOL, "tenis": TENIS, "diag": DIAGNOSTICO}
_q_sec = str(st.query_params.get("sec", "") or "").lower()
_q_partido = str(st.query_params.get("partido", "") or "").strip()
if _q_sec in _MAP_QUERY:
    st.session_state["seccion"] = _MAP_QUERY[_q_sec]
    if _q_sec in ("terminos", "privacidad"):   # enlaces del registro: abren la página legal en esa pestaña
        st.session_state["lg_vista"] = "Términos" if _q_sec == "terminos" else "Privacidad"
if _q_partido:
    st.session_state["_abrir_partido_id"] = _q_partido
if _q_sec or _q_partido:
    st.query_params.clear()
if st.session_state.get("seccion") not in SECCIONES:
    st.session_state["seccion"] = INICIO
if st.session_state.get("seccion") in (DIAGNOSTICO, VIDEO) and not auth.es_admin():   # herramientas solo para administradores
    st.session_state["seccion"] = INICIO

if st.session_state.get(auth.MODAL_KEY, False):
    _mostrar_carga("acceso", "Abriendo tu cuenta…", marca=True)
else:
    _mostrar_carga(st.session_state["seccion"],
                   f"Cargando {_ETIQUETAS_MENU.get(st.session_state['seccion'], 'ScoreLine')}…")
modo_tema.instalar(preferencias.tema())   # al principio: oscuro por defecto, o el modo de la cuenta / del navegador
fotos_espn.instalar()   # sin licencia (FOTOS_JUGADORES ≠ «si»): respaldo en el navegador que cambia fotos de ESPN por silueta
_marca_sidebar()

# Navegación por botones nativos (sin radio circle). Los iconos SVG se montan con ScoreLineIcons.
_ICONS_NAV = {
    INICIO:   "inicio",
    VIVO:     "en-vivo",
    ANALIZADOR: "analizador",
    RACHAS:   "rachas",
    FAVORITOS: "favoritos",
    CALENDARIO: "calendario",
    SIMULACIONES: "simulaciones",
    PLANTELES: "planteles",
    OPINIONES: "opiniones",
    NBA:      "nba",
    FUTBOL:   "futbol",
    TENIS:    "tenis",
}
# Los botones cambian la sección en su callback (antes de que corra el script): la ejecución del clic ya dibuja la
# sección nueva, con la pantalla de carga desde el principio (antes se corría la página vieja entera y luego st.rerun).
seccion = st.session_state.get("seccion", INICIO)
for _sec in _SECCIONES_NAV:
    st.sidebar.button(_ETIQUETAS_MENU.get(_sec, _sec), key=f"_nav_btn_{_sec}", use_container_width=True,
                      type="primary" if seccion == _sec else "secondary", on_click=_ir_a, args=(_sec,))

st.sidebar.markdown('<div class="sl-nav-label">Más</div>', unsafe_allow_html=True)
# «Estadísticas»: abre o cierra un submenú con Equipos y Jugadores (estilos en tema.py, bloque «Submenú Estadísticas»).
# Los «Analizar» de Simulaciones IA y Próximos llevan a Líneas, que está en Equipos: se fija aquí, antes de dibujar el menú.
if st.session_state.get("nba_ir_a_lineas") or st.session_state.get("f_ir_a_lineas"):
    st.session_state[EST_GRUPO] = EST_EQUIPOS
_en_est = seccion in _HERRAMIENTAS.values()
_est_abierto = st.session_state.get(_EST_ABIERTO)
_est_abierto = _en_est if _est_abierto is None else _est_abierto
_est_grupo = EST_JUGADORES if seccion == TENIS else st.session_state.get(EST_GRUPO, EST_EQUIPOS)
with st.sidebar.container(key="sl_nav_est"):
    # Sin help=: el tooltip envuelve el botón y rompe los selectores del menú en tema.py.
    st.button("Estadísticas", key="_nav_btn_herr", use_container_width=True, type="secondary",
              on_click=_alternar_estadisticas, args=(_est_abierto,))
    if _est_abierto:
        for _g in (EST_EQUIPOS, EST_JUGADORES):
            st.button(_g, key=f"_nav_btn_est_{_g.lower()}", use_container_width=True,
                      type="primary" if _en_est and _est_grupo == _g else "secondary",
                      on_click=_abrir_estadisticas, args=(_g,))
st.sidebar.button("Planteles", key="_nav_btn_planteles", use_container_width=True,
                  type="primary" if seccion == PLANTELES else "secondary", on_click=_ir_a, args=(PLANTELES,))
st.sidebar.button("Opiniones", key="_nav_btn_opiniones", use_container_width=True,
                  type="primary" if seccion == OPINIONES else "secondary", on_click=_ir_a, args=(OPINIONES,))

try:
    _, _partidos_ticker = inicio._resumen_dia()
except Exception:  # noqa: BLE001
    _partidos_ticker = []
# La cuenta y el llamado a Pro viven en la barra superior: el menú solo navega.
if auth.es_admin():
    st.sidebar.button("Estado de fuentes", key="sb_ajustes_diag", use_container_width=True,
                      on_click=_ir_a, args=(DIAGNOSTICO,))
    st.sidebar.button("Creador de video", key="sb_admin_video", use_container_width=True,
                      type="primary" if seccion == VIDEO else "secondary", on_click=_ir_a, args=(VIDEO,))
st.sidebar.markdown(
    '<div class="sl-sb-foot">'
    '<span>Datos de ESPN, football-data.co.uk, tennis-data.co.uk y otras fuentes. '
    'ScoreLine no está afiliado a la NBA, ESPN ni DraftKings.</span>'
    '</div>',
    unsafe_allow_html=True,
)
st.sidebar.button("Privacidad y créditos", key="sb_legal", type="tertiary", on_click=_ir_a, args=(LEGAL,))

# Tenis usa los colores de Fútbol (verde), porque diseno.py y efectos.py solo conocen las secciones de secciones.py.
estilo = FUTBOL if seccion == TENIS else NBA if seccion in (SIMULACIONES, PLANTELES) else (
    INICIO if seccion in (ANALIZADOR, RACHAS, FAVORITOS, CALENDARIO, OPINIONES, LEGAL, VIDEO) else seccion)
diseno.aplicar_estilos(list(DESCRIPCIONES).index(estilo))
estilos.cargar("deporte")  # capa global «app deportiva» (css/deporte.css o la copia incluida en estilos.py)
efectos.aplicar(estilo)  # colores por deporte + animaciones
pulido.aplicar(estilo)   # identidad visual ScoreLine unificada (no toca las tablas)
tema.aplicar()           # tema claro y sobrio: la capa de estilo final
carga.aplicar()          # animación de carga «ScoreLine AI analizando» (todos los st.spinner y st.progress)
movimiento.aplicar(estilo, list(SECCIONES).index(seccion))  # animaciones, interacciones y sonido (va al último)
oscuro.aplicar()         # modo oscuro con el degradado de la portada (según el dispositivo o el menú ☰)
_auto_abrir_sidebar_escritorio()
_auto_cerrar_sidebar_login()
_comp.html(
    """<script>
(function() {
  try {
    var P = window.parent;
    if (!P || !P.document) return;
    var paths = {
      "alertas": '<path d="M6 16.5V11a6 6 0 0 1 12 0v5.5l1.8 2H4.2z"/><path d="M12 3.2v1.6M10 21.2a2.2 2.2 0 0 0 4 0"/>',
      "datos": '<path d="M12 3l7.5 2.8V12c0 4.2-3.1 7-7.5 9-4.4-2-7.5-4.8-7.5-9V5.8z"/><path d="M8.8 12.2l2.4 2.4 4.2-4.6"/>',
      "en-vivo": '<circle cx="12" cy="12" r="1.9" fill="currentColor"/><path d="M8 8a5.7 5.7 0 0 0 0 8M16 8a5.7 5.7 0 0 1 0 8M5 5a9.9 9.9 0 0 0 0 14M19 5a9.9 9.9 0 0 1 0 14"/>',
      "futbol": '<circle cx="12" cy="12" r="9"/><polygon points="12.00,8.70 15.14,10.98 13.94,14.67 10.06,14.67 8.86,10.98" fill="currentColor"/><path d="M12.00 8.70L12.00 3.00"/><path d="M15.14 10.98L20.56 9.22"/><path d="M13.94 14.67L17.29 19.28"/><path d="M10.06 14.67L6.71 19.28"/><path d="M8.86 10.98L3.44 9.22"/>',
      "analizador": '<path d="M4 20V11M10 20V5M16 20v-6M2 20h20"/>',
      "favoritos": '<path d="M12 20s-7-4.4-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 10c0 5.6-7 10-7 10z"/>',
      "simulaciones": '<path d="M12 3.2l1.9 4.9 4.9 1.9-4.9 1.9L12 16.8l-1.9-4.9L5.2 10l4.9-1.9z"/><path d="M18.6 14.6l.8 2.1 2.1.8-2.1.8-.8 2.1-.8-2.1-2.1-.8 2.1-.8z"/>',
      "opiniones": '<path d="M20.5 12.2c0 4.2-3.8 7.3-8.5 7.3-1.2 0-2.3-.2-3.3-.5L4 20.5l1.3-3.7C4.2 15.6 3.5 14 3.5 12.2 3.5 8 7.3 4.7 12 4.7s8.5 3.3 8.5 7.5z"/><path d="M12 8.6l1.1 2.3 2.5.3-1.8 1.7.5 2.5-2.3-1.3-2.3 1.3.5-2.5-1.8-1.7 2.5-.3z" fill="currentColor" stroke="none"/>',
      "calendario": '<rect x="3.5" y="5" width="17" height="15.5" rx="2.5"/><path d="M3.5 10h17M8 3v4M16 3v4"/><path d="M8 14h.01M12 14h.01M16 14h.01M8 17.5h.01M12 17.5h.01"/>',
      "herramientas": '<rect x="4" y="4" width="7" height="7" rx="1.5"/><rect x="13" y="4" width="7" height="7" rx="1.5"/><rect x="4" y="13" width="7" height="7" rx="1.5"/><rect x="13" y="13" width="7" height="7" rx="1.5"/>',
      "equipos": '<path d="M12 3l7.5 2.8V12c0 4.2-3.1 7-7.5 9-4.4-2-7.5-4.8-7.5-9V5.8z"/>',
      "jugadores": '<circle cx="12" cy="8" r="3.6"/><path d="M4.8 20.2c.9-3.7 3.7-5.8 7.2-5.8s6.3 2.1 7.2 5.8"/>',
      "planteles": '<circle cx="9" cy="8.2" r="3.2"/><path d="M3 19.6c.7-3.3 3-5.1 6-5.1s5.3 1.8 6 5.1"/><circle cx="16.8" cy="9" r="2.6"/><path d="M15.9 14.6c2.6-.1 4.5 1.6 5.1 4.6"/>',
      "inicio": '<path d="M3.5 11.2L12 4l8.5 7.2"/><path d="M5.8 9.8V19a1 1 0 0 0 1 1h3.4v-5.2h3.6V20h3.4a1 1 0 0 0 1-1V9.8"/>',
      "nba": '<circle cx="12" cy="12" r="9"/><path d="M12 3v18M3 12h18"/><path d="M5.4 5.4C8.6 8.6 8.6 15.4 5.4 18.6M18.6 5.4C15.4 8.6 15.4 15.4 18.6 18.6"/>',
      "pro": '<polygon points="12.00,3.20 14.35,9.36 20.94,9.70 15.80,13.84 17.53,20.20 12.00,16.60 6.47,20.20 8.20,13.84 3.06,9.70 9.65,9.36" fill="currentColor"/>',
      "seguimiento": '<polyline points="2.5,12 7,12 10,5 14,19 17,12 21.5,12"/>',
      "tenis": '<circle cx="12" cy="12" r="9"/><path d="M4.3 6.9C9.2 8.8 9.2 15.2 4.3 17.1M19.7 6.9C14.8 8.8 14.8 15.2 19.7 17.1"/>',
      "top-expected": '<circle cx="11" cy="13" r="8"/><circle cx="11" cy="13" r="4"/><circle cx="11" cy="13" r="1" fill="currentColor"/><path d="M11 13L20.5 3.5M16.5 3.5h4v4"/>',
      "rachas": '<path d="M12 2.8c2.6 3.1 5 5.6 5 9.2a5 5 0 1 1-10 0c0-1.9.8-3.6 2-5 .3 1.4 1.3 2.3 2.5 2.3-1-1.9-.7-4.3.5-6.5z"/>',
      "partidos": '<rect x="5" y="4" width="14" height="17" rx="2"/><path d="M9 4V2.5h6V4M8.5 10h7M8.5 14h7M8.5 18h4"/>',
      "candado": '<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/>',
      "stats": '<path d="M4 20h16"/><rect x="6" y="12" width="3" height="5" rx="0.5"/><rect x="10.5" y="7" width="3" height="10" rx="0.5"/><rect x="15" y="4" width="3" height="13" rx="0.5"/>',
      "estrella-on": '<polygon points="12.00,3.20 14.35,9.36 20.94,9.70 15.80,13.84 17.53,20.20 12.00,16.60 6.47,20.20 8.20,13.84 3.06,9.70 9.65,9.36" fill="currentColor"/>',
      "estrella-off": '<polygon points="12.00,3.20 14.35,9.36 20.94,9.70 15.80,13.84 17.53,20.20 12.00,16.60 6.47,20.20 8.20,13.84 3.06,9.70 9.65,9.36"/>',
      "vs": '<path d="M14.5 17.5L3 6V3h3l11.5 11.5M13 19l6-6M16 16l4 4M19 21l2-2"/><path d="M14.5 6.5L18 3h3v3l-3.5 3.5M5 14l4 4M7 17l-3 3M3 19l2 2"/>'
    };
    function svg(name, size) {
      size = size || 18;
      var p = paths[name];
      if (!p) return '';
      return '<svg class="sl-icon" data-sl-icon="' + name + '" viewBox="0 0 24 24" width="' + size + '" height="' + size + '" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + p + '</svg>';
    }
    P.ScoreLineIcons = { svg: svg, names: Object.keys(paths) };

    var labelMap = {
      "Inicio": "inicio",
      "En vivo": "en-vivo",
      "Analizador": "analizador",
      "Rachas": "rachas",
      "Favoritos": "favoritos",
      "Calendario": "calendario",
      "Simulaciones IA": "simulaciones",
      "Opiniones": "opiniones",
      "Estadísticas": "herramientas",
      "Equipos": "equipos",
      "Jugadores": "jugadores",
      "Planteles": "planteles",
      "NBA": "nba",
      "Fútbol": "futbol",
      "Tenis": "tenis",
      "Alertas de favoritos": "alertas",
      "Notificaciones (Pro)": "alertas"
    };

    var emojiMap = {
      "🏠": "inicio",
      "📡": "en-vivo",
      "🎯": "top-expected",
      "🏀": "nba",
      "⚽": "futbol",
      "🎾": "tenis",
      "🔔": "alertas",
      "🔥": "rachas",
      "📋": "partidos",
      "🔒": "candado",
      "📊": "stats",
      "⚔️": "vs",
      "🛡️": "datos",
      "⭐": "estrella-on",
      "☆": "estrella-off",
      "★": "pro",
      "✨": "pro"
    };
    var emojiRe = /(🏠|📡|🎯|🏀|⚽|🎾|🔔|🔥|📋|🔒|📊|⚔️|🛡️|⭐|☆|★|✨)/g;

    function mountAll() {
      var doc = P.document;
      doc.querySelectorAll('[data-icon]').forEach(function(el) {
        var name = el.getAttribute('data-icon');
        var sz = parseInt(el.getAttribute('data-size') || '18', 10);
        if (!el.querySelector('svg[data-sl-icon="' + name + '"]')) {
          el.innerHTML = svg(name, sz);
        }
      });
      var targets = doc.querySelectorAll(
        '[data-testid="stSidebar"] [class*="st-key-_nav_btn_"] button p, ' +
        '[data-testid="stSidebar"] [data-testid="stExpander"] summary p'
      );
      targets.forEach(function(p) {
        var txt = (p.textContent || '').trim();
        var iconName = labelMap[txt];
        if (!iconName) return;
        var cur = p.querySelector('svg.sl-icon');
        if (cur && cur.getAttribute('data-sl-icon') === iconName) return;
        if (cur) cur.remove();
        p.insertAdjacentHTML('afterbegin', svg(iconName, 18));
      });
      /* Reemplazo limpio de emojis comunes en botones, radios, tarjetas y títulos */
      var scopes = doc.querySelectorAll(
        '[data-testid="stMain"] button p, [data-testid="stMain"] [role="radiogroup"] label p, ' +
        '[data-testid="stMain"] h1, [data-testid="stMain"] h2, [data-testid="stMain"] h3, ' +
        '.sl-lock-panel, .sl-free-banner'
      );
      scopes.forEach(function(el) {
        if (el.dataset.slEmojiDone === '1' && !emojiRe.test(el.textContent || '')) return;
        var walker = doc.createTreeWalker(el, NodeFilter.SHOW_TEXT, null, false);
        var nodes = [];
        var n;
        while ((n = walker.nextNode())) {
          if (n.nodeValue && emojiRe.test(n.nodeValue)) nodes.push(n);
          emojiRe.lastIndex = 0;
        }
        nodes.forEach(function(tn) {
          var val = tn.nodeValue;
          var frag = doc.createDocumentFragment();
          var last = 0;
          val.replace(emojiRe, function(m, _g, off) {
            if (off > last) frag.appendChild(doc.createTextNode(val.slice(last, off)));
            var wrap = doc.createElement('span');
            wrap.className = 'sl-ico-inline';
            var icoKey = emojiMap[m];
            var sz = (m === '⭐' || m === '☆') ? 16 : 15;
            wrap.innerHTML = svg(icoKey, sz);
            if (m === '⭐') wrap.style.color = '#F59E0B';
            else if (m === '☆') wrap.style.color = '#64748B';
            else if (m === '🔒') wrap.style.color = '#6366F1';
            else if (m === '🔥') wrap.style.color = '#F97316';
            frag.appendChild(wrap);
            last = off + m.length;
            return m;
          });
          if (last < val.length) frag.appendChild(doc.createTextNode(val.slice(last)));
          if (tn.parentNode) tn.parentNode.replaceChild(frag, tn);
        });
        el.dataset.slEmojiDone = '1';
      });
    }

    if (P.__slIconObs) P.__slIconObs.disconnect();
    P.__slIconObs = new MutationObserver(mountAll);
    P.__slIconObs.observe(P.document.body, { childList: true, subtree: true });
    mountAll();
  } catch (e) {}
})();
</script>""",
    height=0,
    width=0,
)

# «Entrar»: vista de acceso a pantalla completa con el diseño de la portada. Va antes de la publicidad, la barra superior
# (buscador) y la franja de partidos para que no se dibuje nada de eso; el menú y la barra móvil se ocultan con CSS.
if st.session_state.get(auth.MODAL_KEY, False):
    st.markdown('<style>.pl-dock, [class*="st-key-sl_mob_bar"], [class*="st-key-sl_pulse"], .sl-pulse-wrap, .sl-pulse-bar '
                '{ display: none !important; }</style>', unsafe_allow_html=True)
    try:
        _logo_acc = _logo_base64(os.path.getmtime(_LOGO_APP))
    except OSError:
        _logo_acc = ""
    bienvenida.render_acceso(_partidos_ticker, _logo_acc)
    _fin_carga("acceso")
    st.stop()

anuncios.banner_superior()   # espacio publicitario arriba de todo (solo plan gratis)
_barra_superior(seccion)
if auth.esta_autenticado():   # el interruptor de modo (menú ☰) pulsa uno de estos al cambiar: se guarda en la cuenta
    with st.container(key="sl_tema_puente"):
        st.button("Guardar modo oscuro", key="sl_tema_a_oscuro", on_click=preferencias.guardar_tema, args=("oscuro",))
        st.button("Guardar modo claro", key="sl_tema_a_claro", on_click=preferencias.guardar_tema, args=("claro",))
_est_marc = inicio.estado_marcadores()
if seccion == INICIO:   # la franja de partidos de hoy (que se desplaza sola) va solo en Inicio, bajo la barra superior
    franja.render(_partidos_ticker, ir_a_vivo=lambda: _ir_a(VIVO),
                  aviso=(f"Datos de hace {max(1, _est_marc['hace_min'])} min" if _est_marc["respaldo"] else ""),
                  preferidos=preferencias.deportes())
if st.session_state.pop("_abrir_prefs", False):   # «Mis preferencias» / «Personalizar» piden el diálogo
    bienvenida.dialogo_preferencias()
try:   # autocompletado con escudos y fotos para el buscador único de la barra superior
    inicio._inyectar_buscador_js(inicio._catalogo_busqueda(_partidos_ticker))
except Exception:  # noqa: BLE001
    pass

_abrir_pid = st.session_state.pop("_abrir_partido_id", None)
if _abrir_pid:
    _m_click = next((m for m in _partidos_ticker if str(m.get("id")) == str(_abrir_pid)), None)
    if _m_click is not None:
        inicio._mostrar_detalle_partido(_m_click)

def pagina_video():
    """Creador de video (solo administradores). Se importa aquí: Pillow/ffmpeg/voz solo se cargan si un admin entra."""
    if not auth.es_admin():
        st.session_state["seccion"] = INICIO
        st.rerun()
    import video_analisis
    video_analisis.render()


# Cada sección apunta a la función que la dibuja.
PAGINAS = {
    INICIO: pagina_inicio,
    VIVO: pagina_vivo,
    ANALIZADOR: analizador.render,
    RACHAS: rachas.pagina,
    FAVORITOS: pagina_favoritos,
    CALENDARIO: pagina_calendario,
    SIMULACIONES: pagina_simulaciones,
    PLANTELES: pagina_planteles,
    OPINIONES: opiniones_pagina.render,
    LEGAL: legal.render,
    VIDEO: pagina_video,
    NBA: nba_panel.render,
    FUTBOL: football.render,
    TENIS: tennis_lineas.render,
    DIAGNOSTICO: diagnostico.pagina_diagnostico,
}


# Si un diálogo solicitó abrir el modal Pro, se abre aquí fuera de cualquier otro diálogo.
_motivo_pro = st.session_state.pop("_abrir_modal_pro", None)
if _motivo_pro and planes.promocionar():   # sin promoción del Pro la ventana de planes no se abre
    planes.modal_pro(_motivo_pro)
elif (_partido_voto := st.session_state.pop("_abrir_pronostico", None)):
    pronostico_partido.abrir(_partido_voto)

# Barra inferior móvil nativa (idéntica en funcionamiento al menú lateral izquierdo)
with st.container(key="sl_mob_bar"):
    _mob_cols = st.columns(5)
    for _col, (_m_clave, _m_sec, _m_lbl) in zip(
        _mob_cols,
        (("inicio", INICIO, "Inicio"), ("vivo", VIVO, "En vivo"), ("rachas", RACHAS, "Rachas"),
         ("favoritos", FAVORITOS, "Favoritos"), ("calendario", CALENDARIO, "Calendario")),
    ):
        _col.button(_m_lbl, key=f"sl_mob_go_{_m_clave}", type="primary" if seccion == _m_sec else "secondary",
                    use_container_width=True, on_click=_ir_a, args=(_m_sec,))

# Botón oculto que alterna el panel lateral de ScoreLine AI desde el dock flotante
if st.button("ScoreLine AI", key="sl_ai_open_btn") and not _motivo_pro:
    st.session_state["_sl_ai_drawer_open"] = not st.session_state.get("_sl_ai_drawer_open", False)
if st.session_state.get("_sl_ai_drawer_open", False) and not _motivo_pro:
    chatbot_ai.panel_chat(seccion)

# Si es administrador, mostrar panel de gestión de clientes al inicio
if auth.es_admin():
    auth.panel_administracion()

_pg_slug = _ETIQUETAS_MENU.get(seccion, "diag").lower().replace(" ", "_")
with st.container(key=f"sl_pg_{_pg_slug}"):
    try:
        PAGINAS[seccion]()   # en «Estadísticas», las pestañas de deporte ya están en la barra superior
    finally:   # la página ya se dibujó (o se cortó con st.rerun/st.stop/un error): fuera la pantalla de carga
        _fin_carga(seccion)

st.markdown('<p class="sl-pie">+18 · Juega con responsabilidad · La frecuencia es histórica, no una predicción<br>'
            'ScoreLine no está afiliado a la NBA, ESPN, DraftKings ni a ninguna liga o club; las marcas y logos son de sus '
            'dueños.</p>', unsafe_allow_html=True)
