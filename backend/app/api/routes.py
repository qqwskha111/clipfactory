import json
import shutil
import uuid
import zipfile
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from fastapi.responses import FileResponse
from sqlalchemy import select, desc
from sqlalchemy.orm import Session

from ..config import settings
from ..db import get_db
from ..models import Job, Clip, CartoonProject
from ..schemas import JobCreate, JobRead, CartoonScriptIn, CartoonIn, ProjectIn, ProjectOut, EpisodeIn
from ..tasks import process_job, rerender_clips, process_cartoon
from ..services.storage import job_dir, relpath
from ..services.cartoon import llm as cartoon_llm
from ..services.cartoon.schema import Script

router = APIRouter(prefix="/api")

@router.get("/health")
def health():
    return {"status": "ok"}

@router.post("/jobs", response_model=JobRead)
def create_job(payload: JobCreate, db: Session = Depends(get_db)):
    job = Job(
        source_type="url",
        source_url=payload.url,
        title=payload.title or None,
        params=payload.model_dump(exclude={"url", "title"}),
        status="queued",
        progress=0,
    )

    db.add(job)
    db.commit()
    db.refresh(job)

    process_job.delay(job.id)

    return job

@router.post("/jobs/upload", response_model=JobRead)
def upload_job(
    file: UploadFile = File(...),
    title: str = Form(""),
    clips_count: int = Form(5),
    min_duration: float = Form(8),
    max_duration: float = Form(35),
    aspect: str = Form("9:16"),
    genre: str = Form("auto"),
    subtitles: bool = Form(False),
    use_llm: bool = Form(True),
    detect_scenes: bool = Form(True),
    language: str | None = Form(None),
    db: Session = Depends(get_db),
):
    job_id = str(uuid.uuid4())
    workdir = job_dir(job_id)

    original_name = file.filename or "video.mp4"
    suffix = Path(original_name).suffix or ".mp4"

    source_path = workdir / f"source{suffix}"

    with source_path.open("wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    params = {
        "clips_count": clips_count,
        "min_duration": min_duration,
        "max_duration": max_duration,
        "aspect": aspect,
        "genre": genre,
        "subtitles": subtitles,
        "use_llm": use_llm,
        "detect_scenes": detect_scenes,
        "language": language or None,
    }

    job = Job(
        id=job_id,
        source_type="upload",
        source_path=relpath(source_path),
        title=title or None,
        params=params,
        status="queued",
        progress=0,
    )

    db.add(job)
    db.commit()
    db.refresh(job)

    process_job.delay(job.id)

    return job

@router.get("/jobs", response_model=list[JobRead])
def list_jobs(limit: int = 20, db: Session = Depends(get_db)):
    jobs = db.scalars(
        select(Job)
        .order_by(desc(Job.created_at))
        .limit(limit)
    ).all()

    return jobs

@router.get("/jobs/{job_id}", response_model=JobRead)
def get_job(job_id: str, db: Session = Depends(get_db)):
    job = db.get(Job, job_id)

    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    return job

@router.delete("/jobs/{job_id}")
def delete_job(job_id: str, db: Session = Depends(get_db)):
    job = db.get(Job, job_id)

    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    workdir = settings.storage_dir / job_id

    if workdir.exists():
        shutil.rmtree(workdir, ignore_errors=True)

    db.delete(job)
    db.commit()

    return {"ok": True}

@router.get("/jobs/{job_id}/download")
def download_job_zip(job_id: str, db: Session = Depends(get_db)):
    job = db.get(Job, job_id)

    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    if not job.clips:
        raise HTTPException(status_code=400, detail="No clips yet")

    zip_path = settings.storage_dir / job_id / "clips.zip"

    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as archive:
        for clip in job.clips:
            file_path = settings.storage_dir / clip.file_path

            if file_path.exists():
                archive.write(file_path, arcname=file_path.name)

    return FileResponse(
        zip_path,
        filename=f"clips_{job_id[:8]}.zip",
        media_type="application/zip",
    )

@router.post("/jobs/{job_id}/rerender")
def rerender_job(
    job_id: str,
    subtitles: bool = True,
    aspect: str | None = None,
    db: Session = Depends(get_db),
):
    job = db.get(Job, job_id)

    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    if job.status != "done":
        raise HTTPException(status_code=409, detail="Задача ещё не завершена")
    if not job.source_path or not job.transcript_path:
        raise HTTPException(status_code=409, detail="Нет исходника или транскрипта")

    rerender_clips.delay(job_id, subtitles, aspect)
    return {"ok": True, "message": "Перерендер запущен"}

@router.post("/jobs/{job_id}/pause")
def pause_job(job_id: str, db: Session = Depends(get_db)):
    job = db.get(Job, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    if job.status in ("done", "error", "cancelled", "paused"):
        raise HTTPException(status_code=400, detail="Нельзя приостановить эту задачу")

    job.paused = True
    job.status = "paused"
    db.commit()
    return {"ok": True, "message": "Задача приостановлена"}


@router.post("/jobs/{job_id}/resume")
def resume_job(job_id: str, db: Session = Depends(get_db)):
    job = db.get(Job, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    if job.status != "paused":
        raise HTTPException(status_code=400, detail="Можно возобновить только приостановленную задачу")
    job.paused = False
    job.status = "queued"
    job.progress = 0
    job.error = None
    db.commit()
    if job.source_type == "prompt":
        process_cartoon.delay(job.id)
    else:
        process_job.delay(job.id)
    return {"ok": True, "message": "Задача возобновлена"}


@router.post("/jobs/{job_id}/retry")
def retry_job(job_id: str, db: Session = Depends(get_db)):
    job = db.get(Job, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    if job.status != "error":
        raise HTTPException(status_code=400, detail="Можно перезапустить только задачу с ошибкой")

    job.status = "queued"
    job.progress = 0
    job.error = None
    job.paused = False
    job.started_at = None
    job.estimated_duration = None
    db.commit()

    if job.source_type == "prompt":
        process_cartoon.delay(job.id)
    else:
        process_job.delay(job.id)
    return {"ok": True, "message": "Задача перезапущена"}

@router.post("/jobs/{job_id}/cancel")
def cancel_job(job_id: str, db: Session = Depends(get_db)):
    job = db.get(Job, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    job.paused = True
    job.status = "cancelled"
    db.commit()

    workdir = settings.storage_dir / job_id
    if workdir.exists():
        shutil.rmtree(workdir, ignore_errors=True)

    db.delete(job)
    db.commit()
    return {"ok": True, "message": "Задача отменена"}

# ========== Мультики ==========

@router.post("/cartoon/script")
def cartoon_script(p: CartoonScriptIn, db: Session = Depends(get_db)):
    proj = db.get(CartoonProject, p.project_id) if p.project_id else None
    gen = cartoon_llm.generate_story if p.format == "story" else cartoon_llm.generate
    sc = gen(p.prompt, p.format,
                              bible=proj.bible if proj else None,
                              history=proj.history if proj else None).model_dump()
    return {"script": sc}

@router.post("/cartoon", response_model=JobRead)
def create_cartoon(p: CartoonIn, db: Session = Depends(get_db)):
    script = Script.model_validate(p.script).model_dump() if p.script else None
    if not script and not p.prompt:
        raise HTTPException(400, "Нужен prompt или script")
    job = Job(source_type="prompt", title=(script or {}).get("title") or (p.prompt or "")[:80],
              params={"prompt": p.prompt, "script": script, "hd": p.hd, "voice": p.voice, "format": p.format},
              status="queued", progress=0)
    db.add(job); db.commit(); db.refresh(job)
    process_cartoon.delay(job.id)
    return job

@router.post("/cartoon/projects", response_model=ProjectOut)
def create_project(p: ProjectIn, db: Session = Depends(get_db)):
    bible = cartoon_llm.generate_bible(p.title, p.prompt) if p.prompt else {}
    proj = CartoonProject(title=p.title, format=p.format, bible=bible)
    db.add(proj); db.commit(); db.refresh(proj)
    return {"id": proj.id, "title": proj.title, "format": proj.format, "episode_count": 0, "episodes": []}

@router.get("/cartoon/projects", response_model=list[ProjectOut])
def list_projects(db: Session = Depends(get_db)):
    out = []
    for pr in db.scalars(select(CartoonProject).order_by(desc(CartoonProject.created_at))).all():
        eps = [{"job_id": j.id, "index": j.episode_index, "title": j.title, "status": j.status,
                "progress": j.progress, "url": j.clips[0].url if j.clips else None} for j in pr.episodes]
        out.append({"id": pr.id, "title": pr.title, "format": pr.format, "episode_count": len(eps), "episodes": eps})
    return out

@router.get("/cartoon/projects/{pid}", response_model=ProjectOut)
def get_project(pid: str, db: Session = Depends(get_db)):
    pr = db.get(CartoonProject, pid)
    if not pr: raise HTTPException(404, "Проект не найден")
    eps = [{"job_id": j.id, "index": j.episode_index, "title": j.title, "status": j.status,
            "progress": j.progress, "url": j.clips[0].url if j.clips else None} for j in pr.episodes]
    return {"id": pr.id, "title": pr.title, "format": pr.format, "episode_count": len(eps), "episodes": eps}

@router.post("/cartoon/projects/{pid}/episodes", response_model=JobRead)
def add_episode(pid: str, p: EpisodeIn, db: Session = Depends(get_db)):
    proj = db.get(CartoonProject, pid)
    if not proj: raise HTTPException(404, "Проект не найден")
    idx = max([j.episode_index or 0 for j in proj.episodes], default=0) + 1
    script = Script.model_validate(p.script).model_dump() if p.script else None
    job = Job(source_type="prompt", project_id=pid, episode_index=idx,
              title=f"{proj.title} — серия {idx}",
              params={"prompt": p.prompt, "script": script, "format": proj.format,
                      "bible": proj.bible, "history": proj.history, "episode": idx, "hd": p.hd},
              status="queued", progress=0)
    db.add(job); db.commit(); db.refresh(job)
    process_cartoon.delay(job.id)
    return job

@router.delete("/cartoon/projects/{pid}")
def delete_project(pid: str, db: Session = Depends(get_db)):
    proj = db.get(CartoonProject, pid)
    if not proj: raise HTTPException(404, "Проект не найден")
    for j in proj.episodes:
        workdir = settings.storage_dir / j.id
        if workdir.exists(): shutil.rmtree(workdir, ignore_errors=True)
    db.delete(proj); db.commit()
    return {"ok": True}