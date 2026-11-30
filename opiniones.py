"""Opiniones de los usuarios registrados: estrellas de 1 a 5 y un comentario sobre ScoreLine.

Reglas:
  · Solo opinan los usuarios con sesión iniciada. Cada cuenta tiene UNA opinión: si vuelve a publicar, la edita.
  · El autor puede editarla o borrarla. Un administrador (rol «admin» en auth.py) puede borrar cualquiera.
  · El texto se guarda tal cual (limpio de espacios de más) y se escapa al dibujarlo: nunca se inserta como HTML.

Dónde se guardan (igual que los usuarios en auth.py):
  · Firestore, colección «opiniones», si está configurado (en el despliegue).
  · Si no, en opiniones.json junto a este archivo (en local; no se versiona).
Cada documento: {id, email, nombre, estrellas, texto, creado, editado}. El id sale del correo (sha1), así una cuenta no
puede tener dos opiniones aunque publique dos veces a la vez.

La página está en opiniones_pagina.py; aquí solo los datos y la lógica (se prueban en test_opiniones.py).
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import threading
from datetime import datetime, timezone

import streamlit as st

COLECCION = "opiniones"
ARCHIVO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "opiniones.json")
MIN_LETRAS, MAX_LETRAS = 10, 600
_LOCK = threading.Lock()
_MEMORIA_TESTS: dict | None = None   # los tests ponen aquí un dict y nada toca el disco ni Firestore


# ---------------------------------------------------------------- lógica pura
def id_de(email: str) -> str:
    return hashlib.sha1(str(email or "").strip().lower().encode()).hexdigest()[:20]


def limpiar_texto(texto: str) -> str:
    """Sin espacios de más ni más de una línea en blanco seguida."""
    lineas = [re.sub(r"[ \t]+", " ", x).strip() for x in str(texto or "").replace("\r", "").split("\n")]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lineas)).strip()


def validar(estrellas, texto: str) -> str | None:
    """Mensaje de error para mostrar, o None si se puede publicar."""
    try:
        e = int(estrellas)
    except (TypeError, ValueError):
        e = 0
    if not 1 <= e <= 5:
        return "Elige de 1 a 5 estrellas."
    largo = len(limpiar_texto(texto))
    if largo < MIN_LETRAS:
        return f"Escribe al menos {MIN_LETRAS} caracteres para que tu opinión le sirva a otros."
    if largo > MAX_LETRAS:
        return f"Tu opinión puede tener hasta {MAX_LETRAS} caracteres."
    return None


def resumen(lista: list[dict]) -> dict:
    """{"total", "promedio" (1 decimal, 0 si no hay), "por_estrella": {5: n, …, 1: n}}."""
    por = {k: 0 for k in (5, 4, 3, 2, 1)}
    for o in lista:
        e = int(o.get("estrellas") or 0)
        if e in por:
            por[e] += 1
    total = sum(por.values())
    promedio = round(sum(k * n for k, n in por.items()) / total, 1) if total else 0.0
    return {"total": total, "promedio": promedio, "por_estrella": por}


ORDENES = {"recientes": "Más recientes", "mejores": "Mejor valoradas", "peores": "Peor valoradas"}


def ordenar(lista: list[dict], orden: str = "recientes", estrellas: int | None = None) -> list[dict]:
    """Filtra por estrellas (si se pide) y ordena. Las fechas ISO en UTC se ordenan bien como texto."""
    sel = [o for o in lista if estrellas is None or int(o.get("estrellas") or 0) == estrellas]
    fecha = lambda o: o.get("editado") or o.get("creado") or ""  # noqa: E731
    sel.sort(key=fecha, reverse=True)
    if orden == "mejores":
        sel.sort(key=lambda o: -int(o.get("estrellas") or 0))      # estable: dentro de cada nota, las más recientes
    elif orden == "peores":
        sel.sort(key=lambda o: int(o.get("estrellas") or 0))
    return sel


def puede_borrar(opinion: dict, email: str | None, es_admin: bool) -> bool:
    return bool(es_admin or (email and str(opinion.get("email", "")).lower() == str(email).strip().lower()))


def hace(iso: str, ahora: datetime | None = None) -> str:
    """«hace 5 min», «hace 3 días», «12 mar 2026»… (para la tarjeta)."""
    try:
        t = datetime.fromisoformat(str(iso))
    except ValueError:
        return ""
    if t.tzinfo is None:
        t = t.replace(tzinfo=timezone.utc)
    ahora = ahora or datetime.now(timezone.utc)
    s = max(0, int((ahora - t).total_seconds()))
    if s < 60:
        return "hace un momento"
    if s < 3600:
        return f"hace {s // 60} min"
    if s < 86400:
        h = s // 3600
        return f"hace {h} hora{'s' if h != 1 else ''}"
    d = s // 86400
    if d < 30:
        return "ayer" if d == 1 else f"hace {d} días"
    meses = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
    return f"{t.day} {meses[t.month - 1]} {t.year}"


# ---------------------------------------------------------------- almacenamiento
def _db():
    try:
        import planes
        return planes._obtener_firestore()
    except Exception:  # noqa: BLE001
        return None


def _leer_local() -> dict:
    if _MEMORIA_TESTS is not None:
        return _MEMORIA_TESTS
    try:
        with open(ARCHIVO, encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _escribir_local(data: dict) -> bool:
    if _MEMORIA_TESTS is not None:
        return True
    try:
        tmp = ARCHIVO + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(tmp, ARCHIVO)
        return True
    except OSError:
        return False


def _todas() -> list[dict]:
    db = None if _MEMORIA_TESTS is not None else _db()
    if db is not None:
        try:
            return [{**(s.to_dict() or {}), "id": s.id} for s in db.collection(COLECCION).stream()]
        except Exception:  # noqa: BLE001
            pass
    return [{**v, "id": k} for k, v in _leer_local().items() if isinstance(v, dict)]


@st.cache_data(ttl=60, show_spinner=False)
def _todas_cache() -> list[dict]:
    return _todas()


def listar(fresco: bool = False) -> list[dict]:
    """Todas las opiniones (con caché de 60 s; publicar o borrar la vacía al momento). `fresco` lee sin caché."""
    return list(_todas()) if fresco or _MEMORIA_TESTS is not None else list(_todas_cache())


def de_usuario(email: str | None, fresco: bool = False) -> dict | None:
    if not email:
        return None
    oid = id_de(email)
    return next((o for o in listar(fresco) if o.get("id") == oid), None)


def _poner(oid: str, doc: dict | None) -> bool:
    db = None if _MEMORIA_TESTS is not None else _db()
    if db is not None:
        try:
            ref = db.collection(COLECCION).document(oid)
            ref.delete() if doc is None else ref.set(doc)
            return True
        except Exception:  # noqa: BLE001
            return False
    with _LOCK:
        data = _leer_local()
        if doc is None:
            data.pop(oid, None)
        else:
            data[oid] = doc
        return _escribir_local(data)


def _refrescar():
    try:
        _todas_cache.clear()
    except Exception:  # noqa: BLE001
        pass


def publicar(email: str, nombre: str, estrellas, texto: str) -> tuple[bool, str]:
    """Crea o edita la opinión de esa cuenta. Devuelve (ok, mensaje para mostrar)."""
    if not email:
        return False, "Inicia sesión para dejar tu opinión."
    error = validar(estrellas, texto)
    if error:
        return False, error
    oid = id_de(email)
    previa = de_usuario(email, fresco=True)
    ahora = datetime.now(timezone.utc).isoformat(timespec="seconds")
    doc = {"email": str(email).strip().lower(), "nombre": " ".join(str(nombre or "Usuario").split())[:60],
           "estrellas": int(estrellas), "texto": limpiar_texto(texto),
           "creado": (previa or {}).get("creado") or ahora, "editado": ahora if previa else None}
    ok = _poner(oid, doc)
    _refrescar()
    if not ok:
        return False, "No pudimos guardar tu opinión. Inténtalo de nuevo en un momento."
    return True, "Actualizamos tu opinión. ¡Gracias!" if previa else "¡Gracias por tu opinión!"


def eliminar(oid: str, email: str | None, es_admin: bool) -> tuple[bool, str]:
    """Borra una opinión si quien lo pide es su autor o un administrador."""
    op = next((o for o in listar(fresco=True) if o.get("id") == oid), None)
    if op is None:
        _refrescar()
        return True, "Esa opinión ya no existe."
    if not puede_borrar(op, email, es_admin):
        return False, "Solo el autor o un administrador puede eliminar esta opinión."
    ok = _poner(oid, None)
    _refrescar()
    return (True, "Opinión eliminada.") if ok else (False, "No pudimos eliminarla. Inténtalo de nuevo.")
