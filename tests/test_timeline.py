import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from techvideo.config import load_config
from techvideo.timeline import build_timeline


class TimelineTests(unittest.TestCase):
    def test_events_resolve_from_measured_segment_boundaries(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            root.joinpath("project.toml").write_text(
                """
[project]
id = "timeline-test"
topic = "timing"
[video]
width = 1280
height = 720
fps = 30
bgm = false
[workflow]
require_script_approval = true
[paths]
renderer_manifest = "renderer/timeline.json"
""",
                encoding="utf-8",
            )
            build = root / "build"
            build.mkdir()
            segments = {
                "version": 1,
                "segments": [
                    {"id": "seg-001", "text": "甲，", "status": "ready", "duration_ms": 900, "pause_ms": 100, "audio_file": "build/audio/segments/seg-001.wav"},
                    {"id": "seg-002", "text": "乙。", "status": "ready", "duration_ms": 1100, "pause_ms": 260, "audio_file": "build/audio/segments/seg-002.wav"}
                ]
            }
            root.joinpath("build/segments.json").write_text(json.dumps(segments), encoding="utf-8")
            asset = root / "assets" / "images" / "demo.bin"
            asset.parent.mkdir(parents=True)
            asset.write_bytes(b"renderer-asset")
            root.joinpath("scene_plan.json").write_text(
                json.dumps(
                    {
                        "version": 1,
                        "events": [
                            {"id": "one", "from_segment": "seg-001", "through_segment": "seg-001", "title": "one", "objects": [{"id": "anchor", "kind": "box", "x": 1, "y": 1, "w": 1, "h": 1}]},
                            {"id": "two", "from_segment": "seg-002", "through_segment": "seg-002", "title": "two", "objects": [{"id": "anchor", "kind": "image", "asset": "assets/images/demo.bin", "x": 2, "y": 2, "w": 1, "h": 1}]}
                        ]
                    }
                ),
                encoding="utf-8",
            )
            config = load_config(root)
            with patch("techvideo.timeline.concat_wavs", return_value=2000):
                timeline = build_timeline(config)
            self.assertEqual(2000, timeline["duration_ms"])
            self.assertEqual((0, 900), (timeline["events"][0]["start_ms"], timeline["events"][0]["end_ms"]))
            self.assertEqual((900, 2000), (timeline["events"][1]["start_ms"], timeline["events"][1]["end_ms"]))
            srt = root.joinpath("build/subtitles.srt").read_text(encoding="utf-8")
            self.assertIn("00:00:00,900 --> 00:00:02,000", srt)
            renderer_timeline = json.loads(
                root.joinpath("renderer/timeline.json").read_text(encoding="utf-8")
            )
            self.assertEqual(
                "assets/timeline-test/images/demo.bin",
                renderer_timeline["events"][1]["objects"][0]["asset"],
            )
            self.assertEqual(
                b"renderer-asset",
                root.joinpath("renderer/assets/timeline-test/images/demo.bin").read_bytes(),
            )


if __name__ == "__main__":
    unittest.main()
