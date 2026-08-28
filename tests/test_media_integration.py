import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from techvideo.approval import approve_script, record_review, script_hash
from techvideo.config import load_config
from techvideo.media import compose_video, generate_procedural_sfx, mix_narration_and_sfx
from techvideo.segments import segments_document
from techvideo.timeline import atomic_json, build_timeline, sfx_cues


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg is required")
class MediaIntegrationTests(unittest.TestCase):
    def test_synthetic_audio_to_final_mp4_without_bgm(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            root.joinpath("project.toml").write_text(
                """
[project]
id = "media-test"
topic = "media test"
[video]
width = 320
height = 180
fps = 30
subtitle_mode = "soft"
bgm = false
[workflow]
require_script_approval = true
""",
                encoding="utf-8",
            )
            script_dir = root / "script"
            script_dir.mkdir()
            review = script_dir / "review.md"
            review.write_text("甲，乙。\n", encoding="utf-8")
            editorial = record_review(
                review,
                script_dir / "review.json",
                humanizer_skill="automated-test-humanizer",
                humanizer_version="fixture",
                fact_checked_by="automated-test-fixture",
            )
            approve_script(
                review,
                script_dir / "approved.md",
                script_dir / "approval.json",
                confirmation=script_hash("甲，乙。"),
                approved_by="automated-test-fixture",
                editorial_record=editorial,
            )
            document = segments_document("甲，乙。")
            segment_dir = root / "build" / "audio" / "segments"
            segment_dir.mkdir(parents=True)
            for index, segment in enumerate(document["segments"], start=1):
                output = segment_dir / f"{segment['id']}.wav"
                seconds = 0.22 + index * 0.03
                subprocess.run(
                    [
                        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                        "-f", "lavfi", "-i", f"sine=frequency={420 + index * 80}:duration={seconds}:sample_rate=48000",
                        "-ac", "1", "-c:a", "pcm_s16le", str(output)
                    ],
                    check=True,
                )
                probe = subprocess.run(
                    ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(output)],
                    check=True,
                    capture_output=True,
                    text=True,
                )
                segment.update(
                    status="ready",
                    duration_ms=round(float(probe.stdout.strip()) * 1000),
                    audio_file=str(output.relative_to(root)),
                )
            atomic_json(root / "build" / "segments.json", document)
            root.joinpath("scene_plan.json").write_text(
                json.dumps(
                    {
                        "version": 1,
                        "events": [
                            {"id": "a", "from_segment": "seg-001", "through_segment": "seg-001", "title": "A", "objects": [{"id": "anchor", "kind": "box", "x": 100, "y": 90, "w": 80, "h": 50}]},
                            {"id": "b", "from_segment": "seg-002", "through_segment": "seg-002", "title": "B", "sfx": "soft-tick.wav", "objects": [{"id": "anchor", "kind": "box", "x": 220, "y": 90, "w": 80, "h": 50}]}
                        ]
                    }
                ),
                encoding="utf-8",
            )
            config = load_config(root)
            generate_procedural_sfx(root / "assets" / "sfx")
            timeline = build_timeline(config)

            visual = root / "build" / "visual.mp4"
            subprocess.run(
                [
                    "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                    "-f", "lavfi", "-i",
                    f"color=c=0x0b1020:s=320x180:r=30:d={timeline['duration_ms'] / 1000}",
                    "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(visual)
                ],
                check=True,
            )
            master = root / "build" / "audio" / "audio_master.wav"
            mix_narration_and_sfx(
                root / str(timeline["audio"]["narration"]),
                sfx_cues(config, timeline),
                master,
            )
            final = root / "build" / "final.mp4"
            compose_video(
                visual,
                master,
                root / "build" / "subtitles.srt",
                final,
                subtitle_mode="soft",
            )
            probe = subprocess.run(
                ["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height", "-of", "json", str(final)],
                check=True,
                capture_output=True,
                text=True,
            )
            streams = json.loads(probe.stdout)["streams"]
            self.assertEqual({"audio", "subtitle", "video"}, {item["codec_type"] for item in streams})
            video = next(item for item in streams if item["codec_type"] == "video")
            self.assertEqual((320, 180), (video["width"], video["height"]))


if __name__ == "__main__":
    unittest.main()
