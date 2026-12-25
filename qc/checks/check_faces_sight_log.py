"""Who was seen where and when is written as folders (user 2026-12-25).

Disposable folder, made-up faces, no camera and no face app."""
import importlib.util
import sys
import tempfile
from pathlib import Path

import qc as F

AREA = "hub"
TITLE = "each sighting is one file a person can browse; pictures only with the switch on"


def run(t):
    sys.path.insert(0, str(F.CODE / "apps" / "faces"))
    spec = importlib.util.spec_from_file_location("_sight_log_qc", F.CODE / "apps" / "faces" / "sight_log.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    import json
    for code in ("en", "th", "ja", "zh"):
        pack = json.loads((F.CODE / "apps" / "faces" / "lang" / (code + ".json")).read_text(encoding="utf-8"))
        t.ok("Copy to folder" in pack["strings"] and list(pack) == ["strings"],
             "%s: the folder box's words are where the page reads them" % code, str(list(pack)[:4]))
    with tempfile.TemporaryDirectory() as tmp:
        log = m.SightLog(tmp, lambda: {"Ann": "Red-Fox-001"})
        ann = {"who": "Ann", "id": "7", "known": True, "box": [1, 2, 3, 4], "score": 0.7}
        first = log.see("Hall cam", ann, "2026-12-25T14:00:00", "look")
        t.eq(first and first.relative_to(tmp).as_posix(),
             "Hall cam/Ann(Red-Fox-001)/2026-12-25_14-00-00.txt", "camera/name(codename)/time")
        for s in range(10, 300, 10):
            log.see("Hall cam", ann, "2026-12-25T14:%02d:%02d" % (s // 60, s % 60), "look")
        t.eq(len(list(Path(tmp).rglob("*.txt"))), 1, "standing there for 5 minutes is one entry")
        later = log.see("Hall cam", ann, "2026-12-25T14:07:00", "look", b"JPEG")
        t.ok(later and later.with_suffix(".jpg").read_bytes() == b"JPEG",
             "back after a minute away is a new entry, with the picture when one is given")
        t.ok(first and not first.with_suffix(".jpg").exists(), "no picture unless one is given")
        other = log.see("pc:FHD/..\\x", {"known": False, "codename": "Jade-Owl-002"}, "2026-12-25T14:00:00")
        t.ok(other and Path(tmp) in other.parents and other.parent.name == "Jade-Owl-002",
             "a camera name never becomes a path", str(other))
        t.eq(m.safe_name(".."), "unknown", "dots are not a folder name")
        t.eq(m.safe_name("con"), "_con", "a Windows device name is changed")
        with tempfile.TemporaryDirectory() as far:
            two = m.SightLog(Path(tmp) / "log", settings=Path(tmp) / "set" / "s.json")
            two.see("cam", ann, "2026-12-25T15:00:00", "look", b"JPEG")
            t.eq((two.copy_to(), two.sync()), ("", 0), "no folder chosen: this PC only")
            t.eq(two.set_copy_to(str(Path(far) / "nope"))[1], 400, "a folder that is not there is refused")
            t.eq(two.set_copy_to(str(two.root))[1], 400, "the log cannot be copied into itself")
            t.eq(two.set_copy_to(far)[1], 200, "an existing folder is saved")
            t.eq((two.sync(), two.sync()), (2, 0), "text and picture are copied once")
            t.eq(len(list(two.root.rglob("*.*"))), 2, "and stay on this PC")
            got = (F.CODE / "main_python" / "hub_api_faces.py").read_text(encoding="utf-8")
            t.ok('{"ok": True, "hidden": True}' in got, "a visitor who is not signed in sees no folder path")
            two.settings.write_text('{"copyTo": "Z:/gone/for/good"}', encoding="utf-8")
            t.ok(two.sync() == 0 and two.copy_error, "an unplugged folder is reported", two.copy_error)
            two.min_free = 1 << 62
            full = two.see("cam", ann, "2026-12-25T16:00:00", "look", b"JPEG")
            t.ok(full and not full.with_suffix(".jpg").exists() and two.error,
                 "a nearly full disk keeps the text and drops the picture", two.error)
            two.see("cam", ann, "2026-12-25T17:00:00", "look")
            t.ok(two.error, "a sighting without a picture keeps the disk warning")
        blocked = Path(tmp) / "file"
        blocked.write_text("x", encoding="utf-8")
        bad = m.SightLog(blocked)
        t.ok(bad.see("cam", ann) is None and bad.error, "a disk error is reported, not raised", bad.error)
