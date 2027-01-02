"""Pressing Save twice fast must not lose the previous version.

Studio, pressing Save twice fast: saveAll() in project_save_load.js has no
guard, so while the first save is still on the wire a second saveAll() writes
the same files again, and the hub then moves the new file over the .bak, so
the previous version of the work is lost. Press Save twice in a row, and the
.bak ends up holding the second version instead of the first.
"""
import json
from pathlib import Path
import tempfile

import browser
import fake_serial
import qc as F

AREA = "studio"
TITLE = "pressing Save twice fast does not write twice or lose the .bak"
SLOW = True

NAME = "qc_double_save"

DRIVER = """
var saveCount = 0;
function sleep(ms){ return new Promise(function(r){ setTimeout(r, ms); }); }
function wait(){
  if (typeof saveAll !== "function" || typeof addKey !== "function" || typeof clampJ !== "function") return setTimeout(wait, 200);
  run().catch(qcFail);
}
async function run(){
  // Count the /api/save requests that go out, so a duplicate saveAll() is
  // seen on the wire rather than inferred from the files it leaves behind.
  var origFetch = window.fetch;
  window.fetch = function(url, opts){
    if (String(url).indexOf("/api/save") >= 0 && (opts && opts.method === "POST")) saveCount++;
    return origFetch.call(this, url, opts);
  };
  document.getElementById("projName").value = "qc_double_save";
  keys = [];                                  // drop the boot keyframe
  // One pose, one keyframe: the first version.
  pose = pose.map(function(o, j){ return clampJ(j, 60); }); addKey();
  saveCount = 0;
  var first = await saveAll();
  qcMark("first-" + first);
  qcMark("first-savecount-" + saveCount);
  // Change the pose and add the new keyframe: the second version.
  pose = pose.map(function(o, j){ return clampJ(j, 120); }); addKey();
  saveCount = 0;
  // Press Save twice, without waiting for the first one to finish.
  var p1 = saveAll();
  var p2 = saveAll();
  var both = await Promise.all([p1, p2]);
  qcMark("both-" + (both[0] === true && both[1] === true));
  qcMark("second-savecount-" + saveCount);
  qcMark("done");
}
window.addEventListener("load", function(){ setTimeout(wait, 800); });
"""


def _read_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None


def run(t):
    if not browser.available():
        t.give_up("headless Edge not found — install Edge or run --quick")
    fake_serial.reset()
    base, main = F.start_hub()
    old_p, old_s = main.PROJECTS, main.SEQUENCES
    with tempfile.TemporaryDirectory(prefix="mice_double_save_") as tmp:
        main.PROJECTS = Path(tmp) / "p"
        main.SEQUENCES = Path(tmp) / "s"
        main.PROJECTS.mkdir()
        main.SEQUENCES.mkdir()
        try:
            browser.page(DRIVER, query="%s/studio/_qcdriver.html" % base, seconds=40)
            # Read the files while main.PROJECTS still points at this check's
            # own folder; restoring it first would read the previous hub's data.
            live_data = _read_json(main.PROJECTS / (NAME + ".json"))
            bak_data = _read_json(main.PROJECTS / (NAME + ".json.bak"))
            live_existed = (main.PROJECTS / (NAME + ".json")).is_file()
            bak_existed = (main.PROJECTS / (NAME + ".json.bak")).is_file()
        finally:
            main.PROJECTS, main.SEQUENCES = old_p, old_s
    marks = fake_serial.qc_marks
    t.ok(not any(m.startswith("ERROR") for m in marks), "the page ran without throwing", marks)
    for want, label in (
        ("first-true", "the first save succeeded"),
        ("first-savecount-1", "the first version went out as exactly one /api/save"),
        ("both-true", "both calls return true when Save is pressed twice"),
        ("second-savecount-1", "only one /api/save went out for the second version"),
    ):
        t.contains(marks, want, label)

    if t.ok(live_existed, "the live project file exists after the double save"):
        t.ok(isinstance(live_data, dict) and isinstance(live_data.get("keys"), list)
             and len(live_data["keys"]) == 2,
             "the live file holds the second version (two keyframes)",
             "got %r" % (live_data and len(live_data.get("keys", [])) if live_data else live_data))
    if t.ok(bak_existed, "<name>.json.bak still exists after the double save"):
        t.ok(isinstance(bak_data, dict) and isinstance(bak_data.get("keys"), list)
             and len(bak_data["keys"]) == 1,
             "<name>.json.bak holds the FIRST version (one keyframe)",
             "got %r" % (bak_data and len(bak_data.get("keys", [])) if bak_data else bak_data))
