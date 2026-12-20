import React from "react";
import {Composition} from "remotion";
import {Video} from "./Video";
export const Root = () => (
  <Composition id="Cartoon" component={Video} width={1080} height={1920} fps={30} sampleRate={48000}
    calculateMetadata={({props}: any) => ({
      durationInFrames: Math.ceil((props.scenes || []).reduce((a: number, s: any) => a + (s.duration || 3), 0) * 30),
      props})}
    defaultProps={{scenes: [{kind: "scene", vo: "Тест", duration: 2, bg: {kind: "town", colors: ["#0b0d24", "#1b2340"]}}]}} />
);
