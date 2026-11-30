#!/usr/bin/env python3
"""Lint skills/*/SKILL.md and manifest.json.

A SKILL.md is injected verbatim into the agent's system prompt, so this is a pointer for the human
reviewer (CONTRIBUTING "Security review"), not an approval: a clean run says nothing about whether the
instructions are safe.

Errors (exit 1) mirror what `aihydro-tools` ai_hydro/skills/registry.py silently drops at load time
(`_parse_frontmatter` + `_lint_skill`): a skill that fails them never shows up in `list_skills`.
  - the file starts with `---` at column 0 and the closing `---` is at column 0
  - the front matter is valid YAML (a mapping)
  - `name`, `description`, `when_to_use`, `domain` are present, non-empty strings
Plus repository rules: `name` equals the directory name, the skill has a manifest.json whose `id`
equals the directory name and whose `skill_url` for this repository points at that SKILL.md, and the
SKILL.md has no invisible/bidirectional control characters.

Warnings (never fail): SKILL.md over 500 lines (the Agent Skills size guideline; the whole body is
injected into the prompt on every turn), HTML comments, and network/exfiltration-looking commands that
a reviewer should read twice.

Known debt: scripts/lint_baseline.json lists problems that already exist in merged skills and would need
a content edit to fix. They are reported as warnings; anything not listed fails. A listed problem that
no longer occurs also fails, so the baseline can only shrink.

Usage:  python scripts/lint_skills.py [--strict]   (--strict: known debt fails too)
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from skills_lib import ROOT, SKILLS, raw_path, read_json, split_frontmatter  # noqa: E402

REQUIRED = ("name", "description", "when_to_use", "domain")
MAX_LINES = 500
BASELINE = ROOT / "scripts" / "lint_baseline.json"

# Escapes only: this file must not itself contain invisible characters.
HIDDEN_RE = re.compile(
    "[\u200b-\u200f\u202a-\u202e\u2060-\u2064\u2066-\u2069\ufeff"   # zero-width, bidi marks/overrides, word joiner, BOM
    "\u061c\u00ad\u180e\u034f\u2028\u2029\u3164"                      # Arabic mark, soft hyphen, Mongolian vowel sep., CGJ, line/para sep., Hangul filler
    "\ufe00-\ufe0f"                                                   # variation selectors
    "\U000e0000-\U000e007f]"                                          # Unicode tag characters
)
COMMENT_RE = re.compile(r"<!--")
NETWORK_RE = re.compile(r"\b(curl|wget|nc|ncat|scp|ssh)\s|\bbase64\s+(-d|--decode)|\b(requests|httpx)\.(get|post|put)\(|\burlopen\(")


def lint_skill_text(text: str) -> tuple[list[str], list[str], dict]:
    """(errors, warnings, front-matter mapping) for the text of one SKILL.md."""
    errors: list[str] = []
    warnings: list[str] = []
    fm_text, _ = split_frontmatter(text)
    meta: dict = {}
    if fm_text is None:
        errors.append("front matter: the file must start with '---' at column 0 and close it with '---' at column 0")
    else:
        try:
            loaded = yaml.safe_load(fm_text)
        except yaml.YAMLError as exc:
            errors.append(f"front matter: invalid YAML ({str(exc).splitlines()[0]})")
            loaded = None
        if loaded is not None and not isinstance(loaded, dict):
            errors.append("front matter: must be a YAML mapping")
        elif isinstance(loaded, dict):
            meta = loaded
            for field in REQUIRED:
                val = meta.get(field)
                if val is None or (isinstance(val, str) and not val.strip()) or val == "":
                    errors.append(f"missing or empty '{field}'")
                elif not isinstance(val, str):
                    errors.append(f"'{field}' must be a string")
    if HIDDEN_RE.search(text):
        errors.append("contains invisible or bidirectional control characters")
    n_lines = len(text.splitlines())
    if n_lines > MAX_LINES:
        warnings.append(f"{n_lines} lines (guideline: at most {MAX_LINES}); the whole file is injected into the agent prompt")
    if COMMENT_RE.search(text):
        warnings.append("contains an HTML comment (hidden from rendered Markdown, still read by the agent)")
    hits = sorted({m.group(0).strip() for m in NETWORK_RE.finditer(text)})
    if hits:
        warnings.append("network/remote-shell commands to read twice: " + ", ".join(hits))
    return errors, warnings, meta


def lint_skill(skill_dir: Path) -> tuple[list[str], list[str]]:
    sid = skill_dir.name
    errors, warnings, meta = lint_skill_text((skill_dir / "SKILL.md").read_text(encoding="utf-8"))
    if isinstance(meta.get("name"), str) and meta["name"] != sid:
        errors.append(f"'name' ({meta['name']}) must equal the directory name ({sid})")
    mpath = skill_dir / "manifest.json"
    if not mpath.exists():
        errors.append("missing manifest.json (the skill is not in api/skills.json)")
    else:
        try:
            man = read_json(mpath)
        except ValueError as exc:
            errors.append(f"manifest.json is not valid JSON ({exc})")
            man = None
        if isinstance(man, dict):
            if man.get("id") != sid:
                errors.append(f"manifest id ({man.get('id')}) must equal the directory name ({sid})")
            for field in ("name", "description", "version", "author", "tags", "when_to_use", "skill_url", "github_url"):
                if not man.get(field):
                    errors.append(f"manifest.json: missing or empty '{field}'")
            rel = raw_path(man.get("skill_url", ""))
            if rel is not None and rel != f"skills/{sid}/SKILL.md":
                errors.append(f"manifest skill_url points at {rel}, expected skills/{sid}/SKILL.md")
    return errors, warnings


def load_baseline() -> dict[str, list[str]]:
    return read_json(BASELINE) if BASELINE.exists() else {}


def run(strict: bool = False, out=print) -> int:
    baseline = load_baseline()
    failures = 0
    known = 0
    n_warn = 0
    dirs = sorted(p.parent for p in SKILLS.glob("*/SKILL.md"))
    for d in dirs:
        errors, warnings = lint_skill(d)
        debt = set(baseline.get(d.name, []))
        fatal = [e for e in errors if strict or e not in debt]
        legacy = [e for e in errors if e in debt and not strict]
        stale = [e for e in debt if e not in errors]
        for e in fatal:
            out(f"ERROR  {d.name}: {e}")
        for e in legacy:
            out(f"WARN   {d.name}: {e} (known debt, see scripts/lint_baseline.json)")
        for e in stale:
            out(f"ERROR  {d.name}: baseline lists '{e}' but it no longer occurs; remove it from scripts/lint_baseline.json")
        for w in warnings:
            out(f"WARN   {d.name}: {w}")
            if "GITHUB_ACTIONS" in __import__("os").environ:
                out(f"::warning file=skills/{d.name}/SKILL.md::{w}")
        failures += len(fatal) + len(stale)
        known += len(legacy)
        n_warn += len(warnings)
    for sid in sorted(set(baseline) - {d.name for d in dirs}):
        out(f"ERROR  {sid}: baseline entry for a skill that no longer exists")
        failures += 1
    out(f"{len(dirs)} skills: {failures} error(s), {known} known-debt warning(s), {n_warn} other warning(s)")
    return 1 if failures else 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--strict", action="store_true", help="treat known debt as errors")
    return run(ap.parse_args().strict)


if __name__ == "__main__":
    sys.exit(main())
