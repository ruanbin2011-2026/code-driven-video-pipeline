// Remotion example: sentence-by-sentence title reveal driven by the
// timeline JSON exported from tools/srt_utils.py.
// Motion principles: ease-out entrances, slight stagger, no bounce —
// academic-report tone. Text leads; visuals support each sentence.
import React from "react";
import { AbsoluteFill, Sequence, interpolate, useCurrentFrame, useVideoConfig } from "remotion";

export type Sentence = {
  index: number;
  start: number; // seconds
  end: number;   // seconds
  text: string;
};

const SentenceTitle: React.FC<{ sentence: Sentence }> = ({ sentence }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const enter = Math.round(0.45 * fps); // 0.45s ease-in
  const opacity = interpolate(frame, [0, enter], [0, 1], {
    extrapolateRight: "clamp",
    easing: (t) => 1 - Math.pow(1 - t, 3), // cubic ease-out
  });
  const translateY = interpolate(frame, [0, enter], [24, 0], {
    extrapolateRight: "clamp",
    easing: (t) => 1 - Math.pow(1 - t, 3),
  });
  return (
    <AbsoluteFill style={{ justifyContent: "flex-end", padding: 96 }}>
      <div style={{ opacity, transform: `translateY(${translateY}px)` }}>
        <div style={{ fontSize: 64, lineHeight: 1.35, fontWeight: 600 }}>{sentence.text}</div>
      </div>
    </AbsoluteFill>
  );
};

export const SubtitleScene: React.FC<{ timeline: Sentence[] }> = ({ timeline }) => {
  const { fps } = useVideoConfig();
  return (
    <AbsoluteFill style={{ backgroundColor: "#f7f5f0", color: "#1c2430" }}>
      {timeline.map((s) => (
        <Sequence
          key={s.index}
          from={Math.round(s.start * fps)}
          durationInFrames={Math.max(1, Math.round((s.end - s.start) * fps))}
        >
          <SentenceTitle sentence={s} />
        </Sequence>
      ))}
    </AbsoluteFill>
  );
};
