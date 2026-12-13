import json

import httpx

from ..config import settings


def select_clips(
    candidates: list[dict],
    count: int,
    use_llm: bool = True,
) -> list[dict]:
    if not candidates:
        return []

    top_candidates = candidates[: min(80, len(candidates))]

    if use_llm:
        try:
            items = [
                {
                    "id": index,
                    "start": candidate["start"],
                    "end": candidate["end"],
                    "text": candidate.get("text", "")[:500],
                }
                for index, candidate in enumerate(top_candidates)
            ]

            prompt = f"""
Ты — редактор коротких вертикальных видео для TikTok, Reels и Shorts.

Нужно выбрать до {count} самых интересных фрагментов из видео.

Критерии:
1. Сильный крючок в первые секунды.
2. Законченная мысль.
3. Эмоция.
4. Польза.
5. Интрига.
6. Конфликт или неожиданность.
7. Цитируемость.
8. Потенциал удержать внимание.

Верни только JSON без пояснений.

Формат:
{{"clips": [{{"id": 0, "title": "Короткий цепляющий заголовок"}}]}}

Данные:
{json.dumps(items, ensure_ascii=False)}
"""

            response = httpx.post(
                f"{settings.ollama_base_url}/api/generate",
                json={
                    "model": settings.ollama_model,
                    "prompt": prompt,
                    "stream": False,
                    "format": "json",
                },
                timeout=180.0,
            )

            response.raise_for_status()

            raw = response.json().get("response", "{}")
            data = json.loads(raw)

            selected: list[dict] = []
            used_indexes: set[int] = set()

            for clip in data.get("clips", [])[:count]:
                try:
                    index = int(clip.get("id"))
                except Exception:
                    continue

                if index in used_indexes:
                    continue

                if not (0 <= index < len(top_candidates)):
                    continue

                item = top_candidates[index].copy()
                item["title"] = clip.get("title") or item.get("text", "")[:80]

                selected.append(item)
                used_indexes.add(index)

            if selected:
                if len(selected) < count:
                    for candidate in top_candidates:
                        key = (candidate["start"], candidate["end"])

                        if any(
                            (item["start"], item["end"]) == key
                            for item in selected
                        ):
                            continue

                        item = candidate.copy()
                        item["title"] = item.get("text", "Клип")[:80]
                        selected.append(item)

                        if len(selected) >= count:
                            break

                return selected[:count]

        except Exception:
            pass

    return [
        dict(candidate, title=(candidate.get("text") or "Клип")[:80])
        for candidate in top_candidates[:count]
    ]