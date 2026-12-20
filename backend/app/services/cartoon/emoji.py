import glob
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont

def _candidates():
    paths = ["C:/Windows/Fonts/seguiemj.ttf", "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf",
             "/usr/share/fonts/noto/NotoColorEmoji.ttf", "/System/Library/Fonts/Apple Color Emoji.ttc",
             "/System/Library/Fonts/AppleColorEmoji.ttf"]
    paths += glob.glob("/usr/share/fonts/**/*[Ee]moji*.tt[fc]", recursive=True)
    paths += glob.glob("/usr/local/share/fonts/**/*[Ee]moji*.tt[fc]", recursive=True)
    return paths

@lru_cache(maxsize=1)
def _font():
    for p in _candidates():
        for size in (109, 128, 160, 64):
            try: return ImageFont.truetype(p, size)
            except OSError: continue
    return None

@lru_cache(maxsize=512)
def emoji_image(ch):
    f = _font()
    if not f: return None
    for color in (True, False):
        im = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
        try: ImageDraw.Draw(im).text((128, 128), ch, font=f, anchor="mm", embedded_color=color)
        except Exception: continue
        bb = im.getbbox()
        if bb: return im.crop(bb)
    return None

def emoji_sprite(base, cx, cy, s, ch, sc=1., rot=0.):
    im = emoji_image(ch)
    if im is None: return False
    h = max(8, int(120 * s * sc)); w = max(8, int(im.width * h / im.height))
    im = im.resize((w, h), Image.LANCZOS)
    if rot: im = im.rotate(rot, expand=True, resample=Image.BICUBIC)
    base.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))
    return True
