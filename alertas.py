"""Alertas de tus favoritos: partido por empezar, cambio de estado de lesión y movimiento de línea.

Uso (en app.py, en la barra superior junto a la lupa; gratis para todos los usuarios):
    alertas.boton_barra()

Cómo funciona
  · Un fragmento revisa los favoritos cada 60 s en TODAS las secciones (no hace falta estar en Inicio).
  · Qué cuenta como favorito: tus equipos, y los jugadores (y sus equipos para los avisos de partido y de línea).
  · Los avisos nuevos viajan al navegador, donde movimiento.py los muestra como aviso en pantalla + sonido + notificación del
    sistema (si diste permiso). El navegador recuerda cuáles ya mostró, así que nunca se repiten.
  · Cada usuario tiene lo suyo (nada se comparte entre usuarios):
      - Ajustes (qué avisar y con cuántos minutos): en la cuenta (campo «alertas» del usuario) si inició sesión; si no,
        valen para la sesión y pasan a la cuenta cuando se registra o inicia sesión.
      - Lo que ya «vio» (estado de lesiones, línea de referencia de cada partido): en su sesión. La primera revisión solo
        toma el punto de partida: no avisa de lo que ya estaba así.
"""
import json
import time

import streamlit as st
import streamlit.components.v1 as components

import favoritos
import favoritos_datos as fd

CLAVE_CFG = "al_cfg"           # sesión: {"email": quién, "cfg": ajustes}
CLAVE_ESTADO = "al_estado"     # sesión: {"lesiones": {...}, "lineas": {...}}
_CLAVES_WIDGETS = ("al_partido", "al_lesion", "al_linea", "al_minutos")
CONFIG_BASE = {"partido": True, "lesion": True, "linea": True, "minutos": 30, "umbral": 1.0}
HORIZONTE_LINEA_MIN = 48 * 60          # solo se vigila la línea de partidos que empiezan en las próximas 48 h
MAX_HISTORIAL = 12


# ---------------------------------------------------------------- ajustes de cada usuario
def normalizar_config(datos) -> dict:
    """Ajustes completos y válidos a partir de lo guardado (lo que falte o venga mal toma el valor por defecto)."""
    datos = datos if isinstance(datos, dict) else {}
    cfg = dict(CONFIG_BASE)
    for k in ("partido", "lesion", "linea"):
        if isinstance(datos.get(k), bool):
            cfg[k] = datos[k]
    try:
        cfg["minutos"] = int(min(180, max(5, int(datos.get("minutos", cfg["minutos"])))))
    except (TypeError, ValueError):
        pass
    try:
        cfg["umbral"] = float(min(10.0, max(0.5, float(datos.get("umbral", cfg["umbral"])))))
    except (TypeError, ValueError):
        pass
    return cfg


def _email():
    try:
        import auth
        usr = auth.usuario_actual() if auth.esta_autenticado() else None
        return (usr or {}).get("email")
    except Exception:  # noqa: BLE001
        return None


def _de_la_cuenta(email):
    try:
        import auth
        return (auth._obtener_usuario(email) or {}).get("alertas")
    except Exception:  # noqa: BLE001
        return None


def cargar_config() -> dict:
    """Ajustes de ESTE usuario. Se leen de la cuenta una vez por sesión (o al iniciar/cerrar sesión)."""
    email = _email()
    actual = st.session_state.get(CLAVE_CFG)
    if not isinstance(actual, dict) or actual.get("email") != email:
        cuenta = _de_la_cuenta(email) if email else None
        if isinstance(cuenta, dict):
            cfg = normalizar_config(cuenta)
        elif email and isinstance(actual, dict):
            cfg = normalizar_config(actual.get("cfg"))      # inició sesión sin ajustes guardados: se quedan los de la sesión
        else:
            cfg = normalizar_config({})
        st.session_state[CLAVE_CFG] = {"email": email, "cfg": cfg}
        for k in _CLAVES_WIDGETS:                           # los interruptores vuelven a leer los ajustes de quien entró
            st.session_state.pop(k, None)
    return dict(st.session_state[CLAVE_CFG]["cfg"])


def guardar_config(cfg) -> bool:
    """Guarda en la sesión y, si hay sesión iniciada, en la cuenta. Devuelve si quedó guardado en la cuenta."""
    cfg = normalizar_config(cfg)
    email = _email()
    st.session_state[CLAVE_CFG] = {"email": email, "cfg": cfg}
    if not email:
        return False
    try:
        import auth
        registro = dict(auth._obtener_usuario(email) or {})
        if not registro:
            return False
        registro["alertas"] = cfg
        return bool(auth._guardar_usuario(email, registro))
    except Exception:  # noqa: BLE001
        return False


def _estado_sesion() -> dict:
    est = st.session_state.get(CLAVE_ESTADO)
    if not isinstance(est, dict):
        est = st.session_state[CLAVE_ESTADO] = {"lesiones": {}, "lineas": {}}
    return est


# ---------------------------------------------------------------- lógica (funciones puras: fáciles de probar)
def alerta(tipo, emoji, titulo, texto, ident, **extra) -> dict:
    """`texto` es el resumen en una línea (respaldo y cuerpo de la notificación del sistema). `extra` trae lo estructurado
    del aviso v2 que dibuja movimiento.py: kicker, titulo2, sub, equipos, jugador, chips, movs, lineas, nivel, icono."""
    base = {"id": ident, "tipo": tipo, "emoji": emoji, "titulo": titulo, "texto": texto}
    if extra:
        base.update(extra, v=2)
    return base


def equipo_datos(abrev, nombre=None, fav=False) -> dict:
    return {"abrev": str(abrev or "?"), "nombre": nombre or str(abrev or "?"), "url": fd.escudo(abrev), "fav": bool(fav)}


def explicar_estado(estado):
    """(etiqueta, frase que explica qué significa para el próximo partido). Estado vacío = ya no figura en el reporte."""
    e = str(estado or "").lower()
    if not estado:
        return "Disponible", "Ya no figura en el reporte de lesiones: queda disponible para jugar."
    nivel = fd.nivel_lesion(estado)
    if nivel == "out":
        return "Fuera", "No jugará el próximo partido."
    if nivel == "dudoso":
        return "Dudoso", "Es poco probable que juegue; lo más normal es que se quede fuera."
    if nivel == "probable":
        return "Probable", "Lo más probable es que juegue."
    if "day" in e:
        return "Día a día", "Su participación se decide el mismo día del partido."
    return "En duda", "Es una incógnita: se confirma poco antes del partido."


def _favorito(spread_local, local, visita):
    """(equipo favorito, puntos de ventaja esperada) según el handicap del local; (None, 0) si está parejo o no hay dato."""
    if spread_local is None or spread_local == 0:
        return None, 0.0
    return (local, abs(spread_local)) if spread_local < 0 else (visita, abs(spread_local))


def explicar_favorito(spread_local, local, visita):
    """Frase sobre quién es favorito según el handicap; '' si no hay dato."""
    if spread_local is None:
        return ""
    fav, pts = _favorito(spread_local, local, visita)
    return f"El mercado ve a {fav} como favorito por {pts:g} pts." if fav else "El mercado lo ve parejo."


def explicar_handicap(a, b, local, visita):
    """Explica en palabras qué cambió al pasar el handicap del local de `a` a `b`."""
    fa, pa = _favorito(a, local, visita)
    fb, pb = _favorito(b, local, visita)
    if fa is None and fb is None:
        return "El partido sigue parejo."
    if fa is None:
        return f"{fb} pasa a ser favorito por {pb:g} pts."
    if fb is None:
        return f"{fa} deja de ser favorito: el partido queda parejo."
    if fa != fb:
        return f"Cambio de favorito: ahora lo es {fb} (por {pb:g} pts); antes lo era {fa}."
    if pb > pa:
        return f"{fb} es más favorito: su ventaja esperada pasa de {pa:g} a {pb:g} pts."
    return f"{fb} es menos favorito: su ventaja esperada baja de {pa:g} a {pb:g} pts."


def movimientos_linea(ref, actual, umbral, local, visita) -> list[dict]:
    """Cada mercado que se movió >= umbral, ya explicado. Mismo criterio que movimiento_linea()."""
    out = []
    for clave in ("spread", "total"):
        x, y = ref.get(clave), actual.get(clave)
        if x is None or y is None or abs(y - x) < umbral:
            continue
        d = round(y - x, 2)
        if clave == "spread":
            et, de, a_txt, txt = f"Handicap {local}", f"{x:+g}", f"{y:+g}", explicar_handicap(x, y, local, visita)
        else:
            et, de, a_txt = "Total de puntos", f"{x:g}", f"{y:g}"
            txt = f"El mercado espera {'más' if d > 0 else 'menos'} puntos en el partido ({abs(d):g} {'más' if d > 0 else 'menos'})."
        out.append({"etiqueta": et, "de": de, "a": a_txt, "delta": f"{abs(d):g}", "sube": d > 0, "texto": txt})
    return out


def cambio_lesion(prev, actual):
    """Texto del cambio de estado, o None si no hay cambio. '' = sin reporte."""
    if prev == actual:
        return None
    a = actual or "sin reporte"
    if not actual:
        return "ya no figura en el reporte de lesiones"
    if not prev:
        return f"ahora figura como {actual}"
    return f"{prev} → {a}"


def movimiento_linea(ref, actual, umbral):
    """Texto si la línea se movió >= umbral respecto de la de referencia (handicap del local o total); si no, None.
    `ref` y `actual` son dicts {spread, total}."""
    partes = []
    for clave, etiqueta in (("spread", "Handicap local"), ("total", "Total")):
        a, b = ref.get(clave), actual.get(clave)
        if a is not None and b is not None and abs(b - a) >= umbral:
            partes.append(f"{etiqueta} {a:+g} → {b:+g}" if clave == "spread" else f"{etiqueta} {a:g} → {b:g}")
    return " · ".join(partes) or None


def _objetivos():
    """Equipos a vigilar: favoritos directos + el equipo de cada jugador favorito. {id_equipo: [quién lo pidió]}."""
    mapa = fd.mapa_equipos()
    out = {}
    for tid in favoritos.equipos():
        if tid in mapa:
            out.setdefault(tid, []).append(mapa[tid]["nombre"])
    info = fd.jugadores_info()
    for pid in favoritos.jugadores():
        eq = fd.equipo_de_jugador(pid)
        if eq:
            out.setdefault(eq["id"], []).append(info.get(pid, {}).get("nombre", f"Jugador {pid}"))
    return out


def revisar(cfg, ahora=None, estado=None) -> list[dict]:
    """Calcula los avisos NUEVOS y actualiza `estado` (lo que este usuario ya vio; por defecto, el de su sesión).
    No toca la interfaz."""
    ahora = ahora or int(time.time())
    if estado is None:
        estado = _estado_sesion()
    est_les = estado.setdefault("lesiones", {})
    est_lin = estado.setdefault("lineas", {})
    avisos, mapa = [], fd.mapa_equipos()
    objetivos = _objetivos()
    fd.precargar(list(objetivos), favoritos.jugadores())   # pide todo a la vez; el resto sale de la caché

    # --- partido por empezar y movimiento de línea (por equipo; un partido entre dos favoritos avisa una sola vez)
    vistos_evento = set()
    for tid, quienes in objetivos.items():
        prox = fd.calendario_seguro(tid).get("proximo")
        if not prox or prox["evento"] in vistos_evento:
            continue
        vistos_evento.add(prox["evento"])
        _, mins = fd.cuando(prox["fecha"])
        if mins is None:
            continue
        eq = mapa.get(tid, {})
        local, visita = (eq.get("abrev", "?"), prox["rival"]) if prox["local"] else (prox["rival"], eq.get("abrev", "?"))
        duelo = f"{visita} @ {local}"
        mio = equipo_datos(eq.get("abrev", "?"), eq.get("nombre"), fav=True)
        rival = equipo_datos(prox["rival"], prox["rival_nombre"] or prox["rival"])
        loc_d, vis_d = (mio, rival) if prox["local"] else (rival, mio)
        hora = fd.cuando(prox["fecha"])[0]
        lin = fd.linea(prox["evento"], prox["fecha"]) if -5 <= mins <= HORIZONTE_LINEA_MIN else None

        if cfg["partido"] and prox.get("estado") == "pre" and 0 <= mins <= cfg["minutos"]:
            extra = ""
            if lin:
                extra = " · " + " · ".join(x for x in (str(lin["txt"]) if lin.get("txt") else "",
                                                       f'total {lin["total"]:g}' if lin.get("total") is not None else "") if x)
            siguiendo = ", ".join(dict.fromkeys(quienes))
            frases = [f"Lo ves porque sigues a {siguiendo}."]
            if lin:
                fav = explicar_favorito(lin.get("spread_local"), local, visita)
                if fav:
                    frases.append(fav)
                if lin.get("total") is not None:
                    frases.append(f'Se esperan unos {lin["total"]:g} puntos entre los dos equipos.')
            chips = ([{"k": "Handicap", "t": str(lin["txt"])}] if lin and lin.get("txt") else []) + \
                    ([{"k": "Total", "t": f'{lin["total"]:g}'}] if lin and lin.get("total") is not None else [])
            cuenta = fd.cuenta_regresiva(mins)
            avisos.append(alerta("partido", "🏀", "Tu favorito juega pronto",
                                 f'{duelo} {cuenta} ({siguiendo}){extra}', f'ini:{prox["evento"]}',
                                 kicker="Partido por empezar", titulo2=f"Empieza {cuenta}", nivel="info", equipos=[vis_d, loc_d], sede="@",
                                 sub=f'{vis_d["nombre"]} @ {loc_d["nombre"]} · {hora}', chips=chips, lineas=frases, icono=mio["url"],
                                 cuerpo=f'{vis_d["nombre"]} @ {loc_d["nombre"]} empieza {cuenta} ({hora}). ' + " ".join(frases)))

        if cfg["linea"] and lin and prox.get("estado") == "pre":
            actual = {"spread": lin.get("spread_local"), "total": lin.get("total")}
            ref = est_lin.get(prox["evento"])
            if ref is None:
                est_lin[prox["evento"]] = actual                       # punto de partida: no avisa
            else:
                texto = movimiento_linea(ref, actual, cfg["umbral"])
                if texto:
                    movs = movimientos_linea(ref, actual, cfg["umbral"], local, visita)
                    signos = {m["sube"] for m in movs}
                    nivel = ("sube" if True in signos else "baja") if len(signos) == 1 else "info"
                    avisos.append(alerta("linea", "📈", "Se movió la línea", f"{duelo}: {texto}", f'lin:{prox["evento"]}:{ahora}',
                                         kicker="Línea movida", titulo2="El mercado ajustó la línea", nivel=nivel, equipos=[vis_d, loc_d], sede="@",
                                         sub=f'{vis_d["nombre"]} @ {loc_d["nombre"]} · {hora}', movs=movs, icono=mio["url"],
                                         lineas=[f'Te avisamos porque cambió {cfg["umbral"]:g} pts o más desde la última referencia.'],
                                         cuerpo=f'{vis_d["nombre"]} @ {loc_d["nombre"]}: ' + " ".join(f'{m["etiqueta"]} {m["de"]} → {m["a"]}. {m["texto"]}' for m in movs)))
                    est_lin[prox["evento"]] = actual                   # nueva referencia: el siguiente aviso mide desde aquí

    # --- lesiones de jugadores favoritos
    if cfg["lesion"] and favoritos.jugadores():
        les = fd.lesiones()
        if les is not None:                                            # None = no se pudo leer: no se compara (evita falsos «ya no figura»)
            info = fd.jugadores_info()
            for pid in favoritos.jugadores():
                actual = (les.get(pid) or {}).get("estado", "")
                if pid not in est_les:
                    est_les[pid] = actual                              # punto de partida
                    continue
                texto = cambio_lesion(est_les[pid], actual)
                if texto:
                    nombre = info.get(pid, {}).get("nombre", f"Jugador {pid}")
                    x = les.get(pid) or {}
                    det = " · ".join(v for v in (x.get("lesion"), f'regreso est. {x["regreso"]}' if x.get("regreso") else "") if v)
                    et_n, frase = explicar_estado(actual)
                    et_p = explicar_estado(est_les[pid])[0] if est_les[pid] else "Sin reporte"
                    nivel_n = fd.nivel_lesion(actual) if actual else "ok"
                    nivel_p = fd.nivel_lesion(est_les[pid]) if est_les[pid] else "ok"
                    eqj = fd.equipo_de_jugador(pid)
                    eq_d = equipo_datos(eqj["abrev"], eqj["nombre"], fav=True) if eqj else None
                    chips = [{"k": "Antes", "t": et_p, "c": nivel_p}, {"k": "Ahora", "t": et_n, "c": nivel_n}]
                    if x.get("lesion"):
                        chips.append({"k": "Lesión", "t": x["lesion"]})
                    if x.get("regreso"):
                        chips.append({"k": "Regreso est.", "t": x["regreso"]})
                    avisos.append(alerta("lesion", "🩹", "Cambió el estado de lesión", f'{nombre}: {texto}' + (f" ({det})" if det else ""),
                                         f"les:{pid}:{ahora}", kicker="Estado de lesión", nivel=nivel_n, titulo2=f"{et_p} → {et_n}",
                                         jugador={"nombre": nombre, "foto": fd.foto(pid), "equipo": eq_d, "sub": eqj["nombre"] if eqj else ""},
                                         chips=chips, lineas=[frase], icono=fd.foto(pid),
                                         cuerpo=f"{nombre}: {et_p} → {et_n}. {frase}" + (f" {det}." if det else "")))
                    est_les[pid] = actual

    # limpiar referencias de partidos que ya pasaron (el diccionario no crece sin límite)
    if len(est_lin) > 80:
        estado["lineas"] = dict(list(est_lin.items())[-60:])
    return avisos


# ---------------------------------------------------------------- entrega al navegador
# Punto rojo en la campana cuando llegan avisos nuevos: se marca en <html data-sl-notif-nuevas> (React nunca toca ese
# atributo, así que sobrevive a las recargas) y se borra al abrir la campana. El script vive en la página, no en el
# iframe del componente, para seguir funcionando cuando el iframe desaparece.
_JS_PUNTO = (
    "(function(){var D=document;D.documentElement.setAttribute('data-sl-notif-nuevas','1');"
    "if(window.__slNotifClic)return;window.__slNotifClic=1;"
    "D.addEventListener('click',function(e){if(e.target&&e.target.closest&&e.target.closest('.st-key-sl_top_notif button'))"
    "D.documentElement.removeAttribute('data-sl-notif-nuevas');},true);})();"
)


def _enviar(avisos):
    """Pasa los avisos a movimiento.py (ya instalado en la página) y enciende el punto de la campana.
    Reintenta unos segundos si movimiento.py aún no está listo."""
    if not avisos:
        return
    carga = json.dumps(avisos, ensure_ascii=True).replace("</", "<\\/")
    punto = json.dumps(_JS_PUNTO)
    components.html(
        "<script>(function(){var P=window.parent;try{var s=P.document.createElement('script');s.textContent=" + punto + ";"
        "P.document.head.appendChild(s);s.remove();}catch(e){}"
        "var A=" + carga + ",n=0;(function t(){var p=P&&P.__pl;"
        "if(p&&p.alertas){p.alertas(A);return}if(n++<25)setTimeout(t,400)})()})()</script>", height=0)


# Botón para pedir permiso de notificaciones del sistema. Va en un iframe (components.html) porque el permiso hay que
# pedirlo dentro del mismo clic. Toma los colores de la página para verse igual en claro y en oscuro.
_BOTON_NOTIF = """
<style>html,body{margin:0;background:transparent;font-family:Inter,system-ui,sans-serif}
button{display:flex;align-items:center;justify-content:center;gap:8px;width:100%;height:40px;padding:0 12px;border-radius:10px;
  border:1px solid var(--bd,#E4E4E7);background:var(--bg,#fff);color:var(--tx,#18181B);font:600 .84rem Inter,system-ui,sans-serif;cursor:pointer}
button:hover:not(:disabled){border-color:var(--ac,#4F46E5)}
button:disabled{cursor:default;opacity:.85}</style>
<button id="b" type="button">Activar avisos del navegador</button>
<script>
(function(){var P=window.parent,b=document.getElementById('b');
try{var app=P.document.querySelector('.stApp')||P.document.documentElement,cs=P.getComputedStyle(app),r=document.documentElement.style;
  [['--bd','--sl-ib-bd'],['--bg','--sl-ib-bg'],['--tx','--sl-text'],['--ac','--sl-accent']].forEach(function(x){
    var v=cs.getPropertyValue(x[1]).trim();if(v)r.setProperty(x[0],v);});}catch(e){}
function pintar(){var N=P&&P.Notification;
  if(!N){b.textContent='Este navegador no admite notificaciones';b.disabled=true;return}
  if(N.permission==='granted'){b.textContent='\\u2713 Avisos del navegador activados';b.disabled=true;}
  else if(N.permission==='denied'){b.textContent='Avisos bloqueados en este navegador';b.disabled=true;}
  else{b.textContent='Activar avisos del navegador';}}
b.onclick=function(){var N=P.Notification;if(!N)return;
  (N.requestPermission()||Promise.resolve()).then(function(){pintar();
    if(N.permission==='granted'&&P.__pl&&P.__pl.alertas){P.__pl.alertas([{id:'prueba:'+Date.now(),emoji:'\\uD83D\\uDD14',titulo:'Avisos activados',texto:'As\\u00ed te llegar\\u00e1n las alertas de tus favoritos.',tipo:'prueba'}])}});};
pintar();})();
</script>
"""

_MINUTOS = [10, 15, 30, 45, 60]


def _guardar_config():
    """Callback de los interruptores de la campana: guarda los ajustes de este usuario."""
    cfg = cargar_config()
    for k, clave in (("partido", "al_partido"), ("lesion", "al_lesion"), ("linea", "al_linea"), ("minutos", "al_minutos")):
        if clave in st.session_state:
            cfg[k] = st.session_state[clave]
    guardar_config(cfg)


def _probar():
    st.session_state["al_prueba"] = True


@st.fragment(run_every=60)
def _vigilar():
    """Revisa los favoritos cada 60 s (también con la campana cerrada) y dibuja la lista de avisos de la campana."""
    cfg = cargar_config()
    hist = st.session_state.setdefault("al_hist", [])
    nuevos = []
    if st.session_state.pop("al_prueba", False):
        nuevos.append(alerta("prueba", "🔔", "Aviso de prueba", "Así se verá y sonará una alerta de tus favoritos.", f"prueba:{int(time.time() * 1000)}",
                             kicker="Aviso de prueba", titulo2="Así te llegarán las alertas", nivel="info", sede="@",
                             equipos=[equipo_datos("BOS", "Boston Celtics"), equipo_datos("LAL", "Los Angeles Lakers", fav=True)],
                             sub="Ejemplo con dos equipos (★ = tu favorito)", chips=[{"k": "Handicap", "t": "LAL -3.5"}, {"k": "Total", "t": "221.5"}],
                             lineas=["Pasa el mouse por encima para pausar el tiempo y usa la ✕ para cerrarlo cuando quieras."]))
    # La primera pasada de la sesión no revisa: así no frena el arranque de la página. Revisa desde el minuto siguiente.
    primera = not st.session_state.get("al_listo")
    st.session_state["al_listo"] = True
    if (cfg["partido"] or cfg["lesion"] or cfg["linea"]) and favoritos.hay_favoritos() and not primera:
        try:
            nuevos += revisar(cfg)
        except Exception:  # noqa: BLE001 - una falla de red no debe romper la barra
            pass
    if nuevos:
        _enviar(nuevos)
        hora = time.strftime("%H:%M")
        hist[:0] = [{**a, "hora": hora} for a in nuevos]
        del hist[MAX_HISTORIAL:]
    if hist:
        filas = "".join(f'<div class="sl-notif-item"><span class="sl-notif-emo">{_esc(a.get("emoji", "🔔"))}</span>'
                        f'<div><p>{_esc(a["texto"])}</p><small>{_esc(a["hora"])}</small></div></div>' for a in hist[:6])
        st.markdown(f'<div class="sl-notif-lista">{filas}</div>', unsafe_allow_html=True)
    else:
        txt = ("Vigilando tus favoritos. Aquí aparecerán los avisos." if favoritos.hay_favoritos()
               else "Marca equipos o jugadores con ★ para recibir avisos de sus partidos, lesiones y líneas.")
        st.markdown(f'<div class="sl-notif-vacio"><span>🔔</span><p>{_esc(txt)}</p></div>', unsafe_allow_html=True)


def _esc(t):
    from html import escape
    return escape(str(t))


def boton_barra():
    """Campana de la barra superior (gratis para todos): avisos recientes, qué avisar y permiso del navegador.
    Lleva dentro la vigilancia de favoritos, que corre cada 60 s en todas las secciones."""
    cfg = cargar_config()
    with st.popover("Notificaciones", icon=":material/notifications:", key="sl_top_notif",
                    help="Avisos de tus favoritos"):
        st.markdown('<div class="sl-notif-cab"><b>Notificaciones</b><span>Avisos de tus equipos y jugadores favoritos</span></div>',
                    unsafe_allow_html=True)
        _vigilar()
        st.markdown('<div class="sl-notif-sub">Avísame cuando</div>', unsafe_allow_html=True)
        st.toggle("Un partido esté por empezar", cfg["partido"], key="al_partido", on_change=_guardar_config)
        if "al_minutos" not in st.session_state:
            st.session_state["al_minutos"] = cfg["minutos"] if cfg["minutos"] in _MINUTOS else 30
        st.selectbox("Anticipación", _MINUTOS, key="al_minutos", format_func=lambda m: f"{m} minutos antes",
                     on_change=_guardar_config, label_visibility="collapsed",
                     disabled=not st.session_state.get("al_partido", cfg["partido"]))
        st.toggle("Cambie el estado de una lesión", cfg["lesion"], key="al_lesion", on_change=_guardar_config)
        st.toggle("Se mueva la línea", cfg["linea"], key="al_linea", on_change=_guardar_config)
        components.html(_BOTON_NOTIF, height=44)
        st.button("Probar un aviso", on_click=_probar, use_container_width=True, key="al_probar", icon=":material/campaign:")


def panel():
    """Nombre antiguo: las notificaciones ya no van en el menú lateral sino en la campana de la barra superior."""
    boton_barra()
