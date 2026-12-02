"""ScoreLine AI: asistente de análisis deportivo basado exclusivamente en datos de la app.

- Lee el system prompt desde `scoreline-ai-system-prompt.md`.
- Plan gratuito: LIMITE_GRATIS preguntas por CICLO_CUPO; Pro: ilimitado. El conteo vive en el servidor
  (Firestore `ai_uso/{clave}`, con respaldo atómico en `ai_uso.json`).
- «Analizar partido con IA» (Inicio) es gratis para todos: llega con un partido_id, no gasta preguntas y se responde
  aunque el cupo esté agotado (el chat queda legible, sin campo para escribir).
- Si la pregunta nombra un equipo o jugador NBA, se adjuntan sus últimos partidos y la frecuencia de la línea
  preguntada (chatbot_datos.py), con los mismos datos del Analizador.
- Pro: más memoria de conversación, respuestas más completas y 10 partidos de contexto (gratis: 5).
- Usa claves de API desde `st.secrets` o variables de entorno (nunca en el navegador).
- Estilos en chatbot_estilo.py: el mismo cristal oscuro y dorado para todos; el plan se nota en los detalles.
"""
from __future__ import annotations

import base64
from datetime import date, datetime
import hashlib
from html import escape as _esc
import json
import os
import re as _re
import threading
from typing import Any

import requests
import streamlit as st
import streamlit.components.v1 as _comp

import chatbot_datos as cd
import chatbot_estilo
import planes

LIMITE_GRATIS = 3
CICLO_CUPO = "total"      # "total": 3 preguntas en total · "mes": 3 cada mes · "dia": 3 cada día
_SEC_ANALIZADOR = "📈 Analizador"   # misma clave que app.ANALIZADOR

# Lo que cambia entre planes
_MEMORIA = {"gratis": 4, "pro": 12}          # mensajes previos que recibe la IA
_MAX_TOKENS = {"gratis": 450, "pro": 900}
_PARTIDOS = {"gratis": 5, "pro": 10}          # partidos de contexto por equipo o jugador

_CARPETA = os.path.dirname(os.path.abspath(__file__))
_PROMPT_PATH = os.path.join(_CARPETA, "scoreline-ai-system-prompt.md")
_USO_LOCAL_PATH = os.path.join(_CARPETA, "ai_uso.json")
_LOCK = threading.Lock()

_ICONO_CORONA = ('<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M3 7l4.5 4L12 4l4.5 7L21 7l-1.8 '
                 '11.2a1 1 0 0 1-1 .8H5.8a1 1 0 0 1-1-.8z"/></svg>')


def _md_simple(txt: str) -> str:
    """Convierte Markdown básico (negrita, listas) a HTML seguro."""
    txt = _esc(txt)
    txt = _re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", txt)
    out = []
    for ln in txt.split("\n"):
        s = ln.strip()
        if not s:
            continue
        m = _re.match(r"^(?:[-•*]|\d+[.)])\s+(.+)$", s)
        out.append(f'<div class="slc-li"><span>{m.group(1)}</span></div>' if m else f'<div class="slc-p">{s}</div>')
    return "".join(out)


@st.cache_data(show_spinner=False)
def _leer_prompt() -> str:
    try:
        with open(_PROMPT_PATH, encoding="utf-8") as f:
            return f.read().strip()
    except OSError:
        return (
            "Eres ScoreLine AI, asistente de análisis deportivo. "
            "Responde en español usando solo los datos recibidos en <datos_app>. "
            "No des recomendaciones de apuestas ni asesoría legal."
        )


@st.cache_data(show_spinner=False)
def _img_b64(nombre_archivo: str) -> str:
    ruta = os.path.join(_CARPETA, "assets", nombre_archivo)
    try:
        with open(ruta, "rb") as f:
            return base64.b64encode(f.read()).decode("ascii")
    except OSError:
        return ""


def _robot_por_seccion(seccion: str) -> str:
    s = str(seccion or "").lower()
    if "nba" in s or "baloncesto" in s:
        return _img_b64("robot_nba.png") or _img_b64("robot_avatar.png")
    if "fútbol" in s or "futbol" in s:
        return _img_b64("robot_futbol.png") or _img_b64("robot_avatar.png")
    if "tenis" in s:
        return _img_b64("robot_tenis.png") or _img_b64("robot_avatar.png")
    return _img_b64("robot_avatar.png")


# ---------------------------------------------------------------------------
# Cupo gratuito en servidor (Firestore + respaldo local atómico)
# ---------------------------------------------------------------------------
def _periodo() -> str:
    hoy = date.today()
    return {"dia": hoy.isoformat(), "mes": hoy.strftime("%Y-%m")}.get(CICLO_CUPO, "total")


def _texto_periodo() -> str:
    """Complemento para los textos del cupo: «de hoy», «de este mes» o nada."""
    return {"dia": " de hoy", "mes": " de este mes"}.get(CICLO_CUPO, "")


def _h(raw: str) -> str:
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:32]


def _claves_uso() -> list[str]:
    """Contra qué se cuentan las preguntas gratis.
    · Con sesión: la cuenta (sigue igual aunque recargue la página, porque la sesión se restaura).
    · Sin sesión: el navegador (id «sl_disp» de sesiones.py) y, además, IP + navegador. Se usa el mayor de los
      conteos (más lo que guarda el propio navegador, ver consultas_usadas): recargar, salir y volver o abrir otra
      pestaña no devuelve las preguntas, y borrar lo guardado en el navegador tampoco basta."""
    periodo = _periodo()
    uid = planes.uid_actual()
    if uid:
        return [_h(f"u:{uid}:{periodo}")]
    claves = []
    try:
        import sesiones
        claves.append(_h(f"d:{sesiones.id_dispositivo()}:{periodo}"))
    except Exception:  # noqa: BLE001
        pass
    ua, ip = "", ""
    try:
        hdrs = st.context.headers or {}
        ua = str(hdrs.get("User-Agent") or hdrs.get("user-agent") or "")
        # solo la primera IP (la del visitante): los proxys de la cadena pueden cambiar entre visitas
        ip = str(hdrs.get("X-Forwarded-For") or hdrs.get("x-forwarded-for") or "").split(",")[0].strip()
        ip = ip or str(getattr(st.context, "ip_address", "") or "") or str(hdrs.get("Host") or "")
    except Exception:  # noqa: BLE001
        pass
    if ua or ip:
        claves.append(_h(f"g:{ip}|{ua}:{periodo}"))
    if not claves:
        if "_ai_anon_id" not in st.session_state:
            st.session_state["_ai_anon_id"] = os.urandom(8).hex()
        claves.append(_h(f"s:{st.session_state['_ai_anon_id']}:{periodo}"))
    return claves


def _clave_uso() -> str:
    """La clave principal (compatibilidad)."""
    return _claves_uso()[0]


def _leer_uso_local() -> dict[str, int]:
    if not os.path.exists(_USO_LOCAL_PATH):
        return {}
    try:
        with open(_USO_LOCAL_PATH, encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _escribir_uso_local(data: dict[str, int]) -> None:
    tmp = _USO_LOCAL_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, _USO_LOCAL_PATH)


def _usadas_en(clave: str) -> int:
    db = planes._obtener_firestore()
    if db is not None:
        try:
            snap = db.collection("ai_uso").document(clave).get()
            return int((snap.to_dict() or {}).get("count", 0)) if snap.exists else 0
        except Exception:  # noqa: BLE001
            pass
    with _LOCK:
        return int(_leer_uso_local().get(clave, 0))


def _uso_navegador() -> int:
    """Sin sesión: las preguntas que el navegador anotó como usadas (sesiones.uso_ai_local). Con sesión cuenta la cuenta."""
    if planes.uid_actual():
        return 0
    try:
        import sesiones
        return sesiones.uso_ai_local()
    except Exception:  # noqa: BLE001
        return 0


def consultas_usadas() -> int:
    """Preguntas gratis ya usadas: el mayor conteo entre las claves de quien pregunta (ver _claves_uso) y lo que anotó
    el navegador. Así no vuelven a cero aunque se pierda uno de los dos (p. ej. el servidor se reinicia sin Firestore)."""
    return max([_usadas_en(c) for c in _claves_uso()] + [_uso_navegador()])


def _anotar_en_navegador(n: int) -> None:
    if planes.uid_actual():
        return
    try:
        import sesiones
        sesiones.guardar_uso_ai(n)
    except Exception:  # noqa: BLE001
        pass


def _incrementar_uso() -> int:
    """Suma una pregunta. Todas las claves quedan en el mismo valor (el mayor + 1), así ninguna se queda atrás."""
    claves = _claves_uso()
    nuevo = consultas_usadas() + 1
    _anotar_en_navegador(nuevo)
    db = planes._obtener_firestore()
    if db is not None:
        try:
            for clave in claves:
                db.collection("ai_uso").document(clave).set(
                    {"count": nuevo, "periodo": _periodo(), "fecha": date.today().isoformat()}, merge=True)
            return nuevo
        except Exception:  # noqa: BLE001
            pass
    with _LOCK:
        data = _leer_uso_local()
        for clave in claves:
            data[clave] = nuevo
        _escribir_uso_local(data)
    return nuevo


def consultas_restantes() -> int | None:
    """Preguntas gratis que quedan, o None si el usuario es Pro."""
    if planes.es_pro():
        return None
    return max(0, LIMITE_GRATIS - consultas_usadas())


consultas_restantes_hoy = consultas_restantes   # nombre antiguo (movimiento.py lo usa para el globo del dock)


# ---------------------------------------------------------------------------
# Contexto real <datos_app>
# ---------------------------------------------------------------------------
def _limpiar_seccion(seccion: str) -> str:
    txt = _re.sub(r"[^\w\sáéíóúÁÉÍÓÚñÑ·-]", "", str(seccion or "")).strip()
    return txt or "Inicio"


def _construir_datos_app(seccion: str, extra: str = "") -> str:
    lineas = [f"Sección activa: {_limpiar_seccion(seccion)}", f"Fecha actual: {date.today().isoformat()}"]
    try:
        import inicio
        _, partidos = inicio._resumen_dia()
        if partidos:
            vivos = [m for m in partidos if m.get("state") == "in"]
            prox = [m for m in partidos if m.get("state") == "pre"]
            finales = [m for m in partidos if m.get("state") == "post"]

            def _fmt(m: dict[str, Any]) -> str:
                h, a = m.get("home") or {}, m.get("away") or {}
                st_m = m.get("state", "pre")
                if st_m == "in":
                    est = f"EN VIVO {h.get('score', '-')}-{a.get('score', '-')} ({m.get('hora', '')})"
                elif st_m == "post":
                    est = f"YA FINALIZADO (resultado pasado): {h.get('score', '-')}-{a.get('score', '-')}"
                else:
                    est = f"Programado (por jugarse): {m.get('hora', '')}"
                prob = m.get("prob")
                prob_txt = f" · Prob Local {prob}%" if prob is not None else ""
                return (
                    f"- [{m.get('deporte', '')} · {m.get('liga', '')}] "
                    f"{h.get('nombre', '?')} (Local) vs {a.get('nombre', '?')} (Visita): {est}{prob_txt}"
                )

            if vivos:
                lineas.append(f"PARTIDOS EN VIVO ({len(vivos)}):")
                lineas.extend(_fmt(m) for m in vivos[:12])
            if prox:
                lineas.append(f"PRÓXIMOS PARTIDOS POR JUGARSE ({len(prox)}, mostrando hasta 15):")
                lineas.extend(_fmt(m) for m in prox[:15])
            if finales:
                lineas.append(f"PARTIDOS YA FINALIZADOS / RESULTADOS PASADOS ({len(finales)}, NO son próximos):")
                lineas.extend(_fmt(m) for m in finales[:10])
        else:
            lineas.append("No hay partidos cargados en el resumen del día.")
    except Exception:  # noqa: BLE001
        lineas.append("Resumen de partidos no disponible en este momento.")
    if extra:
        lineas.append(extra)
    return "<datos_app>\n" + "\n".join(lineas) + "\n</datos_app>"


@st.cache_data(ttl=3600, show_spinner=False)
def _indices():
    """Equipos NBA y los índices de alias para detectar equipos y jugadores en las preguntas."""
    import ficha_equipos as fe
    equipos = fe._equipos()
    try:
        import analizador
        jugadores = analizador._jugadores()
    except Exception:  # noqa: BLE001
        jugadores = []
    return equipos, cd.indice_equipos(equipos), cd.indice_jugadores(jugadores)


def _apodo(nombre: str) -> str:
    partes = str(nombre).split()
    return " ".join(partes[-2:]) if partes[-1:] == ["Blazers"] else (partes[-1] if partes else nombre)


def _contexto_partido(partido_id: str) -> tuple[str, str]:
    """(línea para <datos_app>, encabezado de la respuesta local) del partido que se pidió analizar."""
    try:
        import inicio
        _, partidos = inicio._resumen_dia()
    except Exception:  # noqa: BLE001
        return "", ""
    m = next((p for p in partidos if str(p.get("id")) == str(partido_id)), None)
    if not m:
        return "", ""
    h, a = m.get("home") or {}, m.get("away") or {}
    hn, an = h.get("nombre", "Local"), a.get("nombre", "Visita")
    estado = {"in": f"en vivo {h.get('score')}-{a.get('score')}",
              "post": f"finalizado {h.get('score')}-{a.get('score')}"}.get(m.get("state"), f"por jugarse ({m.get('hora', '')})")
    ph, pa = m.get("prob_h"), m.get("prob_a")
    liga = m.get("liga", "")
    if ph is not None and pa is not None:
        prob = f"probabilidad ScoreLine: {hn} {ph}% / {an} {pa}%"
    else:
        prob = "sin probabilidad publicada"
    ctx = f"PARTIDO A ANALIZAR: {hn} (local) vs {an} (visita) · {liga} · {estado} · {prob}"
    local = f"**{hn} vs {an}** · {liga} · {estado}"
    if ph is not None and pa is not None:
        local += f"\n- Probabilidad ScoreLine: **{hn} {ph}%** · **{an} {pa}%** (favorito: **{hn if ph >= pa else an}**)"
    return ctx, local


def _analisis_entidades(pregunta: str, plan: str) -> dict:
    """Busca equipos o jugadores NBA en la pregunta y arma su contexto.

    Devuelve {"contexto", "local", "fuente", "acciones", "sigue"}; todo vacío si no se nombró a nadie."""
    out: dict[str, Any] = {"contexto": "", "local": "", "fuente": "", "acciones": [], "sigue": []}
    try:
        equipos, idx_e, idx_j = _indices()
        det = cd.detectar(pregunta, idx_e, idx_j, equipos)
    except Exception:  # noqa: BLE001
        return out
    if not det["equipos"] and not det["jugador"]:
        return out

    import ficha_equipos as fe
    tope = _PARTIDOS[plan]
    actual = fe._temporada_actual()
    temporadas = (actual, actual - 1)
    bloques, locales, n_usados = [], [], []

    def _ventana(q):
        pedida = q["ventana"] or tope
        if pedida > tope and plan == "gratis" and planes.promocionar():
            out["nota_pro"] = f"Con Pro analizo hasta {_PARTIDOS['pro']} partidos (el plan gratis usa {tope})."
        return min(pedida, tope if plan == "gratis" else 25)

    if det["jugador"]:
        j = det["jugador"]
        q = cd.leer_consulta(pregunta, True)
        n = _ventana(q)
        try:
            import analizador
            serie = analizador._serie_jugador(j["id"], temporadas, n)
        except Exception:  # noqa: BLE001
            serie = []
        if serie:
            bloques.append(cd.bloque_contexto(j["nombre"], serie, q))
            locales.append(cd.respuesta_local(j["nombre"], serie, q))
            n_usados.append(len(serie))
        out["acciones"].append({"label": f"Abrir {j['nombre']} en el Analizador", "tipo": "jugador", "id": j["id"]})
        otro = "rebotes" if q["campo"] == "PTS" else "puntos"
        out["sigue"] += [f"¿Cuántos {otro} promedia {j['nombre']}?", f"¿Cómo le va a {j['nombre']} de visita?"]

    for e in det["equipos"][: 1 if det["jugador"] else 2]:
        q = cd.leer_consulta(pregunta, False)
        n = _ventana(q)
        try:
            serie = fe._serie_equipo(e["id"], temporadas, n=n)
        except Exception:  # noqa: BLE001
            serie = []
        if serie:
            bloques.append(cd.bloque_contexto(e["nombre"], serie, q))
            locales.append(cd.respuesta_local(e["nombre"], serie, q))
            n_usados.append(len(serie))
        out["acciones"].append({"label": f"Abrir {_apodo(e['nombre'])} en el Analizador", "tipo": "equipo", "id": e["id"]})
        apodo = _apodo(e["nombre"])
        if q["campo"] != "pc":
            out["sigue"].append(f"¿Cuántos puntos reciben los {apodo}?")
        out["sigue"].append(f"¿Cuántas veces el partido de los {apodo} pasó 225 puntos?")

    out["contexto"] = "\n".join(bloques)
    out["local"] = "\n\n".join(locales)
    if out.get("nota_pro"):
        out["contexto"] += "\n" + out["nota_pro"]
        out["local"] += "\n" + out["nota_pro"]
    if n_usados:
        out["fuente"] = f"Últimos {max(n_usados)} partidos · datos ESPN"
    out["acciones"] = out["acciones"][:2]
    out["sigue"] = list(dict.fromkeys(out["sigue"]))[:2]
    return out


# ---------------------------------------------------------------------------
# Llamada a proveedor de IA en servidor (sin exponer claves)
# ---------------------------------------------------------------------------
def _secret(nombre: str) -> str:
    val = (os.environ.get(nombre) or "").strip()
    if val:
        return val
    try:
        return str(st.secrets.get(nombre, "") or "").strip()
    except Exception:  # noqa: BLE001
        return ""


def _llamar_openai_compatible(url, api_key, modelo, sys_prompt, historial, pregunta, max_tokens) -> str:
    """Llama a un endpoint compatible con Chat Completions (Groq, OpenRouter, OpenAI)."""
    msgs = [{"role": "system", "content": sys_prompt}]
    msgs.extend({"role": m["role"], "content": m["content"]} for m in historial)
    msgs.append({"role": "user", "content": pregunta})
    try:
        r = requests.post(
            url,
            headers={"Authorization": f"Bearer {api_key}"},
            json={"model": modelo, "messages": msgs, "temperature": 0.4, "max_tokens": max_tokens},
            timeout=25,
        )
        if r.ok:
            return (((r.json().get("choices") or [{}])[0].get("message") or {}).get("content") or "").strip()
    except requests.RequestException:
        pass
    return ""


def _respuesta_local_datos(pregunta: str, seccion: str, local_entidades: str = "") -> str:
    """Motor local gratuito basado en los datos reales de ScoreLine (sin API externa)."""
    q = pregunta.lower().strip()

    # 1. Reglas estrictas del prompt: juego problemático, apuestas, legal
    if any(w in q for w in ("perdiendo dinero", "deuda", "adicc", "no me control", "ansiedad", "ludopat", "recuperar dinero")):
        return (
            "Siento mucho que estés pasando por un momento difícil. "
            "Si sientes que estás perdiendo el control, hablar con un profesional o con un servicio de ayuda de tu país puede marcar la diferencia. "
            "Cuando quieras, sigo aquí para ayudarte únicamente con análisis deportivo."
        )
    if any(w in q for w in ("legal", "impuesto", "licencia", "regula", "prohibid")):
        return (
            "De temas legales no puedo orientarte. Para eso te conviene consultar fuentes oficiales o a un profesional. "
            "Si quieres, seguimos con el análisis de algún partido de hoy."
        )
    if any(w in q for w in ("apuesto", "apostar", "apuesta", "cuota", "combinada", "parlay", "casa de", "pick", "seguro que gana", "fijo")):
        return (
            "No doy recomendaciones de apuestas ni sugiero picks o cuotas, pero sí puedo ayudarte a entender el partido. "
            "Pregúntame por los partidos en vivo, los favoritos según ScoreLine o cómo interpretar nuestras métricas."
        )

    # 2. Equipo o jugador NBA con sus últimos partidos (mismos datos del Analizador)
    if local_entidades:
        return local_entidades

    # 3. Cargar partidos reales del día
    partidos: list[dict[str, Any]] = []
    try:
        import inicio
        _, partidos = inicio._resumen_dia()
    except Exception:  # noqa: BLE001
        partidos = []

    if any(w in q for w in ("métrica", "metrica", "expected", "como interpreto", "cómo interpreto", "qué significa",
                            "que significa", "probabilidad", "línea sugerida", "linea sugerida", "racha")):
        return (
            "Las métricas de **ScoreLine** combinan forma reciente, rendimiento como local/visita, ritmo de juego y promedios históricos:\n"
            "- **Prob. de victoria**: estimación porcentual basada en los datos disponibles (no es una certeza).\n"
            "- **Frecuencia**: cuántas veces se cumplió una línea en los últimos partidos (por ejemplo, 7 de 10).\n"
            "- **Línea sugerida**: la mediana de esos partidos redondeada a ,5, para que nunca empate.\n"
            "- **Racha**: partidos seguidos, desde el más reciente, en que se cumplió la línea."
        )

    if not partidos:
        return (
            "En este momento no tengo partidos cargados en el resumen del día. "
            "Puedes preguntarme por un equipo o jugador de la NBA, por ejemplo: **¿Cuántas veces los Celtics pasaron 115 puntos?**"
        )

    en_vivo = [m for m in partidos if m.get("state") == "in"]
    programados = [m for m in partidos if m.get("state") == "pre"]

    # 4. Búsqueda de equipo específico en la programación del día
    _stop = {
        "que", "qué", "como", "cómo", "para", "con", "hoy", "ayer", "mañana", "manana",
        "partido", "partidos", "quien", "quién", "gana", "tiene", "mejor", "sobre",
        "entre", "local", "visita", "cuando", "cuándo", "juega", "jugo", "jugó",
        "hora", "proximo", "próximo", "resultado", "marcador", "pero", "esta", "está",
        "hay", "los", "las", "del", "vivo", "favorito", "favoritos",
    }
    palabras = [p for p in _re.findall(r"[a-záéíóúñ0-9]{3,}", q) if p not in _stop]
    coincidencias = []
    for m in partidos:
        h = (m.get("home") or {}).get("nombre", "")
        a = (m.get("away") or {}).get("nombre", "")
        texto_m = f"{h} {a} {m.get('liga', '')} {m.get('deporte', '')}".lower()
        if any(w in texto_m for w in palabras):
            coincidencias.append(m)

    if coincidencias and palabras:
        activos = [m for m in coincidencias if m.get("state") in ("in", "pre")]
        pasados = [m for m in coincidencias if m.get("state") == "post"]
        pide_futuro = any(w in q for w in ("cuando", "cuándo", "juega", "hoy", "hora", "próximo", "proximo", "mañana", "manana"))
        lineas = []
        if activos:
            lineas.append("Esto es lo que encontré en la programación actual:")
            for m in activos[:4]:
                h, a = m.get("home") or {}, m.get("away") or {}
                est = f"EN VIVO {h.get('score', '-')}-{a.get('score', '-')}" if m.get("state") == "in" else f"Programado ({m.get('hora', '')})"
                prob = m.get("prob")
                prob_txt = f" · Estimación local: **{prob}%**" if prob is not None else ""
                lineas.append(f"- **{h.get('nombre', '?')}** vs **{a.get('nombre', '?')}** ({m.get('deporte', '')}) — {est}{prob_txt}")
        if pasados:
            if not activos and pide_futuro:
                lineas.append("No tengo un próximo partido programado para esa búsqueda. El más reciente **ya finalizó**:")
            elif not activos:
                lineas.append("Partidos ya finalizados:")
            else:
                lineas.append("También figura este resultado ya finalizado:")
            for m in pasados[:3]:
                h, a = m.get("home") or {}, m.get("away") or {}
                lineas.append(f"- **{h.get('nombre', '?')} {h.get('score', '-')} - {a.get('score', '-')} {a.get('nombre', '?')}** ({m.get('deporte', '')})")
        lineas.append("Las probabilidades son estimaciones con los datos de la app, no certezas.")
        return "\n".join(lineas)

    # 5. Partidos en vivo
    if any(w in q for w in ("vivo", "directo", "jugando", "ahora", "va ganando")):
        if not en_vivo:
            prox = programados[:3]
            if not prox:
                return "No hay partidos en vivo en este momento según los datos de ScoreLine."
            lineas = ["No hay partidos en vivo ahora mismo. Estos son los próximos del día:"]
            for m in prox:
                h, a = m.get("home") or {}, m.get("away") or {}
                lineas.append(f"- **{h.get('nombre', '?')}** vs **{a.get('nombre', '?')}** ({m.get('deporte', '')}) — {m.get('hora', '')}")
            return "\n".join(lineas)
        lineas = [f"Hay **{len(en_vivo)}** partido(s) en vivo ahora:"]
        for m in en_vivo[:5]:
            h, a = m.get("home") or {}, m.get("away") or {}
            prob = m.get("prob")
            prob_txt = f" · Prob. local {prob}%" if prob is not None else ""
            lineas.append(f"- **{h.get('nombre', '?')} {h.get('score', '-')} - {a.get('score', '-')} {a.get('nombre', '?')}** ({m.get('hora', '')}){prob_txt}")
        return "\n".join(lineas)

    # 6. Favorito / mayor probabilidad / partidos del día
    con_prob = [m for m in partidos if m.get("prob") is not None]
    if any(w in q for w in ("favorit", "mayor prob", "prob", "quien gana", "quién gana", "ventaja", "profundo", "destacado")) and con_prob:
        top = sorted(con_prob, key=lambda m: max(int(m["prob"]), 100 - int(m["prob"])), reverse=True)[:3]
        lineas = ["Según las estimaciones de ScoreLine, los duelos más inclinados hoy son:"]
        for m in top:
            h, a = m.get("home") or {}, m.get("away") or {}
            p_loc = int(m["prob"])
            fav = h.get("nombre", "Local") if p_loc >= 50 else a.get("nombre", "Visita")
            lineas.append(f"- **{h.get('nombre', '?')}** vs **{a.get('nombre', '?')}**: ventaja estimada para **{fav} ({max(p_loc, 100 - p_loc)}%)**")
        lineas.append("Son estimaciones con forma reciente y localía, nunca resultados seguros.")
        return "\n".join(lineas)
    if any(w in q for w in ("hoy", "partidos", "programa", "cartelera", "agenda")) and programados:
        lineas = [f"Hoy quedan **{len(programados)}** partido(s) por jugarse. Los primeros:"]
        for m in programados[:5]:
            h, a = m.get("home") or {}, m.get("away") or {}
            lineas.append(f"- **{h.get('nombre', '?')}** vs **{a.get('nombre', '?')}** ({m.get('deporte', '')}) — {m.get('hora', '')}")
        return "\n".join(lineas)

    # 7. Resumen general
    return (
        f"Estoy revisando **{_limpiar_seccion(seccion)}**. "
        f"Ahora hay **{len(en_vivo)}** partido(s) en vivo y **{len(programados)}** por jugarse. "
        "Pregúntame por un equipo o jugador NBA, por ejemplo: **¿Cuántas veces los Lakers pasaron 115 puntos?**"
    )


def _llamar_ia(pregunta: str, historial: list[dict[str, str]], datos_app: str, seccion: str = "",
               plan: str = "gratis", local_entidades: str = "") -> tuple[bool, str, bool]:
    """(ok, texto, vino_de_ia). Prueba los proveedores configurados y, si no hay ninguno, usa el motor local."""
    sys_prompt = _leer_prompt()
    if plan == "pro":
        sys_prompt += ("\n\n## Usuario Pro\nEl usuario tiene ScoreLine Pro: puedes extenderte hasta 8-10 frases, "
                       "desglosar local/visita, la tendencia de los últimos partidos y los factores a favor y en contra.")
    sys_prompt += "\n\n" + datos_app
    historial = [{"role": m["role"], "content": m["content"]} for m in historial[-_MEMORIA[plan]:]]
    max_tokens = _MAX_TOKENS[plan]

    # 1) Gemini API — Google AI Studio (tiene plan gratuito sin tarjeta)
    gem_key = _secret("GEMINI_API_KEY")
    if gem_key:
        modelo = _secret("GEMINI_MODEL") or "gemini-2.5-flash"
        contents = [{"role": "user" if m["role"] == "user" else "model", "parts": [{"text": m["content"]}]} for m in historial]
        contents.append({"role": "user", "parts": [{"text": pregunta}]})
        try:
            r = requests.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/{modelo}:generateContent",
                params={"key": gem_key},
                json={
                    "system_instruction": {"parts": [{"text": sys_prompt}]},
                    "contents": contents,
                    "generationConfig": {"temperature": 0.4, "maxOutputTokens": max_tokens},
                },
                timeout=25,
            )
            if r.ok:
                cands = r.json().get("candidates") or []
                if cands:
                    parts = (cands[0].get("content") or {}).get("parts") or []
                    txt = "".join(p.get("text", "") for p in parts).strip()
                    if txt:
                        return True, txt, True
        except requests.RequestException:
            pass

    # 2-3) Groq Cloud y OpenRouter (modelos gratuitos)
    for clave, url, modelo_env, modelo_def in (
        ("GROQ_API_KEY", "https://api.groq.com/openai/v1/chat/completions", "GROQ_MODEL", "llama-3.3-70b-versatile"),
        ("OPENROUTER_API_KEY", "https://openrouter.ai/api/v1/chat/completions", "OPENROUTER_MODEL",
         "meta-llama/llama-3.3-70b-instruct:free"),
    ):
        key = _secret(clave)
        if key:
            txt = _llamar_openai_compatible(url, key, _secret(modelo_env) or modelo_def, sys_prompt, historial, pregunta, max_tokens)
            if txt:
                return True, txt, True

    # 4) Anthropic Claude (opcional)
    ant_key = _secret("ANTHROPIC_API_KEY")
    if ant_key:
        try:
            import anthropic
            cli = anthropic.Anthropic(api_key=ant_key)
            resp = cli.messages.create(
                model=_secret("ANTHROPIC_MODEL") or "claude-haiku-5-5",
                max_tokens=max_tokens,
                system=sys_prompt,
                messages=historial + [{"role": "user", "content": pregunta}],
            )
            txt = "".join(getattr(b, "text", "") for b in resp.content).strip()
            if txt:
                return True, txt, True
        except Exception:  # noqa: BLE001
            pass

    # 5) OpenAI (opcional)
    oai_key = _secret("OPENAI_API_KEY")
    if oai_key:
        txt = _llamar_openai_compatible("https://api.openai.com/v1/chat/completions", oai_key,
                                        _secret("OPENAI_MODEL") or "gpt-4o-mini", sys_prompt, historial, pregunta, max_tokens)
        if txt:
            return True, txt, True

    # 6) Respaldo local gratuito con datos reales de ScoreLine (siempre disponible sin costo)
    return True, _respuesta_local_datos(pregunta, seccion, local_entidades), False


# ---------------------------------------------------------------------------
# Interfaz
# ---------------------------------------------------------------------------
def _sugerencias(seccion: str) -> list[str]:
    s = str(seccion or "").lower()
    if "vivo" in s:
        return ["¿Qué partidos están en vivo?", "¿Quién es favorito hoy?", "¿Cómo vienen los Lakers?"]
    if "analizador" in s:
        return ["¿Cuántas veces los Celtics pasaron 115 puntos?", "¿Qué es la línea sugerida?", "¿Cuántos puntos promedia Stephen Curry?"]
    if "nba" in s:
        return ["¿Cuántos puntos promedia LeBron James?", "¿Cuántas veces los Warriors pasaron 115 puntos?", "¿Qué partidos hay hoy?"]
    return ["¿Qué partidos hay hoy?", "¿Quién es favorito hoy?", "¿Cuántas veces los Lakers pasaron 115 puntos?"]


def _mensajes_html(msgs: list[dict], av_src: str, escribiendo: bool = False) -> str:
    filas = []
    for m in msgs:
        hora = f'<div class="slc-time">{_esc(m.get("ts", ""))}</div>' if m.get("ts") else ""
        if m["role"] == "user":
            filas.append(f'<div class="slc-row user"><div class="slc-bw"><div class="slc-bubble">{_esc(m["content"])}</div>'
                         f'{hora}</div></div>')
        else:
            fuente = f'<span class="slc-src">{_esc(m["fuente"])}</span>' if m.get("fuente") else ""
            filas.append(f'<div class="slc-row bot"><img class="slc-mav" src="{av_src}" alt="">'
                         f'<div class="slc-bw"><div class="slc-bubble">{_md_simple(m["content"])}</div>{fuente}{hora}</div></div>')
    if escribiendo:
        filas.append(f'<div class="slc-row bot"><img class="slc-mav" src="{av_src}" alt=""><div class="slc-bw">'
                     '<div class="slc-bubble"><span class="slc-typing"><span><i></i><i></i><i></i></span>Analizando datos…</span>'
                     '</div></div></div>')
    return f'<div class="slc-msgs" id="slc-msgs-box">{"".join(filas)}</div>'


def _bienvenida_html(mascot_src: str, es_pro: bool) -> str:
    if es_pro:
        titulo, texto = "Tu analista Pro", "Pregunta sin límite. Respondo con más detalle y con los últimos 10 partidos de cada equipo o jugador."
        perks = ["Ilimitado", "Memoria extendida", "Últimos 10 partidos"]
    else:
        titulo, texto = "Hola, soy ScoreLine AI", "Pregúntame por un equipo, jugador o partido. Uso los mismos datos que ves en la app."
        perks = ["Frecuencias", "Partidos de hoy", "Métricas"]
    chips = "".join(f"<span>{p}</span>" for p in perks)
    return (f'<div class="slc-welcome"><img src="{mascot_src}" alt=""><h4>{titulo}</h4><p>{texto}</p>'
            f'<div class="slc-perks">{chips}</div></div>')


def _abrir_en_analizador(tipo: str, ident: str) -> None:
    """Callback: abre el equipo o jugador en el Analizador (antes de que se dibujen los widgets)."""
    st.session_state["sl_deporte"] = "NBA"
    st.session_state["_sl_deporte_prev"] = "NBA"
    st.session_state["az_nba_tipo"] = "Equipos" if tipo == "equipo" else "Jugadores"
    st.session_state["az_a_eq" if tipo == "equipo" else "az_a_jug"] = ident
    st.session_state["seccion"] = _SEC_ANALIZADOR
    st.session_state["_sl_ai_drawer_open"] = False


def _pedir_pro(motivo: str) -> None:
    st.session_state["_sl_ai_drawer_open"] = False
    st.session_state["_abrir_modal_pro"] = motivo


def _cerrar() -> None:
    st.session_state["_sl_ai_drawer_open"] = False


def _nuevo_chat() -> None:
    st.session_state["sl_ai_msgs"] = []


_PIE_HTML = '<div class="slc-foot">ScoreLine AI analiza datos y no recomienda apuestas · +18</div>'


def panel_chat(seccion_actual: str = "") -> None:
    es_pro = planes.es_pro()
    plan = "pro" if es_pro else "gratis"
    restantes = None if es_pro else max(0, LIMITE_GRATIS - consultas_usadas())
    msgs_previos = st.session_state.get("sl_ai_msgs") or []
    pendiente_previo = st.session_state.get("sl_ai_pendiente") or {}
    # Con el cupo agotado, el análisis gratis de un partido igual se responde y se puede leer: el chat se muestra
    # normal pero sin campo para escribir (solo_analisis). Lo demás queda tras la tarjeta Pro.
    solo_analisis = restantes == 0 and (bool(pendiente_previo.get("partido_id"))
                                        or bool(msgs_previos and msgs_previos[-1].get("libre")))
    bloqueado = restantes == 0 and not solo_analisis

    av_b64 = _img_b64("robot_avatar.png")
    mascot_b64 = _robot_por_seccion(seccion_actual)
    av_src = f"data:image/png;base64,{av_b64}" if av_b64 else ""
    mascot_src = f"data:image/png;base64,{mascot_b64}" if mascot_b64 else av_src

    msgs: list[dict] = st.session_state.setdefault("sl_ai_msgs", [])
    st.markdown(chatbot_estilo.CSS, unsafe_allow_html=True)

    with st.container(key=f"sl_ai_drawer_{'pro' if es_pro else 'free'}"):
        # Cabecera
        with st.container(key="sl_ai_head"):
            c_head, c_rst, c_cls = st.columns([6.6, 0.9, 0.9], vertical_alignment="center")
            if es_pro:
                pill = f'<span class="slc-pill is-pro">{_ICONO_CORONA}Pro</span>'
                sub = "Ilimitado · memoria extendida · análisis profundo"
            else:
                pill = '<span class="slc-pill is-free">Gratis</span>'
                sub = "Asistente de análisis · en línea"
            c_head.markdown(
                f'<div class="slc-head"><div class="slc-av"><img src="{av_src}" alt=""><i></i></div>'
                f'<div class="slc-hinfo"><div class="slc-title"><b>ScoreLine AI</b>{pill}</div>'
                f'<div class="slc-sub">{sub}</div></div></div>',
                unsafe_allow_html=True,
            )
            if msgs and not bloqueado:
                c_rst.button("↺", key="sl_ai_clear", help="Nuevo chat", on_click=_nuevo_chat, use_container_width=True)
            c_cls.button("✕", key="sl_ai_close", help="Cerrar", on_click=_cerrar, use_container_width=True)

        # Cupo agotado: vista previa desenfocada y tarjeta Pro
        if bloqueado:
            fondo = _mensajes_html(msgs, av_src) if msgs else _bienvenida_html(mascot_src, False)
            with st.container(key="sl_ai_body"):
                if planes.promocionar():
                    cuerpo = ('<p>Con ScoreLine Pro sigues analizando partidos, equipos y jugadores sin límites.</p>'
                              '<ul><li>Preguntas ilimitadas</li><li>Respuestas más completas y con memoria</li>'
                              f'<li>Últimos {_PARTIDOS["pro"]} partidos de contexto</li><li>Todos los mercados del Analizador</li></ul>')
                else:   # sin promoción del Pro: solo se avisa que se acabó el cupo, sin invitar a pagar
                    cuerpo = '<p>Ya no te quedan preguntas para el chat.</p>'
                st.markdown(
                    f'<div class="slc-lock"><div class="slc-lock-bg">{fondo}</div><div class="slc-lock-card">'
                    f'<div class="slc-crown">{_ICONO_CORONA}</div>'
                    f'<h4>Usaste tus {LIMITE_GRATIS} preguntas gratis{_texto_periodo()}</h4>'
                    f'{cuerpo}'
                    '<p class="slc-lock-nota">«Analizar partido con IA» en Inicio sigue siendo gratis.</p>'
                    '</div></div>',
                    unsafe_allow_html=True,
                )
            with st.container(key="sl_ai_pie"):
                if planes.promocionar():
                    st.button("Desbloquear ScoreLine Pro", key="sl_ai_go_pro", use_container_width=True, on_click=_pedir_pro,
                              args=("Pregunta sin límites a ScoreLine AI con el plan Pro.",))
                st.markdown(_PIE_HTML, unsafe_allow_html=True)
            return

        # Cuerpo (lo único que se desplaza): cupo, mensajes y sugerencias. Cabecera y pie quedan fijos.
        with st.container(key="sl_ai_body"):
            # Cupo gratis: cuántas quedan
            if not es_pro:
                with st.container(key="sl_ai_meter"):
                    c_m, c_p = st.columns([3.3, 1.2], vertical_alignment="center")
                    barras = "".join(f'<i class="{"on" if i < restantes else ""}"></i>' for i in range(LIMITE_GRATIS))
                    c_m.markdown(
                        f'<div class="slc-meter{" is-low" if restantes <= 2 else ""}">'
                        f'<div class="slc-meter-top"><span>Preguntas gratis{_texto_periodo()}</span>'
                        f'<b>{restantes} de {LIMITE_GRATIS}</b></div>'
                        f'<div class="slc-meter-bar" style="--n:{LIMITE_GRATIS}">{barras}</div></div>',
                        unsafe_allow_html=True,
                    )
                    if planes.promocionar():
                        c_p.button("✦ Pro", key="sl_ai_meter_pro", use_container_width=True, on_click=_pedir_pro,
                                   args=("Preguntas ilimitadas y análisis más profundos con ScoreLine AI Pro.",))

            zona_chat = st.empty()
            zona_chat.markdown(_mensajes_html(msgs, av_src) if msgs else _bienvenida_html(mascot_src, es_pro),
                               unsafe_allow_html=True)
            if msgs:
                _comp.html(
                    "<script>try{var d=window.parent.document,c=d.querySelector('[class*=\"st-key-sl_ai_body\"]');"
                    'var b=c&&c.parentElement;if(b)b.scrollTo({top:b.scrollHeight,behavior:"smooth"});}catch(e){}</script>',
                    height=0, width=0,
                )

            pregunta_chip = None
            ultimo = msgs[-1] if msgs and msgs[-1].get("role") == "assistant" else None
            if ultimo and (ultimo.get("acciones") or ultimo.get("sigue")):
                for i, a in enumerate(ultimo.get("acciones") or []):
                    st.button(f"{a['label']} →", key=f"sl_ai_act_{i}", on_click=_abrir_en_analizador, args=(a["tipo"], a["id"]))
                for i, s in enumerate(ultimo.get("sigue") or []):
                    if st.button(s, key=f"sl_ai_next_{i}", use_container_width=True):
                        pregunta_chip = s
            elif not msgs and not solo_analisis:
                st.markdown('<div class="slc-label">Prueba con</div>', unsafe_allow_html=True)
                for i, s in enumerate(_sugerencias(seccion_actual)):
                    if st.button(s, key=f"sl_ai_sug_{i}", use_container_width=True):
                        pregunta_chip = s
                profundo = "Hazme un análisis profundo del partido más destacado de hoy"
                if es_pro:
                    if st.button("✦ Análisis profundo del partido destacado", key="sl_ai_chip_pro", use_container_width=True):
                        pregunta_chip = profundo
                elif planes.promocionar():
                    st.button("✦ Análisis profundo del partido destacado", key="sl_ai_chip_pro", use_container_width=True,
                              on_click=_pedir_pro, args=("Los análisis profundos de ScoreLine AI son parte del plan Pro.",))

            if solo_analisis:
                st.markdown(f'<div class="slc-cupo-fin">Usaste tus {LIMITE_GRATIS} preguntas gratis{_texto_periodo()}. '
                            'El análisis de partidos con IA sigue siendo gratis.</div>', unsafe_allow_html=True)

        # Pie fijo: campo para escribir (o el botón Pro si ya no quedan preguntas) y la nota legal
        texto, enviado = "", False
        with st.container(key="sl_ai_pie"):
            if solo_analisis:
                if planes.promocionar():
                    st.button("Desbloquear ScoreLine Pro", key="sl_ai_go_pro", use_container_width=True, on_click=_pedir_pro,
                              args=("Pregunta sin límites a ScoreLine AI con el plan Pro.",))
            else:
                with st.form("sl_ai_form", clear_on_submit=True, border=False):
                    c_inp, c_btn = st.columns([6.0, 1.0], vertical_alignment="center")
                    texto = c_inp.text_input("Mensaje", placeholder="Pregunta por un equipo, jugador o partido…",
                                             label_visibility="collapsed", key="sl_ai_input", max_chars=400)
                    enviado = c_btn.form_submit_button("➤", use_container_width=True)
            st.markdown(_PIE_HTML, unsafe_allow_html=True)

        pregunta = (pregunta_chip or (texto if enviado else "")).strip()
        mostrar, partido_id = pregunta, ""
        # Pedido que llega desde fuera del chat (p. ej. «Analizar partido con IA» de Inicio): se responde al abrir
        pendiente = st.session_state.pop("sl_ai_pendiente", None)
        if pendiente and not pregunta:
            pregunta = str(pendiente.get("pregunta") or "").strip()
            mostrar = str(pendiente.get("mostrar") or pregunta)
            partido_id = str(pendiente.get("partido_id") or "")
        if pregunta and solo_analisis and not partido_id:   # sin cupo solo se responde el análisis de un partido
            pregunta = ""
        if pregunta:
            msgs.append({"role": "user", "content": mostrar, "ts": datetime.now().strftime("%H:%M")})
            zona_chat.markdown(_mensajes_html(msgs, av_src, escribiendo=True), unsafe_allow_html=True)
            ent = _analisis_entidades(pregunta, plan)
            ctx_partido, local_partido = _contexto_partido(partido_id) if partido_id else ("", "")
            datos = _construir_datos_app(seccion_actual, "\n".join(x for x in (ctx_partido, ent["contexto"]) if x))
            local = "\n\n".join(x for x in (local_partido, ent["local"]) if x)
            historial = [m for m in msgs[:-1] if m.get("role") in ("user", "assistant")]
            ok, resp, de_ia = _llamar_ia(pregunta, historial, datos, seccion_actual, plan, local)
            msgs.append({
                "role": "assistant", "content": resp, "ts": datetime.now().strftime("%H:%M"),
                "fuente": ent["fuente"] or ("" if de_ia else "Datos de ScoreLine"),
                "acciones": ent["acciones"], "sigue": [] if solo_analisis else ent["sigue"],
                "libre": bool(partido_id),   # análisis de partido: gratis, no cuenta como pregunta
            })
            if ok and not es_pro and not partido_id:
                _incrementar_uso()
            st.rerun()


modal_chat = panel_chat
