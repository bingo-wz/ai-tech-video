# Pipeline and data contracts

## Source of truth

Audio is the clock. The video never estimates duration from character count after synthesis.

| Stage | Input | Output | Hard check |
|---|---|---|---|
| Research | topic, primary sources | fact notes | distinguish facts, analogy, opinion |
| Writing | fact notes | `script/review.md`, `review.json` | humanizer + fact-check record matches text hash |
| Approval | exact review text | `approved.md`, `approval.json` | full SHA-256, explicit human act |
| Segmentation | approved text | `build/segments.json` | punctuation boundary; exact text reconstruction |
| TTS | one segment | one WAV | one HTTP request per segment; cached by content/config hash |
| Timing | normalized WAV files | measured durations | `ffprobe`, integer milliseconds |
| Planning | scene plan + segments | `timeline.json`, SRT | event boundaries resolve to segment IDs |
| Rendering | timeline | silent visual MP4 | exact 16:9; one continuous composition |
| Composition | visual, narration, SFX, SRT | final MP4 | no BGM; A/V duration tolerance |

## Approval state machine

```mermaid
stateDiagram-v2
    [*] --> Review
    Review --> Review: edit or fact-check
    Review --> Editorial: humanizer + fact-check record
    Editorial --> Approved: explicit full-hash confirmation
    Editorial --> Review: any text change
    Approved --> Invalid: any text change
    Invalid --> Review: prepare revised candidate
    Approved --> Synthesis: hash verified
    Synthesis --> Timeline: all clips measured
```

`approval.json` stores the approved file's SHA-256. Every command that can spend TTS quota calls the same verification function. Copying an old receipt beside a changed script does not pass.

## Sentence segmentation

The delimiter set includes Chinese and English commas, stops, colons, semicolons, question/exclamation marks, enumeration commas and ellipses. Closing quotation/bracket characters remain attached to the preceding segment. Paragraph breaks also close a segment.

The splitter never rewrites words. Concatenating segment texts equals the approved script after the documented whitespace normalization. Pauses are metadata; they are appended to the generated WAV rather than inserted into TTS text.

## Timebase

- Audio working format: PCM signed 16-bit, mono, 48 kHz.
- Manifest time: integer milliseconds.
- Video frame rate: integer frames per second, default 30.
- Segment `start_ms` is the sum of all prior measured normalized clips.
- Segment `end_ms` is `start_ms + duration_ms`.
- Renderer duration is `ceil(total_ms * fps / 1000)` frames.

Rounding occurs only at the video-frame boundary. SRT and audio retain millisecond resolution.

## Scene plan

An event points to stable segment IDs rather than handwritten seconds:

```json
{
  "id": "heap-focus",
  "from_segment": "seg-004",
  "through_segment": "seg-007",
  "title": "堆：对象实例的主要去处",
  "transition": "focus",
  "sfx": "soft-whoosh.wav",
  "objects": [
    {"id": "jvm-shell", "kind": "panel", "x": 960, "y": 500, "w": 1280, "h": 650},
    {"id": "heap", "kind": "box", "label": "堆", "x": 960, "y": 500, "w": 620, "h": 360, "accent": true}
  ]
}
```

The same `heap` and `jvm-shell` IDs should recur in neighboring events. The renderer interpolates position, size, opacity and emphasis between states.

Primary events must be ordered and cover every narration segment exactly once—no gap and no overlap. Secondary overlays should live inside an event rather than creating a second competing primary event.

Image and video objects use a project-relative `asset` path under `assets/`, for example `assets/images/heap-metaphor.webp`. When `timeline` writes the renderer manifest, it copies only referenced local assets into Remotion's `public/assets/<project-id>/` directory and rewrites those paths. Paths outside the project asset directory are rejected. This makes renders reproducible and prevents accidental reads from arbitrary locations.

## MiniMax request policy

- Endpoint: `POST /v1/t2a_v2`.
- Defaults: model `speech-2.6-turbo`, voice `Podcast_girl`, non-streaming hex WAV.
- Exactly one segment per request.
- Retry only 429 and 5xx responses, with bounded exponential backoff.
- Cache key includes text, model, voice, speed, pitch, volume, format and sample rate.
- Optional `script/pronunciation.json` uses MiniMax `pronunciation_dict.tone`; it changes synthesis configuration without inserting markup into the approved text, and is included in the cache key.
- Do not log authorization headers or full API responses.
- Run `voice-check` and one-segment synthesis before a paid batch. Voice availability can vary by account.

The service-reported `extra_info.audio_length` is recorded for diagnostics, but the timeline uses local `ffprobe` duration after normalization and punctuation pause insertion.

## Composition stages

1. Remotion renders a silent `visuals.mp4` with the progress bar.
2. Segment WAV files concatenate into `narration.wav`.
3. Transition SFX are delayed to event start times and mixed at conservative gain.
4. Narration and SFX are mixed into `audio_master.wav`; loudness limiting prevents clipping.
5. SRT is burned into the picture when `subtitle_mode = "burn"`.
6. H.264/AAC MP4 is written with `+faststart`.

There is intentionally no BGM input, config field, or mix bus.
