"""Shared helpers for the Skills repo scripts (stdlib only, except PyYAML in lint_skills.py)."""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS = ROOT / "skills"
REPO = "AI-Hydro/Skills"
RAW = f"https://raw.githubusercontent.com/{REPO}/main"
TREE = f"https://github.com/{REPO}/tree/main"


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def skill_dirs() -> list[Path]:
    """Every directory under skills/ that holds a SKILL.md, sorted by id."""
    return sorted(p.parent for p in SKILLS.glob("*/SKILL.md"))


def manifests() -> dict[str, dict]:
    """{skill id: manifest.json content} for the skills that have a manifest (sorted by id)."""
    out = {}
    for d in skill_dirs():
        m = d / "manifest.json"
        if m.exists():
            out[d.name] = read_json(m)
    return out


def git_date(path: str, first: bool = False) -> str | None:
    """Author date (ISO 8601, with offset) of the last (or first) commit touching `path`.

    None without history (a shallow clone) or when the path has no commit yet.
    """
    cmd = ["git", "-C", str(ROOT), "log", "--format=%aI"]
    cmd += ["--diff-filter=A"] if first else ["-1"]
    cmd += ["--", path]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, check=True)
    except (OSError, subprocess.CalledProcessError):
        return None
    lines = [ln for ln in r.stdout.split() if ln]
    if not lines:
        return None
    return lines[-1] if first else lines[0]


def sha256_file(path: Path) -> str:
    """sha256 (hex) of the file's exact bytes, which are what raw.githubusercontent.com serves."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def hashed_files(rels: list[str]) -> dict:
    """The trust-anchor block of an API entry for the repo-relative `rels` (posix paths).

    {"files": [{"path", "sha256"}, ...] sorted by path, "content_sha256": ...} where content_sha256 is the
    sha256 of the text "<sha256>  <path>\\n" for each file in that order (`sha256sum` format, so it can be
    reproduced with `sha256sum <files> | sha256sum` run from the repo root).
    """
    files = [{"path": r, "sha256": sha256_file(ROOT / r)} for r in sorted(set(rels))]
    return {"files": files, "content_sha256": digest(files)}


def digest(files: list[dict]) -> str:
    listing = "".join(f"{f['sha256']}  {f['path']}\n" for f in files)
    return hashlib.sha256(listing.encode("utf-8")).hexdigest()


def raw_path(url: str) -> str | None:
    """Repo-relative path of a raw.githubusercontent.com URL under RAW; None for any other URL."""
    prefix = RAW + "/"
    if not isinstance(url, str) or not url.startswith(prefix) or len(url) == len(prefix):
        return None
    return url[len(prefix):]


FRONT_RE = re.compile(r"\A---[ \t]*\n(.*?)\n---[ \t]*(?:\n|\Z)", re.DOTALL)


def split_frontmatter(text: str) -> tuple[str | None, str]:
    """(front-matter YAML text, body). The opening fence must be the first bytes of the file (column 0)."""
    m = FRONT_RE.match(text)
    if not m:
        return None, text
    return m.group(1), text[m.end():]
