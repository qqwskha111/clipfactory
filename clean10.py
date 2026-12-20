# clean10.py — без бейджей, нормальная композиция, все объекты на месте
import py_compile, re, subprocess, sys
from pathlib import Path
try: sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception: pass
ROOT = Path.cwd(); report, problems = [], []
def read(p): return (ROOT / p).read_text(encoding="utf-8")
def patch(p, old, new):
    f = ROOT / p; t = f.read_text(encoding="utf-8")
    if new in t and old not in t: report.append(f"skip   {p}"); return
    if old not in t: problems.append(f"ANCHOR: {p}: {old[:45]!r}"); return
    f.write_text(t.replace(old, new), encoding="utf-8"); report.append(f"patch  {p}")
def refunc(p, start, end, new):
    t = read(p)
    t2 = re.sub(re.escape(start) + r".*?(?=" + re.escape(end) + r")", lambda m: new, t, flags=re.S)
    if t2 == t: problems.append(f"FUNC: {p}: {start}"); return
    (ROOT / p).write_text(t2, encoding="utf-8"); report.append(f"write  {p}")

# 1. никаких технических бейджей
patch("backend/app/services/cartoon/llm.py",
      '        scene.badge = scene.badge or f"СЦЕНА {i + 1}"\n', "")
# 2. композиция: персонажи крупнее на земле, реквизит рядом
patch("backend/app/services/cartoon/llm.py",
      "            else:\n                if a.sprite in CHARS: a.y, a.s = max(a.y, .62), max(a.s, 1.2)",
      "            else:\n                if a.sprite in CHARS: a.y, a.s = .68, 1.5\n                elif a.sprite in (\"flower\", \"gift\", \"money\", \"ball\", \"book\", \"cup\", \"bowl\", \"key\"): a.y, a.s = .80, 1.0")
# 3. гарантия: всё упомянутое в озвучке появляется в кадре
patch("backend/app/services/cartoon/llm.py",
      "        have = {a.id or a.sprite or a.emoji for a in scene.actors}",
      "        for pat, spr in _STORY_SPRITES:\n            if re.search(pat, scene.vo, re.I) and spr not in {a.sprite for a in scene.actors} and len(scene.actors) < 5:\n                if spr == \"lightning\" and not any(e.get(\"type\") == \"strike\" for e in scene.events): continue\n                scene.actors.append(Actor(sprite=spr, id=spr, x=.5, y=.68, s=1.3))\n        for pat, ech in EMOJI_MAP:\n            if re.search(pat, scene.vo, re.I) and ech not in {a.emoji for a in scene.actors} and len(scene.actors) < 5:\n                vs = EMOJI_TO_SPRITE.get(ech)\n                if vs and vs not in {a.sprite for a in scene.actors}:\n                    scene.actors.append(Actor(sprite=vs, id=vs, x=.5, y=.68, s=1.3))\n                elif not vs:\n                    scene.actors.append(Actor(sprite=\"emoji\", emoji=ech, id=ech, x=.5, y=.68, s=1.3))\n        have = {a.id or a.sprite or a.emoji for a in scene.actors}")
# 4. новый _engage: хук из промта, плашки не на лицах, без глагол-стикеров
refunc("backend/app/services/cartoon/llm.py", "def _engage(", "def generate_story(", '''def _engage(sc, prompt):
    from .schema import Scene
    CH = {"cat", "guy", "cake", "rocket", "zombie", "robot"}
    sents = [s.strip() for s in re.split(r"(?<=[.!?])\\s+", prompt.strip()) if s.strip()]
    body = list(sc.scenes)
    if sents and sents[0].lower().startswith("что если") and len(body) > 1:
        hook_src, body = body[0], body[1:]
        hook_vo = hook_src.vo
    else:
        hook_src = body[0]
        hook_vo = f"Что если {sents[0].rstrip('.!?').lower()[:90]}?" if sents else body[0].vo
    hook = Scene.model_validate({
        "bg": list(hook_src.bg), "scene_bg": hook_src.scene_bg, "badge": "",
        "particles": "conf", "punch": .35, "vo": hook_vo,
        "stickers": [{"text": "СМОТРИ ДО КОНЦА", "x": .5, "y": 235, "size": 22, "bg": "#ff5a5a", "fg": "white"}],
        "actors": [a.model_dump() for a in hook_src.actors][:3], "events": []})
    last = body[-1]
    cta = Scene.model_validate({
        "bg": list(VIVID[3]), "scene_bg": "none", "badge": "",
        "particles": "conf", "punch": .3,
        "vo": "Пиши в коментах, что было дальше. И подписывайся, чтобы не пропустить продолжение!",
        "stickers": [{"text": "ПИШИ В КОММЕНТЫ", "x": .5, "y": 300, "size": 26, "bg": "#3ddc84", "fg": "#111"},
                     {"text": "ПОДПИШИСЬ", "x": .5, "y": 830, "size": 22, "bg": "#7c6cff", "fg": "white"}],
        "actors": [a.model_dump() for a in last.actors if (a.sprite in CH or a.state.get("worn"))][:2],
        "events": []})
    for a in list(hook.actors) + list(cta.actors):
        if a.sprite in CH: a.y, a.s = .68, 1.45
        elif a.sprite == "rocket": a.y, a.s = .5, 1.5
    sc.scenes = ([hook] + body + [cta])[:8]
    return sc

''')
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
print("\nГОТОВО. Создай НОВУЮ задачу промтом ниже.")
