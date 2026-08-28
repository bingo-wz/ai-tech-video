import React from "react";
import {Img, OffthreadVideo, Sequence, staticFile} from "remotion";
import type {VisualObject} from "../types";

export type RenderObject = VisualObject & {
  renderOpacity: number;
  mediaStartFrame?: number;
};

const commonStyle = (object: RenderObject): React.CSSProperties => ({
  position: "absolute",
  left: object.x - object.w / 2,
  top: object.y - object.h / 2,
  width: object.w,
  height: object.h,
  opacity: object.renderOpacity,
  borderColor: object.accent ? "#73D2FF" : "rgba(168,176,200,0.32)",
  boxShadow: object.accent
    ? "0 0 0 2px rgba(115,210,255,0.22), 0 24px 70px rgba(21,144,190,0.20)"
    : "0 18px 55px rgba(0,0,0,0.18)",
  transform: `scale(${object.accent ? 1.015 : 1})`,
  transition: "none"
});

const assetSource = (asset: string): string => {
  if (/^(https?:|data:|blob:)/.test(asset)) return asset;
  return staticFile(asset.replace(/^\/+/, ""));
};

export const ObjectWorld: React.FC<{objects: RenderObject[]}> = ({objects}) => {
  return (
    <>
      {objects.map((object) => {
        if (object.kind === "image" && object.asset) {
          return (
            <Img
              key={object.id}
              src={assetSource(object.asset)}
              style={{...commonStyle(object), objectFit: "cover", borderRadius: 24}}
            />
          );
        }
        if (object.kind === "video" && object.asset) {
          return (
            <Sequence key={object.id} from={object.mediaStartFrame ?? 0} layout="none">
              <OffthreadVideo
                src={assetSource(object.asset)}
                muted
                style={{...commonStyle(object), objectFit: "cover", borderRadius: 24}}
              />
            </Sequence>
          );
        }
        const className = `visual-object visual-${object.kind}${object.accent ? " is-accent" : ""}`;
        return (
          <div key={object.id} className={className} style={commonStyle(object)}>
            {object.label}
          </div>
        );
      })}
    </>
  );
};
