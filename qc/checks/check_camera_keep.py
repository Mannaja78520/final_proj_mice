"""What is left on for one camera stays on for that camera only (user 2026-12-23)."""
import os
import sys
import tempfile
from pathlib import Path

import qc as F

AREA = "hub"
TITLE = "camera switches are kept per physical camera and switch back on"
SOLO = False

SERIAL = "@device_pnp_\\\\?\\usb#vid_046d&pid_085e&mi_00#7&aaa&0&0000#{g}\\global"
OTHER_PORT = "@device_pnp_\\\\?\\usb#vid_046d&pid_085e&mi_00#7&bbb&0&0000#{g}\\global"
PHONE = "@device_sw_{g}\\\\?\\swd#vcamdevapi#abc123#{g}"
TWINS = "\n".join([
    '[in#0 @ 0x1] "Cam" (video)',
    '[in#0 @ 0x1]   Alternative name "%s"' % OTHER_PORT,
    '[in#0 @ 0x1] "Cam" (video)',
    '[in#0 @ 0x1]   Alternative name "%s"' % SERIAL,
])


def run(t):
    for extra in (F.CODE, F.CODE / "main_python", F.CODE / "apps" / "camera"):
        if str(extra) not in sys.path:
            sys.path.insert(0, str(extra))
    import cam_caps
    import cam_identity
    import cam_relay
    import cam_sources
    import hub_api_cameras

    # 1. Two cameras of one model are both listed and opened by their own path
    devs = cam_caps.DShowParser.parse_devices(TWINS)
    by_name = {d.name: d.input_name for d in devs}
    t.eq(by_name, {"Cam": SERIAL, "Cam #2": OTHER_PORT},
         "same-name cameras are both listed, each opened by its own path")

    # 2. Identity: real serial > USB port > Windows virtual id
    key = cam_identity.key_for
    t.eq(key("Cam", SERIAL, lambda *a: "AB12CD34"), "usb:046d:085e:ab12cd34:00",
         "a serial number follows the camera to any port")
    t.eq(key("Cam", SERIAL, lambda *a: "0001"), "port:046d:085e:7&aaa&0&0000:00",
         "a factory dummy serial falls back to the USB port")
    t.eq(key("Phone", PHONE), "virt:abc123", "a phone camera keeps its Windows id")

    # 3. Switches per camera, on an isolated store
    old_env = os.environ.get("MICE_CAMERAS_DATA")
    old = (cam_relay.listed_device, cam_sources.config, hub_api_cameras.cameras,
           hub_api_cameras.virtual_cam, hub_api_cameras._hub)
    alts = {"A": SERIAL, "B": PHONE}
    with tempfile.TemporaryDirectory() as td:
        try:
            os.environ["MICE_CAMERAS_DATA"] = td
            cam_sources.config = lambda: {}
            cam_relay.listed_device = lambda n: cam_caps.CameraDevice(name=n, alt_name=alts[n])
            cam_sources.save(dict(cam_sources.load(), face=["pc:A"], turn={"pc:A": 180}))
            rows = {r["dev"]: r for r in cam_sources.listing([], ["A", "B"])}
            t.ok(rows["pc:A"]["face"] and rows["pc:A"]["turn"] == 180,
                 "settings saved by name before this change move to the camera", rows["pc:A"])
            t.ok(not rows["pc:B"]["face"] and not rows["pc:B"]["share"],
                 "a camera never used starts with everything off", rows["pc:B"])

            cam_sources.set_pref("pc:A", "share", True)
            cam_sources.set_pref("pc:B", "share", True)
            rows = {r["dev"]: r for r in cam_sources.listing([], ["A", "B"])}
            t.eq([rows["pc:A"]["share"], rows["pc:B"]["share"]], [False, True],
                 "only one camera is the virtual camera")

            # same model moved to another port: off until the person says so
            alts["A"] = OTHER_PORT
            row = cam_sources.listing([], ["A"])[0]
            t.ok(not row["face"] and len(row.get("previous") or []) == 1,
                 "a moved camera is offered its earlier settings", row)
            t.ok(cam_sources.use_old("pc:A", row["previous"][0]["key"]), "earlier settings taken over")
            t.ok(cam_sources.listing([], ["A"])[0]["face"], "the moved camera has them")

            # 4. The keeper switches back on only what was left on and is present
            started, watched = [], []

            class Cam:
                @staticmethod
                def status():
                    return {"enabled": bool(started), "dev": started[-1] if started else ""}

                @staticmethod
                def start(dev):
                    started.append(dev)

            class Faces:
                @staticmethod
                def start_watcher(wait=0):
                    watched.append(wait)

            hub_api_cameras.virtual_cam = Cam
            hub_api_cameras._hub = type("Hub", (), {"hub_api_faces": Faces})
            hub_api_cameras.cameras = lambda: cam_sources.listing([], ["A", "B"])
            hub_api_cameras._watcher_tried[0] = 0.0
            hub_api_cameras.keep_once()
            hub_api_cameras.keep_once()
            t.eq(started, ["pc:B"], "the shared camera is started once")
            t.eq(len(watched), 1, "face recognition is started for a camera left on")
            cam_sources.stop_sharing()
            del started[:]
            hub_api_cameras.keep_once()
            t.eq(started, [], "switched off by a person stays off")
        finally:
            (cam_relay.listed_device, cam_sources.config, hub_api_cameras.cameras,
             hub_api_cameras.virtual_cam, hub_api_cameras._hub) = old
            if old_env is None:
                os.environ.pop("MICE_CAMERAS_DATA", None)
            else:
                os.environ["MICE_CAMERAS_DATA"] = old_env
