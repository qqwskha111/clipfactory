from pathlib import Path

import yt_dlp

from ..config import settings


def _progress_hook(d):
    if d.get("status") == "downloading":
        percent = (d.get("_percent_str") or "").strip()
        speed = (d.get("_speed_str") or "").strip()
        print(f"[yt-dlp] {percent} @ {speed}", flush=True)
    elif d.get("status") == "finished":
        print("[yt-dlp] скачивание завершено, склейка...", flush=True)


def download_video(url: str, out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)

    outtmpl = str(out_dir / "source.%(ext)s")

    ydl_opts = {
        "outtmpl": outtmpl,
        "format": "best[height<=1080]/best",
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
        "restrictfilenames": True,
        "progress_hooks": [_progress_hook],
    }

    if settings.yt_dlp_cookies:
        ydl_opts["cookiefile"] = settings.yt_dlp_cookies

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        ydl.download([url])

    ignored_suffixes = {".wav", ".mp3", ".m4a", ".json", ".part", ".ytdl"}

    files = [
        p for p in out_dir.glob("source.*")
        if p.suffix.lower() not in ignored_suffixes
    ]

    if not files:
        raise RuntimeError("Не удалось скачать видео")

    return max(files, key=lambda p: p.stat().st_size)