export type VisualKind =
  | "panel"
  | "box"
  | "label"
  | "circle"
  | "code"
  | "image"
  | "video";

export type VisualObject = {
  id: string;
  kind: VisualKind;
  label?: string;
  x: number;
  y: number;
  w: number;
  h: number;
  opacity?: number;
  accent?: boolean;
  asset?: string;
};

export type SceneEvent = {
  id: string;
  title: string;
  start_ms: number;
  end_ms: number;
  transition?: "cut" | "focus" | "camera" | "morph";
  sfx?: string;
  objects: VisualObject[];
};

export type Timeline = {
  version: 1;
  project: {id: string; topic: string};
  canvas: {
    width: number;
    height: number;
    fps: number;
    aspect_ratio: "16:9";
  };
  duration_ms: number;
  duration_frames: number;
  progress_bar: boolean;
  segments: Array<{
    id: string;
    text: string;
    start_ms: number;
    end_ms: number;
    duration_ms: number;
  }>;
  events: SceneEvent[];
};
