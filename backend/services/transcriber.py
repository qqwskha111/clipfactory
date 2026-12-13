import subprocess
from pathlib import Path

from faster_whisper import WhisperModel

from ..config import settings

_model = None


def get_model():
    global _model

    if _model is None:
        _model = WhisperModel(
            settings.whisper_model,
            device=settings.whisper_device,
            compute_type=settings.whisper_compute_type,
        )

    return _model


def transcribe_video(
    video_path: Path,
    workdir: Path,
    language: str | None = None,
    word_timestamps: bool = False,
):
    audio_path = workdir / "audio.wav"

    cmd = [
        "ffmpeg",
        "-y",
        "-i",
        str(video_path),
        "-vn",
        "-ac",
        "1",
        "-ar",
        "16000",
        "-f",
        "wav",
        str(audio_path),
    ]

    subprocess.run(
        cmd,
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    model = get_model()

    segments, info = model.transcribe(
        str(audio_path),
        language=language,
        vad_filter=True,
        word_timestamps=word_timestamps,
    )

    result = []

    for segment in segments:
        item = {
            "start": float(segment.start),
            "end": float(segment.end),
            "text": segment.text.strip(),
        }

        if word_timestamps and segment.words:
            item["words"] = [
                {
                    "start": float(word.start),
                    "end": float(word.end),
                    "word": word.word,
                }
                for word in segment.words
            ]

        result.append(item)

    return result