# viral10.py — робот, разведение персонажей, звук, хук+CTA+активность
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
def append_if(p, marker, code):
    t = read(p)
    if marker in t: report.append(f"skip   {p} ({marker[:20]})"); return
    (ROOT / p).write_text(t + code, encoding="utf-8"); report.append(f"append {p}")

# --- робот-спрайт ---
append_if("backend/app/services/cartoon/sprites.py", "def robot(", '''
def robot(base, cx, cy, s=1., sc=1., rot=0., **_):
    def fn(d, W_, H_, im):
        k = W_ / 200; cx, cy = W_ / 2, H_ * .55
        lw = max(2, int(4 * k))
        d.line([cx, cy - 95 * k, cx, cy - 75 * k], fill=OL, width=int(6 * k))
        d.ellipse([cx - 8 * k, cy - 108 * k, cx + 8 * k, cy - 92 * k], fill="#ff5a5a", outline=OL, width=lw)
        d.rounded_rectangle([cx - 45 * k, cy - 78 * k, cx + 45 * k, cy - 18 * k], radius=12 * k, fill="#b8c4d0", outline=OL, width=lw)
        for dx in (-18, 18):
            d.ellipse([cx + dx * k - 10 * k, cy - 60 * k, cx + dx * k + 10 * k, cy - 40 * k], fill="#7fd4ff", outline=OL, width=lw)
        d.rounded_rectangle([cx - 55 * k, cy - 12 * k, cx + 55 * k, cy + 60 * k], radius=14 * k, fill="#8fa3b8", outline=OL, width=lw)
        d.rounded_rectangle([cx - 20 * k, cy + 8 * k, cx + 20 * k, cy + 40 * k], radius=6 * k, fill="#ffd23f", outline=OL, width=lw)
        for dx in (-1, 1):
            d.line([cx + dx * 55 * k, cy, cx + dx * 78 * k, cy + 34 * k], fill=OL, width=int(14 * k))
            d.line([cx + dx * 55 * k, cy, cx + dx * 78 * k, cy + 34 * k], fill="#8fa3b8", width=int(9 * k))
            d.ellipse([cx + dx * 78 * k - 8 * k, cy + 28 * k, cx + dx * 78 * k + 8 * k, cy + 44 * k], fill="#b8c4d0", outline=OL, width=lw)
        for dx in (-24, 24):
            d.rectangle([cx + dx * k - 8 * k, cy + 60 * k, cx + dx * k + 8 * k, cy + 82 * k], fill="#5a6b8c", outline=OL, width=lw)
    layer(base, int(200 * s), int(220 * s), fn, cx, cy, sc, rot)
''')
patch("backend/app/services/cartoon/schema.py", "rocket    — ракета;                               x .5, y .5, s 1\n",
      "rocket    — ракета;                               x .5, y .5, s 1\nrobot     — робот;                                x .5, y .6, s 1\n")
patch("backend/app/services/cartoon/renderer.py", '"rocket": sp.rocket, "chat": sp.chat_panel, "code": sp.code_panel,',
      '"rocket": sp.rocket, "robot": sp.robot, "chat": sp.chat_panel, "code": sp.code_panel,')
patch("backend/app/services/cartoon/llm.py", '    (r"ракет", "rocket"), (r"молни|гром", "lightning"),',
      '    (r"робот", "robot"), (r"ракет", "rocket"), (r"молни|гром", "lightning"),')
patch("backend/app/services/cartoon/llm.py", '"🚀": "rocket"}', '"🚀": "rocket", "🤖": "robot"}')
patch("backend/app/services/cartoon/llm.py", 'CHARS = {"cat", "guy", "cake", "rocket", "zombie"}',
      'CHARS = {"cat", "guy", "cake", "rocket", "zombie", "robot"}')
# --- разведение персонажей + цветок не на голове ---
patch("backend/app/services/cartoon/llm.py", "        bg = scene.scene_bg\n        for a in scene.actors:",
      "        bg = scene.scene_bg\n        for a in scene.actors:\n            if a.sprite in (\"flower\", \"gift\", \"money\", \"ball\", \"book\", \"cup\", \"bowl\", \"key\") and a.on:\n                a.on = \"\"; a.y = .80\n        for a in scene.actors:")
patch("backend/app/services/cartoon/llm.py", "        if re.search(r\"стол\", scene.vo, re.I) and bg in",
      "        chars = [a for a in scene.actors if a.sprite in CHARS and not a.on and not a.hold]\n        if len(chars) > 1:\n            xs = [.32, .68, .5, .22, .8]\n            for j, a in enumerate(sorted(chars, key=lambda a: a.id or a.sprite)):\n                a.x = xs[j % len(xs)]\n        if re.search(r\"стол\", scene.vo, re.I) and bg in")
# --- звук: фейды, тише whoosh, мягче старт ---
patch("backend/app/services/cartoon/renderer.py",
      "    from .music import bed\n    b = bed(total)\n    if len(b) < len(audio): b = np.pad(b, (0, len(audio) - len(b)))\n    else: b = b[:len(audio)]\n    audio = np.clip(audio + b * .6, -1, 1)",
      "    from .music import bed\n    b = bed(total)\n    if len(b) < len(audio): b = np.pad(b, (0, len(audio) - len(b)))\n    else: b = b[:len(audio)]\n    fade = np.ones(len(audio), np.float32)\n    fi, fo = int(1.2 * SR), int(.8 * SR)\n    fade[:fi] = np.linspace(0, 1, fi)\n    if len(audio) > fo: fade[-fo:] = np.linspace(1, 0, fo)\n    audio = np.clip(audio * np.clip(1 - .5 * (fade < 1) * (1 - fade), .5, 1) + b * .35 * fade, -1, 1)")
patch("backend/app/services/cartoon/renderer.py", "(np.random.randn(n) * np.exp(-t * 14) * .3).astype(np.float32)",
      "(np.random.randn(n) * np.exp(-t * 14) * .16).astype(np.float32)")
# --- viral-обвязка: хук + CTA + активность ---
patch("backend/app/services/cartoon/llm.py",
      "    return _fix_refs(_direct(prompt) or _story_regex(prompt))",
      "    return _engage(_fix_refs(_direct(prompt) or _story_regex(prompt)), prompt)")
append_if("backend/app/services/cartoon/llm.py", "def _engage(", '''
def _engage(sc, prompt):
    from .schema import Scene, Sticker
    CH = {"cat", "guy", "cake", "rocket", "zombie", "robot"}
    first, last = sc.scenes[0], sc.scenes[-1]
    hook = Scene.model_validate({
        "bg": list(first.bg), "scene_bg": first.scene_bg, "badge": "ХУК",
        "particles": "conf", "punch": .35,
        "vo": f"Что если {prompt.strip().rstrip('.!?').lower()[:90]}?",
        "stickers": [{"text": "СМОТРИ ДО КОНЦА", "x": .5, "y": 300, "size": 28, "bg": "#ff5a5a", "fg": "white"}],
        "actors": [a.model_dump() for a in first.actors][:3], "events": []})
    cta = Scene.model_validate({
        "bg": list(VIVID[3]), "scene_bg": "none", "badge": "ФИНАЛ",
        "particles": "conf", "punch": .3,
        "vo": "Пиши в коментах, что было дальше. И подписывайся, чтобы не пропустить продолжение!",
        "stickers": [{"text": "ПИШИ В КОММЕНТЫ", "x": .5, "y": 330, "size": 28, "bg": "#3ddc84", "fg": "#111"},
                     {"text": "ПОДПИШИСЬ", "x": .5, "y": 430, "size": 24, "bg": "#7c6cff", "fg": "white"}],
        "actors": [a.model_dump() for a in last.actors if (a.sprite in CH or a.state.get("worn"))][:2],
        "events": []})
    sc.scenes = [hook] + list(sc.scenes) + [cta]
    sc.scenes = sc.scenes[:8]
    for s in sc.scenes[1:-1]:
        if not s.stickers:
            ws = re.findall(r"[а-яёА-ЯЁ]{5,}", s.vo)
            word = (max(ws, key=len) if ws else "ВАУ")[:14]
            s.stickers.append(Sticker(text=word.upper(), x=.78, y=250, size=22, bg="#ffd23f", fg="#111"))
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
print("\nГОТОВО. Создай НОВУЮ задачу — хук и CTA добавятся сами.")
