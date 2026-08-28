# Contributing

Keep pull requests small and preserve the non-negotiable invariants: explicit script approval, one TTS request per punctuation-delimited segment, measured audio timing, strict 16:9 output, and no BGM.

Run `make check` before opening a pull request. Tests must not call a paid API. New integrations should use adapters and fixtures, must not print secrets, and must document licenses. Do not commit generated media or third-party assets.

For changes to narration semantics, include a test proving that segmentation and pronunciation markup do not change the approved spoken text.
