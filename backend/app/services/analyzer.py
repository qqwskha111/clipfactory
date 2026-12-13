import re
from pathlib import Path
from scenedetect import open_video, SceneManager
from scenedetect.detectors import ContentDetector
from ..utils.ffmpeg import get_duration

HOOK_WORDS = ["как","почему","зачем","ошибка","секрет","лайфхак","внимание","никогда","лучший","худший","деньги","бесплатно","история","случай","факт","топ","правда","миф","никто","важно","проблема","решение","результат","до","после","эксперимент","шок","смешно","удивительно","how","why","secret","mistake","never","best","worst","money","free","story","fact","top","truth","problem","solution","result","before","after","shocking","funny","amazing"]


def detect_scene_cuts(video_path: Path, threshold: float = 27.0):
    try:
        video = open_video(str(video_path))
        sm = SceneManager()
        sm.add_detector(ContentDetector(threshold=threshold))
        sm.detect_scenes(video)
        return [s[0].get_seconds() for s in sm.get_scene_list()]
    except Exception:
        return []


def text_hook_score(text: str) -> float:
    if not text:
        return 0.0
    lower = text.lower()
    score = sum(1.0 for w in HOOK_WORDS if w in lower)
    if "?" in text: score += 1.5
    if "!" in text: score += 0.7
    if re.search(r"\d", text): score += 1.0
    return min(score / 6.0, 1.0)


def speech_density_score(text: str, duration: float) -> float:
    if duration <= 0: return 0.0
    return min((len(text.split()) / duration) / 3.0, 1.0)


def scene_score(start, end, cuts):
    if not cuts: return 0.3
    return min(sum(1 for c in cuts if start <= c <= end) / 3.0, 1.0)


def overlap(a, b):
    return not (a["end"] <= b["start"] or b["end"] <= a["start"])


def build_candidates(video_path, transcript, min_duration, max_duration, detect_scenes=True):
    cuts = detect_scene_cuts(video_path) if detect_scenes else []
    candidates = []
    if transcript:
        n = len(transcript)
        for i in range(n):
            start = transcript[i]["start"]
            texts = []
            for j in range(i, n):
                end = transcript[j]["end"]
                duration = end - start
                if duration > max_duration: break
                texts.append(transcript[j]["text"])
                if duration < min_duration: continue
                text = " ".join(texts).strip()
                score = text_hook_score(text)*0.55 + speech_density_score(text, duration)*0.25 + scene_score(start, end, cuts)*0.20
                candidates.append({"start": round(start,2), "end": round(end,2), "duration": round(duration,2), "text": text, "score": round(score,4)})
    else:
        try: total = get_duration(video_path)
        except Exception: total = 0.0
        step = max(min_duration, max_duration*0.8)
        cur = 0.0
        while cur < total:
            end = min(cur+max_duration, total)
            if end-cur >= min_duration:
                candidates.append({"start": round(cur,2), "end": round(end,2), "duration": round(end-cur,2), "text": "", "score": 0.1})
            cur += step
    candidates.sort(key=lambda x: x["score"], reverse=True)
    chosen = []
    for c in candidates:
        if all(not overlap(c, x) for x in chosen):
            chosen.append(c)
        if len(chosen) >= 200: break
    return chosen
