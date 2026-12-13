from pathlib import Path
from ..config import settings


def job_dir(job_id: str) -> Path:
    path = settings.storage_dir / job_id
    path.mkdir(parents=True, exist_ok=True)
    return path


def relpath(path: Path) -> str:
    return str(path.relative_to(settings.storage_dir)).replace("\\", "/")


def abspath(relative_path: str) -> Path:
    return settings.storage_dir / relative_path
