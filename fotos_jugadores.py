"""Fotos de jugadores de fútbol y tenis desde Wikipedia (ESPN casi no publica caras de esos deportes).

Cómo se busca, de lo más barato a lo más caro, siempre en lotes:
  1. El nombre tal cual como título de página («Erling Haaland»).
  2. El título con el desambiguador de Wikipedia («David Raya (footballer)»).
  3. Una búsqueda por nombre + deporte, de a pocos jugadores en paralelo.
Solo se acepta una página si su descripción corta dice que es futbolista / tenista y el título contiene el apellido:
así no se cuela la foto de un homónimo. Los resultados (también los «sin foto») se guardan en disco 14 días.

Derechos: solo se usan fotos con licencia libre de Wikimedia Commons. Las que Wikipedia en inglés guarda como «uso
legítimo» (archivos locales, no libres) se descartan, y de cada foto se guarda su autor y su licencia: creditos() los
entrega para la página «Privacidad y créditos» (las licencias CC piden nombrar al autor y la licencia).
"""
from __future__ import annotations

import html
import json
import os
import re
import threading
import time
import unicodedata
from concurrent.futures import ThreadPoolExecutor

import requests

_API = "https://en.wikipedia.org/w/api.php"
_HDRS = {"User-Agent": "ScoreLine/1.0 (https://scoreline-ai.web.app) python-requests"}
_RUTA = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".cache_box", "fotos_wiki.json")
_TTL_OK = 14 * 86400
_TTL_SIN = 3 * 86400          # un «sin foto» se reintenta antes (la página puede crearse o recibir foto)
_MAX_BUSQUEDAS = 30           # por llamada: el resto queda para la próxima vez (la página no se bloquea)
_VERSION = 2                  # 2 = solo fotos libres con su crédito (las guardadas antes se vuelven a revisar)
_LOCK = threading.Lock()
_MEM: dict[str, dict] = {}
_CARGADO = {"ok": False}

_CLAVES = {
    "futbol": ("footballer", "soccer", "football", "goalkeeper", "defender", "midfielder", "forward", "striker", "winger"),
    "tenis": ("tennis",),
    "nba": ("basketball",),
}
_DESAMBIG = {"futbol": "footballer", "tenis": "tennis", "nba": "basketball player"}


def _sin_tildes(txt: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", str(txt or "")) if not unicodedata.combining(c))


def _norm(txt: str) -> str:
    return re.sub(r"[^a-z0-9 ]", "", _sin_tildes(txt).lower().replace("-", " ")).strip()


def partes_nombre(nombre: str, deporte: str) -> tuple[str, str]:
    """(nombre para buscar, apellido para validar). Tenis viene como «Sinner J.» o «De Minaur A.»."""
    n = re.sub(r"\s+", " ", str(nombre or "").strip())
    if deporte == "tenis":
        m = re.match(r"^(.+?)\s+((?:[A-Z]\.-?)+)$", n)
        if m:
            apellido = m.group(1)
            return f"{apellido} {m.group(2).replace('.', '').replace('-', '')}", apellido
    partes = n.split(" ")
    return n, (partes[-1] if partes else n)


def _es_valida(pagina: dict, apellido: str, deporte: str, consulta: str = "") -> bool:
    """¿Es la página del jugador? Debe tener foto, ser de su deporte y llevar su apellido en el título.
    En tenis («Paul T.»), además: el título termina en el apellido y el nombre de pila empieza con la inicial."""
    desc = str(pagina.get("description") or "").lower()
    if not (pagina.get("thumbnail") or {}).get("source") or not any(k in desc for k in _CLAVES[deporte]):
        return False
    titulo = _norm(re.sub(r"\(.*?\)", "", str(pagina.get("title") or "")))
    ap = _norm(apellido)
    if deporte == "tenis":
        if not ap or not (titulo == ap or titulo.endswith(" " + ap)):
            return False
        cn = _norm(consulta)   # «Sinner J» → inicial tras el apellido; «Alexander Zverev» → primera letra
        ini = cn[len(ap):].strip()[:1] if cn.startswith(ap) else cn[:1]
        pila = titulo[: len(titulo) - len(ap)].split()
        return not ini or (bool(pila) and pila[0].startswith(ini))
    ultimo = ap.split(" ")[-1] if ap else ""
    return not ultimo or ultimo in titulo.split(" ")


def _consulta(params: dict) -> dict:
    base = {"action": "query", "format": "json", "formatversion": 2, "redirects": 1,
            "prop": "pageimages|description", "piprop": "thumbnail|name", "pithumbsize": 240}
    try:
        r = requests.get(_API, params={**base, **params}, headers=_HDRS, timeout=8)
        return r.json().get("query") or {}
    except Exception:  # noqa: BLE001
        return {}


def _foto(p: dict) -> tuple[str, str]:
    """(url de la miniatura, nombre del archivo) de una página válida."""
    return p["thumbnail"]["source"], str(p.get("pageimage") or "")


def _texto(valor) -> str:
    """Campo de los metadatos de Wikimedia (viene con HTML: «<a href=…>Autor</a>») como texto plano."""
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", str(valor or "")))).strip()


def credito_de(info: dict) -> dict | None:
    """Crédito de un archivo según la API de imágenes: solo si está en Commons (repositorio compartido) y es libre."""
    ii = (info.get("imageinfo") or [{}])[0]
    meta = ii.get("extmetadata") or {}
    if info.get("imagerepository") != "shared" or _texto((meta.get("NonFree") or {}).get("value")).lower() == "true":
        return None
    licencia = _texto((meta.get("LicenseShortName") or {}).get("value"))
    if not licencia:
        return None
    return {"autor": _texto((meta.get("Artist") or {}).get("value"))[:120] or "Autor no indicado",
            "licencia": licencia, "url_licencia": _texto((meta.get("LicenseUrl") or {}).get("value")),
            "archivo": str(info.get("title") or "").removeprefix("File:"),
            "pagina": str(ii.get("descriptionurl") or "")}


def _licencias(archivos: list[str]) -> dict[str, dict]:
    """{archivo: crédito} de los archivos con licencia libre de Commons (lotes de 50)."""
    out: dict[str, dict] = {}
    nombres = [a for a in dict.fromkeys(archivos) if a]
    for i in range(0, len(nombres), 50):
        lote = nombres[i:i + 50]
        try:
            r = requests.get(_API, params={"action": "query", "format": "json", "formatversion": 2,
                                           "titles": "|".join(f"File:{a}" for a in lote), "prop": "imageinfo",
                                           "iiprop": "extmetadata|url",
                                           "iiextmetadatafilter": "LicenseShortName|Artist|NonFree|LicenseUrl"},
                             headers=_HDRS, timeout=8)
            q = r.json().get("query") or {}
        except Exception:  # noqa: BLE001
            continue
        normal = {x["to"]: x["from"] for x in (q.get("normalized") or [])}
        for info in q.get("pages") or []:
            cred = credito_de(info)
            titulo = str(info.get("title") or "")
            pedido = normal.get(titulo, titulo).removeprefix("File:")
            if cred:
                out[pedido] = cred
    return out


def _por_titulos(titulos: dict[str, str], deporte: str, apellidos: dict[str, str],
                 consultas: dict[str, str]) -> dict[str, tuple[str, str]]:
    """{clave: título} → {clave: (url, archivo)} para los que resultan válidos (lotes de 50, el máximo de la API)."""
    out = {}
    items = list(titulos.items())
    for i in range(0, len(items), 50):
        lote = items[i:i + 50]
        q = _consulta({"titles": "|".join(t for _, t in lote)})
        # el título pedido puede llegar normalizado y/o redirigido: se sigue la cadena hasta la página final
        mapa = {x["from"]: x["to"] for x in (q.get("normalized") or [])}
        redir = {x["from"]: x["to"] for x in (q.get("redirects") or [])}
        paginas = {p.get("title"): p for p in (q.get("pages") or [])}
        for clave, t in lote:
            final = redir.get(mapa.get(t, t), mapa.get(t, t))
            p = paginas.get(final)
            if p and _es_valida(p, apellidos[clave], deporte, consultas[clave]):
                out[clave] = _foto(p)
    return out


def _por_busqueda(clave: str, consulta: str, apellido: str, deporte: str) -> tuple[str, str] | None:
    if deporte == "tenis":   # nombres «Apellido I.»: se busca el apellido en el título para no caer en torneos
        texto = f'intitle:"{_sin_tildes(apellido)}" tennis player'
    else:
        texto = f"{consulta} {_DESAMBIG[deporte]}"
    q = _consulta({"generator": "search", "gsrsearch": texto, "gsrlimit": 6})
    paginas = sorted(q.get("pages") or [], key=lambda p: p.get("index", 99))
    for p in paginas:
        if _es_valida(p, apellido, deporte, consulta):
            return _foto(p)
    return None


def _cargar_disco() -> None:
    if _CARGADO["ok"]:
        return
    _CARGADO["ok"] = True
    try:
        with open(_RUTA, encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            _MEM.update(data)
    except (OSError, ValueError):
        pass


def _guardar_disco() -> None:
    try:
        os.makedirs(os.path.dirname(_RUTA), exist_ok=True)
        with open(_RUTA + ".tmp", "w", encoding="utf-8") as f:
            json.dump(_MEM, f, ensure_ascii=False)
        os.replace(_RUTA + ".tmp", _RUTA)
    except OSError:
        pass


def fotos(nombres: list[str], deporte: str) -> dict[str, str]:
    """{nombre: url} de los que tienen foto. deporte: "futbol", "tenis" o "nba". Nunca lanza excepciones."""
    if deporte not in _CLAVES:
        return {}
    ahora = time.time()
    with _LOCK:
        _cargar_disco()
        pendientes = []
        for n in dict.fromkeys(x for x in nombres if x):
            c = _MEM.get(f"{deporte}|{n}")
            if (not c or c.get("v") != _VERSION
                    or ahora - c.get("ts", 0) > (_TTL_OK if c.get("url") else _TTL_SIN)):
                pendientes.append(n)
    if pendientes:
        info = {n: partes_nombre(n, deporte) for n in pendientes}
        apellidos = {n: info[n][1] for n in pendientes}
        consultas = {n: info[n][0] for n in pendientes}
        hallados = _por_titulos(consultas, deporte, apellidos, consultas)
        faltan = [n for n in pendientes if n not in hallados]
        if faltan:
            hallados.update(_por_titulos({n: f"{info[n][0]} ({_DESAMBIG[deporte]})" for n in faltan}, deporte, apellidos,
                                         consultas))
        faltan = [n for n in pendientes if n not in hallados]
        a_buscar, para_despues = faltan[:_MAX_BUSQUEDAS], set(faltan[_MAX_BUSQUEDAS:])
        if a_buscar:
            with ThreadPoolExecutor(max_workers=6) as pool:
                urls = list(pool.map(lambda n: _por_busqueda(n, info[n][0], apellidos[n], deporte), a_buscar))
            hallados.update({n: u for n, u in zip(a_buscar, urls) if u})
        creditos_ = _licencias([arch for _url, arch in hallados.values()])   # solo las libres de Commons
        revisados = [n for n in pendientes if n not in para_despues]   # los no buscados no se marcan «sin foto»
        with _LOCK:
            for n in revisados:
                url, arch = hallados.get(n, ("", ""))
                cred = creditos_.get(arch) if url else None
                _MEM[f"{deporte}|{n}"] = {"url": url if cred else "", "ts": ahora, "v": _VERSION, "credito": cred}
            _guardar_disco()
    with _LOCK:
        return {n: _MEM[f"{deporte}|{n}"]["url"] for n in nombres
                if n and _MEM.get(f"{deporte}|{n}", {}).get("url") and _MEM[f"{deporte}|{n}"].get("credito")}


def credito(nombre: str, deporte: str) -> dict | None:
    """Autor y licencia de la foto de un jugador (la que devolvió fotos()), o None."""
    with _LOCK:
        c = _MEM.get(f"{deporte}|{nombre}") or {}
    return c.get("credito") if c.get("url") else None


def creditos() -> list[dict]:
    """Las fotos de Wikimedia Commons que usa la app, con su autor y licencia: [{nombre, deporte, autor, licencia,
    url_licencia, archivo, pagina}], ordenadas por nombre (para la página «Privacidad y créditos»)."""
    with _LOCK:
        _cargar_disco()
        out = [dict(c["credito"], nombre=k.split("|", 1)[1], deporte=k.split("|", 1)[0])
               for k, c in _MEM.items() if c.get("url") and c.get("credito") and c.get("v") == _VERSION]
    return sorted(out, key=lambda x: x["nombre"])
