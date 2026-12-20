import math, random, re, subprocess, time, wave
import numpy as np
from PIL import Image, ImageDraw
from . import sprites as sp
from . import bg as bgd
from . import emoji as em
from . import bg as bgd
from . import emoji as em
from .voice import get_voice, SR, FFMPEG
from .schema import Script, Actor, Bubble
from ...config import settings


def c01(x): return max(0., min(1., x))


def out_back(x):
    x = c01(x); c = 1.70158
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2


def pop(t, t0, dur=.35): return 0. if t < t0 else out_back((t - t0) / dur)


# ---------- детерминированные позиции и размеры по типу спрайта ----------
SPRITE_Y = {
    "sun": .2, "moon": .2, "star": .18, "cloud": .16, "lightning": .28, "crown": .24, "heart": .26,
    "building": .5, "house": .55, "door": .55, "window": .5, "tree": .55, "car": .72,
    "guy": .62, "cat": .70, "zombie": .66, "phone": .45, "laptop": .55,
    "bowl": .78, "cup": .78, "plate": .78, "desk": .68, "cake": .80, "gift": .78,
    "book": .78, "ball": .80, "money": .78, "key": .78, "clock": .3, "barricade": .72,
}
SPRITE_S = {
    "guy": 1.15, "cat": 1.0, "zombie": 1.1, "building": 1.2, "house": 1.2, "door": 1.15,
    "window": 1.1, "tree": 1.25, "car": 1.2, "desk": 1.1,
    "cake": 1.0, "bowl": 0.9, "cup": 0.85, "plate": 0.9, "gift": 0.95, "book": 0.9,
    "ball": 0.85, "money": 0.95, "key": 0.8, "clock": 0.9, "crown": 0.9, "heart": 0.95,
    "lightning": 1.3, "sun": 1.0, "moon": 0.95, "star": 0.8, "cloud": 1.1, "phone": 1.0,
    "laptop": 1.0, "barricade": 1.1,
}

KEYWORD_SPRITES = [
    (r"телефон|сообщен|чат|мессенджер|смс|notification|уведомл", "phone"),
    (r"ноутбук|компьютер|код|отчет|презентац|встреч", "laptop"),
    (r"пицц|еда|коф|завтрак|обед|ужин|голод|холодильник|миска|корм", "bowl"),
    (r"кот|кошк|мурлы|шерсть", "cat"),
    (r"зомби|апокалипсис|монстр|живой мертв", "zombie"),
    (r"город|здание|улиц|небоскреб", "building"),
    (r"ночь|луна|луной|темнот", "moon"),
    (r"баррикад|укрыт|защит", "barricade"),
    (r"дерево|лес|парк|ветк", "tree"),
    (r"облак|небо|туч|ветер", "cloud"),
    (r"машин|авто|езди|дорог|трасс", "car"),
    (r"дом|квартир|жилищ|крыш", "house"),
    (r"солнц|день|свет|жар|тепл", "sun"),
    (r"звезд|космос|сиян", "star"),
    (r"цветок|роза|тюльпан|сад|клумб", "flower"),
    (r"подарок|презент|коробк|сюрприз", "gift"),
    (r"книг|чтен|страниц|роман|учебник", "book"),
    (r"мяч|игр|футбол|баскетбол|спорт", "ball"),
    (r"торт|праздник|свеч|день рожден", "cake"),
    (r"корон|король|королев|принцесс|царь", "crown"),
    (r"молни|гром|удар|искр|электрич", "lightning"),
    (r"сердц|любовь|роман|чувств|страст", "heart"),
    (r"часы|врем|минут|секунд|тик", "clock"),
    (r"деньг|зарплат|купюр|монет|доллар|рубл", "money"),
    (r"ключ|открыв|замок", "key"),
    (r"дверь|вход|выход|проход", "door"),
    (r"окн|стекл|панорам", "window"),
]


def _make_chat(vo):
    words = re.findall(r"[а-яёА-ЯЁ0-9!?]{3,}", vo)
    if not words:
        return [Bubble(who="other", text="Привет!"), Bubble(who="me", text="Кто это?")]
    picks = words[:3]
    out = []
    for i, w in enumerate(picks):
        out.append(Bubble(who="other" if i % 2 == 0 else "me", text=w.capitalize()[:24]))
    return out


def enrich(scenes):
    for sc in scenes:
        if sc.events: continue
        have = {a.sprite for a in sc.actors}
        for pat, sprite in KEYWORD_SPRITES:
            if sprite in have or len(sc.actors) >= 4: continue
            if re.search(pat, sc.vo, re.IGNORECASE):
                a = Actor(sprite=sprite)
                if sprite == "phone" and not a.chat: a.chat = _make_chat(sc.vo)
                if sprite == "laptop" and not a.checks: a.checks = ["✓", "✓", "готово"]
                sc.actors.append(a); have.add(sprite)
        others = [a for a in sc.actors if a.sprite != "guy"]
        xs = [.22, .78, .5, .35, .65]
        for i, a in enumerate(others):
            if a.x == .5 and a.y == .65:
                a.x = xs[i % len(xs)]; a.y = SPRITE_Y.get(a.sprite, .5); a.s = SPRITE_S.get(a.sprite, 1.0)
    return scenes

def _sunburst(d, T, c1, c2, W, H, shake):
    d.rectangle([0, 0, W * 2, H * 2], fill=c1)
    cx, cy, R = W + shake[0] * 2, H * .84 + shake[1] * 2, 4400
    for i in range(0, 24, 2):
        a0, a1 = T * .35 + i * math.tau / 24, T * .35 + (i + 1) * math.tau / 24
        d.polygon([(cx, cy), (cx + R * math.cos(a0), cy + R * math.sin(a0)),
                   (cx + R * math.cos(a1), cy + R * math.sin(a1))], fill=c2)


def _particles(im, kind, t, T, W, H, n=34):
    d = ImageDraw.Draw(im); rnd = random.Random(7)
    for i in range(n):
        x0, spd, ph, sz = rnd.uniform(0, W), rnd.uniform(60, 170), rnd.uniform(0, 10), rnd.uniform(5, 12)
        if kind == "spark":
            y = H + 80 - ((t * spd + ph * 137) % (H + 160)); x = x0 + math.sin(T * 1.5 + ph) * 24
            a = .25 + .75 * abs(math.sin(T * 3 + ph)); r = sz * (.7 + .5 * math.sin(T * 4 + ph))
            d.polygon([(x, y - r), (x + r * .3, y - r * .3), (x + r, y), (x + r * .3, y + r * .3),
                       (x, y + r), (x - r * .3, y + r * .3), (x - r, y), (x - r * .3, y - r * .3)],
                      fill=(255, 255, 255, int(230 * a)))
        elif kind == "coin":
            y = ((t * spd + ph * 137) % (H + 160)) - 80; x = x0 + math.sin(T * 2 + ph) * 30
            ww = max(2, sz * abs(math.sin(T * 4 + ph)))
            d.ellipse([x - ww, y - sz, x + ww, y + sz], fill="#ffd23f", outline="#b8860b", width=2)
        elif kind == "conf":
            y = ((t * spd * 1.4 + ph * 137) % (H + 160)) - 80; x = x0 + math.sin(T * 3 + ph) * 40
            col = [(255, 90, 90), (89, 217, 140), (255, 210, 63), (143, 127, 240)][i % 4]
            a = T * 120 + ph * 57; r = sz * .8
            d.polygon([(x + r * math.cos(a + q * math.pi / 2), y + r * .6 * math.sin(a + q * math.pi / 2))
                       for q in range(4)], fill=col)


def _shake(t, punch):
    if punch is None or not (0 <= t - punch < .4): return (0., 0.)
    k = (1 - (t - punch) / .4) * 10
    return (math.sin((t - punch) * 70) * k, math.cos((t - punch) * 63) * k)


def _subs(d, words, lines, t, T, W, H):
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

def _sfx(kind):
    n = int((.09 if kind == "pop" else .3) * SR); t = np.arange(n) / SR
    if kind == "pop":
        ph = 2 * np.pi * np.cumsum(np.linspace(700, 180, n)) / SR
        return (np.sin(ph) * np.exp(-t * 66) * .5).astype(np.float32)
    return ((np.sin(2 * np.pi * 1567 * t) + np.sin(2 * np.pi * 2093 * t)) * np.exp(-t * 9) * .22).astype(np.float32)


def _mix(audio, tt, s):
    i0 = int(tt * SR)
    if i0 >= len(audio):
        return
    seg = audio[i0:i0 + len(s)]
    seg += s[:len(seg)]
    audio[i0:i0 + len(seg)] = seg


def _draw_actor(base, a, t, T, e, idx):
    a = a.model_copy(update={"s": a.s * (base.width / 540.0)})
    s = e * pop(t, .1, .35)
    bob = math.sin(T * 4 + idx) * 10
    cx = a.x * base.width; cy = a.y * base.height + bob
    rot = math.sin(T * 3.2 + idx) * 3.0 + a.rot
    if a.sprite == "desk":
        d = ImageDraw.Draw(base); sp.desk(d, cx, cy, 360 * a.s, 60 * a.s); return
    if a.emoji:
        if em.emoji_sprite(base, cx, cy, a.s, a.emoji, sc=s, rot=rot): return
        col = ["#ff8a4d", "#7c4dff", "#3ddc84", "#ffd23f", "#ff5a5a"][hash(a.emoji) % 5]
        d = ImageDraw.Draw(base); r = int(46 * a.s * s)
        if r > 2:
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=col, outline=sp.OL, width=4)
            for dx in (-.35, .35):
                d.ellipse([cx + dx * r - r * .18, cy - r * .25, cx + dx * r + r * .18, cy + r * .1], fill="white", outline=sp.OL, width=2)
            sp.sticker(base, (a.id or a.emoji)[:10], cx, cy + r + 16, max(12, int(14 * a.s)), bg="white", fg="#111", sc=s)
        return
    fn = {"guy": sp.guy, "cat": sp.cat, "phone": sp.phone, "laptop": sp.laptop,
          "bowl": sp.bowl, "cup": sp.cup, "plate": sp.plate, "zombie": sp.zombie,
          "building": sp.building, "moon": sp.moon, "barricade": sp.barricade,
          "tree": sp.tree, "cloud": sp.cloud, "car": sp.car, "house": sp.house,
          "sun": sp.sun, "star": sp.star, "flower": sp.flower, "gift": sp.gift,
          "book": sp.book, "ball": sp.ball, "cake": sp.cake, "crown": sp.crown,
          "lightning": sp.lightning, "heart": sp.heart, "clock": sp.clock,
          "money": sp.money, "key": sp.key, "door": sp.door, "window": sp.window,
          "rocket": sp.rocket, "robot": sp.robot, "chat": sp.chat_panel, "code": sp.code_panel,
          "wave": sp.wave_panel, "card": sp.phonecard}.get(a.sprite)
    if not fn: return
    if a.sprite == "guy":
        wave = math.sin(T * 6 + idx) * 2.2 if a.expr != "shock" else 0.
        fn(base, cx, cy, a.s, expr=a.expr, blink=(T % 2.8) < .1, sc=s, rot=rot, pal=a.pal, wave=wave)
    elif a.sprite == "cat":
        fn(base, cx, cy, a.s, tie=a.tie, wag=math.sin(T * 6) * 12, blink=(T % 2.8) < .1, sc=s, rot=rot, pal=a.pal)
    elif a.sprite in ("phone", "laptop", "cup"):
        data = [{"who": b.who, "text": b.text} for b in a.chat] if a.sprite == "phone" else a.checks
        fn(base, cx, cy, a.s, t, data, sc=s, rot=0)
    elif a.sprite in ("chat", "code", "wave"):
        fn(base, cx, cy, a.s, t, sc=s, rot=rot)
    elif a.sprite == "cake":
        fn(base, cx, cy, a.s, sc=s, rot=rot, state=a.state)
    elif a.sprite == "plate":
        fn(base, cx, cy, a.s, a.text, sc=s, rot=0)
    else:
        fn(base, cx, cy, a.s, sc=s, rot=rot)

def _story_fx(scene, t, dur):
    ov, flash, punch, bubbles = {}, 0.0, None, []
    actors = {a.id or a.sprite or a.emoji: a for a in scene.actors}
    def O(k): return ov.setdefault(k, {})
    for e in scene.events:
        t0 = float(e.get("at", .5)) * dur
        typ = e.get("type"); tgt = e.get("target") or ""; item = e.get("item")
        if typ == "strike":
            src = e.get("from", "lightning"); p = c01((t - t0) / .3)
            if src in actors and tgt in actors:
                if p < 1:
                    O(src)["dy"] = ((actors[tgt].y - .12 * actors[tgt].s) - .05 - actors[src].y) * p
                    O(src)["dx"] = (actors[tgt].x - actors[src].x) * p
                else: O(src)["hide"] = True
            if p >= 1:
                flash = max(flash, 1 - c01((t - t0 - .3) / .25)); punch = t0 + .3
        elif typ == "open_eyes":
            if t >= t0: O(tgt).setdefault("state", {})["eyes"] = "open"
        elif typ == "stand":
            p = out_back(c01((t - t0) / .5)); o = O(tgt)
            o["sy"] = 1 + .25 * p; o["dy"] = -.04 * p
            o.setdefault("state", {})["standing"] = t >= t0
        elif typ == "wear":
            p = c01((t - t0) / .45)
            if item in actors and tgt in actors:
                o = O(item); o.pop("hide", None)
                o["dy"] = (actors[tgt].y - .09 * actors[tgt].s - actors[item].y) * out_back(p)
                o["dx"] = (actors[tgt].x - actors[item].x) * out_back(p)
                if p >= 1: o["attach"] = tgt
        elif typ == "move":
            p = out_back(c01((t - t0) / .6)); to = e.get("pos") or [None, None]; o = O(tgt)
            if tgt in actors:
                if to[0] is not None: o["dx"] = (float(to[0]) - actors[tgt].x) * p
                if to[1] is not None: o["dy"] = (float(to[1]) - actors[tgt].y) * p
        elif typ == "jump":
            p = c01((t - t0) / .6)
            if 0 < p < 1 and tgt in actors: O(tgt)["dy"] = -.22 * math.sin(math.pi * p)
        elif typ == "fall":
            p = c01((t - t0) / .5)
            if tgt in actors: O(tgt)["dy"] = -.45 * (1 - p * p)
        elif typ == "spin":
            if tgt in actors: O(tgt)["rot"] = 360 * c01((t - t0) / .7)
        elif typ == "grow":
            if tgt in actors: O(tgt)["sy"] = 1 + out_back(c01((t - t0) / .5))
        elif typ == "shrink":
            if tgt in actors: O(tgt)["sy"] = max(.05, 1 - c01((t - t0) / .5))
        elif typ == "appear":
            if tgt in actors: O(tgt)["sy"] = max(.02, out_back(c01((t - t0) / .4)))
        elif typ == "vanish":
            p = c01((t - t0) / .4); o = O(tgt)
            o["sy"] = max(.02, 1 - p)
            if p >= 1: o["hide"] = True
        elif typ == "give":
            p = out_back(c01((t - t0) / .5))
            if item in actors and tgt in actors:
                o = O(item)
                o["dx"] = (actors[tgt].x + .12 - actors[item].x) * p
                o["dy"] = (actors[tgt].y - .05 - actors[item].y) * p
                if p >= 1: o["hold"] = tgt
        elif typ == "talk":
            if t0 <= t < t0 + 1.6 and tgt in actors:
                o = O(tgt)
                bubbles.append((actors[tgt].x + o.get("dx", 0), max(.10, actors[tgt].y - .30), str(e.get("text", ""))[:40]))
    for a in scene.actors:
        key = a.id or a.sprite or a.emoji; o = O(key)
        host_key = o.get("attach") or o.get("hold") or a.on or a.hold
        if host_key and host_key in actors:
            h = actors[host_key]; ho = ov.get(host_key, {})
            hx = h.x + ho.get("dx", 0); hy = h.y + ho.get("dy", 0); hs = h.s * ho.get("sy", 1.)
            if o.get("attach") or a.on:
                o["dx"] = hx - a.x; o["dy"] = hy - .12 * hs - a.y
            else:
                o["dx"] = hx + .16 * hs - a.x; o["dy"] = hy - .04 * hs - a.y
        if a.state.get("hidden") and "hide" not in o: o["hide"] = True
        if a.state.get("worn") and not o.get("attach"):
            host = next((x for x in scene.actors if x.state.get("crowned")), None)
            if host: o["attach"] = host.id or host.sprite
    return ov, flash, punch, bubbles

def render_cartoon(script, workdir, progress=None, should_pause=None, size=(540, 960), fps=30, voice=None):
    W, H = size
    sc = Script.model_validate(script)
    sc.scenes = enrich(sc.scenes)
    if getattr(settings, "cartoon_engine", "pillow") == "remotion":
        from .remotion import build_spec, render as remotion_render
        spec = build_spec(workdir.name, sc)
        return remotion_render(workdir.name, spec)
    pcm_all, plan, total, events = b"", [], 0., []
    for n, scene in enumerate(sc.scenes):
        if should_pause and should_pause(): raise RuntimeError("paused")
        words, pcm = get_voice(scene.vo, n, voice=voice)
        dur = len(pcm) / 2 / SR + .22
        pcm_all += pcm + b"\x00\x00" * int(.22 * SR)
        plan.append((scene, words, [i // 3 for i in range(len(words))], dur, total))
        events.append((total + .05, "whoosh"))
        events += [(total + .1 + i * .15, "pop") for i in range(min(len(scene.actors), 4))]
        events += [(total + .05 + i * .25, "pop") for i in range(min(len(scene.stickers), 2))]
        for e in scene.events:
            if e.get("type") == "strike":
                events.append((total + float(e.get("at", .5)) * dur + .3, "ching"))
        if scene.punch is not None:
            punch = min(scene.punch, max(.3, dur - .35))
            events.append((total + punch, "ching"))
            events.append((total + punch + .15, "pop"))
        total += dur
    audio = np.frombuffer(pcm_all, np.int16).astype(np.float32) / 32768
    for tt, k in events:
        if tt >= total: continue
        if k == "whoosh":
            n = int(.25 * SR); t = np.arange(n) / SR
            s = (np.random.randn(n) * np.exp(-t * 14) * .16).astype(np.float32)
        else:
            s = _sfx(k)
        _mix(audio, tt, s)
    from .music import bed
    b = bed(total)
    if len(b) < len(audio): b = np.pad(b, (0, len(audio) - len(b)))
    else: b = b[:len(audio)]
    fade = np.ones(len(audio), np.float32)
    fi, fo = int(1.2 * SR), int(.8 * SR)
    fade[:fi] = np.linspace(0, 1, fi)
    if len(audio) > fo: fade[-fo:] = np.linspace(1, 0, fo)
    audio = np.clip(audio * np.clip(1 - .5 * (fade < 1) * (1 - fade), .5, 1) + b * .35 * fade, -1, 1)
    wav = workdir / "voice.wav"
    with wave.open(str(wav), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(audio, -1, 1) * 32767).astype(np.int16).tobytes())
    out = workdir / "cartoon.mp4"
    proc = subprocess.Popen([FFMPEG, "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                             "-s", f"{W}x{H}", "-r", str(fps), "-i", "pipe:0", "-i", str(wav),
                             "-c:v", "libx264", "-preset", "ultrafast", "-crf", "23",
                             "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(out)], stdin=subprocess.PIPE)
    deadline = time.time() + 900
    frames_done = 0
    try:
        for si, (scene, words, lines, dur, start) in enumerate(plan):
            for fr in range(int(dur * fps)):
                if proc.poll() is not None:
                    raise RuntimeError(f"ffmpeg завершился кодом {proc.returncode} на кадре {frames_done}")
                if time.time() > deadline:
                    raise TimeoutError("рендер превысил 15 минут")
                if frames_done % 60 == 0 and should_pause and should_pause():
                    raise RuntimeError("paused")
                frames_done += 1
                t = fr / fps; T = start + t
                ovs, ev_flash, ev_punch, ev_bubbles = _story_fx(scene, t, dur)
                punch_t = min(scene.punch, max(.3, dur - .35)) if scene.punch is not None else None
                if ev_punch is not None: punch_t = ev_punch
                sp.SHAKE = _shake(t, punch_t)
                bg = Image.new("RGBA", (W * 2, H * 2))
                if scene.scene_bg != "none":
                    bgd.draw_scene(ImageDraw.Draw(bg), scene.scene_bg, W * 2, H * 2, T)
                else:
                    _sunburst(ImageDraw.Draw(bg), T, *scene.bg, W, H, sp.SHAKE)
                base = bg.resize((int(W * 1.08), int(H * 1.08)), Image.LANCZOS)
                zx = int((base.width - W) / 2 + math.sin(T * .4) * 12)
                zy = int((base.height - H) / 2 + math.cos(T * .3) * 10)
                base = base.crop((zx, zy, zx + W, zy + H))
                ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                _particles(ov, scene.particles, t, T, W, H)
                base.alpha_composite(ov)
                d = ImageDraw.Draw(base)
                d.rectangle([30 * W / 540, 78 * H / 960, W - 30 * W / 540, 86 * H / 960], fill="#000000")
                d.rectangle([30 * W / 540, 78 * H / 960, 30 * W / 540 + (W - 60 * W / 540) * T / total, 86 * H / 960], fill="white")
                sp.sticker_rich(base, (sc.series_label or sc.title).upper()[:28], W / 2, 120 * H / 960, max(16, int(24 * W / 540)))
                for i, a in enumerate(sorted(scene.actors, key=lambda aa: aa.y)):
                    o = ovs.get(a.id or a.sprite or a.emoji, {})
                    if o.get("hide"): continue
                    dx, dy, sy = o.get("dx", 0.), o.get("dy", 0.), o.get("sy", 1.)
                    rt = o.get("rot", 0.)
                    if o.get("attach"):
                        h = next((h for h in scene.actors if (h.id or h.sprite) == o["attach"]), None)
                        ho = ovs.get(o["attach"], {})
                        if h: dy = (h.y + ho.get("dy", 0.)) - .10 * h.s * ho.get("sy", 1.) - a.y
                    aa = a
                    if dx or dy or sy != 1. or rt or o.get("state"):
                        aa = a.model_copy(update={"x": a.x + dx, "y": a.y + dy, "s": a.s * sy,
                                                  "rot": a.rot + rt,
                                                  "state": {**a.state, **o.get("state", {})}})
                    _draw_actor(base, aa, t, T, 1 + .18 * (1 - out_back(t / .35)), i)
                for bx, by, btxt in ev_bubbles:
                    sp.sticker(base, btxt, bx * W, by * H, max(12, int(16 * W / 540)), bg="white", fg="#111", maxw=W - 24)
                for i, st in enumerate(scene.stickers):
                    sy = ((200 + i * 95) if st.y < 480 else (760 - i * 95)) * H / 960.0
                    sp.sticker(base, st.text, st.x * W, min(sy, H - 220 * H / 960), max(14, int(st.size * W / 540)), st.bg, st.fg, maxw=W - 24,
                               sc=pop(t, .05 + i * .2) * (1 + .05 * math.sin(T * 6)),
                               rot=math.sin(T * 3.0) * 4.0 * (1 if i % 2 else -1))
                _subs(d, words, lines, t, T, W, H)
                if t < .12: base.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(200 * (1 - t / .12)))))
                if ev_flash > 0: base.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(220 * ev_flash))))
                try:
                    proc.stdin.write(base.convert("RGB").tobytes())
                except (BrokenPipeError, OSError) as e:
                    raise RuntimeError(f"pipe закрыт на кадре {frames_done}: {e}")
            if progress: progress((si + 1) / len(plan))
        proc.stdin.close()
        try:
            proc.wait(timeout=120)
        except subprocess.TimeoutExpired:
            proc.kill()
            raise RuntimeError("ffmpeg не завершился за 2 минуты")
    finally:
        if proc.poll() is None:
            proc.kill()
    if not out.exists() or out.stat().st_size < 1000:
        raise RuntimeError("видео не создалось или пустое")
    thumb = workdir / "thumb.png"
    subprocess.run([FFMPEG, "-y", "-v", "error", "-i", str(out), "-frames:v", "1", str(thumb)],
                   check=False, timeout=30)
    return out, thumb, total
