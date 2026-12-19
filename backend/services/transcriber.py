import logging
from pathlib import Path

from faster_whisper import WhisperModel

from ..config import settings

logger = logging.getLogger(__name__)


def _pick_model(video_path, requested):
    """Адаптивный выбор модели по длительности, чтобы не убивать RAM на длинных видео."""
    if requested and requested != "auto":
        return requested

    try:
        from ..utils.ffmpeg import get_duration
        duration = get_duration(video_path)
    except Exception:
        duration = 0

    if duration > 3600:        # больше часа — только tiny, иначе OOM
        return "tiny"
    if duration > 1800:        # 30-60 мин — base
        return "base"
    return "small"             # короткое — нормальное качество


def transcribe_video(video_path, workdir, language=None, word_timestamps=False):
    video_path = Path(video_path)

    requested = getattr(settings, "whisper_model", "auto") or "auto"
    model_size = _pick_model(video_path, requested)
    logger.info("Whisper model selected: %s", model_size)

    device = getattr(settings, "whisper_device", "auto") or "auto"
    compute_type = getattr(settings, "whisper_compute_type", "auto") or "auto"

    model = WhisperModel(model_size, device=device, compute_type=compute_type)

    segments, info = model.transcribe(
        str(video_path),
        language=language or None,
        vad_filter=True,
        word_timestamps=bool(word_timestamps),
    )

    out_segments = []
    for seg in segments:
        item = {
            "start": float(seg.start),
            "end": float(seg.end),
            "text": (seg.text or "").strip(),
        }
        if word_timestamps and getattr(seg, "words", None):
            item["words"] = [
                {"start": float(w.start), "end": float(w.end), "word": w.word}
                for w in seg.words
            ]
        out_segments.append(item)

    logger.info("Transcription complete: %d segments, language=%s", len(out_segments), info.language)

    # Возвращаем список сегментов (как ожидает analyzer.py)
    return out_segments