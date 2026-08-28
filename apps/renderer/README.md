# Renderer adapter

This Remotion adapter consumes the complete measured `timeline.json` as input props and emits a **silent** visual MP4. Narration, SFX and subtitles are composed later by FFmpeg.

```bash
npm install
npm run typecheck
npm run render -- --props=fixtures/timeline.preview.json
npm run render -- --props=../../examples/jvm-runtime/build/timeline.json
```

If a restricted container makes Node's `os.networkInterfaces()` throw
`ERR_SYSTEM_ERROR`, use the loopback-only fallback:

```bash
npm run render:portable -- --props=../../examples/jvm-runtime/build/timeline.json
```

The shim only handles that system error and otherwise leaves native interface
detection unchanged.

Before rendering, the npm scripts download Noto Sans CJK SC from a pinned commit
in the official `notofonts/noto-cjk` repository and verify its SHA-256. The font
is cached at `src/assets/fonts/NotoSansCJKsc-Regular.otf`; it is intentionally not
committed because the upstream binary is about 16 MB. Remotion and the FFmpeg
compose step use the same verified local file, keeping Chinese text reproducible
on machines without a system CJK font. The SIL Open Font License remains beside
the cache location.

The renderer interpolates objects with the same ID between adjacent events. Add new object kinds behind the existing `VisualObject` contract rather than placing timing logic inside individual scene components.

See the repository's `THIRD_PARTY_NOTICES.md` before adopting Remotion in an organization.
