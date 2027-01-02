"""Studio's Front, Right, Top and 3D buttons must keep the world on the right side.

A view that looks correct in the camera position but flips a world axis on
screen is worse than a view that looks wrong: the person trusts the picture
and drags in the wrong plane. This measures handedness directly, by
projecting world points with the live camera, not by reading VIEWS or the
button that is lit.
"""
import browser
import fake_serial
import qc as F

AREA = "studio"
TITLE = "front, right and top keep +X, +Y and +Z on their sides"
SLOW = True

DRIVER = """
// Wait for the view helpers to be there, never a fixed sleep.
qcWaitFor(function(){
  return typeof setView === "function" && typeof activeCam === "function"
      && typeof controls !== "undefined" && controls
      && typeof pose !== "undefined" && pose && typeof robot !== "undefined"
      && robot && typeof THREE !== "undefined";
}, 8000).then(async function(){
  try {
    // A stand-in for the screen: recompute for every point it is asked
    // about, after the current camera and pose have been updated. The page
    // asks for projections itself (dragging, gizmos), so a cached answer
    // would be stale by the next view.
    function screenPoint(x, y, z){
      robot.updateMatrixWorld(true);
      activeCam().updateMatrixWorld(true);
      return new THREE.Vector3(x, y, z).project(activeCam());
    }
    function measure(name){
      setView(name);
      var t = controls.target;
      var cam = activeCam();
      var o = screenPoint(t.x, t.y, t.z);
      var out = { name: name, rotate: controls.enableRotate };
      if (name === "front") {
        var px = screenPoint(t.x + 60, t.y, t.z);
        var py = screenPoint(t.x, t.y + 60, t.z);
        out.xRight = px.x - o.x > 0;
        out.yUp = py.y - o.y > 0;
      } else if (name === "right") {
        out.atPlusX = cam.position.x > t.x + 1
                     && Math.abs(cam.position.y - t.y) < 5
                     && Math.abs(cam.position.z - t.z) < 5;
        var py = screenPoint(t.x, t.y + 60, t.z);
        out.yUp = py.y - o.y > 0;
      } else if (name === "top") {
        var px = screenPoint(t.x + 60, t.y, t.z);
        var pz = screenPoint(t.x, t.y, t.z + 60);
        out.xRight = px.x - o.x > 0;
        out.zBottom = pz.y - o.y < 0;  // +Z must sit at the bottom
      }
      return out;
    }

    var before = pose.slice().join(",");
    var front = measure("front");
    var right = measure("right");
    var top = measure("top");
    var iso = measure("iso");
    var after = pose.slice().join(",");
    var fields = [];
    fields.push("frontXright=" + front.xRight, "frontYup=" + front.yUp,
                "frontRotate=" + front.rotate);
    fields.push("rightAtPlusX=" + right.atPlusX, "rightYup=" + right.yUp,
                "rightRotate=" + right.rotate);
    fields.push("topXright=" + top.xRight, "topZBottom=" + top.zBottom,
                "topRotate=" + top.rotate);
    fields.push("isoRotate=" + iso.rotate);
    fields.push("poseSame=" + (before === after));
    fields.push("poseBefore=" + before, "poseAfter=" + after);
    await qcMark("VIEWSIDE~" + fields.join("~"));
    qcMark("done");
  } catch (e) {
    await qcMark("VIEWSIDE~ERR-" + String(e).replace(/[^A-Za-z0-9]/g, "_").slice(0, 60));
    qcMark("done");
  }
});
"""


def run(t):
    if not browser.available():
        t.give_up("headless Edge not found - this needs a real browser")
    fake_serial.reset()
    base, _main = F.start_hub()
    browser.page(DRIVER, query="%s/studio/_qcdriver.html?dev=usb%%3A%s"
                 % (base, fake_serial.PORT), seconds=20)
    marks = [m[9:] for m in fake_serial.qc_marks if m.startswith("VIEWSIDE~")]  # "VIEWSIDE~" is 9 chars
    got = next((m for m in marks if m.startswith("frontXright=")), "")
    if not t.ok(got, "the driver measured the view sides", marks):
        return
    v = dict(kv.split("=", 1) for kv in got.split("~"))

    t.ok(v.get("frontXright") == "true",
         "front: +X is on the right side of the screen", v)
    t.ok(v.get("frontYup") == "true", "front: +Y is up", v)
    t.ok(v.get("rightAtPlusX") == "true",
         "right: the camera stands at +X of controls.target", v)
    t.ok(v.get("rightYup") == "true", "right: +Y is up", v)
    t.ok(v.get("topXright") == "true", "top: +X is on the right", v)
    t.ok(v.get("topZBottom") == "true",
         "top: +Z is at the bottom of the screen", v)

    t.ok(v.get("frontRotate") == "false" and v.get("rightRotate") == "false"
         and v.get("topRotate") == "false",
         "enableRotate is false in front, right and top", v)
    t.ok(v.get("isoRotate") == "true",
         "enableRotate is true again after setView('iso')", v)

    t.ok(v.get("poseSame") == "true",
         "the joint angles of the pose are the same before and after "
         "front, right, top, iso",
         "before=%s after=%s" % (v.get("poseBefore"), v.get("poseAfter")))
