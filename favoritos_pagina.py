"""Página «Favoritos»: eliges el deporte, buscas y marcas con la estrella. Al lado, lo que sigues, ordenado por deporte.

  · Todos (la primera pestaña): un solo buscador para fútbol, NBA y tenis; los resultados salen agrupados por deporte.
  · Fútbol: equipos de las ligas del analizador (escudos de ESPN) y, al escribir, cualquier equipo o jugador de ESPN.
  · NBA: los 30 equipos y los jugadores de la vista Jugadores, más los que encuentre la búsqueda de ESPN.
  · Tenis: tenistas activos del top 150 de ATP y WTA, más los que encuentre la búsqueda de ESPN (fotos de
    fotos_jugadores).

La búsqueda junta el catálogo propio (por palabras, en cualquier orden, sin tildes y tolerando erratas) con la búsqueda
de ESPN (site.web.api.espn.com/apis/search/v2), filtrada por deporte.

Todo va dentro de un fragmento: escribir (con sugerencias al vuelo), cambiar de deporte o tocar una estrella no recarga
el resto de la app. Los favoritos se guardan con favoritos.py (en la cuenta o, sin sesión, en la sesión).
Estilos en tema.py (bloque «Favoritos»).
"""
from __future__ import annotations

import difflib
import hashlib
import re
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from html import escape as _esc

import streamlit as st

import favoritos
import favoritos_datos as fd

TODOS = "Todos"
DEPORTES = ["Fútbol", "NBA", "Tenis"]
PESTANAS = [TODOS, *DEPORTES]   # «Todos» a la izquierda: busca en los tres deportes a la vez
POR_DEPORTE = 5                 # en «Todos»: cuántos resultados o sugerencias de cada deporte
GRUPOS = [("Fútbol", ("futbol", "futbol_jug")), ("NBA", ("equipos", "jugadores")), ("Tenis", ("tenis",))]
MAX_RESULTADOS = 10
VERSION_CATALOGO = 3   # súbela si cambia cómo se arma un catálogo: así la caché no devuelve el formato viejo
_PLACEHOLDER = {TODOS: "Busca un equipo, jugador o tenista de fútbol, NBA o tenis",
                "Fútbol": "Busca un equipo o jugador de fútbol", "NBA": "Busca un equipo o jugador de la NBA",
                "Tenis": "Busca un tenista de la ATP o la WTA"}
_VACIO_GRUPO = {"Fútbol": "Aún no sigues equipos ni jugadores de fútbol.", "NBA": "Aún no sigues equipos ni jugadores de la NBA.",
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


# ---------------------------------------------------------------- búsqueda en ESPN (todo lo que no está en el catálogo)
_ESPN_BUSCA = "https://site.web.api.espn.com/apis/search/v2"
_DEPORTE_ESPN = {"Fútbol": "soccer", "NBA": "basketball", "Tenis": "tennis"}
MIN_LETRAS_ESPN = 3


@st.cache_data(ttl=6 * 3600, show_spinner=False)
def _espn_buscar(q: str) -> list[dict]:
    """Jugadores y equipos (de todos los deportes) que ESPN encuentra para «q». Lanza si falla (no se guarda en caché)."""
    from common import get_json
    js = get_json(_ESPN_BUSCA, params={"query": q, "limit": 40}, timeout=5, retries=0)
    return [c for r in js.get("results") or [] if r.get("type") in ("player", "team") for c in r.get("contents") or []]


def desde_espn(dep: str, contenidos: list[dict]) -> list[dict]:
    """Resultados de la búsqueda de ESPN convertidos a filas del deporte elegido (con los ids que usa el resto de la app)."""
    out = []
    for c in contenidos:
        if c.get("sport") != _DEPORTE_ESPN[dep]:
            continue
        m = re.search(r"~([at]):(\d+)$", str(c.get("uid") or ""))
        nombre = str(c.get("displayName") or "").strip()
        if not m or not nombre:
            continue
        clase, num = m.groups()
        liga = str(c.get("defaultLeagueSlug") or "")
        img = str((c.get("image") or {}).get("default") or "")
        sub, desc = str(c.get("subtitle") or "").strip(), str(c.get("description") or "").strip()
        if dep == "NBA":
            if liga != "nba":
                continue
            if clase == "t":
                it = {"tipo": "equipos", "id": num, "n": nombre, "s": "Equipo NBA", "img": img}
            else:
                it = {"tipo": "jugadores", "id": num, "n": nombre, "s": f"Jugador · {sub}" if sub else "Jugador",
                      "img": img or fd.foto(num)}
        elif dep == "Fútbol":
            if clase == "t":
                it = {"tipo": "futbol", "id": f"{liga}:{num}", "n": nombre, "s": sub or desc, "img": img}
            else:
                it = {"tipo": "futbol_jug", "id": num, "n": nombre, "s": f"Jugador · {sub or desc}" if sub or desc else "Jugador",
                      "img": ""}
        else:
            if clase != "a" or liga not in ("atp", "wta"):
                continue
            it = {"tipo": "tenis", "id": f"{liga.upper()}:{nombre}", "n": nombre, "s": liga.upper(), "img": img}
        it["busca"] = _norm(f'{nombre} {it["s"]}')
        out.append(it)
    return out


def _claves_tenis(nombre: str) -> set[tuple[str, str]]:
    """«Sinner J.» → {("sinner", "j")}; «Jannik Sinner» → {("sinner", "j")}: así se cruza ESPN con el catálogo."""
    m = re.fullmatch(r"(.+?)\s+([A-Za-z])\.?", str(nombre).strip())
    if m:
        return {(_norm(m.group(1)), m.group(2).lower())}
    t = _norm(nombre).split()
    return {(" ".join(t[i:]), t[0][0]) for i in range(1, len(t))}


def combinar(dep: str, locales: list[dict], remotos: list[dict], catalogo: list[dict], n: int = MAX_RESULTADOS) -> list[dict]:
    """Primero lo del catálogo; después lo que suma ESPN, sin repetir (si ESPN trae algo que ya está en el catálogo con
    otro id, se usa la versión del catálogo para que la estrella coincida)."""
    por_clave: dict = {}
    if dep == "Tenis":
        for it in catalogo:
            for k in _claves_tenis(it["n"]):
                por_clave.setdefault((it["id"].split(":")[0], k), it)
    elif dep == "Fútbol":
        por_clave = {it["id"].split(":")[-1]: it for it in catalogo if it["tipo"] == "futbol"}
    out, vistos = [], set()
    for it in [*locales, *remotos]:
        if it in remotos and dep == "Tenis":
            tour = it["id"].split(":")[0]
            it = next((por_clave[(tour, k)] for k in _claves_tenis(it["n"]) if (tour, k) in por_clave), it)
        elif it in remotos and dep == "Fútbol" and it["tipo"] == "futbol":
            it = por_clave.get(it["id"].split(":")[-1], it)
        if (it["tipo"], it["id"]) not in vistos:
            vistos.add((it["tipo"], it["id"]))
            out.append(it)
    return out[:n]


# ---------------------------------------------------------------- búsqueda y sugerencias (puras: se prueban)
def _palabras_coinciden(tokens: list[str], palabras: list[str]) -> bool:
    """Cada palabra escrita empieza alguna palabra del nombre (en cualquier orden). Una inicial del nombre («Sinner J.»)
    vale para un nombre de pila escrito entero, pero solo si otra palabra coincide de verdad."""
    de_verdad = False
    for t in tokens:
        if any(w.startswith(t) for w in palabras):
            de_verdad = True
        elif not any(len(w) == 1 and t.startswith(w) for w in palabras):
            return False
    return de_verdad


def _parecido(q: str, b: str) -> float:
    """Qué tanto se parece lo escrito al nombre o a alguna de sus palabras (para perdonar erratas)."""
    palabras = b.split()
    cand = [b, *palabras]
    if len(q.split()) > 1:
        cand += [" ".join(p) for p in zip(palabras, palabras[1:])]
    return max(difflib.SequenceMatcher(None, q, c).ratio() for c in cand)


def buscar(items: list[dict], q: str, n: int = MAX_RESULTADOS) -> list[dict]:
    """Coincidencias sin tildes, mayúsculas ni signos. Orden: el nombre o una palabra empieza por lo escrito; todas las
    palabras escritas empiezan palabras del nombre (en cualquier orden); lo escrito aparece dentro; y, si nada de eso
    coincide, los nombres parecidos (erratas como «lebrom» o «barcelna»)."""
    q = _norm(q)
    if not q:
        return []
    tokens = q.split()
    al_inicio, por_palabras, dentro = [], [], []
    for it in items:
        b = it["busca"]
        palabras = b.split()
        if b.startswith(q) or any(w.startswith(q) for w in palabras):
            al_inicio.append(it)
        elif _palabras_coinciden(tokens, palabras):
            por_palabras.append(it)
        elif q in b or q.replace(" ", "") in b.replace(" ", ""):
            dentro.append(it)
    hallados = al_inicio + por_palabras + dentro
    if not hallados and len(q) >= 4:
        ya = {id(x) for x in hallados}
        parecidos = sorted(((r, i, it) for i, it in enumerate(items) if id(it) not in ya
                            for r in [_parecido(q, it["busca"])] if r >= 0.78), key=lambda x: (-x[0], x[1]))
        hallados += [it for _, _, it in parecidos]
    return hallados[:n]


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


_FOTOS_WIKI = {"tenis": "tenis", "futbol_jug": "futbol"}


def _con_fotos(items: list[dict]) -> list[dict]:
    """Tenistas y futbolistas sin foto de ESPN: la buscan en Wikipedia (fotos_jugadores, con caché en disco)."""
    fotos: dict[str, dict] = {}
    for tipo, deporte in _FOTOS_WIKI.items():
        faltan = [it["n"] for it in items if it["tipo"] == tipo and not it.get("img")]
        if faltan:
            try:
                import fotos_jugadores
                fotos[tipo] = fotos_jugadores.fotos(faltan, deporte)
            except Exception:  # noqa: BLE001
                fotos[tipo] = {}
    if not fotos:
        return items
    return [{**it, "img": it.get("img") or fotos.get(it["tipo"], {}).get(it["n"], "")} for it in items]


# ---------------------------------------------------------------- dibujo
def _iniciales(nombre: str) -> str:
    partes = [p for p in str(nombre).replace(".", " ").split() if p]
    return "".join(p[0] for p in partes[:2]).upper() or "?"


def _fila_html(it: dict) -> str:
    redondo = " es-persona" if it["tipo"] in ("jugadores", "futbol_jug", "tenis") else ""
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


def _buscar_en(dep: str, items: list[dict], q: str, n: int = MAX_RESULTADOS) -> list[dict]:
    """Lo del catálogo del deporte y, desde MIN_LETRAS_ESPN letras, lo que suma la búsqueda de ESPN."""
    encontrados = buscar(items, q, n)
    if len(_norm(q)) >= MIN_LETRAS_ESPN:
        try:
            remotos = desde_espn(dep, _espn_buscar(_norm(q)))
        except Exception:  # noqa: BLE001
            remotos = []
        encontrados = combinar(dep, encontrados, remotos, items, n)
    return encontrados


_NOTA_SIN_LISTA = '<p class="fv-nota">No pudimos cargar la lista ahora mismo. Inténtalo de nuevo en un momento.</p>'


def _resultados_todos(q: str) -> None:
    """«Todos»: busca (o sugiere) en fútbol, NBA y tenis a la vez y muestra cada deporte con su rótulo."""
    catalogos = {}
    with st.spinner("Cargando…"):
        for dep in DEPORTES:   # si un deporte falla, los otros se muestran igual
            try:
                catalogos[dep] = _catalogo(dep)
            except Exception:  # noqa: BLE001
                pass
    if not catalogos:
        st.markdown(_NOTA_SIN_LISTA, unsafe_allow_html=True)
        return
    hoy = [] if q.strip() else _nombres_hoy()
    grupos = [(dep, lista) for dep, items in catalogos.items()
              for lista in [_buscar_en(dep, items, q, POR_DEPORTE) if q.strip() else sugerencias(dep, items, hoy, POR_DEPORTE)]
              if lista]
    if q.strip():
        titulo = f"Resultados para «{_esc(q.strip())}»" if grupos else f"Sin resultados para «{_esc(q.strip())}»"
    else:
        titulo = "Sugerencias de fútbol, NBA y tenis"
    st.markdown(f'<div class="fv-rotulo">{titulo}</div>', unsafe_allow_html=True)
    for dep, lista in grupos:
        st.markdown(f'<div class="fv-grupo"><span>{dep}</span><i>{len(lista)}</i></div>', unsafe_allow_html=True)
        for it in _con_fotos(lista):
            _fila(it, "r")
    if q.strip() and not grupos:
        st.markdown('<p class="fv-nota">Prueba con otra parte del nombre, sin tildes da igual.</p>', unsafe_allow_html=True)


def _resultados(dep: str) -> None:
    q = st.text_input("Buscar", key="fv_q", placeholder=_PLACEHOLDER[dep], label_visibility="collapsed",
                      icon=":material/search:", live=True)
    with st.container(key="fv_resultados"):
        if dep == TODOS:
            _resultados_todos(q)
            return
        try:
            with st.spinner("Cargando…"):
                items = _catalogo(dep)
        except Exception:  # noqa: BLE001
            st.markdown(_NOTA_SIN_LISTA, unsafe_allow_html=True)
            return
        if q.strip():
            encontrados = _buscar_en(dep, items, q)
            titulo = f"Resultados para «{_esc(q.strip())}»" if encontrados else f"Sin resultados para «{_esc(q.strip())}»"
        else:
            encontrados = sugerencias(dep, items, _nombres_hoy())
            titulo = "Sugerencias"
        st.markdown(f'<div class="fv-rotulo">{titulo}</div>', unsafe_allow_html=True)
        for it in _con_fotos(encontrados):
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
                for it in _con_fotos(items):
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
    if st.session_state.get("fv_dep") not in PESTANAS:
        st.session_state["fv_dep"] = TODOS   # se abre en «Todos»; el Calendario puede pedir un deporte (app.py)
    dep = st.segmented_control("Deporte", PESTANAS, key="fv_dep", label_visibility="collapsed") or TODOS
    izq, der = st.columns([1.55, 1], gap="large")
    with izq:
        _resultados(dep)
    with der:
        _siguiendo()


def render() -> None:
    import tema
    st.markdown(tema.cabecera_html("Favoritos", "Busca un equipo o un jugador y márcalo con la estrella. Lo que sigues "
                                                "queda guardado y ordenado por deporte."), unsafe_allow_html=True)
    _contenido()
