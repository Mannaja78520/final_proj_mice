"""Help search works in Thai, Japanese and Chinese, not just in English.

The search box filters the guide by the text actually shown on the page, so a
word taken from a translated heading must show that section and hide others,
and a nonsense word must show the 'nothing found' line in the page's own
language. The word is read from the page itself, not hard-coded.
"""
import browser
import fake_serial
import qc as F

AREA = "hub"
TITLE = "Help search works in Thai, Japanese and Chinese"
SLOW = True

DRIVER = """
function nativeRegex(lang){
  if (lang === "th") return /[\\u0E00-\\u0E7F]+/g;
  if (lang === "ja") return /[\\u3040-\\u30FF\\u4E00-\\u9FFF]+/g;
  return /[\\u4E00-\\u9FFF]+/g;
}
function hasNative(text, lang){
  return nativeRegex(lang).test(text);
}
function longestNativeRun(text, lang){
  var best = "";
  var re = new RegExp(nativeRegex(lang).source, "g");
  var m;
  while ((m = re.exec(text)) !== null) {
    if (m[0].length > best.length) best = m[0];
  }
  return best;
}
function visible(d, w){
  return Array.from(d.querySelectorAll("main > section"))
    .filter(function(s){ return w.getComputedStyle(s).display !== "none"; })
    .map(function(s){ return s.id; }).join(",");
}
async function one(lang){
  localStorage.setItem("MICE.lang", lang);
  var f = document.createElement("iframe");
  f.style.cssText = "width:900px;height:800px";
  document.body.appendChild(f);
  f.src = "/help";
  var d, w;
  var ready = await qcWaitFor(function(){
    try {
      // contentDocument is replaced when the iframe navigates; a captured
      // reference stays the old about:blank document, so re-fetch each poll.
      var dd = f.contentDocument;
      if (!dd || !dd.documentElement) return false;
      d = dd; w = f.contentWindow;
      return d.documentElement.lang === lang && d.getElementById("q") &&
        d.querySelector(".sec-nav") &&
        Array.from(d.querySelectorAll("main > section .shead h2"))
          .some(function(h){ return hasNative(h.textContent, lang); });
    } catch (e) { return false; }
  }, 15000);
  if (ready) { d = f.contentDocument; w = f.contentWindow; }
  if (!ready) { qcMark("error~" + lang + "~page not ready in " + lang); f.remove(); return; }
  var best = "", bestId = "";
  Array.from(d.querySelectorAll("main > section .shead h2")).forEach(function(h){
    var run = longestNativeRun(h.textContent, lang);
    if (run.length >= 3 && run.length > best.length) {
      best = run;
      bestId = h.closest("section").id;
    }
  });
  if (!best) { qcMark("error~" + lang + "~no native heading found"); f.remove(); return; }
  var q = d.getElementById("q");
  var total = d.querySelectorAll("main > section").length;
  q.value = best;
  q.dispatchEvent(new w.Event("input", {bubbles:true}));
  var shown = visible(d, w);
  qcMark("S~" + lang + "~" + bestId + "~" + shown + "~" + total);
  q.value = "mice-help-no-such-term-1024";
  q.dispatchEvent(new w.Event("input", {bubbles:true}));
  var none = d.getElementById("none");
  var noneText = none ? none.textContent : "";
  qcMark("E~" + lang + "~" + (visible(d, w) === "") +
    "~" + (none && w.getComputedStyle(none).display !== "none") +
    "~" + hasNative(noneText, lang) +
    "~" + (noneText.indexOf("Nothing on this page matches that word") >= 0));
  f.remove();
}
async function run(){
  try {
    for (var i = 0; i < ["th", "ja", "zh"].length; i++) await one(["th", "ja", "zh"][i]);
  } catch (e) { qcMark("error~" + String(e && e.message || e)); }
  localStorage.setItem("MICE.lang", "en");
  qcMark("done");
}
window.addEventListener("load", function(){ run(); });
"""


def run(t):
    if not browser.available():
        t.give_up("headless browser not found")
    fake_serial.reset()
    base, _main = F.start_hub()
    browser.raw_page("<h1>wrapper</h1><script>" + DRIVER + "</script>", base, seconds=90)
    marks = list(fake_serial.qc_marks)
    t.ok("done" in marks, "driver finished", marks[-3:])
    t.ok(not any(m.startswith("error~") for m in marks), "no language failed",
         [m for m in marks if m.startswith("error~")])
    for lang in ("th", "ja", "zh"):
        search = next((m for m in marks if m.startswith("S~" + lang + "~")), "")
        if t.ok(search, f"{lang}: the search ran"):
            _, _, target, shown, total = search.split("~")
            visible_ids = shown.split(",") if shown else []
            t.ok(target in visible_ids, f"{lang}: searching a native heading piece shows its section ({target})", search)
            t.ok(len(visible_ids) < int(total), f"{lang}: at least one other section is hidden", search)
        empty = next((m for m in marks if m.startswith("E~" + lang + "~")), "")
        if t.ok(empty, f"{lang}: the nonsense search ran"):
            # E~lang~allHidden~noneShown~hasNative~isEnglish
            parts = empty.split("~")
            t.ok(len(parts) == 6 and parts[2] == "true" and parts[3] == "true",
                 f"{lang}: nonsense word hides every section and shows the 'nothing found' line", empty)
            t.ok(parts[4] == "true" and parts[5] == "false",
                 f"{lang}: 'nothing found' line is in {lang}, not English", empty)
