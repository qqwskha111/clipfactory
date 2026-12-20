import logging
import subprocess
import tempfile
from pathlib import Path

from faster_whisper import WhisperModel

from ..config import settings

logger = logging.getLogger(__name__)


def _pick_model(video_path, requested):
    if requested and requested != "auto":
        return requested

    try:
        from ..utils.ffmpeg import get_duration
        duration = get_duration(video_path)
    except Exception:
        duration = 0

    if duration > 3600:
        return "tiny"
    if duration > 1800:
        return "base"
    return "small"


def _get_duration(video_path):
    try:
        from ..utils.ffmpeg import get_duration
        return get_duration(video_path)
    except Exception:
        return 0


def _split_audio(video_path, chunk_duration=600):
    duration = _get_duration(video_path)
    if duration <= chunk_duration:
        return [str(video_path)]

    chunks = []
    temp_dir = Path(tempfile.mkdtemp())
    n_chunks = int(duration // chunk_duration) + 1

    for i in range(n_chunks):
        start = i * chunk_duration
        chunk_path = temp_dir / f"chunk_{i:03d}.wav"
        cmd = [
            "ffmpeg", "-y", "-i", str(video_path),
            "-ss", str(start),
            "-t", str(chunk_duration),
            "-vn", "-acodec", "pcm_s16le", "-ar", "16000", "-ac", "1",
            str(chunk_path)
        ]
        subprocess.run(cmd, capture_output=True, check=True)
        if chunk_path.exists():
            chunks.append(str(chunk_path))

    return chunks


def _transcribe_chunk(model, chunk_path, language, word_timestamps):
    segments, info = model.transcribe(
        chunk_path,
        language=language or None,
        vad_filter=True,
        word_timestamps=word_timestamps,
    )

    out = []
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
        out.append(item)
    return out, info


def transcribe_video(video_path, workdir, language=None, word_timestamps=False):
    video_path = Path(video_path)

    requested = getattr(settings, "whisper_model", "auto") or "auto"
    model_size = _pick_model(video_path, requested)
    logger.info("Whisper model selected: %s", model_size)

    device = getattr(settings, "whisper_device", "auto") or "auto"
    compute_type = getattr(settings, "whisper_compute_type", "auto") or "auto"

    model = WhisperModel(model_size, device=device, compute_type=compute_type)

    duration = _get_duration(video_path)
    chunk_duration = 600 if duration > 1800 else 0

    if chunk_duration > 0:
        logger.info("Splitting audio into %d-second chunks", chunk_duration)
        chunks = _split_audio(video_path, chunk_duration)
        logger.info("Created %d chunks", len(chunks))

        all_segments = []
        offset = 0.0

        for i, chunk_path in enumerate(chunks):
            logger.info("Transcribing chunk %d/%d", i + 1, len(chunks))
            segs, info = _transcribe_chunk(model, chunk_path, language, word_timestamps)

            for seg in segs:
                seg["start"] += offset
                seg["end"] += offset
                if "words" in seg:
                    for w in seg["words"]:
                        w["start"] += offset
                        w["end"] += offset
            all_segments.extend(segs)

            if segs:
                offset = (i + 1) * chunk_duration

            Path(chunk_path).unlink(missing_ok=True)

        logger.info("Transcription complete: %d segments total", len(all_segments))
        return all_segments
    else:
        segments, info = model.transcribe(
            str(video_path),
            language=language or None,
            vad_filter=True,
            word_timestamps=word_timestamps,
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

        logger.info("Transcription complete: %d segments", len(out_segments))
        return out_segments
