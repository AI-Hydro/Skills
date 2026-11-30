# Roadmap

- Keep generated metadata and source manifests consistent (`scripts/build_api.py --check`).
- Report scientific validation separately from manifest completeness.
- Enable the required-review rule on the `main` ruleset (owner).
- Extension: verify `files[].sha256` on install (the index now carries it) and install `assets/` or inline them.
- Fix baselined lint debt with content edits: `swatplus-builder` `domain`, a `flood-inundation-lead` manifest, shrink `interactive-module-builder`.
- Record `review.maintainer_review` (reviewer, date, scope) for skills a human has actually reviewed.
