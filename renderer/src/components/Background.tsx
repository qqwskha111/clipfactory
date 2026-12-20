import React from "react";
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
