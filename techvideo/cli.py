from __future__ import annotations

import argparse
import getpass
import os
from pathlib import Path
import shutil
import sys
import tempfile

from .approval import (
    approve_script,
    canonical_script,
    record_review,
    script_hash,
    verify_approval,
    verify_review_record,
)
from .config import ProjectConfig, load_config
from .errors import ApprovalError, WorkflowError
from .media import (
    compose_video,
    duration_ms,
    generate_procedural_sfx,
    mix_narration_and_sfx,
    normalize_with_pause,
)
from .minimax import MiniMaxClient, synthesis_cache_key
from .segments import segments_document
from .timeline import atomic_json, build_timeline, load_json, sfx_cues


def _write_bytes_atomic(path: Path, value: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("wb", dir=path.parent, delete=False) as handle:
        handle.write(value)
        temporary = Path(handle.name)
    temporary.replace(path)


def _approved_text(config: ProjectConfig) -> tuple[str, dict]:
    receipt = verify_approval(config.approved_script, config.approval_receipt)
    return canonical_script(config.approved_script.read_text(encoding="utf-8")), receipt


def _ensure_segments(config: ProjectConfig, text: str) -> dict:
    path = config.build_dir / "segments.json"
    expected_hash = script_hash(text)
    if path.is_file():
        existing = load_json(path)
        if existing.get("source_sha256") == expected_hash:
            return existing
    document = segments_document(text)
    atomic_json(path, document)
    return document


def _pronunciation_tones(config: ProjectConfig) -> list[str]:
    path = config.script_dir / "pronunciation.json"
    if not path.is_file():
        return []
    document = load_json(path)
    tones = document.get("tone", [])
    if document.get("version") != 1 or not isinstance(tones, list):
        raise WorkflowError("pronunciation.json must have version=1 and a tone array")
    if any(not isinstance(item, str) or not item.strip() for item in tones):
        raise WorkflowError("every pronunciation tone entry must be a non-empty string")
    return [item.strip() for item in tones]


def command_doctor(args: argparse.Namespace) -> None:
    config = load_config(args.project)
    print(f"[ok] project: {config.project_id} ({config.video.width}x{config.video.height})")
    for program in ("ffmpeg", "ffprobe", "node", "npm"):
        location = shutil.which(program)
        print(f"[{'ok' if location else 'missing'}] {program}: {location or 'not found'}")
    print(
        f"[{'ok' if os.environ.get('MINIMAX_API_KEY') else 'missing'}] "
        "MINIMAX_API_KEY: "
        + ("set (value hidden)" if os.environ.get("MINIMAX_API_KEY") else "not set")
    )
    try:
        review = verify_review_record(config.review_script, config.review_record)
        print(
            f"[ok] editorial review: {review['humanizer']['skill']} / "
            f"{review['review_sha256']}"
        )
    except ApprovalError as exc:
        print(f"[pending] editorial review: {exc}")
    try:
        receipt = verify_approval(config.approved_script, config.approval_receipt)
        print(f"[ok] script approval: {receipt['script_sha256']}")
    except ApprovalError as exc:
        print(f"[pending] script approval: {exc}")
    if not config.scene_plan.is_file():
        print(f"[missing] scene plan: {config.scene_plan}")
    else:
        print(f"[ok] scene plan: {config.scene_plan}")


def command_approve(args: argparse.Namespace) -> None:
    config = load_config(args.project)
    if not config.review_script.is_file():
        raise ApprovalError(f"missing review script: {config.review_script}")
    text = canonical_script(config.review_script.read_text(encoding="utf-8"))
    editorial_record = verify_review_record(config.review_script, config.review_record)
    digest = script_hash(text)
    print("\n===== 待确认的完整口播稿 =====\n")
    print(text)
    print("\n===== 文稿结束 =====")
    print(f"SHA-256: {digest}")
    confirmation = args.confirmation
    if confirmation is None:
        confirmation = input("确认内容完全正确后，请输入上面的完整 SHA-256；否则按 Ctrl-C：\n> ")
    receipt = approve_script(
        config.review_script,
        config.approved_script,
        config.approval_receipt,
        confirmation=confirmation,
        approved_by=args.approved_by or getpass.getuser() or "human-user",
        editorial_record=editorial_record,
    )
    print(f"approved and locked: {receipt['script_sha256']}")


def command_record_review(args: argparse.Namespace) -> None:
    config = load_config(args.project)
    record = record_review(
        config.review_script,
        config.review_record,
        humanizer_skill=args.skill,
        humanizer_version=args.skill_version,
        fact_checked_by=args.fact_checked_by or getpass.getuser() or "human-reviewer",
        sources=args.source,
    )
    print(
        f"editorial review recorded: {record['humanizer']['skill']} / "
        f"{record['review_sha256']}"
    )


def command_verify(args: argparse.Namespace) -> None:
    config = load_config(args.project)
    receipt = verify_approval(config.approved_script, config.approval_receipt)
    print(f"approval valid: {receipt['script_sha256']}")


def command_split(args: argparse.Namespace) -> None:
    config = load_config(args.project)
    text, _ = _approved_text(config)
    document = _ensure_segments(config, text)
    print(f"segments: {len(document['segments'])}")
    for segment in document["segments"]:
        print(f"{segment['id']}  pause={segment['pause_ms']:>3} ms  {segment['text']}")


def command_voice_check(args: argparse.Namespace) -> None:
    config = load_config(args.project)
    client = MiniMaxClient()
    voices, _ = client.list_voices()
    if config.voice.voice_id in voices:
        print(f"voice available: {config.voice.voice_id}")
        return
    preview = ", ".join(sorted(voices)[:20]) or "no voice IDs returned"
    raise WorkflowError(
        f"voice {config.voice.voice_id!r} was not found for this account; returned: {preview}. "
        "Voice-list responses can vary, so verify the account and run a one-segment test."
    )


def command_synthesize(args: argparse.Namespace) -> None:
    config = load_config(args.project)
    text, _ = _approved_text(config)
    document = _ensure_segments(config, text)
    segments = document["segments"]
    pending = [item for item in segments if item.get("status") != "ready"]
    if args.dry_run:
        print(
            f"dry run: {len(segments)} segments, {len(pending)} pending requests, "
            f"model={config.voice.model}, voice={config.voice.voice_id}"
        )
        return

    client = MiniMaxClient()
    pronunciation_tones = _pronunciation_tones(config)
    processed = 0
    for segment in segments:
        cache_key = synthesis_cache_key(
            str(segment["text"]), config.voice, pronunciation_tones
        )
        output = config.build_dir / "audio" / "segments" / f"{segment['id']}.wav"
        if (
            segment.get("status") == "ready"
            and segment.get("cache_key") == cache_key
            and output.is_file()
        ):
            measured = duration_ms(output)
            segment["duration_ms"] = measured
            print(f"cached {segment['id']}: {measured} ms")
            continue
        if args.limit is not None and processed >= args.limit:
            break

        raw = config.build_dir / "cache" / "tts" / f"{cache_key}.wav"
        metadata_path = config.build_dir / "cache" / "tts" / f"{cache_key}.json"
        metadata: dict = {}
        if raw.is_file():
            if metadata_path.is_file():
                metadata = load_json(metadata_path)
            print(f"provider cache hit {segment['id']}")
        else:
            print(f"requesting {segment['id']} ({len(segment['text'])} chars)")
            audio, metadata = client.synthesize(
                str(segment["text"]), config.voice, pronunciation_tones
            )
            _write_bytes_atomic(raw, audio)
            atomic_json(metadata_path, metadata)
        measured = normalize_with_pause(raw, output, int(segment.get("pause_ms", 0)))
        segment.update(
            {
                "status": "ready",
                "cache_key": cache_key,
                "audio_file": str(output.relative_to(config.root)),
                "duration_ms": measured,
                "service_audio_length_ms": metadata.get("service_audio_length_ms"),
            }
        )
        atomic_json(config.build_dir / "segments.json", document)
        processed += 1
        print(f"ready {segment['id']}: {measured} ms (measured locally)")
    ready = sum(1 for item in segments if item.get("status") == "ready")
    print(f"synthesis state: {ready}/{len(segments)} ready")


def command_timeline(args: argparse.Namespace) -> None:
    config = load_config(args.project)
    _approved_text(config)
    timeline = build_timeline(config)
    print(
        f"timeline ready: {timeline['duration_ms']} ms, "
        f"{timeline['duration_frames']} frames, {len(timeline['segments'])} subtitles"
    )


def command_sfx_kit(args: argparse.Namespace) -> None:
    config = load_config(args.project)
    created = generate_procedural_sfx(config.root / "assets" / "sfx")
    for path in created:
        print(f"generated: {path}")


def command_compose(args: argparse.Namespace) -> None:
    config = load_config(args.project)
    _approved_text(config)
    timeline = load_json(config.build_dir / "timeline.json")
    narration = config.root / str(timeline["audio"]["narration"])
    audio_master = config.build_dir / "audio" / "audio_master.wav"
    mix_narration_and_sfx(narration, sfx_cues(config, timeline), audio_master)
    visual = Path(args.visual).expanduser().resolve()
    if not visual.is_file():
        raise WorkflowError(f"silent visual render does not exist: {visual}")
    final = config.build_dir / "final.mp4"
    compose_video(
        visual,
        audio_master,
        config.build_dir / "subtitles.srt",
        final,
        subtitle_mode=config.video.subtitle_mode,
        fonts_dir=Path(__file__).resolve().parents[1]
        / "apps"
        / "renderer"
        / "src"
        / "assets"
        / "fonts",
    )
    print(f"final video: {final}")


def command_validate(args: argparse.Namespace) -> None:
    config = load_config(args.project)
    scene = load_json(config.scene_plan)
    events = scene.get("events")
    if not isinstance(events, list) or not events:
        raise WorkflowError("scene plan must contain a non-empty events array")
    ids = [str(item.get("id", "")) for item in events if isinstance(item, dict)]
    if len(ids) != len(events) or any(not value for value in ids) or len(ids) != len(set(ids)):
        raise WorkflowError("scene event IDs must be present and unique")
    print(
        f"valid: project={config.project_id}, aspect=16:9, no_bgm=true, "
        f"approval_required=true, events={len(events)}"
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="techvideo", description="Approval-gated AI technical video workflow"
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    def project_command(name: str, help_text: str, function) -> argparse.ArgumentParser:
        item = subparsers.add_parser(name, help=help_text)
        item.add_argument("--project", default=".", help="project directory")
        item.set_defaults(function=function)
        return item

    project_command("doctor", "check local tools and project state", command_doctor)
    review = project_command(
        "record-review",
        "record humanizer skill use and completed fact-check for the current draft",
        command_record_review,
    )
    review.add_argument("--skill", required=True, help="humanizer skill name, for example qu-ai-wei")
    review.add_argument("--skill-version", default="unknown", help="skill release or commit")
    review.add_argument("--fact-checked-by", help="person or process that completed the fact-check")
    review.add_argument("--source", action="append", default=[], help="primary source URL; repeat as needed")
    approve = project_command("approve-script", "explicitly approve the exact review script", command_approve)
    approve.add_argument("--confirmation", help="full SHA-256; interactive prompt is safer")
    approve.add_argument("--approved-by", help="name stored in the local approval receipt")
    project_command("verify-approval", "verify the approved script hash", command_verify)
    project_command("split", "split the approved script at punctuation", command_split)
    project_command("voice-check", "query target voice availability for the account", command_voice_check)
    synthesize = project_command("synthesize", "synthesize and measure one short clause per request", command_synthesize)
    synthesize.add_argument("--dry-run", action="store_true", help="show request count without network calls")
    synthesize.add_argument("--limit", type=int, help="maximum pending segments to synthesize")
    project_command("timeline", "build measured timeline, narration WAV and SRT", command_timeline)
    project_command("sfx-kit", "generate small procedural transition effects", command_sfx_kit)
    compose = project_command("compose", "mix SFX, burn/mux subtitles and write final MP4", command_compose)
    compose.add_argument("--visual", required=True, help="silent visual MP4 from the renderer")
    project_command("validate", "validate stable project invariants", command_validate)
    return parser


def main(argv: list[str] | None = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        args.function(args)
    except KeyboardInterrupt:
        print("cancelled", file=sys.stderr)
        raise SystemExit(130)
    except WorkflowError as exc:
        print(f"error: {exc}", file=sys.stderr)
        raise SystemExit(2)


if __name__ == "__main__":
    main()
