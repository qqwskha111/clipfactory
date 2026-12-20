# proto10.py — верстка как в прототипе: чистый голос, никаких бейджей, стикеры по зонам
import py_compile, re, subprocess, sys
from pathlib import Path
try: sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception: pass
ROOT = Path.cwd(); report, problems = [], []
def rd(p): return (ROOT / p).read_text(encoding="utf-8")
def wr(p, t): (ROOT / p).write_text(t, encoding="utf-8"); report.append(f"write  {p}")
def patch(p, old, new):
    f = ROOT / p; t = rd(p)
    if new in t and old not in t: report.append(f"skip   {p}"); return
    if old not in t: problems.append(f"ANCHOR: {p}: {old[:45]!r}"); return
    f.write_text(t.replace(old, new), encoding="utf-8"); report.append(f"patch  {p}")
def refunc(p, start, end, new):
    t = rd(p)
    t2 = re.sub(re.escape(start) + r".*?(?=" + re.escape(end) + r")", lambda m: new, t, flags=re.S)
    if t2 == t: problems.append(f"FUNC: {p}: {start}"); return
    wr(p, t2)

# 1. Голос: одна реплика целиком, +10% (как в прототипе), без чанков и пауз
p = ROOT / "backend/app/services/cartoon/voice.py"; t = rd(p)
t = t.split("def get_voice(")[0] + '''def get_voice(text, idx, voice=None):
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
'''
wr(p, t)

# 2. Рендер: бейджей нет, стикеры в верх/низ зоны, пузырь над головой
patch("backend/app/services/cartoon/renderer.py",
      '                if scene.badge:\n                    sp.sticker(base, scene.badge.upper()[:24], W / 2, 175 * H / 960, max(12, int(16 * W / 540)), bg="#222", fg="#ffd23f")\n', "")
patch("backend/app/services/cartoon/renderer.py",
      "                    sy = st.y * H / 960.0 + i * 110 * (H / 960.0)",
      "                    sy = ((200 + i * 95) if st.y < 480 else (760 - i * 95)) * H / 960.0")
patch("backend/app/services/cartoon/renderer.py",
      "bubbles.append((actors[tgt].x + o.get(\"dx\", 0), max(.12, actors[tgt].y - .18), str(e.get(\"text\", \"\"))[:40]))",
      "bubbles.append((actors[tgt].x + o.get(\"dx\", 0), max(.10, actors[tgt].y - .30), str(e.get(\"text\", \"\"))[:40]))")

# 3. llm: чистый _engage (без бейджей/глагол-стикеров) + реквизит по краям
refunc("backend/app/services/cartoon/llm.py", "def _engage(", "def generate_story(", '''def _engage(sc, prompt):
    from .schema import Scene, VIVID
    CH = {"cat", "guy", "cake", "rocket", "zombie", "robot"}
    body = list(sc.scenes)
    first, last = body[0], body[-1]
    hook_vo = first.vo if first.vo.lower().startswith("что если") else f"Что если {prompt.strip().rstrip('.!?').lower()[:90]}?"
    hook = Scene.model_validate({
        "bg": list(first.bg), "scene_bg": first.scene_bg, "particles": "conf", "punch": .3,
        "vo": hook_vo, "badge": "",
        "stickers": [{"text": "СМОТРИ ДО КОНЦА", "x": .5, "y": 200, "size": 20, "bg": "#ff5a5a", "fg": "white"}],
        "actors": [a.model_copy(update={"s": min(a.s, 1.15), "y": .72}).model_dump() for a in first.actors if a.sprite in CH or a.emoji][:2],
        "events": []})
    cta = Scene.model_validate({
        "bg": list(VIVID[3]), "scene_bg": "none", "particles": "conf", "punch": .3, "badge": "",
        "vo": "А что было дальше? Пиши в коментах — и подписывайся, чтобы не пропустить продолжение!",
        "stickers": [{"text": "ПИШИ В КОММЕНТЫ", "x": .5, "y": 200, "size": 24, "bg": "#3ddc84", "fg": "#111"},
                     {"text": "ПОДПИШИСЬ", "x": .5, "y": 760, "size": 20, "bg": "#7c6cff", "fg": "white"}],
        "actors": [a.model_copy(update={"s": min(a.s, 1.15), "y": .72}).model_dump() for a in last.actors if a.sprite in CH][:2],
        "events": []})
    sc.scenes = ([hook] + body + [cta])[:8]
    return sc

''')
patch("backend/app/services/cartoon/llm.py",
      '        if re.search(r"стол", scene.vo, re.I) and bg in',
      '        others = [a for a in scene.actors if a.sprite not in CHARS and not a.on and not a.hold and a.sprite != "desk"]\n        if chars and others:\n            for j, a in enumerate(others):\n                a.x = .15 if j % 2 == 0 else .85\n                a.s = min(a.s, 1.0)\n        if re.search(r"стол", scene.vo, re.I) and bg in')

print("\n".join(report))
for m in ["renderer", "llm", "schema", "sprites", "voice", "emoji", "bg", "music"]:
    try: py_compile.compile(str(ROOT / f"backend/app/services/cartoon/{m}.py"), doraise=True)
    except py_compile.PyCompileError as e:
        print(f"COMPILE FAIL {m}: {e}"); sys.exit(1)
print("compile OK")
if problems:
    print("\nWARNING:\n" + "\n".join(problems)); sys.exit(1)
print("\nПересобираю…")
subprocess.run(["docker", "compose", "up", "-d", "--build"], cwd=ROOT)
print("\nГОТОВО. Создай НОВУЮ задачу.")
