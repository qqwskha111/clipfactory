import React from "react";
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
    out.push(<div key="pl" style={{...box, left: "50%", top: H * 0.30, transform: "translateX(-50%)", width: W * 0.72, height: H * 0.26, border: "4px solid #3ddc84", borderRadius: 20, background: "rgba(8,14,18,.72)", textAlign: "center" as const, padding: 16}}>
      <div style={{color: "#9fb6c4", fontSize: 34, fontWeight: 700}}>ПУЛЬС</div>
      <div style={{color: v > (ui.threshold || 90) ? "#ff4d4d" : "#3ddc84", fontSize: 120, lineHeight: "120px"}}>{v}</div>
      <div style={{color: "#9fb6c4", fontSize: 26}}>уд/мин</div>
      <svg width="100%" height="90" style={{position: "absolute", bottom: 10, left: 0}}>
        <line x1={0} y1={60} x2={W * 0.84} y2={60} stroke="#ffd23f" strokeWidth={3} strokeDasharray="8 6" />
        <text x={12} y={52} fill="#ffd23f" fontSize={22} fontWeight={800}>ПОРОГ {(ui.threshold || 90)}</text>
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
