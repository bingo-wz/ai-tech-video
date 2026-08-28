# Continuous visual language

The target is an original, polished technical-explainer rhythm—not a frame-for-frame imitation of any creator.

## Persistent world

Use one spatial model per concept. For a JVM runtime-area episode, introduce a JVM container once, then pan or focus on the program counter, stacks, heap and method area. Do not regenerate five unrelated diagrams.

Every meaningful object gets a stable ID. Neighboring events should share at least one anchor object whenever the explanation is still in the same conceptual world.

## Motion rules

| Change | Preferred motion | Duration |
|---|---|---:|
| Enter a concept | opacity + 24 px rise | 280–420 ms |
| Shift attention | camera/objects interpolate | 450–700 ms |
| Compare two items | keep both; dim non-focus item | 250–400 ms |
| Structural reveal | draw/expand parent before child | 500–900 ms |
| Event transition | one soft whoosh at boundary | under 500 ms |

Avoid constant movement. Hold the frame while the viewer needs to read. Use one dominant change per spoken clause.

## Default design tokens

- Background: `#0B1020`
- Surface: `#141B31`
- Text: `#F5F7FF`
- Muted text: `#A8B0C8`
- Primary accent: `#73D2FF`
- Secondary accent: `#A78BFA`
- Warning/accent: `#FFB86B`
- Font: a redistributable CJK sans-serif chosen by the publisher; do not bundle an unlicensed font.
- Corners: 18–28 px; shadows subtle; no glass effect behind dense code.

## Image and animation continuity

Use exact, deterministic graphics for technical claims. When an illustrative AI image materially helps:

1. Create a character/style sheet first.
2. Keep palette, lens, lighting, aspect ratio and seed/reference constant.
3. Produce the next shot by editing or referencing the preceding approved shot.
4. Avoid text inside generated images; overlay typeset labels in the renderer.
5. Save prompt, model, source and license/provenance in `assets/credits.json`.

Reference the approved local file from `scene_plan.json` with an `asset` path under the project `assets/` directory. The timeline stage copies referenced files into the renderer's public directory; do not point scenes at temporary URLs.

A video asset's playback clock starts at the first event in which the same object ID and asset path appear. Reuse both values across neighboring events to keep playback continuous; changing either intentionally starts a new visual clip.

Manim clips should use transparent or matching backgrounds, the same palette, and handle only the part that benefits from precise construction. Render them as assets inside the persistent Remotion world.

## Subtitle and progress bar

Subtitles are centered in the lower safe area, two lines maximum, with a dark backing or outline. Keep critical diagrams above the subtitle safe zone. The progress bar is a two-to-four-pixel line at the bottom edge and reflects `currentFrame / totalFrames`; it is not a chapter indicator.
