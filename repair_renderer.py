# repair_renderer.py — чистый render_cartoon + compile-gate + rebuild
import py_compile, subprocess, sys
from pathlib import Path
try: sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception: pass
ROOT = Path.cwd()
p = ROOT / "backend/app/services/cartoon/renderer.py"
t = p.read_text(encoding="utf-8")
head = t.split("def render_cartoon(")[0]
clean = '''def render_cartoon(script, workdir, progress=None, should_pause=None, size=(540, 960), fps=30, voice=None):
    W, H = size
    sc = Script.model_validate(script)
    sc.scenes = enrich(sc.scenes)
    pcm_all, plan, total, events = b"", [], 0., []
    for n, scene in enumerate(sc.scenes):
        if should_pause and should_pause(): raise RuntimeError("paused")
        words, pcm = get_voice(scene.vo, n, voice=voice)
        dur = len(pcm) / 2 / SR + .22
        pcm_all += pcm + b"\\x00\\x00" * int(.22 * SR)
        plan.append((scene, words, [i // 3 for i in range(len(words))], dur, total))
        events.append((total + .05, "whoosh"))
        events += [(total + .1 + i * .15, "pop") for i in range(min(len(scene.actors), 4))]
        events += [(total + .05 + i * .25, "pop") for i in range(min(len(scene.stickers), 2))]
        for e in scene.events:
            if e.get("type") == "strike":
                events.append((total + float(e.get("at", .5)) * dur + .3, "ching"))
        if scene.punch is not None:
            punch = min(scene.punch, max(.3, dur - .35))
            events.append((total + punch, "ching"))
            events.append((total + punch + .15, "pop"))
        total += dur
    audio = np.frombuffer(pcm_all, np.int16).astype(np.float32) / 32768
    for tt, k in events:
        if tt >= total: continue
        if k == "whoosh":
            n = int(.25 * SR); t = np.arange(n) / SR
            s = (np.random.randn(n) * np.exp(-t * 14) * .3).astype(np.float32)
        else:
            s = _sfx(k)
        _mix(audio, tt, s)
    from .music import bed
    audio = np.clip(audio + bed(total) * .6, -1, 1)
    wav = workdir / "voice.wav"
    with wave.open(str(wav), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(audio, -1, 1) * 32767).astype(np.int16).tobytes())
    out = workdir / "cartoon.mp4"
    proc = subprocess.Popen([FFMPEG, "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                             "-s", f"{W}x{H}", "-r", str(fps), "-i", "pipe:0", "-i", str(wav),
                             "-c:v", "libx264", "-preset", "ultrafast", "-crf", "23",
                             "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(out)], stdin=subprocess.PIPE)
    deadline = time.time() + 900
    frames_done = 0
    try:
        for si, (scene, words, lines, dur, start) in enumerate(plan):
            for fr in range(int(dur * fps)):
                if proc.poll() is not None:
                    raise RuntimeError(f"ffmpeg завершился кодом {proc.returncode} на кадре {frames_done}")
                if time.time() > deadline:
                    raise TimeoutError("рендер превысил 15 минут")
                if frames_done % 60 == 0 and should_pause and should_pause():
                    raise RuntimeError("paused")
                frames_done += 1
                t = fr / fps; T = start + t
                ovs, ev_flash, ev_punch, ev_bubbles = _story_fx(scene, t, dur)
                punch_t = min(scene.punch, max(.3, dur - .35)) if scene.punch is not None else None
                if ev_punch is not None: punch_t = ev_punch
                sp.SHAKE = _shake(t, punch_t)
                bg = Image.new("RGBA", (W * 2, H * 2))
                if scene.scene_bg != "none":
                    bgd.draw_scene(ImageDraw.Draw(bg), scene.scene_bg, W * 2, H * 2, T)
                else:
                    _sunburst(ImageDraw.Draw(bg), T, *scene.bg, W, H, sp.SHAKE)
                base = bg.resize((int(W * 1.08), int(H * 1.08)), Image.LANCZOS)
                zx = int((base.width - W) / 2 + math.sin(T * .4) * 12)
                zy = int((base.height - H) / 2 + math.cos(T * .3) * 10)
                base = base.crop((zx, zy, zx + W, zy + H))
                ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                _particles(ov, scene.particles, t, T, W, H)
                base.alpha_composite(ov)
                d = ImageDraw.Draw(base)
                d.rectangle([30 * W / 540, 78 * H / 960, W - 30 * W / 540, 86 * H / 960], fill="#000000")
                d.rectangle([30 * W / 540, 78 * H / 960, 30 * W / 540 + (W - 60 * W / 540) * T / total, 86 * H / 960], fill="white")
                sp.sticker_rich(base, (sc.series_label or sc.title).upper()[:28], W / 2, 120 * H / 960, max(16, int(24 * W / 540)))
                if scene.badge:
                    sp.sticker(base, scene.badge.upper()[:24], W / 2, 175 * H / 960, max(12, int(16 * W / 540)), bg="#222", fg="#ffd23f")
                for i, a in enumerate(scene.actors):
                    o = ovs.get(a.id or a.sprite or a.emoji, {})
                    if o.get("hide"): continue
                    dx, dy, sy = o.get("dx", 0.), o.get("dy", 0.), o.get("sy", 1.)
                    rt = o.get("rot", 0.)
                    if o.get("attach"):
                        h = next((h for h in scene.actors if (h.id or h.sprite) == o["attach"]), None)
                        ho = ovs.get(o["attach"], {})
                        if h: dy = (h.y + ho.get("dy", 0.)) - .10 * h.s * ho.get("sy", 1.) - a.y
                    aa = a
                    if dx or dy or sy != 1. or rt or o.get("state"):
                        aa = a.model_copy(update={"x": a.x + dx, "y": a.y + dy, "s": a.s * sy,
                                                  "rot": a.rot + rt,
                                                  "state": {**a.state, **o.get("state", {})}})
                    _draw_actor(base, aa, t, T, 1 + .18 * (1 - out_back(t / .35)), i)
                for bx, by, btxt in ev_bubbles:
                    sp.sticker(base, btxt, bx * W, by * H, max(12, int(16 * W / 540)), bg="white", fg="#111")
                for i, st in enumerate(scene.stickers):
                    sy = st.y * H / 960.0 + i * 110 * (H / 960.0)
                    sp.sticker(base, st.text, st.x * W, min(sy, H - 220 * H / 960), max(14, int(st.size * W / 540)), st.bg, st.fg,
                               sc=pop(t, .05 + i * .2) * (1 + .05 * math.sin(T * 6)),
                               rot=math.sin(T * 3.0) * 4.0 * (1 if i % 2 else -1))
                _subs(d, words, lines, t, T, W, H)
                if t < .12: base.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(200 * (1 - t / .12)))))
                if ev_flash > 0: base.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(220 * ev_flash))))
                try:
                    proc.stdin.write(base.convert("RGB").tobytes())
                except (BrokenPipeError, OSError) as e:
                    raise RuntimeError(f"pipe закрыт на кадре {frames_done}: {e}")
            if progress: progress((si + 1) / len(plan))
        proc.stdin.close()
        try:
            proc.wait(timeout=120)
        except subprocess.TimeoutExpired:
            proc.kill()
            raise RuntimeError("ffmpeg не завершился за 2 минуты")
    finally:
        if proc.poll() is None:
            proc.kill()
    if not out.exists() or out.stat().st_size < 1000:
        raise RuntimeError("видео не создалось или пустое")
    thumb = workdir / "thumb.png"
    subprocess.run([FFMPEG, "-y", "-v", "error", "-i", str(out), "-frames:v", "1", str(thumb)],
                   check=False, timeout=30)
    return out, thumb, total
'''
p.write_text(head + clean, encoding="utf-8")
print("write  renderer.py (render_cartoon перезаписан целиком)")
mods = ["renderer", "llm", "schema", "sprites", "voice", "emoji", "bg", "music"]
for m in mods:
    f = ROOT / f"backend/app/services/cartoon/{m}.py"
    try:
        py_compile.compile(str(f), doraise=True)
        print(f"compile OK  {m}")
    except py_compile.PyCompileError as e:
        print(f"COMPILE FAIL {m}: {e}")
        sys.exit(1)
print("\nПересобираю (слои кэшированы, быстро)…")
r = subprocess.run(["docker", "compose", "up", "-d", "--build"], cwd=ROOT)
if r.returncode != 0:
    print("Сборка не прошла — пришли вывод."); sys.exit(1)
chk = subprocess.run(["docker", "compose", "exec", "-T", "worker", "python", "-c",
                      "from backend.app.services.cartoon import renderer, llm, schema, sprites, voice, emoji, bg, music; "
                      "f=emoji._font(); print('IMPORT OK; emoji font:', getattr(f,'path',None))"],
                     cwd=ROOT, capture_output=True, text=True)
print(chk.stdout.strip() or chk.stderr.strip()[-800:])
print("\nГОТОВО. Создай НОВУЮ задачу с промтом про кота-программиста и ракету.")
