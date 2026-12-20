# polish_remotion.py — emoji-шрифт, компактный пульс, ПОРОГ
import subprocess, sys
from pathlib import Path
try: sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception: pass
ROOT = Path.cwd()

df = ROOT / "renderer/Dockerfile"; t = df.read_text(encoding="utf-8")
if "fonts-noto-color-emoji" not in t:
    t = t.replace("chromium fonts-dejavu-core", "chromium fonts-dejavu-core fonts-noto-color-emoji")
    df.write_text(t, encoding="utf-8"); print("patch  renderer/Dockerfile: emoji font")

h = ROOT / "renderer/src/components/HUD.tsx"; t = h.read_text(encoding="utf-8")
t = t.replace("ПОРГ", "ПОРОГ")
# компактная пульс-панель: меньше, полупрозрачная, не тонет в центре
t = t.replace('width: W * 0.84, height: H * 0.34, border: "4px solid #3ddc84", borderRadius: 20, background: "rgba(8,14,18,.92)", textAlign: "center" as const, padding: 20',
              'width: W * 0.72, height: H * 0.26, border: "4px solid #3ddc84", borderRadius: 20, background: "rgba(8,14,18,.72)", textAlign: "center" as const, padding: 16')
t = t.replace('fontSize: 150, lineHeight: "150px"', 'fontSize: 120, lineHeight: "120px"')
t = t.replace('top: H * 0.34, transform: "translateX(-50%)"', 'top: H * 0.30, transform: "translateX(-50%)"')
h.write_text(t, encoding="utf-8"); print("patch  HUD.tsx: compact pulse + ПОРОГ")

print("\nПересобираю renderer…")
r = subprocess.run(["docker", "compose", "build", "renderer"], cwd=ROOT)
if r.returncode != 0: sys.exit(1)
subprocess.run(["docker", "compose", "up", "-d", "renderer"], cwd=ROOT)
print("\nЖду 20 сек пока сервер поднимется…")
import time; time.sleep(20)
r = subprocess.run(["curl.exe", "-s", "-X", "POST", "http://localhost:3001/render",
                    "-H", "Content-Type: application/json", "--data", "@renderer/sample.json"],
                   cwd=ROOT, capture_output=True, text=True)
print("render:", r.stdout.strip()[:200] or r.stderr.strip()[:200])
subprocess.run(["curl.exe", "-s", "-o", "test1.mp4", "http://localhost:3001/file/test1"], cwd=ROOT)
print("Скачал test1.mp4 — открой: Invoke-Item test1.mp4")
