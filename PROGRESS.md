# Progress

## 2026-10-02 — Repository synchronization verification

New flood skill frontmatter validates; workflow YAML and embedded Python compile. Reviewed existing changes before committing to the existing remote.
No credentials or private research artifacts included.

## 2026-11-30 — Trust anchor and contribution hardening

Mirrored AI-Hydro/Modules PR #8: `build-api.yml` is verify-only on push (manual dispatch pushes a `bot/` branch),
`api/skills.json` is built by `scripts/build_api.py` with per-skill sha256 (`files`, `content_sha256`), git-derived
dates and no hard-coded stars, downloads or "certified" fields; PR gate `checks.yml`; CODEOWNERS, CONTRIBUTING
Security review, CC BY 4.0 `LICENSE`, `CITATION.cff`, generated `CONTRIBUTORS.md`. No skill content changed.
Verification: see CHANGELOG.md; run the commands in CONTRIBUTING "Checks you can run locally".
Open: the ruleset required-review rule is not enabled yet (pending); the extension does not yet read `files[].sha256`.
Known lint debt (baselined, needs content edits): `swatplus-builder` front matter lacks `domain`;
`flood-inundation-lead` has no manifest.json; `interactive-module-builder` is 954 lines (warning only).
