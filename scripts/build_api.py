#!/usr/bin/env python3
"""Build api/skills.json from skills/*/manifest.json.

This is the code the `Build Skills API` workflow runs, so the committed API is whatever a local run
produces. Nothing here uses today's date or invents a count:

  * created_at  = author date of the first git commit that added skills/<id>/ (kept from the committed
                  file when there is no history, empty for a skill not yet committed).
  * updated_at  = author date of the last git commit that touched skills/<id>/.
  * review      = what the checker looked at, and nothing more:
        metadata_complete   True when the manifest has a description, when_to_use, tools_used and tags
                            (checks_passed / checks_failed list them). It says NOTHING about whether the
                            skill is correct, safe or scientifically sound.
        maintainer_review   null until a maintainer records a review (reviewer, date, scope). Never set
                            by this script.
  * files / content_sha256  the trust anchor: sha256 of the file the extension downloads for the skill
                (SKILL.md at skill_url), and one digest over that list. See api/README.md. A skill whose
                skill_url points outside this repository has files [] and content_sha256 null: nothing
                here can vouch for bytes that live elsewhere.

github_stars, download_count and is_installed are not emitted: the first two were hard-coded 0 (not
data) and the extension counts installs itself and fills is_installed on the client.

Usage:  python scripts/build_api.py           write api/skills.json
        python scripts/build_api.py --check   exit 1 if the committed file differs (dates ignored)
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from skills_lib import ROOT, git_date, hashed_files, manifests, raw_path, read_json  # noqa: E402

API = ROOT / "api" / "skills.json"
DATE_FIELDS = ("created_at", "updated_at")

# Editorial choice of the maintainers (it used to be hard-coded in the workflow).
RECOMMENDED = {"flood-frequency-analysis", "watershed-analysis-workflow", "baseflow-separation"}


def review(manifest: dict) -> dict:
    """What the checker looks at is exactly what is listed: metadata, not correctness."""
    passed, failed = [], []
    for field in ("description", "when_to_use"):
        ok = isinstance(manifest.get(field), str) and bool(manifest[field].strip())
        (passed if ok else failed).append(field if ok else f"{field}: missing or empty")
    for field in ("tools_used", "tags"):
        val = manifest.get(field)
        ok = isinstance(val, list) and len(val) > 0
        (passed if ok else failed).append(field if ok else f"{field}: missing or empty list")
    return {"metadata_complete": not failed, "checks_passed": passed, "checks_failed": failed,
            "maintainer_review": None}


def build(existing: dict[str, dict]) -> list[dict]:
    items = []
    for skill_id, man in manifests().items():
        rel = f"skills/{skill_id}"
        prev = existing.get(skill_id, {})
        entry = dict(man)
        entry["is_recommended"] = skill_id in RECOMMENDED
        entry["created_at"] = git_date(rel, first=True) or prev.get("created_at") or ""
        entry["updated_at"] = git_date(rel) or prev.get("updated_at") or entry["created_at"]
        entry["review"] = review(man)
        # The extension fetches only skill_url (SKILL.md); assets/ are never installed.
        path = raw_path(man.get("skill_url", ""))
        if path is not None and (ROOT / path).is_file():
            entry.update(hashed_files([path]))
        else:
            entry.update({"files": [], "content_sha256": None})
        items.append(entry)
    return items


def dump(obj) -> str:
    return json.dumps(obj, indent=2, ensure_ascii=False) + "\n"


def strip_dates(items: list[dict]) -> list[dict]:
    return [{k: v for k, v in it.items() if k not in DATE_FIELDS} for it in items]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="exit 1 if api/skills.json is stale")
    a = ap.parse_args()
    old = read_json(API) if API.exists() else []
    new = build({e.get("id"): e for e in old})
    if a.check:
        if strip_dates(new) != strip_dates(old):
            print("stale: api/skills.json (run python scripts/build_api.py and commit the result)")
            return 1
        print(f"api up to date ({len(new)} skills)")
        return 0
    API.parent.mkdir(exist_ok=True)
    API.write_text(dump(new), encoding="utf-8")
    print(f"Built api/skills.json with {len(new)} skill(s):")
    for it in new:
        print(f"  - {it['id']}: metadata_complete={it['review']['metadata_complete']}, "
              f"hashed={'yes' if it['files'] else 'no (external skill_url)'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
