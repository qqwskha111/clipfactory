# repair_sprites.py — code_panel с корректными кавычками + gate + rebuild
import py_compile, re, subprocess, sys
from pathlib import Path
try: sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception: pass
ROOT = Path.cwd()
p = ROOT / "backend/app/services/cartoon/sprites.py"
t = p.read_text(encoding="utf-8")
clean = '''def code_panel(base, cx, cy, s=1., t=0., sc=1., rot=0., **_):
    lines = [('hero(x, y, { expr: "shock" })', "#61afef"), ('cat(x, y, { expr: "judge" })', "#e5c07b"),
             ('phone(bankScreen("$1 000 000 000"))', "#98c379"), ("moneyRain(t)", "#c678dd"),
             ("subtitles(words)", "#56b6c2"), ('music() + sfx("ka-ching")', "#abb2bf")]
    def fn(d, W_, H_, im):
        k = W_ / 360; cx, cy = W_ / 2, H_ / 2
        d.rounded_rectangle([cx - 175 * k, cy - 130 * k, cx + 175 * k, cy + 130 * k], radius=14 * k, fill="#101426", outline=OL, width=max(2, int(3 * k)))
        for i, (txt, col) in enumerate(lines):
            if t > .3 + i * .45:
                d.text((cx - 160 * k, cy - 110 * k + i * 40 * k), txt, font=load_font(17 * k), fill=col)
    layer(base, int(360 * s), int(280 * s), fn, cx, cy, sc, rot)

'''
t2 = re.sub(re.escape("def code_panel(") + r".*?(?=" + re.escape("def wave_panel(") + r")", lambda m: clean, t, flags=re.S)
if t2 == t:
    print("FUNC code_panel не найдена — пришли мне sprites.py вокруг строки 400."); sys.exit(1)
p.write_text(t2, encoding="utf-8")
print("write  sprites.py (code_panel перезаписан)")
for m in ["renderer", "llm", "schema", "sprites", "voice", "emoji", "bg", "music"]:
    f = ROOT / f"backend/app/services/cartoon/{m}.py"
    try:
        py_compile.compile(str(f), doraise=True)
        print(f"compile OK  {m}")
    except py_compile.PyCompileError as e:
        print(f"COMPILE FAIL {m}: {e}")
        sys.exit(1)
print("\nПересобираю…")
r = subprocess.run(["docker", "compose", "up", "-d", "--build"], cwd=ROOT)
if r.returncode != 0:
    print("Сборка не прошла — пришли вывод."); sys.exit(1)
chk = subprocess.run(["docker", "compose", "exec", "-T", "worker", "python", "-c",
                      "from backend.app.services.cartoon import renderer, llm, schema, sprites, voice, emoji, bg, music; "
                      "f=emoji._font(); print('IMPORT OK; emoji font:', getattr(f,'path',None))"],
                     cwd=ROOT, capture_output=True, text=True)
print(chk.stdout.strip() or chk.stderr.strip()[-800:])
print("\nГОТОВО. Создай НОВУЮ задачу с промтом про кота-программиста и ракету.")
