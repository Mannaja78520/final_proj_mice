"""Hub customizable 404/unavailable screen and Photobooth-APOE afterUpdate/stop config."""
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "main_python"))

import hub_fallback  # noqa: E402
import re  # noqa: E402

AREA = "hub"
TITLE = "customizable 404/unavailable screen and photobooth-apoe update config"
SLOW = False


def run(t):
    default_path = ROOT / "config" / "hub_fallback.default.json"
    t.ok(default_path.is_file(), "default fallback config exists")

    with tempfile.TemporaryDirectory(prefix="mice-fb-") as tmp:
        fb = hub_fallback.HubFallback(default_path, Path(tmp) / "hub_fallback.json")
        d = fb.load()
        t.ok("ขณะนี้ไม่สามารถใช้งานได้" in d["text"], "default Thai staff message present")
        t.eq(d["scroll"], False, "scroll defaults off")

        saved = fb.save({
            "text": "Booth closed\nContact staff",
            "color": "#ffee00",
            "bg_color": "#112233",
            "bg_transparent": True,
            "border_color": "#ffffff",
            "text_outline": "#000000",
            "size": 36,
            "width_pct": 80,
            "scroll": True,
        })
        t.eq(saved["size"], 36, "size persisted")
        t.eq(saved["scroll"], True, "scroll persisted")
        t.eq(fb.load()["width_pct"], 80, "width_pct reloaded from override file")

        page = fb.render_html(404, detail="missing")
        t.ok("miceScroll" in page and "prefers-reduced-motion" in page, "marquee HTML respects reduced motion")
        t.ok("Booth closed" in page and "2px solid #ffffff" in page, "custom message and border rendered")
        t.ok("-webkit-text-stroke:0.08em #000000" in page, "text outline rendered")

        # Validation rejects invalid inputs cleanly.
        for bad in (
            {"text": "x" * 2001},
            {"color": "red"},
            {"size": 10},
            {"size": 65},
            {"width_pct": 5},
        ):
            failed = False
            try:
                fb.save(bad)
            except ValueError:
                failed = True
            t.ok(failed, "invalid fallback rejected: " + json.dumps(bad))

        # XSS escaping check.
        fb.save({"text": "<script>alert(1)</script>", "scroll": False})
        safe = fb.render_html(404)
        t.ok("<script>" not in safe and "&lt;script&gt;" in safe, "HTML escaped in fallback render")

        # Concurrent saves serialize cleanly via unique temp files and lock.
        import concurrent.futures
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
            futs = [pool.submit(fb.save, {"text": "msg %d" % i, "size": 20 + i}) for i in range(8)]
            results = [f.result() for f in futs]
        t.eq(len(results), 8, "concurrent saves all succeed without .tmp collision")

        reset = fb.reset()
        t.eq(reset["text"], d["text"], "reset restores factory default")

    partners_raw = (ROOT / "config" / "partners.json").read_text(encoding="utf-8")
    stripped = re.sub(r'"(?:\\.|[^"\\])*"|//[^\n]*', lambda m: m.group(0) if m.group(0).startswith('"') else "", partners_raw)
    partners = json.loads(stripped)
    apoe = partners.get("photobooth-apoe") or {}
    steps = apoe.get("afterUpdate") or []
    t.ok(len(steps) >= 1, "photobooth-apoe declares rebuild/restart afterUpdate step")
    t.ok(all("scripts/**" in (s.get("when") or []) for s in steps), "photobooth-apoe afterUpdate also triggers on scripts/**")
    import main as hub_main
    fake = object.__new__(hub_main.Handler)
    fake.headers = {"Accept": "text/html,application/xhtml+xml"}
    t.ok(fake.wants_html("/missing-page"), "HTML browser request wants fallback page")
    t.ok(not fake.wants_html("/missing.gif"), ".gif stays non-HTML static 404")
    t.ok(not fake.wants_html("/missing.stl"), ".stl stays non-HTML static 404")
    t.ok(not fake.wants_html("/missing.yaml"), ".yaml stays non-HTML static 404")
    t.ok(not fake.wants_html("/api/missing"), "/api/* stays JSON 404")
