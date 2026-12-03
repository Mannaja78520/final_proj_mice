"""Open every app by every way in, in a real browser, and say which ones work.

    python tools/entry_check.py --base http://127.0.0.1:8742 [--lan http://192.168.1.5:8742]
                                [--admin user:password] [--apps a,b] [--ways tile,guest,...] [--out file.json] [--shots folder]

WHY (user 2026-12-03): entering an app by its card, the visitor screen, a typed
address or a phone each had their own bug, and one page opened by hand never
showed the others. Every way ends on the same questions:

  * did the page load with no script error and no failed request;
  * is the way back right for that way in, and does pressing it arrive;
  * an outside program (config/partners.json): did its OWN screen come up, and
    not "Kiosk not paired";
  * does nothing stick out sideways.

Needs Playwright for Python and Edge or Chrome. It starts the friend apps it
opens, like a person would. The hub under test can be a spare one
(main.py --port N with MICE_HUB_AUTH / MICE_EXTENSIONS pointing at spare files).
"""
import argparse
import json
import re
import sys
import time
from pathlib import Path

WAYS = ("tile", "tools", "typed", "noslash", "guest", "show", "admin", "phone", "phoneguest")
NOT_IN = re.compile(r"not paired|is not paired|invalid host|not found|refused|ERR_", re.I)
IGNORE = re.compile(r"autofocus|favicon|ResizeObserver", re.I)


class Visit:
    """One browser tab and what went wrong in it."""

    def __init__(self, page):
        self.page, self.bad = page, []
        page.on("pageerror", lambda e: self.bad.append("script: " + str(e)[:140]))
        page.on("console", lambda m: self.bad.append("console: " + m.text[:140]) if m.type == "error" else None)
        page.on("response", lambda r: self.bad.append("%d %s" % (r.status, r.url[:120])) if r.status >= 400 else None)

    def faults(self):
        return sorted({b for b in self.bad if not IGNORE.search(b)})


class EntryCheck:
    def __init__(self, browser, args):
        self.b, self.a = browser, args
        self.rows = []
        self.shots = Path(args.shots) if args.shots else None
        if self.shots:
            self.shots.mkdir(parents=True, exist_ok=True)

    # ---- the hub, asked the way a page asks it --------------------------------
    def api(self, ctx, path, body=None):
        url = self.a.base + path
        r = ctx.request.get(url) if body is None else ctx.request.post(
            url, data=json.dumps(body), headers={"Content-Type": "application/json", "Origin": self.a.base})
        return r.json()

    def login(self, ctx):
        user, _, word = self.a.admin.partition(":")
        return self.api(ctx, "/api/login", {"user": user, "password": word})

    def context(self, way):
        size = {"phone": (360, 740), "phoneguest": (360, 740), "guest": (1920, 1080), "show": (1920, 1080)}
        w, h = size.get(way, (1440, 900))
        touch = way not in ("tile", "tools", "typed", "noslash", "admin")
        return self.b.new_context(viewport={"width": w, "height": h}, has_touch=touch,
                                  is_mobile=way.startswith("phone"), locale="th-TH")

    # ---- one way in -------------------------------------------------------------
    def enter(self, ctx, way, app):
        """The tab that ends up on the app's page, entered as a person would."""
        base = self.a.lan if way.startswith("phone") else self.a.base
        page = ctx.new_page()
        if way in ("tile", "tools", "admin"):
            if way == "admin":
                page.goto(base + "/admin")
                page.wait_for_timeout(500)
                user, _, word = self.a.admin.partition(":")
                self.login(ctx)
                page.reload()
                later = page.locator("button:has-text('เตือนฉันทีหลัง')")     # first run: choose your own password
                page.wait_for_timeout(1500)
                if later.count():
                    later.first.click()
            else:
                page.goto(base + "/")
            if app.get("tech"):
                page.locator("#advOn").check()
            box = "#homeTools"
            if way == "tools":
                tab = page.locator("[data-t=tools], [data-tab-btn=tools], button:has-text('เครื่องมือ')").first
                tab.click()
                box = "#tools"
            link = page.locator("%s a[href$='%s']" % (box, app["path"])).first
            link.wait_for(state="visible", timeout=10000)
            with ctx.expect_page() as new:
                link.click()
            return new.value, "/"
        if way in ("guest", "show", "phoneguest"):
            page.goto(base + ("/" if way == "show" else "/guest/"))
            card = page.locator(".guest-card[href*='%s?']" % app["path"]).first
            card.wait_for(state="visible", timeout=10000)
            card.tap()
            page.wait_for_url(lambda u: "/guest/" not in u and not u.rstrip("/").endswith(str(base)), timeout=10000)
            return page, "/guest/"
        path = app["path"].rstrip("/") if way == "noslash" else app["path"]
        page.goto(base + path)
        return page, "/"

    def outside(self, ctx, page, app, way):
        """Its own screen: "" when it came up, else what was there instead."""
        if not app.get("needs"):
            return ""
        if way in ("guest", "show", "phoneguest"):
            frame = page.locator("#mice-stage")
            try:
                frame.wait_for(state="visible", timeout=self.a.start * 1000)
            except Exception:                                # noqa: BLE001
                return "no screen: " + " ".join(page.locator("body").inner_text().split())[:140]
            page.wait_for_timeout(3000)
            kids = [f for f in page.frames if f != page.main_frame and f.url not in ("", "about:blank")]
            box = frame.bounding_box() or {}
            if box.get("height", 0) < 300:
                return "its screen is only %d px high" % box.get("height", 0)
            return self.reads(kids[0] if kids else page)
        button = page.locator("#boothBtn, #openBtn").first
        with ctx.expect_page() as new:
            button.click()
        tab = new.value
        until = time.time() + self.a.start
        while time.time() < until and tab.url == "about:blank" and not tab.is_closed():
            page.wait_for_timeout(500)
        if tab.is_closed():
            return "did not open: " + " ".join(page.locator("#stat").inner_text().split())[:140]
        tab.wait_for_timeout(3000)
        got = self.reads(tab)
        if not got and page.locator("#adminBtn").count() and way != "phone":
            with ctx.expect_page() as new:
                page.locator("#adminBtn").click()
            adm = new.value
            adm.wait_for_timeout(4000)
            got = self.reads(adm)
            got = "admin page: " + got if got else ""
            adm.close()
        tab.close()
        return got

    @staticmethod
    def reads(where):
        text = " ".join(where.locator("body").inner_text(timeout=15000).split())
        if len(text) < 3:
            return "blank screen at " + where.url
        bad = NOT_IN.search(text)
        return "%s: %s" % (where.url, text[:140]) if bad else ""

    def one(self, way, app):
        ctx = self.context(way)
        row = {"app": app["id"], "way": way, "ok": False, "why": [], "ms": 0}
        try:
            t = time.time()
            page, back = self.enter(ctx, way, app)
            visit = Visit(page)
            if way in ("typed", "noslash", "phone"):     # watched from its first byte
                visit.page.reload()
            page.wait_for_load_state("load")
            row["ms"] = int((time.time() - t) * 1000)
            page.wait_for_timeout(1500)
            row["why"] += [x for x in [self.outside(ctx, page, app, way)] if x]
            over = page.evaluate("document.documentElement.scrollWidth - innerWidth")
            if over > 1:
                row["why"].append("%d px wider than the screen" % over)
            if self.shots:
                page.screenshot(path=str(self.shots / ("%s_%s.png" % (app["id"], way))))
            home = page.locator(".topbar-home").first
            href = home.get_attribute("href") if home.count() else None
            if href != back:
                row["why"].append("way back goes to %s, not %s" % (href, back))
            else:
                home.click()
                page.wait_for_timeout(700)
                at = re.sub(r"^https?://[^/]+", "", page.url).split("#")[0]
                if at != back:
                    row["why"].append("pressing the way back arrived at " + at)
            # A part that needs a login says 401 to a stranger: that is the right answer (AI work
            # shows the sign-in, Voice does not warm up its model). Signed in it is a fault.
            asks = way != "admin"
            row["why"] += [f for f in visit.faults() if not (asks and "401" in f)]
        except Exception as e:                               # noqa: BLE001
            row["why"].append(str(e).splitlines()[0][:200])
        finally:
            ctx.close()
        row["ok"] = not row["why"]
        self.rows.append(row)
        print("%-4s %-16s %-10s %5d ms  %s" % ("ok" if row["ok"] else "BAD", row["app"], way,
                                               row["ms"], " | ".join(row["why"])), flush=True)

    def run(self):
        ctx = self.b.new_context()
        known = self.api(ctx, "/api/extensions")["apps"]
        needs = {a["id"]: a.get("needs") for a in known}
        apps = [dict(a, needs=needs.get(a["id"])) for a in self.api(ctx, "/api/apps")["apps"]]
        guests = {a["id"] for a in self.api(ctx, "/api/apps?view=guest")["apps"]}
        if self.a.apps:
            apps = [a for a in apps if a["id"] in self.a.apps.split(",")]
        for way in self.a.ways.split(","):
            if way.startswith("phone") and not self.a.lan:
                continue
            if way in ("admin", "show") and not self.a.admin:
                continue
            if way == "show":
                self.login(ctx)
                self.api(ctx, "/api/extensions/show", {"on": True})
            try:
                for app in apps:
                    if way in ("guest", "show", "phoneguest") and app["id"] not in guests:
                        continue
                    if app.get("tech") and way == "phone":
                        continue
                    self.one(way, app)
            finally:
                if way == "show":
                    self.api(ctx, "/api/extensions/show", {"on": False})
        ctx.close()
        return self.rows


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--base", default="http://127.0.0.1:8642")
    ap.add_argument("--lan", default="", help="the same hub by its network address: the phone's way in")
    ap.add_argument("--admin", default="", help="user:password of the hub under test")
    ap.add_argument("--apps", default="")
    ap.add_argument("--ways", default=",".join(WAYS))
    ap.add_argument("--start", type=int, default=120, help="seconds a friend app may take to start")
    ap.add_argument("--out", default="")
    ap.add_argument("--shots", default="")
    ap.add_argument("--channel", default="msedge")
    args = ap.parse_args(argv)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch(channel=args.channel, headless=True, args=[
            "--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream",
            # Windows "automatically detect settings": a browser just started holds every page
            # for about 11 s while it looks for a proxy (laptop, 2026-12-04). Not ours to time.
            "--no-proxy-server"])
        rows = EntryCheck(b, args).run()
        b.close()
    if args.out:
        Path(args.out).write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    bad = [r for r in rows if not r["ok"]]
    print("%d of %d ways in work" % (len(rows) - len(bad), len(rows)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
