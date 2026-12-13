from pathlib import Path


RESOLUTIONS = {
    "9:16": (1080, 1920, 64, 140),
    "16:9": (1920, 1080, 48, 60),
    "1:1": (1080, 1080, 56, 90),
}


def ass_time(seconds: float) -> str:
    seconds = max(0.0, seconds)

    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = seconds % 60

    return f"{hours}:{minutes:02d}:{secs:05.2f}"


def escape_ass(text: str) -> str:
    return (
        text.replace("\\", "\\\\")
        .replace("{", "\\{")
        .replace("}", "\\}")
        .replace("\n", "\\N")
    )


def write_clip_ass(
    path: Path,
    transcript: list[dict],
    clip_start: float,
    clip_end: float,
    aspect: str,
):
    width, height, font_size, margin_v = RESOLUTIONS.get(
        aspect,
        RESOLUTIONS["9:16"],
    )

    duration = clip_end - clip_start

    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {width}
PlayResY: {height}
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Arial,{font_size},&H00FFFFFF,&H000000FF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,3,0,2,60,60,{margin_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""

    lines: list[str] = []

    for segment in transcript:
        start = max(segment["start"], clip_start)
        end = min(segment["end"], clip_end)

        if end <= start:
            continue

        relative_start = max(0.0, start - clip_start)
        relative_end = min(duration, end - clip_start)

        if relative_end - relative_start < 0.2:
            continue

        text = escape_ass(segment["text"].strip())

        if not text:
            continue

        lines.append(
            f"Dialogue: 0,{ass_time(relative_start)},{ass_time(relative_end)},Default,,0,0,0,,{text}"
        )

    path.write_text(
        header + "\n".join(lines) + "\n",
        encoding="utf-8",
    )