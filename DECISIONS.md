# Decisions

## 2026-10-02 — Retain existing certification semantics

Synchronize the existing metadata checks without treating a certified manifest
as a validated hydrological result. Preserve workflow ownership of generated APIs.

## 2026-11-30 — Replace "certified" with honest status; verify, do not commit, on main

Supersedes "Retain existing certification semantics". The word "certified" implied a validity the metadata check never
established, so the API now has `review.metadata_complete` and `review.maintainer_review` (null until a human records
one). A SKILL.md is injected verbatim into the agent's prompt, so merged content is the safety control: the workflow
never pushes to `main`, every PR commits the regenerated API with per-file sha256, and review is by CODEOWNERS once the
ruleset rule is enabled. Existing skills that fail the new lint and need content edits are baselined as warnings
(`scripts/lint_baseline.json`, which can only shrink) instead of being rewritten in this change. Licence: CC BY 4.0.
