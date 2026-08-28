from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import tempfile
import unicodedata

from .errors import ApprovalError


def canonical_script(text: str) -> str:
    """Return the exact canonical text whose hash is approved and synthesized."""
    text = unicodedata.normalize("NFC", text.lstrip("\ufeff"))
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = [line.rstrip() for line in text.split("\n")]
    return "\n".join(lines).strip()


def script_hash(text: str) -> str:
    return hashlib.sha256(canonical_script(text).encode("utf-8")).hexdigest()


def _atomic_text(path: Path, value: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        "w", encoding="utf-8", dir=path.parent, delete=False
    ) as handle:
        handle.write(value)
        temporary = Path(handle.name)
    temporary.replace(path)


def approve_script(
    review_path: Path,
    approved_path: Path,
    receipt_path: Path,
    *,
    confirmation: str,
    approved_by: str,
    editorial_record: dict,
) -> dict:
    if not review_path.is_file():
        raise ApprovalError(f"missing review script: {review_path}")
    text = canonical_script(review_path.read_text(encoding="utf-8"))
    if not text:
        raise ApprovalError("review script is empty")
    digest = script_hash(text)
    if confirmation.strip().lower() != digest:
        raise ApprovalError("confirmation does not match the full script SHA-256")
    humanizer = editorial_record.get("humanizer") or {}
    fact_check = editorial_record.get("fact_check") or {}
    if editorial_record.get("review_sha256") != digest:
        raise ApprovalError("editorial record does not match the script being approved")
    if not humanizer.get("skill") or fact_check.get("completed") is not True:
        raise ApprovalError("humanizer and completed fact-check are required before approval")

    receipt = {
        "version": 1,
        "approved_at": datetime.now(timezone.utc).isoformat(),
        "approved_by": approved_by.strip() or "human-user",
        "script_sha256": digest,
        "source_file": review_path.name,
        "approved_file": approved_path.name,
        "text_characters": len(text),
        "editorial": {
            "humanizer_skill": humanizer["skill"],
            "humanizer_version": humanizer.get("version", "unknown"),
            "fact_checked_by": fact_check.get("checked_by", "unknown"),
            "recorded_at": editorial_record.get("recorded_at"),
        },
    }
    _atomic_text(approved_path, text + "\n")
    _atomic_text(
        receipt_path,
        json.dumps(receipt, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
    )
    return receipt


def record_review(
    review_path: Path,
    record_path: Path,
    *,
    humanizer_skill: str,
    humanizer_version: str,
    fact_checked_by: str,
    sources: list[str] | None = None,
) -> dict:
    if not review_path.is_file():
        raise ApprovalError(f"missing review script: {review_path}")
    text = canonical_script(review_path.read_text(encoding="utf-8"))
    skill = humanizer_skill.strip()
    checker = fact_checked_by.strip()
    if not text:
        raise ApprovalError("review script is empty")
    if not skill:
        raise ApprovalError("the humanizer skill name is required")
    if not checker:
        raise ApprovalError("the fact-checker identity is required")
    record = {
        "version": 1,
        "recorded_at": datetime.now(timezone.utc).isoformat(),
        "review_sha256": script_hash(text),
        "humanizer": {"skill": skill, "version": humanizer_version.strip() or "unknown"},
        "fact_check": {"completed": True, "checked_by": checker},
        "sources": [item.strip() for item in (sources or []) if item.strip()],
    }
    _atomic_text(
        record_path,
        json.dumps(record, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
    )
    return record


def verify_review_record(review_path: Path, record_path: Path) -> dict:
    if not review_path.is_file() or not record_path.is_file():
        raise ApprovalError(
            "editorial review is incomplete; review.md and a matching review.json are required"
        )
    try:
        record = json.loads(record_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError) as exc:
        raise ApprovalError(f"invalid editorial review record: {exc}") from exc
    actual = script_hash(review_path.read_text(encoding="utf-8"))
    humanizer = record.get("humanizer") or {}
    fact_check = record.get("fact_check") or {}
    if record.get("review_sha256") != actual:
        raise ApprovalError(
            "review script changed after humanization/fact-check; repeat those stages and record them again"
        )
    if not humanizer.get("skill"):
        raise ApprovalError("review record does not name the humanizer skill")
    if fact_check.get("completed") is not True or not fact_check.get("checked_by"):
        raise ApprovalError("review record does not contain a completed fact-check")
    return record


def verify_approval(approved_path: Path, receipt_path: Path) -> dict:
    if not approved_path.is_file() or not receipt_path.is_file():
        raise ApprovalError(
            "script is not approved; both approved.md and approval.json are required"
        )
    try:
        receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError) as exc:
        raise ApprovalError(f"invalid approval receipt: {exc}") from exc

    expected = str(receipt.get("script_sha256", ""))
    actual = script_hash(approved_path.read_text(encoding="utf-8"))
    if not expected or expected != actual:
        raise ApprovalError(
            "approved script changed after approval; return it to review and approve again"
        )
    editorial = receipt.get("editorial") or {}
    if not editorial.get("humanizer_skill") or not editorial.get("fact_checked_by"):
        raise ApprovalError("approval receipt is missing the required editorial audit record")
    return receipt
