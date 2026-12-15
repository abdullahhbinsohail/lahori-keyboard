#!/usr/bin/env python3
"""
Record install counts as evidence.

    python lahori/tools/install_counts.py            # fetch download counts from GitHub Releases
    python lahori/tools/install_counts.py --no-fetch # only rebuild the report from saved data

The keyboard itself never reports anything (no internet permission), so it can't count installs.
This records two honest measures instead:
  1. Downloads of each APK attached to a GitHub Release. GitHub counts these publicly.
     Appended to lahori/evidence/download_history.csv with the date, so growth over time is visible.
     A download is not proof of an install, and the report says so.
  2. Installs you saw or did yourself (test phones, help at a stall), entered by hand in
     lahori/evidence/manual_installs.csv: date, where, count, how you counted.
Writes lahori/evidence/install_counts.md.

A GitHub workflow (.github/workflows/lahori-install-counts.yml) runs this every Monday and commits
the result, so the history carries GitHub's own timestamps.
"""

import argparse
import csv
import datetime
import json
import os
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "lahori" / "evidence"
HISTORY = EVIDENCE / "download_history.csv"
MANUAL = EVIDENCE / "manual_installs.csv"
OUT = EVIDENCE / "install_counts.md"
REPO = os.environ.get("GITHUB_REPOSITORY", "abdullahhbinsohail/lahori-keyboard")


def fetch_releases(from_json=None):
    if from_json:
        return json.loads(Path(from_json).read_text(encoding="utf-8"))
    req = urllib.request.Request(f"https://api.github.com/repos/{REPO}/releases?per_page=100",
                                 headers={"Accept": "application/vnd.github+json", "User-Agent": "lahori-keyboard"})
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def read_csv(path):
    if not path.exists():
        return []
    lines = [l for l in path.read_text(encoding="utf-8-sig").splitlines() if l.strip() and not l.startswith("#")]
    return list(csv.DictReader(lines))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-fetch", action="store_true")
    ap.add_argument("--from-json", help="read releases from a saved API response (for testing)")
    args = ap.parse_args()
    today = datetime.date.today().isoformat()

    history = read_csv(HISTORY)
    if not args.no_fetch:
        releases = fetch_releases(args.from_json)
        new_rows = []
        for rel in releases:
            if rel.get("draft"):
                continue
            for asset in rel.get("assets", []):
                if asset.get("name", "").endswith(".apk"):
                    new_rows.append({"date": today, "release": rel.get("tag_name", ""),
                                     "published": (rel.get("published_at") or "")[:10],
                                     "asset": asset["name"], "downloads": str(asset.get("download_count", 0))})
        history = [h for h in history if h["date"] != today] + new_rows
        with HISTORY.open("w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=["date", "release", "published", "asset", "downloads"], lineterminator="\n")
            w.writeheader()
            w.writerows(history)

    if not MANUAL.exists():
        MANUAL.write_text("date,where,count,how_counted\n", encoding="utf-8")
    manual = read_csv(MANUAL)

    latest_date = max((h["date"] for h in history), default=None)
    latest = [h for h in history if h["date"] == latest_date]
    total_downloads = sum(int(h["downloads"]) for h in latest)
    total_manual = sum(int(m["count"] or 0) for m in manual)

    o = []
    o.append("# Install counts\n")
    o.append(f"Generated {today} by `lahori/tools/install_counts.py`. The keyboard has no internet permission and "
             "reports nothing, so these are the two honest measures available.\n")
    o.append("| Measure | Count | What it means |\n|---|---|---|")
    o.append(f"| APK downloads from GitHub Releases | {total_downloads if latest else 0} | Counted by GitHub"
             f"{f' as of {latest_date}' if latest_date else ''}. A download isn't proof of an install. |")
    o.append(f"| Installs seen or done in person | {total_manual} | Entered by hand in `manual_installs.csv` |\n")
    if not history:
        o.append("No release published yet, so there are no downloads to count. Publish one with the APK attached "
                 "(see `release/RELEASE_CHECKLIST.md`).\n")
    else:
        o.append("## Downloads by release (latest count)\n\n| Release | Published | File | Downloads |\n|---|---|---|---|")
        for h in latest:
            o.append(f"| {h['release']} | {h['published']} | {h['asset']} | {h['downloads']} |")
        o.append("\n## Total downloads over time\n\n| Date | Total |\n|---|---|")
        by_date = {}
        for h in history:
            by_date[h["date"]] = by_date.get(h["date"], 0) + int(h["downloads"])
        for d in sorted(by_date):
            o.append(f"| {d} | {by_date[d]} |")
        o.append("")
    if manual:
        o.append("## Installs seen in person\n\n| Date | Where | Count | How counted |\n|---|---|---|---|")
        for m in manual:
            o.append(f"| {m['date']} | {m['where']} | {m['count']} | {m['how_counted']} |")
        o.append("")
    OUT.write_text("\n".join(o) + "\n", encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)}: {total_downloads} downloads, {total_manual} in-person installs")


if __name__ == "__main__":
    main()
