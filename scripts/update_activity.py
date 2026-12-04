"""Update the automated repository activity & release table in README.md.

Uses only the Python standard library and GitHub REST API (with optional
GITHUB_TOKEN for higher rate limits in GitHub Actions).
"""

from __future__ import annotations

import datetime as dt
import json
import hashlib
import os
import re
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
README = ROOT / "README.md"
OWNER = "yihe-csu"
REPOS = [
    ("CoProjNet", "Research software"),
    ("SAGE", "Research software"),
    ("stEDGE", "Research software"),
    ("AgentNotifier", "AI developer tool"),
    ("AgentBar", "AI developer tool"),
    ("GravityHUD", "AI developer tool"),
    ("CodexHUD", "AI developer tool"),
]

START_MARK = "<!-- ACTIVITY:START -->"
END_MARK = "<!-- ACTIVITY:END -->"


def gh_get(url: str) -> dict | None:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "yihe-csu-readme-updater",
    }
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return None
        raise


def fetch_repo_row(name: str, category: str) -> dict | None:
    info = gh_get(f"https://api.github.com/repos/{OWNER}/{name}")
    if not info:
        return None
    rel = gh_get(f"https://api.github.com/repos/{OWNER}/{name}/releases/latest")
    if rel and rel.get("tag_name"):
        rel_cell = f"[`{rel['tag_name']}`]({rel['html_url']})"
    else:
        rel_cell = f"`{info.get('default_branch', 'main')}`"
    pushed = (info.get("pushed_at") or info.get("updated_at") or "")[:10]
    stars = int(info.get("stargazers_count", 0))
    return {
        "name": name,
        "url": info["html_url"],
        "category": category,
        "release": rel_cell,
        "pushed": pushed or "—",
        "stars": stars,
    }


def build_table() -> str:
    rows = []
    for name, category in REPOS:
        row = fetch_repo_row(name, category)
        if row:
            rows.append(row)
    rows.sort(key=lambda r: r["pushed"], reverse=True)

    today = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
    lines = [
        "| Repository | Category | Latest | Updated | Stars |",
        "| --- | --- | --- | --- | ---: |",
    ]
    for r in rows:
        lines.append(
            f"| [**{r['name']}**]({r['url']}) | {r['category']} | {r['release']} | `{r['pushed']}` | {r['stars']} |"
        )
    lines.append("")
    lines.append(f"<sub>Updated automatically via GitHub Actions · {today} UTC</sub>")
    return "\n".join(lines)


def refresh_manifest() -> None:
    """Refresh the maintained snapshot when the activity block changes."""
    path = ROOT / "MANIFEST.json"
    if not path.is_file():
        return
    manifest = json.loads(path.read_text(encoding="utf-8"))
    for entry in manifest["files"]:
        target = (ROOT / entry["path"]).resolve()
        if not target.is_relative_to(ROOT.resolve()) or target == path.resolve():
            raise ValueError("Unsafe manifest entry")
        data = target.read_bytes()
        entry.update(bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
    manifest["snapshot_date"] = dt.datetime.now(dt.timezone.utc).date().isoformat()
    path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")


def main() -> None:
    text = README.read_text(encoding="utf-8")
    pattern = re.compile(
        re.escape(START_MARK) + r".*?" + re.escape(END_MARK),
        re.DOTALL,
    )
    if not pattern.search(text):
        raise SystemExit(f"Markers {START_MARK} / {END_MARK} not found in {README}")
    table = build_table()
    updated = pattern.sub(f"{START_MARK}\n{table}\n{END_MARK}", text, count=1)
    if updated != text:
        README.write_text(updated, encoding="utf-8", newline="\n")
        print("README.md updated.")
    else:
        print("README.md already up to date.")
    refresh_manifest()


if __name__ == "__main__":
    main()
