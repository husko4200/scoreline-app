"""Datos que ScoreLine AI añade a cada pregunta.

Detecta en el texto equipos y jugadores NBA, lee qué mercado y qué línea se preguntan («¿cuántas veces los Lakers
pasaron 115 puntos?») y resume su forma reciente con los mismos datos del Analizador. Todo es puro (sin Streamlit):
chatbot_ai.py descarga las series y aquí solo se interpreta y se calcula.
"""
from __future__ import annotations

import re
import statistics
import unicodedata

# Mercados de equipo: clave de la serie de ficha_equipos -> nombre visible
MERCADOS_EQUIPO = {
    "pf": "puntos del equipo", "pc": "puntos recibidos", "total": "puntos totales del partido",
    "tri": "triples", "reb": "rebotes", "ast": "asistencias",
}
# Mercados de jugador: columna del registro de partidos -> nombre visible
MERCADOS_JUGADOR = {
    "PTS": "puntos", "REB": "rebotes", "AST": "asistencias", "3PM": "triples", "P+R+A": "puntos + rebotes + asistencias",
}
_APODOS_EXTRA = {"sixers": "PHI", "cavs": "CLE", "mavs": "DAL", "wolves": "MIN", "blazers": "POR", "dubs": "GS"}
_SUFIJOS = {"jr", "jr.", "sr", "sr.", "ii", "iii", "iv"}


def normalizar(texto: str) -> str:
    """Minúsculas y sin tildes: «Dončić» → «doncic»."""
    t = unicodedata.normalize("NFKD", str(texto or ""))
    return "".join(c for c in t if not unicodedata.combining(c)).lower()


def _contiene(texto_norm: str, frase: str) -> bool:
    return bool(frase) and re.search(rf"(?<![a-z0-9]){re.escape(frase)}(?![a-z0-9])", texto_norm) is not None


# --------------------------------------------------------------------------- detección
def indice_equipos(equipos: list[dict]) -> list[tuple[str, dict]]:
    """[(alias normalizado, equipo)]: nombre completo y apodo («lakers», «76ers», «sixers»…)."""
    out = []
    por_abbr = {e.get("abbr", "").upper(): e for e in equipos}
    for e in equipos:
        nombre = normalizar(e.get("nombre", ""))
        if not nombre:
            continue
        out.append((nombre, e))
        partes = nombre.split()
        apodo = " ".join(partes[-2:]) if partes[-1] == "blazers" else partes[-1]
        out.append((apodo, e))
    for alias, abbr in _APODOS_EXTRA.items():
        e = por_abbr.get(abbr) or por_abbr.get(abbr + "W")
        if e:
            out.append((alias, e))
    return sorted(out, key=lambda x: -len(x[0]))   # primero los alias más largos


def indice_jugadores(jugadores: list[dict]) -> list[tuple[str, dict]]:
    """[(alias, jugador)]: nombre completo y apellido cuando es único entre todos los jugadores."""
    out, apellidos = [], {}
    for j in jugadores:
        nombre = normalizar(j.get("nombre", ""))
        if not nombre:
            continue
        out.append((nombre, j))
        partes = [p for p in nombre.split() if p not in _SUFIJOS]
        if len(partes) >= 2 and len(partes[-1]) >= 5:
            apellidos.setdefault(partes[-1], []).append(j)
    out.extend((ap, js[0]) for ap, js in apellidos.items() if len(js) == 1)
    return sorted(out, key=lambda x: -len(x[0]))


def detectar(texto: str, idx_equipos, idx_jugadores, equipos=()) -> dict:
    """{"equipos": [hasta 2], "jugador": dict | None} mencionados en el texto.

    Las siglas (LAL, BOS) solo cuentan escritas en mayúsculas, para no confundir «POR» o «MIN» con palabras."""
    t = normalizar(texto)
    vistos, encontrados = set(), []
    for alias, e in idx_equipos:
        if e["id"] not in vistos and _contiene(t, alias):
            vistos.add(e["id"])
            encontrados.append((t.find(alias), e))
    for sigla in re.findall(r"\b[A-Z]{2,4}\b", str(texto or "")):
        e = next((x for x in equipos if x.get("abbr", "").upper() == sigla), None)
        if e and e["id"] not in vistos:
            vistos.add(e["id"])
            encontrados.append((str(texto).find(sigla), e))
    jugador = None
    for alias, j in idx_jugadores:
        if _contiene(t, alias):
            jugador = j
            break
    encontrados.sort(key=lambda x: x[0])
    return {"equipos": [e for _, e in encontrados[:2]], "jugador": jugador}


# --------------------------------------------------------------------------- consulta
def leer_consulta(texto: str, es_jugador: bool) -> dict:
    """Mercado, línea, dirección y ventana que pide la pregunta. La línea es None si no se dio un número."""
    t = normalizar(texto)
    ventana = None
    m = re.search(r"ultim[oa]s?\s+(\d{1,2})", t)
    if m:
        ventana = int(m.group(1))
        t = t[:m.start()] + t[m.end():]
    numeros = [float(x.replace(",", ".")) for x in re.findall(r"(?<![\d.,])(\d{1,3}(?:[.,]5)?)(?![\d.,])", t)]
    linea = next((n for n in numeros if 0 < n < 400), None)
    mas = not any(w in t for w in ("menos de", "menos que", "no paso", "no supero", "por debajo", "under"))

    if es_jugador:
        if ("rebote" in t and "asist" in t and "punto" in t) or "pra" in t.split():
            campo = "P+R+A"
        elif "rebote" in t:
            campo = "REB"
        elif "asist" in t:
            campo = "AST"
        elif "triple" in t:
            campo = "3PM"
        else:
            campo = "PTS"
        nombre = MERCADOS_JUGADOR[campo]
    else:
        if "recib" in t or "permit" in t:
            campo = "pc"
        elif "triple" in t:
            campo = "tri"
        elif "rebote" in t:
            campo = "reb"
        elif "asist" in t:
            campo = "ast"
        elif any(w in t for w in ("total", "entre ambos", "combinad", "del partido")) or (linea or 0) >= 170:
            campo = "total"
        else:
            campo = "pf"
        nombre = MERCADOS_EQUIPO[campo]
    return {"campo": campo, "mercado": nombre, "linea": linea, "mas": mas, "ventana": ventana}


def linea_sugerida(vals: list[float]) -> float:
    """Mediana redondeada a .5: nunca empata con un resultado entero (igual que el Analizador)."""
    base = round(statistics.median(vals) * 2) / 2
    return base if base % 1 else base + 0.5


def calcular(serie: list[dict], campo: str, linea: float | None, mas: bool) -> dict | None:
    """Frecuencia con que la serie superó (o no) la línea. None si no hay datos de ese mercado."""
    juegos = [g for g in serie if g.get(campo) is not None]
    if not juegos:
        return None
    vals = [float(g[campo]) for g in juegos]
    if linea is None:
        linea = linea_sugerida(vals)
    res = [None if v == linea else (v > linea if mas else v < linea) for v in vals]
    validos = [r for r in res if r is not None]
    k = sum(validos)
    loc = [v for g, v in zip(juegos, vals) if g.get("sede") == "home"]
    vis = [v for g, v in zip(juegos, vals) if g.get("sede") != "home"]
    racha = 0   # partidos seguidos cumpliendo, desde el más reciente
    for r in reversed(res):
        if r is None:
            continue
        if not r:
            break
        racha += 1
    return {
        "juegos": juegos, "vals": vals, "res": res, "linea": linea, "mas": mas, "k": k, "n": len(validos),
        "pct": round(100 * k / len(validos)) if validos else None,
        "prom": statistics.fmean(vals), "max": max(vals), "min": min(vals),
        "loc": statistics.fmean(loc) if loc else None, "vis": statistics.fmean(vis) if vis else None,
        "racha": racha,
    }


def coma(x: float | None) -> str:
    """111.5 → «111,5»; 12.0 → «12»."""
    if x is None:
        return "–"
    return f"{int(x)}" if float(x).is_integer() else f"{x:.1f}".replace(".", ",")


# --------------------------------------------------------------------------- texto
def _fila(g: dict, campo: str) -> str:
    dia = g.get("dia")
    fecha = dia.strftime("%d/%m") if hasattr(dia, "strftime") else ""
    extra = ""
    if g.get("margen") is not None:
        extra = f" ({'G' if g['margen'] > 0 else 'P'} {coma(g.get('pf'))}-{coma(g.get('pc'))})"
    return f"  · {fecha} {g.get('etq', '')}: {coma(g.get(campo))}{extra}"


def bloque_contexto(nombre: str, serie: list[dict], consulta: dict) -> str:
    """Texto para <datos_app>: los últimos partidos y el cálculo de la línea preguntada."""
    c = calcular(serie, consulta["campo"], consulta["linea"], consulta["mas"])
    if not c:
        return f"{nombre}: sin datos recientes de {consulta['mercado']}."
    lado = "más de" if c["mas"] else "menos de"
    lineas = [
        f"FORMA RECIENTE DE {nombre.upper()} — {consulta['mercado']}, últimos {len(c['juegos'])} partidos "
        f"(del más antiguo al más reciente):",
        *(_fila(g, consulta["campo"]) for g in c["juegos"]),
        f"  Promedio {coma(c['prom'])} · máximo {coma(c['max'])} · mínimo {coma(c['min'])}"
        + (f" · local {coma(c['loc'])}" if c["loc"] is not None else "")
        + (f" · visita {coma(c['vis'])}" if c["vis"] is not None else ""),
        f"  Línea {coma(c['linea'])}{' (sugerida por la mediana)' if consulta['linea'] is None else ''}: "
        f"{lado} {coma(c['linea'])} en {c['k']} de {c['n']} partidos ({c['pct']}%).",
    ]
    if c["racha"] >= 2:
        lineas.append(f"  Racha actual: {c['racha']} partidos seguidos cumpliendo esa línea.")
    return "\n".join(lineas)


def respuesta_local(nombre: str, serie: list[dict], consulta: dict) -> str:
    """Respuesta corta en Markdown simple (para cuando no hay proveedor de IA configurado)."""
    c = calcular(serie, consulta["campo"], consulta["linea"], consulta["mas"])
    if not c:
        return f"No tengo datos recientes de **{consulta['mercado']}** para **{nombre}** en este momento."
    lado = "más de" if c["mas"] else "menos de"
    sugerida = " (la línea sugerida por su mediana)" if consulta["linea"] is None else ""
    out = [
        f"**{nombre}** hizo {lado} **{coma(c['linea'])} {consulta['mercado']}**{sugerida} en "
        f"**{c['k']} de sus últimos {c['n']}** partidos ({c['pct']}%).",
        f"- Promedio: **{coma(c['prom'])}** (máx. {coma(c['max'])}, mín. {coma(c['min'])})",
    ]
    if c["loc"] is not None and c["vis"] is not None:
        out.append(f"- Local **{coma(c['loc'])}** · visita **{coma(c['vis'])}**")
    if c["racha"] >= 2:
        out.append(f"- Viene de **{c['racha']} seguidos** cumpliendo esa línea")
    out.append("Es una frecuencia histórica, no una predicción.")
    return "\n".join(out)
