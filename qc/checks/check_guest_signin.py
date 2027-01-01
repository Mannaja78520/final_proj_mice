"""A Hub card opened while Guest mode is on leads through the sign-in to the page asked for.

2026-12-31: every app button jumped to the Guest page without a word. The server half is in
check_extensions; this is the page half: the notice, the shipped-password box, then the page.
"""
import json
import threading
import time

import browser
import fake_serial
import qc as F

AREA = "web"
TITLE = "Guest mode: the sign-in says why, then opens the page that was asked for"
SLOW = False

DRIVER = """
function sleep(ms){ return new Promise(function(r){ setTimeout(r, ms); }); }
function open_(f, url, test){ var old = f.contentDocument; f.src = url; return qcWaitFor(function(){ try { return f.contentDocument !== old && test(f.contentDocument, f.contentWindow); } catch (e) { return false; } }, 60000); }
async function run(){
  var f = document.createElement("iframe");
  f.style.cssText = "width:390px;height:700px";
  document.body.appendChild(f);
  // a visitor cannot load this wrapper once Guest mode is on, so it goes on now
  await qcMark("UP");
  for (var i = 0; i < 100; i++){
    var who = await (await fetch("/api/whoami")).json();
    if (who.showMode) break;
    await sleep(200);
  }
  // the test browser arrives signed in: this is a visitor. Marks need a sign-in,
  // so what the visitor saw is kept and told after the form has signed in again.
  await fetch("/api/logout", {method: "POST"});
  var seen = [];
  var shown = function(d){ var n = d.getElementById("loginNext"); return n && !n.hidden && d.getElementById("loginNextPage").textContent; };
  await open_(f, "/admin?next=//[", function(d){ return d.readyState === "complete" && d.getElementById("guestModeBtn") && !d.getElementById("guestModeBtn").disabled; });
  seen.push("BAD~" + (f.contentDocument.getElementById("loginNext").hidden ? 1 : 0));
  await open_(f, "/admin?next=/nowhere", shown);
  seen.push("PATH~" + f.contentDocument.getElementById("loginNextPage").textContent);
  await open_(f, "/admin?next=/studio", shown);
  seen.push("SHORT~" + f.contentDocument.getElementById("loginNextPage").textContent);
  await open_(f, "/admin?next=/studio/", shown);
  var d = f.contentDocument;
  seen.push("NOTE~" + d.getElementById("loginNextPage").textContent + "~" + (d.getElementById("guestMode").className.indexOf("on") >= 0 ? 1 : 0));
  d.getElementById("loginUser").value = "admin";
  d.getElementById("loginPass").value = "admin123";
  d.getElementById("loginBtn").click();
  await qcWaitFor(function(){ return d.querySelector("[data-mice-password]"); }, 20000);
  await sleep(1200);
  for (var k = 0; k < seen.length; k++) await qcMark(seen[k]);
  qcMark("BOX~" + (d.querySelector("[data-mice-password]") ? 1 : 0) + "~" + f.contentWindow.location.pathname);
  Array.prototype.filter.call(d.querySelectorAll("[data-mice-password] button"), function(b){ return b.textContent === "Remind me later"; })[0].click();
  await qcWaitFor(function(){ try { return f.contentWindow.location.pathname === "/studio/"; } catch (e) { return false; } }, 20000);
  qcMark("LAND~" + f.contentWindow.location.pathname);
  qcMark("done");
}
window.addEventListener("load", function(){ run().catch(qcFail); });
"""


def run(t):
    if not browser.available():
        t.give_up("headless browser not found")
    fake_serial.reset()
    base, _main = F.start_hub()
    over = threading.Event()

    def guest_on():
        while not over.is_set():
            if "UP" in list(fake_serial.qc_marks):
                F.post(base + "/api/extensions/show", json.dumps({"on": True}).encode())
                return
            time.sleep(0.2)

    switch = threading.Thread(target=guest_on, daemon=True)
    switch.start()
    try:
        browser.raw_page("<h1>wrapper</h1><script>" + DRIVER + "</script>", base, seconds=150)
    finally:
        over.set()
        switch.join(5)
        F.post(base + "/api/extensions/show", json.dumps({"on": False}).encode())
    got = {m.split("~")[0]: m for m in fake_serial.qc_marks}
    t.eq(got.get("BAD"), "BAD~1", "a broken page address in the link is ignored")
    t.eq(got.get("NOTE"), "NOTE~Nong Studio~1", "the sign-in names the app and shows Guest mode on")
    t.eq(got.get("SHORT"), "SHORT~Nong Studio", "a page asked for without the last slash is still named")
    t.eq(got.get("PATH"), "PATH~/nowhere", "a page no app owns keeps its path")
    t.eq(got.get("BOX"), "BOX~1~/admin", "the shipped password asks for a new one before leaving")
    t.eq(got.get("LAND"), "LAND~/studio/", "closing that box opens the page that was asked for")
