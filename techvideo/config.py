from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import tomllib

from .errors import ConfigError


@dataclass(frozen=True)
class VideoConfig:
    width: int = 1920
    height: int = 1080
    fps: int = 30
    progress_bar: bool = True
    subtitle_mode: str = "burn"


@dataclass(frozen=True)
class VoiceConfig:
    model: str = "speech-2.6-turbo"
    voice_id: str = "Podcast_girl"
    speed: float = 1.0
    volume: float = 1.0
    pitch: int = 0
    sample_rate: int = 32000
    bitrate: int = 128000
    audio_format: str = "wav"
    channel: int = 1


@dataclass(frozen=True)
class ProjectConfig:
    root: Path
    project_id: str
    topic: str
    video: VideoConfig
    voice: VoiceConfig
    require_script_approval: bool
    renderer_manifest: Path | None

    @property
    def script_dir(self) -> Path:
        return self.root / "script"

    @property
    def review_script(self) -> Path:
        return self.script_dir / "review.md"

    @property
    def review_record(self) -> Path:
        return self.script_dir / "review.json"

    @property
    def approved_script(self) -> Path:
        return self.script_dir / "approved.md"

    @property
    def approval_receipt(self) -> Path:
        return self.script_dir / "approval.json"

    @property
    def build_dir(self) -> Path:
        return self.root / "build"

    @property
    def scene_plan(self) -> Path:
        return self.root / "scene_plan.json"


def _section(data: dict, name: str) -> dict:
    value = data.get(name, {})
    if not isinstance(value, dict):
        raise ConfigError(f"[{name}] must be a TOML table")
    return value


def load_config(project: str | Path) -> ProjectConfig:
    root = Path(project).expanduser().resolve()
    config_path = root / "project.toml"
    if not config_path.is_file():
        raise ConfigError(f"missing project config: {config_path}")

    with config_path.open("rb") as handle:
        data = tomllib.load(handle)

    project_data = _section(data, "project")
    video_data = _section(data, "video")
    voice_data = _section(data, "voice")
    workflow_data = _section(data, "workflow")
    paths_data = _section(data, "paths")

    width = int(video_data.get("width", 1920))
    height = int(video_data.get("height", 1080))
    fps = int(video_data.get("fps", 30))
    if width <= 0 or height <= 0 or fps <= 0:
        raise ConfigError("video width, height and fps must be positive")
    if width * 9 != height * 16:
        raise ConfigError(f"canvas must be exactly 16:9, got {width}x{height}")
    if bool(video_data.get("bgm", False)):
        raise ConfigError("BGM is forbidden by this workflow; set video.bgm = false")

    subtitle_mode = str(video_data.get("subtitle_mode", "burn"))
    if subtitle_mode not in {"burn", "soft"}:
        raise ConfigError("video.subtitle_mode must be 'burn' or 'soft'")

    require_approval = bool(workflow_data.get("require_script_approval", True))
    if not require_approval:
        raise ConfigError("workflow.require_script_approval must remain true")

    audio_format = str(voice_data.get("audio_format", "wav")).lower()
    if audio_format != "wav":
        raise ConfigError("the current normalization pipeline requires WAV provider output")

    renderer_value = paths_data.get("renderer_manifest")
    renderer_manifest = None
    if renderer_value:
        renderer_manifest = (root / str(renderer_value)).resolve()

    return ProjectConfig(
        root=root,
        project_id=str(project_data.get("id", root.name)),
        topic=str(project_data.get("topic", "")),
        video=VideoConfig(
            width=width,
            height=height,
            fps=fps,
            progress_bar=bool(video_data.get("progress_bar", True)),
            subtitle_mode=subtitle_mode,
        ),
        voice=VoiceConfig(
            model=str(voice_data.get("model", "speech-2.6-turbo")),
            voice_id=str(voice_data.get("voice_id", "Podcast_girl")),
            speed=float(voice_data.get("speed", 1.0)),
            volume=float(voice_data.get("volume", 1.0)),
            pitch=int(voice_data.get("pitch", 0)),
            sample_rate=int(voice_data.get("sample_rate", 32000)),
            bitrate=int(voice_data.get("bitrate", 128000)),
            audio_format=audio_format,
            channel=int(voice_data.get("channel", 1)),
        ),
        require_script_approval=require_approval,
        renderer_manifest=renderer_manifest,
    )
