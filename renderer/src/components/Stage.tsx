import React from "react";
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
