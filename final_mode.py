# final_mode.py — строго по промту, стикеры в кадр, LLM-режиссёр off по умолчанию
import py_compile, re, subprocess, sys
from pathlib import Path
try: sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception: pass
ROOT = Path.cwd(); report, problems = [], []
def rd(p): return (ROOT / p).read_text(encoding="utf-8")
def wr(p, t): (ROOT / p).write_text(t, encoding="utf-8"); report.append(f"write  {p}")
def patch(p, old, new):
    t = rd(p)
    if new in t and old not in t: report.append(f"skip   {p}"); return
    if old not in t: problems.append(f"ANCHOR: {p}: {old[:40]!r}"); return
    wr(p, t.replace(old, new))
def swap_func(p, sig, new):
    t = rd(p)
    t2 = re.sub(re.escape(sig) + r".*?(?=\ndef |\Z)", lambda m: new, t, count=1, flags=re.S)
    if t2 == t: problems.append(f"FUNC: {p}: {sig}"); return
    wr(p, t2)

# ---------- schema: стикеры короткие и не больше 2 ----------
patch("backend/app/services/cartoon/schema.py", 'return _s(v, "!", 40).upper()', 'return _s(v, "!", 18).upper()')
patch("backend/app/services/cartoon/schema.py",
      "def _stk(cls, v):\n        return v if isinstance(v, list) else []",
      "def _stk(cls, v):\n        return (v if isinstance(v, list) else [])[:2]")

# ---------- sprites: стикер подгоняется под ширину ----------
swap_func("backend/app/services/cartoon/sprites.py", "def sticker(", '''def sticker(base, text, cx, cy, size=32, bg="#ffd23f", fg="#111", sc=1., rot=0., maxw=None):
    if maxw:
        while size > 10 and TMP.textlength(text, font=load_font(int(size))) > maxw - 70:
            size -= 2
    tw = TMP.textlength(text, font=load_font(int(size)))
    w, h = int(tw + 70), int(size * 1.7 + 40)
    def fn(d, W_, H_, im):
        k = W_ / (tw + 70)
        bw, bh = (tw + 36) * k, size * 1.7 * k
        x0, y0 = (W_ - bw) / 2, (H_ - bh) / 2 - 3 * k
        soft(im, lambda dd: dd.rounded_rectangle([x0 + 5 * k, y0 + 7 * k, x0 + bw + 5 * k, y0 + bh + 7 * k], radius=bh / 2, fill=(0, 0, 0, 90)))
        d.rounded_rectangle([x0, y0, x0 + bw, y0 + bh], radius=bh / 2, fill=bg, outline=OL, width=max(2, int(4 * k)))
        d.text((W_ / 2, H_ / 2 - 3 * k), text, font=load_font(size * k), fill=fg, anchor="mm")
    layer(base, w, h, fn, cx, cy, sc, rot)

''')

# ---------- renderer: передаём maxw ----------
patch("backend/app/services/cartoon/renderer.py",
      "sp.sticker(base, st.text, st.x * W, min(sy, H - 220 * H / 960), max(14, int(st.size * W / 540)), st.bg, st.fg,",
      "sp.sticker(base, st.text, st.x * W, min(sy, H - 220 * H / 960), max(14, int(st.size * W / 540)), st.bg, st.fg, maxw=W - 24,")
patch("backend/app/services/cartoon/renderer.py",
      'sp.sticker(base, btxt, bx * W, by * H, max(12, int(16 * W / 540)), bg="white", fg="#111")',
      'sp.sticker(base, btxt, bx * W, by * H, max(12, int(16 * W / 540)), bg="white", fg="#111", maxw=W - 24)')

# ---------- llm: import os, _story_regex с фонами, generate_story по промту ----------
patch("backend/app/services/cartoon/llm.py", "import json, httpx, re", "import json, httpx, re, os")
swap_func("backend/app/services/cartoon/llm.py", "def _story_regex(", '''def _story_regex(prompt):
    from .schema import Script, VIVID
    BG = [(r"лес|дерев|парк|сад", "forest"), (r"космос|звезд|планет|ракет|неб", "space"),
          (r"офис|работ|коллег|начальник", "office"), (r"кухн|готов|обед|ужин", "kitchen"),
          (r"ноч|лун|темн", "night"), (r"мор|океан|волн|пляж", "sea"), (r"город|улиц", "street")]
    sents = [s.strip() for s in re.split(r"(?<=[.!?])\\s+", prompt.strip()) if s.strip()][:6] or [prompt.strip()]
    scenes, persistent = [], {}
    for si, sent in enumerate(sents):
        low = sent.lower()
        bg = "none"
        for pat, b in BG:
            if re.search(pat, low): bg = b; break
        found = []
        for pat, spr in _STORY_SPRITES:
            if re.search(pat, low) and spr not in found: found.append(spr)
        for pat, ech in EMOJI_MAP:
            if re.search(pat, low) and len(found) < 5 and ech not in found:
                vs = EMOJI_TO_SPRITE.get(ech)
                if vs and vs not in found: found.append(vs)
                elif not vs: found.append(ech)
        for spr in persistent:
            if spr not in found and spr in ("cake", "desk", "guy", "cat", "rocket", "robot"):
                found.append(spr)
        events = _story_events(sent, found)
        actors = []
        for spr in found:
            x, y, s = _STORY_POS.get(spr, (.5, .5, 1.0))
            st = dict(persistent.get(spr, {}))
            if spr == "cake": st.setdefault("eyes", "closed")
            if spr == "lightning" and not any(e["type"] == "strike" for e in events): continue
            if spr == "crown" and not any(e["type"] == "wear" for e in events) and not st.get("worn"): st["hidden"] = True
            if len(spr) <= 4 and not spr.isascii():
                actors.append({"sprite": "emoji", "emoji": spr, "id": spr, "x": x, "y": y, "s": s, "state": st}); continue
            actors.append({"sprite": spr, "id": spr, "x": x, "y": y, "s": s, "state": st})
        for e in events:
            tgt = e.get("target") or e.get("to")
            if e["type"] == "open_eyes": persistent.setdefault(tgt, {})["eyes"] = "open"
            if e["type"] == "stand": persistent.setdefault(tgt, {})["standing"] = True
            if e["type"] == "wear":
                persistent.setdefault(e["item"], {})["worn"] = True
                persistent.setdefault(tgt, {})["crowned"] = True
        scenes.append({"bg": list(VIVID[si % len(VIVID)]), "scene_bg": bg, "badge": "",
                       "particles": "conf" if bg in ("space", "night") else "spark",
                       "vo": sent[:200], "stickers": [], "actors": actors,
                       "events": events, "punch": .3 if any(e["type"] == "strike" for e in events) else None})
    return Script.model_validate({"title": sents[0][:60], "format": "story",
                                  "summary": prompt[:240], "scenes": scenes})

''')
swap_func("backend/app/services/cartoon/llm.py", "def generate_story(", '''def generate_story(prompt, format="story", bible=None, history=None, episode=None):
    sc = _story_regex(prompt)
    if os.getenv("CARTOON_DIRECTOR") == "1":
        try:
            d = _direct(prompt)
            if d and len(d.scenes) >= len(sc.scenes) and len(sc.scenes) <= 2:
                sc = d
        except Exception as e:
            print(f"[LLM] director пропущен: {e}")
    return _engage(_fix_refs(sc), prompt)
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
print("\nГОТОВО.")
