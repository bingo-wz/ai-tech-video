# GitHub release checklist

- [ ] Replace placeholder owner/contact information.
- [ ] Run `make check` and renderer type-check.
- [ ] Confirm `git status` contains no `.env`, keys, generated voices, paid fonts, build outputs or downloaded media.
- [ ] Run a secret scanner against the entire history.
- [ ] Verify every asset in `assets/credits.json` has a usable license.
- [ ] Keep MiniMax live tests manual and outside CI.
- [ ] Review Remotion's current license for the publishing organization.
- [ ] Add a short, original demo rendered from an explicitly approved script.
- [ ] Tag a semantic version and attach checksums to release artifacts.
