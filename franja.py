"""Franja de partidos de hoy: un marcador compacto por partido, bajo la barra superior de Inicio (solo ahí).

- Orden: en vivo, luego por jugar (por hora) y al final los finalizados. Van todos los partidos del día.
- Cada tarjeta muestra la liga, el estado, los escudos, las siglas y el marcador (el que gana o ganó, en negrita).
- Al tocar una tarjeta se abre el Centro del partido sin recargar la página: el clic pasa por un botón oculto de
  Streamlit (así no se pierde la sesión ni el chat). Sin JavaScript, el enlace ?partido= sigue funcionando.
- Si las tarjetas no caben, la franja se desplaza sola, en bucle y sin saltos (las tarjetas van dos veces: la copia,
  oculta a lectores de pantalla, empalma el final con el principio). Se detiene con el mouse encima, con el foco del
  teclado dentro o mientras se toca, y durante unos segundos después de usar las flechas o deslizarla a mano.
  Con «reducir movimiento» activado en el sistema no se mueve sola.
- En escritorio también se desplaza con las flechas (y la rueda del mouse si no rota sola); en el celular, deslizando.
"""
from __future__ import annotations

import json
import re
from html import escape as _esc

import streamlit as st
import streamlit.components.v1 as _comp

MAX_TARJETAS = 60          # en la práctica, todos los partidos del día (ahora la franja los recorre sola)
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
html body .slt-scroll { flex: 1 1 auto; min-width: 0; display: flex; overflow-x: auto; scroll-behavior: auto;
  scroll-snap-type: x proximity; scrollbar-width: none; overscroll-behavior-x: contain; }
html body .slt-scroll::-webkit-scrollbar { display: none; }
/* copia de las tarjetas para el bucle: solo cuando la franja rota sola (el JS pone .is-loop si no caben todas) */
html body .slt:not(.is-loop) .slt-clon { display: none !important; }
html body .slt.is-loop .slt-scroll { scroll-snap-type: none; }
html body a.slt-card { flex: 0 0 156px; display: flex; flex-direction: column; justify-content: center; gap: 4px;
  padding: 9px 14px; border-right: 1px solid var(--sl-border, #E4E4E7); scroll-snap-align: start;
  color: var(--sl-text, #18181B) !important; text-decoration: none !important; transition: background .15s ease; cursor: pointer; }
html body a.slt-card:hover { background: var(--sl-hover, #F4F4F5); }
html body a.slt-card:focus-visible { outline: 2px solid var(--sl-accent, #4F46E5); outline-offset: -2px; }
html body .slt-meta { display: flex; justify-content: space-between; align-items: center; gap: 6px; font-size: .66rem; line-height: 1.2; }
html body .slt-liga { color: var(--sl-muted, #71717A); font-weight: 600; text-transform: uppercase; letter-spacing: .04em;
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
@media (prefers-reduced-motion: reduce) { html body .slt-badge.is-live i { animation: none; } }
</style>
"""

# Núcleo: delegación de eventos y bucle de desplazamiento. Se inyecta UNA vez por versión en la página principal (no en
# el iframe del componente): así sigue vivo aunque Streamlit destruya el iframe al salir de Inicio y lo cree al volver.
_VERSION_JS = 6
_NUCLEO = """
(function () {
  var P = window, D = document;
  if (P.__sltV === __V__) return;
  P.__sltV = __V__;
  if (P.__sltStop) P.__sltStop();                         // quita la versión anterior (sus escuchas y su bucle)
  var quitar = [], activo = true;
  function on(obj, tipo, fn, opc) {
    obj.addEventListener(tipo, fn, opc);
    quitar.push(function () { obj.removeEventListener(tipo, fn, opc); });
  }
  P.__sltStop = function () { activo = false; quitar.forEach(function (f) { f(); }); };
  var VEL = 36;               // px por segundo al rotar sola
  var PAUSA = 5000;           // ms quieta después de usar las flechas o deslizarla a mano
  var quieto = P.matchMedia ? P.matchMedia('(prefers-reduced-motion: reduce)') : null;
  // r: franja actual; s: su carril; w: ancho de un juego de tarjetas (0 si no rota); pos: posición con decimales
  var e = { r: null, s: null, w: 0, pos: 0, ultimo: 0, hasta: 0, encima: false, toque: false, t: 0, buscar: 0 };

  function pulsar(clave) {
    // clase exacta (~=): «401» no debe tomar «4012». La clave solo tiene [A-Za-z0-9_] (ver _clave en Python).
    var bs = D.querySelectorAll('[class~="st-key-slt_go_' + clave + '"] button');
    for (var i = 0; i < bs.length; i++) {
      if (!bs[i].closest('[data-stale="true"]')) { bs[i].click(); return true; }
    }
    return false;
  }
  function preparar(r) {
    // Rota solo si las tarjetas no caben (y el sistema no pide reducir movimiento). Devuelve el ancho de un juego.
    var s = r.querySelector('.slt-scroll');
    var orig = s ? s.querySelectorAll('.slt-card:not(.slt-clon)') : [];
    if (!orig.length) { r.classList.remove('is-loop'); return 0; }
    var ult = orig[orig.length - 1];
    var w = ult.offsetLeft + ult.offsetWidth - orig[0].offsetLeft;
    var rota = w > s.clientWidth + 8 && !(quieto && quieto.matches);
    r.classList.toggle('is-loop', rota);
    return rota ? w : 0;
  }
  function sync() {
    D.querySelectorAll('.slt').forEach(function (r) {
      var s = r.querySelector('.slt-scroll'); if (!s) return;
      var prev = r.querySelector('.slt-nav.is-prev'), next = r.querySelector('.slt-nav.is-next');
      var bucle = r.classList.contains('is-loop');        // en bucle no hay principio ni final
      if (prev) prev.disabled = !bucle && s.scrollLeft <= 2;
      if (next) next.disabled = !bucle && s.scrollLeft + s.clientWidth >= s.scrollWidth - 2;
    });
  }
  P.__sltSync = function () { if (e.r && e.r.isConnected) e.w = preparar(e.r); sync(); };

  function paso(t) {
    if (!activo) return;
    P.requestAnimationFrame(paso);
    var dt = e.t ? Math.min(t - e.t, 500) : 0;     // por tiempo, no por cuadro; con tope para no saltar al volver a la pestaña
    e.t = t;
    if (!e.r || !e.r.isConnected) {                         // Streamlit redibujó la franja o se cambió de sección
      if (t < e.buscar) return;
      e.buscar = t + 600;
      var r = D.querySelector('.slt');
      if (!r) { e.r = null; return; }
      e.r = r; e.s = r.querySelector('.slt-scroll'); e.w = preparar(r);
      if (e.w && e.pos) e.s.scrollLeft = e.pos % e.w;       // sigue por donde iba
      e.pos = e.ultimo = e.s.scrollLeft;
      sync();
      return;
    }
    var s = e.s;
    if (!e.w) return;
    if (Math.abs(s.scrollLeft - e.ultimo) > 2) e.hasta = t + PAUSA;   // la movió la persona (dedo, trackpad, flechas)
    if (e.encima || e.toque || D.hidden || t < e.hasta || e.r.matches(':focus-within')) {
      e.pos = e.ultimo = s.scrollLeft;
      return;
    }
    e.pos += VEL * dt / 1000;
    if (e.pos >= e.w) e.pos -= e.w;                         // la copia está donde empezó el original: no se nota
    s.scrollLeft = e.pos;
    e.ultimo = s.scrollLeft;
  }

  on(D, 'click', function (ev) {
    var nav = ev.target.closest && ev.target.closest('.slt-nav');
    if (nav) {
      var r = nav.closest('.slt'), s = r.querySelector('.slt-scroll');
      var tramo = s.clientWidth * 0.8, atras = nav.classList.contains('is-prev');
      if (r.classList.contains('is-loop') && r === e.r && e.w) {   // en bucle: antes de mover, se lleva al tramo que tiene sitio
        if (s.scrollLeft >= e.w) s.scrollLeft -= e.w;
        if (atras && s.scrollLeft < tramo) s.scrollLeft += e.w;
        e.ultimo = s.scrollLeft;
      }
      e.hasta = performance.now() + PAUSA;
      s.scrollBy({ left: (atras ? -1 : 1) * tramo, behavior: 'smooth' });
      return;
    }
    var a = ev.target.closest && ev.target.closest('.slt [data-go]');
    if (a && pulsar(a.getAttribute('data-go'))) { ev.preventDefault(); }
  }, true);
  on(D, 'scroll', function (ev) {
    if (ev.target && ev.target.classList && ev.target.classList.contains('slt-scroll')) sync();
  }, true);
  on(D, 'wheel', function (ev) {
    // Sin bucle, la rueda vertical desplaza la franja hasta su final. En bucle no se toca: la página baja normal.
    var s = ev.target.closest && ev.target.closest('.slt-scroll');
    if (!s || s.closest('.slt.is-loop') || ev.shiftKey || Math.abs(ev.deltaX) > Math.abs(ev.deltaY)) return;
    var max = s.scrollWidth - s.clientWidth;
    if ((ev.deltaY < 0 && s.scrollLeft <= 0) || (ev.deltaY > 0 && s.scrollLeft >= max - 1)) return;
    ev.preventDefault(); s.scrollLeft += ev.deltaY;
  }, { passive: false });
  on(D, 'pointerover', function (ev) {
    if (ev.pointerType === 'mouse') e.encima = !!(ev.target.closest && ev.target.closest('.slt'));
  }, true);
  on(D.documentElement, 'mouseleave', function () { e.encima = false; });
  on(D, 'touchstart', function (ev) {
    if (ev.target.closest && ev.target.closest('.slt')) e.toque = true;
  }, { capture: true, passive: true });
  on(D, 'touchend', function () {
    if (e.toque) { e.toque = false; e.hasta = performance.now() + PAUSA; }
  }, { capture: true, passive: true });
  on(P, 'resize', function () { if (e.r && e.r.isConnected) e.w = preparar(e.r); sync(); });
  if (quieto && quieto.addEventListener) on(quieto, 'change', function () { if (e.r) e.w = preparar(e.r); sync(); });
  P.requestAnimationFrame(paso);
})();
""".replace("__V__", str(_VERSION_JS))


def _arranque_js() -> str:
    """Script del iframe: inyecta el núcleo en la página principal si falta esa versión y sincroniza las flechas."""
    codigo = json.dumps(_NUCLEO, ensure_ascii=True).replace("</", "<\\/")
    return ("<script>(function(){var P=window.parent,D=P&&P.document;if(!D)return;"
            f"if(P.__sltV!=={_VERSION_JS}){{try{{var s=D.createElement('script');s.textContent={codigo};"
            "(D.head||D.body||D.documentElement).appendChild(s);s.remove();}catch(e){}}"
            "setTimeout(function(){try{P.__sltSync&&P.__sltSync();}catch(e){}},400);"
            "})();</script>")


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


def tarjeta_html(m: dict, clon: bool = False) -> str:
    """Tarjeta de un partido. `clon`: la copia para el bucle (oculta a lectores de pantalla y fuera del orden del Tab)."""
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
    extra = ' slt-clon" aria-hidden="true" tabindex="-1' if clon else ""
    return (
        f'<a class="slt-card is-{estado}{extra}" href="?partido={_esc(pid)}" target="_self" data-go="{_clave(pid)}" '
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
    if len(orden) > 1:   # la copia para el bucle (solo se ve cuando las tarjetas no caben y la franja rota sola)
        tarjetas += "".join(tarjeta_html(m, clon=True) for m in orden[:MAX_TARJETAS])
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
        _comp.html(_arranque_js(), height=0, width=0)   # dentro del contenedor oculto: no suma espacio bajo la franja
