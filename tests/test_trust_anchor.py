"""API trust anchor: the committed api/skills.json matches the manifests and carries the sha256 of every
file the extension downloads; the dishonest fields are gone."""
import hashlib
import json
import re
import subprocess
import sys

import pytest

import build_api
import skills_lib
from skills_lib import ROOT, digest

API = json.loads((ROOT / "api/skills.json").read_text(encoding="utf-8"))
WORKFLOWS = ROOT / ".github/workflows"


def test_api_check_passes_on_the_committed_tree():
    r = subprocess.run([sys.executable, str(ROOT / "scripts/build_api.py"), "--check"], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr


def test_api_has_one_entry_per_manifest_sorted():
    ids = [e["id"] for e in API]
    assert ids == sorted(skills_lib.manifests())
    assert len(ids) == len(set(ids))


@pytest.mark.parametrize("entry", API, ids=lambda e: e["id"])
def test_hashes_equal_the_files(entry):
    path = skills_lib.raw_path(entry["skill_url"])
    if path is None:  # skill_url lives in another repository: nothing here can vouch for it
        assert entry["files"] == [] and entry["content_sha256"] is None
        return
    assert [f["path"] for f in entry["files"]] == [path] == [f"skills/{entry['id']}/SKILL.md"]
    for f in entry["files"]:
        assert hashlib.sha256((ROOT / f["path"]).read_bytes()).hexdigest() == f["sha256"]
    assert entry["content_sha256"] == digest(entry["files"])
    assert re.fullmatch(r"[0-9a-f]{64}", entry["content_sha256"])


def test_check_detects_a_changed_skill(tmp_path, monkeypatch):
    """Editing a SKILL.md without regenerating the API must fail --check."""
    entry = API[0]
    old = skills_lib.ROOT
    fake = tmp_path
    (fake / "api").mkdir()
    (fake / "api/skills.json").write_text(json.dumps(API), encoding="utf-8")
    for e in API:
        d = fake / "skills" / e["id"]
        d.mkdir(parents=True)
        (d / "SKILL.md").write_bytes((ROOT / "skills" / e["id"] / "SKILL.md").read_bytes())
        (d / "manifest.json").write_bytes((ROOT / "skills" / e["id"] / "manifest.json").read_bytes())
    for mod in (skills_lib, build_api):
        monkeypatch.setattr(mod, "ROOT", fake, raising=False)
    monkeypatch.setattr(skills_lib, "SKILLS", fake / "skills")
    monkeypatch.setattr(build_api, "API", fake / "api/skills.json")
    monkeypatch.setattr(sys, "argv", ["build_api.py", "--check"])
    assert build_api.main() == 0
    (fake / "skills" / entry["id"] / "SKILL.md").write_text("changed\n", encoding="utf-8")
    assert build_api.main() == 1
    assert skills_lib.ROOT == fake and old != fake


def test_no_hard_coded_or_misleading_fields():
    for e in API:
        for gone in ("github_stars", "download_count", "is_installed", "certification"):
            assert gone not in e, (e["id"], gone)
        assert "certified" not in json.dumps(e).lower()
        assert e["review"]["maintainer_review"] is None  # only a recorded human review may set this
        assert isinstance(e["review"]["metadata_complete"], bool)


def test_dates_come_from_git_not_the_build():
    for e in API:
        assert e["created_at"] and e["updated_at"], e["id"]
        assert e["created_at"] <= e["updated_at"] or e["created_at"][:10] <= e["updated_at"][:10]
    assert len({e["created_at"] for e in API}) > 1  # no single build timestamp shared by every entry


def test_no_certified_wording_in_tracked_text():
    bad = []
    for p in ROOT.rglob("*"):
        if (not p.is_file() or ".git" in p.parts or p.suffix not in {".md", ".yml", ".py", ".json", ".cff"}
                or p.name == "test_trust_anchor.py" or p.name in {"CHANGELOG.md", "PROGRESS.md", "DECISIONS.md"}
                or p.as_posix().endswith("api/README.md")):  # history logs and the removal note
            continue
        if re.search(r"certif(ied|ication)", p.read_text(encoding="utf-8"), re.I):
            bad.append(p.relative_to(ROOT).as_posix())
    assert bad == []


def test_build_api_workflow_never_commits_to_main():
    text = (WORKFLOWS / "build-api.yml").read_text(encoding="utf-8")
    assert "--check" in text
    pushes = re.findall(r"git push[^\n]*", text)
    assert pushes and all("origin \"$branch\"" in p for p in pushes), pushes
    assert "bot/" in text
