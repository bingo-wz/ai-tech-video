# Command workflow

Run commands from the repository root after `pip install -e .`.

## Safe pre-approval work

```bash
techvideo doctor --project PROJECT
techvideo validate --project PROJECT
```

Research, draft, humanize, fact-check, and edit `script/review.md`. Do not create an approved file by copying it manually.

After actually using the named humanizer and completing the fact-check, bind the record to the current draft:

```bash
techvideo record-review --project PROJECT \
  --skill qu-ai-wei --skill-version VERSION \
  --fact-checked-by REVIEWER --source PRIMARY_SOURCE_URL
```

Editing the draft invalidates this record. Repeat humanization and fact-checking rather than merely refreshing the hash.

## Explicit approval

```bash
techvideo approve-script --project PROJECT
techvideo verify-approval --project PROJECT
```

The first command prints the full candidate and its hash. If the user requests any change, edit `review.md`, show the full revised version, and wait again.

## Paid provider boundary

```bash
techvideo split --project PROJECT
techvideo synthesize --project PROJECT --dry-run
techvideo voice-check --project PROJECT
techvideo synthesize --project PROJECT --limit 1
techvideo synthesize --project PROJECT
```

If `voice-check` cannot find `Podcast_girl`, do not silently switch voices. Ask the user whether to resolve account access or explicitly choose another voice. The one-segment test is the final pronunciation and billing smoke test.

Network retries are safe only for 429 and 5xx responses. Content/config hashes make successful calls reusable. Never retry a semantic provider rejection by changing the script without returning to approval.

## Timeline and visuals

```bash
techvideo sfx-kit --project PROJECT
techvideo timeline --project PROJECT

cd apps/renderer
npm install
npm run typecheck
npm run render -- --props=/ABSOLUTE/PATH/TO/PROJECT/build/timeline.json
cd ../..
```

Review the silent render for continuity before final composition. Use `scene_plan.json` segment IDs, not guessed seconds.

## Final composition

```bash
techvideo compose --project PROJECT --visual apps/renderer/out/visuals.mp4
ffprobe PROJECT/build/final.mp4
```

If FFmpeg reports a missing `subtitles` filter, use an FFmpeg build with libass or select `subtitle_mode = "soft"` in `project.toml`. Soft subtitles may render differently across players.

## Failure routing

| Failure | Return to |
|---|---|
| Technical fact or wording changed | review + explicit approval |
| Voice unavailable | user choice; do not auto-substitute |
| One word mispronounced | synthesis pronunciation configuration, then text-equivalence check |
| Clip corrupt or provider transient error | same segment/cache stage |
| Scene points at wrong sentence | scene plan |
| Visual object jumps | neighboring event object IDs/states |
| Subtitle timing wrong | measured segment/timeline, not manual SRT edits |
| Final A/V drift | normalization/concat timebase |
