import React from "react";
import {AbsoluteFill, Easing, interpolate, useCurrentFrame, useVideoConfig} from "remotion";
import {ObjectWorld, type RenderObject} from "./components/object-world";
import type {SceneEvent, Timeline, VisualObject} from "./types";

const byId = (objects: VisualObject[]): Map<string, VisualObject> =>
  new Map(objects.map((object) => [object.id, object]));

const hiddenFrom = (object: VisualObject): VisualObject => ({
  ...object,
  y: object.y + 24,
  opacity: 0
});

const blendObject = (
  previous: VisualObject | undefined,
  current: VisualObject | undefined,
  progress: number
): RenderObject => {
  const from = previous ?? hiddenFrom(current as VisualObject);
  const to = current ?? {...(previous as VisualObject), opacity: 0, y: (previous as VisualObject).y - 18};
  const mix = (a: number, b: number): number => a + (b - a) * progress;
  return {
    ...to,
    label: progress < 0.5 ? from.label : to.label,
    kind: progress < 0.5 ? from.kind : to.kind,
    asset: progress < 0.5 ? from.asset : to.asset,
    x: mix(from.x, to.x),
    y: mix(from.y, to.y),
    w: mix(from.w, to.w),
    h: mix(from.h, to.h),
    accent: progress < 0.5 ? from.accent : to.accent,
    renderOpacity: mix(from.opacity ?? 1, to.opacity ?? 1)
  };
};

const activeEventIndex = (events: SceneEvent[], timeMs: number): number => {
  let index = 0;
  for (let cursor = 0; cursor < events.length; cursor += 1) {
    if (events[cursor].start_ms <= timeMs) index = cursor;
    else break;
  }
  return index;
};

export const TechExplainer: React.FC<Timeline> = (timeline) => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames} = useVideoConfig();
  const timeMs = (frame * 1000) / fps;
  const eventIndex = activeEventIndex(timeline.events, timeMs);
  const current = timeline.events[eventIndex];
  const previous = timeline.events[Math.max(0, eventIndex - 1)];
  const transitionMs = current.transition === "cut" ? 1 : current.transition === "camera" ? 680 : 480;
  const linear = interpolate(
    timeMs,
    [current.start_ms, current.start_ms + transitionMs],
    [0, 1],
    {extrapolateLeft: "clamp", extrapolateRight: "clamp"}
  );
  const progress = Easing.bezier(0.22, 1, 0.36, 1)(linear);
  const previousObjects = byId(previous.objects);
  const currentObjects = byId(current.objects);
  const objectIds = Array.from(new Set([...previousObjects.keys(), ...currentObjects.keys()]));
  const objects = objectIds.map((id) => {
    const object = blendObject(
      previousObjects.get(id),
      currentObjects.get(id),
      eventIndex === 0 ? 1 : progress
    );
    if (object.kind === "video" && object.asset) {
      const firstEvent = timeline.events.find((event) =>
        event.objects.some((candidate) => candidate.id === id && candidate.asset === object.asset)
      );
      object.mediaStartFrame = Math.floor(((firstEvent?.start_ms ?? 0) * fps) / 1000);
    }
    return object;
  });
  const overallProgress = Math.min(1, (frame + 1) / durationInFrames);

  return (
    <AbsoluteFill className="canvas">
      <div className="grid" />
      <div className="topic-kicker">{timeline.project.topic}</div>
      <div className="event-title">{current.title}</div>
      <ObjectWorld objects={objects} />
      {timeline.progress_bar ? (
        <div className="progress-track">
          <div className="progress-value" style={{transform: `scaleX(${overallProgress})`}} />
        </div>
      ) : null}
    </AbsoluteFill>
  );
};
