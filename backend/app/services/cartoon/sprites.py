import math
from PIL import Image, ImageDraw, ImageFont

SS, OL, SHAKE = 3, "#14142b", (0., 0.)

def load_font(size):
    size = max(1, int(size))
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
              "C:/Windows/Fonts/arialbd.ttf", "arialbd.ttf"):
        try: return ImageFont.truetype(p, size)
        except OSError: pass
    return ImageFont.load_default(size)

TMP = ImageDraw.Draw(Image.new("RGB", (8, 8)))

def soft(im, fn):
    ov = Image.new("RGBA", im.size, (0, 0, 0, 0))
    fn(ImageDraw.Draw(ov))
    im.alpha_composite(ov)

def layer(base, w, h, fn, cx, cy, sc=1., rot=0., sx=None, sy=None):
    if sc <= .02: return
    im = Image.new("RGBA", (int(w * SS), int(h * SS)), (0, 0, 0, 0))
    fn(ImageDraw.Draw(im), im.width, im.height, im)
    sx = sc if sx is None else sx; sy = sc if sy is None else sy
    im = im.resize((max(1, int(w * sx)), max(1, int(h * sy))), Image.LANCZOS)
    if rot: im = im.rotate(rot, expand=True, resample=Image.BICUBIC)
    base.alpha_composite(im, (int(cx + SHAKE[0] - im.width / 2), int(cy + SHAKE[1] - im.height / 2)))

def sticker(base, text, cx, cy, size=32, bg="#ffd23f", fg="#111", sc=1., rot=0., maxw=None):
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


def guy(base, cx, cy, s=1., expr="smile", sc=1., rot=0., blink=False, sx=None, sy=None, pal=None, wave=0.):
    pal = pal or {}
    hood, hood_d = pal.get("hoodie", "#2f7fe0"), pal.get("hoodie_dark", "#1b5cb0")
    skin, hair = pal.get("skin", "#ffd9b3"), pal.get("hair", "#4a2c17")
    def fn(d, W_, H_, im):
        k = W_ / 230; cx, cy = W_ / 2, H_ * .60
        lw = max(2, int(5 * k)); hy = cy - 92 * k
        soft(im, lambda dd: dd.ellipse([cx - 70 * k, cy + 118 * k, cx + 70 * k, cy + 138 * k], fill=(0, 0, 0, 60)))
        d.rounded_rectangle([cx - 20 * k, hy + 30 * k, cx + 20 * k, cy - 10 * k], radius=8 * k, fill=skin, outline=OL, width=lw)
        for dx in (-1, 1):
            d.rounded_rectangle([cx + dx * 10 * k - 14 * k, cy + 95 * k, cx + dx * 10 * k + 14 * k, cy + 126 * k], radius=10 * k, fill="#2b3a67", outline=OL, width=lw)
            d.rounded_rectangle([cx + dx * 12 * k - 20 * k, cy + 118 * k, cx + dx * 12 * k + 20 * k, cy + 134 * k], radius=8 * k, fill="white", outline=OL, width=lw)
        for dx in (-1, 1):
            if dx == 1 and wave > 0:
                ex = cx + 95 * k; ey = cy - 70 * k - 22 * k * abs(math.sin(wave))
            else:
                ey = cy - 95 * k if expr == "happy" else cy + 55 * k
                ex = cx + dx * (80 if expr == "happy" else 78) * k
            d.line([cx + dx * 60 * k, cy - 8 * k, ex, ey], fill=OL, width=int(30 * k))
            d.line([cx + dx * 60 * k, cy - 8 * k, ex, ey], fill=hood, width=int(22 * k))
            d.ellipse([ex - 11 * k, ey - 11 * k, ex + 11 * k, ey + 11 * k], fill=skin, outline=OL, width=lw)
        d.rounded_rectangle([cx - 68 * k, cy - 45 * k, cx + 68 * k, cy + 108 * k], radius=30 * k, fill=hood, outline=OL, width=lw)
        d.rounded_rectangle([cx - 30 * k, cy + 52 * k, cx + 30 * k, cy + 92 * k], radius=12 * k, fill=hood_d, outline=OL, width=max(2, int(4 * k)))
        d.ellipse([cx - 46 * k, hy - 40 * k, cx + 46 * k, hy + 6 * k], fill=hood_d, outline=OL, width=lw)
        for dx in (-52, 52):
            d.ellipse([cx + dx * k - 10 * k, hy - 10 * k, cx + dx * k + 10 * k, hy + 10 * k], fill=skin, outline=OL, width=lw)
        d.ellipse([cx - 52 * k, hy - 52 * k, cx + 52 * k, hy + 52 * k], fill=skin, outline=OL, width=lw)
        for dx in (-34, 34):
            d.ellipse([cx + dx * k - 9 * k, hy + 12 * k, cx + dx * k + 9 * k, hy + 22 * k], fill=(247, 182, 194, 160))
        d.pieslice([cx - 52 * k, hy - 56 * k, cx + 52 * k, hy + 10 * k], 180, 360, fill=hair, outline=OL, width=max(2, int(4 * k)))
        for dx in (-30, 0, 30):
            d.pieslice([cx + dx * k - 16 * k, hy - 30 * k, cx + dx * k + 16 * k, hy - 2 * k], 0, 180, fill=hair)
        for dx in (-22, 22):
            tilt = 6 if expr == "shock" else (-3 if expr == "happy" else 0)
            d.line([cx + dx * k - 10 * k, hy - 22 * k - tilt * k, cx + dx * k + 10 * k, hy - 22 * k + tilt * k], fill=hair, width=max(2, int(4 * k)))
        for dx in (-22, 22):
            if blink or expr == "happy":
                d.arc([cx + dx * k - 11 * k, hy - 12 * k, cx + dx * k + 11 * k, hy + 8 * k], 200, 340, fill=OL, width=max(2, int(4 * k)))
            else:
                er = 16 * k if expr == "shock" else 13 * k
                d.ellipse([cx + dx * k - er, hy - er, cx + dx * k + er, hy + er], fill="white", outline=OL, width=max(2, int(3 * k)))
                d.ellipse([cx + dx * k - 8 * k, hy - 8 * k, cx + dx * k + 8 * k, hy + 8 * k], fill="#3a2a1a")
                d.ellipse([cx + dx * k - 1 * k, hy - 6 * k, cx + dx * k + 4 * k, hy - 1 * k], fill="white")
        if expr == "shock":
            d.ellipse([cx - 11 * k, hy + 20 * k, cx + 11 * k, hy + 42 * k], fill="#7a2020", outline=OL, width=lw)
        elif expr == "happy":
            d.pieslice([cx - 20 * k, hy + 12 * k, cx + 20 * k, hy + 44 * k], 0, 180, fill="#7a2020", outline=OL, width=lw)
        else:
            d.arc([cx - 20 * k, hy + 12 * k, cx + 20 * k, hy + 40 * k], 10, 170, fill=OL, width=max(2, int(4 * k)))
    layer(base, int(230 * s), int(340 * s), fn, cx, cy, sc, rot, sx, sy)

def cat(base, cx, cy, s=1., tie=False, wag=0., sc=1., rot=0., blink=False, pal=None):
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

def phone(base, cx, cy, s, t, chat, sc=1., rot=0., **_):
    def fn(d, W_, H_, im):
        k = W_ / 340; cx, cy = W_ / 2, H_ / 2
        d.rounded_rectangle([cx - 150 * k, cy - 260 * k, cx + 150 * k, cy + 260 * k], radius=34 * k, fill="white", outline=OL, width=max(2, int(6 * k)))
        d.rounded_rectangle([cx - 138 * k, cy - 248 * k, cx + 138 * k, cy + 248 * k], radius=26 * k, fill="#f4f6fb")
        d.rounded_rectangle([cx - 40 * k, cy - 244 * k, cx + 40 * k, cy - 228 * k], radius=8 * k, fill=OL)
        for i, m in enumerate(chat[:3]):
            if t < .25 + i * 1.2: continue
            mine = m.get("who") == "me"; bw, bh = 210 * k, 70 * k
            bx, by = cx + (35 if mine else -35) * k, cy + (-150 + i * 110) * k
            d.rounded_rectangle([bx - bw / 2, by - bh / 2, bx + bw / 2, by + bh / 2], radius=14 * k,
                                fill="#2f7fe0" if mine else "#e8e8ee", outline="#d9dce6", width=max(1, int(2 * k)))
            d.text((bx - bw / 2 + 12 * k, by - 12 * k), m.get("text", "")[:24], font=load_font(max(8, 22 * k)), fill="white" if mine else OL)
    layer(base, int(340 * s), int(560 * s), fn, cx, cy, sc, rot)

def laptop(base, cx, cy, s, t, checks, sc=1., rot=0., **_):
    def fn(d, W_, H_, im):
        k = W_ / 300; cx, cy = W_ / 2, H_ * .6
        d.rectangle([cx - 130 * k, cy + 40 * k, cx + 130 * k, cy + 70 * k], fill="#333", outline=OL, width=max(2, int(4 * k)))
        d.rectangle([cx - 110 * k, cy - 100 * k, cx + 110 * k, cy + 40 * k], fill="#0b1020", outline=OL, width=max(2, int(4 * k)))
        soft(im, lambda dd: dd.rectangle([cx - 104 * k, cy - 94 * k, cx + 104 * k, cy + 34 * k], fill=(30, 60, 90, 25 + int(15 * abs(math.sin(t * 2))))))
        for i, line in enumerate(checks[:3]):
            if t > .6 + i * .8:
                d.text((cx - 90 * k, cy - 75 * k + i * 38 * k), line, font=load_font(26 * k), fill="#59d98c")
    layer(base, int(300 * s), int(220 * s), fn, cx, cy, sc, rot)

def plate(base, cx, cy, s, text, sc=1., rot=0., **_):
    sticker(base, text or "ТАБЛИЧКА", cx, cy, int(24 * s), bg="white", sc=sc, rot=rot)

def bowl(base, cx, cy, s=1., sc=1., rot=0., **_):
    def fn(d, W_, H_, im):
        k = W_ / 120; cx, cy = W_ / 2, H_ / 2
        d.ellipse([cx - 50 * k, cy - 15 * k, cx + 50 * k, cy + 15 * k], fill="#9aa0a6", outline=OL, width=max(2, int(4 * k)))
    layer(base, int(120 * s), int(60 * s), fn, cx, cy, sc, rot)

def cup(base, cx, cy, s, t, sc=1., rot=0., **_):
    def fn(d, W_, H_, im):
        k = W_ / 60; cx, cy = W_ / 2, H_ * .6
        d.rounded_rectangle([cx - 20 * k, cy - 25 * k, cx + 20 * k, cy + 25 * k], radius=6 * k, fill="white", outline=OL, width=max(2, int(3 * k)))
        soft(im, lambda dd: dd.arc([cx - 14 * k, cy - 45 * k + math.sin(t * 3) * 3 * k, cx + 14 * k, cy - 23 * k], 200, 340, fill=(255, 255, 255, 150), width=max(2, int(3 * k))))
    layer(base, int(60 * s), int(90 * s), fn, cx, cy, sc, rot)

def zombie(base, cx, cy, s=1., sc=1., rot=0., **_):
    guy(base, cx, cy, s, expr="shock", sc=sc, rot=rot, pal={"hoodie": "#3a4a3a", "hoodie_dark": "#2a352a", "skin": "#9fbf7f", "hair": "#20251f"})

def building(base, cx, cy, s=1., sc=1., rot=0., **_):
    def fn(d, W_, H_, im):
        k = W_ / 200; cx, cy = W_ / 2, H_ * .5
        d.rectangle([cx - 80 * k, cy - 150 * k, cx + 80 * k, cy + 150 * k], fill="#1b2233", outline=OL, width=max(2, int(4 * k)))
        for r in range(5):
            for c in range(3):
                d.rectangle([cx - 60 * k + c * 45 * k, cy - 130 * k + r * 55 * k, cx - 30 * k + c * 45 * k, cy - 95 * k + r * 55 * k],
                            fill="#ffd23f" if (r * 3 + c) % 4 != 0 else "#0d1220")
    layer(base, int(200 * s), int(320 * s), fn, cx, cy, sc, rot)

def moon(base, cx, cy, s=1., sc=1., rot=0., **_):
    def fn(d, W_, H_, im):
        k = W_ / 120; cx, cy = W_ / 2, H_ / 2
        d.ellipse([cx - 50 * k, cy - 50 * k, cx + 50 * k, cy + 50 * k], fill="#f4f1de", outline=OL, width=max(2, int(4 * k)))
        soft(im, lambda dd: [dd.ellipse([cx + dx * k - r * k, cy + dy * k - r * k, cx + dx * k + r * k, cy + dy * k + r * k], fill=(0, 0, 0, 25)) for dx, dy, r in ((-15, -10, 10), (12, 8, 7), (0, 22, 5))])
    layer(base, int(120 * s), int(120 * s), fn, cx, cy, sc, rot)

def barricade(base, cx, cy, s=1., sc=1., rot=0., **_):
    def fn(d, W_, H_, im):
        k = W_ / 240; cx, cy = W_ / 2, H_ / 2
        for a in (-18, 12):
            d.polygon([(cx - 110 * k, cy + a * k), (cx + 110 * k, cy + (a - 26) * k), (cx + 110 * k, cy + (a - 6) * k), (cx - 110 * k, cy + (a + 20) * k)],
                      fill="#8a5a33", outline=OL, width=max(2, int(3 * k)))
    layer(base, int(240 * s), int(120 * s), fn, cx, cy, sc, rot)

def desk(d, cx, cy, w, h):
    d.ellipse([cx - w / 2 - 10, cy + h + 10, cx + w / 2 + 10, cy + h + 26], fill=(0, 0, 0, 60))
    d.rectangle([cx - w / 2, cy, cx + w / 2, cy + h], fill="#a9743f", outline=OL, width=4)
    d.rectangle([cx - w / 2, cy + h, cx + w / 2, cy + h + 10], fill="#8a5a33", outline=OL, width=3)
    for dx in (-w / 2 + 18, w / 2 - 34):
        d.rectangle([cx + dx, cy + h + 10, cx + dx + 16, cy + h + 60], fill="#7a4a21", outline=OL, width=3)
    d.line([cx - w / 2 + 8, cy + h / 2, cx + w / 2 - 8, cy + h / 2], fill="#8a5a33", width=3)

def tree(base, cx, cy, s=1., sc=1., rot=0., **_):
    def fn(d, W_, H_, im):
        k = W_ / 100; cx, cy = W_ / 2, H_ * .5
        d.rectangle([cx - 8 * k, cy, cx + 8 * k, cy + 50 * k], fill="#8a5a33", outline=OL, width=max(2, int(3 * k)))
        d.polygon([(cx, cy - 50 * k), (cx - 40 * k, cy + 10 * k), (cx + 40 * k, cy + 10 * k)], fill="#2d8a4e", outline=OL, width=max(2, int(3 * k)))
        d.polygon([(cx, cy - 30 * k), (cx - 35 * k, cy + 20 * k), (cx + 35 * k, cy + 20 * k)], fill="#3da55f", outline=OL, width=max(2, int(3 * k)))
    layer(base, int(100 * s), int(120 * s), fn, cx, cy, sc, rot)

def cloud(base, cx, cy, s=1., sc=1., rot=0., **_):
    def fn(d, W_, H_, im):
        k = W_ / 120; cx, cy = W_ / 2, H_ / 2
        d.ellipse([cx - 50 * k, cy - 10 * k, cx + 50 * k, cy + 20 * k], fill="white", outline=OL, width=max(2, int(3 * k)))
        d.ellipse([cx - 30 * k, cy - 20 * k, cx + 10 * k, cy + 10 * k], fill="white", outline=OL, width=max(2, int(3 * k)))
        d.ellipse([cx - 10 * k, cy - 25 * k, cx + 30 * k, cy + 5 * k], fill="white", outline=OL, width=max(2, int(3 * k)))
    layer(base, int(120 * s), int(60 * s), fn, cx, cy, sc, rot)

def car(base, cx, cy, s=1., sc=1., rot=0., **_):
    def fn(d, W_, H_, im):
        k = W_ / 150; cx, cy = W_ / 2, H_ * .6
        d.rounded_rectangle([cx - 60 * k, cy - 20 * k, cx + 60 * k, cy + 20 * k], radius=8 * k, fill="#e74c3c", outline=OL, width=max(2, int(3 * k)))
        d.rounded_rectangle([cx - 40 * k, cy - 35 * k, cx + 20 * k, cy - 15 * k], radius=6 * k, fill="#3498db", outline=OL, width=max(2, int(3 * k)))
        for dx in (-35, 35):
            d.ellipse([cx + dx * k - 12 * k, cy + 15 * k, cx + dx * k + 12 * k, cy + 35 * k], fill="#2c3e50", outline=OL, width=max(2, int(3 * k)))
    layer(base, int(150 * s), int(80 * s), fn, cx, cy, sc, rot)

def house(base, cx, cy, s=1., sc=1., rot=0., **_):
    def fn(d, W_, H_, im):
        k = W_ / 160; cx, cy = W_ / 2, H_ * .5
        d.rectangle([cx - 50 * k, cy - 20 * k, cx + 50 * k, cy + 60 * k], fill="#f39c12", outline=OL, width=max(2, int(3 * k)))
        d.polygon([(cx - 60 * k, cy - 20 * k), (cx, cy - 60 * k), (cx + 60 * k, cy - 20 * k)], fill="#c0392b", outline=OL, width=max(2, int(3 * k)))
        d.rectangle([cx - 15 * k, cy + 10 * k, cx + 15 * k, cy + 60 * k], fill="#8a5a33", outline=OL, width=max(2, int(3 * k)))
        for dx in (-35, 20):
            d.rectangle([cx + dx * k, cy - 10 * k, cx + dx * k + 20 * k, cy + 15 * k], fill="#3498db", outline=OL, width=max(2, int(3 * k)))
    layer(base, int(160 * s), int(140 * s), fn, cx, cy, sc, rot)

def sun(base, cx, cy, s=1., sc=1., rot=0., **_):
    def fn(d, W_, H_, im):
        k = W_ / 100; cx, cy = W_ / 2, H_ / 2
        d.ellipse([cx - 30 * k, cy - 30 * k, cx + 30 * k, cy + 30 * k], fill="#f1c40f", outline=OL, width=max(2, int(3 * k)))
        for i in range(8):
            a = i * math.pi / 4
            d.line([cx + 35 * k * math.cos(a), cy + 35 * k * math.sin(a), cx + 50 * k * math.cos(a), cy + 50 * k * math.sin(a)], fill="#f1c40f", width=max(2, int(4 * k)))
    layer(base, int(100 * s), int(100 * s), fn, cx, cy, sc, rot)

def star(base, cx, cy, s=1., sc=1., rot=0., **_):
    def fn(d, W_, H_, im):
        k = W_ / 80; cx, cy = W_ / 2, H_ / 2
        pts = [(cx + 30 * k * math.cos(i * math.pi / 5 - math.pi / 2), cy + 30 * k * math.sin(i * math.pi / 5 - math.pi / 2)) for i in range(5)]
        pts += [(cx + 12 * k * math.cos(i * math.pi / 5 - math.pi / 2 + math.pi / 5), cy + 12 * k * math.sin(i * math.pi / 5 - math.pi / 2 + math.pi / 5)) for i in range(5)]
        pts.sort(key=lambda p: math.atan2(p[1] - cy, p[0] - cx))
        d.polygon(pts, fill="#f1c40f", outline=OL, width=max(2, int(3 * k)))
    layer(base, int(80 * s), int(80 * s), fn, cx, cy, sc, rot)

def flower(base, cx, cy, s=1., sc=1., rot=0., **_):
    def fn(d, W_, H_, im):
        k = W_ / 80; cx, cy = W_ / 2, H_ * .6
        d.line([cx, cy, cx, cy + 40 * k], fill="#27ae60", width=max(2, int(4 * k)))
        for i in range(5):
            a = i * math.pi * 2 / 5
            d.ellipse([cx + 15 * k * math.cos(a) - 10 * k, cy + 15 * k * math.sin(a) - 10 * k,
                       cx + 15 * k * math.cos(a) + 10 * k, cy + 15 * k * math.sin(a) + 10 * k], fill="#e91e63", outline=OL, width=max(2, int(2 * k)))
        d.ellipse([cx - 8 * k, cy - 8 * k, cx + 8 * k, cy + 8 * k], fill="#f1c40f", outline=OL, width=max(2, int(2 * k)))
    layer(base, int(80 * s), int(100 * s), fn, cx, cy, sc, rot)

def gift(base, cx, cy, s=1., sc=1., rot=0., **_):
    def fn(d, W_, H_, im):
        k = W_ / 100; cx, cy = W_ / 2, H_ * .6
        d.rectangle([cx - 40 * k, cy - 20 * k, cx + 40 * k, cy + 40 * k], fill="#9b59b6", outline=OL, width=max(2, int(3 * k)))
        d.rectangle([cx - 5 * k, cy - 20 * k, cx + 5 * k, cy + 40 * k], fill="#f1c40f", outline=OL, width=max(2, int(2 * k)))
        d.rectangle([cx - 40 * k, cy + 5 * k, cx + 40 * k, cy + 15 * k], fill="#f1c40f", outline=OL, width=max(2, int(2 * k)))
        d.polygon([(cx - 15 * k, cy - 20 * k), (cx, cy - 35 * k), (cx + 15 * k, cy - 20 * k)], fill="#f1c40f", outline=OL, width=max(2, int(2 * k)))
    layer(base, int(100 * s), int(90 * s), fn, cx, cy, sc, rot)

def book(base, cx, cy, s=1., sc=1., rot=0., **_):
    def fn(d, W_, H_, im):
        k = W_ / 100; cx, cy = W_ / 2, H_ * .5
        d.rounded_rectangle([cx - 40 * k, cy - 30 * k, cx + 40 * k, cy + 30 * k], radius=4 * k, fill="#3498db", outline=OL, width=max(2, int(3 * k)))
        d.line([cx, cy - 30 * k, cx, cy + 30 * k], fill=OL, width=max(2, int(3 * k)))
        for i in range(3):
            d.line([cx - 30 * k, cy - 20 * k + i * 15 * k, cx - 10 * k, cy - 20 * k + i * 15 * k], fill="white", width=max(2, int(2 * k)))
    layer(base, int(100 * s), int(80 * s), fn, cx, cy, sc, rot)

def ball(base, cx, cy, s=1., sc=1., rot=0., **_):
    def fn(d, W_, H_, im):
        k = W_ / 80; cx, cy = W_ / 2, H_ / 2
        d.ellipse([cx - 35 * k, cy - 35 * k, cx + 35 * k, cy + 35 * k], fill="#e74c3c", outline=OL, width=max(2, int(3 * k)))
        d.arc([cx - 25 * k, cy - 25 * k, cx + 25 * k, cy + 25 * k], 0, 180, fill="white", width=max(2, int(3 * k)))
    layer(base, int(80 * s), int(80 * s), fn, cx, cy, sc, rot)

def cake(base, cx, cy, s=1., sc=1., rot=0., state=None, **_):
    state = state or {}
    standing = bool(state.get("standing")); eyes = state.get("eyes", "none")
    hh = 140 if standing else 100
    def fn(d, W_, H_, im):
        k = W_ / 120; cx, cy = W_ / 2, H_ * (.52 if standing else .6)
        lw = max(2, int(3 * k))
        if standing:
            for dx in (-22, 22):
                d.line([cx + dx * k, cy + 38 * k, cx + dx * k, cy + 62 * k], fill=OL, width=int(8 * k))
                d.ellipse([cx + dx * k - 10 * k, cy + 58 * k, cx + dx * k + 10 * k, cy + 68 * k], fill="#7a4a21", outline=OL, width=lw)
        d.rounded_rectangle([cx - 50 * k, cy - 10 * k, cx + 50 * k, cy + 40 * k], radius=6 * k, fill="#f39c12", outline=OL, width=lw)
        d.rounded_rectangle([cx - 40 * k, cy - 30 * k, cx + 40 * k, cy - 5 * k], radius=6 * k, fill="#e91e63", outline=OL, width=lw)
        for i in range(3):
            d.line([cx - 20 * k + i * 20 * k, cy - 40 * k, cx - 20 * k + i * 20 * k, cy - 30 * k], fill="#f1c40f", width=max(2, int(3 * k)))
            d.ellipse([cx - 22 * k + i * 20 * k, cy - 45 * k, cx - 18 * k + i * 20 * k, cy - 38 * k], fill="#e74c3c")
        if eyes != "none":
            for dx in (-18, 18):
                if eyes == "closed":
                    d.arc([cx + dx * k - 8 * k, cy - 24 * k, cx + dx * k + 8 * k, cy - 12 * k], 200, 340, fill=OL, width=lw)
                else:
                    d.ellipse([cx + dx * k - 8 * k, cy - 24 * k, cx + dx * k + 8 * k, cy - 8 * k], fill="white", outline=OL, width=lw)
                    d.ellipse([cx + dx * k - 3 * k, cy - 19 * k, cx + dx * k + 3 * k, cy - 13 * k], fill="#3a2a1a")
            d.arc([cx - 12 * k, cy - 8 * k, cx + 12 * k, cy + 6 * k], 10, 170, fill=OL, width=lw)
    layer(base, int(120 * s), int(hh * s), fn, cx, cy, sc, rot)

def crown(base, cx, cy, s=1., sc=1., rot=0., **_):
    def fn(d, W_, H_, im):
        k = W_ / 100; cx, cy = W_ / 2, H_ * .5
        d.polygon([(cx - 40 * k, cy + 20 * k), (cx - 40 * k, cy - 10 * k), (cx - 20 * k, cy + 5 * k),
                   (cx, cy - 20 * k), (cx + 20 * k, cy + 5 * k), (cx + 40 * k, cy - 10 * k), (cx + 40 * k, cy + 20 * k)],
                  fill="#f1c40f", outline=OL, width=max(2, int(3 * k)))
        for dx in (-20, 0, 20):
            d.ellipse([cx + dx * k - 4 * k, cy - 5 * k, cx + dx * k + 4 * k, cy + 5 * k], fill="#e74c3c")
    layer(base, int(100 * s), int(60 * s), fn, cx, cy, sc, rot)

def lightning(base, cx, cy, s=1., sc=1., rot=0., **_):
    def fn(d, W_, H_, im):
        k = W_ / 80; cx, cy = W_ / 2, H_ * .5
        d.polygon([(cx - 10 * k, cy - 40 * k), (cx + 15 * k, cy - 10 * k), (cx + 5 * k, cy - 5 * k),
                   (cx + 20 * k, cy + 30 * k), (cx - 10 * k, cy + 5 * k), (cx, cy), (cx - 15 * k, cy + 25 * k)],
                  fill="#f1c40f", outline=OL, width=max(2, int(3 * k)))
    layer(base, int(80 * s), int(100 * s), fn, cx, cy, sc, rot)

def heart(base, cx, cy, s=1., sc=1., rot=0., **_):
    def fn(d, W_, H_, im):
        k = W_ / 80; cx, cy = W_ / 2, H_ * .5
        d.ellipse([cx - 25 * k, cy - 25 * k, cx, cy], fill="#e74c3c", outline=OL, width=max(2, int(3 * k)))
        d.ellipse([cx, cy - 25 * k, cx + 25 * k, cy], fill="#e74c3c", outline=OL, width=max(2, int(3 * k)))
        d.polygon([(cx - 25 * k, cy - 5 * k), (cx, cy + 30 * k), (cx + 25 * k, cy - 5 * k)], fill="#e74c3c", outline=OL, width=max(2, int(3 * k)))
    layer(base, int(80 * s), int(80 * s), fn, cx, cy, sc, rot)

def clock(base, cx, cy, s=1., sc=1., rot=0., **_):
    def fn(d, W_, H_, im):
        k = W_ / 100; cx, cy = W_ / 2, H_ / 2
        d.ellipse([cx - 40 * k, cy - 40 * k, cx + 40 * k, cy + 40 * k], fill="white", outline=OL, width=max(2, int(3 * k)))
        d.line([cx, cy, cx, cy - 25 * k], fill=OL, width=max(2, int(4 * k)))
        d.line([cx, cy, cx + 20 * k, cy], fill=OL, width=max(2, int(4 * k)))
        d.ellipse([cx - 3 * k, cy - 3 * k, cx + 3 * k, cy + 3 * k], fill=OL)
    layer(base, int(100 * s), int(100 * s), fn, cx, cy, sc, rot)

def money(base, cx, cy, s=1., sc=1., rot=0., **_):
    def fn(d, W_, H_, im):
        k = W_ / 100; cx, cy = W_ / 2, H_ / 2
        d.rounded_rectangle([cx - 45 * k, cy - 25 * k, cx + 45 * k, cy + 25 * k], radius=6 * k, fill="#27ae60", outline=OL, width=max(2, int(3 * k)))
        d.ellipse([cx - 15 * k, cy - 15 * k, cx + 15 * k, cy + 15 * k], fill="#2ecc71", outline=OL, width=max(2, int(2 * k)))
        d.text((cx - 8 * k, cy - 10 * k), "$", font=load_font(20 * k), fill="#1e8449")
    layer(base, int(100 * s), int(60 * s), fn, cx, cy, sc, rot)

def key(base, cx, cy, s=1., sc=1., rot=0., **_):
    def fn(d, W_, H_, im):
        k = W_ / 100; cx, cy = W_ / 2, H_ / 2
        d.ellipse([cx - 30 * k, cy - 15 * k, cx - 10 * k, cy + 15 * k], fill="#f1c40f", outline=OL, width=max(2, int(3 * k)))
        d.rectangle([cx - 10 * k, cy - 5 * k, cx + 40 * k, cy + 5 * k], fill="#f1c40f", outline=OL, width=max(2, int(3 * k)))
        d.rectangle([cx + 25 * k, cy + 5 * k, cx + 35 * k, cy + 15 * k], fill="#f1c40f", outline=OL, width=max(2, int(3 * k)))
    layer(base, int(100 * s), int(40 * s), fn, cx, cy, sc, rot)

def door(base, cx, cy, s=1., sc=1., rot=0., **_):
    def fn(d, W_, H_, im):
        k = W_ / 100; cx, cy = W_ / 2, H_ * .5
        d.rounded_rectangle([cx - 30 * k, cy - 50 * k, cx + 30 * k, cy + 50 * k], radius=4 * k, fill="#8a5a33", outline=OL, width=max(2, int(3 * k)))
        d.ellipse([cx + 15 * k, cy, cx + 22 * k, cy + 8 * k], fill="#f1c40f", outline=OL, width=max(2, int(2 * k)))
    layer(base, int(100 * s), int(120 * s), fn, cx, cy, sc, rot)

def window(base, cx, cy, s=1., sc=1., rot=0., **_):
    def fn(d, W_, H_, im):
        k = W_ / 100; cx, cy = W_ / 2, H_ / 2
        d.rounded_rectangle([cx - 40 * k, cy - 40 * k, cx + 40 * k, cy + 40 * k], radius=4 * k, fill="#3498db", outline=OL, width=max(2, int(3 * k)))
        d.line([cx, cy - 40 * k, cx, cy + 40 * k], fill=OL, width=max(2, int(3 * k)))
        d.line([cx - 40 * k, cy, cx + 40 * k, cy], fill=OL, width=max(2, int(3 * k)))
    layer(base, int(100 * s), int(100 * s), fn, cx, cy, sc, rot)
def rocket(base, cx, cy, s=1., sc=1., rot=0., **_):
    def fn(d, W_, H_, im):
        k = W_ / 120; cx, cy = W_ / 2, H_ * .5
        lw = max(2, int(3 * k))
        d.polygon([(cx, cy - 55 * k), (cx + 22 * k, cy - 10 * k), (cx + 22 * k, cy + 30 * k), (cx - 22 * k, cy + 30 * k), (cx - 22 * k, cy - 10 * k)], fill="#e8eaf6", outline=OL, width=lw)
        d.polygon([(cx, cy - 55 * k), (cx + 22 * k, cy - 10 * k), (cx - 22 * k, cy - 10 * k)], fill="#ff5a5a", outline=OL, width=lw)
        d.ellipse([cx - 10 * k, cy - 8 * k, cx + 10 * k, cy + 12 * k], fill="#7fd4ff", outline=OL, width=lw)
        d.polygon([(cx - 22 * k, cy + 10 * k), (cx - 40 * k, cy + 40 * k), (cx - 22 * k, cy + 30 * k)], fill="#ff5a5a", outline=OL, width=lw)
        d.polygon([(cx + 22 * k, cy + 10 * k), (cx + 40 * k, cy + 40 * k), (cx + 22 * k, cy + 30 * k)], fill="#ff5a5a", outline=OL, width=lw)
        d.polygon([(cx - 12 * k, cy + 30 * k), (cx, cy + 52 * k), (cx + 12 * k, cy + 30 * k)], fill="#ffb347", outline=OL, width=lw)
    layer(base, int(120 * s), int(120 * s), fn, cx, cy, sc, rot)

def chat_panel(base, cx, cy, s=1., t=0., sc=1., rot=0., **_):
    def fn(d, W_, H_, im):
        k = W_ / 340; cx, cy = W_ / 2, H_ / 2
        d.rounded_rectangle([cx - 160 * k, cy - 200 * k, cx + 160 * k, cy + 200 * k], radius=18 * k, fill="#faf9f5", outline=OL, width=max(2, int(4 * k)))
        d.text((cx - 140 * k, cy - 180 * k), "Claude", font=load_font(26 * k), fill="#c15f3c")
        d.line([cx - 140 * k, cy - 150 * k, cx + 140 * k, cy - 150 * k], fill="#ddd", width=max(1, int(2 * k)))
        if t > .4:
            d.rounded_rectangle([cx - 60 * k, cy - 130 * k, cx + 140 * k, cy - 70 * k], radius=10 * k, fill="#dbe7fb", outline=OL, width=max(1, int(2 * k)))
            d.text((cx - 50 * k, cy - 115 * k), "Напиши сценарий…", font=load_font(18 * k), fill="#222")
        if t > 1.2:
            d.rounded_rectangle([cx - 140 * k, cy - 50 * k, cx + 60 * k, cy + 120 * k], radius=10 * k, fill="white", outline=OL, width=max(1, int(2 * k)))
            for i, ln in enumerate(["Завязка:", "Поворот:", "Концовка:"]):
                if t > 1.4 + i * .5:
                    d.text((cx - 130 * k, cy - 40 * k + i * 45 * k), ln, font=load_font(18 * k), fill="#7c6cff")
        d.rounded_rectangle([cx - 140 * k, cy + 150 * k, cx + 140 * k, cy + 185 * k], radius=12 * k, fill="white", outline=OL, width=max(1, int(2 * k)))
    layer(base, int(340 * s), int(420 * s), fn, cx, cy, sc, rot)

def code_panel(base, cx, cy, s=1., t=0., sc=1., rot=0., **_):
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

def wave_panel(base, cx, cy, s=1., t=0., sc=1., rot=0., **_):
    def fn(d, W_, H_, im):
        k = W_ / 340; cx, cy = W_ / 2, H_ / 2
        d.rounded_rectangle([cx - 160 * k, cy - 160 * k, cx + 160 * k, cy + 160 * k], radius=16 * k, fill="#171b30", outline=OL, width=max(2, int(3 * k)))
        d.text((cx - 140 * k, cy - 140 * k), "ElevenLabs", font=load_font(22 * k), fill="white")
        d.rounded_rectangle([cx - 90 * k, cy - 60 * k, cx + 90 * k, cy - 20 * k], radius=20 * k, fill="#3ddc84")
        d.text((cx, cy - 40 * k), "ГОТОВО", font=load_font(18 * k), fill="white", anchor="mm")
        import random as _r
        r = _r.Random(5)
        for i in range(24):
            h = (10 + 30 * abs(math.sin(t * 3 + i * .7))) * k
            x = cx - 140 * k + i * 12 * k
            d.rounded_rectangle([x, cy + 40 * k - h, x + 6 * k, cy + 40 * k + h], radius=3 * k, fill="#7fd4ff")
    layer(base, int(340 * s), int(340 * s), fn, cx, cy, sc, rot)

def phonecard(base, cx, cy, s=1., sc=1., rot=6., **_):
    def fn(d, W_, H_, im):
        k = W_ / 200; cx, cy = W_ / 2, H_ / 2
        soft(im, lambda dd: dd.rounded_rectangle([cx - 88 * k + 6, cy - 168 * k + 8, cx + 88 * k + 6, cy + 168 * k + 8], radius=24 * k, fill=(0, 0, 0, 90)))
        d.rounded_rectangle([cx - 90 * k, cy - 170 * k, cx + 90 * k, cy + 170 * k], radius=24 * k, fill="#111", outline=OL, width=max(2, int(3 * k)))
        d.rounded_rectangle([cx - 80 * k, cy - 160 * k, cx + 80 * k, cy + 160 * k], radius=16 * k, fill="#ffd76a")
        for i in range(0, 16, 2):
            a0, a1 = i * math.tau / 16, (i + 1) * math.tau / 16
            d.polygon([(cx, cy), (cx + 300 * k * math.cos(a0), cy + 300 * k * math.sin(a0)), (cx + 300 * k * math.cos(a1), cy + 300 * k * math.sin(a1))], fill="#f6b93b")
        d.rounded_rectangle([cx - 24 * k, cy - 165 * k, cx + 24 * k, cy - 155 * k], radius=6 * k, fill="#111")
    layer(base, int(200 * s), int(360 * s), fn, cx, cy, sc, rot)

def sticker_rich(base, text, cx, cy, size=28, sc=1., rot=0.):
    words = text.split()
    accent = {len(words) - 1}
    f = load_font(size)
    tw = sum(TMP.textlength(w + " ", font=f) for w in words)
    w, h = int(tw + 70), int(size * 2.2 + 30)
    def fn(d, W_, H_, im):
        k = W_ / (tw + 70)
        bw, bh = (tw + 40) * k, size * 1.9 * k
        x0, y0 = (W_ - bw) / 2, (H_ - bh) / 2
        soft(im, lambda dd: dd.rounded_rectangle([x0 + 5 * k, y0 + 7 * k, x0 + bw + 5 * k, y0 + bh + 7 * k], radius=bh / 2, fill=(0, 0, 0, 90)))
        d.rounded_rectangle([x0, y0, x0 + bw, y0 + bh], radius=bh / 2, fill="#ffd23f", outline=OL, width=max(2, int(4 * k)))
        x = x0 + 20 * k
        for i, wd in enumerate(words):
            col = "#d03434" if i in accent else "#111"
            d.text((x, H_ / 2), wd, font=load_font(size * k), fill=col, anchor="lm")
            x += TMP.textlength(wd + " ", font=f) * k
    layer(base, w, h, fn, cx, cy, sc, rot)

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
