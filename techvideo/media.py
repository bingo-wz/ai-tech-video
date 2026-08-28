from __future__ import annotations

import json
from pathlib import Path
import shutil
import subprocess
import tempfile

from .errors import WorkflowError


def require_program(name: str) -> str:
    path = shutil.which(name)
    if not path:
        raise WorkflowError(f"required program is not installed: {name}")
    return path


def _run(command: list[str]) -> None:
    try:
        subprocess.run(command, check=True, capture_output=True, text=True)
    except subprocess.CalledProcessError as exc:
        detail = (exc.stderr or exc.stdout or "unknown media error").strip()
        raise WorkflowError(f"media command failed: {detail}") from exc


def duration_ms(path: Path) -> int:
    ffprobe = require_program("ffprobe")
    try:
        result = subprocess.run(
            [
                ffprobe,
                "-v",
                "error",
                "-show_entries",
                "format=duration",
                "-of",
                "json",
                str(path),
            ],
            check=True,
            capture_output=True,
            text=True,
        )
        value = float(json.loads(result.stdout)["format"]["duration"])
    except (subprocess.CalledProcessError, KeyError, ValueError, json.JSONDecodeError) as exc:
        raise WorkflowError(f"cannot probe media duration: {path}") from exc
    return max(1, round(value * 1000))


def normalize_with_pause(source: Path, destination: Path, pause_ms: int) -> int:
    ffmpeg = require_program("ffmpeg")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="techvideo-audio-", dir=destination.parent) as temp:
        normalized = Path(temp) / "normalized.wav"
        _run(
            [
                ffmpeg,
                "-y",
                "-hide_banner",
                "-loglevel",
                "error",
                "-i",
                str(source),
                "-vn",
                "-ac",
                "1",
                "-ar",
                "48000",
                "-c:a",
                "pcm_s16le",
                str(normalized),
            ]
        )
        output = Path(temp) / "with-pause.wav"
        if pause_ms > 0:
            _run(
                [
                    ffmpeg,
                    "-y",
                    "-hide_banner",
                    "-loglevel",
                    "error",
                    "-i",
                    str(normalized),
                    "-af",
                    f"apad=pad_dur={pause_ms / 1000:.3f}",
                    "-ac",
                    "1",
                    "-ar",
                    "48000",
                    "-c:a",
                    "pcm_s16le",
                    str(output),
                ]
            )
        else:
            shutil.copy2(normalized, output)
        output.replace(destination)
    return duration_ms(destination)


def _concat_quote(path: Path) -> str:
    return str(path.resolve()).replace("'", "'\\''")


def concat_wavs(sources: list[Path], destination: Path) -> int:
    if not sources:
        raise WorkflowError("no audio clips to concatenate")
    ffmpeg = require_program("ffmpeg")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        "w", encoding="utf-8", suffix=".txt", delete=False, dir=destination.parent
    ) as handle:
        for source in sources:
            if not source.is_file():
                raise WorkflowError(f"missing audio clip: {source}")
            handle.write(f"file '{_concat_quote(source)}'\n")
        concat_file = Path(handle.name)
    try:
        _run(
            [
                ffmpeg,
                "-y",
                "-hide_banner",
                "-loglevel",
                "error",
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                str(concat_file),
                "-ac",
                "1",
                "-ar",
                "48000",
                "-c:a",
                "pcm_s16le",
                str(destination),
            ]
        )
    finally:
        concat_file.unlink(missing_ok=True)
    return duration_ms(destination)


def mix_narration_and_sfx(
    narration: Path,
    cues: list[tuple[Path, int]],
    destination: Path,
    *,
    sfx_gain: float = 0.28,
) -> None:
    ffmpeg = require_program("ffmpeg")
    destination.parent.mkdir(parents=True, exist_ok=True)
    if not cues:
        _run(
            [
                ffmpeg,
                "-y",
                "-hide_banner",
                "-loglevel",
                "error",
                "-i",
                str(narration),
                "-c:a",
                "pcm_s16le",
                str(destination),
            ]
        )
        return

    command = [ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-i", str(narration)]
    for cue, _ in cues:
        if not cue.is_file():
            raise WorkflowError(f"missing transition SFX: {cue}")
        command.extend(["-i", str(cue)])

    filters: list[str] = []
    labels: list[str] = ["[0:a]"]
    for index, (_, at_ms) in enumerate(cues, start=1):
        label = f"sfx{index}"
        filters.append(
            f"[{index}:a]aformat=sample_rates=48000:channel_layouts=mono,"
            f"volume={sfx_gain},adelay={at_ms}:all=1[{label}]"
        )
        labels.append(f"[{label}]")
    filters.append(
        "".join(labels)
        + f"amix=inputs={len(labels)}:duration=first:normalize=0,alimiter=limit=0.95[mix]"
    )
    command.extend(
        [
            "-filter_complex",
            ";".join(filters),
            "-map",
            "[mix]",
            "-ac",
            "1",
            "-ar",
            "48000",
            "-c:a",
            "pcm_s16le",
            str(destination),
        ]
    )
    _run(command)


def _filter_path(path: Path) -> str:
    return (
        str(path.resolve())
        .replace("\\", "\\\\")
        .replace(":", "\\:")
        .replace("'", "\\'")
        .replace(",", "\\,")
    )


def compose_video(
    visual: Path,
    audio: Path,
    subtitles: Path,
    destination: Path,
    *,
    subtitle_mode: str,
    fonts_dir: Path | None = None,
) -> None:
    ffmpeg = require_program("ffmpeg")
    destination.parent.mkdir(parents=True, exist_ok=True)
    command = [
        ffmpeg,
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-i",
        str(visual),
        "-i",
        str(audio),
    ]
    soft_subtitles = subtitle_mode == "soft"
    if not soft_subtitles:
        style = "FontName=Noto Sans CJK SC,FontSize=22,Outline=2,Shadow=0,MarginV=42"
        font_option = ""
        if fonts_dir is not None:
            if not fonts_dir.is_dir():
                raise WorkflowError(f"subtitle fonts directory does not exist: {fonts_dir}")
            font_option = f":fontsdir='{_filter_path(fonts_dir)}'"
        command.extend(
            [
                "-vf",
                f"subtitles='{_filter_path(subtitles)}'{font_option}:force_style='{style}'",
            ]
        )
    else:
        command.extend(["-i", str(subtitles)])
    command.extend(
        [
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
        ]
    )
    if soft_subtitles:
        command.extend(
            [
                "-map",
                "2:0",
                "-c:s",
                "mov_text",
                "-metadata:s:s:0",
                "language=zho",
            ]
        )
    command.extend(
        [
            "-c:v",
            "libx264",
            "-preset",
            "medium",
            "-crf",
            "18",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-shortest",
            "-movflags",
            "+faststart",
            str(destination),
        ]
    )
    _run(command)


def generate_procedural_sfx(destination_dir: Path) -> list[Path]:
    """Create two tiny, original transition cues without downloading assets."""
    ffmpeg = require_program("ffmpeg")
    destination_dir.mkdir(parents=True, exist_ok=True)
    whoosh = destination_dir / "soft-whoosh.wav"
    tick = destination_dir / "soft-tick.wav"
    _run(
        [
            ffmpeg,
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-f",
            "lavfi",
            "-i",
            "anoisesrc=color=pink:duration=0.42:amplitude=0.22",
            "-af",
            "highpass=f=280,lowpass=f=4200,afade=t=in:st=0:d=0.06,afade=t=out:st=0.12:d=0.30,volume=0.55",
            "-ac",
            "1",
            "-ar",
            "48000",
            "-c:a",
            "pcm_s16le",
            str(whoosh),
        ]
    )
    _run(
        [
            ffmpeg,
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=880:duration=0.16:sample_rate=48000",
            "-af",
            "afade=t=out:st=0.02:d=0.14,volume=0.16",
            "-ac",
            "1",
            "-c:a",
            "pcm_s16le",
            str(tick),
        ]
    )
    return [whoosh, tick]
