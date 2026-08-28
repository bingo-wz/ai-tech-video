# Security policy

Report security issues privately to the repository owner rather than opening a public issue.

API keys must come from environment variables or a secret manager. The CLI redacts authorization data and CI never uses a live MiniMax key. If a credential appears in a chat, terminal log, artifact, or Git history, revoke and rotate it; deleting the visible text is not sufficient.

Treat downloaded media, fonts, scene plans, and subtitle files as untrusted input. Keep FFmpeg and Node dependencies patched, and render in an isolated environment for public contribution builds.
