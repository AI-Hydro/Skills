"""CONTRIBUTORS.md generation, CITATION.cff, CODEOWNERS, LICENSE and workflow YAML."""
import json
import subprocess
import sys

import yaml

import gen_contributors
from skills_lib import ROOT


def test_contributors_check_passes_on_the_tree():
    r = subprocess.run([sys.executable, str(ROOT / "scripts/gen_contributors.py"), "--check"], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout
    assert "not credited" not in r.stderr  # every manifest names a person; no label is left uncredited


def test_humans_only_are_credited():
    assert gen_contributors.is_human("Mohammad Galib")
    for name in ("AI-Hydro Team", "AI-Hydro Agent", "Claude", "github-actions[bot]", "ChatGPT", "Codex", "GPT-4",
                 "LLM", "AI assistant", "Copilot", "Gemini", "Agent", "Research Bot", "ai-hydro  agent"):
        assert not gen_contributors.is_human(name), name
    assert gen_contributors.split_authors("A B; C D and E F") == ["A B", "C D", "E F"]
    humans, others = gen_contributors.collect()
    assert "AI-Hydro Team" not in others and "AI-Hydro Team" not in humans
    text = (ROOT / "CONTRIBUTORS.md").read_text(encoding="utf-8")
    credited = text.split("## Not attributed")[0]
    assert "AI-Hydro Team" not in credited and "Mohammad Galib" in credited


def test_every_manifest_author_appears_in_exactly_one_section():
    humans, others = gen_contributors.collect()
    listed = sorted(s for v in list(humans.values()) + list(others.values()) for s in v)
    manifests = sorted(p.parent.name for p in (ROOT / "skills").glob("*/manifest.json"))
    assert listed == manifests


def test_citation_cff_and_license():
    cff = yaml.safe_load((ROOT / "CITATION.cff").read_text(encoding="utf-8"))
    for key in ("cff-version", "message", "title", "authors", "license", "repository-code"):
        assert cff[key]
    assert cff["license"] == "CC-BY-4.0"
    assert cff["authors"][0]["family-names"] == "Galib"
    lic = (ROOT / "LICENSE").read_text(encoding="utf-8")
    assert lic.startswith("Attribution 4.0 International")
    assert "Creative Commons Attribution 4.0 International Public License" in lic


def test_codeowners_names_the_owner():
    lines = [l for l in (ROOT / ".github/CODEOWNERS").read_text().splitlines() if l and not l.startswith("#")]
    assert lines == ["*       @galib9690"]


def test_workflows_parse_and_checks_runs_every_gate():
    for f in (ROOT / ".github/workflows").glob("*.yml"):
        assert isinstance(yaml.safe_load(f.read_text(encoding="utf-8")), dict), f.name
    checks = (ROOT / ".github/workflows/checks.yml").read_text(encoding="utf-8")
    for needle in ("lint_skills.py", "build_api.py --check", "gen_contributors.py --check", "pytest"):
        assert needle in checks, needle
    wf = yaml.safe_load((ROOT / ".github/workflows/build-api.yml").read_text(encoding="utf-8"))
    assert wf["permissions"] == {"contents": "read"}
    assert wf["jobs"]["refresh"]["if"] == "github.event_name == 'workflow_dispatch'"


def test_code_licence_is_mit_for_ai_hydro_contributors():
    text = (ROOT / "LICENSE-CODE").read_text(encoding="utf-8")
    assert text.startswith("MIT License") and "Copyright (c) 2026 AI-Hydro contributors" in text
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "LICENSE-CODE" in readme and "CC BY 4.0" in readme


def test_gitattributes_forces_lf_and_deploy_uses_the_pushed_sha():
    assert "* text=auto eol=lf" in (ROOT / ".gitattributes").read_text(encoding="utf-8").splitlines()
    wf = (ROOT / ".github/workflows/build-api.yml").read_text(encoding="utf-8")
    assert "ref: ${{ github.sha }}" in wf and "ref: main" not in wf
    for f in ("README.md", "CITATION.cff"):
        assert "does not yet do this" in (ROOT / f).read_text(encoding="utf-8"), f


def test_real_people_are_not_flagged():
    for name in ("Claude Monet", "Maria Bot", "Codex Ng", "Gemini Rossi", "Agent Smith Jr", "Bot Lee Kim",
                 "Teamer Ali", "Gpt Okoye", "John Agent", "Ana Assistant", "Mohammad Galib"):
        assert gen_contributors.is_human(name), name


def test_human_confirmed_escape_and_org_labels_never_fail(tmp_path, monkeypatch):
    assert gen_contributors.is_human("Claude", confirmed=True)
    mans = {"a": {"author": "Claude", "human_confirmed": True}, "b": {"author": "AI-Hydro Team"},
            "c": {"author": "Maria Bot"}, "d": {"author": "Ada Lovelace; Codex"}}
    monkeypatch.setattr(gen_contributors, "manifests", lambda: mans)
    humans, others = gen_contributors.collect()
    assert set(humans) == {"Claude", "Maria Bot", "Ada Lovelace"}
    assert set(others) == {"AI-Hydro Team", "Codex"}
    monkeypatch.setattr(sys, "argv", ["gen_contributors.py"])
    monkeypatch.setattr(gen_contributors, "OUT", tmp_path / "C.md")
    assert gen_contributors.main() == 0
    assert "Not attributed to an individual" in (tmp_path / "C.md").read_text()


def test_spec_cases():
    for ok in ("Claude Monet", "Maria Bot", "Codex Ng"):
        assert gen_contributors.is_human(ok), ok
    for bad in ("AI-Hydro Agent", "ChatGPT", "dependabot[bot]"):
        assert not gen_contributors.is_human(bad), bad
    for org in ("AI-Hydro Team", "AI-Hydro", "AI-Hydro contributors"):
        assert not gen_contributors.is_human(org) and org.casefold() in gen_contributors.ORG_NAMES


def test_the_first_party_skills_are_credited_to_their_author():
    """Owner decision 2026-11-30: the skills that named "AI-Hydro Team" are credited to the person who wrote them.
    `author` is a plain string in this schema (no handle or affiliation field); CITATION.cff carries the affiliation."""
    authors = {p.parent.name: json.loads(p.read_text(encoding="utf-8"))["author"] for p in (ROOT / "skills").glob("*/manifest.json")}
    assert len(authors) >= 17 and "AI-Hydro Team" not in authors.values()
    assert all(isinstance(a, str) and gen_contributors.split_authors(a) for a in authors.values())
    humans, _ = gen_contributors.collect()
    assert len(humans["Mohammad Galib"]) >= 17
    api = {e["id"]: e["author"] for e in json.loads((ROOT / "api/skills.json").read_text(encoding="utf-8"))}
    assert api == authors
