"""Collect public project metrics and opt-in traffic. Python standard library only."""
from __future__ import annotations

import argparse
import copy
import datetime as dt
import http.client
import json
import os
from pathlib import Path
import re
import time
import urllib.error
import urllib.request

from update_activity import OWNER, REPOS, refresh_manifest

ROOT = Path(__file__).resolve().parent.parent
START = "<!-- ANALYTICS:START -->"
END = "<!-- ANALYTICS:END -->"


class APIError(RuntimeError):
    """Safe, credential-free error suitable for public collection status."""


class GitHubAPI:
    def __init__(self, public_token="", traffic_token=""):
        self.public_token = public_token
        self.traffic_token = traffic_token

    def get(self, path, *, traffic=False):
        token = self.traffic_token if traffic else self.public_token
        if traffic and not token:
            raise APIError("traffic token not configured")
        if not path.startswith(f"/repos/{OWNER}/") or ".." in path:
            raise ValueError("Unexpected API path")
        headers = {"Accept": "application/vnd.github+json", "User-Agent": "yihe-csu-profile-analytics",
                   "X-GitHub-Api-Version": "2022-11-28"}
        if token:
            headers["Authorization"] = f"Bearer {token}"
        request = urllib.request.Request("https://api.github.com" + path, headers=headers)
        for attempt in range(3):
            try:
                with urllib.request.urlopen(request, timeout=20) as response:
                    return json.load(response)
            except urllib.error.HTTPError as exc:
                if (exc.code == 429 or exc.code >= 500) and attempt < 2:
                    time.sleep(attempt + 1)
                    continue
                raise APIError(f"HTTP {exc.code}") from None
            except (urllib.error.URLError, TimeoutError, ConnectionError, http.client.HTTPException):
                if attempt < 2:
                    time.sleep(attempt + 1)
                    continue
                raise APIError("network unavailable") from None
        raise APIError("network unavailable")


def stamp(now):
    return now.astimezone(dt.timezone.utc).replace(minute=0, second=0, microsecond=0).isoformat().replace("+00:00", "Z")


def count(value):
    if type(value) is not int or value < 0:
        raise ValueError("Invalid non-negative counter")
    return value


def merge_traffic(record, metric, payload, now):
    """Validate completely before replacing overlapping UTC days for one metric."""
    if not isinstance(payload, dict):
        raise ValueError("Expected traffic object")
    total, unique = count(payload["count"]), count(payload["uniques"])
    if unique > total or not isinstance(payload[metric], list):
        raise ValueError("Invalid traffic window")
    unique_key = "view_uniques" if metric == "views" else "clone_uniques"
    rows = {}
    today = now.astimezone(dt.timezone.utc).date()
    for row in payload[metric]:
        if not isinstance(row, dict) or not isinstance(row.get("timestamp"), str):
            raise ValueError("Expected daily traffic timestamp")
        timestamp = dt.datetime.fromisoformat(row["timestamp"].replace("Z", "+00:00"))
        if timestamp.utcoffset() != dt.timedelta(0) or timestamp.time() != dt.time(0):
            raise ValueError("Traffic timestamp must be UTC midnight")
        date = timestamp.date()
        value, uniques = count(row["count"]), count(row["uniques"])
        if uniques > value or date > today or date.isoformat() in rows:
            raise ValueError("Invalid daily traffic")
        rows[date.isoformat()] = {metric: value, unique_key: uniques, metric + "_observed_at": stamp(now)}
    if sum(row[metric] for row in rows.values()) != total:
        raise ValueError("Incomplete traffic response")
    dates = sorted(rows)
    if dates and dt.date.fromisoformat(dates[-1]) - dt.date.fromisoformat(dates[0]) > dt.timedelta(days=14):
        raise ValueError("Traffic response exceeds one reporting window")
    # GitHub's latest window can lag wall-clock time. Preserve returned dates;
    # omitted dates are unknown, including successful empty responses.
    for date, row in rows.items():
        record.setdefault("daily", {}).setdefault(date, {}).update(row)
    record.setdefault("windows", {})[metric] = {
        "count": total, "uniques": unique, "observed_at": stamp(now),
        "start_date": dates[0] if dates else None, "end_date": dates[-1] if dates else None}


def pages(api, path):
    page = 1
    while True:
        batch = api.get(f"{path}?per_page=100&page={page}")
        if not isinstance(batch, list):
            raise ValueError("Expected paginated list")
        if any(not isinstance(item, dict) for item in batch):
            raise ValueError("Expected paginated objects")
        yield from batch
        if len(batch) < 100:
            return
        page += 1


def release_downloads(api, name):
    """Sum attachments for all visible published releases, including prereleases."""
    base = f"/repos/{OWNER}/{name}/releases"
    total = 0
    for release in pages(api, base):
        if release["draft"]:
            continue
        release_id = count(release["id"])
        for asset in pages(api, f"{base}/{release_id}/assets"):
            total += count(asset["download_count"])
    return total


def safe_error(exc):
    if isinstance(exc, APIError):
        return str(exc)
    # Never publish arbitrary server bodies, response fields or exception messages.
    match = re.fullmatch(r"HTTP \d{3}", str(exc))
    return match.group() if match else "invalid or unavailable response"


def collect(history, api, now):
    if history.get("schema_version") != 1 or not isinstance(history.get("repositories"), dict):
        raise ValueError("Unsupported history format")
    result = copy.deepcopy(history)
    result["updated_at"] = stamp(now)
    today = now.astimezone(dt.timezone.utc).date().isoformat()
    # Configuration controls public output; never retain accidentally added repos.
    result["repositories"] = {name: result["repositories"].get(name, {}) for name, _ in REPOS}
    for name, category in REPOS:
        record = result["repositories"][name]
        record.update(category=category, errors={})
        try:
            info = api.get(f"/repos/{OWNER}/{name}")
            if not isinstance(info, dict):
                raise ValueError("Expected repository object")
            if info.get("private") is not False:
                # Drop cached records too if a tracked project becomes private.
                result["repositories"][name] = {"category": category, "errors": {"repository": "not a public repository"}}
                continue
            stars, forks = count(info["stargazers_count"]), count(info["forks_count"])
            record.setdefault("metadata", {}).update(stars=stars, forks=forks, observed_at=stamp(now))
            record.setdefault("snapshots", {}).setdefault(today, {}).update(stars=stars, forks=forks)
        except (RuntimeError, ValueError, KeyError, TypeError) as exc:
            record["errors"]["repository"] = safe_error(exc)
            # Without public visibility confirmation do not fetch further endpoints.
            continue
        try:
            downloads = release_downloads(api, name)
            record["metadata"].update(downloads=downloads, downloads_observed_at=stamp(now))
            record["snapshots"][today]["downloads"] = downloads
        except (RuntimeError, ValueError, KeyError, TypeError) as exc:
            record["errors"]["downloads"] = safe_error(exc)
        for metric in ("views", "clones"):
            try:
                payload = api.get(f"/repos/{OWNER}/{name}/traffic/{metric}?per=day", traffic=True)
                merge_traffic(record, metric, payload, now)
            except (RuntimeError, ValueError, KeyError, TypeError) as exc:
                record["errors"][metric] = safe_error(exc)
    return result


def read_history(root):
    path = root / "data/traffic_history.json"
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return {"schema_version": 1, "repositories": {}}


def run(root, api, now, *, render_only=False):
    from render_analytics import render_block, render_chart
    readme = root / "README.md"
    text = readme.read_text(encoding="utf-8")
    if text.count(START) != 1 or text.count(END) != 1 or text.index(START) > text.index(END):
        raise ValueError("README needs exactly one ordered analytics marker pair")
    history = read_history(root)
    if not render_only:
        history = collect(history, api, now)
    updated = re.sub(re.escape(START) + r".*?" + re.escape(END),
                     lambda _: f"{START}\n{render_block(history, now)}\n{END}", text, flags=re.S)
    outputs = {"data/traffic_history.json": json.dumps(history, ensure_ascii=False, indent=2) + "\n",
               "README.md": updated,
               "assets/analytics/traffic-light.svg": render_chart(history, now),
               "assets/analytics/traffic-dark.svg": render_chart(history, now, dark=True)}
    for relative, content in outputs.items():
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8", newline="\n")
    return history


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--render-only", action="store_true", help="Render existing data without network requests")
    args = parser.parse_args()
    now = dt.datetime.now(dt.timezone.utc)
    api = GitHubAPI(os.environ.get("GITHUB_TOKEN", ""), os.environ.get("GH_TRAFFIC_TOKEN", ""))
    history = run(ROOT, api, now, render_only=args.render_only)
    refresh_manifest()
    failures = sum(bool(record.get("errors")) for record in history["repositories"].values())
    print(f"Analytics: {len(history['repositories'])} repositories; {failures} with unavailable metrics.")
    if not args.render_only and not api.traffic_token:
        print("::warning::GH_TRAFFIC_TOKEN is not configured; traffic remains unavailable.")


if __name__ == "__main__":
    main()
