"""Capa de interacción ligera. Va encima de pulido.py y tema.py.

Uso en app.py (lo ÚLTIMO que se inyecta):
    movimiento.aplicar(estilo, indice_de_seccion)

Qué incluye (diseño sobrio: sin aurora, sin inclinación 3D, sin sonidos ni confeti)
  · Barra de carga fina mientras Streamlit ejecuta.
  · Panel flotante con el acceso a ScoreLine AI y el botón «volver arriba».
  · Avisos en pantalla: alertas de favoritos (alertas.py), cambios de línea y cambios de marcador en vivo
    (.hoy-card o cualquier elemento con data-pl-score="" y data-pl-id="<id>"). También notificación del sistema.
"""
import json
import streamlit as st
import streamlit.components.v1 as components

_CSS = """
<style>
html { scroll-behavior: smooth; }

/* Capa de movimiento sobria: sin aurora, sin inclinación 3D, sin ondas ni destellos.
   Solo una barra de carga fina y transiciones cortas en los controles. */
#pl-load { position: fixed; top: 0; left: 0; right: 0; height: 2px; z-index: 1000001; pointer-events: none; opacity: 0; transition: opacity .2s ease; overflow: hidden; }
#pl-load::before { content: ""; position: absolute; top: 0; bottom: 0; left: 0; width: 30%; background: var(--sl-accent, #4F46E5); animation: pl-carga 1.2s ease-in-out infinite; }
html:has([data-test-script-state="running"]) #pl-load { opacity: .9; }
@keyframes pl-carga { from { transform: translate3d(-100%, 0, 0); } to { transform: translate3d(400%, 0, 0); } }
.stButton > button, .stDownloadButton > button { transition: background-color .15s ease, border-color .15s ease, color .15s ease, box-shadow .15s ease; }
@keyframes pl-in-lado { from { opacity: 0; transform: translate3d(-6px, 0, 0); } to { opacity: 1; transform: none; } }

/* ============ Panel flotante, avisos y confeti ============ */
.pl-dock { position: fixed; right: 16px; bottom: 18px; z-index: 1000002; display: flex; flex-direction: column; align-items: center; gap: 6px; padding: 6px; border-radius: 16px;
  background: rgba(255, 255, 255, .90); backdrop-filter: blur(10px); border: 1px solid var(--pl-linea, #E2E8F0); box-shadow: 0 10px 30px -10px rgba(15, 23, 42, .35);
  animation: pl-in-lado .6s cubic-bezier(.2, .7, .2, 1) 1s both; }
.pl-dock button { all: unset; box-sizing: border-box; width: 38px; height: 38px; display: grid; place-items: center; border-radius: 12px; cursor: pointer; font-size: 1rem; color: #334155;
  transition: background .15s ease, transform .15s ease, opacity .2s ease, box-shadow .15s ease; }
.pl-dock button:hover { background: #EEF0FF; transform: translateY(-2px); color: #4F46E5; }
.pl-dock button:active { transform: scale(.92); }
.pl-dock button:focus-visible { outline: 2px solid var(--pl-acc, #4F46E5); outline-offset: 1px; }
.pl-dock button.off { opacity: .45; filter: grayscale(1); }
.pl-dock button.sl-ai-btn { position: relative; width: 44px; height: 44px; border-radius: 50%; padding: 0; background: #FFFFFF; box-shadow: 0 0 0 1px #E4E4E7, 0 2px 8px rgba(9, 9, 11, .08); overflow: visible; }
.pl-dock button.sl-ai-btn:hover { background: #FFFFFF; transform: none; box-shadow: 0 0 0 1px #A1A1AA, 0 4px 12px rgba(9, 9, 11, .10); }
.pl-dock button.sl-ai-btn img { width: 100%; height: 100%; object-fit: cover; display: block; border-radius: 50%; }
.sl-ai-dock-badge { position: absolute; -webkit-font-smoothing: antialiased; top: -4px; right: -4px; min-width: 18px; height: 18px; padding: 0 5px; border-radius: 999px; background: #10B981; color: #042F2E; font-size: .68rem; font-weight: 800; line-height: 18px; text-align: center; border: 2px solid #0D0A26; box-shadow: 0 2px 6px rgba(0,0,0,.45); pointer-events: none; }
.sl-ai-dock-badge.is-zero { background: #F59E0B; color: #111827; }
.sl-ai-dock-badge.is-hide { display: none; }
@media (max-width: 640px) { html:has([class*="st-key-sl_ai_drawer"]) .pl-dock { opacity: 0; pointer-events: none; } }
.pl-dock button.sube { height: 0; width: 38px; opacity: 0; pointer-events: none; overflow: hidden; margin-top: -6px; }
.pl-dock button.sube.ver { height: 36px; opacity: 1; pointer-events: auto; margin-top: 0; }
#pl-toasts { position: fixed; left: 18px; bottom: 18px; z-index: 2147483645; display: flex; flex-direction: column; gap: 10px; pointer-events: none; }
.pl-toast { display: flex; align-items: center; gap: .65rem; padding: .8rem 1rem; border-radius: 16px; color: #F8FAFC; font-weight: 600; font-size: .9rem; max-width: min(92vw, 400px);
  background: linear-gradient(150deg, rgba(21, 16, 63, .98) 0%, rgba(30, 23, 84, .97) 58%, rgba(42, 32, 110, .96) 100%);
  border: 1px solid rgba(167, 139, 250, .34);
  box-shadow: 0 20px 44px -10px rgba(19, 10, 63, .58), 0 4px 12px rgba(79, 70, 229, .20);
  backdrop-filter: blur(18px); -webkit-backdrop-filter: blur(18px);
  animation: pl-toast-in .28s cubic-bezier(.22, 1, .36, 1) both; }
.pl-toast.sale { animation: pl-toast-out .22s cubic-bezier(.32, .72, 0, 1) forwards; }
.pl-toast b { font-family: 'Plus Jakarta Sans', 'Inter', sans-serif; font-variant-numeric: tabular-nums; }
@keyframes pl-toast-in { from { opacity: 0; transform: translate3d(-18px, 6px, 0) scale(.96); } to { opacity: 1; transform: none; } }
@keyframes pl-toast-out { to { opacity: 0; transform: translate3d(-16px, 0, 0) scale(.97); } }

/* Aviso enriquecido (cambio de línea y alertas de favoritos): identidad ScoreLine (#15103F + acento índigo/lavanda) */
.pl-toast { pointer-events: auto; cursor: default; position: relative; overflow: visible; --acr: 167, 139, 250;
  transition: height .24s cubic-bezier(.22, 1, .36, 1), margin .24s cubic-bezier(.22, 1, .36, 1), padding .24s cubic-bezier(.22, 1, .36, 1),
              border-color .2s ease, box-shadow .25s ease; }
.pl-toast:not(.pl-rica) { padding-right: 3rem; }
.pl-toast:hover, .pl-toast:focus-within { border-color: rgba(196, 181, 253, .60); box-shadow: 0 24px 52px -10px rgba(19, 10, 63, .68), 0 0 0 1px rgba(167, 139, 250, .32); }
/* Salida: se desliza y se pliega suavemente */
.pl-toast.sale { height: 0 !important; margin-bottom: -10px; padding-top: 0 !important; padding-bottom: 0 !important; border-width: 0; opacity: 0 !important; pointer-events: none !important; overflow: hidden !important; }
/* Cerrar: siempre visible, nítido y 100% táctil/clicable */
.pl-x { position: absolute; top: 10px; right: 10px; z-index: 9999; width: 34px; height: 34px; padding: 0; margin: 0; display: grid; place-items: center;
  border: 1px solid rgba(196, 181, 253, .36); border-radius: 50%; touch-action: manipulation; -webkit-tap-highlight-color: transparent;
  font: inherit; color: #F8FAFC; cursor: pointer; background: rgba(99, 102, 241, .24); pointer-events: auto !important;
  opacity: 1; transform: none; transition: transform .14s cubic-bezier(.32, .72, 0, 1), background .15s ease, border-color .15s ease, box-shadow .15s ease;
  box-shadow: 0 2px 8px rgba(13, 10, 38, .38); }
.pl-x svg { pointer-events: none; width: 15px; height: 15px; display: block; }
.pl-x:hover { background: #4F46E5; border-color: #C4B5FD; box-shadow: 0 4px 14px rgba(79, 70, 229, .45); }
.pl-x:active { transform: scale(.88); }
.pl-x:focus-visible { outline: 2px solid #C4B5FD; outline-offset: 2px; }
.pl-tk em { transition: opacity .15s ease; }
/* Con el mouse encima el tiempo se detiene: la barra se congela y se atenúa */
.pl-toast.pausa .pl-pb { animation-play-state: paused; opacity: .45; }
.pl-pb { transition: opacity .2s ease; }
.pl-todo { align-self: flex-start; pointer-events: auto; padding: .36rem .9rem; border: 1px solid rgba(167, 139, 250, .42); border-radius: 999px; cursor: pointer;
  touch-action: manipulation; font: inherit; font-size: .72rem; font-weight: 700; color: #EDE9FE; background: #15103F; backdrop-filter: blur(8px);
  box-shadow: 0 8px 20px -4px rgba(19, 10, 63, .45);
  animation: pl-toast-in .26s cubic-bezier(.22, 1, .36, 1) both; transition: background .15s ease, border-color .15s ease; }
.pl-todo:hover { background: #4F46E5; border-color: #C4B5FD; color: #FFFFFF; } .pl-todo[hidden] { display: none; }

/* ---- Avisos de favoritos v2: escenario de duelo, escudos luminosos, chips y explicación ---- */
.pl-v2 { width: min(92vw, 396px); }
.pl-v2.n-out { --acr: 251, 113, 133; } .pl-v2.n-dudoso { --acr: 251, 146, 60; } .pl-v2.n-duda { --acr: 251, 191, 36; }
.pl-v2.n-probable, .pl-v2.n-ok, .pl-v2.sube { --acr: 52, 211, 153; } .pl-v2.baja { --acr: 251, 146, 60; } .pl-v2.n-marcador { --acr: 251, 191, 36; }
.pl-duelo { display: grid; grid-template-columns: 1fr auto 1fr; align-items: center; gap: 10px; margin: .65rem 0 .55rem; padding: 10px 8px;
  border-radius: 14px; background: radial-gradient(ellipse at 50% 0%, rgba(99, 102, 241, .16), rgba(255, 255, 255, .03) 75%);
  border: 1px solid rgba(196, 181, 253, .16); }
.pl-eqb { display: flex; flex-direction: column; align-items: center; gap: .38rem; min-width: 0; padding: 2px 4px; border-radius: 12px; }
.pl-crest-ring { width: 68px; height: 68px; border-radius: 18px; display: grid; place-items: center;
  background: radial-gradient(circle at 50% 36%, rgba(255, 255, 255, .20) 0%, rgba(255, 255, 255, .06) 60%, rgba(13, 10, 38, .22) 100%);
  border: 1.5px solid rgba(196, 181, 253, .24); box-shadow: 0 10px 24px -6px rgba(13, 10, 38, .6), inset 0 1px 0 rgba(255,255,255,.12);
  transition: transform .22s cubic-bezier(.22, 1, .36, 1), box-shadow .22s ease; }
.pl-eqb:hover .pl-crest-ring { transform: translateY(-3px) scale(1.05); box-shadow: 0 14px 30px -8px rgba(13, 10, 38, .72), inset 0 1px 0 rgba(255,255,255,.18); }
.pl-eqb.fav .pl-crest-ring {
  background: radial-gradient(circle at 50% 36%, rgba(99, 102, 241, .42) 0%, rgba(var(--acr), .14) 58%, rgba(13, 10, 38, .18) 100%);
  border-color: rgba(196, 181, 253, .75);
  box-shadow: 0 0 26px -4px rgba(99, 102, 241, .52), 0 10px 24px -6px rgba(13, 10, 38, .6), inset 0 1px 0 rgba(255,255,255,.18); }
.pl-eqb b { font-size: .74rem; font-weight: 800; letter-spacing: .1em; color: rgba(248, 250, 252, .88); }
.pl-eqb.fav b { color: #fff; }
.pl-eqb.fav b::after { content: " ★"; color: #C4B5FD; }
.pl-esc { width: 52px; height: 52px; object-fit: contain; filter: drop-shadow(0 4px 12px rgba(13, 10, 38, .55)); }
.pl-at { width: 28px; height: 28px; border-radius: 50%; display: grid; place-items: center; font-style: normal; font-size: .72rem; font-weight: 800;
  color: #DDD6FE; background: rgba(99, 102, 241, .22); border: 1px solid rgba(196, 181, 253, .28); }
.pl-jug { display: flex; align-items: center; gap: .8rem; margin: .6rem 0 .1rem; }
.pl-av { position: relative; flex: none; width: 56px; height: 56px; }
.pl-foto { width: 56px; height: 56px; border-radius: 50%; object-fit: cover; object-position: 50% 8%; background: radial-gradient(circle at 50% 28%, #c7d2fe, #4F46E5);
  box-shadow: 0 0 0 2px rgba(196, 181, 253, .85); }
.pl-av .pl-esc { position: absolute; right: -7px; bottom: -5px; width: 26px; height: 26px; padding: 2px; border-radius: 50%; background: #fff; filter: none; box-shadow: 0 2px 6px rgba(13, 10, 38, .45); }
.pl-jn { font-family: 'Plus Jakarta Sans', 'Inter', sans-serif; font-size: 1.05rem; font-weight: 800; line-height: 1.15; }
.pl-js { margin-top: .15rem; font-size: .78rem; color: #C7D2FE; opacity: .78; }
.pl-h { margin-top: .2rem; font-family: 'Plus Jakarta Sans', 'Inter', sans-serif; font-size: 1.06rem; font-weight: 800; line-height: 1.25; letter-spacing: -.01em; color: #FFFFFF; }
.pl-sub { margin-top: .18rem; font-size: .78rem; color: rgba(226, 232, 240, .74); }
.pl-chs { display: flex; flex-wrap: wrap; align-items: center; gap: .35rem; margin-top: .6rem; }
.pl-ch { display: inline-flex; align-items: baseline; gap: .35rem; padding: .22rem .6rem; border-radius: 8px; font-size: .76rem; font-weight: 700; font-variant-numeric: tabular-nums;
  color: #EDE9FE; background: rgba(99, 102, 241, .22); border: 1px solid rgba(196, 181, 253, .22); }
.pl-ch i { font-style: normal; font-size: .62rem; font-weight: 700; letter-spacing: .09em; text-transform: uppercase; opacity: .72; }
.pl-ch.out { color: #FECDD3; background: rgba(225, 29, 72, .24); border-color: rgba(251, 113, 133, .35); } .pl-ch.dudoso { color: #FED7AA; background: rgba(251, 146, 60, .22); }
.pl-ch.duda { color: #FEF08A; background: rgba(251, 191, 36, .18); } .pl-ch.probable, .pl-ch.ok { color: #A7F3D0; background: rgba(52, 211, 153, .2); }
.pl-v2 .pl-tx { margin-top: .45rem; font-size: .79rem; line-height: 1.42; color: rgba(226, 232, 240, .82); }
.pl-v2 .pl-mv { background: rgba(13, 10, 38, .44); border: 1px solid rgba(196, 181, 253, .18); border-radius: 12px; padding: 9px 11px; margin-top: .55rem; }
.pl-v2 .pl-mv + .pl-mv { margin-top: .45rem; }
.pl-v2 .pl-mv .pl-tm { margin-top: 0; }

.pl-toast.pl-rica { position: relative; overflow: visible; align-items: flex-start; gap: .75rem; width: min(92vw, 396px); padding: .9rem 1rem 1.1rem 1.15rem;
  font-weight: 500;
  background: linear-gradient(150deg, rgba(21, 16, 63, .98) 0%, rgba(30, 23, 84, .97) 58%, rgba(42, 32, 110, .96) 100%);
  border: 1px solid rgba(167, 139, 250, .34);
  box-shadow: 0 22px 48px -10px rgba(19, 10, 63, .62), inset 0 1px 0 rgba(255, 255, 255, .08); --acr: 167, 139, 250; }
.pl-rica.sube { --acr: 52, 211, 153; }
.pl-rica.baja { --acr: 251, 146, 60; }
.pl-rica::before { content: ""; position: absolute; left: 0; top: 12px; bottom: 12px; width: 4px; background: linear-gradient(180deg, #6366F1, rgb(var(--acr))); border-radius: 0 4px 4px 0; pointer-events: none; }
.pl-rica::after { content: ""; position: absolute; inset: 0; border-radius: inherit; background: radial-gradient(ellipse at 18% 0%, rgba(99, 102, 241, .16) 0%, transparent 62%); pointer-events: none; }
.pl-ti { flex: none; display: grid; place-items: center; width: 44px; height: 44px; border-radius: 13px; font-size: 1.3rem;
  background: linear-gradient(135deg, rgba(99, 102, 241, .28), rgba(167, 139, 250, .14));
  box-shadow: inset 0 0 0 1.5px rgba(196, 181, 253, .42), 0 4px 12px -4px rgba(79, 70, 229, .35); }
.pl-tb { min-width: 0; flex: 1; }
.pl-tk { display: flex; justify-content: space-between; align-items: center; gap: .6rem; padding-right: 40px; font-size: .64rem; font-weight: 800; letter-spacing: .12em;
  text-transform: uppercase; color: #C4B5FD; }
.pl-tk em { font-style: normal; font-weight: 600; letter-spacing: .04em; color: rgba(226, 232, 240, .55); font-variant-numeric: tabular-nums; }
.pl-tp { display: flex; flex-wrap: wrap; align-items: center; gap: .35rem; margin-top: .25rem; font-family: 'Plus Jakarta Sans', 'Inter', sans-serif; font-size: 1rem; font-weight: 800; }
.pl-tp i { font-style: normal; font-size: .75rem; font-weight: 600; color: rgba(226, 232, 240, .6); }
.pl-eq { padding: .05rem .5rem; border-radius: 7px; background: rgba(99, 102, 241, .24); border: 1px solid rgba(196, 181, 253, .22); }
.pl-tp.pl-tt { font-family: inherit; font-size: .88rem; font-weight: 600; line-height: 1.35; display: block; }
.pl-tm { display: flex; flex-wrap: wrap; align-items: baseline; gap: .4rem; margin-top: .55rem; }
.pl-mk { align-self: center; padding: .12rem .55rem; border-radius: 999px; font-size: .64rem; font-weight: 800; letter-spacing: .08em; text-transform: uppercase;
  color: #EDE9FE; background: rgba(99, 102, 241, .28); border: 1px solid rgba(196, 181, 253, .24); }
.pl-de { font-size: .95rem; font-weight: 600; font-variant-numeric: tabular-nums; color: rgba(226, 232, 240, .55); text-decoration: line-through; text-decoration-color: rgba(226, 232, 240, .35); }
.pl-ar { color: #A78BFA; }
.pl-toast .pl-a { font-size: 1.5rem; line-height: 1; color: #fff; }
.pl-dl { align-self: center; margin-left: auto; padding: .14rem .58rem; border-radius: 999px; font-size: .72rem; font-weight: 800; font-variant-numeric: tabular-nums;
  color: rgb(var(--acr)); background: rgba(var(--acr), .18); }
.pl-tx { margin-top: .4rem; font-size: .74rem; font-weight: 500; color: rgba(226, 232, 240, .72); }
.pl-mv + .pl-mv { margin-top: .55rem; padding-top: .55rem; border-top: 1px solid rgba(196, 181, 253, .14); }
.pl-mv .pl-tm { margin-top: .5rem; }
.pl-mv + .pl-mv .pl-tm { margin-top: 0; }
.pl-dl.sube { color: #34D399; background: rgba(52, 211, 153, .18); } .pl-dl.baja { color: #FB923C; background: rgba(251, 146, 60, .18); }
.pl-pb { position: absolute; left: 14px; right: 14px; bottom: 0; height: 3px; border-radius: 999px; pointer-events: none;
  background: linear-gradient(90deg, #6366F1, rgb(var(--acr))); transform-origin: left;
  animation: pl-pb var(--ms, 9s) linear forwards; }
@keyframes pl-pb { to { transform: scaleX(0); } }
@media (prefers-reduced-motion: reduce) { .pl-pb { display: none; } .pl-toast { transition: none; } }
.pl-confeti { position: fixed; inset: 0; z-index: 1000003; pointer-events: none; }
@media (max-width: 767px) { .pl-dock { right: 12px; bottom: calc(78px + env(safe-area-inset-bottom, 0px)); } #pl-toasts { left: 10px; bottom: 82px; } }

/* El iframe del script no ocupa espacio */
[data-testid="stElementContainer"]:has(iframe[height="0"]), [data-testid="element-container"]:has(iframe[height="0"]) {
  position: absolute !important; width: 0 !important; height: 0 !important; margin: 0 !important; overflow: hidden !important; }


/* Ganchos invisibles de marcador (football.py) y panel oculto cuando hay un diálogo abierto (p. ej. «Abrir tabla en grande») */
[data-testid="stElementContainer"]:has(.pl-hook), [data-testid="element-container"]:has(.pl-hook) {
  position: absolute !important; width: 0 !important; height: 0 !important; margin: 0 !important; overflow: hidden !important; }
.pl-hook { display: none; }
html:has([role="dialog"]) .pl-dock { opacity: 0; pointer-events: none; transition: opacity .2s ease; }

/* Quien prefiere menos movimiento: sin nada de esto */
@media (prefers-reduced-motion: reduce) {
  #pl-load::before { display: none !important; }
  *, *::before, *::after {
    animation-duration: .001ms !important;
    animation-iteration-count: 1 !important;
    transition-duration: .001ms !important;
  }
}
</style>
"""

_PL_VERSION = 13

_JS = r"""
(function () {
  // Se ejecuta dentro de la ventana de la app (inyectado). No usar window.parent: en Streamlit Cloud
  // la app vive en un iframe y window.parent sería la ventana contenedora, no la app.
  const P = window.__slApp || window, D = P && P.document, V = 13;
  if (!P || !D) return;
  if (P.__pl && P.__pl.v === V) return;                         // ya instalado: no se duplica en cada ejecución de Streamlit
  if (P.__pl && P.__pl.destroy) { try { P.__pl.destroy(); } catch (e) {} }
  D.querySelectorAll('#pl-toasts, #pl-aurora, #pl-load, #pl-scroll, .pl-dock').forEach(el => el.remove());

  const root = D.documentElement, clean = [], timers = [];
  const after = (fn, ms) => { const id = P.setTimeout(fn, ms); timers.push(id); return id; };
  const stopAfter = id => { if (id) P.clearTimeout(id); };
  const on = (t, ev, fn, o) => { t.addEventListener(ev, fn, o); clean.push(() => t.removeEventListener(ev, fn, o)); };
  const store = { get(k, d) { try { const v = P.localStorage.getItem(k); return v === null ? d : v; } catch (e) { return d; } },
                  set(k, v) { try { P.localStorage.setItem(k, v); } catch (e) {} } };
  const reduce = P.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const debil = (P.navigator.hardwareConcurrency || 8) <= 2 || (P.navigator.deviceMemory || 8) <= 2;
  const est = { snd: store.get('pl_snd', '1') === '1', fx: store.get('pl_fx', debil ? '0' : '1') === '1' };
  const ligero = () => !est.fx || reduce;
  const aplicarFx = () => root.classList.toggle('pl-lite', ligero());
  aplicarFx();

  // Las tablas quedan fuera de todo efecto
  const NO = '.tabla-wrap, .tabla, .tg-wrap, [data-testid="stDataFrame"], [data-testid="stTable"]';
  const mk = (tag, cls, txt) => { const e = D.createElement(tag); if (cls) e.className = cls; if (txt) e.textContent = txt; return e; };

  // Sin sonidos ni efectos de puntero: la interfaz es silenciosa y estable.
  const sonar = () => {};

  // ---------------------------------------------------------------- Aurora, barras, panel
  const carga = mk('div'); carga.id = 'pl-load'; carga.setAttribute('aria-hidden', 'true'); D.body.appendChild(carga);

  const dock = mk('div', 'pl-dock'); dock.setAttribute('role', 'toolbar'); dock.setAttribute('aria-label', 'Asistente');
  const bAi = mk('button', 'sl-ai-btn'), bUp = mk('button', 'sube');
  [bAi, bUp].forEach(b => b.type = 'button');
  bAi.title = 'ScoreLine AI · Analista deportivo'; bAi.setAttribute('aria-label', 'Abrir ScoreLine AI');
  const avSrc = '__ROBOT_AVATAR_URI__';
  if (avSrc) {
    const imgAi = D.createElement('img');
    imgAi.src = avSrc; imgAi.alt = 'ScoreLine AI';
    bAi.appendChild(imgAi);
  } else {
    bAi.textContent = 'AI';
  }
  const badgeAi = D.createElement('span');
  badgeAi.className = 'sl-ai-dock-badge';
  function pintarBadgeAi(val) {
    if (!val) { badgeAi.className = 'sl-ai-dock-badge is-hide'; badgeAi.textContent = ''; }
    else { badgeAi.className = 'sl-ai-dock-badge' + (val === '0' ? ' is-zero' : ''); badgeAi.textContent = val; }
  }
  pintarBadgeAi(D.body.dataset.slAiBadge || '');
  bAi.appendChild(badgeAi);
  bAi.onclick = () => {
    sonar('click');
    const trig = D.querySelector('[class*="st-key-sl_ai_open_btn"] button');
    if (trig) trig.click();
  };
  bUp.innerHTML = '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><line x1="12" y1="19" x2="12" y2="5"/><polyline points="5 12 12 5 19 12"/></svg>';
  bUp.title = 'Volver arriba'; bUp.setAttribute('aria-label', 'Volver arriba');
  dock.append(bAi, bUp); D.body.appendChild(dock);

  let scroller = null, rafS = 0;
  const ES_SCROLL = '[data-testid="stMain"], section.main, [data-testid="stAppViewContainer"]';
  function pintarScroll() {
    rafS = 0; const s = scroller || root; bUp.classList.toggle('ver', s.scrollTop > 500);
  }
  on(D, 'scroll', e => {
    const t = e.target === D ? root : e.target;
    if (t.nodeType === 1 && (t === root || (t.matches && t.matches(ES_SCROLL)))) { scroller = t; if (!rafS) rafS = P.requestAnimationFrame(pintarScroll); }
  }, { passive: true, capture: true });
  bUp.onclick = () => { (scroller || root).scrollTo({ top: 0, behavior: 'smooth' }); sonar('click'); };
  on(D, 'visibilitychange', () => root.classList.toggle('pl-pausa', D.hidden));

  // ---------------------------------------------------------------- Avisos y confeti
  const cont = mk('div'); cont.id = 'pl-toasts'; cont.setAttribute('aria-live', 'polite'); D.body.appendChild(cont);
  const bTodo = mk('button', 'pl-todo', 'Cerrar todo'); bTodo.type = 'button'; bTodo.hidden = true; cont.appendChild(bTodo);
  const activos = () => Array.from(cont.querySelectorAll('.pl-toast:not(.sale):not([data-pl-cerrando="1"])'));
  const refTodo = () => { bTodo.hidden = activos().length < 2; };
  function cerrar(t, rapido) {
    if (!t || !t.isConnected || t.dataset.plCerrando === '1') return;
    t.dataset.plCerrando = '1';
    stopAfter(t.__plH); t.__plH = 0;
    t.style.height = t.offsetHeight + 'px'; void t.offsetHeight;          // fija la altura para que los demás avisos bajen suave al irse este
    t.classList.add('sale'); refTodo();
    after(() => { if (t.isConnected) t.remove(); refTodo(); }, rapido ? 80 : 280);
  }
  bTodo.addEventListener('click', e => { e.preventDefault(); e.stopPropagation(); activos().forEach(t => cerrar(t, true)); sonar('tick'); });
  cont.addEventListener('click', e => {
    const raw = e.target && e.target.nodeType === 3 ? e.target.parentElement : e.target;
    const xb = raw && raw.closest ? raw.closest('.pl-x') : null;
    if (!xb) return;
    e.preventDefault(); e.stopPropagation();
    const t = xb.closest('.pl-toast');
    sonar('tick');
    if (t) cerrar(t);
  });
  function colocar(t, ms) {                                   // pone un aviso en pantalla: se quita solo, o con la ✕
    ms = ms || 5200;
    while (activos().length >= 4) cerrar(activos()[0], true);
    t.style.setProperty('--ms', ms + 'ms');
    const x = mk('button', 'pl-x'); x.type = 'button'; x.title = 'Cerrar'; x.setAttribute('aria-label', 'Cerrar aviso');
    x.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" aria-hidden="true"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>';
    x.addEventListener('click', e => { e.preventDefault(); e.stopPropagation(); sonar('tick'); cerrar(t); });
    if (!t.querySelector('.pl-pb')) t.append(mk('i', 'pl-pb'));
    t.append(x); cont.appendChild(t); refTodo();
    // El tiempo corre SOLO mientras el mouse (no táctil) o el foco no está en la X; al soltarlo sigue por donde iba.
    let resta = ms, ini = performance.now();
    t.__plH = after(() => cerrar(t), resta);
    const esRaton = e => !e || !e.pointerType || e.pointerType !== 'touch';
    const pausar = e => {
      if (!esRaton(e) || (e && e.target && e.target.closest && e.target.closest('.pl-x'))) return;
      if (!t.__plH) return;
      stopAfter(t.__plH); t.__plH = 0; resta -= performance.now() - ini; t.classList.add('pausa');
    };
    const seguir = e => {
      if (!esRaton(e) || t.__plH || !t.isConnected || t.classList.contains('sale') || t.dataset.plCerrando === '1') return;
      ini = performance.now(); t.__plH = after(() => cerrar(t), Math.max(1500, resta)); t.classList.remove('pausa');
    };
    t.addEventListener('pointerenter', pausar); t.addEventListener('pointerleave', seguir);
    t.addEventListener('focusin', pausar); t.addEventListener('focusout', seguir);
    t.addEventListener('keydown', e => { if (e.key === 'Escape') cerrar(t); });
  }
  function aviso(emoji, partes, ms) {
    const t = mk('div', 'pl-toast'); t.append(mk('span', '', emoji));
    partes.forEach(p => t.append(p.b ? mk('b', '', p.t) : D.createTextNode(p.t)));
    colocar(t, ms);
  }
  function confeti() {
    return;                                                      // efecto retirado (diseño sobrio)
    const cv = mk('canvas', 'pl-confeti'); cv.width = P.innerWidth; cv.height = P.innerHeight; D.body.appendChild(cv);
    const g = cv.getContext('2d'), dep = (P.getComputedStyle(root).getPropertyValue('--pl-sport') || '').trim() || '#F26B21';
    const cs = [dep, '#F5B921', '#4F46E5', '#22C55E', '#EF4444', '#38BDF8'];
    const ps = Array.from({ length: 70 }, () => ({ x, y, vx: (Math.random() - .5) * 10, vy: -Math.random() * 9 - 3, w: 5 + Math.random() * 5, h: 3 + Math.random() * 4,
                                                   r: Math.random() * 6, vr: (Math.random() - .5) * .5, c: cs[Math.random() * cs.length | 0] }));
    let n = 0;
    (function bucle() {
      g.clearRect(0, 0, cv.width, cv.height); n++;
      ps.forEach(p => { p.vy += .28; p.vx *= .99; p.x += p.vx; p.y += p.vy; p.r += p.vr;
        g.save(); g.translate(p.x, p.y); g.rotate(p.r); g.globalAlpha = Math.max(0, 1 - n / 80); g.fillStyle = p.c; g.fillRect(-p.w / 2, -p.h / 2, p.w, p.h); g.restore(); });
      if (n < 80 && cv.isConnected) P.requestAnimationFrame(bucle); else cv.remove();
    })();
  }


  // ---------------------------------------------------------------- Alertas de favoritos (las envía alertas.py)
  let vistas = []; try { vistas = JSON.parse(store.get('pl_alertas', '[]')) || []; } catch (e) { vistas = []; }
  function notificar(a) {
    const N = P.Notification; if (!N || N.permission !== 'granted') return;
    try { const n = new N(a.titulo || 'Aviso', { body: a.cuerpo || a.texto || '', tag: a.id, icon: a.icono || undefined }); n.onclick = () => { P.focus(); n.close(); }; } catch (e) {}
  }
  const hora = () => { const d = new Date(); return String(d.getHours()).padStart(2, '0') + ':' + String(d.getMinutes()).padStart(2, '0'); };
  const NUM = '([+\\u2212\\u2013-]?[0-9]+(?:[.,][0-9]+)?)';       // admite +, -, − (U+2212) y – (U+2013)
  const RE_MOV = new RegExp('^(.+?) +' + NUM + ' *\\u2192 *' + NUM + ' *$');
  const num = s => parseFloat(String(s).replace(/[\u2212\u2013]/g, '-').replace(',', '.'));
  // Un cambio de línea llega como «BOS @ GS: Handicap local +8.5 → +7.5 · Total 210.5 → 209.5» (uno o varios mercados separados
  // por « · »), o con campos partido / mercado / de / a. Devuelve null si no es un cambio de línea.
  function leerLinea(a) {
    let partido, movs = [];
    if (a.de !== undefined && a.a !== undefined) { partido = String(a.partido || ''); movs = [{ mercado: String(a.mercado || 'Línea'), de: String(a.de), a: String(a.a) }]; }
    else {
      if (!(a.tipo === 'linea' || /l[ií]nea/i.test(String(a.titulo || '')))) return null;
      const txt = String(a.texto || ''), i = txt.indexOf(': ');
      if (i < 0) return null;
      partido = txt.slice(0, i);
      txt.slice(i + 2).split(' \u00B7 ').forEach(seg => { const m = RE_MOV.exec(seg.trim()); if (m) movs.push({ mercado: m[1], de: m[2], a: m[3] }); });
    }
    if (!movs.length) return null;
    const pp = partido.split(' @ '), pv = partido.split(' vs ');       // «visita @ local» o «local vs visita»
    const L = { partido, movs, local: '', visita: '' };
    if (pp.length === 2) { L.visita = pp[0]; L.local = pp[1]; } else if (pv.length === 2) { L.local = pv[0]; L.visita = pv[1]; }
    return L;
  }
  function cabecera(titulo) { const c = mk('div', 'pl-tk'); c.append(mk('span', '', titulo), mk('em', '', hora())); return c; }
  function explicar(m, L) {
    const de = num(m.de), x = num(m.a), dn = x - de;
    if (/^total/i.test(m.mercado)) return dn > 0 ? 'El mercado espera más puntos' : 'El mercado espera menos puntos';
    let eq = null;
    if (/local/i.test(m.mercado)) eq = L.local; else if (/visita/i.test(m.mercado)) eq = L.visita;
    else { const t = /[A-Z]{2,5}$/.exec(m.mercado); eq = t && t[0]; }
    if (!eq) return dn > 0 ? 'La línea sube' : 'La línea baja';
    if (de < 0 && x > 0) return eq + ' deja de ser favorito';
    if (de > 0 && x < 0) return eq + ' pasa a ser favorito';
    return dn < 0 ? eq + ' gana terreno en la línea' : eq + ' pierde terreno en la línea';
  }
  function filaMov(m, L) {
    const dn = num(m.a) - num(m.de), sube = dn > 0, w = mk('div', 'pl-mv');
    const etiqueta = m.mercado.replace(/local/i, L.local || 'local').replace(/visita/i, L.visita || 'visita');
    const fila = mk('div', 'pl-tm');
    fila.append(mk('span', 'pl-mk', etiqueta), mk('span', 'pl-de', m.de), mk('span', 'pl-ar', '\u2192'), mk('b', 'pl-a', m.a),
                mk('span', 'pl-dl ' + (sube ? 'sube' : 'baja'), (sube ? '\u25B2 ' : '\u25BC ') + String(+Math.abs(dn).toFixed(2))));
    w.append(fila, mk('div', 'pl-tx', explicar(m, L)));
    return w;
  }
  function tarjetaLinea(L) {
    const sig = L.movs.map(m => Math.sign(num(m.a) - num(m.de))), mismo = sig.every(x => x === sig[0]);
    const t = mk('div', 'pl-toast pl-rica' + (mismo ? (sig[0] > 0 ? ' sube' : ' baja') : '')), cuerpo = mk('div', 'pl-tb');
    const par = mk('div', 'pl-tp');
    if (L.local && L.visita) par.append(mk('span', 'pl-eq', L.partido.indexOf(' @ ') > 0 ? L.visita : L.local), mk('i', '', L.partido.indexOf(' @ ') > 0 ? '@' : 'vs'),
                                         mk('span', 'pl-eq', L.partido.indexOf(' @ ') > 0 ? L.local : L.visita));
    else par.append(D.createTextNode(L.partido));
    cuerpo.append(cabecera('Línea movida'), par);
    L.movs.forEach(m => cuerpo.append(filaMov(m, L)));
    t.append(mk('div', 'pl-ti', mismo ? (sig[0] > 0 ? '\uD83D\uDCC8' : '\uD83D\uDCC9') : '\uD83D\uDCCA'), cuerpo, mk('i', 'pl-pb'));
    return t;
  }
  function tarjetaGenerica(a) {
    const t = mk('div', 'pl-toast pl-rica'), cuerpo = mk('div', 'pl-tb');
    cuerpo.append(cabecera(a.titulo || 'Aviso'), mk('div', 'pl-tp pl-tt', a.texto || ''));
    t.append(mk('div', 'pl-ti', a.emoji || '\uD83D\uDD14'), cuerpo, mk('i', 'pl-pb'));
    return t;
  }
  // Aviso v2 (lo arma alertas.py con todo explicado): escudos del duelo o foto del jugador, titular, chips, cambios de línea y frases.
  const dur = t => Math.min(22000, Math.max(9000, 5500 + (t.textContent || '').length * 55));   // más texto, más tiempo para leerlo
  function img(src, cls, alt) { const i = mk('img', cls); i.alt = alt || ''; i.decoding = 'async'; i.referrerPolicy = 'no-referrer'; i.onerror = () => { i.style.visibility = 'hidden'; }; i.src = src; return i; }
  function cresta(e) {
    const w = mk('div', 'pl-eqb' + (e.fav ? ' fav' : '')); w.title = (e.nombre || e.abrev || '') + (e.fav ? ' (tu favorito)' : '');
    const ring = mk('div', 'pl-crest-ring');
    if (e.url) ring.append(img(e.url, 'pl-esc', e.abrev));
    w.append(ring, mk('b', '', e.abrev || '')); return w;
  }
  function filaMovV2(m) {
    const w = mk('div', 'pl-mv'), f = mk('div', 'pl-tm');
    f.append(mk('span', 'pl-mk', m.etiqueta), mk('span', 'pl-de', m.de), mk('span', 'pl-ar', '\u2192'), mk('b', 'pl-a', m.a),
             mk('span', 'pl-dl ' + (m.sube ? 'sube' : 'baja'), (m.sube ? '\u25B2 ' : '\u25BC ') + m.delta));
    w.append(f, mk('div', 'pl-tx', m.texto)); return w;
  }
  function tarjetaV2(a) {
    const t = mk('div', 'pl-toast pl-rica pl-v2 n-' + (a.nivel || 'info') + (a.nivel === 'sube' || a.nivel === 'baja' ? ' ' + a.nivel : '')), c = mk('div', 'pl-tb');
    t.setAttribute('role', 'status');
    c.append(cabecera((a.emoji ? a.emoji + '  ' : '') + (a.kicker || a.titulo || 'Aviso')));
    if (a.equipos && a.equipos.length) { const d = mk('div', 'pl-duelo'); a.equipos.forEach((e, i) => { if (i) d.append(mk('i', 'pl-at', a.sede || '@')); d.append(cresta(e)); }); c.append(d); }
    if (a.jugador) {
      const j = a.jugador, av = mk('div', 'pl-av'), tx = mk('div');
      if (j.foto) av.append(img(j.foto, 'pl-foto', j.nombre));
      if (j.equipo && j.equipo.url) av.append(img(j.equipo.url, 'pl-esc', j.equipo.abrev));
      tx.append(mk('div', 'pl-jn', j.nombre || ''), mk('div', 'pl-js', j.sub || ''));
      const f = mk('div', 'pl-jug'); f.append(av, tx); c.append(f);
    }
    if (a.titulo2) c.append(mk('div', 'pl-h', a.titulo2));
    if (a.sub) c.append(mk('div', 'pl-sub', a.sub));
    if (a.chips && a.chips.length) {
      const f = mk('div', 'pl-chs');
      a.chips.forEach(x => { const s = mk('span', 'pl-ch' + (x.c ? ' ' + x.c : '')); if (x.k) s.append(mk('i', '', x.k)); s.append(D.createTextNode(x.t)); f.append(s); });
      c.append(f);
    }
    (a.movs || []).forEach(m => c.append(filaMovV2(m)));
    (a.lineas || []).forEach(s => c.append(mk('div', 'pl-tx', s)));
    t.append(c, mk('i', 'pl-pb')); return t;
  }
  function alertas(items) {
    (items || []).forEach(a => {
      if (!a || !a.id || vistas.indexOf(a.id) !== -1) return;       // el navegador recuerda lo que ya mostró: nunca se repite
      vistas.push(a.id);
      const v2 = a.v === 2, L = v2 ? null : leerLinea(a), t = v2 ? tarjetaV2(a) : (L ? tarjetaLinea(L) : tarjetaGenerica(a));
      colocar(t, v2 ? dur(t) : 9000);
      sonar('alerta');
      notificar(L ? { id: a.id, titulo: 'Línea movida' + (L.partido ? ' \u00B7 ' + L.partido : ''),
                      texto: L.movs.map(m => m.mercado.replace(/local/i, L.local || 'local').replace(/visita/i, L.visita || 'visita') + ' ' + m.de + ' \u2192 ' + m.a
                             + ' (' + (num(m.a) > num(m.de) ? '\u25B2 ' : '\u25BC ') + String(+Math.abs(num(m.a) - num(m.de)).toFixed(2)) + ')').join(' \u00B7 ') } : a);
    });
    store.set('pl_alertas', JSON.stringify(vistas.slice(-300)));
  }

  // ---------------------------------------------------------------- Marcadores en vivo: detectar cambios
  const visto = new Map();
  function puntaje(card) { return Array.from(card.querySelectorAll('.hoy-marc > span:not(.sep)')).map(s => s.textContent.trim()).join(' - '); }
  function celebrar(el, nombres, marcador) {
    aviso('', [{ t: 'Cambio de marcador: ' }, { t: nombres + '  ' + marcador, b: true }]);
  }
  function revisar() {
    D.querySelectorAll('.hoy-card').forEach(card => {
      const noms = Array.from(card.querySelectorAll('.hoy-nom')).map(n => n.textContent.trim()); if (noms.length < 2) return;
      const clave = noms.join('|'), nuevo = puntaje(card); if (!nuevo) return;
      const antes = visto.get(clave); visto.set(clave, nuevo);
      if (antes !== undefined && antes !== nuevo) celebrar(card, noms.join(' vs '), nuevo);
    });
    D.querySelectorAll('[data-pl-score]').forEach(el => {                      // gancho genérico para otros paneles (fútbol, tenis...)
      const clave = 'x:' + (el.dataset.plId || el.id); const nuevo = el.textContent.trim(); if (!clave || !nuevo) return;
      const antes = visto.get(clave); visto.set(clave, nuevo);
      if (antes !== undefined && antes !== nuevo) celebrar(el, el.dataset.plNombre || 'Marcador', nuevo);
    });
  }
  let pend = 0;
  const mo = new P.MutationObserver(() => { if (!pend) pend = after(() => { pend = 0; revisar(); }, 250); });   // solo agenda; el trabajo va con retraso
  mo.observe(D.body, { childList: true, subtree: true });
  after(revisar, 600);

  P.__pl = { v: V, play: sonar, confetti: confeti, toast: aviso, alertas: alertas,
    destroy() { clean.forEach(f => f()); timers.forEach(stopAfter); mo.disconnect(); 
      [carga, dock, cont].forEach(n => n.remove()); root.classList.remove('pl-lite', 'pl-pausa'); delete P.__pl; } };
})();
"""


@st.cache_data(show_spinner=False)
def _robot_avatar_uri() -> str:
    import base64
    import os
    ruta = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "robot_avatar.png")
    try:
        with open(ruta, "rb") as f:
            return "data:image/png;base64," + base64.b64encode(f.read()).decode("ascii")
    except OSError:
        return ""


def aplicar(seccion=None, indice: int = 0):
    """Inyecta el CSS (en cada ejecución) y el script en window.parent (sin depender de iframes temporales)."""
    badge_txt = ""
    try:
        import chatbot_ai
        rest = chatbot_ai.consultas_restantes_hoy()
        badge_txt = "" if rest is None else str(rest)
    except Exception:  # noqa: BLE001
        badge_txt = ""
    st.markdown(_CSS.replace("__IDX__", str(int(indice))), unsafe_allow_html=True)
    core_code = _JS.replace("__ROBOT_AVATAR_URI__", _robot_avatar_uri())
    core_json = json.dumps(core_code, ensure_ascii=True).replace("</", "<\\/")
    boot_js = (
        "<script>(function(){var P=window.parent,D=P&&P.document;if(!P||!D)return;P.__slApp=P;"
        f"if(P.__pl&&P.__pl.v==={_PL_VERSION})return;"
        f"var code={core_json};"
        "try{var s=D.createElement('script');s.textContent=code;"
        "(D.head||D.body||D.documentElement).appendChild(s);s.remove();}catch(e){}"
        f"if(!P.__pl||P.__pl.v!=={_PL_VERSION}){{try{{(0,P.eval)(code);}}catch(e2){{try{{eval(code);}}catch(e3){{}}}}}}"
        "})();</script>"
    )
    components.html(boot_js, height=0)
    components.html(
        f"<script>try{{var d=window.parent.document,v={json.dumps(badge_txt)};"
        f"if(d&&d.body)d.body.dataset.slAiBadge=v;"
        f"var b=d&&d.querySelector('.sl-ai-dock-badge');"
        f"if(b){{if(!v){{b.className='sl-ai-dock-badge is-hide';b.textContent='';}}"
        f"else{{b.className='sl-ai-dock-badge'+(v==='0'?' is-zero':'');b.textContent=v;}}}}}}catch(e){{}}</script>",
        height=0,
    )
