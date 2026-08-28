"""Compose the diagram-first visual render with the approved one-shot voice."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

REPOSITORY_ROOT = Path(__file__).resolve().parents[3]
if str(REPOSITORY_ROOT) not in sys.path:
    sys.path.insert(0, str(REPOSITORY_ROOT))

from techvideo.approval import verify_approval
from techvideo.config import load_config
from techvideo.media import compose_video, mix_narration_and_sfx
from techvideo.timeline import load_json, sfx_cues


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--visual",
        type=Path,
        default=REPOSITORY_ROOT / "apps/renderer/out/jvm-manim-visuals.mp4",
    )
    args = parser.parse_args()
    config = load_config(Path(__file__).resolve().parents[1])
    verify_approval(config.approved_script, config.approval_receipt)
    timeline = load_json(config.build_dir / "timeline-one-shot.json")
    narration = config.root / timeline["audio"]["narration"]
    audio_master = config.build_dir / "audio" / "audio-master-one-shot.wav"
    mix_narration_and_sfx(narration, sfx_cues(config, timeline), audio_master)
    output = config.build_dir / "final-manim.mp4"
    compose_video(
        args.visual.resolve(),
        audio_master,
        config.build_dir / "subtitles-one-shot.srt",
        output,
        subtitle_mode="burn",
        fonts_dir=REPOSITORY_ROOT / "apps/renderer/src/assets/fonts",
    )
    print(output)


if __name__ == "__main__":
    main()
