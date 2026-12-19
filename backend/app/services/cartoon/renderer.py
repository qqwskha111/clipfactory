import math, random, re, subprocess, time, wave
import numpy as np
from PIL import Image, ImageDraw
from . import sprites as sp
from .voice import get_voice, SR, FFMPEG
from .schema import Script, Actor, Bubble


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
        have = {a.sprite for a in sc.actors}
        for pat, sprite in KEYWORD_SPRITES:
            if sprite in have:
                continue
            if re.search(pat, sc.vo, re.IGNORECASE):
                a = Actor(sprite=sprite)
                if sprite == "phone" and not a.chat:
                    a.chat = _make_chat(sc.vo)
                if sprite == "laptop" and not a.checks:
                    a.checks = ["✓", "✓", "готово"]
                sc.actors.append(a)
                have.add(sprite)
                if len(sc.actors) >= 4:
                    break
        if len(sc.actors) < 4:
            words = re.findall(r"[а-яёА-ЯЁ]{4,}", sc.vo)
            skip = {"ночь", "утро", "вечер", "день", "время", "человек", "парень", "девушка"}
            seen = {a.text.lower() for a in sc.actors if a.sprite == "plate"}
            for noun in words:
                if noun.lower() in seen or noun.lower() in skip:
                    continue
                sc.actors.append(Actor(sprite="plate", text=noun.capitalize()[:24]))
                seen.add(noun.lower())
                if len(sc.actors) >= 4:
                    break
        if len(sc.actors) == 1:
            sc.actors.append(Actor(sprite="cat"))

        # === РАЗНОСИМ ПО ЯРУСАМ ===
        guy = next((a for a in sc.actors if a.sprite == "guy"), None)
        if guy:
            guy.x, guy.y, guy.s = .5, SPRITE_Y["guy"], SPRITE_S["guy"]
        others = [a for a in sc.actors if a.sprite != "guy"]
        def tier(a):
            y = SPRITE_Y.get(a.sprite, .5)
            return 0 if y < .35 else (2 if y > .7 else 1)
        others.sort(key=tier)
        xs = [.22, .78, .5, .35, .65]
        for i, a in enumerate(others):
            a.x = xs[i % len(xs)]
            a.y = SPRITE_Y.get(a.sprite, .5)
            a.s = SPRITE_S.get(a.sprite, 1.0)
        cake = next((a for a in others if a.sprite in ("cake", "bowl")), None)
        if cake and guy:
            cake.y = .82
            cake.x = .5
            cake.s = 1.0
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
    f0 = sp.load_font(40)
    x = (W - sp.TMP.textlength(" ".join(words[i][0] for i in row), font=f0)) / 2
    for i in row:
        p = max(0., 1 - (t - words[i][1]) / .22) if i == idx else 0
        d.text((x, H - 150 - int(14 * p)), words[i][0], font=sp.load_font(40 * (1 + .4 * p)),
               fill="#ffd23f" if i == idx else "white", stroke_width=6, stroke_fill="#111")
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
    s = e * pop(t, .1, .35)
    bob = math.sin(T * 4 + idx) * 10
    if a.sprite == "desk":
        d = ImageDraw.Draw(base); sp.desk(d, a.x * base.width, (a.y * base.height) + bob, 360 * a.s, 60 * a.s); return
    fn = {"guy": sp.guy, "cat": sp.cat, "phone": sp.phone, "laptop": sp.laptop,
          "bowl": sp.bowl, "cup": sp.cup, "plate": sp.plate, "zombie": sp.zombie,
          "building": sp.building, "moon": sp.moon, "barricade": sp.barricade,
          "tree": sp.tree, "cloud": sp.cloud, "car": sp.car, "house": sp.house,
          "sun": sp.sun, "star": sp.star, "flower": sp.flower, "gift": sp.gift,
          "book": sp.book, "ball": sp.ball, "cake": sp.cake, "crown": sp.crown,
          "lightning": sp.lightning, "heart": sp.heart, "clock": sp.clock,
          "money": sp.money, "key": sp.key, "door": sp.door, "window": sp.window}.get(a.sprite)
    if not fn: return
    rot = math.sin(T * 3.2 + idx) * 3.0
    cy = a.y * base.height + bob
    if a.sprite == "guy":
        wave = math.sin(T * 6 + idx) * 2.2 if a.expr != "shock" else 0.
        fn(base, a.x * base.width, cy, a.s, expr=a.expr, blink=(T % 2.8) < .1,
           sc=s, rot=rot, pal=a.pal, wave=wave)
    elif a.sprite == "cat":
        fn(base, a.x * base.width, cy, a.s, tie=a.tie, wag=math.sin(T * 6) * 12,
           blink=(T % 2.8) < .1, sc=s, rot=rot, pal=a.pal)
    elif a.sprite in ("phone", "laptop", "cup"):
        data = [{"who": b.who, "text": b.text} for b in a.chat] if a.sprite == "phone" else a.checks
        fn(base, a.x * base.width, cy, a.s, t, data, sc=s, rot=0)
    elif a.sprite == "plate":
        fn(base, a.x * base.width, cy, a.s, a.text, sc=s, rot=0)
    else:
        fn(base, a.x * base.width, cy, a.s, sc=s, rot=rot)


def render_cartoon(script, workdir, progress=None, should_pause=None, size=(540, 960), fps=30, voice=None):
    W, H = size
    sc = Script.model_validate(script)
    sc.scenes = enrich(sc.scenes)
    pcm_all, plan, total, events = b"", [], 0., []
    for n, scene in enumerate(sc.scenes):
        if should_pause and should_pause(): raise RuntimeError("paused")
        words, pcm = get_voice(scene.vo, n)
        dur = len(pcm) / 2 / SR + .22
        pcm_all += pcm + b"\x00\x00" * int(.22 * SR)
        plan.append((scene, words, [i // 3 for i in range(len(words))], dur, total))
        events.append((total + .05, "whoosh"))
        events += [(total + .1 + i * .15, "pop") for i in range(min(len(scene.actors), 4))]
        events += [(total + .05 + i * .25, "pop") for i in range(min(len(scene.stickers), 2))]
        if scene.punch is not None:
            punch = min(scene.punch, max(.3, dur - .35))
            events.append((total + punch, "ching"))
            events.append((total + punch + .15, "pop"))
        total += dur
    audio = np.frombuffer(pcm_all, np.int16).astype(np.float32) / 32768
    for tt, k in events:
        if tt >= total:
            continue
        if k == "whoosh":
            n = int(.25 * SR); t = np.arange(n) / SR
            s = (np.random.randn(n) * np.exp(-t * 14) * .3).astype(np.float32)
        else:
            s = _sfx(k)
        _mix(audio, tt, s)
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
                sp.SHAKE = _shake(t, min(scene.punch, max(.3, dur - .35)) if scene.punch is not None else None)
                bg = Image.new("RGBA", (W * 2, H * 2))
                _sunburst(ImageDraw.Draw(bg), T, *scene.bg, W, H, sp.SHAKE)
                base = bg.resize((W, H), Image.LANCZOS)
                ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                _particles(ov, scene.particles, t, T, W, H)
                base.alpha_composite(ov)
                d = ImageDraw.Draw(base)
                d.rectangle([30, 78, W - 30, 86], fill="#000000")
                d.rectangle([30, 78, 30 + (W - 60) * T / total, 86], fill="white")
                sp.sticker(base, (sc.series_label or sc.title).upper()[:28], W / 2, 120, 22, bg="#222", fg="white")
                for i, a in enumerate(scene.actors):
                    _draw_actor(base, a, t, T, 1 + .18 * (1 - out_back(t / .35)), i)
                for i, st in enumerate(scene.stickers):
                    sy = st.y * H / 960.0 + i * 110 * (H / 960.0)
                    sp.sticker(base, st.text, st.x * W, min(sy, H - 220), int(st.size), st.bg, st.fg,
                               sc=pop(t, .05 + i * .2) * (1 + .05 * math.sin(T * 6)),
                               rot=math.sin(T * 3.0) * 4.0 * (1 if i % 2 else -1))
                _subs(d, words, lines, t, T, W, H)
                if t < .12: base.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(200 * (1 - t / .12)))))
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