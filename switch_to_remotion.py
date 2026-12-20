# switch_to_remotion.py — llm.py заново + переключатель в render_cartoon + no-cache
import py_compile, re, subprocess, sys
from pathlib import Path
try: sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception: pass
ROOT = Path.cwd()

# ========== 1. llm.py ЦЕЛИКОМ (детерминированный, без _direct, без рекурсии) ==========
LLM = r'''import json, httpx, re
from ...config import settings
from .schema import Script, VIVID

def _call(prompt, attempts=2, timeout=120.0):
    last = None
    for a in range(attempts):
        try:
            r = httpx.post(f"{settings.ollama_base_url}/api/generate", timeout=timeout, json={
                "model": settings.ollama_model, "stream": False, "format": "json",
                "options": {"temperature": 0.2, "num_ctx": 8192}, "prompt": prompt})
            r.raise_for_status()
            return r.json().get("response", "{}")
        except Exception as e:
            last = e
    raise RuntimeError(f"LLM недоступна: {last}")

_STORY_SPRITES = [
    (r"молни|удар гром", "lightning"), (r"корон", "crown"), (r"торт|пирог|кекс", "cake"),
    (r"стол", "desk"), (r"робот", "robot"), (r"ракет", "rocket"), (r"кот|кошк", "cat"),
    (r"парень|человек|мальчик|герой|девочк", "guy"), (r"сердц", "heart"), (r"солнц", "sun"),
    (r"лун", "moon"), (r"двер", "door"), (r"окн", "window"), (r"книг", "book"), (r"ключ", "key"),
    (r"машин|авто", "car"), (r"дом|крыш", "house"), (r"дерев|елк|сосн", "tree"),
    (r"облак|туч", "cloud"), (r"часы|будильник", "clock"), (r"телефон|смс", "phone"),
    (r"деньг|купюр|монет", "money"), (r"мяч", "ball"), (r"цветок|ромашк|роза|тюльпан", "flower"),
    (r"подарок|коробк", "gift"), (r"кружк|кофе|чай", "cup"), (r"миск|пицц|бургер", "bowl"),
    (r"бабочк", "butterfly"), (r"птиц", "bird"), (r"рыб", "fish"), (r"собак|п[её]с", "dog"),
    (r"призрак", "ghost"), (r"динозавр", "dino"), (r"планет", "planet"), (r"звезд", "star"),
    (r"снег|снеговик", "snowman"), (r"дожд|зонтик", "umbrella"), (r"радуг", "rainbow"),
    (r"костер|огон|пламя", "fire"), (r"вулкан", "volcano"), (r"мор[ея]|волн", "wave"),
    (r"город|небоскреб|улиц", "building"), (r"ноутбук|компьютер|код", "laptop"),
    (r"труб|чаэс|реактор", "chimney"), (r"лопат", "shovel"), (r"лестниц", "stairs"),
]
_STORY_POS = {"desk": (.5, .78, 1.3), "robot": (.5, .66, 1.45), "rocket": (.5, .5, 1.5),
    "cake": (.5, .72, 1.3), "cat": (.5, .66, 1.4), "guy": (.5, .66, 1.4),
    "lightning": (.5, .12, 1.5), "crown": (.5, .28, 1.1), "flower": (.22, .78, 1.0),
    "tree": (.18, .6, 1.2), "cloud": (.75, .14, 1.1), "sun": (.8, .12, 1.0),
    "moon": (.8, .12, 1.0), "building": (.2, .5, 1.3), "clock": (.8, .25, 1.0),
    "laptop": (.5, .62, 1.1), "phone": (.5, .5, 1.1), "gift": (.78, .78, 1.0),
    "money": (.78, .78, 1.0), "key": (.78, .78, .9), "door": (.8, .55, 1.2),
    "window": (.8, .4, 1.1), "heart": (.5, .25, 1.1), "star": (.5, .2, .8),
    "ball": (.78, .8, .9), "cup": (.78, .76, .9), "bowl": (.78, .78, 1.0),
    "house": (.8, .55, 1.2), "car": (.5, .78, 1.2), "chimney": (.5, .3, 1.5),
    "shovel": (.62, .7, 1.0), "stairs": (.5, .75, 1.4),
    "butterfly": (.6, .3, 1.0), "bird": (.6, .25, 1.0), "fish": (.6, .7, 1.0),
    "dog": (.68, .66, 1.3), "ghost": (.6, .4, 1.2), "dino": (.68, .6, 1.4),
    "planet": (.15, .2, 1.0), "snowman": (.7, .66, 1.2), "umbrella": (.3, .55, 1.0),
    "rainbow": (.5, .15, 1.4), "fire": (.7, .7, 1.0), "volcano": (.5, .5, 1.3),
    "wave": (.5, .8, 1.2)}
_BG = [(r"лес|парк|сад|цветочн", "forest"), (r"космос|звезд|планет|неб", "space"),
    (r"офис|работ|коллег|начальник", "office"), (r"кухн|готов|обед|ужин|чай", "kitchen"),
    (r"ноч|лун|темн", "night"), (r"мор|океан|волн|пляж", "sea"),
    (r"город|улиц|крыш|чаэс|реактор", "town"), (r"лестниц", "room"),
    (r"снег|зим", "snow"), (r"тепловизор|дрон", "thermal")]

def _story_events(sent, sprites):
    ev, low = [], sent.lower()
    tgt = next((s for s in ("cake", "rocket", "robot", "cat", "guy", "chimney") if s in sprites),
               sprites[0] if sprites else "guy")
    if re.search(r"бь[её]т|удар|молни", low) and "lightning" in sprites:
        ev.append({"at": .45, "type": "strike", "from": "lightning", "target": tgt})
    if re.search(r"открыв\w* глаз", low):
        ev.append({"at": .25, "type": "open_eyes", "target": tgt})
    if re.search(r"вста[её]т|ожива|поднима", low):
        ev.append({"at": .5, "type": "stand", "target": tgt})
    if re.search(r"надева|корон", low) and "crown" in sprites:
        ev.append({"at": .45, "type": "wear", "item": "crown", "target": tgt})
    if re.search(r"раст[её]т|вырос|выраст", low):
        ev.append({"at": .3, "type": "grow", "target": tgt})
    if re.search(r"летит|улетает|взлетает|ул[её]т", low) and tgt in sprites:
        ev.append({"at": .3, "type": "move", "target": tgt, "pos": [.5, .15]})
    if re.search(r"прыга", low):
        ev.append({"at": .4, "type": "jump", "target": tgt})
    if re.search(r"исчеза|пропада", low):
        ev.append({"at": .6, "type": "vanish", "target": tgt})
    m = re.search(r"(?:говорит|спрашивает|кричит)[:\s]+[«"]?([^»"!.?]{2,30})", low)
    if m and tgt in sprites:
        ev.append({"at": .55, "type": "talk", "target": tgt, "text": m.group(1).strip().capitalize()})
    return ev

def _story_regex(prompt):
    sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", prompt.strip()) if s.strip()][:6] or [prompt.strip()]
    scenes, persistent = [], {}
    for si, sent in enumerate(sents):
        low = sent.lower()
        bg = "none"
        for pat, b in _BG:
            if re.search(pat, low): bg = b; break
        found = []
        for pat, spr in _STORY_SPRITES:
            if re.search(pat, low) and spr not in found: found.append(spr)
        for spr in persistent:
            if spr not in found and spr in ("cake", "desk", "guy", "cat", "rocket", "robot", "flower", "chimney"):
                found.append(spr)
        events = _story_events(sent, found)
        actors = []
        for spr in found:
            x, y, s = _STORY_POS.get(spr, (.5, .66, 1.1))
            st = dict(persistent.get(spr, {}))
            if spr == "cake": st.setdefault("eyes", "closed")
            if spr == "lightning" and not any(e["type"] == "strike" for e in events): continue
            if spr == "crown" and not any(e["type"] == "wear" for e in events) and not st.get("worn"): st["hidden"] = True
            actors.append({"sprite": spr, "id": spr, "x": x, "y": y, "s": s, "state": st})
        for e in events:
            tgt = e.get("target") or e.get("item")
            if e["type"] == "open_eyes": persistent.setdefault(tgt, {})["eyes"] = "open"
            if e["type"] == "stand": persistent.setdefault(tgt, {})["standing"] = True
            if e["type"] == "wear":
                persistent.setdefault(e["item"], {})["worn"] = True
                persistent.setdefault(tgt, {})["crowned"] = True
            if e["type"] == "vanish": persistent.pop(tgt, None)
        scenes.append({"bg": list(VIVID[si % len(VIVID)]), "scene_bg": bg, "badge": "",
                       "particles": "conf" if bg in ("space", "night", "thermal") else "spark",
                       "vo": sent[:200], "stickers": [], "actors": actors,
                       "events": events, "punch": .3 if any(e["type"] == "strike" for e in events) else None})
    return Script.model_validate({"title": sents[0][:60], "format": "story",
                                  "summary": prompt[:240], "scenes": scenes})

def _fix_refs(sc):
    from .schema import Actor
    CHARS = {"cat", "guy", "cake", "rocket", "zombie", "robot"}
    for scene in sc.scenes:
        keys = {}
        for a in scene.actors:
            for k in (a.id, a.sprite, a.emoji):
                if k: keys.setdefault(k, a.id or a.sprite or a.emoji)
        for e in scene.events:
            for f in ("target", "from", "item"):
                v = e.get(f)
                if v and v in keys: e[f] = keys[v]
            if e.get("type") == "strike":
                tgt = e.get("target") or e.get("to")
                if not tgt or tgt == e.get("from"):
                    alt = next((a for a in scene.actors if a.sprite != "lightning"), None)
                    if alt: e["target"] = alt.id or alt.sprite
        if re.search(r"стол", scene.vo, re.I) and not any(a.sprite == "desk" for a in scene.actors):
            scene.actors.append(Actor(sprite="desk", id="desk", x=.5, y=.78, s=1.3))
        chars = [a for a in scene.actors if a.sprite in CHARS and not a.on and not a.hold]
        if len(chars) > 1:
            xs = [.32, .68, .5, .22, .8]
            for j, a in enumerate(sorted(chars, key=lambda a: a.id or a.sprite)):
                a.x = xs[j % len(xs)]
        props = [a for a in scene.actors if a.sprite not in CHARS and a.sprite != "desk" and not a.on and not a.hold]
        for j, a in enumerate(props):
            a.x = .16 if j % 2 == 0 else .84
            a.s = min(a.s, 1.0)
    return sc

def _engage(sc, prompt):
    from .schema import Scene
    CH = {"cat", "guy", "cake", "rocket", "zombie", "robot"}
    body = list(sc.scenes)
    first, last = body[0], body[-1]
    if first.vo.lower().startswith("что если"):
        hook_src, body = first, body[1:] or [first]
        hook_vo = first.vo
    else:
        hook_src = first
        hook_vo = f"Что если {prompt.strip().rstrip('.!?').lower()[:90]}?"
    hook = Scene.model_validate({
        "bg": list(hook_src.bg), "scene_bg": hook_src.scene_bg, "badge": "",
        "particles": "conf", "punch": .3, "vo": hook_vo,
        "stickers": [{"text": "СМОТРИ ДО КОНЦА", "x": .5, "y": 200, "size": 20, "bg": "#ff5a5a", "fg": "white"}],
        "actors": [a.model_copy(update={"s": min(a.s, 1.15), "y": .72}).model_dump() for a in hook_src.actors if a.sprite in CH][:2],
        "events": []})
    cta = Scene.model_validate({
        "bg": list(VIVID[3]), "scene_bg": "none", "badge": "",
        "particles": "conf", "punch": .3,
        "vo": "А что было дальше? Пиши в коментах — и подписывайся, чтобы не пропустить продолжение!",
        "stickers": [{"text": "ПИШИ В КОММЕНТЫ", "x": .5, "y": 200, "size": 22, "bg": "#3ddc84", "fg": "#111"},
                     {"text": "ПОДПИШИСЬ", "x": .5, "y": 760, "size": 18, "bg": "#7c6cff", "fg": "white"}],
        "actors": [a.model_copy(update={"s": min(a.s, 1.15), "y": .72}).model_dump() for a in last.actors if a.sprite in CH][:2],
        "events": []})
    sc.scenes = ([hook] + body + [cta])[:8]
    return sc

def generate_story(prompt, format="story", bible=None, history=None, episode=None):
    return _engage(_fix_refs(_story_regex(prompt)), prompt)

def generate(prompt, format="what_if", bible=None, history=None, episode=None):
    return generate_story(prompt)

def generate_bible(title, prompt):
    p = (f"Создай библию сериала «{title}» по описанию: {prompt}. Верни ТОЛЬКО JSON: "
         '{"world": str, "characters": [{"name","sprite","pal","role"}], '
         '"palettes": [[hex,hex]], "rules": [str], "arc": str}.')
    txt = _call(p)
    return json.loads(txt[txt.find("{"):txt.rfind("}") + 1])
'''
lp = ROOT / "backend/app/services/cartoon/llm.py"
lp.write_text(LLM, encoding="utf-8")
back = lp.read_text(encoding="utf-8")
assert "_story_regex(prompt) or" not in back and "return _direct(prompt) or _story_regex" not in back, "ЗАПИСЬ НЕ ЧИСТАЯ"
assert "def _direct" not in back, "_direct должен отсутствовать"
print("llm.py: записан и проверен на хосте (рекурсии нет, _direct нет)")

# ========== 2. config.py: cartoon_engine ==========
cf = ROOT / "backend/app/config.py"; ct = cf.read_text(encoding="utf-8")
if "cartoon_engine" not in ct:
    ct = ct.replace("class Settings(BaseSettings):", "class Settings(BaseSettings):\n    cartoon_engine: str = \"remotion\"", 1)
    cf.write_text(ct, encoding="utf-8")
    print("config.py: cartoon_engine=remotion")
else:
    print("config.py: cartoon_engine уже есть")

# ========== 3. renderer.py: переключатель ВНУТРИ render_cartoon ==========
rp = ROOT / "backend/app/services/cartoon/renderer.py"; rt = rp.read_text(encoding="utf-8")
if "remotion_render" not in rt:
    anchor = "    sc = Script.model_validate(script)\n    sc.scenes = enrich(sc.scenes)\n"
    if anchor not in rt:
        anchor = "    sc = Script.model_validate(script)\n"
    inject = anchor + ('    if getattr(settings, "cartoon_engine", "pillow") == "remotion":\n'
                       '        from .remotion import build_spec, render as remotion_render\n'
                       '        spec = build_spec(workdir.name, sc)\n'
                       '        return remotion_render(workdir.name, spec)\n')
    rt = rt.replace(anchor, inject, 1)
    rp.write_text(rt, encoding="utf-8")
    print("renderer.py: переключатель remotion встроен в render_cartoon")
else:
    print("renderer.py: переключатель уже есть")

# ========== 4. docker-compose: env для worker ==========
cp = ROOT / "docker-compose.yml"; cpt = cp.read_text(encoding="utf-8")
if "CARTOON_ENGINE" not in cpt:
    cpt = cpt.replace("      OLLAMA_MODEL: qwen2.5:7b-instruct\n",
                      "      OLLAMA_MODEL: qwen2.5:7b-instruct\n      CARTOON_ENGINE: ${CARTOON_ENGINE:-remotion}\n")
    cp.write_text(cpt, encoding="utf-8")
    print("docker-compose.yml: CARTOON_ENGINE добавлен")
else:
    print("docker-compose.yml: CARTOON_ENGINE уже есть")

for m in ["renderer", "llm", "schema", "sprites", "voice", "remotion", "emoji", "bg", "music"]:
    f = ROOT / f"backend/app/services/cartoon/{m}.py"
    if f.exists(): py_compile.compile(str(f), doraise=True)
py_compile.compile(str(ROOT / "backend/app/config.py"), doraise=True)
print("compile OK")

# ========== 5. no-cache сборка (обычный --build у тебя отдаёт кэш) ==========
print("\nСборка --no-cache (медленно, но честно)…")
r = subprocess.run(["docker", "compose", "build", "--no-cache", "api", "worker"], cwd=ROOT)
if r.returncode != 0:
    print("СБОРКА УПАЛА — пришли вывод выше"); sys.exit(1)
subprocess.run(["docker", "compose", "up", "-d"], cwd=ROOT)

# ========== 6. проверка ВНУТРИ контейнера ==========
print("\nПроверка в контейнере:")
chk = subprocess.run(["docker", "compose", "exec", "-T", "worker", "python", "-c",
    "import inspect\n"
    "from backend.app.config import settings\n"
    "from backend.app.services.cartoon import llm, renderer\n"
    "print('engine:', settings.cartoon_engine)\n"
    "print('recursion gone:', '_story_regex(prompt)' not in inspect.getsource(llm._story_regex))\n"
    "print('remotion hook:', 'remotion_render' in inspect.getsource(renderer.render_cartoon))\n"
    "sc = llm.generate_story('Тебя закинуло на крышу ЧАЭС. У тебя ровно 90 секунд. Внизу разрушенный реактор. Пульс 112. До ближайшей охотницы 3.8 км. Пиши А или Б в комментах.')\n"
    "for s in sc.scenes: print(' ', s.vo[:44], '|', s.scene_bg, '|', [a.sprite for a in s.actors][:4])"],
    cwd=ROOT, capture_output=True, text=True)
print(chk.stdout.strip() or chk.stderr.strip()[-800:])
