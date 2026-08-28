from contextlib import redirect_stdout
import io
import json
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import patch

from techvideo.approval import approve_script, record_review, script_hash
from techvideo.cli import command_synthesize
from techvideo.errors import ApprovalError


class FakeClient:
    def __init__(self) -> None:
        self.texts: list[str] = []

    def synthesize(self, text, voice, pronunciation_tones):
        self.texts.append(text)
        return b"not-a-real-wav" * 8, {"service_audio_length_ms": 400}


class SynthesisWorkflowTests(unittest.TestCase):
    def test_each_punctuation_segment_causes_one_provider_call(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            root.joinpath("project.toml").write_text(
                """
[video]
width = 1920
height = 1080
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
                humanizer_skill="test-humanizer",
                humanizer_version="1",
                fact_checked_by="tester",
            )
            approve_script(
                review,
                script_dir / "approved.md",
                script_dir / "approval.json",
                confirmation=script_hash("甲，乙。"),
                approved_by="tester",
                editorial_record=editorial,
            )
            fake = FakeClient()

            def normalize(_raw: Path, output: Path, pause_ms: int) -> int:
                output.parent.mkdir(parents=True, exist_ok=True)
                output.write_bytes(b"processed-fixture")
                return 500 + pause_ms

            args = SimpleNamespace(project=str(root), dry_run=False, limit=None)
            with redirect_stdout(io.StringIO()), patch(
                "techvideo.cli.MiniMaxClient", return_value=fake
            ), patch("techvideo.cli.normalize_with_pause", side_effect=normalize):
                command_synthesize(args)

            self.assertEqual(["甲，", "乙。"], fake.texts)
            segments = json.loads(
                root.joinpath("build/segments.json").read_text(encoding="utf-8")
            )["segments"]
            self.assertEqual(["ready", "ready"], [item["status"] for item in segments])

            root.joinpath("script/approved.md").write_text("甲，乙！\n", encoding="utf-8")
            with self.assertRaises(ApprovalError):
                command_synthesize(args)


if __name__ == "__main__":
    unittest.main()
