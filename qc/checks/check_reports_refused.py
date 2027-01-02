"""Problem reports: a refusal is not an empty list, and a hostile report is text only.

The home page's loadComplaints() reads GET /api/reports without looking at the
answer. When the hub refuses (HTTP 500 or 401 with {"ok": false, "error": ...}),
the page still says 'No reports yet.', which is not true. This check drives the
real home page with a stand-in for window.fetch for /api/reports only, and
meets the three states a user would meet: refused, empty, and one report whose
text holds markup and a long unbroken word.
"""
import browser
import fake_serial
import qc as F

AREA = "web"
TITLE = "Problem reports: a refusal says it could not load, hostile text stays text"
SLOW = False

DRIVER = """
function ready(f){ return qcWaitFor(function(){ try { var d = f.contentDocument; return d.readyState === "complete" && d.body && d.body.innerText.length > 20; } catch (e) { return false; } }, 20000); }
function listEl(f){ return f.contentDocument.getElementById("complaintsList"); }
async function run(){
  var f = document.createElement("iframe");
  f.style.cssText = "width:390px;height:800px";
  document.body.appendChild(f);
  f.src = "/";
  if (!(await ready(f))) { qcMark("ERROR~iframe never ready"); qcMark("done"); return; }
  var w = f.contentWindow, d = f.contentDocument;
  var realFetch = w.fetch;
  var scenario = "refused";
  // Stand-in for window.fetch, for /api/reports only. It answers for as long
  // as the step lasts (and repeatedly), because the page asks by itself too.
  // Every other address goes to the real hub, so the page is real in all
  // respects except the one answer under test.
  w.fetch = function(url, opts){
    var u = String(url);
    if (u.indexOf("/api/reports") < 0) return realFetch(url, opts);
    if (opts && opts.method && String(opts.method).toUpperCase() === "POST")
      return realFetch(url, opts);
    if (scenario === "refused")
      return Promise.resolve({ok: false, status: 500,
        json: function(){ return Promise.resolve({ok: false, error: "hub refused the request"}); }});
    if (scenario === "empty")
      return Promise.resolve({ok: true, status: 200,
        json: function(){ return Promise.resolve({ok: true, reports: []}); }});
    var payload = "<img src=x onerror=window.hacked=1><b>bold</b>\\n" + "a".repeat(300);
    return Promise.resolve({ok: true, status: 200,
      json: function(){ return Promise.resolve({ok: true, reports: [
        {id: 1, time: "2026-01-01T00:00:00", module: "m", text: payload, text_en: payload}]});
      }});
  };
  try {
    // (1) Hub refuses: must say it could not load, and must NOT say 'No reports yet'.
    scenario = "refused";
    w.showTab("complaints");
    await qcWaitFor(function(){ var el = listEl(f); return el && el.innerText !== "loading…" &&
      (el.innerText.indexOf("Failed to load") >= 0 || el.innerText.indexOf("No reports yet.") >= 0); }, 10000);
    var el = listEl(f);
    var txt = el ? el.innerText : "";
    qcMark("REFUSED~" + (txt.indexOf("Failed to load") >= 0 ? "failed" : "other") + "~" +
      (txt.indexOf("No reports yet.") >= 0 ? "no-reports" : "not-no-reports"));
    // (2) HTTP 200 with an empty list: says 'No reports yet'.
    scenario = "empty";
    w.showTab("complaints");
    await qcWaitFor(function(){ var el = listEl(f); return el && el.innerText.indexOf("No reports yet.") >= 0; }, 10000);
    el = listEl(f);
    qcMark("EMPTY~" + (el && el.innerText.indexOf("No reports yet.") >= 0 ? "yes" : "no"));
    // (3) One report holding <img> markup, a <b> and a 300-letter word.
    scenario = "malicious";
    w.showTab("complaints");
    await qcWaitFor(function(){ var el = listEl(f); return el && el.querySelector(".mod"); }, 10000);
    el = listEl(f);
    var card = el ? el.closest(".card") : null;
    var lr = el ? el.getBoundingClientRect() : {width: 0};
    var cr = card ? card.getBoundingClientRect() : {width: 0};
    qcMark("MAL~img=" + (el ? el.querySelectorAll("img").length : -1) + "~b=" +
      (el ? el.querySelectorAll("b").length : -1) + "~hacked=" + (typeof w.hacked === "undefined" ? "undefined" : "set") +
      "~width=" + (el ? Math.round(lr.width) : -1) + "~card=" + (card ? Math.round(cr.width) : -1));
  } catch (e) { qcFail(e); }
  qcMark("done");
}
window.addEventListener("load", function(){ run(); });
"""


def run(t):
    if not browser.available():
        t.give_up("headless browser not found")
    fake_serial.reset()
    base, _main = F.start_hub()
    try:
        browser.raw_page("<h1>wrapper</h1><script>" + DRIVER + "</script>", base, seconds=60)
    finally:
        browser.kill()
    marks = list(fake_serial.qc_marks)

    def _first(prefix):
        return next((m for m in marks if m.startswith(prefix)), "")

    refused = _first("REFUSED~")
    t.ok(refused.startswith("REFUSED~failed"), "a refused answer says it could not load", refused or marks[-3:])
    t.ok("~not-no-reports" in refused, "and it does not say 'No reports yet'", refused)
    empty = _first("EMPTY~")
    t.ok(empty == "EMPTY~yes", "an HTTP 200 empty list says 'No reports yet'", empty or marks[-3:])
    mal = _first("MAL~")
    t.ok(mal, "the hostile report was rendered for measuring", mal or marks[-3:])
    if mal:
        parts = dict(p.split("=", 1) for p in mal.split("~")[1:] if "=" in p)
        t.eq(parts.get("img"), "0", "no <img> element is made from the report text")
        t.eq(parts.get("b"), "0", "no <b> element is made from the report text")
        t.eq(parts.get("hacked"), "undefined", "the embedded onerror handler never ran")
        t.ok(int(parts.get("width", 0)) <= int(parts.get("card", 0)) + 2,
             "#complaintsList is not wider than its card", mal)
