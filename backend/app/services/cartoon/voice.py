import asyncio, json, os, random, shutil, subprocess, time, wave, io
import edge_tts
from ...config import settings

SR = 24000
FFMPEG = shutil.which("ffmpeg") or "ffmpeg"
CACHE = settings.storage_dir / "tts_cache"
VOICES = ["ru-RU-MaximNeural", "ru-RU-DmitryNeural", "ru-RU-SvetlanaNeural", "ru-RU-DariyaNeural"]
RATE, PITCH = "+28%", "+0Hz"


def to_pcm(mp3):
    raw = subprocess.run([FFMPEG, "-v", "error", "-i", str(mp3), "-f", "wav",
                          "-ac", "1", "-ar", str(SR), "pipe:1"],
                         capture_output=True, check=True).stdout
    with wave.open(io.BytesIO(raw)) as w:
        return w.readframes(w.getnframes())


async def _edge(text, path, voice):
    words = []
    with open(path, "wb") as f:
        async for ch in edge_tts.Communicate(text, voice, rate=RATE, pitch=PITCH,
                                             boundary="WordBoundary", max_retries=1).stream():
            if ch["type"] == "audio":
                f.write(ch["data"])
            elif ch["type"] == "WordBoundary":
                words.append([ch["text"], ch["offset"] / 1e7, (ch["offset"] + ch["duration"]) / 1e7])
    if not words or os.path.getsize(path) < 2000:
        raise RuntimeError("пустой ответ edge")
    return words


def _prop(text, dur):
    ws = text.split()
    wts = [len(w) + 2 for w in ws]
    tot = sum(wts)
    out, t = [], 0.
    for w, wt in zip(ws, wts):
        d = dur * wt / tot
        out.append([w, t, t + d * .92])
        t += d
    return out


def get_voice(text, idx):
    CACHE.mkdir(parents=True, exist_ok=True)
    mp3, js = CACHE / f"v{idx}.mp3", CACHE / f"v{idx}.json"
    if js.exists() and mp3.exists() and mp3.stat().st_size > 2000:
        return json.loads(js.read_text(encoding="utf-8")), to_pcm(mp3)
    for attempt in range(6):
        try:
            words = asyncio.run(_edge(text, mp3, VOICES[attempt % len(VOICES)]))
            js.write_text(json.dumps(words, ensure_ascii=False), encoding="utf-8")
            return words, to_pcm(mp3)
        except FileNotFoundError:
            raise RuntimeError("ffmpeg не найден")
        except Exception:
            time.sleep(min(40, 2 ** attempt + random.uniform(0, 1.5)))
    raise RuntimeError("edge-tts недоступен: проверь сеть или поставь torch для оффлайна")