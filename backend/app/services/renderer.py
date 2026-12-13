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
    v = str(path).replace("\\", "/").replace(":", "\\:").replace("'", "\\'")
    return v


def render_clips(video_path, segments, transcript, out_dir, aspect="9:16", subtitles=False):
    clips_dir = out_dir/"clips"; thumbs = out_dir/"thumbnails"; subs = out_dir/"subtitles"
    for d in (clips_dir, thumbs, subs): d.mkdir(parents=True, exist_ok=True)
    base = FILTERS.get(aspect, FILTERS["9:16"])
    results = []
    for index, seg in enumerate(segments, start=1):
        start = float(seg["start"]); end = float(seg["end"]); duration = max(0.5, end-start)
        clip_file = clips_dir/f"clip_{index:02d}.mp4"; thumb = thumbs/f"clip_{index:02d}.jpg"
        filters = ["setpts=PTS-STARTPTS", base]
        subtitle_path = None
        if subtitles:
            ass = subs/f"clip_{index:02d}.ass"
            write_clip_ass(ass, transcript, start, end, aspect)
            filters.append(f"ass=filename='{escape_filter_path(ass)}'")
            subtitle_path = relpath(ass)
        cmd = ["ffmpeg","-y","-ss",str(start),"-i",str(video_path),"-t",str(duration),"-map","0:v:0","-map","0:a:0?","-vf",",".join(filters),"-c:v","libx264","-preset","veryfast","-crf","23","-c:a","aac","-b:a","128k","-movflags","+faststart",str(clip_file)]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        subprocess.run(["ffmpeg","-y","-i",str(clip_file),"-ss","0.5","-frames:v","1",str(thumb)], check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        results.append({"index": index, "start": start, "end": end, "duration": duration, "title": seg.get("title"), "text": seg.get("text"), "score": seg.get("score"), "file_path": relpath(clip_file), "thumbnail_path": relpath(thumb) if thumb.exists() else None, "subtitle_path": subtitle_path})
    return results
