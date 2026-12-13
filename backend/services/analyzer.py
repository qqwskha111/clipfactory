import re
from pathlib import Path

from scenedetect import open_video, SceneManager
from scenedetect.detectors import ContentDetector

from ..utils.ffmpeg import get_duration


HOOK_WORDS = [
    # Russian
    "как",
    "почему",
    "зачем",
    "ошибка",
    "секрет",
    "лайфхак",
    "внимание",
    "никогда",
    "лучший",
    "худший",
    "деньги",
    "бесплатно",
    "история",
    "случай",
    "факт",
    "топ",
    "запрет",
    "правда",
    "миф",
    "секреты",
    "ошибки",
    "никто",
    "все",
    "сразу",
    "быстро",
    "просто",
    "сложно",
    "важно",
    "запомни",
    "смотри",
    "итог",
    "вывод",
    "проблема",
    "решение",
    "результат",
    "до",
    "после",
    "сравни",
    "сравнение",
    "эксперимент",
    "проверка",
    "шок",
    "невероятно",
    "смешно",
    "страшно",
    "удивительно",

    # English
    "how",
    "why",
    "secret",
    "mistake",
    "never",
    "best",
    "worst",
    "money",
    "free",
    "story",
    "fact",
    "top",
    "truth",
    "myth",
    "nobody",
    "everyone",
    "important",
    "problem",
    "solution",
    "result",
    "before",
    "after",
    "experiment",
    "shocking",
    "funny",
    "crazy",
    "amazing",
]


def detect_scene_cuts(video_path: Path, threshold: float = 27.0) -> list[float]:
    try:
        video = open_video(str(video_path))

        scene_manager = SceneManager()
        scene_manager.add_detector(ContentDetector(threshold=threshold))
        scene_manager.detect_scenes(video)

        scenes = scene_manager.get_scene_list()

        return [scene[0].get_seconds() for scene in scenes]

    except Exception:
        return []


def text_hook_score(text: str) -> float:
    if not text:
        return 0.0

    lower = text.lower()
    score = 0.0

    for word in HOOK_WORDS:
        if word in lower:
            score += 1.0

    if "?" in text:
        score += 1.5

    if "!" in text:
        score += 0.7

    if re.search(r"\d", text):
        score += 1.0

    if re.search(r"\b(я|ты|вы|мы|он|она|они)\b", lower):
        score += 0.3

    return min(score / 6.0, 1.0)


def speech_density_score(text: str, duration: float) -> float:
    if duration <= 0:
        return 0.0

    words = len(text.split())
    words_per_second = words / duration

    # Примерно 2-4 слова в секунду - нормальная плотная речь.
    return min(words_per_second / 3.0, 1.0)


def scene_score(start: float, end: float, scene_cuts: list[float]) -> float:
    if not scene_cuts:
        return 0.3

    cuts_inside = sum(1 for cut in scene_cuts if start <= cut <= end)

    return min(cuts_inside / 3.0, 1.0)


def overlap(a: dict, b: dict) -> bool:
    return not (a["end"] <= b["start"] or b["end"] <= a["start"])


def build_candidates(
    video_path: Path,
    transcript: list[dict],
    min_duration: float,
    max_duration: float,
    detect_scenes: bool = True,
) -> list[dict]:
    scene_cuts = detect_scene_cuts(video_path) if detect_scenes else []

    candidates: list[dict] = []

    if transcript:
        n = len(transcript)

        for i in range(n):
            start = transcript[i]["start"]
            texts: list[str] = []

            for j in range(i, n):
                segment = transcript[j]
                end = segment["end"]
                duration = end - start

                if duration > max_duration:
                    break

                texts.append(segment["text"])

                if duration < min_duration:
                    continue

                text = " ".join(texts).strip()

                score = (
                    text_hook_score(text) * 0.55
                    + speech_density_score(text, duration) * 0.25
                    + scene_score(start, end, scene_cuts) * 0.20
                )

                candidates.append(
                    {
                        "start": round(start, 2),
                        "end": round(end, 2),
                        "duration": round(duration, 2),
                        "text": text,
                        "score": round(score, 4),
                    }
                )

    else:
        # Если речи нет, например музыка или видео без слов,
        # просто режем видео на равные фрагменты.
        try:
            total_duration = get_duration(video_path)
        except Exception:
            total_duration = 0.0

        step = max(min_duration, max_duration * 0.8)
        current = 0.0

        while current < total_duration:
            end = min(current + max_duration, total_duration)
            duration = end - current

            if duration >= min_duration:
                candidates.append(
                    {
                        "start": round(current, 2),
                        "end": round(end, 2),
                        "duration": round(duration, 2),
                        "text": "",
                        "score": 0.1,
                    }
                )

            current += step

    candidates.sort(key=lambda item: item["score"], reverse=True)

    chosen: list[dict] = []

    for candidate in candidates:
        if all(not overlap(candidate, item) for item in chosen):
            chosen.append(candidate)

        if len(chosen) >= 200:
            break

    return chosen