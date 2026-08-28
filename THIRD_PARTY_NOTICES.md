# Third-party notices

This repository's own source code is MIT licensed. It integrates with, or recommends, software and services that keep their own terms.

## Remotion

The optional visual renderer under `apps/renderer` uses Remotion. Remotion's current license permits free use for individuals, nonprofits, evaluation, and for-profit organizations with no more than three people; larger for-profit organizations generally need a company license. Verify the current terms before use: <https://www.remotion.dev/license>.

Keeping the renderer behind a JSON contract is intentional: teams that cannot use Remotion under those terms can replace it without changing script approval, TTS, timing, subtitles, or FFmpeg composition.

## MiniMax

Audio generation calls the MiniMax API and is subject to MiniMax's service terms, pricing, voice availability, and content policies. `Podcast_girl` should be checked against the account before a production run. No generated voice assets are distributed here.

- HTTP TTS API: <https://platform.minimaxi.com/docs/api-reference/speech-t2a-http>
- Voice query API: <https://platform.minimaxi.com/docs/api-reference/voice-management-get>

## Noto Sans CJK SC

The renderer downloads `NotoSansCJKsc-Regular.otf` from a pinned commit in the
official [`notofonts/noto-cjk`](https://github.com/notofonts/noto-cjk)
repository and verifies its SHA-256 before use. The binary is cached locally,
not redistributed in this repository. Chinese text then renders consistently
in both Remotion and FFmpeg/libass. The font is distributed under the SIL Open
Font License 1.1; the complete license is stored at
`apps/renderer/src/assets/fonts/OFL.txt`.

## Optional skills and tools

The following are recommendations, not vendored dependencies:

- `LifelongLazyLearner/qu-ai-wei` — MIT, Chinese prose humanization.
- Manim Community — MIT, deterministic technical animation.
- FFmpeg — LGPL/GPL depending on build and enabled codecs.

Image, video, sound-effect and font assets remain subject to their individual licenses. Record provenance in the per-project `assets/credits.json` before publication.
