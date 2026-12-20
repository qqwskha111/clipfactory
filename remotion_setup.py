# remotion_setup.py — Remotion-рендерер + интеграция
import re, subprocess, sys
from pathlib import Path
try: sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception: pass
ROOT = Path.cwd(); R = ROOT / "renderer"; (R / "src/components").mkdir(parents=True, exist_ok=True)
def wf(p, t): (ROOT / p).write_text(t, encoding="utf-8"); print("write ", p)

wf("renderer/package.json", '''{
  "name": "clipfactory-renderer", "type": "module",
  "scripts": {"start": "node server.mjs"},
  "dependencies": {
    "remotion": "^4.0.0", "@remotion/cli": "^4.0.0",
    "@remotion/bundler": "^4.0.0", "@remotion/renderer": "^4.0.0",
    "react": "^18.3.1", "react-dom": "^18.3.1", "express": "^4.19.2"
  }
}
''')
wf("renderer/Dockerfile", '''FROM node:20-slim
RUN apt-get update && apt-get install -y --no-install-recommends chromium fonts-dejavu-core && rm -rf /var/lib/apt/lists/*
ENV CHROME=/usr/bin/chromium
WORKDIR /app
COPY package.json ./
RUN npm install --no-audit --no-fund
COPY . .
RUN mkdir -p /app/out
EXPOSE 3001
CMD ["node", "server.mjs"]
''')
wf("renderer/server.mjs", '''import express from "express";
import path from "path";
import fs from "fs";
import {bundle} from "@remotion/bundler";
import {renderMedia, selectComposition} from "@remotion/renderer";
const app = express();
app.use(express.json({limit: "80mb"}));
fs.mkdirSync("/app/out", {recursive: true});
let serveUrl = null;
async function ensure() {
  if (!serveUrl) serveUrl = await bundle({entryPoint: path.resolve("src/index.ts"), publicDir: "/app/public"});
  return serveUrl;
}
const be = process.env.CHROME || undefined;
app.post("/render", async (req, res) => {
  try {
    const spec = req.body, id = spec.id || String(Date.now());
    const url = await ensure();
    const comp = await selectComposition({serveUrl: url, id: "Cartoon", inputProps: spec, browserExecutable: be});
    const out = `/app/out/${id}.mp4`;
    await renderMedia({serveUrl: url, composition: {...comp}, outputLocation: out, codec: "h264", inputProps: spec, browserExecutable: be});
    res.json({ok: true, id, file: `/file/${id}`});
  } catch (e) { res.status(500).json({ok: false, error: String(e)}); }
});
app.get("/file/:id", (q, r) => r.sendFile(`/app/out/${q.params.id}.mp4`));
app.get("/health", (q, r) => r.json({ok: true}));
ensure().then(() => console.log("bundled")).catch(e => console.log("bundle lazy:", e));
app.listen(3001, () => console.log("renderer :3001"));
''')
wf("renderer/src/index.ts", '''import {registerRoot} from "remotion";
import {Root} from "./Root";
registerRoot(Root);
''')
wf("renderer/src/Root.tsx", '''import React from "react";
import {Composition} from "remotion";
import {Video} from "./Video";
export const Root = () => (
  <Composition id="Cartoon" component={Video} width={1080} height={1920} fps={30} sampleRate={48000}
    calculateMetadata={({props}: any) => ({
      durationInFrames: Math.ceil((props.scenes || []).reduce((a: number, s: any) => a + (s.duration || 3), 0) * 30),
      props})}
    defaultProps={{scenes: [{kind: "scene", vo: "Тест", duration: 2, bg: {kind: "town", colors: ["#0b0d24", "#1b2340"]}}]}} />
);
''')
wf("renderer/src/Video.tsx", '''import React from "react";
import {AbsoluteFill, Sequence, Audio, staticFile, useCurrentFrame, useVideoConfig, interpolate} from "remotion";
import {Background} from "./components/Background";
import {Hero, Prop, Flash} from "./components/Stage";
import {HUD, Subs} from "./components/HUD";

const Scene = ({scene}: any) => {
  const {fps} = useVideoConfig();
  const t = useCurrentFrame() / fps;
  const strike = (scene.events || []).find((e: any) => e.type === "strike");
  const shake = strike ? Math.sin(t * 70) * 8 * Math.max(0, 1 - (t - strike.at * (scene.duration || 3)) / 0.4) : 0;
  return (
    <AbsoluteFill style={{transform: `translate(${shake}px, ${shake * 0.6}px)`}}>
      <Background scene={scene} t={t} />
      {(scene.props || []).map((p: any, i: number) => <Prop key={i} p={p} t={t} />)}
      {scene.hero && <Hero {...scene.hero} t={t} />}
      <HUD scene={scene} t={t} />
      <Flash scene={scene} t={t} />
      {scene.vo && <Subs words={scene.words || []} t={t} />}
      {scene.audio && <Audio src={staticFile(scene.audio)} />}
    </AbsoluteFill>
  );
};
export const Video = ({scenes = []}: any) => {
  let acc = 0;
  return (
    <AbsoluteFill style={{background: "#000"}}>
      {scenes.map((s: any, i: number) => {
        const d = Math.max(15, Math.round((s.duration || 3) * 30)), from = acc; acc += d;
        return <Sequence key={i} from={from} durationInFrames={d}><Scene scene={s} /></Sequence>;
      })}
    </AbsoluteFill>
  );
};
''')
wf("renderer/src/components/Background.tsx", '''import React from "react";
import {AbsoluteFill, useVideoConfig} from "remotion";
const rnd = (s: number) => { const x = Math.sin(s * 999) * 10000; return x - Math.floor(x); };
export const Background = ({scene, t}: any) => {
  const {width: W, height: H} = useVideoConfig();
  const kind = scene.bg?.kind || "plain";
  const c1 = scene.bg?.colors?.[0] || "#0b0d24", c2 = scene.bg?.colors?.[1] || "#1b2340";
  const grad = {background: `linear-gradient(${c1},${c2})`};
  if (kind === "town") return <AbsoluteFill style={grad}>
    {[0, 1, 2, 3, 4].map(i => { const bh = H * (0.3 + rnd(i + 1) * 0.25); return <div key={i} style={{position: "absolute", left: W * (0.02 + i * 0.2), top: H * 0.62 - bh, width: W * 0.17, height: bh, background: "#131a2c"}}>
      {Array.from({length: Math.floor(bh / 80)}).map((_, r) => Array.from({length: 2}).map((_, c) => <div key={r + "-" + c} style={{position: "absolute", left: 12 + c * (W * 0.06), top: 14 + r * 70, width: 16, height: 26, background: rnd(i * 7 + r * 3 + c) > 0.55 ? "rgba(255,210,90,.9)" : "rgba(255,255,255,.06)"}} />))}
    </div>; })}
    <div style={{position: "absolute", bottom: 0, left: 0, right: 0, height: H * 0.38, background: "#232a38"}} />
    {Array.from({length: 12}).map((_, i) => <div key={i} style={{position: "absolute", left: W * 0.04 + (i % 6) * W * 0.16, top: H * 0.76 + Math.floor(i / 6) * H * 0.1, width: W * 0.09, height: H * 0.022, borderRadius: "50%", background: "#2c3547"}} />)}
  </AbsoluteFill>;
  if (kind === "room") return <AbsoluteFill style={{background: "#0a0c12"}}>
    <div style={{position: "absolute", left: "50%", top: "42%", transform: "translate(-50%,-50%)", width: W * 0.26, height: H * 0.3, background: "#241a12", border: "6px solid #120b06"}}>
      <div style={{position: "absolute", right: 16, top: "46%", width: 12, height: 12, borderRadius: "50%", background: "#d8b45a"}} />
    </div>
    <div style={{position: "absolute", left: "50%", top: "72%", transform: "translateX(-50%)", width: 0, height: 0, borderLeft: `${W * 0.3}px solid transparent`, borderRight: `${W * 0.3}px solid transparent`, borderBottom: `${H * 0.26}px solid rgba(255,225,150,.10)`}} />
    {[0, 1, 2, 3, 4].map(i => <div key={i} style={{position: "absolute", left: "50%", top: H * (0.72 + i * 0.055), transform: "translateX(-50%)", width: W * (0.5 + i * 0.1), height: H * 0.05, background: `rgba(255,255,255,${0.07 - i * 0.012})`}} />)}
  </AbsoluteFill>;
  if (kind === "snow") return <AbsoluteFill style={{background: "linear-gradient(#8a93a6,#c9d2de)"}}>
    {Array.from({length: 40}).map((_, i) => <div key={i} style={{position: "absolute", left: W * rnd(i + 2), top: ((H * rnd(i + 7)) + t * 90 * (0.5 + rnd(i))) % H, width: 6, height: 6, borderRadius: "50%", background: "rgba(255,255,255,.8)"}} />)}
    <div style={{position: "absolute", left: "50%", top: "52%", transform: "translateX(-50%)", width: 0, height: 0, borderLeft: `${W * 0.02}px solid transparent`, borderRight: `${W * 0.02}px solid transparent`, borderBottom: `${H * 0.5}px solid #4a4f5a`}} />
    {[0, 1, 2, 3, 4, 5, 6, 7].map(i => <div key={i} style={{position: "absolute", left: "50%", top: H * (0.56 + i * 0.055), transform: "translateX(-50%)", width: W * (0.06 + i * 0.06), height: 10, background: "#6b4a2f"}} />)}
  </AbsoluteFill>;
  if (kind === "thermal") return <AbsoluteFill style={{background: "#120b26"}}>
    {Array.from({length: 10}).map((_, i) => <div key={"v" + i} style={{position: "absolute", left: i * W / 10, top: 0, width: 1, height: H, background: "rgba(255,255,255,.05)"}} />)}
    {Array.from({length: 16}).map((_, i) => <div key={"h" + i} style={{position: "absolute", left: 0, top: i * H / 16, width: W, height: 1, background: "rgba(255,255,255,.05)"}} />)}
    <div style={{position: "absolute", left: W * 0.12, top: H * 0.3, width: W * 0.3, height: H * 0.22, background: "#3a2560"}} />
    <div style={{position: "absolute", left: W * 0.6, top: H * 0.34, width: W * 0.28, height: H * 0.26, background: "#33205a"}} />
    <div style={{position: "absolute", left: W * 0.16, top: H * 0.56, width: W * 0.24, height: H * 0.2, background: "#432a6e"}} />
  </AbsoluteFill>;
  if (kind === "space") return <AbsoluteFill style={grad}>
    {Array.from({length: 60}).map((_, i) => <div key={i} style={{position: "absolute", left: W * rnd(i + 1), top: H * rnd(i + 40), width: 3 + rnd(i) * 4, height: 3 + rnd(i) * 4, borderRadius: "50%", background: "rgba(255,255,255,.85)"}} />)}
    <div style={{position: "absolute", left: W * 0.08, top: H * 0.55, width: 150, height: 150, borderRadius: "50%", background: "#7c4dff"}} />
    <div style={{position: "absolute", left: W * 0.72, top: H * 0.16, width: 56, height: 56, borderRadius: "50%", background: "#ff8a4d"}} />
  </AbsoluteFill>;
  if (kind === "forest") return <AbsoluteFill style={{background: "linear-gradient(#bfe8ff,#bfe8ff 60%,#3da55f 60%)"}}>
    {[0.1, 0.32, 0.55, 0.78].map((x, i) => <div key={i} style={{position: "absolute", left: W * x, top: H * 0.3, width: 0, height: 0, borderLeft: "46px solid transparent", borderRight: "46px solid transparent", borderBottom: `150px solid #2d8a4e`}} />)}
  </AbsoluteFill>;
  if (kind === "office") return <AbsoluteFill style={{background: "#dfe6f0"}}>
    <div style={{position: "absolute", left: W * 0.08, top: H * 0.16, width: W * 0.26, height: H * 0.22, background: "#bfe3ff", border: "6px solid #5a6b8c"}} />
    <div style={{position: "absolute", left: 0, top: H * 0.78, width: W, height: H * 0.22, background: "#6d4526"}} />
    <div style={{position: "absolute", left: W * 0.3, top: H * 0.4, width: W * 0.32, height: H * 0.22, background: "#111", border: "6px solid #333"}} />
    <div style={{position: "absolute", left: W * 0.34, top: H * 0.44, width: W * 0.24, height: H * 0.14, background: "#2a6fd4"}} />
  </AbsoluteFill>;
  if (kind === "kitchen") return <AbsoluteFill style={{background: "#ffe9c7"}}>
    <div style={{position: "absolute", left: 0, top: H * 0.62, width: W, height: 14, background: "#8a5a33"}} />
    <div style={{position: "absolute", left: 0, top: H * 0.62 + 14, width: W, height: H, background: "#b07a45"}} />
    <div style={{position: "absolute", left: W * 0.62, top: H * 0.12, width: W * 0.28, height: H * 0.22, background: "#bfe3ff", border: "6px solid #8a5a33"}} />
  </AbsoluteFill>;
  return <AbsoluteFill style={grad} />;
};
''')
wf("renderer/src/components/Stage.tsx", '''import React from "react";
import {AbsoluteFill, useVideoConfig} from "remotion";
export const Hero = ({pose = "idle", hoodie = "#2f7fe0", skin = "#ffd9b3", hair = "#4a2c17", t = 0, x = 0.5, y = 0.66, s = 1}: any) => {
  const {width: W, height: H} = useVideoConfig();
  const size = 340 * s, cx = W * x, cy = H * y + Math.sin(t * 3) * 6;
  const blink = (t % 2.6) < 0.12;
  const aL = pose === "shock" ? 50 : pose === "happy" ? 130 : 8, aR = pose === "shock" ? -50 : pose === "happy" ? -130 : -8;
  const ax = (a: number) => Math.sin(a * Math.PI / 180) * 48, ay = (a: number) => -Math.cos(a * Math.PI / 180) * 48;
  return <svg width={size} height={size * 1.2} viewBox="0 0 200 240" style={{position: "absolute", left: cx - size / 2, top: cy - size * 0.75}}>
    <line x1={64} y1={118} x2={64 + ax(aL)} y2={118 + ay(aL)} stroke={hoodie} strokeWidth={15} strokeLinecap="round" />
    <line x1={136} y1={118} x2={136 + ax(aR)} y2={118 + ay(aR)} stroke={hoodie} strokeWidth={15} strokeLinecap="round" />
    <rect x={72} y={172} width={16} height={48} rx={7} fill="#2b3a67" stroke="#14142b" strokeWidth={5} />
    <rect x={112} y={172} width={16} height={48} rx={7} fill="#2b3a67" stroke="#14142b" strokeWidth={5} />
    <rect x={62} y={216} width={30} height={14} rx={6} fill="#fff" stroke="#14142b" strokeWidth={4} />
    <rect x={108} y={216} width={30} height={14} rx={6} fill="#fff" stroke="#14142b" strokeWidth={4} />
    <rect x={58} y={96} width={84} height={88} rx={26} fill={hoodie} stroke="#14142b" strokeWidth={6} />
    <rect x={80} y={142} width={40} height={28} rx={10} fill="rgba(0,0,0,.18)" />
    <circle cx={100} cy={58} r={40} fill={skin} stroke="#14142b" strokeWidth={6} />
    <path d="M60 50 Q100 4 140 50 L140 38 Q100 -4 60 38 Z" fill={hair} />
    {blink ? <>
      <line x1={82} y1={56} x2={94} y2={56} stroke="#14142b" strokeWidth={5} />
      <line x1={106} y1={56} x2={118} y2={56} stroke="#14142b" strokeWidth={5} /></> : <>
      <circle cx={88} cy={56} r={9} fill="#fff" stroke="#14142b" strokeWidth={4} />
      <circle cx={112} cy={56} r={9} fill="#fff" stroke="#14142b" strokeWidth={4} />
      <circle cx={88} cy={57} r={4} fill="#3a2a1a" /><circle cx={112} cy={57} r={4} fill="#3a2a1a" /></>}
    {pose === "shock" ? <circle cx={100} cy={82} r={7} fill="#7a2020" /> : <path d="M88 80 Q100 90 112 80" stroke="#14142b" strokeWidth={5} fill="none" strokeLinecap="round" />}
    <ellipse cx={72} cy={70} rx={7} ry={4} fill="rgba(255,120,120,.35)" />
    <ellipse cx={128} cy={70} rx={7} ry={4} fill="rgba(255,120,120,.35)" />
  </svg>;
};
const wrap = (W: number, H: number, x: number, y: number, s: number) => ({
  position: "absolute" as const, left: W * x, top: H * y + Math.sin(x * 9) * 4,
  width: 120 * s, height: 120 * s, transform: "translate(-50%,-50%)"
});
export const Prop = ({p, t}: any) => {
  const {width: W, height: H} = useVideoConfig();
  const st = wrap(W, H, p.x ?? 0.5, p.y ?? 0.7, p.s ?? 1);
  const S = (ch: React.ReactNode) => <svg viewBox="0 0 100 100" style={st as any}>{ch}</svg>;
  const O = "#14142b";
  switch (p.type) {
    case "door": return S(<><rect x={30} y={8} width={40} height={84} rx={4} fill="#8a5a33" stroke={O} strokeWidth={4} /><circle cx={62} cy={52} r={3} fill="#d8b45a" /></>);
    case "chimney": return S(<><rect x={40} y={4} width={20} height={92} fill="#fff" stroke={O} strokeWidth={3} />
      {[12, 32, 52, 72].map(y => <rect key={y} x={40} y={y} width={20} height={10} fill="#e74c3c" />)}
      <path d="M20 60 L34 44 L44 58 L58 40 L72 56 L84 46 L84 96 L20 96 Z" fill="#3a4a3a" stroke={O} strokeWidth={3} />
      <circle cx={66} cy={78} r={10} fill="rgba(120,255,140,.5)" /></>);
    case "shovel": return S(<><line x1={30} y1={20} x2={70} y2={70} stroke="#8a5a33" strokeWidth={6} /><path d="M62 62 L82 78 L70 90 L54 74 Z" fill="#9aa0a6" stroke={O} strokeWidth={3} /></>);
    case "phone": return S(<><rect x={28} y={6} width={44} height={88} rx={10} fill="#101426" stroke={O} strokeWidth={4} />
      <circle cx={50} cy={34} r={11} fill="#7fd4ff" /><rect x={40} y={46} width={20} height={4} rx={2} fill="#fff" opacity={0.5} />
      <circle cx={40} cy={76} r={7} fill="#e74c3c" /><circle cx={60} cy={76} r={7} fill="#3ddc84" /></>);
    case "cake": return S(<><rect x={22} y={52} width={56} height={30} rx={5} fill="#f39c12" stroke={O} strokeWidth={4} />
      <rect x={28} y={38} width={44} height={18} rx={5} fill="#e91e63" stroke={O} strokeWidth={4} />
      {[38, 50, 62].map(x => <line key={x} x1={x} y1={26} x2={x} y2={38} stroke="#f1c40f" strokeWidth={4} />)}</>);
    case "crown": return S(<path d="M22 70 L22 44 L36 56 L50 34 L64 56 L78 44 L78 70 Z" fill="#f1c40f" stroke={O} strokeWidth={4} />);
    case "lightning": return S(<path d="M46 8 L66 44 L54 46 L70 88 L42 54 L54 52 Z" fill="#f1c40f" stroke={O} strokeWidth={4} />);
    case "flower": return S(<><line x1={50} y1={55} x2={50} y2={92} stroke="#27ae60" strokeWidth={5} />
      {[0, 1, 2, 3, 4, 5].map(i => <circle key={i} cx={50 + 16 * Math.cos(i * 1.05)} cy={44 + 16 * Math.sin(i * 1.05)} r={10} fill="#e91e63" stroke={O} strokeWidth={2} />)}
      <circle cx={50} cy={44} r={8} fill="#f1c40f" stroke={O} strokeWidth={2} /></>);
    case "butterfly": return S(<><ellipse cx={38} cy={48} rx={14} ry={18} fill="#7c6cff" stroke={O} strokeWidth={3} transform={`rotate(${Math.sin(t * 10) * 20} 46 50)`} />
      <ellipse cx={62} cy={48} rx={14} ry={18} fill="#7c6cff" stroke={O} strokeWidth={3} transform={`rotate(${-Math.sin(t * 10) * 20} 54 50)`} />
      <rect x={47} y={38} width={6} height={28} rx={3} fill={O} /></>);
    case "gift": return S(<><rect x={26} y={40} width={48} height={44} rx={4} fill="#9b59b6" stroke={O} strokeWidth={4} /><rect x={45} y={40} width={10} height={44} fill="#f1c40f" /><rect x={26} y={56} width={48} height={10} fill="#f1c40f" /></>);
    case "money": return S(<><rect x={20} y={38} width={60} height={30} rx={5} fill="#27ae60" stroke={O} strokeWidth={4} /><circle cx={50} cy={53} r={9} fill="#2ecc71" stroke={O} strokeWidth={2} /><text x={50} y={58} fontSize={12} textAnchor="middle" fill="#1e8449">$</text></>);
    case "key": return S(<><circle cx={34} cy={50} r={12} fill="none" stroke="#f1c40f" strokeWidth={8} /><rect x={44} y={46} width={40} height={8} fill="#f1c40f" /><rect x={72} y={54} width={8} height={12} fill="#f1c40f" /></>);
    case "clock": return S(<><circle cx={50} cy={50} r={34} fill="#fff" stroke={O} strokeWidth={5} />
      <line x1={50} y1={50} x2={50} y2={28} stroke={O} strokeWidth={4} transform={`rotate(${t * 60} 50 50)`} />
      <line x1={50} y1={50} x2={64} y2={50} stroke={O} strokeWidth={3} transform={`rotate(${t * 6} 50 50)`} /></>);
    case "heart": return S(<path d="M50 82 C20 58 24 30 42 32 C48 33 50 40 50 40 C50 40 52 33 58 32 C76 30 80 58 50 82 Z" fill="#e74c3c" stroke={O} strokeWidth={4} />);
    case "star": return S(<path d="M50 18 L58 40 L82 40 L62 54 L70 78 L50 64 L30 78 L38 54 L18 40 L42 40 Z" fill="#f1c40f" stroke={O} strokeWidth={4} />);
    case "sun": return S(<><circle cx={50} cy={50} r={22} fill="#f1c40f" stroke={O} strokeWidth={4} />
      {[0, 1, 2, 3, 4, 5, 6, 7].map(i => <line key={i} x1={50 + 30 * Math.cos(i * 0.785)} y1={50 + 30 * Math.sin(i * 0.785)} x2={50 + 42 * Math.cos(i * 0.785)} y2={50 + 42 * Math.sin(i * 0.785)} stroke="#f1c40f" strokeWidth={5} />)}</>);
    case "moon": return S(<circle cx={50} cy={50} r={28} fill="#f4f1de" stroke={O} strokeWidth={4} />);
    case "cloud": return S(<><circle cx={36} cy={54} r={16} fill="#fff" stroke={O} strokeWidth={3} /><circle cx={56} cy={48} r={20} fill="#fff" stroke={O} strokeWidth={3} /><circle cx={72} cy={56} r={14} fill="#fff" stroke={O} strokeWidth={3} /></>);
    case "tree": return S(<><rect x={44} y={62} width={12} height={30} fill="#8a5a33" stroke={O} strokeWidth={3} /><path d="M50 14 L26 52 L74 52 Z" fill="#2d8a4e" stroke={O} strokeWidth={3} /></>);
    case "car": return S(<><rect x={16} y={44} width={68} height={24} rx={6} fill="#e74c3c" stroke={O} strokeWidth={4} /><rect x={32} y={32} width={34} height={16} rx={4} fill="#3498db" stroke={O} strokeWidth={3} /><circle cx={32} cy={70} r={9} fill="#2c3e50" stroke={O} strokeWidth={3} /><circle cx={68} cy={70} r={9} fill="#2c3e50" stroke={O} strokeWidth={3} /></>);
    case "house": return S(<><rect x={24} y={48} width={52} height={40} fill="#f39c12" stroke={O} strokeWidth={4} /><path d="M18 48 L50 22 L82 48 Z" fill="#c0392b" stroke={O} strokeWidth={4} /></>);
    case "laptop": return S(<><rect x={22} y={26} width={56} height={40} rx={4} fill="#0b1020" stroke={O} strokeWidth={4} /><rect x={28} y={32} width={44} height={28} fill="#2a6fd4" /><rect x={16} y={66} width={68} height={8} rx={3} fill="#333" stroke={O} strokeWidth={3} /></>);
    case "cup": return S(<><rect x={34} y={40} width={30} height={34} rx={5} fill="#fff" stroke={O} strokeWidth={4} /><path d="M64 46 q14 6 0 16" fill="none" stroke={O} strokeWidth={4} /></>);
    case "bowl": return S(<ellipse cx={50} cy={56} rx={30} ry={12} fill="#9aa0a6" stroke={O} strokeWidth={4} />);
    case "book": return S(<><rect x={26} y={34} width={48} height={34} rx={3} fill="#3498db" stroke={O} strokeWidth={4} /><line x1={50} y1={34} x2={50} y2={68} stroke={O} strokeWidth={3} /></>);
    case "ball": return S(<circle cx={50} cy={52} r={24} fill="#e74c3c" stroke={O} strokeWidth={4} />);
    case "desk": return S(<><rect x={8} y={44} width={84} height={14} fill="#a9743f" stroke={O} strokeWidth={4} /><rect x={16} y={58} width={8} height={30} fill="#7a4a21" /><rect x={76} y={58} width={8} height={30} fill="#7a4a21" /></>);
    case "cat": return S(<><ellipse cx={50} cy={64} rx={26} ry={20} fill="#f09a3e" stroke={O} strokeWidth={4} /><circle cx={50} cy={40} r={18} fill="#f09a3e" stroke={O} strokeWidth={4} />
      <path d="M38 30 L34 16 L46 26 Z" fill="#f09a3e" stroke={O} strokeWidth={3} /><path d="M62 30 L66 16 L54 26 Z" fill="#f09a3e" stroke={O} strokeWidth={3} />
      <circle cx={44} cy={40} r={3} fill="#3f7d3a" /><circle cx={56} cy={40} r={3} fill="#3f7d3a" /></>);
    case "robot": return S(<><rect x={30} y={16} width={40} height={28} rx={5} fill="#b8c4d0" stroke={O} strokeWidth={4} /><line x1={50} y1={16} x2={50} y2={6} stroke={O} strokeWidth={3} /><circle cx={50} cy={5} r={4} fill="#ff5a5a" />
      <circle cx={42} cy={30} r={5} fill="#7fd4ff" /><circle cx={58} cy={30} r={5} fill="#7fd4ff" />
      <rect x={26} y={48} width={48} height={34} rx={6} fill="#8fa3b8" stroke={O} strokeWidth={4} /><rect x={42} y={58} width={16} height={14} fill="#ffd23f" stroke={O} strokeWidth={3} /></>);
    case "emoji": return S(<><circle cx={50} cy={52} r={30} fill="#fff" stroke={O} strokeWidth={4} /><text x={50} y={62} fontSize={34} textAnchor="middle">{p.emoji}</text></>);
    default: return null;
  }
};
export const Flash = ({scene, t}: any) => {
  const dur = scene.duration || 3;
  let op = 0;
  for (const e of scene.events || []) {
    if (e.type === "strike") { const d = t - (e.at || 0.5) * dur - 0.3; if (d >= 0 && d < 0.25) op = Math.max(op, 1 - d / 0.25); }
  }
  return op > 0 ? <AbsoluteFill style={{background: "#fff", opacity: op * 0.85}} /> : null;
};
''')
wf("renderer/src/components/HUD.tsx", '''import React from "react";
import {AbsoluteFill, useVideoConfig} from "remotion";
const fmt = (v: number) => `0:${String(Math.max(0, Math.floor(v))).padStart(2, "0")}`;
export const HUD = ({scene, t}: any) => {
  const {width: W, height: H} = useVideoConfig();
  const ui = scene.ui || {};
  const box: React.CSSProperties = {position: "absolute", fontFamily: "DejaVu Sans, Arial, sans-serif", fontWeight: 800};
  const out: React.ReactNode[] = [];
  if (ui.timer != null) out.push(<div key="tm" style={{...box, left: "50%", top: 60, transform: "translateX(-50%)", background: "#101426", border: "4px solid #fff", borderRadius: 14, padding: "10px 26px", color: "#fff", fontSize: 40}}>⏳ {fmt(Math.max(0, ui.timer - t))}</div>);
  if (ui.pulse != null) {
    const v = Math.round(ui.pulse + Math.sin(t * 4) * 3);
    const pts = Array.from({length: 60}).map((_, i) => { const x = i * (W * 0.8) / 60 + W * 0.1; const ph = (i + t * 30) % 12; const y = H * 0.62 - (ph < 2 ? Math.sin(ph * 1.57) * 60 : ph < 3 ? -Math.sin((ph - 2) * 3.14) * 25 : 0); return `${x},${y}`; }).join(" ");
    out.push(<div key="pl" style={{...box, left: "50%", top: H * 0.34, transform: "translateX(-50%)", width: W * 0.84, height: H * 0.34, border: "4px solid #3ddc84", borderRadius: 20, background: "rgba(8,14,18,.92)", textAlign: "center" as const, padding: 20}}>
      <div style={{color: "#9fb6c4", fontSize: 34, fontWeight: 700}}>ПУЛЬС</div>
      <div style={{color: v > (ui.threshold || 90) ? "#ff4d4d" : "#3ddc84", fontSize: 150, lineHeight: "150px"}}>{v}</div>
      <div style={{color: "#9fb6c4", fontSize: 26}}>уд/мин</div>
      <svg width="100%" height="90" style={{position: "absolute", bottom: 10, left: 0}}>
        <line x1={0} y1={60} x2={W * 0.84} y2={60} stroke="#ffd23f" strokeWidth={3} strokeDasharray="8 6" />
        <text x={12} y={52} fill="#ffd23f" fontSize={22} fontWeight={800}>ПОРГ {(ui.threshold || 90)}</text>
        <polyline points={pts} fill="none" stroke="#ff4d4d" strokeWidth={4} /></svg>
    </div>);
  }
  if (ui.radar != null) {
    const ang = (t * 80) % 360;
    out.push(<div key="rd" style={{...box, right: 40, top: 200, width: 260, height: 260}}>
      <svg width={260} height={260}>
        {[45, 90, 130].map(r => <circle key={r} cx={130} cy={130} r={r} fill="none" stroke="#3ddc84" strokeWidth={2} opacity={0.5} />)}
        <line x1={130} y1={130} x2={130 + 130 * Math.cos(ang * Math.PI / 180)} y2={130 + 130 * Math.sin(ang * Math.PI / 180)} stroke="#3ddc84" strokeWidth={3} />
        <circle cx={130} cy={130} r={6} fill="#fff" />
        <circle cx={200} cy={70} r={10} fill="#ff4d4d" /></svg>
      <div style={{color: "#ff8a8a", fontSize: 30, textAlign: "center" as const}}>{ui.radar} КМ</div>
    </div>);
  }
  if (ui.choice) out.push(<div key="ch" style={{...box, left: "50%", top: H * 0.3, transform: "translateX(-50%)", display: "flex", gap: 30}}>
    {[["А", "#3ddc84", ui.choice.a], ["Б", "#ffd23f", ui.choice.b]].map(([k, c, txt]) => <div key={String(k)} style={{width: 260, height: 300, border: `5px solid ${c}`, borderRadius: 22, background: "rgba(10,12,20,.95)", textAlign: "center" as const, padding: 20}}>
      <div style={{background: c, color: "#101426", fontSize: 40, width: 56, height: 56, borderRadius: 10, lineHeight: "56px", margin: "0 auto"}}>{k}</div>
      <div style={{color: "#fff", fontSize: 40, marginTop: 24}}>{txt}</div></div>)}</div>);
  if (ui.rule) out.push(<div key="r" style={{...box, left: "50%", top: 180, transform: "translateX(-50%) rotate(-2deg)", width: W * 0.8, background: "#e8e0c8", border: "4px solid #b8ae8a", borderRadius: 8, padding: "18px 30px", textAlign: "center" as const, boxShadow: "0 12px 0 rgba(0,0,0,.35)"}}>
    <div style={{color: "#7a6f4f", fontSize: 30, letterSpacing: 4}}>ПРАВИЛО №{ui.rule.no}</div>
    <div style={{color: "#14142b", fontSize: 52}}>{ui.rule.text}</div>
    <div style={{position: "absolute", right: -10, bottom: -10, color: "#e74c3c", border: "4px solid #e74c3c", borderRadius: "50%", width: 90, height: 90, lineHeight: "82px", fontSize: 24, transform: "rotate(12deg)", background: "rgba(255,255,255,.6)"}}>ВАЖНО</div></div>);
  if (ui.fact) out.push(<div key="f" style={{...box, left: "50%", top: 200, transform: "translateX(-50%)", width: W * 0.86, background: "#101426", border: "4px solid #ffd23f", borderRadius: 18, padding: "22px 30px", color: "#fff", fontSize: 40}}>
    <div style={{color: "#7fd4ff", fontSize: 26}}>🔎 РЕАЛЬНЫЙ ФАКТ</div>
    <div style={{marginTop: 10}}>{ui.fact}</div></div>);
  (scene.stickers || []).forEach((tx: string, i: number) => out.push(<div key={"s" + i} style={{...box, left: "50%", top: 120 + i * 110, transform: "translateX(-50%) rotate(-2deg)", background: "#fff", color: "#101426", border: "4px solid #14142b", borderRadius: 999, padding: "12px 34px", fontSize: 40, boxShadow: "0 10px 0 rgba(0,0,0,.3)"}}>{tx}</div>));
  return <AbsoluteFill style={{pointerEvents: "none"}}>{out}</AbsoluteFill>;
};
export const Subs = ({words, t}: any) => {
  const {width: W, height: H} = useVideoConfig();
  if (!words || !words.length) return null;
  const lines: number[][] = [];
  for (let i = 0; i < words.length; i += 4) lines.push(words.slice(i, i + 4).map((_: any, j: number) => i + j));
  const idx = Math.max(0, words.findIndex((w: any) => w[2] >= t));
  const line = lines.find(l => l.includes(idx)) || lines[Math.floor(idx / 4)] || lines[0];
  return <AbsoluteFill style={{justifyContent: "flex-end", alignItems: "center", paddingBottom: H * 0.08, pointerEvents: "none"}}>
    <div style={{fontFamily: "DejaVu Sans, Arial, sans-serif", fontWeight: 900, fontSize: 64, textShadow: "0 4px 0 #111, 0 -4px 0 #111, 4px 0 0 #111, -4px 0 0 #111", textAlign: "center" as const, maxWidth: W - 40}}>
      {line.map(i => <span key={i} style={{color: i === idx ? "#ffd23f" : "#fff", display: "inline-block", transform: i === idx ? "scale(1.12)" : "none", margin: "0 10px"}}>{words[i][0]}</span>)}</div>
  </AbsoluteFill>;
};
''')
wf("renderer/sample.json", '''{"id":"test1","scenes":[
 {"kind":"scene","vo":"КРЫША ЧАЭС. У ТЕБЯ 90 СЕКУНД.","duration":4,"bg":{"kind":"town","colors":["#0b0d24","#1b2340"]},"hero":{"pose":"shock","hoodie":"#5b8a72","x":0.5,"y":0.62},"props":[{"type":"chimney","x":0.5,"y":0.3,"s":1.6}],"ui":{"timer":90,"pulse":112,"threshold":90},"stickers":["ПРАВИЛО №1 НЕ ОСТАНАВЛИВАЙСЯ"]},
 {"kind":"scene","vo":"ДО ОХОТНИЦЫ 3.8 КМ. ОНИ УЖЕ ИЩУТ ТЕБЯ.","duration":4,"bg":{"kind":"thermal","colors":["#120b26","#120b26"]},"ui":{"radar":3.8,"pulse":96},"props":[{"type":"phone","x":0.5,"y":0.5,"s":1.4}]},
 {"kind":"scene","vo":"ЧТО ВЫБЕРЕШЬ?","duration":4,"bg":{"kind":"room","colors":["#0a0c12","#0a0c12"]},"ui":{"choice":{"a":"ПОЙТИ ВТОРОЙ РАЗ","b":"ОТКАЗАТЬСЯ"}},"hero":{"pose":"idle","hoodie":"#d8a13a","x":0.5,"y":0.75}}
]}
''')

# ---------- python side ----------
wf("backend/app/services/cartoon/remotion.py", '''import httpx, wave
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
        ui = {}
        import re
        m = re.search(r"(\\d+)\\s*(?:секунд|сек\\b)", s.vo, re.I)
        if m: ui["timer"] = int(m.group(1))
        m = re.search(r"пульс[^\\d]*(\\d{2,3})", s.vo, re.I)
        if m: ui["pulse"] = int(m.group(1))
        m = re.search(r"(\\d+[.,]\\d+)\\s*км", s.vo, re.I)
        if m: ui["radar"] = m.group(1)
        if re.search(r"а\\s+или\\s+б", s.vo, re.I):
            ui["choice"] = {"a": "ПРОДОЛЖИТЬ", "b": "СТОП"}
        m = re.search(r"правил[^.]*?(\\d+)", s.vo, re.I)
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
    return out
''')

# config
patched = False
cf = ROOT / "backend/app/config.py"; t = cf.read_text(encoding="utf-8")
if "cartoon_engine" not in t:
    t = t.replace('    ollama_model: str = "llama3.1"', '    ollama_model: str = "llama3.1"\n    cartoon_engine: str = "pillow"')
    cf.write_text(t, encoding="utf-8"); print("patch  config.py: cartoon_engine")

# tasks.py branch
tp = ROOT / "backend/app/tasks.py"; t = tp.read_text(encoding="utf-8")
if "cartoon_engine" not in t:
    t = t.replace('        out, thumb, dur = render_cartoon(',
'''        engine = getattr(settings, "cartoon_engine", "pillow")
        if engine == "remotion":
            import subprocess as _sp, shutil as _sh
            from .services.cartoon.remotion import build_spec, render as remotion_render
            spec = build_spec(job_id, Script.model_validate(params["script"]))
            out = remotion_render(job_id, spec)
            dur = sum(float(x.get("duration", 3)) for x in spec["scenes"])
            thumb = workdir / "thumb.png"
            _sp.run([_sh.which("ffmpeg") or "ffmpeg", "-y", "-v", "error", "-i", str(out), "-ss", "0.5", "-frames:v", "1", str(thumb)], check=False, timeout=60)
        else:
            out, thumb, dur = render_cartoon(''', 1)
    tp.write_text(t, encoding="utf-8"); print("patch  tasks.py: remotion branch")

# compose: env + renderer service
cp = ROOT / "docker-compose.yml"; t = cp.read_text(encoding="utf-8")
if "CARTOON_ENGINE" not in t:
    t = t.replace("      OLLAMA_MODEL: qwen2.5:7b-instruct\n",
                  "      OLLAMA_MODEL: qwen2.5:7b-instruct\n      CARTOON_ENGINE: ${CARTOON_ENGINE:-remotion}\n")
if "  renderer:" not in t:
    t = t.replace("\nvolumes:\n", '''  renderer:
    build:
      context: ./renderer
      network: host
    ports:
      - "3001:3001"
    environment:
      CHROME: /usr/bin/chromium
    volumes:
      - storage:/app/public

volumes:
''', 1)
cp.write_text(t, encoding="utf-8"); print("patch  docker-compose.yml: renderer + env")

import py_compile
for m in ["tasks", "config"]:
    py_compile.compile(str(ROOT / f"backend/app/{m}.py"), doraise=True)
for m in ["remotion", "renderer", "llm", "schema", "sprites", "voice", "emoji", "bg", "music"]:
    py_compile.compile(str(ROOT / f"backend/app/services/cartoon/{m}.py"), doraise=True)
print("compile OK")
print("\nСборка (npm install + chromium, 5-10 мин, качает из сети)…")
subprocess.run(["docker", "compose", "up", "-d", "--build"], cwd=ROOT)
