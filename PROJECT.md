# Skills

Community hydrology skill definitions and the generated skills API.

## Current state — 2026-11-30

Trust anchor in place (branch feat/trust-anchor, pending merge): verify-only API workflow, per-skill sha256 in
`api/skills.json`, PR checks, CODEOWNERS (effective once the ruleset review rule is enabled), CC BY 4.0.
`review.metadata_complete` checks that a manifest is filled in; it says nothing about scientific validity.

Read README.md for usage, ROADMAP.md for remaining checks, and PROGRESS.md for
verification. The generated API is built by scripts/build_api.py; build-api.yml only verifies it on main.
