from pathlib import Path

RESOLUTIONS = {"9:16": (1080,1920,64,140), "16:9": (1920,1080,48,60), "1:1": (1080,1080,56,90)}


def ass_time(seconds: float) -> str:
    seconds = max(0.0, seconds)
    h = int(seconds//3600); m = int((seconds%3600)//60); s = seconds%60
    return f"{h}:{m:02d}:{s:05.2f}"


def escape_ass(text: str) -> str:
    return text.replace("\\","\\\\").replace("{","\\{").replace("}","\\}").replace("\n","\\N")


def write_clip_ass(path, transcript, clip_start, clip_end, aspect):
    width, height, font_size, margin_v = RESOLUTIONS.get(aspect, RESOLUTIONS["9:16"])
    duration = clip_end - clip_start
    header = f"[Script Info]\nScriptType: v4.00+\nPlayResX: {width}\nPlayResY: {height}\nWrapStyle: 0\n\n[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\nStyle: Default,Arial,{font_size},&H00FFFFFF,&H000000FF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,3,0,2,60,60,{margin_v},1\n\n[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
    lines = []
    for seg in transcript:
        s = max(seg["start"], clip_start); e = min(seg["end"], clip_end)
        if e <= s: continue
        rs = max(0.0, s-clip_start); re = min(duration, e-clip_start)
        if re-rs < 0.2: continue
        text = escape_ass(seg["text"].strip())
        if not text: continue
        lines.append(f"Dialogue: 0,{ass_time(rs)},{ass_time(re)},Default,,0,0,0,,{text}")
    path.write_text(header + "\n".join(lines) + "\n", encoding="utf-8")
