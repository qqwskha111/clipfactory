import json
import httpx
from ..config import settings

GENRE_HINTS = {
    "auto": "Определи тип контента сам и подбери моменты соответственно.",
    "podcast": "Это подкаст/интервью. Ищи сильные мнения, неожиданные ответы, эмоции, истории, конфликтные тезисы.",
    "lecture": "Это лекция/обучение. Ищи законченные полезные мысли, определения, примеры, выводы.",
    "vlog": "Это блог/шоу/стрим. Ищи реакции, смешные и яркие моменты, спонтанные фразы, динамику.",
    "sport": "Это спорт. Ищи голы, эффектные действия, эмоции, переломные моменты.",
}


def select_clips(candidates, count, use_llm=True, genre="auto"):
    if not candidates:
        return []
    top = candidates[: min(80, len(candidates))]

    if use_llm:
        try:
            items = [
                {"id": i, "start": c["start"], "end": c["end"], "text": c.get("text", "")[:500]}
                for i, c in enumerate(top)
            ]
            hint = GENRE_HINTS.get(genre, GENRE_HINTS["auto"])
            prompt = (
                "Ты — редактор коротких вертикальных видео для TikTok/Reels/Shorts.\n\n"
                f"Контекст: {hint}\n\n"
                f"Выбери до {count} самых интересных фрагментов по тексту.\n"
                "Критерии: сильный крючок в первые секунды, законченная мысль, эмоция, польза, интрига.\n\n"
                'Верни только JSON без пояснений:\n'
                '{"clips": [{"id": 0, "title": "короткий цепляющий заголовок"}]}\n\n'
                f"Данные:\n{json.dumps(items, ensure_ascii=False)}"
            )
            r = httpx.post(
                f"{settings.ollama_base_url}/api/generate",
                json={"model": settings.ollama_model, "prompt": prompt, "stream": False, "format": "json"},
                timeout=180.0,
            )
            r.raise_for_status()
            data = json.loads(r.json().get("response", "{}"))
            selected, used = [], set()
            for clip in data.get("clips", [])[:count]:
                try:
                    idx = int(clip.get("id"))
                except Exception:
                    continue
                if idx in used or not (0 <= idx < len(top)):
                    continue
                item = top[idx].copy()
                item["title"] = clip.get("title") or item.get("text", "")[:80]
                selected.append(item)
                used.add(idx)
            if selected:
                if len(selected) < count:
                    for c in top:
                        if any((s["start"], s["end"]) == (c["start"], c["end"]) for s in selected):
                            continue
                        item = c.copy()
                        item["title"] = item.get("text", "Клип")[:80]
                        selected.append(item)
                        if len(selected) >= count:
                            break
                return selected[:count]
        except Exception:
            pass

    return [dict(c, title=(c.get("text") or "Клип")[:80]) for c in top[:count]]
