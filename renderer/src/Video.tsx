import React from "react";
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
