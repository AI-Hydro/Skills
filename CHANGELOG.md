# Changelog

## Unreleased: trust anchor and contribution hardening

- Added `LICENSE` (CC BY 4.0, for content) and `LICENSE-CODE` (MIT, 2026 AI-Hydro contributors, for `scripts/`, `tests/` and workflows), with licence and attribution sections in README and CONTRIBUTING.
- `build-api.yml` no longer commits to `main`: it verifies `api/skills.json` (`--check`) on push, and a manual dispatch pushes a `bot/api-refresh-<run id>` branch. The build logic moved from inline workflow Python to `scripts/build_api.py`.
- `api/skills.json`:
  - added per-skill `files: [{path, sha256}]` and `content_sha256` (same schema as AI-Hydro/Modules);
  - `created_at` / `updated_at` now come from git history instead of the build time;
  - removed the hard-coded `github_stars: 0`, `download_count: 0` and `is_installed: false`;
  - replaced `certification` / `certified` / `certified_at` with `review` (`metadata_complete`, `maintainer_review: null`); no skill is claimed to be reviewed.
- Added `checks.yml` (pull requests): SKILL.md and manifest lint (`scripts/lint_skills.py`), `build_api.py --check`, `gen_contributors.py --check` and the tests. A SKILL.md over 500 lines warns only.
- Added `.github/CODEOWNERS`, the CONTRIBUTING "Security review" section, `CITATION.cff` and a generated `CONTRIBUTORS.md`.
- No skill content changed.
- Authorship (owner request, 2026-11-30): the 16 manifests that named "AI-Hydro Team" now name their author, "Mohammad Galib", the same string `swatplus-builder` already used. `author` is a plain string in this schema; no handle or affiliation field was added (the affiliation is in `CITATION.cff`). `api/skills.json` and `CONTRIBUTORS.md` regenerated; no `SKILL.md` changed (no front matter carries an author), so every sha256 is unchanged.
