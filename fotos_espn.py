"""Fotos de jugadores que sirve ESPN: apagadas por defecto (tienen derechos de autor de ESPN, la NBA o agencias, y
además está el derecho a la propia imagen de cada jugador).

Por defecto (FOTOS_JUGADORES vacío o «no»):
  · en el servidor, toda dirección de foto de ESPN (llevan «/i/headshots/») se cambia por una silueta genérica antes de
    llegar al navegador, en st.markdown, st.html, st.image y components.html (filtro central: no hay que tocar cada
    módulo y el navegador nunca pide la foto a ESPN);
  · en el navegador queda además un script de respaldo (MutationObserver) por si alguna se cuela por otro camino;
  · recorte.py no recorta fotos (los bustos sin fondo serían una versión modificada de una foto ajena).
Solo con FOTOS_JUGADORES = «si» (en los secretos de Streamlit o como variable de entorno) se muestran: úsalo únicamente
si se tiene una licencia que lo permita. Los escudos de los equipos y las fotos libres de Wikimedia Commons no cambian.
"""
from __future__ import annotations

import functools
import os
import re

import streamlit.components.v1 as _comp

PATRON = "/i/headshots/"
# Sin comillas (van escapadas como %27): la silueta se puede poner dentro de cualquier atributo o texto de JavaScript.
SILUETA = ("data:image/svg+xml,%3Csvg xmlns=%27http://www.w3.org/2000/svg%27 viewBox=%270 0 64 64%27%3E"
           "%3Ccircle cx=%2732%27 cy=%2724%27 r=%2712%27 fill=%27%2394A3B8%27/%3E"
           "%3Cpath d=%27M10 60c2-13 11-20 22-20s20 7 22 20z%27 fill=%27%2394A3B8%27/%3E%3C/svg%3E")
# Cualquier dirección de ESPN con «headshots» (directa o pasada por su redimensionador «combiner»).
_URL = re.compile(r"(?:https?:)?//a\d?\.espncdn\.com/[^\s\"'<>)\\]*headshots[^\s\"'<>)\\]*", re.IGNORECASE)
_SI = ("si", "sí", "true", "1", "on", "yes")


def activas() -> bool:
    """¿Se muestran las fotos de ESPN? Solo si FOTOS_JUGADORES = «si» (hace falta una licencia para eso)."""
    try:
        import streamlit as st
        valor = st.secrets.get("FOTOS_JUGADORES", "")
    except Exception:  # noqa: BLE001
        valor = ""
    valor = str(valor or os.environ.get("FOTOS_JUGADORES", "")).strip().lower()
    return valor in _SI


def limpiar(texto):
    """Cambia toda foto de ESPN del texto por la silueta. Lo que no es texto se devuelve tal cual."""
    if isinstance(texto, str) and "headshots" in texto:
        return _URL.sub(SILUETA, texto)
    return texto


def _envolver(fn, *, idx_texto: int = 0):
    """fn con su argumento de texto (posición idx_texto, o «body»/«html»/«image») pasado por limpiar()."""
    if getattr(fn, "__sl_sin_fotos__", False):
        return fn

    @functools.wraps(fn)
    def envuelta(*args, **kwargs):
        if len(args) > idx_texto:
            args = (*args[:idx_texto], limpiar(args[idx_texto]), *args[idx_texto + 1:])
        for k in ("body", "html", "image"):
            if k in kwargs:
                kwargs[k] = limpiar(kwargs[k])
        return fn(*args, **kwargs)

    envuelta.__sl_sin_fotos__ = True
    return envuelta


def _filtrar_servidor() -> None:
    """Instala el filtro en las funciones de Streamlit que dibujan HTML o imágenes (una vez por proceso)."""
    import streamlit as st
    from streamlit.delta_generator import DeltaGenerator as DG

    for nombre in ("markdown", "html", "image"):
        if hasattr(DG, nombre):                                  # st.container().markdown(...), columnas, etc.
            setattr(DG, nombre, _envolver(getattr(DG, nombre), idx_texto=1))
        if hasattr(st, nombre):                                  # st.markdown(...) (ya viene enlazado al principal)
            setattr(st, nombre, _envolver(getattr(st, nombre)))
    _comp.html = _envolver(_comp.html)                            # los módulos usan «components.html(...)»


_SCRIPT = """<script>
(function () {
  try {
    var W = window.parent, D = W.document;
    if (W.__slSinFotos) return;
    W.__slSinFotos = true;
    var SEL = 'img[src*="%(patron)s"]', SIL = "%(silueta)s";
    function una(img) { img.removeAttribute('srcset'); img.src = SIL; img.style.objectFit = 'contain'; }
    // los componentes con iframe propio (mismo origen) también dibujan fotos: se vigila su documento al cargar
    function marco(f) {
      try { if (f.contentDocument && f.contentDocument.readyState !== 'loading') vigilar(f.contentDocument); } catch (e) {}
      if (!f.__slSinFotos) { f.__slSinFotos = true; f.addEventListener('load', function () { try { vigilar(f.contentDocument); } catch (e) {} }); }
    }
    function cambiar(raiz) {
      if (!raiz.querySelectorAll) return;
      if (raiz.matches && raiz.matches(SEL)) una(raiz);
      if (raiz.tagName === 'IFRAME') marco(raiz);
      var imgs = raiz.querySelectorAll(SEL), fs = raiz.querySelectorAll('iframe'), i;
      for (i = 0; i < imgs.length; i++) una(imgs[i]);
      for (i = 0; i < fs.length; i++) marco(fs[i]);
    }
    function vigilar(doc) {
      if (!doc || !doc.documentElement || doc.__slSinFotos) return;
      doc.__slSinFotos = true;
      var st = doc.createElement('style');   // mientras el script la cambia, la foto no llega a verse
      st.textContent = SEL + '{visibility:hidden!important}';
      (doc.head || doc.documentElement).appendChild(st);
      cambiar(doc);
      new MutationObserver(function (ms) {
        for (var i = 0; i < ms.length; i++) {
          var m = ms[i];
          if (m.type === 'attributes') { cambiar(m.target); continue; }
          for (var j = 0; j < m.addedNodes.length; j++) if (m.addedNodes[j].nodeType === 1) cambiar(m.addedNodes[j]);
        }
      }).observe(doc.documentElement, { childList: true, subtree: true, attributes: true, attributeFilter: ['src'] });
    }
    vigilar(D);
  } catch (e) {}
})();
</script>"""


def filtrar() -> None:
    """Salvo que haya licencia (FOTOS_JUGADORES = «si»), quita las fotos de ESPN en el servidor. No dibuja nada:
    llamarla en app.py justo después de st.set_page_config, antes de cualquier pantalla (también la de bienvenida)."""
    if not activas():
        _filtrar_servidor()


def instalar() -> None:
    """Sin licencia, deja además el script de respaldo en el navegador (sí dibuja un componente invisible)."""
    if activas():
        return
    _filtrar_servidor()
    _comp.html(_SCRIPT % {"patron": PATRON, "silueta": SILUETA}, height=0, width=0)
