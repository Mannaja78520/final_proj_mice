"""TV poll() reports who did not answer, and the motion buttons follow it."""
import json
from urllib.parse import parse_qs, urlsplit

import browser
import fake_serial
import qc as F

AREA = "hub"
TITLE = "TV poll reports ok, robot and hub failures and enables or disables motion on each"
SLOW = True

DRIVER = r"""
<iframe id="app" src="/app/tv/" style="width:1280px;height:850px"></iframe>
<script>
function mark(k, v) { return qcMark('TV~' + k + '=' + v); }
async function snapshot(step, result) {
  const d = window.__d, w = window.__w;
  const bs = d.querySelectorAll('[data-motion], .seq-pill');
  const dis = [...bs].filter(b => b.disabled).length;
  await mark(step + '_result', result);
  await mark(step + '_motion', dis + '/' + bs.length);
  await mark(step + '_enabled', dis === 0 && bs.length > 0);
  await mark(step + '_badge', d.getElementById('statBadge').textContent.trim());
  await mark(step + '_active', w.app.activeDev || '');
}
window.addEventListener('load', async () => {
  try {
    const f = document.getElementById('app'), w = f.contentWindow, d = f.contentDocument;
    window.__d = d; window.__w = w;
    if (!await qcWaitFor(() => w.app && d.getElementById('targetDev'), 12000)) throw Error('TV did not load');
    clearInterval(w.app.pollTimer);
    await qcWaitFor(() => !w.app.pollBusy, 5000);
    if (!await qcWaitFor(() => d.querySelectorAll('.seq-pill').length > 0, 5000)) throw Error('sequence pills did not appear');
    w.app.authed = true;  // pollCaption() then also asks /api/speak on every poll
    const steps = [['one', 'ok'], ['robot', 'robot500'], ['play', 'play500'],
                   ['modules', 'modules500'], ['again', 'ok']];
    for (const [step, kase] of steps) {
      await fetch('/api/qc/tv-poll?case=' + kase);
      // Stand-ins stay on this case until the next one, so the page's own
      // background asks (timer cleared above, but still) and the explicit
      // poll below all see the same answer for the whole step.
      const result = await w.app.poll();
      await qcWaitFor(() => !w.app.pollBusy, 5000);
      await snapshot(step, result);
    }
  } catch (e) { await mark('error', e.message); }
  await qcMark('done');
});
</script>
"""

NONG = {"modules": [{"type": "nong", "name": "QC Nong", "dev": "usb:COM99", "best": "usb:COM99"}]}


def run(t):
    if not browser.available():
        t.give_up("headless Edge not found")
    fake_serial.reset()
    base, main = F.start_hub()
    state = {"case": "ok"}
    route = main.Handler.route

    def routed(self, method):
        path = urlsplit(self.path)
        if path.path == "/api/qc/tv-poll":
            state["case"] = parse_qs(path.query)["case"][0]
            return self.send_json({"ok": True})
        if path.path == "/api/list":
            return self.send_json({"files": ["a.yaml", "b.yaml"]})
        if path.path == "/api/modules":
            # Stand-in answers for as long as the step lasts: every call in
            # the step returns the same failure/success, not just the first.
            if state["case"] == "modules500":
                return self.send_json({"error": "modules unavailable"}, code=500)
            return self.send_json(NONG)
        if path.path == "/api/dev/status":
            if state["case"] == "robot500":
                return self.send_json({"error": "robot did not answer"}, code=500)
            return self.send_json({"type": "nong", "module": {"joints": [90] * 10}})
        if path.path == "/api/play":
            if state["case"] == "play500":
                return self.send_json({"error": "play unavailable"}, code=500)
            return self.send_json({"running": False, "name": "", "at_ms": 0, "total_ms": 0, "error": "", "entering": False})
        if path.path == "/api/speak":
            return self.send_json({"now": None, "queue": [], "recent": []})
        return route(self, method)

    main.Handler.route = routed
    try:
        browser.raw_page(DRIVER, base, seconds=45)
    finally:
        browser.kill()
        main.Handler.route = route
    got = dict(m[3:].split("=", 1) for m in fake_serial.qc_marks if m.startswith("TV~") and "=" in m)
    t.ok("error" not in got and bool(got), "the actual TV page runs", got)
    for step, want in (("one", "ok"), ("robot", "robot"), ("play", "hub"), ("modules", "hub"), ("again", "ok")):
        t.ok(got.get(step + "_result") == want, "TV poll %s returns %s" % (step, want), got)
        want_active = {"one": "usb:COM99", "robot": "usb:COM99", "play": "usb:COM99",
                       "modules": "", "again": "usb:COM99"}[step]
        t.ok(got.get(step + "_active") == want_active, "TV %s activeDev is %r" % (step, want_active), got)
    # Motion buttons: every [data-motion] / .seq-pill button follows the result.
    def all_same(step, want_disabled):
        m = got.get(step + "_motion", "")
        if not m or "/" not in m:
            return False
        dis, total = m.split("/")
        return int(dis) == int(total) if want_disabled else int(dis) == 0
    t.ok(all_same("one", False) and got.get("one_enabled") == "true", "all answers: motion buttons enabled", got)
    t.ok(all_same("robot", True) and got.get("robot_enabled") == "false", "/api/dev/status 500: every motion button disabled", got)
    t.ok(got.get("robot_badge") == "Robot did not answer", "/api/dev/status 500: #statBadge shows a failure", got)
    t.ok(all_same("play", False) and got.get("play_enabled") == "true", "/api/play 500: motion buttons still enabled", got)
    t.ok("🟢" in (got.get("play_badge") or ""), "/api/play 500: #statBadge still shows the Nong", got)
    t.ok(all_same("modules", True) and got.get("modules_enabled") == "false", "/api/modules 500: motion buttons disabled", got)
    t.ok(got.get("modules_badge") == "Module list unavailable", "/api/modules 500: #statBadge shows a failure", got)
    t.ok(all_same("again", False) and got.get("again_enabled") == "true", "all answers again: motion buttons enabled again", got)
    t.ok("🟢" in (got.get("again_badge") or ""), "all answers again: #statBadge shows the Nong again", got)
