import json
import logging
import traceback
from datetime import datetime
from pathlib import Path

from .celery_app import celery
from .config import settings
from .db import SessionLocal
from .models import Job, Clip

from .services.storage import job_dir, relpath
from .services.downloader import download_video
from .services.transcriber import transcribe_video
from .services.analyzer import build_candidates
from .services.selector import select_clips
from .services.renderer import render_clips

logger = logging.getLogger(__name__)


def set_status(db, job, status, progress, error=None):
    job.status = status
    job.progress = progress
    if error is not None:
        job.error = f"{error}"[:500]
    db.commit()


def estimate_duration(video_path, clips_count):
    """Примерная оценка времени выполнения задачи в секундах."""
    from .utils.ffmpeg import get_duration
    try:
        duration = get_duration(video_path)
        download_time = (duration / 60) * 30
        transcribe_time = (duration / 60) * 40
        analyze_time = (duration / 60) * 10
        select_time = 5
        render_time = clips_count * 15
        total = download_time + transcribe_time + analyze_time + select_time + render_time
        return int(total)
    except Exception:
        return 600


def should_pause(job_id):
    """Проверяет, не нажата ли пауза."""
    db = SessionLocal()
    try:
        job = db.get(Job, job_id)
        return bool(job.paused) if job else False
    finally:
        db.close()


@celery.task(bind=True, name="backend.app.tasks.process_job")
def process_job(self, job_id):
    db = SessionLocal()
    try:
        job = db.get(Job, job_id)
        if not job:
            return

        params = job.params or {}
        workdir = job_dir(job_id)

        # Скачивание
        set_status(db, job, "downloading", 5)
        job.started_at = datetime.utcnow()
        db.commit()

        if job.source_type == "url":
            source_abs = download_video(job.source_url, workdir)
            job.source_path = relpath(source_abs)
        else:
            if not job.source_path:
                raise RuntimeError("У задачи нет загруженного файла")
            source_abs = settings.storage_dir / job.source_path
            if not source_abs.exists():
                raise RuntimeError("Загруженный файл не найден")

        db.commit()

        # Оценка времени
        clips_count = int(params.get("clips_count", 5))
        job.estimated_duration = estimate_duration(source_abs, clips_count)
        db.commit()

        if should_pause(job_id):
            set_status(db, job, "paused", 5)
            return

        # Транскрибация
        set_status(db, job, "transcribing", 20)
        transcript = transcribe_video(
            video_path=source_abs,
            workdir=workdir,
            language=params.get("language"),
            word_timestamps=bool(params.get("subtitles", False)),
        )

        transcript_file = workdir / "transcript.json"
        transcript_file.write_text(
            json.dumps(transcript, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        job.transcript_path = relpath(transcript_file)
        db.commit()

        if should_pause(job_id):
            set_status(db, job, "paused", 20)
            return

        # Анализ
        set_status(db, job, "analyzing", 50)
        candidates = build_candidates(
            video_path=source_abs,
            transcript=transcript,
            min_duration=float(params.get("min_duration", 8)),
            max_duration=float(params.get("max_duration", 35)),
            detect_scenes=bool(params.get("detect_scenes", True)),
        )

        if should_pause(job_id):
            set_status(db, job, "paused", 50)
            return

        # Выбор
        set_status(db, job, "selecting", 65)
        selected = select_clips(
            candidates=candidates,
            count=int(params.get("clips_count", 5)),
            use_llm=bool(params.get("use_llm", True)),
            genre=params.get("genre", "auto"),   
        )

        if should_pause(job_id):
            set_status(db, job, "paused", 65)
            return

        # Рендер
        set_status(db, job, "rendering", 75)
        rendered = render_clips(
            video_path=source_abs,
            segments=selected,
            transcript=transcript,
            out_dir=workdir,
            aspect=params.get("aspect", "9:16"),
            subtitles=bool(params.get("subtitles", False)),
        )

        for item in rendered:
            clip = Clip(
                job_id=job.id,
                index=item["index"],
                start=item["start"],
                end=item["end"],
                duration=item["duration"],
                title=item.get("title"),
                text=item.get("text"),
                score=item.get("score"),
                file_path=item["file_path"],
                thumbnail_path=item.get("thumbnail_path"),
                subtitle_path=item.get("subtitle_path"),
            )
            db.add(clip)

        set_status(db, job, "done", 100)

    except Exception as exc:
        db.rollback()
        logger.exception("Job %s failed", job_id)
        job = db.get(Job, job_id)
        if job:
            job.status = "error"
            job.progress = 0
            job.error = f"{type(exc).__name__}: {exc}"[:500]
            db.commit()
    finally:
        db.close()


@celery.task(name="backend.app.tasks.rerender_clips")
def rerender_clips(job_id, subtitles=True, aspect=None):
    db = SessionLocal()
    try:
        job = db.get(Job, job_id)
        if not job:
            return

        params = job.params or {}
        aspect = aspect or params.get("aspect", "9:16")

        source = settings.storage_dir / job.source_path
        transcript_file = settings.storage_dir / job.transcript_path

        if not source.exists() or not transcript_file.exists():
            return

        transcript = json.loads(transcript_file.read_text(encoding="utf-8"))
        workdir = job_dir(job_id)

        segments = [
            {
                "index": c.index,
                "start": c.start,
                "end": c.end,
                "title": c.title,
                "text": c.text,
                "score": c.score,
            }
            for c in job.clips
        ]

        job.status = "rendering"
        job.progress = 75
        job.started_at = datetime.utcnow()
        job.estimated_duration = len(segments) * 15
        db.commit()

        rendered = render_clips(
            video_path=source,
            segments=segments,
            transcript=transcript,
            out_dir=workdir,
            aspect=aspect,
            subtitles=subtitles,
        )

        for clip, item in zip(job.clips, rendered):
            clip.file_path = item["file_path"]
            clip.thumbnail_path = item.get("thumbnail_path")
            clip.subtitle_path = item.get("subtitle_path")

        params["subtitles"] = subtitles
        params["aspect"] = aspect
        job.params = params
        job.status = "done"
        job.progress = 100
        db.commit()

    except Exception:
        logger.exception("Rerender failed for %s", job_id)
        db.rollback()
        job = db.get(Job, job_id)
        if job:
            job.status = "done"
            db.commit()
    finally:
        db.close()