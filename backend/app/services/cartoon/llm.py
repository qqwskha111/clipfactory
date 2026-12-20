import json, httpx, re, os
from ...config import settings
from .schema import Script, SPRITE_DOC, VIVID

FORMAT_RULES = {
    "what_if": "Одна безумная гипотеза, эскалация, финал-вопрос зрителю.",
    "serial": ("Серия продолжает арку проекта. series_label = «НАЗВАНИЕ · СЕРИЯ N». "
               "summary — одно предложение о серии."),
    "sketch": "Скетч из повседневности: узнаваемая ситуация, абсурдный поворот, панчлайн в конце.",
    "story": "Точно следуй промту: одна сцена на каждое действие. Без вопроса зрителю и лишних героев.",
}

SYSTEM_VISUAL = f"""Ты художник-раскадровщик. Подбери визуал для сцен по ТЕМАТЕ и ОБЪЕКТАМ.
Верни ТОЛЬКО JSON:
{{"title": str, "format": str, "episode": int|null, "series_label": str|null, "summary": str,
 "scenes": [{{"bg": ["#hex","#hex"], "particles": "spark|coin|conf", "vo": "заглушка",
   "stickers": [{{"text": str, "x": float, "y": float, "size": float, "bg": "#hex", "fg": "#hex"}}],
   "actors": [{{"sprite": str, "x": float, "y": float, "s": float, "expr": str, "tie": bool,
               "chat": [{{"who": "me|other", "text": str}}], "checks": [str], "text": str, "pal": {{}}}}],
   "punch": float|null}}]}}

ЕДИНИЦЫ: actor.x,y доли 0..1. sticker.x доля 0.15..0.85, sticker.y пиксели 150..720, size 14..52.
bg: два НАСЫЩЕННЫХ hex. particles: spark|coin|conf.
{SPRITE_DOC}

В КАЖДОЙ сцене 2-4 актёра: guy + объекты. expr: shock/happy/smile.
vo оставь "заглушка" — мы заменим."""

SYSTEM_VO = """Напиши {n} коротких реплик озвучки для мультика по теме: {theme}.
Правила:
- Каждая реплика <=22 слов, разговорный русский, паузы через «…».
- Суммарно <=110 слов.
- Первая реплика — крючок, последняя — вопрос зрителю.
- ЗАПРЕЩЕНО использовать слова: будильник, задача, начальник, офис, работа, чаевые, бывший, финансы, звонок.
- Сюжет должен следовать ТЕМЕ, не добавляй ничего лишнего.

Верни ТОЛЬКО JSON массив строк: ["реплика 1", "реплика 2", ...]"""


def _call(prompt, attempts=2, timeout=180.0):
    last = None
    for a in range(attempts):
        try:
            print(f"[LLM] попытка {a+1}/{attempts}")
            r = httpx.post(f"{settings.ollama_base_url}/api/generate", timeout=timeout, json={
                "model": settings.ollama_model, "stream": False, "format": "json",
                "options": {"temperature": 0.2, "num_ctx": 8192}, "prompt": prompt})
            r.raise_for_status()
            return r.json().get("response", "{}")
        except Exception as e:
            last = e
            print(f"[LLM] ошибка: {e}")
    raise RuntimeError(f"LLM недоступен: {last}")


def _extract(prompt):
    p = ('Извлеки тему и визуальные объекты из промта. Верни ТОЛЬКО JSON '
         '{"theme": str, "objects": [str]} (до 8 существительных). '
         "Используй только объекты из промта, ничего не выдумывай.\n\nПРОМТ:\n" + prompt)
    txt = _call(p, attempts=1, timeout=60.0)
    try:
        d = json.loads(txt[txt.find("{"):txt.rfind("}") + 1])
        return d.get("theme", prompt[:60]), [str(o) for o in d.get("objects", [])][:8]
    except Exception:
        return prompt[:60], []


def _generate_vo(theme, n):
    """Генерим vo отдельным запросом с запретом шаблона."""
    prompt = SYSTEM_VO.format(n=n, theme=theme)
    txt = _call(prompt, attempts=2, timeout=120.0)
    try:
        lines = json.loads(txt[txt.find("["):txt.rfind("]") + 1])
        return [str(l) for l in lines][:n]
    except Exception:
        print(f"[LLM] vo не распарсился, используем тему")
        return [theme] * n


def generate(prompt, format="what_if", bible=None, history=None, episode=None):
    theme, objects = _extract(prompt)
    n = 6  # всегда 6 сцен
    
    print(f"[LLM] тема={theme!r}, объекты={objects}")

    obj_line = ("ОБЪЕКТЫ: " + ", ".join(objects) + ".") if objects else ""
    ctx = ""
    if bible:
        ctx = "\nКонтекст: " + json.dumps(
            {"bible": bible, "previous": (history or [])[-6:], "episode": episode}, ensure_ascii=False)
    
    # Шаг 1: визуал
    base = (SYSTEM_VISUAL + "\n" + FORMAT_RULES.get(format, FORMAT_RULES["what_if"]) + ctx
            + f"\n\nТЕМА: {theme}\n{obj_line}\nВЕРНИ РОВНО {n} СЦЕН."
            + "\n\nПРОМТ:\n" + prompt)

    sc = None
    for attempt in range(3):
        txt = _call(base)
        try:
            sc = Script.model_validate_json(txt[txt.find("{"):txt.rfind("}") + 1])
            if len(sc.scenes) >= 4:
                break
            base += f"\n\nНужно {n} сцен, было {len(sc.scenes)}."
        except Exception as e:
            print(f"[LLM] валидация: {e}")
            if attempt == 2:
                raise
    if sc is None:
        raise RuntimeError("LLM не вернула валидный сценарий")

    # Шаг 2: генерим vo отдельным запросом
    print(f"[LLM] генерим vo для {len(sc.scenes)} сцен")
    vo_lines = _generate_vo(theme, len(sc.scenes))
    for i, scene in enumerate(sc.scenes):
        if i < len(vo_lines):
            scene.vo = vo_lines[i]
    
    sc.title = theme[:80] or sc.title
    sc.summary = (theme + " — " + ", ".join(objects))[:240] if objects else theme[:240]
    return sc


def generate_bible(title, prompt):
    p = (f"Создай библию сериала «{title}» по описанию: {prompt}. Верни ТОЛЬКО JSON: "
         '{{"world": str, "characters": [{{"name","sprite","pal","role"}}], '
         '"palettes": [[hex,hex]], "rules": [str], "arc": str}. '
         "sprite из каталога; pal — цвета худи/кожи/волос; 3-5 правил мира; арка на сезон.")
    txt = _call(p)
    return json.loads(txt[txt.find("{"):txt.rfind("}") + 1])

# ---------- story: детерминированная раскадровка по промту ----------
_STORY_SPRITES = [
    (r"робот", "robot"), (r"ракет", "rocket"), (r"молни|гром", "lightning"), (r"корон", "crown"), (r"торт|пирог|кекс", "cake"),
    (r"стол", "desk"), (r"парень|человек|мальчик|герой", "guy"), (r"кот|кошк", "cat"),
    (r"сердц", "heart"), (r"солнц", "sun"), (r"лун", "moon"), (r"двер", "door"),
    (r"окн", "window"), (r"книг", "book"), (r"ключ", "key"), (r"машин|авто", "car"),
    (r"дом", "house"), (r"дерев", "tree"), (r"облак|туч", "cloud"), (r"часы|будильник", "clock"),
    (r"телефон|смс", "phone"), (r"деньг|купюр", "money"), (r"мяч", "ball"), (r"цветок|роза", "flower"),
    (r"подарок", "gift"), (r"кружк|кофе|чай", "cup"), (r"миск|еда|корм", "bowl"),
]
_STORY_POS = {"desk": (.5, .74, 1.2), "cake": (.5, .60, 1.1), "lightning": (.5, .16, 1.4),
              "crown": (.5, .30, 1.0), "guy": (.3, .62, 1.1), "cat": (.75, .70, 1.0)}

def _story_events(sent, sprites):
    ev, low = [], sent.lower()
    tgt = "cake" if "cake" in sprites else (sprites[0] if sprites else "guy")
    if re.search(r"бь[её]т|удар|молни", low) and "lightning" in sprites:
        ev.append({"at": .45, "type": "strike", "from": "lightning", "to": tgt})
    if re.search(r"открыв\w* глаз", low):
        ev.append({"at": .25, "type": "open_eyes", "target": tgt})
    if re.search(r"вста[её]т|поднима\w*ся|встал", low):
        ev.append({"at": .55, "type": "stand", "target": tgt})
    if re.search(r"надева\w*|корону", low) and "crown" in sprites:
        ev.append({"at": .45, "type": "wear", "item": "crown", "target": tgt})
    return ev

def _story_regex(prompt):
    from .schema import Script, VIVID
    BG = [(r"лес|дерев|парк|сад", "forest"), (r"космос|звезд|планет|ракет|неб", "space"),
          (r"офис|работ|коллег|начальник", "office"), (r"кухн|готов|обед|ужин", "kitchen"),
          (r"ноч|лун|темн", "night"), (r"мор|океан|волн|пляж", "sea"), (r"город|улиц", "street")]
    sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", prompt.strip()) if s.strip()][:6] or [prompt.strip()]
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


def _direct(prompt):
    try:
        txt = _call(SYSTEM_DIRECTOR + "\n\nПРОМТ:\n" + prompt, attempts=1, timeout=90.0)
        d = json.loads(txt[txt.find("{"):txt.rfind("}") + 1])
        from .schema import Script, VIVID
        scenes = []
        for i, sc in enumerate(d.get("scenes", [])[:6]):
            actors = []
            for a in sc.get("actors", []):
                spn = str(a.get("sp") or "guy")
                ech = str(a.get("emoji") or "")
                aid = str(a.get("id") or (ech if spn == "emoji" else spn))[:16]
                actors.append({"sprite": spn, "emoji": ech, "id": aid,
                               "x": a.get("x", .5), "y": a.get("y", .6), "s": a.get("s", 1.),
                               "on": str(a.get("on") or "")[:16], "hold": str(a.get("hold") or "")[:16],
                               "state": {}})
            evs = [e for e in sc.get("events", []) if isinstance(e, dict)][:6]
            for a in actors:
                if a["sprite"] == "emoji" and a["emoji"] in EMOJI_TO_SPRITE:
                    a["sprite"] = EMOJI_TO_SPRITE[a["emoji"]]; a["emoji"] = ""
            if any(e.get("type") == "strike" for e in evs) and not any(a["sprite"] == "lightning" for a in actors):
                actors.append({"sprite": "lightning", "id": "lightning", "x": .5, "y": .16, "s": 1.4, "state": {}})
            scenes.append({"bg": list(VIVID[i % len(VIVID)]), "scene_bg": str(sc.get("bg") or "none"),
                           "particles": "spark", "vo": str(sc.get("vo", ""))[:200],
                           "stickers": [], "actors": actors,
                           "events": evs,
                           "punch": None})
        if not scenes: return None
        return Script.model_validate({"title": str(d.get("title") or prompt[:60])[:80],
                                      "format": "story", "summary": prompt[:240], "scenes": scenes})
    except Exception as e:
        print(f"[LLM] director недоступен, fallback: {e}")
        return None

def _story_regex(prompt):
    return _direct(prompt) or _story_regex(prompt)


EMOJI_TO_SPRITE = {"⚡": "lightning", "🌩️": "lightning", "👑": "crown", "🎂": "cake",
    "🍰": "cake", "🐱": "cat", "🐈": "cat", "🧑": "guy", "👦": "guy", "🌞": "sun",
    "☀️": "sun", "🌙": "moon", "🌕": "moon", "☁️": "cloud", "🌳": "tree", "🌲": "tree",
    "🏠": "house", "🚗": "car", "📖": "book", "🔑": "key", "🚪": "door", "🪟": "window",
    "❤️": "heart", "⏰": "clock", "💰": "money", "💵": "money", "⚽": "ball", "🌸": "flower",
    "🌹": "flower", "🎁": "gift", "☕": "cup", "🍲": "bowl", "📱": "phone", "💻": "laptop",
    "🧟": "zombie", "🏢": "building", "⭐": "star", "🌟": "star", "🚀": "rocket", "🤖": "robot"}


def _fix_refs(sc):
    from .schema import Actor
    CHARS = {"cat", "guy", "cake", "rocket", "zombie", "robot"}
    seen = {}
    for i, scene in enumerate(sc.scenes):
        keys = {}
        for a in scene.actors:
            for k in (a.id, a.sprite, a.emoji):
                if k: keys.setdefault(k, a.id or a.sprite or a.emoji)
        for e in scene.events:
            for f in ("target", "from", "item"):
                v = e.get(f)
                if v and v in keys: e[f] = keys[v]
            if e.get("type") == "strike":
                tgt = e.get("target") or e.get("to")
                if not tgt or tgt == e.get("from"):
                    alt = next((a for a in scene.actors if a.sprite != "lightning"), None)
                    if alt: e["target"] = alt.id or alt.sprite
        for pat, spr in _STORY_SPRITES:
            if re.search(pat, scene.vo, re.I) and spr not in {a.sprite for a in scene.actors} and len(scene.actors) < 5:
                if spr == "lightning" and not any(e.get("type") == "strike" for e in scene.events): continue
                scene.actors.append(Actor(sprite=spr, id=spr, x=.5, y=.68, s=1.3))
        for pat, ech in EMOJI_MAP:
            if re.search(pat, scene.vo, re.I) and ech not in {a.emoji for a in scene.actors} and len(scene.actors) < 5:
                vs = EMOJI_TO_SPRITE.get(ech)
                if vs and vs not in {a.sprite for a in scene.actors}:
                    scene.actors.append(Actor(sprite=vs, id=vs, x=.5, y=.68, s=1.3))
                elif not vs:
                    scene.actors.append(Actor(sprite="emoji", emoji=ech, id=ech, x=.5, y=.68, s=1.3))
        have = {a.id or a.sprite or a.emoji for a in scene.actors}
        for aid, adump in list(seen.items()):
            if aid not in have and not any(e.get("type") == "vanish" and e.get("target") == aid for e in scene.events):
                scene.actors.append(Actor(**adump))
        for a in scene.actors:
            key = a.id or a.sprite or a.emoji
            if a.sprite in CHARS or a.state.get("worn"):
                seen.setdefault(key, a.model_dump())
        for e in scene.events:
            if e.get("type") == "vanish":
                seen.pop(e.get("target"), None)
        bg = scene.scene_bg
        for a in scene.actors:
            if a.sprite in ("flower", "gift", "money", "ball", "book", "cup", "bowl", "key") and a.on:
                a.on = ""; a.y = .80
        for a in scene.actors:
            if a.sprite in ("flower", "gift", "money", "ball", "book", "cup", "bowl", "key") and a.on:
                a.on = ""; a.y = .80
        for a in scene.actors:
            if a.sprite in ("flower", "gift", "money", "ball", "book", "cup", "bowl", "key") and a.on:
                a.on = ""; a.y = .80
        for a in scene.actors:
            if bg in ("office", "kitchen"):
                if a.sprite == "desk": a.y, a.s = .80, 1.3
                elif a.sprite in ("laptop", "code", "chat", "wave"): a.y, a.s = .60, 1.15
                elif a.sprite in CHARS: a.y, a.s = .74, 1.25
                elif a.sprite in ("money", "gift", "cup", "bowl", "book", "key"): a.y, a.s = .72, .9
            elif bg in ("space", "night"):
                if a.sprite == "rocket": a.y, a.s = .45, 1.6
                elif a.sprite in CHARS: a.y, a.s = .62, 1.35
            else:
                if a.sprite in CHARS: a.y, a.s = .68, 1.5
                elif a.sprite in ("flower", "gift", "money", "ball", "book", "cup", "bowl", "key"): a.y, a.s = .80, 1.0
        chars = [a for a in scene.actors if a.sprite in CHARS and not a.on and not a.hold]
        if len(chars) > 1:
            xs = [.32, .68, .5, .22, .8]
            for j, a in enumerate(sorted(chars, key=lambda a: a.id or a.sprite)):
                a.x = xs[j % len(xs)]
        chars = [a for a in scene.actors if a.sprite in CHARS and not a.on and not a.hold]
        if len(chars) > 1:
            xs = [.32, .68, .5, .22, .8]
            for j, a in enumerate(sorted(chars, key=lambda a: a.id or a.sprite)):
                a.x = xs[j % len(xs)]
        chars = [a for a in scene.actors if a.sprite in CHARS and not a.on and not a.hold]
        if len(chars) > 1:
            xs = [.32, .68, .5, .22, .8]
            for j, a in enumerate(sorted(chars, key=lambda a: a.id or a.sprite)):
                a.x = xs[j % len(xs)]
        others = [a for a in scene.actors if a.sprite not in CHARS and not a.on and not a.hold and a.sprite != "desk"]
        if chars and others:
            for j, a in enumerate(others):
                a.x = .15 if j % 2 == 0 else .85
                a.s = min(a.s, 1.0)
        if re.search(r"стол", scene.vo, re.I) and bg in ("office", "kitchen", "none") and not any(a.sprite == "desk" for a in scene.actors):
            scene.actors.append(Actor(sprite="desk", id="desk", x=.5, y=.80, s=1.3))
    return sc

def generate_story(prompt, format="story", bible=None, history=None, episode=None):
    sc = _story_regex(prompt)
    if os.getenv("CARTOON_DIRECTOR") == "1":
        try:
            d = _direct(prompt)
            if d and len(d.scenes) >= len(sc.scenes) and len(sc.scenes) <= 2:
                sc = d
        except Exception as e:
            print(f"[LLM] director пропущен: {e}")
    return _engage(_fix_refs(sc), prompt)

def warmup_model():
    """Прогрев модели при старте worker — первый запрос грузит веса в память."""
    import httpx
    try:
        print("[WARMUP] Прогреваю модель...")
        r = httpx.post(f"{settings.ollama_base_url}/api/generate",
                       json={"model": settings.ollama_model, "prompt": "привет", "stream": False},
                       timeout=600.0)
        r.raise_for_status()
        print(f"[WARMUP] Модель готова: {r.json().get('response','')[:40]}")
    except Exception as e:
        print(f"[WARMUP] Прогрев не прошёл (не критично): {e}")

# Прогрев при импорте модуля
warmup_model()


def _engage(sc, prompt):
    from .schema import Scene, VIVID
    CH = {"cat", "guy", "cake", "rocket", "zombie", "robot"}
    body = list(sc.scenes)
    first, last = body[0], body[-1]
    hook_vo = first.vo if first.vo.lower().startswith("что если") else f"Что если {prompt.strip().rstrip('.!?').lower()[:90]}?"
    hook = Scene.model_validate({
        "bg": list(first.bg), "scene_bg": first.scene_bg, "particles": "conf", "punch": .3,
        "vo": hook_vo, "badge": "",
        "stickers": [{"text": "СМОТРИ ДО КОНЦА", "x": .5, "y": 200, "size": 20, "bg": "#ff5a5a", "fg": "white"}],
        "actors": [a.model_copy(update={"s": min(a.s, 1.15), "y": .72}).model_dump() for a in first.actors if a.sprite in CH or a.emoji][:2],
        "events": []})
    cta = Scene.model_validate({
        "bg": list(VIVID[3]), "scene_bg": "none", "particles": "conf", "punch": .3, "badge": "",
        "vo": "А что было дальше? Пиши в коментах — и подписывайся, чтобы не пропустить продолжение!",
        "stickers": [{"text": "ПИШИ В КОММЕНТЫ", "x": .5, "y": 200, "size": 24, "bg": "#3ddc84", "fg": "#111"},
                     {"text": "ПОДПИШИСЬ", "x": .5, "y": 760, "size": 20, "bg": "#7c6cff", "fg": "white"}],
        "actors": [a.model_copy(update={"s": min(a.s, 1.15), "y": .72}).model_dump() for a in last.actors if a.sprite in CH][:2],
        "events": []})
    sc.scenes = ([hook] + body + [cta])[:8]
    return sc
