"""Modo oscuro / claro a elección del usuario (interruptor del menú ☰ de la barra superior).

La app se ve en OSCURO por defecto (DEFECTO), sea cual sea el modo del dispositivo; el usuario puede pasar a claro.
oscuro.py y otras hojas pintan el oscuro dentro de @media (prefers-color-scheme: dark), y un script que vive en la página
reescribe esas condiciones al vuelo, sin tocar ninguna hoja ni recargar:
  - forzar oscuro: (prefers-color-scheme: dark) → (min-width: 0px)   (siempre se cumple)
  - forzar claro:  (prefers-color-scheme: dark) → (max-width: 0px)   (nunca se cumple)
Si Streamlit vuelve a dibujar un <style>, un MutationObserver reaplica el cambio antes de pintar (sin parpadeo).

Dónde se guarda la elección:
  - En el navegador (localStorage «sl-tema»: «oscuro» | «claro»), así que se recuerda entre visitas.
  - Con sesión, además en la cuenta (preferencias.guardar_tema): al tocar el interruptor, el script pulsa un botón oculto
    de app.py («sl_tema_a_oscuro» / «sl_tema_a_claro») y Python lo guarda. Al abrir la app en otro dispositivo,
    instalar(preferencias.tema()) deja ese modo en el navegador y lo aplica.

El interruptor es HTML (no un widget de Streamlit): el script lo atiende por delegación de eventos y su estado visual
sale del atributo data-sl-tema de <html>, así que nunca se desincroniza con lo que se ve.

Uso en app.py:
    modo_tema.instalar(preferencias.tema())                # una vez por ejecución; None sin sesión o sin elección
    st.markdown(modo_tema.interruptor_html(), unsafe_allow_html=True)   # dentro del menú
"""
import streamlit.components.v1 as _comp

_VERSION = "5"
DEFECTO = "oscuro"   # sin elección guardada

# Se ejecuta en la ventana de la app (no en el iframe del componente), para que siga vivo entre ejecuciones.
_JS_PAGINA = r"""
(function () {
  var W = window, D = document, VERSION = '__V__';
  if (W.__slTema && W.__slTema.v === VERSION) { W.__slTema.aplicar(); return; }
  if (W.__slTema && W.__slTema.quitar) { try { W.__slTema.quitar(); } catch (e) {} }   // versión anterior: sin dobles
  var CLAVE = 'sl-tema', DEFECTO = '__DEFECTO__';
  var mmReal = W.__slMMReal || W.matchMedia.bind(W);
  W.__slMMReal = mmReal;
  var MQ = mmReal('(prefers-color-scheme: dark)');

  // Widgets nativos de Streamlit: su tema «automático» pregunta a matchMedia('(prefers-color-scheme: dark)') y se
  // recalcula con el evento «afterprint». Se responde con la elección del usuario y se dispara ese evento al cambiar,
  // así campos, popovers y botones nativos cambian en vivo junto con el resto.
  W.matchMedia = function (q) {
    var p = preferido(), real = mmReal(q);
    if (String(q).indexOf('prefers-color-scheme') === -1) return real;
    var quiereOscuro = /dark/i.test(q);
    return {
      matches: (p === 'oscuro') === quiereOscuro, media: real.media, onchange: null,
      addEventListener: function (t, f, o) { real.addEventListener(t, f, o); },
      removeEventListener: function (t, f, o) { real.removeEventListener(t, f, o); },
      addListener: function (f) { real.addListener(f); }, removeListener: function (f) { real.removeListener(f); },
      dispatchEvent: function (e) { return real.dispatchEvent(e); }
    };
  };
  function avisarStreamlit() { try { W.dispatchEvent(new Event('afterprint')); } catch (e) {} }
  var ORIG = new WeakMap();
  var RE_OSC = /\(\s*prefers-color-scheme\s*:\s*dark\s*\)/gi, RE_CLA = /\(\s*prefers-color-scheme\s*:\s*light\s*\)/gi;

  function leer() {
    try { var v = W.localStorage.getItem(CLAVE); return v === 'oscuro' || v === 'claro' ? v : null; } catch (e) { return null; }
  }
  function preferido() { return leer() || DEFECTO; }   // sin elección: el modo por defecto (oscuro)
  function esOscuro() { return preferido() === 'oscuro'; }

  function reescribir(reglas, forzar, oscuro) {
    for (var i = 0; i < reglas.length; i++) {
      var r = reglas[i];
      if (r.media) {
        var o = ORIG.get(r);
        if (o === undefined) { o = r.media.mediaText; ORIG.set(r, o); }
        if (o.indexOf('prefers-color-scheme') !== -1) {
          var n = !forzar ? o : o.replace(RE_OSC, oscuro ? '(min-width: 0px)' : '(max-width: 0px)')
                                 .replace(RE_CLA, oscuro ? '(max-width: 0px)' : '(min-width: 0px)');
          if (r.media.mediaText !== n) { try { r.media.mediaText = n; } catch (e) {} }
        }
      }
      if (r.cssRules) { try { reescribir(r.cssRules, forzar, oscuro); } catch (e) {} }
    }
  }

  function aplicar() {
    var oscuro = esOscuro(), forzar = oscuro !== MQ.matches;
    var html = D.documentElement;
    if (html.getAttribute('data-sl-tema') !== (oscuro ? 'oscuro' : 'claro')) html.setAttribute('data-sl-tema', oscuro ? 'oscuro' : 'claro');
    html.style.colorScheme = forzar ? (oscuro ? 'dark' : 'light') : '';
    for (var s = 0; s < D.styleSheets.length; s++) {
      var rs = null;
      try { rs = D.styleSheets[s].cssRules; } catch (e) { continue; }
      if (rs) reescribir(rs, forzar, oscuro);
    }
    var sws = D.querySelectorAll('.sl-tema-sw');
    for (var k = 0; k < sws.length; k++) sws[k].setAttribute('aria-checked', oscuro ? 'true' : 'false');
  }

  // Muchas piezas animan background/color/borde: al cambiar de tema, el texto pasaba al color nuevo al instante
  // mientras el fondo seguía a mitad de camino (texto blanco sobre gris claro, ilegible). Mientras dura el cambio se
  // apagan las transiciones (menos la del propio interruptor) y todo cambia de golpe.
  var tSinTrans = null;
  function sinTransiciones() {
    var st = D.getElementById('sl-tema-sin-trans');
    if (!st) {
      st = D.createElement('style');
      st.id = 'sl-tema-sin-trans';
      st.textContent = '*:not(.sl-sw):not(.sl-sw *),*::before,*::after{transition:none!important}';
      (D.head || D.documentElement).appendChild(st);
    }
    clearTimeout(tSinTrans);
    // Streamlit vuelve a pintar sus widgets nativos un poco después (evento afterprint): se espera a que termine
    tSinTrans = setTimeout(function () {
      var s = D.getElementById('sl-tema-sin-trans');
      if (s) s.remove();
    }, 700);
  }

  function fijar(modo) {   // el modo guardado en la cuenta (lo pasa instalar al abrir la app)
    if ((modo !== 'oscuro' && modo !== 'claro') || leer() === modo) return;
    try { W.localStorage.setItem(CLAVE, modo); } catch (e) {}
    sinTransiciones();
    aplicar();
    avisarStreamlit();
  }

  function cambiar() {
    var nuevo = esOscuro() ? 'claro' : 'oscuro';
    try { W.localStorage.setItem(CLAVE, nuevo); } catch (e) {}
    sinTransiciones();
    aplicar();
    avisarStreamlit();
    // con sesión, app.py dibuja dos botones ocultos: pulsar el del modo nuevo lo guarda en la cuenta
    var b = D.querySelector('[class*="st-key-sl_tema_a_' + nuevo + '"] button');
    if (b) { try { b.click(); } catch (e) {} }
  }

  function alClic(e) {
    var sw = e.target && e.target.closest ? e.target.closest('.sl-tema-sw') : null;
    if (!sw) return;
    e.preventDefault(); e.stopPropagation();
    cambiar();
  }
  function alTecla(e) {
    var sw = e.target && e.target.closest ? e.target.closest('.sl-tema-sw') : null;
    if (!sw || (e.key !== 'Enter' && e.key !== ' ')) return;
    e.preventDefault();
    cambiar();
  }
  D.addEventListener('click', alClic, true);
  D.addEventListener('keydown', alTecla, true);

  // Streamlit agrega o reemplaza <style> al volver a dibujar: se reaplica en el mismo ciclo (antes de pintar).
  var obs = new MutationObserver(function (ms) {
    for (var i = 0; i < ms.length; i++) {
      var m = ms[i], t = m.target;
      if (t.nodeName === 'STYLE' || (t.parentNode && t.parentNode.nodeName === 'STYLE')) { aplicar(); return; }
      for (var j = 0; j < m.addedNodes.length; j++) {
        var n = m.addedNodes[j];
        if (n.nodeType !== 1) continue;
        if (n.nodeName === 'STYLE' || n.nodeName === 'LINK' || n.querySelector('style, link[rel="stylesheet"], .sl-tema-sw')) { aplicar(); return; }
      }
    }
  });
  obs.observe(D.documentElement, { childList: true, subtree: true, characterData: true });
  try { MQ.addEventListener('change', aplicar); } catch (e) {}

  function quitar() {
    obs.disconnect();
    D.removeEventListener('click', alClic, true);
    D.removeEventListener('keydown', alTecla, true);
    try { MQ.removeEventListener('change', aplicar); } catch (e) {}
  }
  W.__slTema = { v: VERSION, aplicar: aplicar, cambiar: cambiar, fijar: fijar, quitar: quitar };
  aplicar();
  avisarStreamlit();
})();
"""

_INSTALADOR = """<script>
(function () {
  try {
    var P = window.parent;
    if (!P || !P.document) return;
    var modo = %(modo)s;
    if (P.__slTema && P.__slTema.v === %(v)s) { if (modo) P.__slTema.fijar(modo); P.__slTema.aplicar(); return; }
    var s = P.document.createElement('script');
    s.id = 'sl-modo-tema';
    s.textContent = %(codigo)s;
    var viejo = P.document.getElementById('sl-modo-tema');
    if (viejo) viejo.remove();
    (P.document.head || P.document.documentElement).appendChild(s);
    if (modo && P.__slTema) P.__slTema.fijar(modo);
  } catch (e) {}
})();
</script>"""

_LUNA = ('<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.8" '
         'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20.5 14.2A8.5 8.5 0 1 1 9.8 3.5 '
         '6.8 6.8 0 0 0 20.5 14.2z"/></svg>')


def instalar(preferido: str | None = None) -> None:
    """Deja el script del tema en la página (solo la primera vez o si cambió de versión) y lo reaplica.
    `preferido`: el modo guardado en la cuenta («oscuro» | «claro»); si viene, se deja en el navegador y se aplica."""
    import json
    codigo = _JS_PAGINA.replace("__V__", _VERSION).replace("__DEFECTO__", DEFECTO)
    modo = preferido if preferido in ("oscuro", "claro") else None
    _comp.html(_INSTALADOR % {"v": json.dumps(_VERSION), "codigo": json.dumps(codigo), "modo": json.dumps(modo)},
               height=0, width=0)


def interruptor_html() -> str:
    """Fila «Modo oscuro» con su interruptor, para el menú ☰."""
    return ('<div class="sl-menu-fila sl-tema-sw" role="switch" tabindex="0" aria-checked="false" aria-label="Modo oscuro">'
            f'<span class="sl-menu-ico">{_LUNA}</span><span class="sl-menu-txt">Modo oscuro</span>'
            '<span class="sl-sw" aria-hidden="true"><i></i></span></div>')
