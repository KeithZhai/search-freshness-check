#!/usr/bin/env python3
"""Send each task to each search API, plain and with a date window. Logs raw JSON.

Keys come from env vars: TINYFISH_API_KEY, EXA_API_KEY, TAVILY_API_KEY.
A vendor without a key is skipped. Keys are never written to the logs.
Usage: python3 run.py [out_dir] [--no-options]

By default each API gets the options its own docs recommend, fixed in tasks.json before the run:
TinySearch `purpose` on every task and `domain_type=news` on news tasks, Exa `category=news` on
news tasks (plus highlights), Tavily `topic=news` on news tasks. --no-options sends only the query
and the date window (how data/2026-12-16-first was run).
"""
import csv, json, os, sys, time, urllib.error, urllib.parse, urllib.request
from datetime import datetime, timedelta, timezone

UA = "search-freshness-check"
TASKS = json.load(open(os.path.join(os.path.dirname(__file__), "tasks.json")))["tasks"]
PYPI = {"T3": "langchain", "T4": "vllm", "T8": "fastapi"}


def call(method, url, headers, body=None):
    data = json.dumps(body).encode() if body is not None else None
    h = {"User-Agent": UA, **headers}
    if data:
        h["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=h, method=method)
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            status, payload = r.status, json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        status, payload = e.code, {"error": e.read().decode()[:2000]}
    except Exception as e:  # logged, not retried
        status, payload = 0, {"error": repr(e)}
    return status, round((time.time() - t0) * 1000), payload


def since(window):
    return datetime.now(timezone.utc) - timedelta(minutes=window)


OPTIONS = "--no-options" not in sys.argv


def tinysearch(key, t, window):
    p = {"query": t["query"]}
    if OPTIONS:
        p["purpose"] = t["purpose"]
        if t["news"]:
            p["domain_type"] = "news"
    if window:
        p["recency_minutes"] = window
    return call("GET", "https://api.search.tinyfish.ai?" + urllib.parse.urlencode(p), {"X-API-Key": key})


def exa(key, t, window):
    b = {"query": t["query"], "numResults": 10, "contents": {"highlights": True}}
    if OPTIONS and t["news"]:
        b["category"] = "news"
    if window:
        b["startPublishedDate"] = since(window).strftime("%Y-%m-%dT%H:%M:%S.000Z")
    return call("POST", "https://api.exa.ai/search", {"x-api-key": key}, b)


def tavily(key, t, window):
    b = {"query": t["query"], "max_results": 10}
    if OPTIONS and t["news"]:
        b["topic"] = "news"
    if window:
        b["start_date"] = since(window).strftime("%Y-%m-%d")  # day granularity only
    return call("POST", "https://api.tavily.com/search", {"Authorization": "Bearer " + key}, b)


VENDORS = [("tinysearch", "TINYFISH_API_KEY", tinysearch), ("exa", "EXA_API_KEY", exa), ("tavily", "TAVILY_API_KEY", tavily)]


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    out = args[0] if args else "data/" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%MZ")
    os.makedirs(os.path.join(out, "raw"), exist_ok=True)
    active = [(n, os.environ[k], fn) for n, k, fn in VENDORS if os.environ.get(k)]
    print("vendors:", ", ".join(n for n, _, _ in active))
    truth = {}
    for t, pkg in PYPI.items():
        _, _, js = call("GET", f"https://pypi.org/pypi/{pkg}/json", {})
        v = js.get("info", {}).get("version")
        truth[t] = {"package": pkg, "latest": v,
                    "uploaded": (js.get("releases", {}).get(v) or [{}])[0].get("upload_time_iso_8601")}
    truth["captured_at"] = datetime.now(timezone.utc).isoformat()
    json.dump(truth, open(os.path.join(out, "truth-pypi.json"), "w"), indent=2)
    for t in TASKS:
        for variant, win in (("plain", None), ("window", t["window_minutes"])):
            for name, key, fn in active:
                utc = datetime.now(timezone.utc).isoformat(timespec="seconds")
                st, ms, js = fn(key, t, win)
                json.dump({"task": t["id"], "vendor": name, "variant": variant, "utc": utc, "query": t["query"],
                           "window_minutes": win, "status": st, "ms": ms, "response": js},
                          open(os.path.join(out, "raw", f"{t['id']}_{name}_{variant}.json"), "w"), indent=1)
                print(t["id"], name, variant, st, f"{ms}ms")
                time.sleep(1)


if __name__ == "__main__":
    main()
