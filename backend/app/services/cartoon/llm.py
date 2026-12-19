import json, httpx, re
from ...config import settings
from .schema import Script, SPRITE_DOC

FORMAT_RULES = {
    "what_if": "Одна безумная гипотеза, эскалация, финал-вопрос зрителю.",
    "serial": ("Серия продолжает арку проекта. series_label = «НАЗВАНИЕ · СЕРИЯ N». "
               "summary — одно предложение о серии."),
    "sketch": "Скетч из повседневности: узнаваемая ситуация, абсурдный поворот, панчлайн в конце.",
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


def _call(prompt, attempts=2, timeout=300.0):
    last = None
    for a in range(attempts):
        try:
            print(f"[LLM] попытка {a+1}/{attempts}")
            r = httpx.post(f"{settings.ollama_base_url}/api/generate", timeout=timeout, json={
                "model": settings.ollama_model, "stream": False, "format": "json",
                "options": {"temperature": 0.5}, "prompt": prompt})
            r.raise_for_status()
            return r.json().get("response", "{}")
        except Exception as e:
            last = e
            print(f"[LLM] ошибка: {e}")
    raise RuntimeError(f"LLM недоступен: {last}")


def _extract(prompt):
    p = ('Извлеки тему и визуальные объекты из промта. Верни ТОЛЬКО JSON '
         '{"theme": str, "objects": [str]} (до 8 существительных). '
         "Не добавляй ничего из промта.\n\nПРОМТ:\n" + prompt)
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