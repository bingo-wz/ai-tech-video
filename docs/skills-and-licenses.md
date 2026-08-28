# Skills and capability choices

## Recommended stack

| Need | Choice | Why | Integration |
|---|---|---|---|
| Chinese “de-AI” rewrite | `LifelongLazyLearner/qu-ai-wei` | Chinese-focused, MIT, preserves terms/numbers/causal claims via locking | Run after technical draft; fact-check again afterward |
| Exact technical animation | Manim Community / `manim-video` workflow | deterministic geometry and labels | Export clip with matching palette, then place in scene event |
| Raster metaphor/illustration | Image generation skill | useful for non-literal imagery | reference/edit chain; record provenance |
| Continuous composition | Remotion | data-driven React composition and frame-accurate interpolation | consumes `timeline.json` |
| Media assembly | FFmpeg/ffprobe | deterministic codecs, probing, subtitle burn-in and audio mix | final authority for measured media |

`qu-ai-wei` should not write the first technical draft. First establish facts and terminology, then humanize, then compare the result with locked claims. This avoids polishing an incorrect explanation.

## Installation and trust

Third-party skills are executable instructions and code. Pin a commit or release, inspect `SKILL.md` and scripts, and install them separately rather than copying them into this repository. The project-owned `skills/ai-tech-video` skill orchestrates the workflow but deliberately does not silently install external skills.

Suggested source: <https://github.com/LifelongLazyLearner/qu-ai-wei>

## Remotion licensing boundary

Remotion is an optional adapter. Its official license is free for several categories but requires a company license for many for-profit organizations above three people. The Python pipeline emits a renderer-neutral JSON manifest so another HTML/canvas/Manim renderer can replace it. Review current terms at <https://www.remotion.dev/license>.

## Style originality

The quality target may be informed by a creator's pacing, clarity and density, but this repository does not ship another creator's graphics, audio, layouts, scripts, brand marks or signature assets. Build a distinct design token set and reusable scene grammar for the channel.
