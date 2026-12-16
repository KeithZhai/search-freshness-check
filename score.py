#!/usr/bin/env python3
"""Score a run: position of the first result that states the fresh answer.

A result matches when every pattern for its task appears in its title, URL or returned text.
Usage: python3 score.py data/2026-12-16 [--chars 300]
--chars limits returned text per result, to check that longer text isn't what wins.
"""
import argparse, glob, json, os, re, statistics

ap = argparse.ArgumentParser()
ap.add_argument("run")
ap.add_argument("--chars", type=int, default=None)
a = ap.parse_args()
TASKS = {t["id"]: t["match"] for t in json.load(open(os.path.join(os.path.dirname(__file__), "tasks.json")))["tasks"]}


def text(r):
    parts = [r.get("snippet"), r.get("content"), r.get("text")] + (r.get("highlights") or [])
    body = " ".join(p for p in parts if isinstance(p, str))
    if a.chars is not None:
        body = body[:a.chars]
    return f"{r.get('title') or ''} {r.get('url') or ''} {body}".lower()


rows = {}
for f in glob.glob(os.path.join(a.run, "raw", "*.json")):
    d = json.load(open(f))
    res = (d.get("response") or {}).get("results") or []
    first = next((i + 1 for i, r in enumerate(res) if all(re.search(p, text(r)) for p in TASKS[d["task"]])), None)
    rows[(d["task"], d["vendor"], d["variant"])] = (first, d["ms"], d["status"])

cols = sorted({(v, var) for _, v, var in rows}, key=lambda c: (c[0], c[1]))
print("| Task | " + " | ".join(f"{v} {var}" for v, var in cols) + " |")
print("|---" * (len(cols) + 1) + "|")
for t in sorted(TASKS):
    print(f"| {t} | " + " | ".join(str(rows.get((t, v, var), (None,))[0] or "-") for v, var in cols) + " |")
print()
for v, var in cols:
    s = [rows[(t, v, var)] for t in sorted(TASKS) if (t, v, var) in rows]
    ok = [x[1] for x in s if x[2] == 200]
    print(f"{v:10} {var:6} top10 {sum(1 for x in s if x[0])}/{len(s)}  top3 {sum(1 for x in s if x[0] and x[0] <= 3)}/{len(s)}"
          f"  first {sum(1 for x in s if x[0] == 1)}/{len(s)}  median_ms {statistics.median(ok) if ok else '-'}")
print()
for v in sorted({v for v, _ in cols}):
    either = sum(1 for t in sorted(TASKS) if any((rows.get((t, v, var)) or (None,))[0] for var in ("plain", "window")))
    print(f"{v:10} top10 with either variant {either}/{len(TASKS)}")
