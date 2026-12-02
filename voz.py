"""Voz para los videos de análisis: natural, como la de los videos de TikTok y Reels.

Motores, del más natural al más simple (cada uno se activa con su clave en los secrets de Streamlit o en el entorno):
  · Gemini TTS de Google (`GEMINI_API_KEY`): de lo mejor en las pruebas a ciegas de 2026 y barato. Se le indica el estilo
    con palabras («locutor deportivo de TikTok, enérgico»), así que no lee plano como un traductor.
  · ElevenLabs (`ELEVENLABS_API_KEY`): la referencia de los creadores de TikTok y Reels. El plan gratuito no permite uso
    comercial: para publicar videos de la marca hace falta un plan de pago.
  · OpenAI gpt-4o-mini-tts (`OPENAI_API_KEY`): muy natural y la más económica; también recibe instrucciones de estilo.
  · Google Cloud Chirp 3 HD (`GOOGLE_TTS_API_KEY`): las mismas voces de Gemini (Fenrir, Puck…) sin el cupo diminuto del
    plan gratuito de AI Studio: 1 millón de caracteres gratis al mes (~2.000 videos). Pide activar la facturación.
  · Deepgram Aura-2 (`DEEPGRAM_API_KEY`): 200 USD de crédito gratis, sin tarjeta y sin vencimiento (~6,6 millones de
    caracteres, miles de videos), con voces en español de México, Colombia, Argentina y España.
  · Voces neuronales de Microsoft (edge-tts, gratis, sin clave): el respaldo. Suenan correctas, pero menos humanas.

No se usa gTTS: es la voz de traductor que suena robótica. Si ningún motor responde, el video sale sin voz, con subtítulos.

Todos devuelven, además del audio, el instante en que se dice cada palabra (ElevenLabs y edge-tts lo informan; en Gemini y
OpenAI se calcula con los silencios del audio): con eso los subtítulos aparecen palabra por palabra al ritmo de la voz.
"""
from __future__ import annotations

import asyncio
import base64
import io
import os
import re
import subprocess
import tempfile
import threading
import wave
from functools import lru_cache
from pathlib import Path

# Cómo debe sonar: lo que separa una voz «de locutor de TikTok» de una que lee un texto.
ESTILO = ("Habla en español latinoamericano neutro, como un creador de TikTok que comenta deportes: enérgico, cercano y "
          "seguro, con ritmo ágil, pausas cortas y naturales, y énfasis en los números y nombres. Nada de tono de lectura.")

# etiqueta → (motor, id de la voz, ajuste 1, ajuste 2). En edge-tts los ajustes son ritmo y tono.
VOCES_GEMINI = {
    "Gemini · Fenrir (enérgico, locutor) ★": ("gemini", "Fenrir", "", ""),
    "Gemini · Puck (alegre, juvenil)": ("gemini", "Puck", "", ""),
    "Gemini · Sadachbia (vivaz)": ("gemini", "Sadachbia", "", ""),
    "Gemini · Orus (firme, seguro)": ("gemini", "Orus", "", ""),
    "Gemini · Zephyr (brillante, femenina)": ("gemini", "Zephyr", "", ""),
    "Gemini · Laomedeia (animada, femenina)": ("gemini", "Laomedeia", "", ""),
}
VOCES_CHIRP = {
    "Google HD · Fenrir (enérgico, locutor)": ("chirp", "es-US-Chirp3-HD-Fenrir", "1.08", ""),
    "Google HD · Puck (alegre, juvenil)": ("chirp", "es-US-Chirp3-HD-Puck", "1.08", ""),
    "Google HD · Charon (narrador)": ("chirp", "es-US-Chirp3-HD-Charon", "1.05", ""),
    "Google HD · Orus (firme, seguro)": ("chirp", "es-US-Chirp3-HD-Orus", "1.05", ""),
    "Google HD · Zephyr (brillante, femenina)": ("chirp", "es-US-Chirp3-HD-Zephyr", "1.08", ""),
    "Google HD · Aoede (cálida, femenina)": ("chirp", "es-US-Chirp3-HD-Aoede", "1.05", ""),
}
VOCES_DEEPGRAM = {
    "Deepgram · Luciano (México, carismático, enérgico) ★": ("deepgram", "aura-2-luciano-es", "", ""),
    "Deepgram · Aquila (latino, entusiasta)": ("deepgram", "aura-2-aquila-es", "", ""),
    "Deepgram · Celeste (Colombia, enérgica)": ("deepgram", "aura-2-celeste-es", "", ""),
    "Deepgram · Antonia (Argentina, entusiasta)": ("deepgram", "aura-2-antonia-es", "", ""),
    "Deepgram · Estrella (México, natural)": ("deepgram", "aura-2-estrella-es", "", ""),
    "Deepgram · Valerio (México, voz grave)": ("deepgram", "aura-2-valerio-es", "", ""),
    "Deepgram · Javier (México, cercano)": ("deepgram", "aura-2-javier-es", "", ""),
}
VOCES_ELEVEN = {
    "ElevenLabs · Brian (narrador profundo)": ("eleven", "nPczCjzI2devNBz4zQrH", "", ""),
    "ElevenLabs · Adam (locutor enérgico)": ("eleven", "pNInz6obpgDQGcFmaJgB", "", ""),
    "ElevenLabs · George (cálido)": ("eleven", "JBFqnCBsd6RMkjVDRZzr", "", ""),
    "ElevenLabs · Sarah (joven, clara)": ("eleven", "EXAVITQu4vr4xnSDxMQK", "", ""),
    "ElevenLabs · Laura (viral, entusiasta)": ("eleven", "FGY2WhTYpPnrIDTdsKH5", "", ""),
}
VOCES_OPENAI = {
    "OpenAI · Ash (enérgico)": ("openai", "ash", "", ""),
    "OpenAI · Cedar (natural, masculina)": ("openai", "cedar", "", ""),
    "OpenAI · Marin (natural, femenina)": ("openai", "marin", "", ""),
    "OpenAI · Coral (alegre)": ("openai", "coral", "", ""),
}
VOCES_EDGE = {
    "Microsoft · Andrew (conversacional)": ("edge", "en-US-AndrewMultilingualNeural", "+8%", "+0Hz"),
    "Microsoft · Ava (conversacional)": ("edge", "en-US-AvaMultilingualNeural", "+8%", "+0Hz"),
    "Microsoft · Emma (conversacional)": ("edge", "en-US-EmmaMultilingualNeural", "+8%", "+0Hz"),
    "Microsoft · Brian (conversacional)": ("edge", "en-US-BrianMultilingualNeural", "+8%", "+0Hz"),
    "Microsoft · Jorge (locutor, México)": ("edge", "es-MX-JorgeNeural", "+10%", "+2Hz"),
    "Microsoft · Dalia (narradora, México)": ("edge", "es-MX-DaliaNeural", "+8%", "+0Hz"),
    "Microsoft · Lorenzo (Chile)": ("edge", "es-CL-LorenzoNeural", "+6%", "+0Hz"),
    "Microsoft · Catalina (Chile)": ("edge", "es-CL-CatalinaNeural", "+6%", "+0Hz"),
}
MODELO_ELEVEN = "eleven_multilingual_v2"
MUESTRA = ("Esta noche, Celtics contra Lakers. Y ojo con esto: Boston gana siete de sus últimos diez, "
           "y el total se fue por encima en cuatro de cinco. ¿Tú qué ves?")


def _buscar(sec, nombre, prof=0):
    """Busca `nombre` en los secrets y, si no está arriba, dentro de sus secciones ([auth], [auth.google]…): en TOML, una
    clave pegada al final queda dentro de la última sección, y es el error más común al configurar."""
    try:
        if nombre in sec and not hasattr(sec[nombre], "keys"):
            return str(sec[nombre]).strip()
        if prof < 3:
            for k in list(sec.keys()):
                sub = sec[k]
                if hasattr(sub, "keys"):
                    v = _buscar(sub, nombre, prof + 1)
                    if v:
                        return v
    except Exception:  # noqa: BLE001
        pass
    return ""


def _clave(*nombres) -> str:
    """Primer valor no vacío entre los secrets de Streamlit (en cualquier sección) y las variables de entorno.
    Se limpian comillas y espacios sobrantes, que suelen colarse al copiar la clave."""
    for n in nombres:
        try:
            import streamlit as st
            k = _buscar(st.secrets, n)
            if k:
                return k.strip().strip('"').strip("'").strip()
        except Exception:  # noqa: BLE001
            pass
        if os.environ.get(n):
            return os.environ[n].strip()
    return ""


def clave_eleven() -> str:
    return _clave("ELEVENLABS_API_KEY")


def clave_gemini() -> str:
    return _clave("GEMINI_API_KEY", "GOOGLE_API_KEY")


def clave_openai() -> str:
    return _clave("OPENAI_API_KEY")


def clave_chirp() -> str:
    return _clave("GOOGLE_TTS_API_KEY", "GOOGLE_CLOUD_API_KEY")


def clave_deepgram() -> str:
    return _clave("DEEPGRAM_API_KEY")


# Cuando el plan gratuito de Gemini agota su cupo del día, se recuerda un rato: los siguientes videos van directo al
# siguiente motor en lugar de perder tiempo esperando una respuesta que va a ser otro 429.
_GEMINI_AGOTADO = {"hasta": 0.0}


def gemini_agotado() -> bool:
    import time
    return time.time() < _GEMINI_AGOTADO["hasta"]


def _claves_premium():
    return {"gemini": clave_gemini(), "chirp": clave_chirp(), "eleven": clave_eleven(), "openai": clave_openai(),
            "deepgram": clave_deepgram()}


def edge_disponible() -> bool:
    import importlib.util
    return importlib.util.find_spec("edge_tts") is not None


def disponible() -> bool:
    return any(_claves_premium().values()) or edge_disponible()


def voces() -> dict:
    """Las voces que se pueden usar ahora, de la más natural a la más simple. La primera es la que viene elegida."""
    out, cl = {}, _claves_premium()
    orden = ["gemini", "chirp", "eleven", "openai", "deepgram"]
    if gemini_agotado():                          # sin cupo hoy: que no salga elegida por defecto
        orden = orden[1:] + ["gemini"]
    cat = {"gemini": VOCES_GEMINI, "chirp": VOCES_CHIRP, "eleven": VOCES_ELEVEN, "openai": VOCES_OPENAI,
           "deepgram": VOCES_DEEPGRAM}
    for m in orden:
        if cl[m]:
            out.update(cat[m])
    if edge_disponible():
        out.update(VOCES_EDGE)
    return out


def premium() -> bool:
    """¿Hay alguna voz de calidad de estudio configurada (no solo la de respaldo)?"""
    return any(_claves_premium().values())


def resolver(voz) -> tuple:
    """Acepta una etiqueta de `voces()`, una tupla (motor, id, a, b), un ID de edge (es-MX-JorgeNeural) o uno de ElevenLabs."""
    if isinstance(voz, tuple):
        return voz
    v = str(voz or "")
    todas = {**VOCES_GEMINI, **VOCES_CHIRP, **VOCES_DEEPGRAM, **VOCES_ELEVEN, **VOCES_OPENAI, **VOCES_EDGE}
    if v in todas:
        return todas[v]
    for t in todas.values():
        if t[1] == v:
            return t
    if v.startswith("aura-"):
        return ("deepgram", v, "", "")
    if "Chirp3-HD" in v:
        return ("chirp", v, "1.05", "")
    if re.fullmatch(r"[A-Za-z0-9]{18,24}", v):            # ID de una voz de la biblioteca de ElevenLabs
        return ("eleven", v, "", "")
    return ("edge", v or "en-US-AndrewMultilingualNeural", "+6%", "+0Hz")


# ----------------------------------------------------------------------------------------------------------------------
# Utilidades de audio
# ----------------------------------------------------------------------------------------------------------------------
def _ffmpeg():
    import video_analisis
    ff = video_analisis.buscar_ffmpeg()
    if not ff:
        raise RuntimeError("falta ffmpeg")
    return ff


def _a_mp3(datos_wav: bytes, ruta):
    """Convierte un WAV en memoria al mp3 que espera el resto del video."""
    with tempfile.TemporaryDirectory() as d:
        w = Path(d) / "v.wav"
        w.write_bytes(datos_wav)
        r = subprocess.run([_ffmpeg(), "-y", "-loglevel", "error", "-i", str(w), "-c:a", "libmp3lame", "-b:a", "192k",
                            "-ar", "44100", str(ruta)], capture_output=True, text=True)
        if r.returncode != 0:
            raise RuntimeError("no se pudo convertir el audio: " + r.stderr[-200:])


def _pcm_a_wav(pcm: bytes, rate=24000) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(pcm)
    return buf.getvalue()


def _tramos_de_voz(ruta):
    """[(inicio, fin)] de los tramos en que se habla (lo que no es silencio) y la duración total."""
    r = subprocess.run([_ffmpeg(), "-hide_banner", "-nostats", "-i", str(ruta), "-af", "silencedetect=noise=-35dB:d=0.09",
                        "-f", "null", "-"], capture_output=True, text=True)
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", r.stderr)
    dur = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3)) if m else 0.0
    silencios, ini = [], None
    for ln in r.stderr.splitlines():
        a = re.search(r"silence_start: (-?[\d.]+)", ln)
        if a:
            ini = max(0.0, float(a.group(1)))
            continue
        b = re.search(r"silence_end: ([\d.]+)", ln)
        if b and ini is not None:
            silencios.append((ini, float(b.group(1))))
            ini = None
    if ini is not None:
        silencios.append((ini, dur))
    tramos, t = [], 0.0
    for a, b in silencios:
        if a > t + 0.02:
            tramos.append((t, a))
        t = max(t, b)
    if dur > t + 0.02:
        tramos.append((t, dur))
    return tramos or [(0.0, dur)], dur


def estimar_palabras(ruta, texto):
    """Tiempos de cada palabra cuando el motor no los da: reparte las palabras por su largo dentro de los tramos con voz
    (los silencios no cuentan), así cada frase cae en su tramo y el subtítulo no se adelanta en las pausas."""
    palabras = [w for w in str(texto).split() if re.search(r"\w", w)]
    if not palabras:
        return []
    tramos, _ = _tramos_de_voz(ruta)
    total = sum(b - a for a, b in tramos) or 1.0
    pesos = [len(re.sub(r"\W", "", w)) + 1.5 for w in palabras]
    escala = total / sum(pesos)

    def a_real(x):                     # segundos «de habla» → segundos del audio
        for a, b in tramos:
            if x <= b - a:
                return a + x
            x -= b - a
        return tramos[-1][1]
    out, acu = [], 0.0
    for w, p in zip(palabras, pesos):
        a, acu = a_real(acu), acu + p * escala
        out.append((a, a_real(acu - 1e-6), re.sub(r"^[^\w¿¡%$]+|[^\w%?!]+$", "", w)))
    return out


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
                      json={"text": texto, "model_id": _clave("ELEVENLABS_MODEL") or MODELO_ELEVEN,
                            "voice_settings": {"stability": 0.35, "similarity_boost": 0.8, "style": 0.45,
                                               "use_speaker_boost": True, "speed": 1.06}},
                      timeout=120)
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
    out = [(a, b, re.sub(r"^[^\w¿¡%$]+|[^\w%?!]+$", "", w)) for a, b, w in palabras if re.search(r"\w", w)]
    return out or estimar_palabras(ruta, texto)


@lru_cache(maxsize=1)
def _modelo_gemini(clave: str) -> str:
    """El modelo TTS más nuevo que ofrezca la cuenta (los nombres cambian seguido). GEMINI_TTS_MODEL lo fija a mano."""
    fijo = _clave("GEMINI_TTS_MODEL")
    if fijo:
        return fijo
    try:
        import requests
        r = requests.get("https://generativelanguage.googleapis.com/v1beta/models", params={"pageSize": 1000},
                         headers={"x-goog-api-key": clave}, timeout=20)
        nombres = [m["name"].split("/", 1)[-1] for m in r.json().get("models", []) if "tts" in m.get("name", "").lower()]

        def orden(n):            # versión más alta primero; a igual versión, flash (rápida) antes que pro
            v = re.search(r"gemini-(\d+(?:\.\d+)?)", n)
            return (-(float(v.group(1)) if v else 0), "pro" in n, "lite" in n, n)
        if nombres:
            return sorted(nombres, key=orden)[0]
    except Exception:  # noqa: BLE001
        pass
    return "gemini-2.5-flash-preview-tts"


def _gemini(texto, ruta, vid):
    import requests
    clave = clave_gemini()
    modelo = _modelo_gemini(clave)
    import time
    if gemini_agotado():
        raise RuntimeError("cupo gratuito del día agotado (se vuelve a probar más tarde)")
    for intento in range(2):      # el plan gratuito limita las llamadas por minuto (429): se espera y se reintenta una vez
        r = _gemini_post(requests, modelo, clave, texto, vid)
        if r.status_code != 429 or intento:
            break
        if re.search(r"PerDay|per day|daily", r.text, re.I):     # cupo del día: esperar no sirve
            _GEMINI_AGOTADO["hasta"] = time.time() + 3600
            raise RuntimeError("cupo gratuito del día agotado")
        m = re.search(r'"retryDelay":\s*"(\d+)', r.text)
        time.sleep(min(40, int(m.group(1)) + 1 if m else 20))
    if r.status_code != 200:
        raise RuntimeError(f"Gemini ({modelo}) respondió {r.status_code}: {r.text[:160]}")
    parte = r.json()["candidates"][0]["content"]["parts"][0]["inlineData"]
    rate = int((re.search(r"rate=(\d+)", parte.get("mimeType", "")) or [0, 24000])[1])
    _a_mp3(_pcm_a_wav(base64.b64decode(parte["data"]), rate), ruta)
    return estimar_palabras(ruta, texto)


def _gemini_post(requests, modelo, clave, texto, vid):
    return requests.post(f"https://generativelanguage.googleapis.com/v1beta/models/{modelo}:generateContent",
                      headers={"x-goog-api-key": clave, "Content-Type": "application/json"},
                      # Formato de «notas de dirección»: el modelo toma el estilo de las notas y lee SOLO lo que va bajo
                      # TRANSCRIPT. (Con «Di esto: …» o una instrucción suelta, la leía en voz alta; probado con la API.)
                      json={"contents": [{"parts": [{"text": f"# AUDIO PROFILE: Locutor deportivo de TikTok\n"
                                                             f"## DIRECTOR'S NOTES\n{ESTILO}\n#### TRANSCRIPT\n{texto}"}]}],
                            "generationConfig": {"responseModalities": ["AUDIO"], "speechConfig": {
                                "voiceConfig": {"prebuiltVoiceConfig": {"voiceName": vid}}}}},
                      timeout=180)


def _chirp(texto, ruta, vid, ritmo="1.05"):
    """Google Cloud Text-to-Speech, voces Chirp 3 HD (las de Gemini, con 1 millón de caracteres gratis al mes)."""
    import requests
    loc = "-".join(vid.split("-")[:2])
    cuerpo = {"input": {"text": texto}, "voice": {"languageCode": loc, "name": vid},
              "audioConfig": {"audioEncoding": "MP3", "speakingRate": float(ritmo or 1.0)}}
    url = "https://texttospeech.googleapis.com/v1/text:synthesize"
    r = requests.post(url, headers={"x-goog-api-key": clave_chirp()}, json=cuerpo, timeout=120)
    if r.status_code == 400 and "speak" in r.text.lower():          # por si la voz no acepta cambiar el ritmo
        cuerpo["audioConfig"].pop("speakingRate")
        r = requests.post(url, headers={"x-goog-api-key": clave_chirp()}, json=cuerpo, timeout=120)
    if r.status_code != 200:
        raise RuntimeError(f"Google TTS respondió {r.status_code}: {r.text[:160]}")
    Path(ruta).write_bytes(base64.b64decode(r.json()["audioContent"]))
    return estimar_palabras(ruta, texto)


def _partes(texto, maximo=1800):
    """Corta el guion en frases completas de menos de `maximo` caracteres (límite por pedido de algunos motores)."""
    partes, act = [], ""
    for f in re.split(r"(?<=[.!?])\s+", texto.strip()):
        if act and len(act) + len(f) + 1 > maximo:
            partes.append(act)
            act = f
        else:
            act = f"{act} {f}".strip()
    return partes + ([act] if act else [])


def _deepgram(texto, ruta, vid):
    """Deepgram Aura-2 en español: 200 USD de crédito gratis al crear la cuenta, sin tarjeta."""
    import requests
    audio = b""
    for parte in _partes(texto):
        r = requests.post("https://api.deepgram.com/v1/speak", params={"model": vid, "encoding": "mp3"},
                          headers={"Authorization": f"Token {clave_deepgram()}", "Content-Type": "application/json"},
                          json={"text": parte}, timeout=120)
        if r.status_code != 200:
            raise RuntimeError(f"Deepgram respondió {r.status_code}: {r.text[:160]}")
        audio += r.content
    Path(ruta).write_bytes(audio)
    return estimar_palabras(ruta, texto)


def _openai(texto, ruta, vid):
    import requests
    r = requests.post("https://api.openai.com/v1/audio/speech",
                      headers={"Authorization": f"Bearer {clave_openai()}", "Content-Type": "application/json"},
                      json={"model": _clave("OPENAI_TTS_MODEL") or "gpt-4o-mini-tts", "voice": vid, "input": texto,
                            "instructions": ESTILO, "response_format": "mp3"},
                      timeout=180)
    if r.status_code != 200:
        raise RuntimeError(f"OpenAI respondió {r.status_code}: {r.text[:160]}")
    Path(ruta).write_bytes(r.content)
    return estimar_palabras(ruta, texto)


_NOMBRES = {"gemini": "Gemini (Google)", "chirp": "Google Chirp 3 HD", "eleven": "ElevenLabs", "openai": "OpenAI",
            "deepgram": "Deepgram Aura-2", "edge": "voz neuronal de Microsoft"}


def sintetizar(texto, ruta, voz):
    """Genera el mp3. Devuelve (motor, palabras) o (None, []) con el motivo en `sintetizar.error`.
    Si la voz elegida falla (cupo agotado, clave mala, sin red), prueba con las otras de calidad y al final con Microsoft."""
    sintetizar.error = ""
    motor, vid, a1, a2 = resolver(voz)
    fns = {"gemini": (clave_gemini, lambda v: _gemini(texto, ruta, v), VOCES_GEMINI),
           "chirp": (clave_chirp, lambda v: _chirp(texto, ruta, v, a1 if motor == "chirp" else "1.08"), VOCES_CHIRP),
           "eleven": (clave_eleven, lambda v: _eleven(texto, ruta, v), VOCES_ELEVEN),
           "openai": (clave_openai, lambda v: _openai(texto, ruta, v), VOCES_OPENAI),
           "deepgram": (clave_deepgram, lambda v: _deepgram(texto, ruta, v), VOCES_DEEPGRAM)}
    intentos = []
    if motor in fns and fns[motor][0]():
        intentos.append((motor, lambda: fns[motor][1](vid)))
    for m, (clave, fn, cat) in fns.items():            # respaldo: otro motor de calidad con su primera voz
        if m != motor and clave():
            intentos.append((m, lambda fn=fn, cat=cat: fn(next(iter(cat.values()))[1])))
    if edge_disponible():
        e_vid, e_r, e_t = (vid, a1, a2) if motor == "edge" else next(iter(VOCES_EDGE.values()))[1:]
        intentos.append(("edge", lambda: _edge(texto, ruta, e_vid, e_r, e_t)))
    if not intentos:
        sintetizar.error = "no hay motor de voz: configura DEEPGRAM_API_KEY (u otra clave) o instala edge-tts"
        return None, []
    for m, fn in intentos:
        try:
            palabras = fn()
            if Path(ruta).exists() and Path(ruta).stat().st_size > 500:
                return _NOMBRES[m], palabras
        except Exception as e:  # noqa: BLE001
            sintetizar.error += f"{_NOMBRES[m]}: {str(e)[:140] or type(e).__name__}. "
    return None, []


sintetizar.error = ""


# ----------------------------------------------------------------------------------------------------------------------
# Palabras para los subtítulos
# ----------------------------------------------------------------------------------------------------------------------
_NUM = re.compile(r"^\d+([.,]\d+)?$")


def palabras_pantalla(palabras):
    """Convierte lo que dijo la voz en lo que se lee en pantalla: «Scor Láin» → ScoreLine, «8 y medio» → 8,5,
    «60 por ciento» → 60 %, «3 coma 6» → 3,6. Cada entrada es (inicio, fin, PALABRA)."""
    p = []
    for a, b, w in palabras:                  # edge-tts a veces junta dos palabras en un evento («3 coma»): se separan
        partes = str(w).split()
        for k, x in enumerate(partes):
            p.append((a + (b - a) * k / len(partes), a + (b - a) * (k + 1) / len(partes), x))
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
