# polish10.py — раскладка, непрерывность, субтитры, спрайты, фон
import py_compile, re, subprocess, sys
from pathlib import Path
try: sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception: pass
ROOT = Path.cwd(); report, problems = [], []
def read(p): return (ROOT / p).read_text(encoding="utf-8")
def write(p, t): (ROOT / p).write_text(t, encoding="utf-8"); report.append(f"write  {p}")
def patch(p, old, new):
    f = ROOT / p; t = f.read_text(encoding="utf-8")
    if new in t and old not in t: report.append(f"skip   {p}"); return
    if old not in t: problems.append(f"ANCHOR: {p}: {old[:45]!r}"); return
    f.write_text(t.replace(old, new), encoding="utf-8"); report.append(f"patch  {p}")
def refunc(p, start, end, new):
    t = read(p)
    t2 = re.sub(re.escape(start) + r".*?(?=" + re.escape(end) + r")", lambda m: new, t, flags=re.S)
    if t2 == t: problems.append(f"FUNC: {p}: {start}"); return
    write(p, t2)

# 1. painter's algorithm
patch("backend/app/services/cartoon/renderer.py",
      "                for i, a in enumerate(scene.actors):",
      "                for i, a in enumerate(sorted(scene.actors, key=lambda aa: aa.y)):")
# 2. молния сверху в верхушку цели
patch("backend/app/services/cartoon/renderer.py",
      '                if p < 1:\n                    O(src)["dy"] = (actors[tgt].y - .12 - actors[src].y) * p\n                    O(src)["dx"] = (actors[tgt].x - actors[src].x) * p',
      '                if p < 1:\n                    O(src)["dy"] = ((actors[tgt].y - .12 * actors[tgt].s) - .05 - actors[src].y) * p\n                    O(src)["dx"] = (actors[tgt].x - actors[src].x) * p')
# 3. субтитры по ширине
refunc("backend/app/services/cartoon/renderer.py", "def _subs(", "def _sfx(", '''def _subs(d, words, lines, t, T, W, H):
    idx = next((i for i, w in enumerate(words) if w[1] <= t <= w[2] + .12), None)
    if idx is None: idx = max((i for i, w in enumerate(words) if w[1] <= t), default=-1)
    if idx < 0: return
    row = [i for i, l in enumerate(lines) if l == lines[idx] and i <= idx]
    text = " ".join(words[i][0] for i in row)
    size = 40 * W / 540
    while size > 20 and sp.TMP.textlength(text, font=sp.load_font(int(size))) > W - 24:
        size -= 2
    f0 = sp.load_font(int(size))
    x = (W - sp.TMP.textlength(text, font=f0)) / 2
    ybase = H - int(150 * H / 960)
    for i in row:
        p = max(0., 1 - (t - words[i][1]) / .22) if i == idx else 0
        d.text((x, ybase - int(14 * p * H / 960)), words[i][0], font=sp.load_font(int(size * (1 + .4 * p))),
               fill="#ffd23f" if i == idx else "white", stroke_width=max(4, int(6 * W / 540)), stroke_fill="#111")
        x += sp.TMP.textlength(words[i][0] + " ", font=f0)

''')
# 4. нормальный стол
refunc("backend/app/services/cartoon/sprites.py", "def desk(", "def tree(", '''def desk(d, cx, cy, w, h):
    d.ellipse([cx - w / 2 - 10, cy + h + 10, cx + w / 2 + 10, cy + h + 26], fill=(0, 0, 0, 60))
    d.rectangle([cx - w / 2, cy, cx + w / 2, cy + h], fill="#a9743f", outline=OL, width=4)
    d.rectangle([cx - w / 2, cy + h, cx + w / 2, cy + h + 10], fill="#8a5a33", outline=OL, width=3)
    for dx in (-w / 2 + 18, w / 2 - 34):
        d.rectangle([cx + dx, cy + h + 10, cx + dx + 16, cy + h + 60], fill="#7a4a21", outline=OL, width=3)
    d.line([cx - w / 2 + 8, cy + h / 2, cx + w / 2 - 8, cy + h / 2], fill="#8a5a33", width=3)

''')
# 5. хвост кота прикреплён
refunc("backend/app/services/cartoon/sprites.py", "def cat(", "def phone(", '''def cat(base, cx, cy, s=1., tie=False, wag=0., sc=1., rot=0., blink=False, pal=None):
    pal = pal or {}; fur = pal.get("fur", "#f09a3e")
    def fn(d, W_, H_, im):
        k = W_ / 230; cx, cy = W_ / 2, H_ * .62
        lw = max(2, int(5 * k)); hx, hy = cx, cy - 46 * k
        d.ellipse([cx - 44 * k, cy - 18 * k, cx + 44 * k, cy + 58 * k], fill=fur, outline=OL, width=lw)
        pts = [(cx + 34 * k, cy + 30 * k), (cx + 78 * k, cy + 18 * k + wag * k), (cx + 88 * k, cy - 22 * k + wag * 1.6 * k)]
        d.line(pts, fill=OL, width=int(16 * k), joint="curve")
        d.line(pts, fill=fur, width=int(10 * k), joint="curve")
        d.ellipse([cx - 44 * k, cy - 18 * k, cx + 44 * k, cy + 58 * k], fill=fur, outline=OL, width=lw)
        for dx in (-18, 18):
            d.ellipse([cx + dx * k - 12 * k, cy + 44 * k, cx + dx * k + 12 * k, cy + 60 * k], fill="#ffd9b3", outline=OL, width=max(2, int(3 * k)))
        for dx in (-1, 1):
            d.polygon([(hx + dx * 12 * k, hy - 26 * k), (hx + dx * 34 * k, hy - 46 * k), (hx + dx * 30 * k, hy - 12 * k)], fill=fur, outline=OL, width=max(2, int(4 * k)))
            d.polygon([(hx + dx * 18 * k, hy - 26 * k), (hx + dx * 29 * k, hy - 38 * k), (hx + dx * 27 * k, hy - 18 * k)], fill="#f7b6c2")
        d.ellipse([hx - 36 * k, hy - 32 * k, hx + 36 * k, hy + 32 * k], fill=fur, outline=OL, width=lw)
        for dx in (-14, 14):
            if blink:
                d.line([hx + dx * k - 6 * k, hy - 6 * k, hx + dx * k + 6 * k, hy - 6 * k], fill=OL, width=max(2, int(3 * k)))
            else:
                d.ellipse([hx + dx * k - 7 * k, hy - 13 * k, hx + dx * k + 7 * k, hy + 1 * k], fill="#3f7d3a", outline=OL, width=max(2, int(2 * k)))
                d.ellipse([hx + dx * k - 2 * k, hy - 10 * k, hx + dx * k + 2 * k, hy - 2 * k], fill=OL)
        d.polygon([(hx - 5 * k, hy + 4 * k), (hx + 5 * k, hy + 4 * k), (hx, hy + 10 * k)], fill="#d05a6a")
        if tie:
            d.polygon([(hx, hy + 30 * k), (hx - 10 * k, hy + 44 * k), (hx, hy + 70 * k), (hx + 10 * k, hy + 44 * k)], fill="#d03434", outline=OL, width=max(2, int(3 * k)))
    layer(base, int(230 * s), int(210 * s), fn, cx, cy, sc, rot)

''')
# 6. офис: пол ниже, окно, растение
patch("backend/app/services/cartoon/bg.py",
      '    elif kind == "office":\n        d.rectangle([0, 0, W, H], fill="#dfe6f0")\n        d.rectangle([0, H * .64, W, H * .68], fill="#8a5a33")\n        d.rectangle([0, H * .68, W, H], fill="#6d4526")\n        d.rectangle([W * .3, H * .4, W * .62, H * .62], fill="#111", outline="#333", width=6)\n        d.rectangle([W * .34, H * .44, W * .58, H * .58], fill="#2a6fd4")',
      '    elif kind == "office":\n        d.rectangle([0, 0, W, H * .78], fill="#dfe6f0")\n        d.rectangle([0, H * .78, W, H], fill="#6d4526")\n        d.rectangle([0, H * .76, W, H * .78], fill="#8a5a33")\n        d.rectangle([W * .08, H * .18, W * .34, H * .40], fill="#bfe3ff", outline="#5a6b8c", width=6)\n        d.line([W * .21, H * .18, W * .21, H * .40], fill="#5a6b8c", width=4)\n        d.line([W * .08, H * .29, W * .34, H * .29], fill="#5a6b8c", width=4)\n        d.ellipse([W * .78, H * .68, W * .86, H * .78], fill="#3da55f")\n        d.rectangle([W * .79, H * .78, W * .85, H * .84], fill="#c15f3c")')
# 7. непрерывность + раскладка + масштабы
refunc("backend/app/services/cartoon/llm.py", "def _fix_refs(", "def generate_story(", '''def _fix_refs(sc):
    from .schema import Actor
    CHARS = {"cat", "guy", "cake", "rocket", "zombie"}
    seen = {}
    for i, scene in enumerate(sc.scenes):
        scene.badge = scene.badge or f"СЦЕНА {i + 1}"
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
        have = {a.id or a.sprite or a.emoji for a in scene.actors}
        for aid, adump in list(seen.items()):
            if aid not in have and not any(e.get("type") == "vanish" and e.get("target") == aid for e in scene.events):
                scene.actors.append(Actor(**adump))
        for a in scene.actors:
            key = a.id or a.sprite or a.emoji
            if a.sprite in CHARS or a.state.get("worn"):
                seen.setdefault(key, a.model_dump())
        for e in scene.events:
            if e.get("type") == "vanish":
                seen.pop(e.get("target"), None)
        bg = scene.scene_bg
        for a in scene.actors:
            if bg in ("office", "kitchen"):
                if a.sprite == "desk": a.y, a.s = .80, 1.3
                elif a.sprite in ("laptop", "code", "chat", "wave"): a.y, a.s = .60, 1.15
                elif a.sprite in CHARS: a.y, a.s = .74, 1.25
                elif a.sprite in ("money", "gift", "cup", "bowl", "book", "key"): a.y, a.s = .72, .9
            elif bg in ("space", "night"):
                if a.sprite == "rocket": a.y, a.s = .45, 1.6
                elif a.sprite in CHARS: a.y, a.s = .62, 1.35
            else:
                if a.sprite in CHARS: a.y, a.s = max(a.y, .62), max(a.s, 1.2)
        if re.search(r"стол", scene.vo, re.I) and bg in ("office", "kitchen", "none") and not any(a.sprite == "desk" for a in scene.actors):
            scene.actors.append(Actor(sprite="desk", id="desk", x=.5, y=.80, s=1.3))
    return sc

''')
print("\n".join(report))
for m in ["renderer", "llm", "schema", "sprites", "voice", "emoji", "bg", "music"]:
    try:
        py_compile.compile(str(ROOT / f"backend/app/services/cartoon/{m}.py"), doraise=True)
    except py_compile.PyCompileError as e:
        print(f"COMPILE FAIL {m}: {e}"); sys.exit(1)
print("compile OK (все модули)")
if problems:
    print("\nWARNING:\n" + "\n".join(problems)); sys.exit(1)
print("\nПересобираю…")
subprocess.run(["docker", "compose", "up", "-d", "--build"], cwd=ROOT)
print("\nГОТОВО. Создай НОВУЮ задачу тем же промтом (старый сценарий в retry без раскладки).")
