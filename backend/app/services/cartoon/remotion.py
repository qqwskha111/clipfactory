import httpx, wave, subprocess, shutil
from ...config import settings
from .voice import get_voice, SR

CH = {"guy", "cat", "zombie", "robot"}

def build_spec(job_id, sc):
    sdir = settings.storage_dir / job_id / "scenes"
    sdir.mkdir(parents=True, exist_ok=True)
    scenes = []
    for i, s in enumerate(sc.scenes):
        words, pcm = get_voice(s.vo, i)
        dur = len(pcm) / 2 / SR + 0.35
        with wave.open(str(sdir / f"{i}.wav"), "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm)
        hero, props = None, []
        for a in s.actors:
            if a.sprite in CH and hero is None:
                hero = {"pose": a.expr or "idle", "hoodie": a.pal.get("hoodie", "#2f7fe0"),
                        "skin": a.pal.get("skin", "#ffd9b3"), "hair": a.pal.get("hair", "#4a2c17"),
                        "x": a.x, "y": a.y, "s": a.s}
            else:
                props.append({"type": "emoji" if a.sprite == "emoji" else a.sprite,
                              "emoji": a.emoji, "x": a.x, "y": a.y, "s": a.s})
        import re
        ui = {}
        m = re.search(r"(\d+)\s*(?:секунд|сек\b)", s.vo, re.I)
        if m: ui["timer"] = int(m.group(1))
        m = re.search(r"пульс[^\d]*(\d{2,3})", s.vo, re.I)
        if m: ui["pulse"] = int(m.group(1))
        m = re.search(r"(\d+[.,]\d+)\s*км", s.vo, re.I)
        if m: ui["radar"] = m.group(1)
        if re.search(r"а\s+или\s+б", s.vo, re.I):
            ui["choice"] = {"a": "ПРОДОЛЖИТЬ", "b": "СТОП"}
        m = re.search(r"правил[^.]*?(\d+)", s.vo, re.I)
        if m: ui["rule"] = {"no": m.group(1), "text": s.vo[:28].upper()}
        scenes.append({"kind": "scene", "vo": s.vo, "audio": f"{job_id}/scenes/{i}.wav",
                       "words": words, "duration": round(dur, 2),
                       "bg": {"kind": s.scene_bg if s.scene_bg != "none" else "plain", "colors": s.bg},
                       "hero": hero, "props": props, "events": s.events, "ui": ui,
                       "stickers": [st.text for st in s.stickers][:2]})
    return {"id": job_id, "scenes": scenes}

def render(job_id, spec):
    out = settings.storage_dir / job_id / "cartoon.mp4"
    r = httpx.post("http://renderer:3001/render", json=spec, timeout=1200)
    r.raise_for_status()
    d = r.json()
    if not d.get("ok"):
        raise RuntimeError(f"renderer: {d.get('error')}")
    with httpx.stream("GET", f"http://renderer:3001{d['file']}", timeout=300) as s:
        out.write_bytes(s.read())
    thumb = out.parent / "thumb.png"
    subprocess.run([shutil.which("ffmpeg") or "ffmpeg", "-y", "-v", "error",
                    "-i", str(out), "-ss", "0.5", "-frames:v", "1", str(thumb)],
                   check=False, timeout=60)
    dur = sum(float(x.get("duration", 3)) for x in spec["scenes"])
    return out, thumb, dur
