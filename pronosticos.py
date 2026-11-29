"""Pronósticos ScoreLine: el pick de cada partido, guardado ANTES de que termine y calificado al final.

Por qué se guarda: ESPN borra la línea de mercado cuando el partido termina, así que el pronóstico no se puede
recalcular después. Cada partido que se ve «por jugar» o «en juego» con línea publicada queda registrado con su pick;
al verlo «finalizado» se califica (cumplido / fallado). Así el % de acierto es honesto: solo cuenta lo que se
pronosticó antes del resultado.

Almacenamiento: Firestore (colección «pronosticos») si está configurado; si no, .cache_box/pronosticos.json.
Plan gratis: 3 pronósticos de hoy visibles; el resto, con ScoreLine Pro.
"""
from __future__ import annotations

import json
import os
import re
import textwrap
import threading
from datetime import datetime, timedelta
from html import escape as _esc
from zoneinfo import ZoneInfo

import streamlit as st

import planes

GRATIS_VISIBLES = 3
DIAS_HISTORIAL = 7
_TZ = ZoneInfo("America/Santiago")
_RUTA = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".cache_box", "pronosticos.json")
_LOCK = threading.Lock()
_ESCRITOS: dict[str, tuple] = {}   # id -> (estado, ¿tiene líneas?) ya guardado (evita reescribir en cada ejecución)
_MEMORIA_TESTS: dict | None = None   # los tests lo apuntan a un dict para no tocar disco ni Firestore


# ---------------------------------------------------------------- lógica pura
def _norm(txt: str) -> str:
    return re.sub(r"[^a-z0-9]", "", str(txt or "").lower())


def _equipo_de_linea(nombre: str, m: dict) -> str | None:
    """'home' / 'away' según a quién nombra la línea («BOS -5.5», «U. de Chile -115»)."""
    n = _norm(nombre)
    if not n:
        return None
    for lado in ("home", "away"):
        t = m.get(lado) or {}
        for cand in (t.get("abrev"), t.get("nombre")):
            c = _norm(cand)
            if c and (c == n or c.startswith(n) or n.startswith(c)):
                return lado
    return None


def _prob_moneyline(v: float) -> float:
    """Probabilidad implícita de una cuota americana, sin el margen de la casa (aprox.)."""
    p = (-v / (-v + 100)) if v < 0 else (100 / (v + 100))
    return p * 0.95


def calcular_pick(m: dict) -> dict | None:
    """Pick previo al partido a partir de la línea de mercado, o None si no hay línea legible.

    Devuelve {"tipo": "gana" | "doble", "lado": "home" | "away", "prob": 0..100}.
    En fútbol, si nadie es claro favorito, el pick es «X o empate» (doble oportunidad)."""
    txt = str(m.get("linea_txt") or "").strip()
    if not txt:
        return None
    futbol = "NBA" not in str(m.get("deporte") or "") and "NBA" not in str(m.get("liga") or "")
    if txt.upper() in ("EVEN", "PK", "PICK", "PICK'EM"):
        return {"tipo": "doble" if futbol else "gana", "lado": "home", "prob": 70 if futbol else 52}
    r = re.match(r"^\s*(.+?)\s*([+-]?\d+(?:\.\d+)?)\s*$", txt)
    if not r:
        return None
    lado = _equipo_de_linea(r.group(1), m)
    if lado is None:
        return None
    otro = "away" if lado == "home" else "home"
    v = float(r.group(2))
    if abs(v) >= 100:   # cuota americana (moneyline)
        p = _prob_moneyline(v)
        if not futbol:
            return {"tipo": "gana", "lado": lado if p >= 0.5 else otro, "prob": round(100 * max(p, 1 - p))}
        if p >= 0.55:
            return {"tipo": "gana", "lado": lado, "prob": round(100 * p)}
        if p >= 0.38:
            return {"tipo": "doble", "lado": lado, "prob": round(100 * min(p + 0.26, 0.9))}
        return {"tipo": "doble", "lado": otro, "prob": round(100 * min(1 - p, 0.9))}
    # hándicap (puntos): negativo = el equipo nombrado es favorito
    fav = lado if v <= 0 else otro
    prob = round(100 * min(0.88, 0.5 + abs(v) * 0.03))
    if futbol and abs(v) < 0.75:
        return {"tipo": "doble", "lado": fav, "prob": max(prob, 66)}
    return {"tipo": "gana", "lado": fav, "prob": max(prob, 52)}


def texto_pick(pick: dict, m: dict) -> str:
    nombre = (m.get(pick["lado"]) or {}).get("nombre") or "Local"
    return f"Gana {nombre}" if pick["tipo"] == "gana" else f"{nombre} o empate"


def cumple(pick: dict, hs, as_) -> bool | None:
    """¿El marcador cumple el pick? None si el marcador no es numérico."""
    try:
        h, a = float(hs), float(as_)
    except (TypeError, ValueError):
        return None
    propio, rival = (h, a) if pick["lado"] == "home" else (a, h)
    return propio > rival if pick["tipo"] == "gana" else propio >= rival


def _dia(fecha_iso: str) -> str:
    try:
        return datetime.fromisoformat(str(fecha_iso).replace("Z", "+00:00")).astimezone(_TZ).date().isoformat()
    except (TypeError, ValueError):
        return datetime.now(_TZ).date().isoformat()


def _clave(m: dict) -> str:
    return f"{m.get('liga_slug') or _norm(m.get('liga')) or 'x'}_{m.get('id')}"


def registro_de(m: dict, pick: dict) -> dict:
    eq = lambda t: {"nombre": t.get("nombre", ""), "abrev": t.get("abrev", ""), "logo": t.get("logo", "")}  # noqa: E731
    return {"id": _clave(m), "dia": _dia(m.get("fecha")), "fecha": m.get("fecha") or "", "liga": m.get("liga") or "",
            "deporte": m.get("deporte") or "", "home": eq(m.get("home") or {}), "away": eq(m.get("away") or {}),
            "pick": pick, "estado": "pendiente", "marcador": ""}


def lineas_previas(m: dict) -> dict | None:
    """Línea recomendada de goles y ganador 1X2 con la cuota REAL de la casa (fútbol).

    Se calculan SOLO con datos previos al partido (cuotas de cierre/apertura de ESPN y la línea de total), nunca con el
    marcador: así, aunque se registre con el partido en juego, la recomendación es la que había antes de empezar.
    ESPN borra las cuotas cuando el partido termina, por eso hay que guardarlas antes. None si no hay datos."""
    if "NBA" in str(m.get("deporte") or ""):
        return None
    import pronostico_partido as pp
    cu = m.get("cuotas") or {}
    pre = cu.get("pre") or {}
    linea_t = pre.get("linea_ou") or pp._num(m.get("linea_total"))
    if not pre and not linea_t:
        return None
    m0 = dict(m, state="pre", hora="", home=dict(m["home"], score="-"), away=dict(m["away"], score="-"),
              cuotas={"casa": cu.get("casa"), "pre": pre or None, "vivo": None} if cu else None)
    pron = pp.calcular(m0)
    k = pron["fav"]
    out = {"casa": cu.get("casa") or "", "ganador": {"lado": k, "prob": round(100 * pron["p"][k]), "cuota": pre.get(k)}}
    if linea_t:
        pm = pp.prob_mas_de(pron, float(linea_t))
        mas = pm >= 0.5
        out["total"] = {"linea": float(linea_t), "mas": mas, "prob": round(100 * max(pm, 1 - pm)),
                        "cuota": pre.get("over" if mas else "under") if pre.get("linea_ou") == linea_t else None}
    return out


def califica_linea(clave: str, lin: dict, gh, ga) -> bool | None:
    """¿Se cumplió la línea guardada? `clave` = "total" o "ganador". None si no hay marcador o terminó justo en la línea."""
    try:
        h, a = float(gh), float(ga)
    except (TypeError, ValueError):
        return None
    if clave == "total":
        tot = h + a
        if tot == lin["linea"]:
            return None   # push: se devuelve la apuesta
        return tot > lin["linea"] if lin["mas"] else tot < lin["linea"]
    res = "1" if h > a else ("2" if a > h else "X")
    return res == lin["lado"]


def actualizar(registros: dict[str, dict], partidos: list[dict]) -> list[dict]:
    """Registra picks nuevos y califica los terminados. Devuelve los registros que cambiaron (para guardar)."""
    cambios = []
    for m in partidos:
        k = _clave(m)
        reg = registros.get(k)
        if reg is None:
            if m.get("state") not in ("pre", "in"):
                continue   # sin pick previo no se inventa uno a posteriori
            pick = calcular_pick(m)
            if not pick:
                continue
            reg = registro_de(m, pick)
            registros[k] = reg
            cambios.append(reg)
        if m.get("state") in ("pre", "in") and not reg.get("lineas"):
            lin = lineas_previas(m)   # mientras ESPN todavía publica las cuotas previas
            if lin:
                reg["lineas"] = lin
                if reg not in cambios:
                    cambios.append(reg)
        if m.get("state") == "post" and reg.get("estado") == "pendiente":
            ok = cumple(reg["pick"], m["home"].get("score"), m["away"].get("score"))
            if ok is not None:
                reg["estado"] = "cumplido" if ok else "fallado"
                reg["marcador"] = f'{m["home"].get("score")}-{m["away"].get("score")}'
                if reg not in cambios:
                    cambios.append(reg)
    return cambios


def resumen(registros: dict[str, dict], hoy: str, dias: int = DIAS_HISTORIAL) -> dict:
    """Acierto de los últimos `dias` días (solo pronósticos calificados)."""
    desde = (datetime.fromisoformat(hoy) - timedelta(days=dias - 1)).date().isoformat()
    cal = [r for r in registros.values() if r.get("dia", "") >= desde and r.get("estado") in ("cumplido", "fallado")]
    ok = sum(1 for r in cal if r["estado"] == "cumplido")
    return {"total": len(cal), "cumplidos": ok, "pct": round(100 * ok / len(cal)) if cal else 0}


# ---------------------------------------------------------------- almacenamiento
def _leer_local() -> dict:
    try:
        with open(_RUTA, encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


_CACHE = {"dia": "", "ts": 0.0, "data": None}   # compartido entre sesiones: Firestore se lee como mucho cada 2 min


def _cargar(hoy: str) -> dict[str, dict]:
    if _MEMORIA_TESTS is not None:
        return _MEMORIA_TESTS
    import time
    if _CACHE["data"] is not None and _CACHE["dia"] == hoy and time.time() - _CACHE["ts"] < 120:
        return _CACHE["data"]
    _CACHE.update(dia=hoy, ts=time.time(), data=_cargar_fuente(hoy))
    return _CACHE["data"]


def _cargar_fuente(hoy: str) -> dict[str, dict]:
    desde = (datetime.fromisoformat(hoy) - timedelta(days=DIAS_HISTORIAL + 1)).date().isoformat()
    db = planes._obtener_firestore()
    if db is not None:
        try:
            docs = db.collection("pronosticos").where("dia", ">=", desde).stream()
            return {d.id: d.to_dict() for d in docs}
        except Exception:  # noqa: BLE001
            pass
    with _LOCK:
        return {k: v for k, v in _leer_local().items() if v.get("dia", "") >= desde}


def _guardar(cambios: list[dict], hoy: str) -> None:
    firma = lambda r: (r["estado"], bool(r.get("lineas")))   # noqa: E731
    cambios = [r for r in cambios if _ESCRITOS.get(r["id"]) != firma(r)]
    if not cambios or _MEMORIA_TESTS is not None:
        return
    db = planes._obtener_firestore()
    if db is not None:
        try:
            lote = db.batch()
            for r in cambios:
                lote.set(db.collection("pronosticos").document(r["id"]), r)
            lote.commit()
            _ESCRITOS.update({r["id"]: firma(r) for r in cambios})
            return
        except Exception:  # noqa: BLE001
            pass
    limite = (datetime.fromisoformat(hoy) - timedelta(days=30)).date().isoformat()
    with _LOCK:
        data = {k: v for k, v in _leer_local().items() if v.get("dia", "") >= limite}
        data.update({r["id"]: r for r in cambios})
        try:
            os.makedirs(os.path.dirname(_RUTA), exist_ok=True)
            with open(_RUTA + ".tmp", "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False)
            os.replace(_RUTA + ".tmp", _RUTA)
            _ESCRITOS.update({r["id"]: firma(r) for r in cambios})
        except OSError:
            pass


# ---------------------------------------------------------------- vista
_ICONO_OK = '<svg viewBox="0 0 24 24" width="12" height="12" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"/></svg>'
_ICONO_NO = '<svg viewBox="0 0 24 24" width="12" height="12" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>'
_ICONO_CANDADO = '<svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"><rect x="4" y="11" width="16" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/></svg>'


def _escudo(t: dict) -> str:
    if t.get("logo"):
        return f'<img src="{_esc(t["logo"])}" alt="">'
    return f'<i>{_esc((t.get("abrev") or t.get("nombre") or "?")[:3].upper())}</i>'


def _estado_html(reg: dict, m: dict | None, bloqueada: bool = False) -> str:
    est = reg.get("estado")
    if bloqueada:   # neutro: ni el color ni el texto delatan si el pick va bien
        if est in ("cumplido", "fallado"):
            return f'<span class="spr-st">Final · {_esc(reg.get("marcador", ""))}</span>'
        if m and m.get("state") == "in":
            return f'<span class="spr-st is-live"><b></b>En juego · {_esc(m["home"].get("score"))}-{_esc(m["away"].get("score"))}</span>'
    if est == "cumplido":
        return f'<span class="spr-st is-ok">{_ICONO_OK}Cumplido · {_esc(reg.get("marcador", ""))}</span>'
    if est == "fallado":
        return f'<span class="spr-st is-no">{_ICONO_NO}Fallado · {_esc(reg.get("marcador", ""))}</span>'
    if m and m.get("state") == "in":
        va = cumple(reg["pick"], m["home"].get("score"), m["away"].get("score"))
        marc = f'{m["home"].get("score")}-{m["away"].get("score")}'
        cls = "is-live-ok" if va else "is-live"
        return f'<span class="spr-st {cls}"><b></b>En juego · {_esc(marc)}</span>'
    hora = (m or {}).get("hora") or "Por jugar"
    return f'<span class="spr-st is-pre">{_esc(hora)}</span>'


def fila_html(reg: dict, m: dict | None, bloqueada: bool) -> str:
    h, a = reg["home"], reg["away"]
    if bloqueada:   # sin el pick en el HTML: el desenfoque no debe poder saltarse mirando el código
        pick_html = f'<span class="spr-pick is-lock">{_ICONO_CANDADO}Pronóstico Pro</span><span class="spr-prob is-lock">··%</span>'
    else:
        pick_html = (f'<span class="spr-pick">{_esc(texto_pick(reg["pick"], reg))}</span>'
                     f'<span class="spr-prob">{int(reg["pick"]["prob"])}%</span>')
    cls = " is-locked" if bloqueada else (" is-" + reg["estado"] if reg.get("estado") in ("cumplido", "fallado") else "")
    return (f'<div class="spr-row{cls}"><div class="spr-teams">'
            f'<span class="spr-t">{_escudo(h)}<span>{_esc(h["nombre"])}</span></span>'
            f'<span class="spr-t">{_escudo(a)}<span>{_esc(a["nombre"])}</span></span></div>'
            f'<div class="spr-right"><div class="spr-pickline">{pick_html}</div>{_estado_html(reg, m, bloqueada)}</div></div>')


def tarjeta_html(regs_hoy: list[dict], por_id: dict, res: dict, es_pro: bool) -> str:
    orden = {"in": 0, "pre": 1}
    regs = sorted(regs_hoy, key=lambda r: (orden.get((por_id.get(r["id"]) or {}).get("state"), 2), r.get("fecha", "")))
    if not es_pro:   # gratis: 3 visibles y 3 de muestra bloqueadas (el botón dice cuántas más hay)
        regs = regs[:GRATIS_VISIBLES * 2]
    filas = "".join(fila_html(r, por_id.get(r["id"]), not es_pro and i >= GRATIS_VISIBLES) for i, r in enumerate(regs))
    if not filas:
        filas = '<div class="spr-empty">Aún no hay líneas publicadas para los partidos de hoy.</div>'
    if res["total"] >= 3:
        stat = (f'<div class="spr-stat"><div class="spr-ring" style="--p:{res["pct"]}"><span>{res["pct"]}%</span></div>'
                f'<div><b>{res["cumplidos"]} de {res["total"]} cumplidos</b>'
                f'<small>Acierto de los últimos {DIAS_HISTORIAL} días</small></div></div>')
    else:
        stat = ('<div class="spr-stat is-new"><div><b>Cada pronóstico queda registrado antes del partido</b>'
                '<small>Al terminar se marca como cumplido o fallado. Así se ve el acierto real.</small></div></div>')
    hechos = sum(1 for r in regs_hoy if r.get("estado") == "cumplido")
    chip = f'<span class="spr-chip">{_ICONO_OK}{hechos} hoy</span>' if hechos else ""
    return textwrap.dedent(f"""
    <div class="dash-panel-box spr-card">
      <div class="dp-header">
        <span class="dp-kicker spr-kicker">
          <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1.5" fill="currentColor"/></svg>
          PRONÓSTICOS SCORELINE
        </span>
        {chip}
      </div>
      {stat}
      <div class="spr-list">{filas}</div>
    </div>
    """).strip()


def render(partidos: list[dict]) -> None:
    """Tarjeta de Inicio. Registra/califica los picks de `partidos` y muestra los de hoy."""
    hoy = datetime.now(_TZ).date().isoformat()
    registros = _cargar(hoy)
    _guardar(actualizar(registros, partidos), hoy)
    por_id = {_clave(m): m for m in partidos}
    regs_hoy = [r for r in registros.values() if r.get("dia") == hoy or r["id"] in por_id]
    es_pro = planes.es_pro()
    st.markdown(tarjeta_html(regs_hoy, por_id, resumen(registros, hoy), es_pro), unsafe_allow_html=True)
    ocultos = len(regs_hoy) - GRATIS_VISIBLES
    if not es_pro and ocultos > 0:
        if st.button(f"Ver los {ocultos} pronósticos restantes", key="btn_prono_pro", use_container_width=True):
            st.session_state["_abrir_modal_pro"] = ("Todos los pronósticos de ScoreLine, con su probabilidad y "
                                                    "seguimiento en vivo, son parte del plan Pro.")
            st.rerun()
