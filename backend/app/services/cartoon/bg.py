import random

def _stars(d, W, H, n=40, seed=7):
    r = random.Random(seed)
    for i in range(n):
        x, y, s = r.uniform(0, W), r.uniform(0, H * .7), r.uniform(2, 5)
        d.ellipse([x - s, y - s, x + s, y + s], fill="#ffffff")

def draw_scene(d, kind, W, H, t):
    if kind == "night":
        d.rectangle([0, 0, W, H], fill="#141a3a"); _stars(d, W, H)
        d.ellipse([W * .72, H * .1, W * .72 + 120, H * .1 + 120], fill="#f4f1de")
    elif kind == "space":
        d.rectangle([0, 0, W, H], fill="#0b0d24"); _stars(d, W, H, 70)
        d.ellipse([W * .1, H * .55, W * .1 + 260, H * .55 + 260], fill="#7c4dff")
        d.ellipse([W * .75, H * .2, W * .75 + 90, H * .2 + 90], fill="#ff8a4d")
    elif kind == "kitchen":
        d.rectangle([0, 0, W, H], fill="#ffe9c7")
        d.rectangle([0, H * .62, W, H * .66], fill="#8a5a33")
        d.rectangle([0, H * .66, W, H], fill="#b07a45")
        for i in range(4):
            d.rectangle([W * (.08 + i * .24), H * .68, W * (.08 + i * .24) + W * .18, H * .9], fill="#d9a066", outline="#8a5a33", width=4)
        d.rectangle([W * .62, H * .12, W * .9, H * .34], fill="#bfe3ff", outline="#8a5a33", width=6)
    elif kind == "street":
        d.rectangle([0, 0, W, H * .55], fill="#9fd0ff")
        for i in range(5):
            h = H * (.2 + (i * 37 % 17) / 60)
            d.rectangle([W * i * .2, H * .55 - h, W * i * .2 + W * .16, H * .55], fill="#5a6b8c")
        d.rectangle([0, H * .55, W, H * .62], fill="#9aa0a6")
        d.rectangle([0, H * .62, W, H], fill="#3d4451")
        for i in range(6):
            d.rectangle([W * i * .18, H * .8, W * i * .18 + W * .08, H * .82], fill="#ffd23f")
    elif kind == "forest":
        d.rectangle([0, 0, W, H * .6], fill="#bfe8ff")
        d.rectangle([0, H * .6, W, H], fill="#3da55f")
        for i in range(4):
            x = W * (.1 + i * .25)
            d.rectangle([x, H * .42, x + 26, H * .62], fill="#8a5a33")
            d.polygon([(x + 13, H * .24), (x - 40, H * .46), (x + 66, H * .46)], fill="#2d8a4e")
    elif kind == "sea":
        d.rectangle([0, 0, W, H * .5], fill="#ffe29a")
        d.ellipse([W * .42, H * .34, W * .42 + 140, H * .34 + 140], fill="#ffb347")
        d.rectangle([0, H * .5, W, H], fill="#2a7fd4")
        for i in range(5):
            y = H * (.55 + i * .09)
            d.arc([0, y, W, y + 40], 0, 180, fill="#bfe3ff", width=6)
    elif kind == "office":
        d.rectangle([0, 0, W, H * .78], fill="#dfe6f0")
        d.rectangle([0, H * .78, W, H], fill="#6d4526")
        d.rectangle([0, H * .76, W, H * .78], fill="#8a5a33")
        d.rectangle([W * .08, H * .18, W * .34, H * .40], fill="#bfe3ff", outline="#5a6b8c", width=6)
        d.line([W * .21, H * .18, W * .21, H * .40], fill="#5a6b8c", width=4)
        d.line([W * .08, H * .29, W * .34, H * .29], fill="#5a6b8c", width=4)
        d.ellipse([W * .78, H * .68, W * .86, H * .78], fill="#3da55f")
        d.rectangle([W * .79, H * .78, W * .85, H * .84], fill="#c15f3c")
    else:
        d.rectangle([0, 0, W, H], fill="#8f7ff0")
