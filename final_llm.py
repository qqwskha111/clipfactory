# final_llm.py — структурная правка llm.py + no-cache rebuild + честная проверка
import py_compile, re, subprocess, sys
from pathlib import Path
ROOT = Path.cwd()
p = ROOT / "backend/app/services/cartoon/llm.py"
t = p.read_text(encoding="utf-8")
changed = []
# 1. robot в _STORY_SPRITES (вставка сразу после открытия списка)
if not re.search(r'_STORY_SPRITES = \[\s*\n\s*\(r"робот"', t):
    t = re.sub(r'(_STORY_SPRITES = \[\n)', lambda m: m.group(1) + '    (r"робот", "robot"),\n', t, count=1)
    changed.append("_STORY_SPRITES += robot")
# 2. 🚀/🤖 в EMOJI_TO_SPRITE (до первой закрывающей скобки словаря)
def add_emoji(m):
    body = m.group(0)
    add = ""
    if '"🚀"' not in body: add += ', "🚀": "rocket"'
    if '"🤖"' not in body: add += ', "🤖": "robot"'
    return body[:-1] + add + "}" if add else body
t2 = re.sub(r"EMOJI_TO_SPRITE = \{[^}]*\}", add_emoji, t, count=1, flags=re.S)
if t2 != t: t = t2; changed.append("EMOJI_TO_SPRITE += 🚀🤖")
# 3. CHARS + robot
t = re.sub(r'CHARS = \{([^}]*)\}', lambda m: m.group(0) if '"robot"' in m.group(1) else 'CHARS = {' + m.group(1).rstrip() + ', "robot"}', t, count=1)
if changed: p.write_text(t, encoding="utf-8")
py_compile.compile(str(p), doraise=True)
print("llm.py:", "; ".join(changed) or "без изменений", "| compile OK")
print("\nСборка БЕЗ кэша (2-4 мин)…")
subprocess.run(["docker", "compose", "build", "--no-cache"], cwd=ROOT, check=True)
subprocess.run(["docker", "compose", "up", "-d"], cwd=ROOT, check=True)
print("\nЧестная проверка в контейнере:")
r = subprocess.run(["docker", "compose", "exec", "-T", "worker", "python", "-c",
    "from backend.app.services.cartoon import llm as l, sprites as s\n"
    "print('robot sprite:', any(sp == 'robot' for _, sp in l._STORY_SPRITES))\n"
    "print('emoji 🚀:', l.EMOJI_TO_SPRITE.get('🚀'), '| 🤖:', l.EMOJI_TO_SPRITE.get('🤖'))\n"
    "print('fn robot:', hasattr(s, 'robot'))\n"
    "import inspect; print('CHARS robot:', 'robot' in inspect.getsource(l._fix_refs)); print('engage:', hasattr(l, '_engage'))"],
    cwd=ROOT, capture_output=True, text=True)
print(r.stdout.strip() or r.stderr.strip()[-600:])
