#!/usr/bin/env python3
"""Count skills.sh ranking entries that point to surge.sh, day by day.

Reads two independent public archives on GitHub. Standard library only.
No skill is downloaded, installed or run.

Usage: python3 scripts/trending_daily.py > data/trending-daily.csv
"""
import csv
import io
import json
import sys
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

RAW = "https://raw.githubusercontent.com/"
ARCHIVES = {
    "vishalsachdev/skills-sh": "vishalsachdev/skills-sh/HEAD/snapshots/{day}.json",
    "LinklyAI/best-skills": "LinklyAI/best-skills/HEAD/data/{day}/raw/skills-sh.csv",
}
DAYS = [f"2026-12-{d:02d}" for d in range(8, 24)]


def fetch(url):
    try:
        with urllib.request.urlopen(url, timeout=30) as r:
            return r.read().decode("utf-8")
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None  # no snapshot for that day
        raise


def rankings(text, path):
    """Return {list name: sources in ranking order}."""
    if path.endswith(".json"):
        return {"trending": [s["source"] for s in json.loads(text)["skills"]]}
    lists = {}
    for row in csv.DictReader(io.StringIO(text)):
        lists.setdefault(row["view"], []).append((int(row["rank"]), row["source"]))
    return {view: [source for _, source in sorted(rows)] for view, rows in lists.items()}


def measure(job):
    archive, day = job
    path = ARCHIVES[archive].format(day=day)
    text = fetch(RAW + path)
    if text is None:
        return [[archive, day, "", "", "", ""]]
    out = []
    for view, rows in sorted(rankings(text, path).items()):
        hits = [i for i, s in enumerate(rows, 1) if "surge.sh" in s]
        out.append([archive, day, view, len(rows), len(hits), hits[0] if hits else ""])
    return out


def main():
    out = csv.writer(sys.stdout, lineterminator="\n")
    out.writerow(["archive", "date", "list", "entries", "surge_sh_entries", "best_position"])
    jobs = [(a, d) for a in ARCHIVES for d in DAYS]
    with ThreadPoolExecutor(6) as pool:
        for rows in pool.map(measure, jobs):
            out.writerows(rows)


if __name__ == "__main__":
    main()
