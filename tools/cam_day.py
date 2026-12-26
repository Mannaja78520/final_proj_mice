#!/usr/bin/env python3
"""Check every camera the Hub can see: one picture each, saved with its time.

    python tools/cam_day.py            # on the PC the Hub runs on
Reads only. Pictures and the result go to .local/cam_day/ (never in git).
"""
import argparse
import json
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / ".local" / "cam_day"


def get(url, timeout=20):
    with urllib.request.urlopen(url, timeout=timeout) as r:
        return r.read()


def run(hub, out=OUT):
    cams = json.loads(get(hub + "/api/cameras")).get("cameras") or []
    rows = []
    out.mkdir(parents=True, exist_ok=True)
    from gemini_guard import PHONE
    cams = [c for c in cams if not PHONE.search(str(c.get("name")) + " " + str(c.get("dev")))]   # never wake a phone
    for n, cam in enumerate(cams, 1):
        row = {"name": cam.get("name"), "dev": str(cam.get("dev", "")).split(":")[0]}
        start = time.perf_counter()
        try:
            data = get(hub + "/api/dev/cam.jpg?dev=" + urllib.parse.quote(cam["dev"], safe=""))
            row["ok"] = data[:2] == b"\xff\xd8" and len(data) > 1000
            row["bytes"] = len(data)
            if row["ok"]:
                (out / ("camera%d.jpg" % n)).write_bytes(data)
        except (OSError, KeyError) as e:
            row["ok"], row["why"] = False, e.__class__.__name__
        row["seconds"] = round(time.perf_counter() - start, 2)
        rows.append(row)
    (out / "result.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--hub", default="http://127.0.0.1:8642")
    rows = run(ap.parse_args().hub)
    for r in rows:
        print("%s  %-6s %5.2fs  %s" % ("PASS" if r["ok"] else "FAIL", r["dev"], r["seconds"], r["name"]))
    print("%d of %d cameras gave a picture. Saved in %s" % (sum(r["ok"] for r in rows), len(rows), OUT))
    return 0 if rows and all(r["ok"] for r in rows) else 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
