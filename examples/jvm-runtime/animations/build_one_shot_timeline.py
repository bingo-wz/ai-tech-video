"""Retarget the approved clause timeline to a one-shot narration.

The approved text is unchanged. Clause boundaries are proportionally mapped
from the measured segmented reference so subtitles and visual events remain
deterministic even when the one-shot provider response has no persisted marks.
"""

from __future__ import annotations

import copy
import math
from pathlib import Path
import sys

REPOSITORY_ROOT = Path(__file__).resolve().parents[3]
if str(REPOSITORY_ROOT) not in sys.path:
    sys.path.insert(0, str(REPOSITORY_ROOT))

from techvideo.approval import verify_approval
from techvideo.config import load_config
from techvideo.media import duration_ms
from techvideo.timeline import atomic_json, load_json, write_srt


def main() -> None:
    config = load_config(Path(__file__).resolve().parents[1])
    verify_approval(config.approved_script, config.approval_receipt)
    source = load_json(config.build_dir / "timeline.json")
    narration = config.build_dir / "audio" / "full-script-one-shot.wav"
    measured_total = duration_ms(narration)
    source_total = int(source["duration_ms"])
    if source_total <= 0:
        raise ValueError("source timeline has no positive duration")
    scale = measured_total / source_total

    timeline = copy.deepcopy(source)
    timeline["project"]["id"] = f"{timeline['project']['id']}-manim"
    timeline["duration_ms"] = measured_total
    timeline["duration_frames"] = math.ceil(measured_total * timeline["canvas"]["fps"] / 1000)
    timeline["audio"]["narration"] = "build/audio/full-script-one-shot.wav"
    timeline["visual_workflow"] = "diagram-first-persistent-object-transformations"

    for segment in timeline["segments"]:
        start = round(int(segment["start_ms"]) * scale)
        end = round(int(segment["end_ms"]) * scale)
        segment["start_ms"] = start
        segment["end_ms"] = end
        segment["duration_ms"] = max(1, end - start)
    timeline["segments"][-1]["end_ms"] = measured_total
    timeline["segments"][-1]["duration_ms"] = measured_total - timeline["segments"][-1]["start_ms"]

    for event in timeline["events"]:
        event["start_ms"] = round(int(event["start_ms"]) * scale)
        event["end_ms"] = round(int(event["end_ms"]) * scale)
    timeline["events"][-1]["end_ms"] = measured_total

    output = config.build_dir / "timeline-one-shot.json"
    subtitles = config.build_dir / "subtitles-one-shot.srt"
    atomic_json(output, timeline)
    write_srt(timeline["segments"], subtitles)
    print(f"one-shot timeline: {measured_total} ms, scale={scale:.6f}")
    print(output)
    print(subtitles)


if __name__ == "__main__":
    main()
