import subprocess
from pathlib import Path

from .storage import relpath
from .subtitles import write_clip_ass


FILTERS = {
    "9:16": "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920",
    "16:9": "scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080",
    "1:1": "scale=1080:1080:force_original_aspect_ratio=increase,crop=1080:1080",
}


def escape_filter_path(path: Path) -> str:
    value = str(path).replace("\\", "/")
    value = value.replace(":", "\\:")
    value = value.replace("'", "\\'")
    return value


def render_clips(
    video_path: Path,
    segments: list[dict],
    transcript: list[dict],
    out_dir: Path,
    aspect: str = "9:16",
    subtitles: bool = False,
) -> list[dict]:
    clips_dir = out_dir / "clips"
    thumbnails_dir = out_dir / "thumbnails"
    subtitles_dir = out_dir / "subtitles"

    clips_dir.mkdir(parents=True, exist_ok=True)
    thumbnails_dir.mkdir(parents=True, exist_ok=True)
    subtitles_dir.mkdir(parents=True, exist_ok=True)

    base_filter = FILTERS.get(aspect, FILTERS["9:16"])

    results: list[dict] = []

    for index, segment in enumerate(segments, start=1):
        start = float(segment["start"])
        end = float(segment["end"])
        duration = max(0.5, end - start)

        clip_file = clips_dir / f"clip_{index:02d}.mp4"
        thumbnail_file = thumbnails_dir / f"clip_{index:02d}.jpg"

        filters = [
            "setpts=PTS-STARTPTS",
            base_filter,
        ]

        subtitle_path = None

        if subtitles:
            ass_file = subtitles_dir / f"clip_{index:02d}.ass"

            write_clip_ass(
                path=ass_file,
                transcript=transcript,
                clip_start=start,
                clip_end=end,
                aspect=aspect,
            )

            ass_arg = escape_filter_path(ass_file)
            filters.append(f"ass=filename='{ass_arg}'")

            subtitle_path = relpath(ass_file)

        video_filter = ",".join(filters)

        cmd = [
            "ffmpeg",
            "-y",
            "-ss",
            str(start),
            "-i",
            str(video_path),
            "-t",
            str(duration),
            "-map",
            "0:v:0",
            "-map",
            "0:a:0?",
            "-vf",
            video_filter,
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "23",
            "-c:a",
            "aac",
            "-b:a",
            "128k",
            "-movflags",
            "+faststart",
            str(clip_file),
        ]

        subprocess.run(
            cmd,
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

        thumbnail_cmd = [
            "ffmpeg",
            "-y",
            "-i",
            str(clip_file),
            "-ss",
            "0.5",
            "-frames:v",
            "1",
            str(thumbnail_file),
        ]

        subprocess.run(
            thumbnail_cmd,
            check=False,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

        results.append(
            {
                "index": index,
                "start": start,
                "end": end,
                "duration": duration,
                "title": segment.get("title"),
                "text": segment.get("text"),
                "score": segment.get("score"),
                "file_path": relpath(clip_file),
                "thumbnail_path": (
                    relpath(thumbnail_file)
                    if thumbnail_file.exists()
                    else None
                ),
                "subtitle_path": subtitle_path,
            }
        )

    return results