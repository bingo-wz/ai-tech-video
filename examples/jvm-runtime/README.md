# JVM runtime-area example

`script/review.md` is an **unapproved candidate draft**. It has passed the recorded humanizer and source-check stages, but it must not be synthesized until the user has reviewed the exact text and completed `techvideo approve-script`.

`script/review.json` locks the current draft hash to the recorded `qu-ai-wei` v0.9.0 pass and Oracle primary-source check. If `review.md` changes, repeat both checks and regenerate the record.

The scene plan keeps one JVM container and the same five area objects throughout the explanation. Focus moves between them instead of replacing the whole diagram. Its segment ranges match the current review draft and must be rebound after any approved text change.

`animations/runtime_map.py` is an optional Manim construction clip using the same palette. Render it only when a scene benefits from precise geometric build-up, copy the result under `assets/video/`, and reference that local path from a `video` object in the scene plan.

The full diagram-first episode uses the `JVMManimExplainer` composition. It
keeps the same five runtime-area objects visible across chapters and explains
them through construction and transformation rather than slide replacement.
To retarget the approved clause timing to a one-shot narration and render it:

```bash
python examples/jvm-runtime/animations/build_one_shot_timeline.py
npm --prefix apps/renderer run render:jvm-manim:portable -- \
  --props=../../examples/jvm-runtime/build/timeline-one-shot.json
python examples/jvm-runtime/animations/compose_one_shot.py
```

This workflow borrows Manim's diagram-first production method; it does not copy
3Blue1Brown branding, signature assets, or existing scene designs. Native Manim
can still be used for isolated clips where Cairo/Pango are available.

After approval:

```bash
techvideo split --project examples/jvm-runtime
techvideo sfx-kit --project examples/jvm-runtime
techvideo synthesize --project examples/jvm-runtime --dry-run
```
