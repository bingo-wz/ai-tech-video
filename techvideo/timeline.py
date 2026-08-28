from __future__ import annotations

import copy
import json
import math
from pathlib import Path
import shutil
import tempfile

from .config import ProjectConfig
from .errors import WorkflowError
from .media import concat_wavs


def load_json(path: Path) -> dict:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise WorkflowError(f"missing JSON file: {path}") from exc
    except json.JSONDecodeError as exc:
        raise WorkflowError(f"invalid JSON in {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise WorkflowError(f"JSON root must be an object: {path}")
    return value


def atomic_json(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        "w", encoding="utf-8", dir=path.parent, delete=False
    ) as handle:
        json.dump(value, handle, ensure_ascii=False, indent=2, sort_keys=False)
        handle.write("\n")
        temporary = Path(handle.name)
    temporary.replace(path)


def _srt_time(milliseconds: int) -> str:
    hours, remaining = divmod(milliseconds, 3_600_000)
    minutes, remaining = divmod(remaining, 60_000)
    seconds, millis = divmod(remaining, 1_000)
    return f"{hours:02d}:{minutes:02d}:{seconds:02d},{millis:03d}"


def write_srt(segments: list[dict], path: Path) -> None:
    blocks: list[str] = []
    for index, segment in enumerate(segments, start=1):
        blocks.append(
            f"{index}\n{_srt_time(int(segment['start_ms']))} --> "
            f"{_srt_time(int(segment['end_ms']))}\n{segment['text']}"
        )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n\n".join(blocks) + "\n", encoding="utf-8")


def _validate_scene_plan(scene_plan: dict) -> list[dict]:
    events = scene_plan.get("events")
    if not isinstance(events, list) or not events:
        raise WorkflowError("scene_plan.json must contain at least one event")
    event_ids: set[str] = set()
    for event in events:
        if not isinstance(event, dict):
            raise WorkflowError("every scene event must be an object")
        event_id = str(event.get("id", ""))
        if not event_id or event_id in event_ids:
            raise WorkflowError(f"scene event id is missing or duplicated: {event_id!r}")
        event_ids.add(event_id)
        objects = event.get("objects", [])
        if not isinstance(objects, list):
            raise WorkflowError(f"event {event_id} objects must be an array")
        object_ids = [str(obj.get("id", "")) for obj in objects if isinstance(obj, dict)]
        if any(not item for item in object_ids) or len(object_ids) != len(set(object_ids)):
            raise WorkflowError(f"event {event_id} has missing or duplicate object ids")
    return events


def build_timeline(config: ProjectConfig) -> dict:
    segments_doc = load_json(config.build_dir / "segments.json")
    raw_segments = segments_doc.get("segments")
    if not isinstance(raw_segments, list) or not raw_segments:
        raise WorkflowError("segments.json contains no segments")

    segment_ids: dict[str, int] = {}
    timed_segments: list[dict] = []
    cursor = 0
    audio_sources: list[Path] = []
    for index, segment in enumerate(raw_segments):
        segment_id = str(segment.get("id", ""))
        if not segment_id or segment_id in segment_ids:
            raise WorkflowError(f"missing or duplicate segment id: {segment_id!r}")
        if segment.get("status") != "ready" or "duration_ms" not in segment:
            raise WorkflowError(f"segment is not synthesized and measured: {segment_id}")
        measured = int(segment["duration_ms"])
        if measured <= 0:
            raise WorkflowError(f"invalid duration for {segment_id}: {measured}")
        audio_value = segment.get("audio_file")
        if not audio_value:
            raise WorkflowError(f"missing audio_file for {segment_id}")
        audio_path = (config.root / str(audio_value)).resolve()
        audio_sources.append(audio_path)
        segment_ids[segment_id] = index
        timed_segments.append(
            {
                "id": segment_id,
                "text": str(segment["text"]),
                "start_ms": cursor,
                "end_ms": cursor + measured,
                "duration_ms": measured,
                "pause_ms": int(segment.get("pause_ms", 0)),
            }
        )
        cursor += measured

    scene_plan = load_json(config.scene_plan)
    events = _validate_scene_plan(scene_plan)
    resolved_events: list[dict] = []
    last_start = -1
    previous_last_index = -1
    for event in events:
        first_id = str(event.get("from_segment", ""))
        last_id = str(event.get("through_segment", first_id))
        if first_id not in segment_ids or last_id not in segment_ids:
            raise WorkflowError(
                f"event {event['id']} references unknown segment(s): {first_id}, {last_id}"
            )
        first_index = segment_ids[first_id]
        last_index = segment_ids[last_id]
        if last_index < first_index:
            raise WorkflowError(f"event {event['id']} ends before it starts")
        if first_index != previous_last_index + 1:
            raise WorkflowError(
                f"event {event['id']} leaves a gap or overlap before {first_id}; "
                "primary scene events must cover segments exactly once"
            )
        start_ms = timed_segments[first_index]["start_ms"]
        end_ms = timed_segments[last_index]["end_ms"]
        if start_ms < last_start:
            raise WorkflowError("scene events must be ordered by from_segment")
        last_start = start_ms
        previous_last_index = last_index
        resolved = dict(event)
        resolved["start_ms"] = start_ms
        resolved["end_ms"] = end_ms
        resolved_events.append(resolved)
    if previous_last_index != len(timed_segments) - 1:
        raise WorkflowError("scene events do not cover the final narration segment")

    narration = config.build_dir / "audio" / "narration.wav"
    measured_total = concat_wavs(audio_sources, narration)
    drift = abs(measured_total - cursor)
    if drift > max(30, len(timed_segments) * 2):
        raise WorkflowError(
            f"concatenated narration drift is too large: segments={cursor} ms, master={measured_total} ms"
        )

    timeline = {
        "version": 1,
        "project": {"id": config.project_id, "topic": config.topic},
        "canvas": {
            "width": config.video.width,
            "height": config.video.height,
            "fps": config.video.fps,
            "aspect_ratio": "16:9",
        },
        "duration_ms": measured_total,
        "duration_frames": math.ceil(measured_total * config.video.fps / 1000),
        "audio": {"narration": str(narration.relative_to(config.root))},
        "progress_bar": config.video.progress_bar,
        "segments": timed_segments,
        "events": resolved_events,
    }
    timeline_path = config.build_dir / "timeline.json"
    atomic_json(timeline_path, timeline)
    write_srt(timed_segments, config.build_dir / "subtitles.srt")
    if config.renderer_manifest:
        renderer_timeline = copy.deepcopy(timeline)
        source_assets = (config.root / "assets").resolve()
        public_assets = config.renderer_manifest.parent / "assets" / config.project_id
        for event in renderer_timeline["events"]:
            for visual in event.get("objects", []):
                asset_value = visual.get("asset")
                if not asset_value:
                    continue
                source = (config.root / str(asset_value)).resolve()
                if not source.is_relative_to(source_assets):
                    raise WorkflowError(
                        f"renderer asset must be a local file under project assets/: {asset_value}"
                    )
                if not source.is_file():
                    raise WorkflowError(f"missing renderer asset: {source}")
                relative = source.relative_to(source_assets)
                destination = public_assets / relative
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, destination)
                visual["asset"] = (
                    Path("assets") / config.project_id / relative
                ).as_posix()
        atomic_json(config.renderer_manifest, renderer_timeline)
    return timeline


def sfx_cues(config: ProjectConfig, timeline: dict) -> list[tuple[Path, int]]:
    cues: list[tuple[Path, int]] = []
    for event in timeline.get("events", []):
        value = event.get("sfx")
        start_ms = int(event.get("start_ms", 0))
        if value and start_ms > 0:
            cues.append(((config.root / "assets" / "sfx" / str(value)).resolve(), start_ms))
    return cues
