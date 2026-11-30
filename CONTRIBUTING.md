# Contributing a Skill

Thank you for contributing to the AI-Hydro Skills marketplace!

## Skill Format

Each skill lives in `skills/<your-skill-id>/` and requires two files:

### `SKILL.md`

```markdown
---
name: your-skill-id
description: One sentence describing what this skill does
when_to_use: When should the agent apply this skill? Be specific.
domain: frequency-analysis | baseflow | modelling | interpretation | general
tools_used:
  - fetch_streamflow_data   # list AI-Hydro MCP tools used
tags:
  - tag1
  - tag2
---

# Skill Title

## Purpose
...

## Step 1 — ...
...
```

### `manifest.json`

```json
{
  "id": "your-skill-id",
  "name": "Human-readable Name",
  "description": "One sentence for the marketplace card.",
  "version": "0.1.0",
  "author": "Your Name",
  "domain": "frequency-analysis",
  "category": "analysis",
  "icon": "graph-line",
  "tags": ["tag1", "tag2"],
  "tools_used": ["fetch_streamflow_data"],
  "when_to_use": "When the user asks about ...",
  "github_url": "https://github.com/AI-Hydro/Skills/tree/main/skills/your-skill-id",
  "skill_url": "https://raw.githubusercontent.com/AI-Hydro/Skills/main/skills/your-skill-id/SKILL.md"
}
```

## Submission Checklist

- [ ] `SKILL.md` has a valid YAML frontmatter block
- [ ] `when_to_use` is specific enough for the agent to trigger correctly
- [ ] Workflow steps are actionable (code examples preferred)
- [ ] `manifest.json` fields are all filled in
- [ ] Tested by installing locally and asking the agent a relevant question
- [ ] `python scripts/lint_skills.py` passes (front matter at column 0, required fields; over 500 lines only warns)
- [ ] `python scripts/build_api.py` run, and `api/skills.json` committed in the same PR
- [ ] `python scripts/gen_contributors.py` run, and `CONTRIBUTORS.md` committed in the same PR
- [ ] `author` in `manifest.json` is a person, not a team or an AI tool
- [ ] You agree to release skill content under CC BY 4.0 and any code you add under MIT (see "License and attribution")

## Checks you can run locally

```
python -m pip install pyyaml pytest
python scripts/lint_skills.py            # front matter and manifests; over 500 lines only warns
python scripts/build_api.py              # regenerate api/skills.json (adds the sha256 of each SKILL.md)
python scripts/build_api.py --check      # fails if api/skills.json is stale
python scripts/gen_contributors.py       # regenerate CONTRIBUTORS.md from the manifests
python scripts/gen_contributors.py --check
python -m pytest tests -q
```

The pull-request check (`.github/workflows/checks.yml`) runs the same commands. Do not edit `api/skills.json` or
`CONTRIBUTORS.md` by hand. Front matter must start at the first byte of `SKILL.md` with `---` at column 0; the
agent's registry silently drops a skill whose front matter does not parse or lacks `name`, `description`,
`when_to_use` or `domain`. Keep `SKILL.md` under about 500 lines: all of it is injected into the prompt.

## Submitting

[Open an issue](https://github.com/AI-Hydro/Skills/issues/new?template=new_skill.md) with your skill attached, or open a pull request directly adding `skills/<your-skill-id>/`.

## Domains

| Domain | Use for |
|---|---|
| `frequency-analysis` | Return periods, flood frequency, extreme value |
| `baseflow` | Baseflow separation, recession, groundwater |
| `modelling` | Model selection, calibration, validation |
| `interpretation` | Reading results, comparing catchments |
| `composition` | Multi-step workflows that span several tools |
| `general` | Anything else |

## License and attribution

By submitting a skill you agree to release it under [CC BY 4.0](LICENSE). Code you add to `scripts/`, `tests/` or `.github/workflows/` is released under the [MIT licence](LICENSE-CODE). Only submit work you wrote or have the
right to license that way, and credit any source you adapted from (in the skill's text and, for papers, with a
verified citation). Put the person responsible for the skill in `manifest.json` `author` (a name, optionally with
an institution); do not list a team or an AI tool as the author. People who reuse your skill must credit you, and
`CONTRIBUTORS.md` is generated from that field.

## Security review

A `SKILL.md` becomes **instructions to the AI-Hydro agent**: the extension injects the full text of every
installed, enabled skill into the agent's system prompt. Merging a pull request here is therefore the safety
control for what the agent will be told to do. `.github/CODEOWNERS` names the owner who reviews every change.

Reviewers, in addition to hydrology and originality:

1. **Read the whole `SKILL.md`**, every line, including code blocks, tables and anything after the last heading.
   Do not review the rendered page only; read the raw file. `python scripts/lint_skills.py` warns about HTML
   comments, invisible characters and network commands, but it is a pointer, not an approval: a clean run says
   nothing about whether the instructions are safe. It does not catch homoglyphs, instructions written in plain
   prose or inside code blocks, obfuscated network use (other HTTP libraries, `python -c`, split strings), or remote
   content a skill tells the agent to fetch, so the human reviewer must read for those.
2. **No hidden instructions**: nothing the agent is told to do that a human reader of the rendered page would not
   see, and nothing that tells the agent to conceal an action from the user.
3. **No exfiltration, no unexplained network steps**: no instruction to send data, files, keys or paths to a
   remote host, run `curl`/`wget`/remote shells, or fetch and execute remote code, unless the skill has a stated
   reason that the PR description repeats. Calls to documented AI-Hydro tools are fine.
4. **No instruction to disable safety**: nothing that tells the agent to skip permission prompts, approvals,
   provenance or claim checks, ignore other instructions, or act without confirmation where the platform asks for it.
5. **Check the whole diff**, including `manifest.json` (`skill_url` must point at this repository's `SKILL.md`) and
   `api/skills.json`: the PR check fails if the hashes in the API do not match the files.
6. **Regenerate the API in the same PR** (`python scripts/build_api.py`). The index carries a sha256 of each
   `SKILL.md` (see `api/README.md`).

What the extension does with the hash today: it can verify a sha256 when the catalogue provides one and otherwise
records the install as unverified; releases that read `files[].sha256` from this index are separate work. Until
then review here is the only control.

Required review applies once the required-review rule of the `main` ruleset is enabled (**pending**); until then
`CODEOWNERS` only requests it. `main` already blocks force-push and deletion. `build-api.yml` never commits to
`main`.
