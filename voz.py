"""Voz para los videos de análisis: natural, como la de los videos de TikTok y Reels.

Motores, del más natural al más simple:
  · ElevenLabs (si hay clave): lo que usa la mayoría de los creadores de TikTok y Reels. Modelo multilingüe, con entonación
    humana. Necesita `ELEVENLABS_API_KEY` en los secrets de Streamlit (o en el entorno). El plan gratuito de ElevenLabs no
    permite uso comercial: para publicar videos de la marca hace falta un plan de pago.
  · Voces neuronales de Microsoft (edge-tts, gratis, necesita internet): las de conversación (Andrew, Ava, Emma, Brian),
    que hablan español con el ritmo de una persona, y las latinas clásicas (Jorge, Dalia, Lorenzo, Catalina…).

No se usa gTTS: es la voz de traductor que suena robótica. Si ningún motor responde, el video sale sin voz, con subtítulos.

Los dos motores devuelven, además del audio, el instante en que se dice cada palabra: con eso los subtítulos se iluminan
palabra por palabra, sincronizados con la voz (el estilo «karaoke» de TikTok y CapCut).
"""
from __future__ import annotations

import asyncio
import base64
import os
import re
import threading
from pathlib import Path

# etiqueta → (motor, id de la voz, ritmo, tono). El ritmo y el tono solo se aplican a edge-tts.
VOCES_EDGE = {
    "Andrew · conversacional, cálido (recomendada)": ("edge", "en-US-AndrewMultilingualNeural", "+8%", "+0Hz"),
    "Ava · conversacional, expresiva": ("edge", "en-US-AvaMultilingualNeural", "+8%", "+0Hz"),
    "Emma · conversacional, alegre": ("edge", "en-US-EmmaMultilingualNeural", "+8%", "+0Hz"),
    "Brian · conversacional, relajado": ("edge", "en-US-BrianMultilingualNeural", "+8%", "+0Hz"),
    "Jorge · locutor deportivo, México": ("edge", "es-MX-JorgeNeural", "+10%", "+2Hz"),
    "Dalia · narradora, México": ("edge", "es-MX-DaliaNeural", "+8%", "+0Hz"),
    "Alonso · locutor latino, EE. UU.": ("edge", "es-US-AlonsoNeural", "+8%", "+0Hz"),
    "Tomás · Argentina": ("edge", "es-AR-TomasNeural", "+6%", "+0Hz"),
    "Lorenzo · Chile": ("edge", "es-CL-LorenzoNeural", "+6%", "+0Hz"),
    "Catalina · Chile": ("edge", "es-CL-CatalinaNeural", "+6%", "+0Hz"),
}
# Voces prediseñadas de ElevenLabs (hablan español con el modelo multilingüe). También se puede pegar el ID de cualquier
# voz de su biblioteca (hay narradores latinos muy usados en TikTok).
VOCES_ELEVEN = {
    "ElevenLabs · Brian (narrador profundo)": ("eleven", "nPczCjzI2devNBz4zQrH", "", ""),
    "ElevenLabs · Adam (locutor enérgico)": ("eleven", "pNInz6obpgDQGcFmaJgB", "", ""),
    "ElevenLabs · George (cálido)": ("eleven", "JBFqnCBsd6RMkjVDRZzr", "", ""),
    "ElevenLabs · Sarah (joven, clara)": ("eleven", "EXAVITQu4vr4xnSDxMQK", "", ""),
    "ElevenLabs · Laura (viral, entusiasta)": ("eleven", "FGY2WhTYpPnrIDTdsKH5", "", ""),
}
MODELO_ELEVEN = "eleven_multilingual_v2"
MUESTRA = ("Esta noche, Celtics contra Lakers. Y ojo con esto: Boston gana siete de sus últimos diez, "
           "y el total se fue por encima en cuatro de cinco. ¿Tú qué ves?")


def clave_eleven() -> str:
    """Clave de ElevenLabs: secrets de Streamlit o variable de entorno. Vacía si no hay."""
    try:
        import streamlit as st
        k = st.secrets.get("ELEVENLABS_API_KEY", "")
        if k:
            return str(k).strip()
    except Exception:  # noqa: BLE001
        pass
    return (os.environ.get("ELEVENLABS_API_KEY") or "").strip()


def edge_disponible() -> bool:
    import importlib.util
    return importlib.util.find_spec("edge_tts") is not None


def disponible() -> bool:
    return bool(clave_eleven()) or edge_disponible()


def voces() -> dict:
    """Las voces que se pueden usar ahora: primero las de ElevenLabs (si hay clave), luego las de Microsoft."""
    out = dict(VOCES_ELEVEN) if clave_eleven() else {}
    if edge_disponible():
        out.update(VOCES_EDGE)
    return out


def resolver(voz) -> tuple:
    """Acepta una etiqueta de `voces()`, una tupla (motor, id, ritmo, tono), un ID de edge (es-MX-JorgeNeural) o uno de ElevenLabs."""
    if isinstance(voz, tuple):
        return voz
    v = str(voz or "")
    todas = {**VOCES_EDGE, **VOCES_ELEVEN}
    if v in todas:
        return todas[v]
    for t in todas.values():
        if t[1] == v:
            return t
    if re.fullmatch(r"[A-Za-z0-9]{18,24}", v):            # ID de una voz de la biblioteca de ElevenLabs
        return ("eleven", v, "", "")
    return ("edge", v or "en-US-AndrewMultilingualNeural", "+6%", "+0Hz")


# ----------------------------------------------------------------------------------------------------------------------
# Motores
# ----------------------------------------------------------------------------------------------------------------------
def _edge(texto, ruta, vid, ritmo, tono):
    """mp3 + [(inicio, fin, palabra)] en segundos."""
    import edge_tts
    palabras, errores = [], []

    async def correr():
        com = edge_tts.Communicate(texto, vid, rate=ritmo or "+0%", pitch=tono or "+0Hz", boundary="WordBoundary")
        with open(ruta, "wb") as f:
            async for ch in com.stream():
                if ch["type"] == "audio":
                    f.write(ch["data"])
                elif ch["type"] == "WordBoundary":
                    a = ch["offset"] / 1e7
                    palabras.append((a, a + ch["duration"] / 1e7, ch["text"]))

    def hilo():  # hilo propio: no choca con el bucle de eventos de Streamlit
        try:
            asyncio.run(correr())
        except Exception as e:  # noqa: BLE001
            errores.append(e)
    h = threading.Thread(target=hilo)
    h.start()
    h.join(90)
    if errores:
        raise errores[0]
    return palabras


def _eleven(texto, ruta, vid):
    import requests
    r = requests.post(f"https://api.elevenlabs.io/v1/text-to-speech/{vid}/with-timestamps",
                      params={"output_format": "mp3_44100_128"},
                      headers={"xi-api-key": clave_eleven(), "Content-Type": "application/json"},
                      json={"text": texto, "model_id": MODELO_ELEVEN,
                            "voice_settings": {"stability": 0.38, "similarity_boost": 0.8, "style": 0.35,
                                               "use_speaker_boost": True, "speed": 1.06}},
                      timeout=90)
    if r.status_code != 200:
        raise RuntimeError(f"ElevenLabs respondió {r.status_code}: {r.text[:160]}")
    d = r.json()
    Path(ruta).write_bytes(base64.b64decode(d["audio_base64"]))
    al = d.get("alignment") or d.get("normalized_alignment") or {}
    chars = al.get("characters") or []
    ini, fin = al.get("character_start_times_seconds") or [], al.get("character_end_times_seconds") or []
    palabras, act, t0, t1 = [], "", None, None
    for ch, a, b in zip(chars, ini, fin):
        if ch.isspace():
            if act:
                palabras.append((t0, t1, act))
            act, t0 = "", None
            continue
        if t0 is None:
            t0 = a
        act, t1 = act + ch, b
    if act:
        palabras.append((t0, t1, act))
    return [(a, b, re.sub(r"^[^\w¿¡%$]+|[^\w%?!]+$", "", w)) for a, b, w in palabras if re.search(r"\w", w)]


def sintetizar(texto, ruta, voz):
    """Genera el mp3. Devuelve (motor, palabras) o (None, []) con el motivo en `sintetizar.error`.
    Si ElevenLabs falla (cupo agotado, sin red), prueba con la voz de Microsoft recomendada."""
    sintetizar.error = ""
    motor, vid, ritmo, tono = resolver(voz)
    intentos = []
    if motor == "eleven" and clave_eleven():
        intentos.append(("ElevenLabs", lambda: _eleven(texto, ruta, vid)))
    if edge_disponible():
        e_vid, e_r, e_t = (vid, ritmo, tono) if motor == "edge" else VOCES_EDGE[next(iter(VOCES_EDGE))][1:]
        intentos.append(("voz neuronal de Microsoft", lambda: _edge(texto, ruta, e_vid, e_r, e_t)))
    if not intentos:
        sintetizar.error = "no hay motor de voz: instala edge-tts o configura ELEVENLABS_API_KEY"
        return None, []
    for nombre, fn in intentos:
        try:
            palabras = fn()
            if Path(ruta).exists() and Path(ruta).stat().st_size > 500:
                return nombre, palabras
        except Exception as e:  # noqa: BLE001
            sintetizar.error += f"{nombre}: {str(e)[:140] or type(e).__name__}. "
    return None, []


sintetizar.error = ""


# ----------------------------------------------------------------------------------------------------------------------
# Palabras para los subtítulos
# ----------------------------------------------------------------------------------------------------------------------
_NUM = re.compile(r"^\d+([.,]\d+)?$")


def palabras_pantalla(palabras):
    """Convierte lo que dijo la voz en lo que se lee en pantalla: «Scor Láin» → ScoreLine, «8 y medio» → 8,5,
    «60 por ciento» → 60 %, «3 coma 6» → 3,6. Cada entrada es (inicio, fin, PALABRA)."""
    p = [(a, b, str(w)) for a, b, w in palabras if str(w).strip()]
    out, i = [], 0
    while i < len(p):
        a, b, w = p[i]
        sig = [x[2].lower() for x in p[i + 1:i + 3]]
        if w.lower() == "scor" and sig[:1] == ["láin"]:
            out.append((a, p[i + 1][1], "SCORELINE"))
            i += 2
            continue
        if _NUM.match(w) and sig[:2] == ["y", "medio"]:
            out.append((a, p[i + 2][1], f"{w},5"))
            i += 3
            continue
        if _NUM.match(w) and len(sig) == 2 and sig[0] == "coma" and _NUM.match(sig[1]):
            out.append((a, p[i + 2][1], f"{w},{p[i + 2][2]}"))
            i += 3
            continue
        if _NUM.match(w) and sig[:2] == ["por", "ciento"]:
            out.append((a, p[i + 2][1], f"{w}%"))
            i += 3
            continue
        out.append((a, b, w.upper()))
        i += 1
    return out


def trozos(palabras, max_pal=3, pausa=0.22):
    """Agrupa las palabras en trozos cortos (1 a 3 palabras), cortando en las pausas de la voz.
    Devuelve [(inicio, fin, (PALABRAS…), (inicio de cada palabra…))]; cada trozo dura hasta que empieza el siguiente."""
    grupos, act = [], []
    for k, (a, b, w) in enumerate(palabras):
        if act and (len(act) >= max_pal or a - act[-1][1] > pausa or len(" ".join(x[2] for x in act) + w) > 22):
            grupos.append(act)
            act = []
        act.append((a, b, w))
    if act:
        grupos.append(act)
    out = []
    for k, g in enumerate(grupos):
        fin = grupos[k + 1][0][0] if k + 1 < len(grupos) else g[-1][1] + 0.35
        out.append((g[0][0], max(fin, g[-1][1]), tuple(x[2] for x in g), tuple(x[0] for x in g)))
    return out
