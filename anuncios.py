"""Espacio publicitario superior: una franja de 728×90 arriba de la barra superior, solo para el plan gratis.

Pro y administradores nunca lo ven. Se configura en `.streamlit/secrets.toml`:

    [ANUNCIOS.superior]
    activo = true
    modo = "simulacion"        # "simulacion" (por defecto) | "propio"
    demo = "tienda"            # opcional en simulación: fija uno ("tienda" | "streaming")
    # Solo para modo = "propio" (un anunciante directo):
    anunciante = "Marca"
    categoria = "general"      # "general" | "apuestas"
    licencia = "..."           # obligatorio si categoria = "apuestas": autorización del operador para operar en Chile
    titulo = "Titular del anuncio"
    descripcion = "Texto corto"
    cta = "Ver oferta"
    url = "https://..."
    imagen = "https://.../logo.png"   # opcional, cuadrada

El botón «Quitar anuncios» abre el modal de ScoreLine Pro. Hoy todo está apagado: ver PUBLICIDAD_ACTIVA.

Resguardos legales:
  · La simulación usa marcas ficticias: solo la ven los administradores (vista previa del espacio), nunca un usuario.
    Mostrar a usuarios reales anuncios de marcas inventadas sería publicidad engañosa (Ley 19.496).
  · No hay anuncios de prueba de apuestas. Un anuncio propio de apuestas solo se muestra si trae «licencia» (la
    autorización del operador para operar en Chile) y siempre lleva el aviso +18 / juego responsable. Promocionar
    casas de apuestas sin autorización es el riesgo legal más alto de la publicidad: no cargar ninguno sin revisarlo.
"""
from __future__ import annotations

import time
from html import escape as _esc

import streamlit as st

# Sin publicidad: ScoreLine es gratis y no tiene fines de lucro. Con anuncios pagados el sitio pasaría a ser comercial
# (uso comercial de los datos de ESPN, SII, etc.). Ni la franja superior ni los anuncios de auth.py se dibujan mientras
# esto sea False, aunque los secretos digan lo contrario.
PUBLICIDAD_ACTIVA = False
_DEFAULT = {"activo": True, "modo": "simulacion"}
_CLAVES = ("activo", "modo", "demo", "anunciante", "titulo", "descripcion", "cta", "url", "imagen", "categoria", "licencia")
AVISO_APUESTAS = "+18 · Juega con responsabilidad"

_CSS = """
<style>
html body .stApp [class*="st-key-sl_ad_top"] { position: relative; display: flex !important; flex-direction: row !important;
  align-items: center !important; gap: 0 !important; min-height: 64px; margin: 10px 0 0 !important; padding: 0 !important;
  background: var(--sl-surface, #fff); border: 1px solid var(--sl-border, #E4E4E7); border-radius: 12px; overflow: hidden; }
html body .stApp [class*="st-key-sl_ad_top"] > [data-testid="stElementContainer"]:first-of-type { flex: 1 1 auto !important; min-width: 0; width: auto !important; }
html body .stApp [class*="st-key-sl_ad_top"] > [data-testid="stElementContainer"]:has(.stButton) { flex: 0 0 auto !important; width: auto !important;
  padding: 0 12px 0 0; }
html body .sl-ad { display: flex; align-items: center; gap: 14px; min-width: 0; padding: 8px 12px; }
html body .sl-ad-tag { flex: none; align-self: flex-start; font-size: .58rem; font-weight: 700; letter-spacing: .08em; text-transform: uppercase;
  color: var(--sl-muted, #71717A); border: 1px solid var(--sl-border, #E4E4E7); border-radius: 4px; padding: 1px 5px; margin-top: 2px; }
html body .sl-ad-creativo { flex: 1; min-width: 0; display: flex; align-items: center; gap: 12px; height: 46px; padding: 0 14px 0 0;
  border-radius: 8px; text-decoration: none !important; color: inherit !important; overflow: hidden; }
html body .sl-ad-logo { flex: none; width: 46px; height: 46px; border-radius: 8px; display: grid; place-items: center; overflow: hidden;
  background: var(--sl-hover, #F4F4F5); }
html body .sl-ad-logo img { width: 100%; height: 100%; object-fit: cover; }
html body .sl-ad-txt { min-width: 0; line-height: 1.25; }
html body .sl-ad-txt b { display: block; font-size: .9rem; font-weight: 650; color: var(--sl-text, #18181B);
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
html body .sl-ad-txt span { display: block; font-size: .76rem; color: var(--sl-muted, #71717A); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
html body .sl-ad-cta { flex: none; margin-left: auto; font-size: .76rem; font-weight: 600; padding: 6px 12px; border-radius: 999px;
  background: var(--sl-text, #18181B); color: #fff !important; white-space: nowrap; }

/* Anuncios de demostración (marcas ficticias) */
html body .sl-ad-creativo.is-demo { padding: 0 6px 0 4px; gap: 11px; }
html body .sl-ad-creativo.is-demo .sl-ad-logo { width: 38px; height: 38px; border-radius: 9px; font-weight: 800; font-size: .8rem; letter-spacing: -.02em; }
html body .sl-ad-creativo.is-demo .sl-ad-logo svg { width: 20px; height: 20px; }
html body .sl-ad-legal { flex: none; display: flex; flex-direction: column; align-items: flex-end; gap: 2px; margin-left: auto;
  font-size: .62rem; line-height: 1.2; opacity: .8; white-space: nowrap; text-align: right; }
html body .sl-ad-prueba { font-size: .5rem; letter-spacing: .02em; opacity: .5; }
html body .sl-ad-18 { flex: none; font-size: .62rem; font-weight: 800; padding: 1px 5px; border-radius: 4px; border: 1px solid currentColor; }
html body .sl-ad-creativo.is-demo .sl-ad-cta { margin-left: 0; }


/* Tienda deportiva: crema y naranja */
html body .sl-ad-creativo.is-tienda { background: linear-gradient(100deg, #FFF7ED 0%, #FFEDD5 100%); border: 1px solid #FED7AA; color: #431407 !important; }
html body .sl-ad-creativo.is-tienda .sl-ad-logo { background: #EA580C; color: #FFF7ED; }
html body .sl-ad-creativo.is-tienda .sl-ad-txt b { color: #431407; }
html body .sl-ad-creativo.is-tienda .sl-ad-txt span { color: #9A3412; }
html body .sl-ad-creativo.is-tienda .sl-ad-cta { background: #EA580C; color: #FFFFFF !important; }

/* Streaming deportivo: violeta profundo */
html body .sl-ad-creativo.is-streaming { background: linear-gradient(100deg, #1E1B4B 0%, #3B1C7A 70%, #4C1D95 100%); color: #EDE9FE !important; }
html body .sl-ad-creativo.is-streaming .sl-ad-logo { background: #FFFFFF; color: #4C1D95; }
html body .sl-ad-creativo.is-streaming .sl-ad-txt b { color: #FFFFFF; }
html body .sl-ad-creativo.is-streaming .sl-ad-txt span { color: #C4B5FD; }
html body .sl-ad-creativo.is-streaming .sl-ad-cta { background: #FFFFFF; color: #3B1C7A !important; }

/* Quitar anuncios (abre Pro) */
html body .stApp [class*="st-key-sl_ad_quitar"] button { min-height: 32px !important; height: 32px !important; padding: 0 12px !important;
  border-radius: 999px !important; font-size: .74rem !important; font-weight: 600 !important; white-space: nowrap;
  background: transparent !important; border: 1px solid rgba(185, 138, 50, .45) !important; color: #8A6420 !important;
  -webkit-text-fill-color: #8A6420 !important; box-shadow: none !important; }
html body .stApp [class*="st-key-sl_ad_quitar"] button :is(p, span) { color: inherit !important; -webkit-text-fill-color: inherit !important; }
html body .stApp [class*="st-key-sl_ad_quitar"] button:hover { background: #FBF4E4 !important; border-color: #B98A32 !important; }

@media (max-width: 768px) {
  html body .stApp [class*="st-key-sl_ad_top"] { min-height: 56px; }
  html body .sl-ad { gap: 8px; padding: 6px 8px; }
  html body .sl-ad-tag { display: none; }
  html body .sl-ad-creativo { height: 42px; gap: 9px; padding-right: 8px; }
  html body .sl-ad-logo { width: 42px; height: 42px; }
  html body .sl-ad-txt span, html body .sl-ad-cta, html body .sl-ad-legal { display: none; }
  html body .sl-ad-creativo.is-demo .sl-ad-logo { width: 34px; height: 34px; }
  html body .stApp [class*="st-key-sl_ad_top"] > [data-testid="stElementContainer"]:has(.stButton) { padding-right: 8px; }
  html body .stApp [class*="st-key-sl_ad_quitar"] button { padding: 0 10px !important; }
  html body .stApp [class*="st-key-sl_ad_quitar"] button p { font-size: 0 !important; }
  html body .stApp [class*="st-key-sl_ad_quitar"] button p::after { content: "✦ Pro"; font-size: .74rem; }
}
</style>
"""

_ICONO = {
    "tienda": ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" '
               'stroke-linejoin="round"><path d="M8 3 4 6l2 4 2-1v12h8V9l2 1 2-4-4-3c-.5 1.5-2 2.5-4 2.5S8.5 4.5 8 3z"/></svg>'),
    "streaming": '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M8 5.5v13l10.5-6.5z"/></svg>',
}

# Anuncios de demostración con marcas ficticias (no son anunciantes reales): solo para la vista previa del administrador.
DEMOS = {
    "tienda": {"marca": "Cordillera Sports", "titulo": "Cordillera Sports · camisetas temporada 2026",
               "sub": "20% de descuento en NBA y fútbol · envío a todo Chile", "cta": "Ver tienda", "legal": ""},
    "streaming": {"marca": "EstadioPlay", "titulo": "EstadioPlay · mira los partidos en vivo",
                  "sub": "NBA, Primera División y copas internacionales · 7 días gratis", "cta": "Probar gratis", "legal": ""},
}
_ROTACION = ["tienda", "streaming"]
_SEG_ROTACION = 45


def demo_actual(ahora: float | None = None) -> str:
    """Qué anuncio de demostración toca ahora (cambia cada _SEG_ROTACION segundos)."""
    return _ROTACION[int((time.time() if ahora is None else ahora) // _SEG_ROTACION) % len(_ROTACION)]


def configuracion() -> dict | None:
    """Configuración del espacio superior (secrets + valores por defecto), o None si está desactivado."""
    cfg = dict(_DEFAULT)
    try:
        sec = (st.secrets.get("ANUNCIOS", {}) or {}).get("superior", {}) or {}
        cfg.update({k: sec[k] for k in _CLAVES if k in sec})
    except Exception:  # noqa: BLE001
        pass
    if not cfg.get("activo", True):
        return None
    if cfg.get("modo") == "propio" and not (cfg.get("titulo") and str(cfg.get("url", "")).startswith(("https://", "http://"))):
        cfg["modo"] = "simulacion"   # anuncio propio incompleto: mejor la simulación que un anuncio roto
    if cfg.get("modo") == "propio" and es_apuestas(cfg) and not str(cfg.get("licencia") or "").strip():
        cfg["modo"] = "simulacion"   # casa de apuestas sin autorización para operar en Chile: no se publica
    return cfg


def es_apuestas(cfg: dict) -> bool:
    return str(cfg.get("categoria") or "").strip().lower() == "apuestas"


def _es_admin() -> bool:
    try:
        import auth
        return bool(auth.es_admin())
    except Exception:  # noqa: BLE001
        return False


def _sin_anuncios() -> bool:
    """Pro y administradores no ven anuncios."""
    try:
        import auth
        import planes
        return bool(planes.es_pro() or auth.es_pro())
    except Exception:  # noqa: BLE001
        return False


def creativo_html(cfg: dict) -> str:
    if cfg.get("modo") == "propio":
        img = (f'<img src="{_esc(str(cfg["imagen"]))}" alt="">' if cfg.get("imagen") else "")
        sub = _esc(str(cfg.get("descripcion") or cfg.get("anunciante") or ""))
        aviso = ""
        if es_apuestas(cfg):   # siempre visible en un anuncio de apuestas, con la autorización del operador
            aviso = (f'<span class="sl-ad-18">+18</span><span class="sl-ad-legal"><span>{_esc(AVISO_APUESTAS)}</span>'
                     f'<span class="sl-ad-prueba">{_esc(str(cfg.get("licencia") or ""))}</span></span>')
        return (f'<a class="sl-ad-creativo" href="{_esc(str(cfg["url"]))}" target="_blank" rel="sponsored noopener noreferrer">'
                f'<span class="sl-ad-logo">{img}</span>'
                f'<span class="sl-ad-txt"><b>{_esc(str(cfg["titulo"]))}</b><span>{sub}</span></span>'
                f'{aviso}<span class="sl-ad-cta">{_esc(str(cfg.get("cta") or "Ver más"))}</span></a>')
    clave = cfg.get("demo") if cfg.get("demo") in DEMOS else demo_actual()
    d = DEMOS[clave]
    edad = '<span class="sl-ad-18">+18</span>' if d["legal"] else ""
    aviso = f'<span>{_esc(d["legal"])}</span>' if d["legal"] else ""   # el aviso +18 se mantiene legible
    legal = f'<span class="sl-ad-legal">{aviso}<span class="sl-ad-prueba">anuncio de prueba</span></span>'
    return (f'<div class="sl-ad-creativo is-demo is-{clave}" title="Anuncio de prueba">'
            f'{d.get("logotipo") or f"<span class=sl-ad-logo>{_ICONO[clave]}</span>"}'
            f'<span class="sl-ad-txt"><b>{_esc(d["titulo"])}</b><span>{_esc(d["sub"])}</span></span>'
            f'{edad}{legal}<span class="sl-ad-cta">{_esc(d["cta"])}</span></div>')


def _quitar_anuncios() -> None:
    st.session_state["_abrir_modal_pro"] = "Navega sin anuncios con ScoreLine Pro."


def banner_superior() -> None:
    """Dibuja la franja publicitaria superior si corresponde (plan gratis y espacio activo)."""
    if not PUBLICIDAD_ACTIVA or _sin_anuncios():
        return
    cfg = configuracion()
    if not cfg:
        return
    if cfg.get("modo") != "propio" and not _es_admin():
        return   # la simulación (marcas ficticias) es solo una vista previa para el administrador
    st.markdown(_CSS, unsafe_allow_html=True)   # separado: los bloques con <style> se ocultan (pulido.py)
    with st.container(key="sl_ad_top"):
        st.markdown(f'<div class="sl-ad" role="complementary" aria-label="Publicidad">'
                    f'<span class="sl-ad-tag">Publicidad</span>{creativo_html(cfg)}</div>', unsafe_allow_html=True)
        st.button("✦ Quitar anuncios", key="sl_ad_quitar", on_click=_quitar_anuncios, help="Sin anuncios con ScoreLine Pro")
