"""Franja de partidos de hoy: un marcador compacto por partido, bajo la barra superior de todas las secciones.

- Orden: en vivo, luego por jugar (por hora) y al final los finalizados.
- Cada tarjeta muestra la liga, el estado, los escudos, las siglas y el marcador (el que gana o ganó, en negrita).
- Al tocar una tarjeta se abre el Centro del partido sin recargar la página: el clic pasa por un botón oculto de
  Streamlit (así no se pierde la sesión ni el chat). Sin JavaScript, el enlace ?partido= sigue funcionando.
- En escritorio se desplaza con las flechas o la rueda del mouse; en el celular, deslizando.
"""
from __future__ import annotations

import re
from html import escape as _esc

import streamlit as st
import streamlit.components.v1 as _comp

MAX_TARJETAS = 16
_ORDEN = {"in": 0, "pre": 1, "post": 2}

_CSS = """
<style>
html body .stApp [data-testid="stElementContainer"]:has(> div > div > .slt),
html body .stApp [data-testid="stElementContainer"]:has(.slt) { margin: 0 0 .35rem !important; }
html body .slt { position: relative; display: flex; align-items: stretch; gap: 0; min-height: 84px;
  background: var(--sl-surface, #fff); border: 1px solid var(--sl-border, #E4E4E7); border-radius: 14px;
  box-shadow: var(--sl-shadow, 0 1px 2px rgba(9, 9, 11, .04)); overflow: hidden; font-family: var(--sl-font, inherit); }

/* Cabecera: estado del día */
html body .slt-head { flex: 0 0 auto; display: flex; flex-direction: column; justify-content: center; gap: 6px;
  padding: 10px 16px; border-right: 1px solid var(--sl-border, #E4E4E7); background: var(--sl-surface-2, #FAFAFA); }
html body .slt-badge { display: inline-flex; align-items: center; gap: 6px; align-self: flex-start; padding: 3px 9px;
  border-radius: 999px; font-size: .68rem; font-weight: 700; letter-spacing: .05em; text-transform: uppercase;
  background: var(--sl-hover, #F4F4F5); color: var(--sl-muted, #71717A); white-space: nowrap; }
html body .slt-badge.is-live { background: var(--sl-live-soft, #FEF2F2); color: var(--sl-live, #DC2626); }
html body .slt-badge.is-live i { width: 7px; height: 7px; border-radius: 50%; background: currentColor;
  animation: slt-pulse 1.6s ease-in-out infinite; }
@keyframes slt-pulse { 0%, 100% { opacity: 1; } 50% { opacity: .35; } }
html body .slt-count { font-size: .82rem; color: var(--sl-text, #18181B); font-weight: 600; white-space: nowrap; }
html body .slt-count small { display: block; font-size: .7rem; font-weight: 500; color: var(--sl-muted, #71717A); margin-top: 1px; }
html body .slt-count small.is-aviso { color: var(--sl-warn, #B45309); }

/* Carril desplazable */
html body .slt-scroll { flex: 1 1 auto; min-width: 0; display: flex; overflow-x: auto; scroll-behavior: smooth;
  scroll-snap-type: x proximity; scrollbar-width: none; overscroll-behavior-x: contain; }
html body .slt-scroll::-webkit-scrollbar { display: none; }
html body a.slt-card { flex: 0 0 156px; display: flex; flex-direction: column; justify-content: center; gap: 4px;
  padding: 9px 14px; border-right: 1px solid var(--sl-border, #E4E4E7); scroll-snap-align: start;
  color: var(--sl-text, #18181B) !important; text-decoration: none !important; transition: background .15s ease; cursor: pointer; }
html body a.slt-card:hover { background: var(--sl-hover, #F4F4F5); }
html body a.slt-card:focus-visible { outline: 2px solid var(--sl-accent, #4F46E5); outline-offset: -2px; }
html body .slt-meta { display: flex; justify-content: space-between; align-items: center; gap: 6px; font-size: .66rem; line-height: 1.2; }
html body .slt-liga { color: var(--sl-faint, #A1A1AA); font-weight: 600; text-transform: uppercase; letter-spacing: .04em;
  overflow: hidden; text-overflow: ellipsis; white-space: nowrap; min-width: 0; }
html body .slt-estado { color: var(--sl-muted, #71717A); font-weight: 600; white-space: nowrap; font-variant-numeric: tabular-nums; }
html body .slt-card.is-live .slt-estado { color: var(--sl-live, #DC2626); }
html body .slt-card.is-live { box-shadow: inset 0 2px 0 var(--sl-live, #DC2626); }
html body .slt-team { display: flex; align-items: center; gap: 7px; font-size: .82rem; line-height: 1.25; color: var(--sl-muted, #71717A); }
html body .slt-team img, html body .slt-team .slt-sin { width: 18px; height: 18px; flex: none; object-fit: contain; }
html body .slt-team .slt-sin { border-radius: 50%; background: var(--sl-hover, #F4F4F5); }
html body .slt-team b { font-weight: 600; flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
html body .slt-team .slt-pts { font-weight: 600; font-variant-numeric: tabular-nums; }
html body .slt-card.is-pre .slt-team, html body .slt-team.is-lead { color: var(--sl-text, #18181B); }
html body .slt-team.is-lead b, html body .slt-team.is-lead .slt-pts { font-weight: 700; }

/* Flechas y enlace final */
html body .slt-nav { flex: 0 0 30px; display: grid; place-items: center; border: 0; padding: 0; margin: 0; cursor: pointer;
  background: var(--sl-surface, #fff); color: var(--sl-muted, #71717A); font-size: 1.15rem; line-height: 1;
  transition: color .15s ease, background .15s ease, opacity .15s ease; }
html body .slt-nav:hover { background: var(--sl-hover, #F4F4F5); color: var(--sl-text, #18181B); }
html body .slt-nav.is-prev { border-right: 1px solid var(--sl-border, #E4E4E7); }
html body .slt-nav.is-next { border-left: 1px solid var(--sl-border, #E4E4E7); }
html body .slt-nav[disabled] { opacity: .3; cursor: default; background: var(--sl-surface, #fff); }
html body a.slt-all { flex: 0 0 auto; display: flex; align-items: center; padding: 0 16px; font-size: .78rem; font-weight: 600;
  color: var(--sl-accent, #4F46E5) !important; text-decoration: none !important; border-left: 1px solid var(--sl-border, #E4E4E7);
  white-space: nowrap; }
html body a.slt-all:hover { background: var(--sl-accent-soft, #EEF2FF); }

/* Botones puente ocultos (fuera del flujo, para que no agreguen huecos) */
html body .stApp [data-testid="stLayoutWrapper"]:has(> [class*="st-key-slt_bridge"]),
html body .stApp [class*="st-key-slt_bridge"] { position: fixed !important; left: -9999px !important; top: -9999px !important;
  width: 1px !important; height: 1px !important; overflow: hidden !important; opacity: 0 !important; pointer-events: none !important; }

@media (max-width: 768px) {
  html body .slt { min-height: 76px; border-radius: 12px; }
  html body .slt-head { padding: 8px 10px; }
  html body .slt-count, html body .slt-nav, html body a.slt-all { display: none; }
  html body a.slt-card { flex-basis: 136px; padding: 8px 11px; }
}
@media (prefers-reduced-motion: reduce) { html body .slt-badge.is-live i { animation: none; } html body .slt-scroll { scroll-behavior: auto; } }
</style>
"""

# Delegación de eventos en el documento de la app (se instala una vez por versión).
_JS = """
<script>
(function () {
  var P = window.parent, D = P && P.document;
  if (!D || P.__sltV === 4) { if (P && P.__sltSync) P.__sltSync(); return; }
  P.__sltV = 4;
  function pulsar(clave) {
    // clase exacta (~=): «401» no debe tomar «4012». La clave solo tiene [A-Za-z0-9_] (ver _clave en Python).
    var bs = D.querySelectorAll('[class~="st-key-slt_go_' + clave + '"] button');
    for (var i = 0; i < bs.length; i++) {
      if (!bs[i].closest('[data-stale="true"]')) { bs[i].click(); return true; }
    }
    return false;
  }
  function sync() {
    D.querySelectorAll('.slt').forEach(function (r) {
      var s = r.querySelector('.slt-scroll'); if (!s) return;
      var prev = r.querySelector('.slt-nav.is-prev'), next = r.querySelector('.slt-nav.is-next');
      if (prev) prev.disabled = s.scrollLeft <= 2;
      if (next) next.disabled = s.scrollLeft + s.clientWidth >= s.scrollWidth - 2;
    });
  }
  P.__sltSync = sync;
  D.addEventListener('click', function (ev) {
    var nav = ev.target.closest && ev.target.closest('.slt-nav');
    if (nav) {
      var s = nav.closest('.slt').querySelector('.slt-scroll');
      s.scrollBy({ left: (nav.classList.contains('is-prev') ? -1 : 1) * s.clientWidth * 0.8, behavior: 'smooth' });
      return;
    }
    var a = ev.target.closest && ev.target.closest('.slt [data-go]');
    if (a && pulsar(a.getAttribute('data-go'))) { ev.preventDefault(); }
  }, true);
  D.addEventListener('scroll', function (ev) {
    if (ev.target && ev.target.classList && ev.target.classList.contains('slt-scroll')) sync();
  }, true);
  D.addEventListener('wheel', function (ev) {
    var s = ev.target.closest && ev.target.closest('.slt-scroll');
    if (!s || ev.shiftKey || Math.abs(ev.deltaX) > Math.abs(ev.deltaY)) return;
    var max = s.scrollWidth - s.clientWidth;
    if ((ev.deltaY < 0 && s.scrollLeft <= 0) || (ev.deltaY > 0 && s.scrollLeft >= max - 1)) return;
    ev.preventDefault(); s.scrollLeft += ev.deltaY;
  }, { passive: false });
  P.addEventListener('resize', sync);
  setTimeout(sync, 250);
})();
setTimeout(function () { try { window.parent.__sltSync && window.parent.__sltSync(); } catch (e) {} }, 400);
</script>
"""


def _clave(pid) -> str:
    return re.sub(r"\W", "_", str(pid))


def _deporte(m: dict) -> str:
    d = str(m.get("deporte", ""))
    return "NBA" if "NBA" in d else ("Tenis" if "enis" in d else "Fútbol")


def ordenar(partidos: list[dict], preferidos: list[str] | None = None) -> list[dict]:
    """En vivo primero, luego por jugar (por hora) y al final los finalizados (los más recientes antes).

    Con `preferidos` (deportes que sigue el usuario), dentro de cada grupo van primero los de esos deportes."""
    vivos_pre = sorted((m for m in partidos if m.get("state") in ("in", "pre")),
                       key=lambda m: (_ORDEN.get(m.get("state"), 1), str(m.get("fecha") or "")))
    finales = sorted((m for m in partidos if m.get("state") == "post"), key=lambda m: str(m.get("fecha") or ""), reverse=True)
    orden = vivos_pre + finales
    if preferidos:
        orden.sort(key=lambda m: (_ORDEN.get(m.get("state"), 1), _deporte(m) not in preferidos))   # estable: mantiene la hora
    return orden


def _numero(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def _fila(t: dict, lider: bool, con_marcador: bool) -> str:
    sigla = (t.get("abrev") or str(t.get("nombre", ""))[:3]).upper()
    logo = (f'<img src="{_esc(t["logo"])}" alt="" loading="lazy">' if t.get("logo") else '<span class="slt-sin"></span>')
    pts = f'<span class="slt-pts">{_esc(str(t.get("score", "")))}</span>' if con_marcador else ""
    return (f'<div class="slt-team{" is-lead" if lider else ""}" title="{_esc(str(t.get("nombre", "")))}">'
            f'{logo}<b>{_esc(sigla)}</b>{pts}</div>')


def tarjeta_html(m: dict) -> str:
    estado = m.get("state", "pre")
    h, a = m.get("home") or {}, m.get("away") or {}
    con_marcador = estado in ("in", "post")
    sh, sa = _numero(h.get("score")), _numero(a.get("score"))
    lider_h = con_marcador and sh is not None and sa is not None and sh > sa
    lider_a = con_marcador and sh is not None and sa is not None and sa > sh
    if estado == "in":
        txt = str(m.get("hora") or "En vivo")
    elif estado == "post":
        txt = "Final"
    else:
        txt = str(m.get("hora") or "Hoy")
    pid = str(m.get("id") or "")
    liga = "NBA" if "NBA" in str(m.get("deporte", "")) else str(m.get("liga") or "Fútbol")
    titulo = f'{h.get("nombre", "")} vs {a.get("nombre", "")} · Abrir Centro del partido'
    return (
        f'<a class="slt-card is-{estado}" href="?partido={_esc(pid)}" target="_self" data-go="{_clave(pid)}" '
        f'title="{_esc(titulo)}">'
        f'<div class="slt-meta"><span class="slt-liga">{_esc(liga)}</span><span class="slt-estado">{_esc(txt)}</span></div>'
        f'{_fila(h, lider_h, con_marcador)}{_fila(a, lider_a, con_marcador)}'
        '</a>'
    )


def franja_html(partidos: list[dict], aviso: str = "", preferidos: list[str] | None = None) -> str:
    orden = ordenar(partidos, preferidos)
    vivos = sum(1 for m in partidos if m.get("state") == "in")
    por_jugar = sum(1 for m in partidos if m.get("state") == "pre")
    badge = (f'<span class="slt-badge is-live"><i></i>En vivo · {vivos}</span>' if vivos
             else '<span class="slt-badge">Hoy</span>')
    detalle = f"{por_jugar} por jugar" if por_jugar else ("en juego ahora" if vivos else "Todos finalizados")
    pie = f'<small class="is-aviso">{_esc(aviso)}</small>' if aviso else f"<small>{_esc(detalle)}</small>"
    tarjetas = "".join(tarjeta_html(m) for m in orden[:MAX_TARJETAS])
    return (
        '<div class="slt" role="region" aria-label="Partidos de hoy">'
        f'<div class="slt-head">{badge}<span class="slt-count">{len(partidos)} partidos{pie}</span></div>'
        '<button type="button" class="slt-nav is-prev" aria-label="Ver partidos anteriores">‹</button>'
        f'<div class="slt-scroll">{tarjetas}</div>'
        '<button type="button" class="slt-nav is-next" aria-label="Ver más partidos">›</button>'
        '<a class="slt-all" href="?sec=vivo" target="_self" data-go="vivo">Ver todos</a>'
        '</div>'
    )


def _abrir_partido(pid: str) -> None:
    st.session_state["_abrir_partido_id"] = pid


def render(partidos: list[dict], ir_a_vivo=None, aviso: str = "", preferidos: list[str] | None = None) -> None:
    """Dibuja la franja. `ir_a_vivo` es el callback de «Ver todos» (sin él se usa ?sec=vivo); `aviso` reemplaza el
    detalle de la cabecera (p. ej. «Datos de hace 5 min» cuando la fuente no respondió); `preferidos` pone primero
    los deportes que sigue el usuario. Sin partidos no dibuja nada."""
    if not partidos:
        return
    st.markdown(_CSS, unsafe_allow_html=True)      # separado: los bloques con <style> se ocultan (pulido.py)
    st.markdown(franja_html(partidos, aviso, preferidos), unsafe_allow_html=True)
    with st.container(key="slt_bridge"):
        for m in ordenar(partidos, preferidos)[:MAX_TARJETAS]:
            pid = str(m.get("id") or "")
            if pid:
                st.button(" ", key=f"slt_go_{_clave(pid)}", on_click=_abrir_partido, args=(pid,))
        if ir_a_vivo is not None:
            st.button(" ", key="slt_go_vivo", on_click=ir_a_vivo)
        _comp.html(_JS, height=0, width=0)   # dentro del contenedor oculto: no suma espacio bajo la franja
