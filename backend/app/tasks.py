import json
import logging
import traceback
from datetime import datetime
from pathlib import Path
from .services.cartoon.schema import Script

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

    except Exception as exc:
        logger.exception("Rerender failed for %s", job_id)
        db.rollback()
        job = db.get(Job, job_id)
        if job:
            job.status = "error"
            job.error = f"{type(exc).__name__}: {exc}"[:500]
            db.commit()
    finally:
        db.close()

from .services.cartoon.renderer import render_cartoon
from .services.cartoon import llm as cartoon_llm
from .models import CartoonProject

@celery.task(bind=True, name="backend.app.tasks.process_cartoon")
def process_cartoon(self, job_id):
    db = SessionLocal()
    try:
        job = db.get(Job, job_id)
        if not job:
            return

        # Если задача не мультик — выходим, пусть её обрабатывает process_job
        if job.source_type != "prompt":
            job.status = "error"
            job.error = "process_cartoon вызван для задачи без промта"
            db.commit()
            return

        params = job.params or {}
        workdir = job_dir(job_id)

        # Очистка старых артефактов рендера при повторе
        for stale in ("cartoon.mp4", "thumb.png", "voice.wav"):
            p = workdir / stale
            if p.exists():
                try:
                    p.unlink()
                except OSError:
                    pass

        if params.get("script"):
            try:
                Script.model_validate(params["script"])
            except Exception:
                params["script"] = None

        if not params.get("script"):
            set_status(db, job, "scripting", 5)
            gen = cartoon_llm.generate_story if params.get("format") == "story" else cartoon_llm.generate
            params["script"] = gen(
                params["prompt"],
                format=params.get("format", "what_if"),
                bible=params.get("bible"),
                history=params.get("history"),
                episode=job.episode_index,
            ).model_dump()
            job.params = params
            db.commit()

        set_status(db, job, "rendering", 15)
        job.started_at = datetime.utcnow()
        db.commit()

        out, thumb, dur = render_cartoon(
            params["script"],
            workdir,
            progress=lambda p: set_status(db, job, "rendering", 15 + int(p * 80)),
            should_pause=lambda: should_pause(job_id),
            size=(1080, 1920) if params.get("hd") else (540, 960),
            voice=params.get("voice"),
        )

        # Удаляем старые клипы задачи перед добавлением нового
        db.query(Clip).filter(Clip.job_id == job.id).delete()
        db.commit()

        db.add(
            Clip(
                job_id=job.id,
                index=0,
                start=0,
                end=dur,
                duration=dur,
                title=job.title,
                file_path=relpath(out),
                thumbnail_path=relpath(thumb),
            )
        )
        set_status(db, job, "done", 100)

        if job.project_id:
            proj = db.get(CartoonProject, job.project_id)
            if proj:
                hist = list(proj.history or [])
                # При повторе не дублируем запись в истории
                hist = [h for h in hist if h.get("episode") != job.episode_index]
                hist.append(
                    {
                        "episode": job.episode_index,
                        "title": job.title,
                        "summary": (params["script"].get("summary") or "")[:240],
                    }
                )
                proj.history = hist
                db.commit()

    except Exception as exc:
        db.rollback()
        logger.exception("Cartoon %s failed", job_id)
        job = db.get(Job, job_id)
        if job:
            job.status = "error"
            job.error = f"{type(exc).__name__}: {exc}"[:500]
            db.commit()
    finally:
        db.close()