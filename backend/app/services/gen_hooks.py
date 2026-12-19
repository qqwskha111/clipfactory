import math, subprocess
from pathlib import Path
from PIL import Image, ImageDraw
import colorsys

W, H = 1080, 1080
FPS = 30
DUR = 12
OUT = Path("/app/storage/hooks")


def hsv(h, s=1.0, v=1.0):
    return tuple(int(c * 255) for c in colorsys.hsv_to_rgb(h % 1.0, s, v))


def render_orbit(d, t):
    cx, cy = W / 2, H / 2
    rc = 60
    d.ellipse([cx - rc, cy - rc, cx + rc, cy + rc], fill=hsv(0.12))
    for i in range(6):
        rr = 120 + i * 70
        start = (t * 360 + i * 40) % 360
        d.arc([cx - rr, cy - rr, cx + rr, cy + rr], start, start + 270, fill=hsv(0.3 + i * 0.1), width=4)
        ang = math.radians(start + 270)
        bx, by = cx + rr * math.cos(ang), cy + rr * math.sin(ang)
        br = 18
        d.ellipse([bx - br, by - br, bx + br, by + br], fill=hsv(0.5 + i * 0.08))


def render_pulse(d, t):
    cx, cy = W / 2, H / 2
    for i in range(10):
        rr = 80 + i * 45 + 25 * math.sin(2 * math.pi * (t + i / 10))
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=hsv(0.55 + i * 0.03), width=6)


def render_spiral(d, t):
    cx, cy = W / 2, H / 2
    pts = []
    for s in range(400):
        a = 2 * math.pi * 5 * (s / 400) + 2 * math.pi * t
        r = (s / 400) * (W * 0.45)
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    for i in range(1, len(pts)):
        d.line([pts[i - 1], pts[i]], fill=hsv(0.05 + i / len(pts) * 0.5), width=8)


def render_wave(d, t):
    for i in range(12):
        y0 = (i + 0.5) * H / 12
        pts = [(x, y0 + 30 * math.sin(2 * math.pi * (x / W * 3 + t + i * 0.1))) for x in range(0, W, 10)]
        d.line(pts, fill=hsv(0.6 + i * 0.02), width=5)


def render_dots(d, t):
    for i in range(14):
        for j in range(14):
            x, y = (i + 0.5) * W / 14, (j + 0.5) * H / 14
            dist = math.hypot(i - 7, j - 7)
            r = max(2, 6 + 10 * math.sin(2 * math.pi * (t - dist * 0.08)))
            d.ellipse([x - r, y - r, x + r, y + r], fill=hsv(0.3 + dist * 0.02))


def render_rings(d, t):
    cx, cy = W / 2, H / 2
    for i in range(8):
        rr = 100 + i * 55
        gap = 30 + 20 * math.sin(2 * math.pi * t + i)
        start = (t * 180 + i * 30) % 360
        d.arc([cx - rr, cy - rr, cx + rr, cy + rr], start, start + 360 - gap, fill=hsv(0.1 + i * 0.06), width=10)


PATTERNS = {
    "orbit": render_orbit,
    "pulse": render_pulse,
    "spiral": render_spiral,
    "wave": render_wave,
    "dots": render_dots,
    "rings": render_rings,
}


def make(name, fn):
    total = FPS * DUR
    proc = subprocess.Popen(
        ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
         "-r", str(FPS), "-i", "-", "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p",
         "-preset", "ultrafast", "-crf", "23", str(OUT / f"{name}.mp4")],
        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for f in range(total):
        img = Image.new("RGB", (W, H), (8, 8, 14))
        fn(ImageDraw.Draw(img), f / total)
        proc.stdin.write(img.tobytes())
    proc.stdin.close()
    proc.wait()
    print("done", name)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for name, fn in PATTERNS.items():
        make(name, fn)
    print("ALL HOOKS GENERATED")
