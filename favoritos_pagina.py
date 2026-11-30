"""Página «Favoritos»: eliges el deporte, buscas y marcas con la estrella. Al lado, lo que sigues, ordenado por deporte.

  · Fútbol: equipos de las ligas del analizador (escudos de ESPN).
  · NBA: los 30 equipos y los jugadores de la vista Jugadores.
  · Tenis: tenistas activos del top 150 de ATP y WTA (foto de fotos_jugadores).

Todo va dentro de un fragmento: escribir (con sugerencias al vuelo), cambiar de deporte o tocar una estrella no recarga
el resto de la app. Los favoritos se guardan con favoritos.py (en la cuenta o, sin sesión, en la sesión).
Estilos en tema.py (bloque «Favoritos»).
"""
from __future__ import annotations

import hashlib
import re
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from html import escape as _esc

import streamlit as st

import favoritos
import favoritos_datos as fd

DEPORTES = ["Fútbol", "NBA", "Tenis"]
GRUPOS = [("Fútbol", ("futbol",)), ("NBA", ("equipos", "jugadores")), ("Tenis", ("tenis",))]
MAX_RESULTADOS = 8
VERSION_CATALOGO = 3   # súbela si cambia cómo se arma un catálogo: así la caché no devuelve el formato viejo
_PLACEHOLDER = {"Fútbol": "Busca un equipo de fútbol", "NBA": "Busca un equipo o jugador de la NBA",
                "Tenis": "Busca un tenista de la ATP o la WTA"}
_VACIO_GRUPO = {"Fútbol": "Aún no sigues equipos de fútbol.", "NBA": "Aún no sigues equipos ni jugadores de la NBA.",
                "Tenis": "Aún no sigues tenistas."}


def _norm(s) -> str:
    """Sin tildes, mayúsculas ni signos: «Colo-Colo» y «colo colo» quedan iguales."""
    txt = unicodedata.normalize("NFD", str(s or "")).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", txt).strip()


def _juega_hoy(it: dict, hoy: set[str]) -> bool:
    """Inicio usa nombres cortos («Kings») y el catálogo, completos («Sacramento Kings»)."""
    n = _norm(it["n"])
    return any(h and (h == n or n.endswith(" " + h) or n.startswith(h + " ")) for h in hoy)


# ---------------------------------------------------------------- catálogos (lo que se puede buscar)
@st.cache_data(ttl=86400, show_spinner=False)
def catalogo_futbol(version: int = VERSION_CATALOGO) -> list[dict]:
    """Equipos de las ligas del analizador de fútbol. Si no llega ninguno, LANZA (para no guardar vacío en caché)."""
    import analizar_futbol as af
    import football_lineas as fl
    from common import get_json

    def liga(par):
        slug, nombre_liga = par
        try:
            js = get_json(fl.ESPN_EQUIPOS.format(liga=slug), params={"limit": 100})
            equipos = js["sports"][0]["leagues"][0]["teams"]
        except Exception:  # noqa: BLE001
            return []
        out = []
        for t in equipos:
            t = t.get("team", t)
            nombre = t.get("displayName") or t.get("name") or ""
            logos = t.get("logos") or []
            otros = [t.get(k) for k in ("displayName", "shortDisplayName", "name", "location", "abbreviation")]
            out.append({"tipo": "futbol", "id": f"{slug}:{t.get('id')}", "n": nombre, "s": nombre_liga,
                        "img": logos[0].get("href", "") if logos else "", "busca": " ".join(_norm(x) for x in otros if x)})
        return out

    with ThreadPoolExecutor(max_workers=8) as pool:
        partes = list(pool.map(liga, af.LIGAS.items()))
    items = [x for p in partes for x in p if x["n"]]
    if not items:
        raise RuntimeError("ESPN no devolvió equipos de fútbol")
    return items


@st.cache_data(ttl=3600, show_spinner=False)
def catalogo_nba(version: int = VERSION_CATALOGO) -> list[dict]:
    items = [{"tipo": "equipos", "id": e["id"], "n": e["nombre"], "s": "Equipo NBA", "img": fd.escudo(e["abrev"]),
              "busca": _norm(f'{e["nombre"]} {e["abrev"]}')} for e in fd.mapa_equipos().values()]
    items += [{"tipo": "jugadores", "id": j["id"], "n": j["nombre"], "s": f'Jugador · {j["equipo"]}' if j["equipo"] else "Jugador",
               "img": fd.foto(j["id"]), "busca": _norm(f'{j["nombre"]} {j["equipo"]}')} for j in fd.jugadores_info().values()]
    return items


@st.cache_data(ttl=1800, show_spinner=False)
def catalogo_tenis(version: int = VERSION_CATALOGO) -> list[dict]:
    import analizar_tenis as at
    items = []
    for tour in ("ATP", "WTA"):
        try:
            datos = at.tenistas(tour)
        except Exception:  # noqa: BLE001
            continue
        for nombre, d in sorted(datos.items(), key=lambda x: x[1].get("rank") or 9999):
            # el ranking de la fuente es el del último partido registrado: sirve para ordenar, no para mostrarlo
            items.append({"tipo": "tenis", "id": f"{tour}:{nombre}", "n": nombre, "s": tour,
                          "img": "", "busca": _norm(nombre), "rank": d.get("rank") or 9999})
    if not items:
        raise RuntimeError("Sin datos de tenis")
    return items


def _catalogo(dep: str) -> list[dict]:
    return {"Fútbol": catalogo_futbol, "NBA": catalogo_nba, "Tenis": catalogo_tenis}[dep]()


# ---------------------------------------------------------------- búsqueda y sugerencias (puras: se prueban)
def buscar(items: list[dict], q: str, n: int = MAX_RESULTADOS) -> list[dict]:
    """Coincidencias sin tildes ni mayúsculas: primero las que empiezan por lo escrito (el nombre o una palabra)."""
    q = _norm(q)
    if not q:
        return []
    al_inicio, dentro = [], []
    for it in items:
        b = it["busca"]
        if b.startswith(q) or any(w.startswith(q) for w in b.split()):
            al_inicio.append(it)
        elif q in b:
            dentro.append(it)
    return (al_inicio + dentro)[:n]


def sugerencias(dep: str, items: list[dict], nombres_hoy: list[str], n: int = MAX_RESULTADOS) -> list[dict]:
    """Sin texto: los que juegan hoy primero; luego, en tenis los mejor rankeados (ATP y WTA intercalados) y en el
    resto el orden del catálogo (equipos antes que jugadores en la NBA)."""
    hoy = {_norm(x) for x in nombres_hoy if x}
    primero = [it for it in items if it["tipo"] != "jugadores" and _juega_hoy(it, hoy)]
    if dep == "Tenis":
        atp = [it for it in items if it["id"].startswith("ATP:")]
        wta = [it for it in items if it["id"].startswith("WTA:")]
        resto = [x for par in zip(atp, wta) for x in par]
    else:
        resto = [it for it in items if it["tipo"] != "jugadores"]
    out, vistos = [], set()
    for it in primero + resto:
        if it["id"] not in vistos:
            vistos.add(it["id"])
            out.append(it)
    return out[:n]


def _nombres_hoy() -> list[str]:
    try:
        import inicio
        _, partidos = inicio._resumen_dia()
    except Exception:  # noqa: BLE001
        return []
    return [(m.get(lado) or {}).get("nombre", "") for m in partidos for lado in ("home", "away")]


# ---------------------------------------------------------------- favoritos guardados (para la columna «Siguiendo»)
def _item_favorito(tipo: str, ident: str) -> dict:
    m = favoritos.meta(tipo, ident)
    it = {"tipo": tipo, "id": ident, "n": m.get("n", ""), "img": m.get("img", ""), "s": m.get("s", "")}
    if not it["n"] and tipo == "equipos":
        e = fd.mapa_equipos().get(ident) or {}
        it.update(n=e.get("nombre", f"Equipo {ident}"), img=fd.escudo(e.get("abrev", "")), s="Equipo NBA")
    elif not it["n"] and tipo == "jugadores":
        j = fd.jugadores_info().get(ident) or {}
        it.update(n=j.get("nombre", f"Jugador {ident}"), img=fd.foto(ident), s=f'Jugador · {j.get("equipo", "")}'.strip(" ·"))
    elif not it["n"]:
        it["n"] = ident.split(":", 1)[-1]
    return it


def _con_fotos_tenis(items: list[dict]) -> list[dict]:
    faltan = [it["n"] for it in items if it["tipo"] == "tenis" and not it.get("img")]
    if not faltan:
        return items
    try:
        import fotos_jugadores
        fotos = fotos_jugadores.fotos(faltan, "tenis")
    except Exception:  # noqa: BLE001
        fotos = {}
    return [{**it, "img": it.get("img") or fotos.get(it["n"], "")} for it in items]


# ---------------------------------------------------------------- dibujo
def _iniciales(nombre: str) -> str:
    partes = [p for p in str(nombre).replace(".", " ").split() if p]
    return "".join(p[0] for p in partes[:2]).upper() or "?"


def _fila_html(it: dict) -> str:
    redondo = " es-persona" if it["tipo"] in ("jugadores", "tenis") else ""
    img = (f'<img src="{_esc(it["img"])}" alt="" loading="lazy">' if it.get("img")
           else f'<span>{_esc(_iniciales(it["n"]))}</span>')
    sub = f'<small>{_esc(it["s"])}</small>' if it.get("s") else ""
    return f'<div class="fv-fila"><span class="fv-img{redondo}">{img}</span><span class="fv-txt"><b>{_esc(it["n"])}</b>{sub}</span></div>'


def _alternar(it: dict) -> None:
    if favoritos.es_favorito(it["tipo"], it["id"]):
        favoritos.quitar(it["tipo"], it["id"])
        st.session_state["fv_aviso"] = (f"{it['n']} ya no está en tus favoritos", ":material/star_border:")
    else:
        favoritos.agregar(it["tipo"], it["id"], it)
        st.session_state["fv_aviso"] = (f"{it['n']} se añadió a tus favoritos", ":material/star:")


def _fila(it: dict, lugar: str) -> None:
    fav = favoritos.es_favorito(it["tipo"], it["id"])
    h = hashlib.md5(f'{it["tipo"]}:{it["id"]}'.encode()).hexdigest()[:10]
    with st.container(key=f"fv_fila_{lugar}_{h}", horizontal=True, vertical_alignment="center", gap="small"):
        st.markdown(_fila_html(it), unsafe_allow_html=True)
        st.button("Quitar de favoritos" if fav else "Añadir a favoritos", key=f"fv_{'si' if fav else 'no'}_{lugar}_{h}",
                  on_click=_alternar, args=(it,))


def _resultados(dep: str) -> None:
    q = st.text_input("Buscar", key="fv_q", placeholder=_PLACEHOLDER[dep], label_visibility="collapsed",
                      icon=":material/search:", live=True)
    with st.container(key="fv_resultados"):
        try:
            with st.spinner("Cargando…"):
                items = _catalogo(dep)
        except Exception:  # noqa: BLE001
            st.markdown('<p class="fv-nota">No pudimos cargar la lista ahora mismo. Inténtalo de nuevo en un momento.</p>',
                        unsafe_allow_html=True)
            return
        if q.strip():
            encontrados = buscar(items, q)
            titulo = f"Resultados para «{_esc(q.strip())}»" if encontrados else f"Sin resultados para «{_esc(q.strip())}»"
        else:
            encontrados = sugerencias(dep, items, _nombres_hoy())
            titulo = "Sugerencias"
        st.markdown(f'<div class="fv-rotulo">{titulo}</div>', unsafe_allow_html=True)
        for it in _con_fotos_tenis(encontrados):
            _fila(it, "r")
        if q.strip() and not encontrados:
            st.markdown('<p class="fv-nota">Prueba con otra parte del nombre, sin tildes da igual.</p>', unsafe_allow_html=True)


def _siguiendo() -> None:
    with st.container(key="fv_panel"):
        st.markdown(f'<div class="fv-panel-cab"><b>Siguiendo</b><span>{favoritos.total()}</span></div>', unsafe_allow_html=True)
        for nombre, tipos in GRUPOS:
            items = sorted((_item_favorito(t, i) for t in tipos for i in favoritos.lista(t)), key=lambda x: _norm(x["n"]))
            st.markdown(f'<div class="fv-grupo"><span>{nombre}</span><i>{len(items)}</i></div>', unsafe_allow_html=True)
            if items:
                for it in _con_fotos_tenis(items):
                    _fila(it, "p")
            else:
                st.markdown(f'<p class="fv-nota">{_VACIO_GRUPO[nombre]}</p>', unsafe_allow_html=True)
        if st.session_state.get(favoritos.CLAVE_ERROR):
            st.markdown('<p class="fv-nota fv-error">No pudimos guardarlos en tu cuenta: duran mientras la app siga abierta.</p>',
                        unsafe_allow_html=True)
        elif not favoritos.en_la_cuenta():
            st.markdown('<p class="fv-nota">Sin sesión, tus favoritos duran mientras la app siga abierta. '
                        'Inicia sesión para guardarlos en tu cuenta.</p>', unsafe_allow_html=True)


@st.fragment
def _contenido() -> None:
    aviso = st.session_state.pop("fv_aviso", None)
    if aviso:
        st.toast(aviso[0], icon=aviso[1])
    if st.session_state.get("fv_dep") not in DEPORTES:
        global_ = st.session_state.get("sl_deporte")
        st.session_state["fv_dep"] = global_ if global_ in DEPORTES else "Fútbol"
    dep = st.segmented_control("Deporte", DEPORTES, key="fv_dep", label_visibility="collapsed") or "Fútbol"
    izq, der = st.columns([1.55, 1], gap="large")
    with izq:
        _resultados(dep)
    with der:
        _siguiendo()


def render() -> None:
    st.markdown('<div class="fv-cab"><h1>Favoritos</h1><p>Busca un equipo o un jugador y márcalo con la estrella. '
                'Lo que sigues queda guardado y ordenado por deporte.</p></div>', unsafe_allow_html=True)
    _contenido()
