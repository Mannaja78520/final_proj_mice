"""Opening an app from Main: the page waits with MICE.Wait, never a white tab (user 2026-12-28).

A real browser loads the hub's own Photobooth APOE and All-Jao pages with the
real shared/web/MICE-ui.js. The hub's answers (start, health, the booth's door,
the play page) and the browser's pop-up rule are replaced inside the page, so
every case is quick and starts nothing. The partner list is a throwaway one
whose apps have no start lines, so a request that slips through starts nothing.

  * open: no tab until the app answers, then one tab straight at its address;
    a second press is the same wait;
  * a tab the browser blocked: Open now opens one tab that says "Opening ..."
    in the page's colours (never white), a second press makes no second tab,
    and the page head says "running" afterwards, not "blocked";
  * a strict pop-up setting: Open now says how to allow pop-ups and stays;
  * a failed start: Try again and the way back to the hub;
  * slow: Try again and the way back while still waiting; Try again starts a
    new attempt (a new `try` id) and the old attempt's late answer opens nothing;
  * All-Jao: the whole open (health and play checks too) gets the slow state,
    its start carries a `try` id, and the head says running after the tab opens.
"""
import json
import os
import tempfile
from pathlib import Path

import browser
import fake_serial
import qc as F

AREA = "design"
TITLE = "opening an app: the page waits, no white tab, Try again and the way back"
SLOW = True

DRIVER = r"""
<style>html,body{margin:0}iframe{width:1000px;height:700px;border:0;display:block}</style>
<script>
try { localStorage.setItem("MICE.lang", "en"); localStorage.setItem("MICE.lang.at", "9999999999999"); } catch (e) {}
function say(k, v){ return qcMark("WO " + k + "=" + String(v).replace(/[\s|]+/g, "~")); }
function sleep(ms){ return new Promise(function(r){ setTimeout(r, ms); }); }
function answer(body){ return {ok: true, status: 200, json: async function(){ return body; },
                                text: async function(){ return JSON.stringify(body); }}; }
// The hub and the pop-up rule, inside one page window.
function stub(w){
  var s = {ready: false, fail: false, hold: false, held: [], starts: [], enters: [], opened: [],
           enterDelay: 0, rule: "allow", tabs: [], proxyTimeout: false};
  var real = w.fetch.bind(w);
  w.fetch = function(u, init){
    u = String(u);
    if (/\/api\/(partners|all-jao)\/start/.test(u)) {
      s.starts.push(u);
      var body = function(){ return s.fail ? {ok: false, error: "the part 1 part of the app stopped on its own (exit 0) - see the log"}
                                           : {ok: true, ready: s.ready, open: "/qc-app/open", log: [],
                                              up: ["api"], starting: s.ready ? [] : ["screen"]}; };
      if (s.hold) return new Promise(function(r){ s.held.push(function(){ r(answer(body())); }); });
      return Promise.resolve(answer(body()));
    }
    if (u.indexOf("/api/partners/health") >= 0) return Promise.resolve(answer({ok: true, up: s.ready}));
    if (u.indexOf("/api/partners/enter") >= 0) {
      s.enters.push(u);
      var to = (u.match(/[?&]to=([^&]+)/) || [0, "open"])[1];
      return new Promise(function(r){ setTimeout(function(){ r(answer({ok: true, open: "/qc-app/" + to})); }, s.enterDelay); });
    }
    if (u.indexOf("/play/all-jao") === 0) {
      if (s.proxyTimeout) return new Promise(function(_r, reject){
        init.signal.addEventListener("abort", function(){ reject(new w.DOMException("Timed out", "AbortError")); });
      });
      return Promise.resolve({ok: s.ready, status: s.ready ? 200 : 502, json: async function(){ return {}; }, text: async function(){ return ""; }});
    }
    return real(u, init);
  };
  // allow: every tab opens. late: only a tab opened inside a click (the blank one
  // Open now opens) - the browser's rule once the click is seconds old. strict: none.
  w.open = function(u){
    u = String(u); s.opened.push(u);
    if (s.rule === "strict" || (s.rule === "late" && u !== "about:blank")) return null;
    var tab = {closed: false, focused: 0, location: {href: u},
               document: w.document.implementation.createHTMLDocument(""),
               focus: function(){ this.focused++; }, close: function(){ this.closed = true; }};
    s.tabs.push(tab);
    return tab;
  };
  return s;
}
function box(w){
  var b = w.document.querySelector(".mice-wait");
  if (!b) return {state: "none", says: "", ways: ""};
  return {state: b.hidden ? "hidden" : b.dataset.state, says: b.querySelector(".mice-wait-says").textContent,
          ways: [].map.call(b.querySelectorAll(".mice-wait-do button, .mice-wait-do a"), function(e){ return e.textContent; }).join("+")};
}
function press(w, text){
  var b = [].find.call(w.document.querySelectorAll(".mice-wait-do button"), function(e){ return e.textContent.indexOf(text) === 0; });
  if (!b) throw new Error("no " + text + " button");
  b.click();
}
var n = 0;
async function fresh(src, app){
  var f = document.createElement("iframe");
  f.src = src + "?qc=" + (++n);
  document.body.appendChild(f);
  var ok = await qcWaitFor(function(){
    var w = f.contentWindow, a = w && w[app], st = w && w.document.getElementById("stat");
    return a && a.partner && a.partner.links && st && !/checking|Opening|Starting/.test(st.textContent);
  }, 20000);
  if (!ok) throw new Error("page did not load: " + src);
  var w = f.contentWindow;
  return {w: w, p: w[app].partner, s: stub(w), stat: function(){ return w.document.getElementById("stat").textContent; }};
}
var APOE = ["/app/photobooth-apoe/", "boothApp"], JAO = ["/app/all-jao/", "allJaoApp"];

async function cases(){
  // 1. No tab until the app answers; a second press is the same wait.
  var c = await fresh(APOE[0], APOE[1]), btn = c.w.document.getElementById("boothBtn");
  btn.click(); await sleep(150);
  await say("open_early", c.s.opened.length + "!" + box(c.w).state);
  var progress = c.w.document.querySelector(".mice-wait progress");
  var count = c.w.document.querySelector(".mice-wait-count");
  await say("open_progress", !progress.hidden && progress.value === 0.5 &&
    progress.getAttribute("aria-label").endsWith("1/2") && count.textContent.includes("1/2"));
  btn.click(); await sleep(150);
  await say("open_again", box(c.w).state + "!" + c.w.document.querySelectorAll(".mice-wait").length);
  c.s.ready = true;
  await qcWaitFor(function(){ return c.s.opened.length > 0; }, 8000);
  await sleep(200);
  await say("open_tabs", c.s.opened.join(",") + "!" + box(c.w).state);
  await say("open_stat", c.stat());

  // 2. The browser blocked the late tab: Open now opens one tab that says what is coming.
  c = await fresh(APOE[0], APOE[1]);
  c.s.ready = true; c.s.rule = "late"; c.s.enterDelay = 600;
  c.w.document.getElementById("boothBtn").click();
  await qcWaitFor(function(){ return box(c.w).state === "ready"; }, 8000);
  await say("late_offer", box(c.w).ways);
  press(c.w, "Open now"); press(c.w, "Open now");
  var blank = c.s.opened.filter(function(u){ return u === "about:blank"; }).length, tab = c.s.tabs[0];
  await say("late_blank", blank + "!" + (tab ? tab.document.body.textContent : "none"));
  await say("late_colour", tab && tab.document.body.style.background ? "set" : "none");
  await qcWaitFor(function(){ return tab && tab.location.href !== "about:blank"; }, 8000);
  await sleep(200);
  await say("late_went", (tab ? tab.location.href : "none") + "!" + box(c.w).state);
  await say("late_stat", c.stat());

  // 3. A strict pop-up setting: Open now says how to allow it and stays.
  c = await fresh(APOE[0], APOE[1]);
  c.s.ready = true; c.s.rule = "strict";
  c.w.document.getElementById("boothBtn").click();
  await qcWaitFor(function(){ return box(c.w).state === "ready"; }, 8000);
  press(c.w, "Open now"); await sleep(100);
  await say("strict", box(c.w).says + "!" + box(c.w).ways + "!" + c.w.document.activeElement.textContent);
  c.s.rule = "allow";                      // the person allowed pop-ups and presses again
  press(c.w, "Open now");
  await qcWaitFor(function(){ return box(c.w).state === "hidden"; }, 8000);
  await say("allowed_stat", c.stat());

  // 4. A failed start: Try again and the way back.
  c = await fresh(APOE[0], APOE[1]);
  c.s.fail = true;
  c.w.document.getElementById("boothBtn").click();
  await qcWaitFor(function(){ return box(c.w).state === "error"; }, 8000);
  await say("fail", box(c.w).state + "!" + box(c.w).ways + "!" + c.s.opened.length);

  // 5. Slow: the way out while waiting; Try again is a new attempt; the old answer opens nothing.
  c = await fresh(APOE[0], APOE[1]);
  c.p.opts.slowAfter = 300; c.s.hold = true;
  c.w.document.getElementById("boothBtn").click();
  await qcWaitFor(function(){ return box(c.w).state === "slow"; }, 5000);
  await say("slow", box(c.w).state + "!" + box(c.w).ways);
  var first = c.s.starts.slice(-1)[0] || "";
  c.s.hold = false; c.s.ready = true;
  press(c.w, "Try again");
  await qcWaitFor(function(){ return c.s.opened.length > 0; }, 8000);
  var second = c.s.starts.slice(-1)[0] || "";
  var tries = [first, second].map(function(u){ return (u.match(/[?&]try=([^&]+)/) || [0, ""])[1]; });
  await say("retry_try", (tries[0] && tries[1] && tries[0] !== tries[1]) ? "new" : tries.join("/"));
  c.s.ready = false;
  c.s.held.splice(0).forEach(function(go){ go(); });
  await sleep(2500);
  await say("retry_tabs", c.s.opened.length + "!" + box(c.w).state + "!" + c.s.starts.length);

  for (var leave of ["back", "header_back", "pagehide"]) {
    c = await fresh(APOE[0], APOE[1]);
    c.p.opts.slowAfter = 50; c.s.hold = true;
    c.w.document.getElementById("boothBtn").click();
    await qcWaitFor(function(){ return box(c.w).state === "slow"; }, 2000);
    if (leave !== "pagehide") {
      var link = c.w.document.querySelector(leave === "back" ? ".mice-wait-do a" : ".topbar-home");
      // Hold navigation so the start reply reaches the page after the click.
      link.addEventListener("click", function(e){ e.preventDefault(); });
      link.click();
    } else c.w.dispatchEvent(new c.w.Event("pagehide"));
    c.s.ready = true;
    c.s.held.splice(0).forEach(function(go){ go(); });
    await sleep(150);
    await say(leave, c.s.starts.length + "!" + c.s.enters.length + "!" + c.s.opened.length);
  }

  // 6. All-Jao: the whole open gets the slow state, the start a try id, the head says running.
  c = await fresh(JAO[0], JAO[1]);
  await say("jao_slow_budget", c.p.opts.slowAfter < c.p.opts.startWait);
  c.p.opts.slowAfter = 300; c.s.hold = true;
  c.w.document.getElementById("openBtn").click();
  await qcWaitFor(function(){ return box(c.w).state === "slow"; }, 5000);
  await say("jao_slow", box(c.w).state + "!" + box(c.w).ways);
  await say("jao_try", /[?&]try=/.test(c.s.starts.slice(-1)[0] || "") ? "yes" : (c.s.starts.slice(-1)[0] || "none"));
  c.s.hold = false; c.s.ready = true;
  press(c.w, "Try again");
  await qcWaitFor(function(){ return c.s.opened.length > 0; }, 8000);
  c.s.held.splice(0).forEach(function(go){ go(); });
  await sleep(1500);
  await say("jao_tabs", c.s.opened.join(",") + "!" + box(c.w).state);
  await say("jao_stat", c.stat());

  c = await fresh(JAO[0], JAO[1]);
  c.s.ready = true; c.s.proxyTimeout = true;
  var later = c.w.setTimeout.bind(c.w);
  c.w.setTimeout = function(fn, ms){ return later(fn, ms === 5000 ? 150 : ms); };
  c.w.document.getElementById("openBtn").click();
  await sleep(500);
  await say("jao_proxy_timeout", box(c.w).state + "!" + c.s.opened.length);

  c = await fresh(JAO[0], JAO[1]);
  c.w.MICE.Visitor.on = function(){ return true; };
  c.w.document.documentElement.dataset.theme = "indigo";
  c.w.document.documentElement.dataset.guestTheme = "night";
  c.w.document.body.classList.add("visitor");
  c.p.opts.slowAfter = 50; c.s.hold = true;
  c.w.allJaoApp.look();
  await qcWaitFor(function(){ return box(c.w).state === "slow"; }, 2000);
  await say("visitor_slow", box(c.w).state + "!" + box(c.w).ways);
  if (box(c.w).state === "slow") {
    var retry = c.w.document.querySelector(".mice-wait-do button");
    var slowText = c.w.document.querySelector(".mice-wait-says");
    await say("visitor_palette", c.w.getComputedStyle(retry).backgroundColor + "!" + c.w.getComputedStyle(slowText).color);
    c.s.hold = false; c.s.ready = true;
    press(c.w, "Try again");
    await sleep(150);
    var status = c.stat();
    c.s.ready = false;
    c.s.held.splice(0).forEach(function(go){ go(); });
    await sleep(150);
    await say("visitor_retry", c.s.starts.length + "!" + (c.stat() === status) + "!" + box(c.w).state);
  }
}
window.addEventListener("load", async function(){
  try { await cases(); qcMark("done"); } catch (e) { qcFail(e); }
});
</script>
"""


def run(t):
    if not browser.available():
        t.give_up("headless Edge not found - install Edge or run --quick")
    tmp = Path(tempfile.mkdtemp(prefix="mice_waitopen_"))
    cfg = tmp / "partners.json"
    # No start lines: a start that is not replaced in the page starts nothing.
    cfg.write_text(json.dumps({
        "photobooth-apoe": {"name": "Photobooth APOE", "open": "http://127.0.0.1:9/", "admin": "http://127.0.0.1:9/admin",
                            "pair": True, "folder": str(tmp)},
        "all-jao": {"name": "All-Jao Games", "open": "http://127.0.0.1:9/", "folder": str(tmp)}}), encoding="utf-8")
    old = os.environ.get("MICE_PARTNERS")
    os.environ["MICE_PARTNERS"] = str(cfg)
    try:
        base, _main = F.start_hub()
        fake_serial.reset()
        browser.raw_page(DRIVER, base, seconds=150)
    finally:
        if old is None:
            os.environ.pop("MICE_PARTNERS", None)
        else:
            os.environ["MICE_PARTNERS"] = old
    got = {}
    for m in fake_serial.qc_marks:
        if m.startswith("WO "):
            k, _, v = m[3:].partition("=")
            got[k] = v.replace("~", " ")
    err = [m for m in fake_serial.qc_marks if m.startswith("ERROR")]
    t.ok(not err and "done" in fake_serial.qc_marks, "the browser ran every case", err or got)
    t.eq(got.get("open_early"), "0!loading", "a press opens no tab before the app answers; the page waits")
    t.eq(got.get("open_progress"), "true", "the wait exposes measured and labeled part progress")
    t.eq(got.get("open_again"), "loading!1", "a second press is the same wait")
    t.eq(got.get("open_tabs"), "/qc-app/open!hidden", "then one tab, straight at the app's address, never about:blank")
    t.ok((got.get("open_stat") or "").startswith("Photobooth APOE is running"), "and the head says it is running", got)
    t.ok((got.get("late_offer") or "").startswith("Open now"), "a blocked tab gets one Open now", got)
    t.eq(got.get("late_blank"), "1!Opening Photobooth APOE…",
         "Open now pressed twice opens one tab, and that tab says what is coming")
    t.eq(got.get("late_colour"), "set", "in the page's colours, not a white page")
    t.eq(got.get("late_went"), "/qc-app/open!hidden", "the tab then goes to the booth and the wait closes")
    t.ok((got.get("late_stat") or "").startswith("Photobooth APOE is running"),
         "the head says running after Open now, not blocked", got)
    strict = (got.get("strict") or "").split("!")
    t.ok(len(strict) == 3 and "Allow pop-ups" in strict[0] and strict[1].startswith("Open now")
         and "Hub" in strict[1] and strict[2].startswith("Open now"),
         "a strict pop-up setting: the wait says how to allow it, Open now and the way back stay", got)
    t.ok((got.get("allowed_stat") or "").startswith("Photobooth APOE is running"),
         "after pop-ups are allowed, Open now opens it and the head says running, not blocked", got)
    t.ok((got.get("fail") or "").startswith("error!Try again") and "Hub" in got.get("fail", "")
         and got.get("fail", "").endswith("!0"), "a failed start: Try again and the way back, no tab", got)
    t.ok((got.get("slow") or "").startswith("slow!Try again") and "Hub" in got.get("slow", ""),
         "slow: Try again and the way back while still waiting", got)
    t.eq(got.get("retry_try"), "new", "Try again is a new attempt with its own try id")
    t.eq(got.get("retry_tabs"), "1!hidden!2", "the old attempt's late answer opens nothing and sends no fresh POST")
    for leave in ("back", "header_back", "pagehide"):
        t.eq(got.get(leave), "1!0!0", leave + " cancels before a late reply can enter or open the booth")
    t.eq(got.get("jao_slow_budget"), "true", "All-Jao recovery is available before the launch deadline")
    t.ok((got.get("jao_slow") or "").startswith("slow!Try again") and "Hub" in got.get("jao_slow", ""),
         "All-Jao: the whole open gets Try again and the way back", got)
    t.eq(got.get("jao_try"), "yes", "All-Jao's start carries a try id, so Stop can end it")
    t.eq(got.get("jao_tabs"), "/play/all-jao/!hidden", "All-Jao opens one tab after Try again, the old answer nothing")
    t.ok((got.get("jao_stat") or "").startswith("All-Jao Games is running"),
         "All-Jao's head says running after the tab opens", got)
    t.eq(got.get("jao_proxy_timeout"), "error!0", "a proxy timeout offers recovery without opening the direct game URL")
    t.ok((got.get("visitor_slow") or "").startswith("slow!Try again") and "activities" in got.get("visitor_slow", ""),
         "All-Jao visitors get Try again and Back while waiting", got)
    t.eq(got.get("visitor_palette"), "rgb(25, 31, 52)!rgb(237, 245, 252)",
         "a Night visitor uses readable retry and status colors even when the staff theme is light")
    t.eq(got.get("visitor_retry"), "2!true!hidden", "visitor retry supersedes the old start and leaves the game's status intact")
