import React from "react";
import {Composition} from "remotion";
import {defaultTimeline} from "./default-timeline";
import {TechExplainer} from "./video";
import {JVMManimExplainer} from "./jvm-manim";
import type {Timeline} from "./types";
import "./styles.css";

const assertTimeline = (timeline: Timeline): void => {
  if (timeline.canvas.width * 9 !== timeline.canvas.height * 16) {
    throw new Error(`Timeline canvas must be 16:9, got ${timeline.canvas.width}x${timeline.canvas.height}`);
  }
  if (timeline.duration_ms <= 0 || timeline.duration_frames <= 0 || timeline.events.length === 0) {
    throw new Error("Timeline must contain a positive duration and at least one event");
  }
};

export const RemotionRoot: React.FC = () => {
  return (
    <>
      <Composition
        id="TechExplainer"
        component={TechExplainer}
        defaultProps={defaultTimeline}
        width={defaultTimeline.canvas.width}
        height={defaultTimeline.canvas.height}
        fps={defaultTimeline.canvas.fps}
        durationInFrames={defaultTimeline.duration_frames}
        calculateMetadata={({props}) => {
          const timeline = props as Timeline;
          assertTimeline(timeline);
          return {width: timeline.canvas.width, height: timeline.canvas.height, fps: timeline.canvas.fps,
            durationInFrames: Math.ceil((timeline.duration_ms * timeline.canvas.fps) / 1000)};
        }}
      />
      <Composition
        id="JVMManimExplainer"
        component={JVMManimExplainer}
        defaultProps={defaultTimeline}
        width={defaultTimeline.canvas.width}
        height={defaultTimeline.canvas.height}
        fps={defaultTimeline.canvas.fps}
        durationInFrames={defaultTimeline.duration_frames}
        calculateMetadata={({props}) => {
          const timeline = props as Timeline;
          assertTimeline(timeline);
          return {width: timeline.canvas.width, height: timeline.canvas.height, fps: timeline.canvas.fps,
            durationInFrames: Math.ceil((timeline.duration_ms * timeline.canvas.fps) / 1000)};
        }}
      />
    </>
  );
};
