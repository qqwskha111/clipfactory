import asyncio, hashlib, json, os, re, shutil, subprocess, tempfile, time, wave, io
from pathlib import Path
import numpy as np
import edge_tts
from ...config import settings

SR = 24000
FFMPEG = shutil.which("ffmpeg") or "ffmpeg"
CACHE = settings.storage_dir / "tts_cache"
VOICES = ["ru-RU-DmitryNeural", "ru-RU-SvetlanaNeural", "ru-RU-MaximNeural", "ru-RU-DariyaNeural"]
GAP = 0.09

def _prosody(text):
    if "?" in text: return 4, 3
    if "!" in text: return 6, 0
    return 0, 0

def _chunks(text):
    parts = [p.strip() for p in re.split(r"(?<=[,;…])\s*", text) if p.strip()]
    out = []
    for p in parts:
        ws = p.split()
        while len(ws) > 14:
            out.append(" ".join(ws[:14])); ws = ws[14:]
        if ws: out.append(" ".join(ws))
    return out or [text]

def _norm(pcm):
    a = np.frombuffer(pcm, np.int16).astype(np.float32)
    peak = float(np.max(np.abs(a))) or 1.0
    return (a / peak * 26000).astype(np.int16).tobytes()

def to_pcm_bytes(mp3):
    raw = subprocess.run([FFMPEG, "-v", "error", "-i", "pipe:0", "-f", "wav", "-ac", "1", "-ar", str(SR), "pipe:1"],
                         input=mp3, capture_output=True, check=True, timeout=60).stdout
    with wave.open(io.BytesIO(raw)) as w:
        return w.readframes(w.getnframes())

def to_pcm(mp3): return to_pcm_bytes(Path(mp3).read_bytes())

async def _edge(text, path, voice, rate, pitch):
    words = []
    with open(path, "wb") as f:
        async for ch in edge_tts.Communicate(text, voice, rate=f"{rate:+d}%", pitch=f"{pitch:+d}Hz",
                                             boundary="WordBoundary", max_retries=1).stream():
            if ch["type"] == "audio": f.write(ch["data"])
            elif ch["type"] == "WordBoundary":
                words.append([ch["text"], ch["offset"] / 1e7, (ch["offset"] + ch["duration"]) / 1e7])
    if not words or os.path.getsize(path) < 2000: raise RuntimeError("пустой ответ edge")
    return words

def _wav_pcm(path):
    p = subprocess.run([FFMPEG, "-v", "error", "-i", str(path), "-f", "wav", "-ac", "1", "-ar", str(SR), "pipe:1"],
                       capture_output=True, check=True, timeout=60).stdout
    with wave.open(io.BytesIO(p)) as w:
        return w.readframes(w.getnframes())

def _prop(text, dur):
    ws = text.split(); wts = [len(w) + 2 for w in ws]; tot = sum(wts) or 1
    out, t = [], 0.
    for w, wt in zip(ws, wts):
        d = dur * wt / tot
        out.append([w, t, t + d * .92]); t += d
    return out

def _piper(text):
    exe = shutil.which("piper"); model = os.getenv("PIPER_MODEL", "")
    if not exe or not model or not Path(model).exists(): raise RuntimeError("piper не настроен")
    tf = tempfile.NamedTemporaryFile(suffix=".wav", delete=False); tf.close()
    try:
        subprocess.run([exe, "--model", model, "--output_file", tf.name], input=text.encode("utf-8"),
                       check=True, capture_output=True, timeout=120)
        pcm = _wav_pcm(tf.name)
    finally:
        try: os.unlink(tf.name)
        except OSError: pass
    return _prop(text, len(pcm) / 2 / SR), pcm

_SILERO = None
def _silero(text):
    global _SILERO
    import torch
    if _SILERO is None:
        _SILERO, _ = torch.hub.load(repo_or_dir="snakers4/silero-models", model="silero_tts", language="ru", speaker="v4_ru")
    audio = _SILERO.apply_tts(text=text, speaker="eugene", sample_rate=SR, put_accent=True, put_yo=True)
    pcm = (audio.numpy() * 32767).astype(np.int16).tobytes()
    return _prop(text, len(pcm) / 2 / SR), pcm

def _espeak(text):
    exe = shutil.which("espeak-ng") or shutil.which("espeak")
    if not exe: raise RuntimeError("нет ни edge, ни piper, ни silero, ни espeak")
    tf = tempfile.NamedTemporaryFile(suffix=".wav", delete=False); tf.close()
    try:
        subprocess.run([exe, "-v", "ru", "-s", "165", "-w", tf.name, text], check=True, capture_output=True, timeout=60)
        pcm = _wav_pcm(tf.name)
    finally:
        try: os.unlink(tf.name)
        except OSError: pass
    return _prop(text, len(pcm) / 2 / SR), pcm

def _save_wav(wavf, pcm):
    with wave.open(str(wavf), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm)

def get_voice(text, idx, voice=None):
    CACHE.mkdir(parents=True, exist_ok=True)
    voice = voice or VOICES[0]
    key = hashlib.sha1(f"v5|{voice}|{text}".encode("utf-8")).hexdigest()[:16]
    js, wavf = CACHE / f"{key}.json", CACHE / f"{key}.wav"
    if js.exists() and wavf.exists():
        with wave.open(str(wavf)) as w:
            return json.loads(js.read_text(encoding="utf-8")), w.readframes(w.getnframes())
    rate, pitch = (12, 2) if "?" in text else ((14, 0) if "!" in text else (10, 0))
    for attempt in range(5):
        try:
            v = VOICES[attempt % len(VOICES)]
            mp3 = CACHE / f"tmp_{key}.mp3"
            words = asyncio.run(_edge(text, mp3, v, rate, pitch))
            pcm = to_pcm(mp3)
            try: mp3.unlink()
            except OSError: pass
            js.write_text(json.dumps(words, ensure_ascii=False), encoding="utf-8")
            _save_wav(wavf, pcm)
            return words, pcm
        except FileNotFoundError:
            raise RuntimeError("ffmpeg не найден")
        except Exception:
            time.sleep(min(8, 2 ** attempt))
    for fn in (_piper, _espeak):
        try:
            words, pcm = fn(text)
            js.write_text(json.dumps(words, ensure_ascii=False), encoding="utf-8")
            _save_wav(wavf, pcm)
            return words, pcm
        except Exception:
            continue
    raise RuntimeError("все TTS недоступны")
