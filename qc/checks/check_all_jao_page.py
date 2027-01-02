"""All-Jao Games page: start failure shows an error and hides the frame, a running partner shows ready and unhides it, and a blocked popup errors without throwing."""
from urllib.parse import parse_qs, urlsplit

import browser
import fake_serial
import qc as F

AREA = "hub"
TITLE = "All-Jao Games page shows an error when the start fails, ready when running, and a popup error without throwing"
SLOW = True

DRIVER = r"""
<iframe id="app" src="/app/all-jao/" style="width:1280px;height:850px"></iframe>
<script>
function mark(k, v) { return qcMark('AJ~' + k + '=' + v); }
function statOf(d) { return d.getElementById('stat'); }
async function snapshot(step, d) {
  const container = d.getElementById('gameFrameContainer');
  const frame = d.getElementById('gameFrame');
  await mark(step + '_stat', statOf(d).textContent.trim());
  await mark(step + '_class', statOf(d).className);
  await mark(step + '_hidden', String(container ? container.hidden : 'missing'));
  await mark(step + '_frame', frame ? frame.src : '');
  await mark(step + '_frameEnd', String(frame && frame.src.endsWith('/play/all-jao/')));
}
window.addEventListener('load', async () => {
  try {
    const f = document.getElementById('app'), w = f.contentWindow, d = f.contentDocument;
    if (!await qcWaitFor(() => w.allJaoApp && d.getElementById('stat'), 12000))
      throw Error('All-Jao Games page did not load');
    // (1) partner is not running and /api/all-jao/start fails: the page's own
    // init() has already tried to start it. Wait for the error state, never
    // for a fixed time.
    if (!await qcWaitFor(() => statOf(d).className.includes('state-err'), 20000))
      throw Error('start failure did not show an error');
    await snapshot('step1', d);
    // (2) partner now answers and /play/all-jao/ returns 200: look() again.
    // The stand-in keeps answering the same for the whole step, so the page's
    // own repeated asks see the same running answer.
    await fetch('/api/qc/all-jao?case=running');
    await w.allJaoApp.look();
    if (!await qcWaitFor(() => {
      const c = d.getElementById('gameFrameContainer'), fr = d.getElementById('gameFrame');
      return c && c.hidden === false && fr && fr.src.endsWith('/play/all-jao/');
    }, 15000)) throw Error('running partner did not unhide the frame');
    await snapshot('step2', d);
    // (3) window.open returns null (popup blocked): openGames() must show the
    // Thai popup error and not throw.
    w.open = () => null;
    let threw = false;
    try { await w.openGames(); } catch (e) { threw = true; }
    await mark('step3_threw', String(threw));
    if (!await qcWaitFor(() => statOf(d).textContent.includes('เปิดแท็บไม่ได้'), 5000))
      throw Error('blocked popup did not show the Thai popup error');
    await snapshot('step3', d);
  } catch (e) { await mark('error', e.message); }
  await qcMark('done');
});
</script>
"""

PARTNER = {"name": "All-Jao Games", "open": "http://127.0.0.1:9/play/all-jao/",
           "folder": "All-Jao-Games"}


def run(t):
    if not browser.available():
        t.give_up("headless Edge not found")
    fake_serial.reset()
    base, main = F.start_hub()
    state = {"case": "not_running"}
    route = main.Handler.route

    def routed(self, method):
        path = urlsplit(self.path)
        if path.path == "/api/qc/all-jao":
            state["case"] = parse_qs(path.query)["case"][0]
            return self.send_json({"ok": True})
        if path.path == "/api/partners":
            return self.send_json({"ok": True, "partners": {"all-jao": PARTNER}})
        if path.path == "/api/partners/health":
            # Stand-in answers for as long as the step lasts: every call in
            # the step returns the same up/down answer, not just the first.
            return self.send_json({"up": state["case"] == "running", "checked": ""})
        if path.path == "/api/all-jao/start":
            if state["case"] == "not_running":
                return self.send_json({"error": "All-Jao Games could not be started."}, code=500)
            return self.send_json({"ok": True, "ready": True, "open": "/play/all-jao/"})
        if path.path == "/play/all-jao/":
            return self.send_json({}, code=200)
        return route(self, method)

    main.Handler.route = routed
    try:
        browser.raw_page(DRIVER, base, seconds=45)
    finally:
        browser.kill()
        main.Handler.route = route
    got = dict(m[3:].split("=", 1) for m in fake_serial.qc_marks if m.startswith("AJ~") and "=" in m)
    t.ok("error" not in got and bool(got), "the actual All-Jao Games page runs", got)
    t.ok("state-err" in (got.get("step1_class") or ""), "/api/all-jao/start 500: #stat shows an error", got)
    t.ok(bool(got.get("step1_stat")) and got.get("step1_stat") != "checking…",
         "/api/all-jao/start 500: #stat is not still checking", got)
    t.ok(got.get("step1_hidden") == "true", "/api/all-jao/start 500: #gameFrameContainer stays hidden", got)
    t.ok(got.get("step2_hidden") == "false", "partner running: #gameFrameContainer is unhidden", got)
    t.ok("ready" in (got.get("step2_stat") or "").lower() and "All-Jao Games is ready" in (got.get("step2_stat") or ""),
         "partner running: #stat says ready", got)
    t.ok(got.get("step2_frameEnd") == "true" and (got.get("step2_frame") or "").endswith("/play/all-jao/"),
         "partner running: #gameFrame.src ends with /play/all-jao/", got)
    t.ok(got.get("step3_threw") == "false", "window.open null: openGames() does not throw", got)
    t.ok("เปิดแท็บไม่ได้" in (got.get("step3_stat") or ""), "window.open null: #stat shows the Thai popup error", got)
    t.ok("state-err" in (got.get("step3_class") or ""), "window.open null: #stat shows an error state", got)
