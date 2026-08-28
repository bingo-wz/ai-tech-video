import type {Timeline} from "./types";

export const defaultTimeline: Timeline = {
  version: 1,
  project: {id: "preview", topic: "AI Tech Video continuous visual preview"},
  canvas: {width: 1920, height: 1080, fps: 30, aspect_ratio: "16:9"},
  duration_ms: 6000,
  duration_frames: 180,
  progress_bar: true,
  segments: [
    {id: "seg-001", text: "Preview", start_ms: 0, end_ms: 6000, duration_ms: 6000}
  ],
  events: [
    {
      id: "preview",
      title: "Continuous visual world",
      start_ms: 0,
      end_ms: 6000,
      transition: "focus",
      objects: [
        {id: "world", kind: "panel", label: "Technical concept", x: 960, y: 540, w: 1420, h: 680},
        {id: "focus", kind: "box", label: "Stable object ID", x: 960, y: 560, w: 620, h: 260, accent: true}
      ]
    }
  ]
};
