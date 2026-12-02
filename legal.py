"""Página «Privacidad y créditos»: la política de privacidad (Ley 21.719 de Chile), los Términos y Condiciones (Ley
19.496 del consumidor), el aviso de que ScoreLine no está afiliado a nadie, las fuentes de datos con sus licencias, el
crédito de cada foto de Wikimedia Commons y cómo pedir que se retire un contenido.

Lo que describe es lo que hace la app hoy (auth.py, sesiones.py, chatbot_ai.py, opiniones.py, preferencias.py): si eso
cambia, hay que actualizar esta página. El responsable y el correo de contacto salen de los secretos (o variables de
entorno) LEGAL_RESPONSABLE y LEGAL_CORREO; mientras no estén, la página lo indica.
"""
from __future__ import annotations

import os
from html import escape as _esc

import streamlit as st

ACTUALIZADA = "2 de diciembre de 2026"
VISTAS = ("Privacidad", "Términos", "Créditos y avisos")
PLAZO_RETIRO = "5 días hábiles"
NO_AFILIACION = ("ScoreLine es un servicio independiente: no está afiliado, patrocinado ni respaldado por la NBA, ESPN, "
                 "DraftKings, la ATP, la WTA ni por ninguna liga o club. Los nombres, marcas, escudos y logos pertenecen a "
                 "sus dueños y se usan solo para identificar a los equipos y competiciones.")

# (fuente, para qué, licencia o condición, enlace)
FUENTES = [
    ("ESPN", "Marcadores, calendarios, planteles, estadísticas y las cuotas que publica DraftKings",
     "Datos públicos de ESPN; ESPN no respalda ni patrocina ScoreLine", "https://www.espn.com"),
    ("football-data.co.uk", "Historial de las ligas de fútbol", "Datos de football-data.co.uk", "https://www.football-data.co.uk"),
    ("tennis-data.co.uk", "Historial de partidos de tenis", "Datos de tennis-data.co.uk", "http://www.tennis-data.co.uk"),
    ("Tennis My Life", "Partidos recientes de tenis", "Datos de stats.tennismylife.org", "https://stats.tennismylife.org"),
    ("martj42 · international_results", "Resultados de selecciones nacionales", "Conjunto de datos público",
     "https://github.com/martj42/international_results"),
    ("The Odds API", "Cuotas de casas de apuestas", "Servicio de pago con licencia de uso", "https://the-odds-api.com"),
    ("Flagpedia (flagcdn.com)", "Banderas de los países", "Banderas de dominio público", "https://flagcdn.com"),
]
SOFTWARE = [
    ("Streamlit", "Apache 2.0"), ("Inter y Archivo (fuentes de letra)", "SIL Open Font License"),
    ("Vosk (reconocimiento de voz)", "Apache 2.0"), ("MODNet (recorte de retratos)", "Apache 2.0"),
]


def _config(nombre: str) -> str:
    try:
        valor = st.secrets.get(nombre, "")
    except Exception:  # noqa: BLE001
        valor = ""
    return str(valor or os.environ.get(nombre, "")).strip()


def _medio_contacto() -> str:
    correo = _config("LEGAL_CORREO")
    return (f'escríbenos a <a href="mailto:{_esc(correo, quote=True)}">{_esc(correo)}</a>' if correo
            else "escríbenos al correo de contacto (se publicará en esta página)")


def contacto_html() -> str:
    responsable = _config("LEGAL_RESPONSABLE") or "ScoreLine"
    correo = _config("LEGAL_CORREO")
    medio = (f'escribiendo a <a href="mailto:{_esc(correo, quote=True)}">{_esc(correo)}</a>' if correo
             else "por el correo de contacto, que se publicará en esta página")
    return f"<b>{_esc(responsable)}</b> es responsable de tus datos. Puedes contactarnos {medio}."


def terminos_html() -> str:
    """Términos y Condiciones. Describen lo que la app hace hoy (planes.py, auth.py, chatbot_ai.py, opiniones.py):
    si eso cambia, hay que actualizarlos. Deben ser revisados por un abogado antes de publicarse."""
    import anuncios
    import planes
    precio = f"${planes.PRECIO_MENSUAL_CLP:,.0f}".replace(",", ".")
    if planes.promocionar():   # solo si algún día se cobra el Pro (hoy no): precio, renovación y retracto
        seccion_plan = _seccion("Plan Pro", _lista([
            f"El plan Pro cuesta <b>{precio} CLP al mes</b> (o US${planes.PRECIO_MENSUAL_USD}). El precio final, con "
            "descuentos u ofertas de bienvenida si los hay, se muestra antes de pagar.",
            "Se renueva cada mes hasta que lo canceles. Puedes cancelarlo en cualquier momento: no se cobra el mes "
            "siguiente y mantienes el acceso hasta el fin del período pagado.",
            "<b>Derecho de retracto:</b> como es una contratación a distancia, puedes retractarte dentro de 10 días desde "
            "que contrataste (artículo 3 bis de la Ley 19.496) y te devolvemos lo pagado.",
            "Las preguntas a ScoreLine AI en el plan Pro no tienen cupo, sujetas a un uso razonable y personal "
            "(no automatizado).",
            "Los cupones tienen las condiciones que se indiquen al publicarlos.",
        ]))
    else:
        seccion_plan = _seccion("Servicio gratuito", _lista([
            "ScoreLine es <b>gratis</b>: no vendemos planes, suscripciones ni pronósticos, y no te pediremos ningún pago "
            "dentro de la página.",
            "Algunas cuentas tienen un <b>acceso ampliado</b> que el administrador entrega por invitación y sin costo. "
            "No se puede comprar ni pedir, y el administrador puede quitarlo cuando quiera.",
            "Las preguntas a ScoreLine AI tienen un cupo, para cuidar el costo del servicio. En las cuentas con acceso "
            "ampliado no tienen cupo, sujetas a un uso razonable y personal (no automatizado).",
            "Si alguien te ofrece vender una cuenta de ScoreLine o pronósticos a nombre de ScoreLine, no es nuestro: "
            "avísanos.",
        ]))
    if anuncios.PUBLICIDAD_ACTIVA:
        seccion_publicidad = _seccion("Publicidad", "<p>El plan gratuito puede mostrar anuncios, siempre marcados como "
                                      "«Publicidad». Solo aceptamos anuncios de apuestas de operadores autorizados para "
                                      "operar en Chile, con el aviso +18.</p>")
    else:
        seccion_publicidad = _seccion("Sin publicidad", "<p>ScoreLine no muestra anuncios ni promociona casas de "
                                      "apuestas, y no recibe dinero de ellas.</p>")
    responsable = _esc(_config("LEGAL_RESPONSABLE") or "ScoreLine")
    partes = [
        _seccion("Quién presta el servicio", f"<p><b>{responsable}</b> presta el servicio ScoreLine. Para cualquier "
                 f"consulta o reclamo, {_medio_contacto()}. Al crear una cuenta o usar ScoreLine aceptas estos "
                 "términos y la Política de Privacidad.</p>"),
        _seccion("Qué es ScoreLine", _lista([
            "Un servicio de <b>información y estadísticas deportivas</b>: marcadores, historial, rachas y estimaciones "
            "calculadas con modelos estadísticos.",
            "<b>No es una casa de apuestas</b>: no recibe apuestas ni maneja dinero de juego.",
            "Las probabilidades, «picks» y simulaciones son <b>estimaciones</b> a partir de lo que ya pasó. No garantizan "
            "ningún resultado y no son asesoría de apuestas, financiera ni de ningún otro tipo. Cualquier decisión que "
            "tomes con esta información es tuya.",
        ])),
        _seccion("Mayores de 18", "<p>ScoreLine es solo para mayores de 18 años. Si detectamos una cuenta de un menor, "
                 "la cerramos.</p>"),
        _seccion("Tu cuenta", _lista([
            "Los datos que entregues deben ser verdaderos. La cuenta es personal: no la compartas ni la vendas.",
            "Cuida tu contraseña. Si crees que alguien entró a tu cuenta, avísanos.",
            "Puedes cerrar tu cuenta cuando quieras pidiéndolo por el contacto de arriba.",
        ])),
        seccion_plan,
        _seccion("Uso permitido", _lista([
            "Usa ScoreLine para fines personales. No está permitido copiar o descargar datos de forma automatizada, "
            "revenderlos, ni usar el servicio para algo ilegal.",
            "En las opiniones no publiques contenido ofensivo, falso o que infrinja derechos de otros. Podemos retirar "
            "las que no cumplan estas reglas.",
        ])),
        _seccion("ScoreLine AI", "<p>Las respuestas las genera automáticamente un modelo de inteligencia artificial y "
                 "pueden contener errores. Revisa la información importante antes de usarla.</p>"),
        _seccion("Datos y contenido de terceros", _lista([
            "Los marcadores y estadísticas vienen de fuentes externas (ver «Créditos y avisos»). Pueden llegar con "
            "retraso, tener errores o dejar de estar disponibles.",
            "Los nombres, marcas, escudos y logos de ligas y clubes pertenecen a sus dueños y se usan solo para "
            "identificarlos. ScoreLine no está afiliado a ninguno de ellos.",
            "Si eres titular de un derecho o la persona que aparece en una imagen, puedes pedir que se retire un "
            f"contenido: lo revisamos en un plazo máximo de {PLAZO_RETIRO}.",
        ])),
        seccion_publicidad,
        _seccion("Responsabilidad", "<p>Hacemos lo posible para que ScoreLine funcione bien y la información sea "
                 "correcta, pero no respondemos por pérdidas derivadas de apuestas u otras decisiones tomadas con ella. "
                 "Esto no limita los derechos que te da la Ley 19.496 sobre protección de los derechos de los "
                 "consumidores.</p>"),
        _seccion("Cambios", "<p>Si cambiamos estos términos, publicaremos la nueva versión aquí con su fecha y, si el "
                 "cambio es importante, te avisaremos antes de que se aplique.</p>"),
        _seccion("Ley aplicable", "<p>Se rigen por las leyes de Chile. Puedes reclamar ante nosotros por el contacto de "
                 "arriba, ante el SERNAC o ante los tribunales que correspondan según la ley.</p>"),
        _seccion("Juego responsable", "<p>Si apuestas, hazlo solo con dinero que puedas perder y nunca para recuperar "
                 "pérdidas. Si sientes que pierdes el control, busca ayuda profesional.</p>"),
    ]
    return "".join(partes)


def _seccion(titulo: str, cuerpo: str) -> str:
    return f'<section class="lg-sec"><h2 class="lg-h">{_esc(titulo)}</h2>{cuerpo}</section>'


def _lista(items: list[str]) -> str:
    return "<ul class='lg-ul'>" + "".join(f"<li>{x}</li>" for x in items) + "</ul>"


def privacidad_html() -> str:
    partes = [
        _seccion("Quién es responsable", f"<p>{contacto_html()}</p>"),
        _seccion("Qué datos guardamos", _lista([
            "<b>Tu cuenta:</b> nombre de usuario, correo, teléfono, si aceptas recibir novedades, el tipo de acceso de tu cuenta y su vencimiento "
            "y, si lo indicas, cómo nos conociste. La contraseña no se guarda: solo una huella cifrada que no permite "
            "recuperarla.",
            "<b>Si entras con Google:</b> el nombre y el correo que Google nos entrega.",
            "<b>Tus preferencias:</b> los deportes que sigues, tus favoritos y si usas el modo claro u oscuro.",
            "<b>Tus opiniones:</b> las estrellas y el comentario que publiques, con tu nombre.",
            "<b>ScoreLine AI:</b> tus preguntas se envían a un proveedor de inteligencia artificial para responderlas. No "
            "guardamos las conversaciones: solo cuántas preguntas gratis usaste.",
            "<b>Datos técnicos:</b> en tu navegador guardamos un identificador al azar, el token de tu sesión, las "
            "preguntas gratis usadas y el modo de color. Para el cupo gratis también usamos un código calculado a partir "
            "de tu IP y tu navegador; guardamos ese código, no tu IP.",
        ])),
        _seccion("Para qué los usamos", _lista([
            "Crear tu cuenta y mantener tu sesión abierta aunque recargues la página (hasta 30 días).",
            "Mostrarte primero lo que sigues y recordar tus preferencias.",
            "Responder tus preguntas en ScoreLine AI y limitar las preguntas del plan gratuito.",
            "Gestionar el acceso de tu cuenta (incluido el acceso ampliado, si te lo dimos) y, solo si lo aceptaste, "
            "enviarte novedades.",
        ]) + "<p>No vendemos tus datos ni los usamos para publicidad personalizada.</p>"),
        _seccion("Con quién se comparten", _lista([
            "<b>Google (Firebase):</b> base de datos donde se guardan las cuentas, y el inicio de sesión con Google.",
            "<b>Streamlit</b> y <b>Firebase Hosting:</b> alojan la aplicación.",
            "<b>Proveedores de inteligencia artificial</b> (Google Gemini, Groq, OpenRouter, Anthropic u OpenAI, según "
            "cuál esté disponible): reciben tus preguntas a ScoreLine AI.",
        ]) + "<p>Estos servicios están fuera de Chile (principalmente en Estados Unidos), por lo que tus datos pueden "
             "transferirse y almacenarse allí.</p>"),
        _seccion("Cuánto tiempo", "<p>Los datos de tu cuenta se conservan mientras la tengas. La sesión guardada vence a "
                 "los 30 días o cuando cierras sesión. Si pides borrar tu cuenta, eliminamos tus datos, salvo los que la "
                 "ley obligue a conservar.</p>"),
        _seccion("Tus derechos", "<p>Según la Ley 21.719 puedes pedir acceder a tus datos, corregirlos, borrarlos, "
                 "oponerte a su uso, llevártelos (portabilidad) y bloquearlos. Pídelo por el contacto de arriba. Si no "
                 "quedas conforme con la respuesta, puedes reclamar ante la Agencia de Protección de Datos Personales.</p>"),
        _seccion("Mayores de 18", "<p>ScoreLine es solo para mayores de 18 años.</p>"),
        _seccion("Seguridad", "<p>Las contraseñas se guardan cifradas con sal, el servidor guarda solo una huella de cada "
                 "token de sesión y la conexión va cifrada (https).</p>"),
    ]
    return "".join(partes)


def creditos_html(fotos: list[dict]) -> str:
    fuentes = "".join(
        f'<tr><td><a href="{_esc(url, quote=True)}" target="_blank" rel="noopener">{_esc(n)}</a></td>'
        f"<td>{_esc(uso)}</td><td>{_esc(lic)}</td></tr>" for n, uso, lic, url in FUENTES)
    software = ", ".join(f"{_esc(n)} ({_esc(lic)})" for n, lic in SOFTWARE)
    if fotos:
        filas = "".join(
            f'<tr><td>{_esc(f["nombre"])}</td><td>{_esc(f["autor"])}</td><td>'
            + (f'<a href="{_esc(f["url_licencia"], quote=True)}" target="_blank" rel="noopener">{_esc(f["licencia"])}</a>'
               if f.get("url_licencia") else _esc(f["licencia"]))
            + "</td><td>"
            + (f'<a href="{_esc(f["pagina"], quote=True)}" target="_blank" rel="noopener">Ver en Commons</a>'
               if f.get("pagina") else "")
            + "</td></tr>" for f in fotos)
        tabla_fotos = ('<table class="lg-tabla"><thead><tr><th>Jugador</th><th>Autor</th><th>Licencia</th><th></th></tr>'
                       f"</thead><tbody>{filas}</tbody></table>")
    else:
        tabla_fotos = "<p>Todavía no se ha mostrado ninguna foto de Wikimedia Commons.</p>"
    return (_seccion("ScoreLine no está afiliado", f"<p>{_esc(NO_AFILIACION)}</p>")
            + _seccion("Fuentes de datos", '<table class="lg-tabla"><thead><tr><th>Fuente</th><th>Para qué</th>'
                       f"<th>Licencia o condición</th></tr></thead><tbody>{fuentes}</tbody></table>")
            + _seccion("Fotos de futbolistas y tenistas",
                       "<p>Vienen de Wikimedia Commons, con licencias libres, y se muestran sin modificarlas. Estos son "
                       "sus autores y licencias:</p>" + tabla_fotos
                       + "<p>La licencia cubre la fotografía, no la imagen de la persona: que aparezca un jugador no "
                         "significa que respalde ScoreLine.</p>")
            + _seccion("Fotos de la NBA", "<p>No mostramos las fotos de jugadores que publica ESPN: en su lugar se ve "
                       "una silueta genérica.</p>")
            + _seccion("Escudos y logos", "<p>Son propiedad de sus dueños y se muestran solo para identificar a equipos "
                       "y competiciones, sin sugerir patrocinio.</p>")
            + _seccion("Pedir que se retire un contenido", f"<p>Si eres titular de derechos sobre una imagen, marca o "
                       f"dato, o eres la persona que aparece en una foto, y no quieres que se muestre, {_medio_contacto()} "
                       f"indicando qué contenido es. Lo revisamos y, si corresponde, lo retiramos en un plazo máximo de "
                       f"{PLAZO_RETIRO}.</p>")
            + _seccion("Software", f"<p>{software}.</p>")
            + _seccion("Juego responsable", "<p>ScoreLine muestra estadísticas e información de lo que ya pasó: no "
                       "garantiza resultados ni es asesoría de apuestas. Solo mayores de 18. Juega con responsabilidad.</p>"))


def render() -> None:
    import tema
    st.markdown(CSS, unsafe_allow_html=True)
    st.markdown(tema.cabecera_html("Privacidad y créditos", "Qué datos guardamos y para qué, tus derechos, los términos de uso "
                                                            "y de dónde "
                                                            f"vienen los datos e imágenes de ScoreLine. Actualizada el {ACTUALIZADA}."),
                unsafe_allow_html=True)
    st.session_state.setdefault("lg_vista", "Privacidad")   # sin default=: app.py la fija al abrir ?sec=terminos
    vista = st.segmented_control("Ver", list(VISTAS), key="lg_vista",
                                 label_visibility="collapsed") or "Privacidad"
    try:
        import fotos_jugadores
        fotos = fotos_jugadores.creditos()
    except Exception:  # noqa: BLE001
        fotos = []
    with st.container(key="lg_caja"):
        html_vista = {"Privacidad": privacidad_html, "Términos": terminos_html}.get(vista)
        st.markdown(html_vista() if html_vista else creditos_html(fotos), unsafe_allow_html=True)


CSS = """<style>
html body .stApp .st-key-lg_caja { max-width: 880px; padding: 8px 26px 18px !important; background: var(--sl-surface);
  border: 1px solid var(--sl-border); border-radius: 16px; }
html body .stApp .st-key-lg_caja [data-testid="stMarkdownContainer"] { margin-bottom: 0 !important; }
html body .lg-sec { padding: 16px 0; border-bottom: 1px solid var(--sl-border); }
html body .lg-sec:last-child { border-bottom: 0; }
html body .stApp .lg-h { margin: 0 0 8px !important; padding: 0 !important; font-family: 'Archivo', var(--sl-font); font-stretch: 112%;
  font-size: 1.08rem !important; font-weight: 700 !important; color: var(--sl-text) !important; }
html body .lg-sec p, html body .lg-ul li { max-width: 72ch; font-size: .92rem; line-height: 1.6; color: var(--sl-text-2); }
html body .lg-sec p { margin: 0 0 6px !important; }
html body .lg-ul { margin: 0 !important; padding-left: 1.1rem !important; }
html body .lg-ul li { margin: 0 0 6px; }
html body .lg-sec b { color: var(--sl-text); }
html body .lg-sec a { color: var(--sl-accent); }
html body .lg-tabla { width: 100%; border-collapse: collapse; font-size: .86rem; margin-top: 4px; }
html body .lg-tabla th { text-align: left; font-weight: 600; color: var(--sl-muted); padding: 8px 10px 8px 0;
  border-bottom: 1px solid var(--sl-border); }
html body .lg-tabla td { padding: 8px 10px 8px 0; vertical-align: top; color: var(--sl-text-2); border-bottom: 1px solid var(--sl-border); }
html body .lg-tabla tr:last-child td { border-bottom: 0; }
@media (max-width: 640px) { html body .stApp .st-key-lg_caja { padding: 4px 16px 12px !important; } }
</style>"""
