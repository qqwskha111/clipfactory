from pathlib import Path
import yt_dlp
from ..config import settings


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
    }
    if settings.yt_dlp_cookies:
        ydl_opts["cookiefile"] = settings.yt_dlp_cookies
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        ydl.download([url])
    ignored = {".wav", ".mp3", ".m4a", ".json", ".part", ".ytdl"}
    files = [p for p in out_dir.glob("source.*") if p.suffix.lower() not in ignored]
    if not files:
        raise RuntimeError("Не удалось скачать видео")
    return max(files, key=lambda p: p.stat().st_size)
