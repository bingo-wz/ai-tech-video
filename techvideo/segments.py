from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import re

from .approval import canonical_script, script_hash


BOUNDARIES = set("，。！？；：、,.!?;:…\n")
CLOSERS = set("”’」』）》】〕〗〙〛〉」』\"'")
SENTENCE_END = set("。.!！?？")


@dataclass
class Segment:
    id: str
    text: str
    pause_ms: int
    text_sha256: str
    status: str = "pending"

    def to_dict(self) -> dict:
        return asdict(self)


def spoken_key(text: str) -> str:
    """Comparison key that ignores non-spoken whitespace only."""
    return re.sub(r"\s+", "", canonical_script(text))


def _is_boundary(text: str, index: int) -> bool:
    char = text[index]
    if char not in BOUNDARIES:
        return False
    before = text[index - 1] if index > 0 else ""
    after = text[index + 1] if index + 1 < len(text) else ""
    if char in {".", ","} and before.isdigit() and after.isdigit():
        return False
    if char == "." and before.isalnum() and after.isalnum():
        return False
    if char == ":" and after == "/":
        return False
    return True


def pause_for(text: str, default_ms: int = 180) -> int:
    visible = text.rstrip()
    while visible and visible[-1] in CLOSERS:
        visible = visible[:-1].rstrip()
    if not visible:
        return default_ms
    last = visible[-1]
    if last in {"！", "!", "？", "?"}:
        return 300
    if last in {"。", "."}:
        return 260
    if last in {"；", ";"}:
        return 180
    if last in {"：", ":"}:
        return 140
    if last in {"，", ","}:
        return 100
    if last == "、":
        return 80
    if last == "…":
        return 240
    return default_ms


def split_script(text: str) -> list[Segment]:
    source = canonical_script(text)
    pieces: list[str] = []
    buffer: list[str] = []
    index = 0

    def flush() -> None:
        value = "".join(buffer).strip()
        buffer.clear()
        if value:
            pieces.append(value)

    while index < len(source):
        char = source[index]
        if char == "\n":
            flush()
            index += 1
            continue
        buffer.append(char)
        if _is_boundary(source, index):
            index += 1
            while index < len(source) and (
                source[index] in BOUNDARIES - {"\n"} or source[index] in CLOSERS
            ):
                buffer.append(source[index])
                index += 1
            flush()
            continue
        index += 1
    flush()

    if spoken_key("".join(pieces)) != spoken_key(source):
        raise AssertionError("segmentation changed the approved spoken text")

    result: list[Segment] = []
    for offset, piece in enumerate(pieces, start=1):
        digest = hashlib.sha256(piece.encode("utf-8")).hexdigest()
        result.append(
            Segment(
                id=f"seg-{offset:03d}",
                text=piece,
                pause_ms=pause_for(piece),
                text_sha256=digest,
            )
        )
    return result


def segments_document(text: str) -> dict:
    segments = split_script(text)
    return {
        "version": 1,
        "source_sha256": script_hash(text),
        "segmentation": "punctuation-v1",
        "segments": [segment.to_dict() for segment in segments],
    }
