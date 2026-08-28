from pathlib import Path
import tempfile
import unittest

from techvideo.config import load_config
from techvideo.errors import ConfigError


def write_project(root: Path, video: str = "") -> None:
    root.joinpath("project.toml").write_text(
        """
[project]
id = "test"
topic = "test topic"
[video]
width = 1920
height = 1080
fps = 30
bgm = false
"""
        + video
        + """
[workflow]
require_script_approval = true
""",
        encoding="utf-8",
    )


class ConfigTests(unittest.TestCase):
    def test_default_constraints(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            write_project(root)
            config = load_config(root)
            self.assertEqual((1920, 1080), (config.video.width, config.video.height))
            self.assertTrue(config.require_script_approval)
            self.assertEqual("Podcast_girl", config.voice.voice_id)

    def test_non_16_by_9_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            root.joinpath("project.toml").write_text(
                """
[video]
width = 1920
height = 1200
[workflow]
require_script_approval = true
""",
                encoding="utf-8",
            )
            with self.assertRaises(ConfigError):
                load_config(root)

    def test_bgm_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            root.joinpath("project.toml").write_text(
                """
[video]
width = 1920
height = 1080
bgm = true
[workflow]
require_script_approval = true
""",
                encoding="utf-8",
            )
            with self.assertRaises(ConfigError):
                load_config(root)

    def test_disabling_approval_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            root.joinpath("project.toml").write_text(
                """
[video]
width = 1920
height = 1080
[workflow]
require_script_approval = false
""",
                encoding="utf-8",
            )
            with self.assertRaises(ConfigError):
                load_config(root)


if __name__ == "__main__":
    unittest.main()
