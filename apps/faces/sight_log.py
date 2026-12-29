"""Who was seen, at which camera, when: folders a person can browse.

    cctv/activity/<camera>/<name(codename)>/2026-12-25_14-03-05.txt  (+ .jpg)

User 2026-12-25: keep a log and open it to check the face app got the right
person. The text is always written. The picture is written only when the
admin ticked "keep pictures" for that camera (Faces page); the caller decides
that, this file never asks. Somebody who only walks past is not the same as
somebody who stops to look: per camera an admin picks whether that stay is
marked (a second file ending _engaged), is the only thing written, or ignored. cctv/ is not in git. An admin may also name a
folder to copy to (Google Drive for desktop uploads it): written here first,
copied behind, so a dead network loses nothing. Nothing is ever deleted.
"""
import json
import os
import shutil
import threading
from datetime import datetime
from pathlib import Path

from face_history import local_when

# A person who stays in front of a camera is one entry. A new one is written
# only after they were not seen there for this long.
GAP_SECONDS = 60.0
# Below this much free space no more pictures are written; the text goes on.
MIN_FREE_BYTES = 5 * 1024 ** 3
COPY_NAME = "MICE-cctv"
# An unrecognised face this soon after, and this much over, a named one is that
# person turned away, not a second somebody.
SAME_SPOT_SECONDS = 10.0
SAME_SPOT_OVERLAP = 0.3
# Out of the picture for longer than this ends one stay in front of a camera.
STAY_BREAK_SECONDS = 1.5
# all = write everyone. tag = and mark who stopped to look. only = just those.
MODES = ("all", "tag", "only")
# size: least face height as a part of the picture height, 0 = any distance.
DEFAULT_RULE = {"mode": "tag", "seconds": 3, "size": 0}
_DEVICE_NAMES = {"CON", "PRN", "AUX", "NUL"} | {
    "%s%d" % (p, n) for p in ("COM", "LPT") for n in range(1, 10)}


def safe_name(text, fallback="unknown"):
    """`text` as one folder name Windows accepts; never a path."""
    out = "".join("_" if c in '<>:"/\\|?*' or ord(c) < 32 else c for c in str(text or ""))
    out = out.strip(" .")[:80].rstrip(" .")
    if not out:
        return fallback
    return "_" + out if out.split(".")[0].strip().upper() in _DEVICE_NAMES else out


def overlap(a, b):
    """Shared part of two x1 y1 x2 y2 boxes, 0 (apart) to 1 (the same)."""
    wide = min(a[2], b[2]) - max(a[0], b[0])
    high = min(a[3], b[3]) - max(a[1], b[1])
    if wide <= 0 or high <= 0:
        return 0.0
    both = wide * high
    return both / ((a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - both)


class SightLog:
    def __init__(self, root, codes=None, gap=GAP_SECONDS, settings=None):
        self.root = Path(root)
        self.codes = codes or (lambda: {})        # {name: codename}
        self.gap = float(gap)
        self.error = ""
        self.copy_error = ""
        self.settings = Path(settings) if settings else None
        self.min_free = MIN_FREE_BYTES
        self._wake = threading.Event()
        self._last = {}                           # (camera, who) -> this visit
        self._named = {}                          # (camera, who) -> (when, box)
        self._lock = threading.Lock()
        self._set = threading.Lock()   # Windows cannot replace a file being read
        self._edit = threading.Lock()

    def see(self, camera, face, when="", source="", jpeg=None):
        """One face in one picture. -> the text file written, or None."""
        stamp = local_when(when) or datetime.now()
        known = bool(face.get("known"))
        who = str((face.get("who") or face.get("id") or "") if known else "")
        code = str(face.get("codename") or "")
        key = (camera, who or code or "unknown")
        rule = self.rule(camera)
        # Only our own looking sends a frame each second, so only it can time a stay.
        mode = rule["mode"] if source == "look" else "all"
        box = face.get("box")
        near = not rule["size"] or bool(box and box[3] - box[1] >= rule["size"])
        with self._lock:
            if box and known:
                self._named = {k: v for k, v in self._named.items()
                               if abs((stamp - v[0]).total_seconds()) <= SAME_SPOT_SECONDS}
                self._named[(camera, who)] = (stamp, box)
            elif box and any(
                    cam == camera and abs((stamp - at).total_seconds()) <= SAME_SPOT_SECONDS
                    and overlap(box, was) >= SAME_SPOT_OVERLAP
                    for (cam, _who), (at, was) in self._named.items()):
                return None
            visit = self._last.get(key)
            first = visit is None or abs((stamp - visit["seen"]).total_seconds()) > self.gap
            if first:
                visit = {"seen": stamp, "since": None, "near": stamp, "engaged": False}
            visit["seen"] = stamp
            # A far face is not looking, and must not undo the stay of a near one:
            # strangers share one key, and one picture can hold both.
            if near:
                if (visit["since"] is None
                        or (stamp - visit["near"]).total_seconds() > STAY_BREAK_SECONDS):
                    visit["since"] = stamp
                visit["near"] = stamp
            engaged = (near and mode != "all" and not visit["engaged"]
                       and (stamp - visit["since"]).total_seconds() >= rule["seconds"])
            visit["engaged"] = visit["engaged"] or engaged
            self._last[key] = visit
            if len(self._last) > 2000:
                self._last = {key: visit}
        if not (engaged or (first and mode != "only")):
            return None
        if who and not code:
            try:
                code = str(self.codes().get(who) or "")
            except Exception:                     # noqa: BLE001 - a name is enough
                code = ""
        label = "%s(%s)" % (who, code) if who and code else who or code or "unknown"
        folder = self.root / safe_name(camera, "camera") / safe_name(label)
        full = False
        try:
            folder.mkdir(parents=True, exist_ok=True)
            # Asked every time: a sighting without a picture must not clear the warning.
            full = shutil.disk_usage(folder).free < self.min_free
            if full:
                jpeg = None
            base = stamp.strftime("%Y-%m-%d_%H-%M-%S") + ("_engaged" if engaged else "")
            n, path = 1, folder / (base + ".txt")
            while path.exists():
                n += 1
                path = folder / ("%s_%d.txt" % (base, n))
            if jpeg:
                path.with_suffix(".jpg").write_bytes(jpeg)
            score = face.get("score")
            path.write_text("".join("%s: %s\n" % row for row in (
                ("time", stamp.isoformat(sep=" ", timespec="seconds")),
                ("camera", camera),
                ("name", who or "-"),
                ("codename", code or "-"),
                ("recognised", "yes" if known else "no"),
                ("score", "-" if score is None else score),
                ("box", "-" if not box else " ".join(str(v) for v in box)),
                ("source", source or "-"),
                ("stopped to look", "yes" if engaged else "-"),
                ("picture", path.with_suffix(".jpg").name if jpeg else "-"),
            )), encoding="utf-8")
        except OSError as e:                      # a full disk never stops the watcher
            self.error = "could not write the sighting log: %s" % e
            return None
        self.error = ("the disk is nearly full: sightings are written without pictures"
                      if full else "")
        self._wake.set()
        return path

    # ---- looking back ------------------------------------------------

    def recent(self, limit=60):
        """The newest sightings, newest first: what the Faces page shows."""
        files = sorted(self.root.glob("*/*/*.txt"), key=lambda p: p.name, reverse=True)
        items = []
        for p in files[:limit]:
            try:
                got = dict(line.split(": ", 1) for line in
                           p.read_text(encoding="utf-8").splitlines() if ": " in line)
            except (OSError, ValueError):
                continue
            try:
                box = [float(v) for v in got.get("box", "").split()]
            except ValueError:
                box = []
            items.append({"id": p.relative_to(self.root).with_suffix("").as_posix(),
                          "time": got.get("time", ""), "camera": p.parent.parent.name,
                          "label": p.parent.name, "known": got.get("recognised") == "yes",
                          "engaged": got.get("stopped to look") == "yes",
                          "box": box if len(box) == 4 else None,
                          "picture": p.with_suffix(".jpg").is_file()})
        return {"ok": True, "items": items, "total": len(files)}

    def picture(self, ident):
        """The picture of one sighting, or None. Never a file outside the log."""
        parts = str(ident or "").split("/")
        if len(parts) != 3 or any(p in ("", ".", "..") or "\\" in p or ":" in p for p in parts):
            return None
        try:
            path = (self.root / parts[0] / parts[1] / (parts[2] + ".jpg")).resolve()
            if self.root.resolve() not in path.parents:
                return None
            return path.read_bytes()
        except (OSError, ValueError):
            return None

    # ---- what an admin chose -----------------------------------------

    def _load(self):
        try:
            with self._set:
                got = json.loads(self.settings.read_text(encoding="utf-8"))
        except (AttributeError, OSError, ValueError):
            return {}
        return got if isinstance(got, dict) else {}

    def _save(self, name, value):
        """Change one setting and keep the others. -> an error, or ""."""
        with self._edit:                  # two saves at once must not lose one
            got = self._load()
            got[name] = value(got.get(name))
            try:
                self.settings.parent.mkdir(parents=True, exist_ok=True)
                temp = self.settings.with_suffix(".tmp")
                temp.write_text(json.dumps(got), encoding="utf-8")
                with self._set:
                    os.replace(temp, self.settings)
            except OSError as e:
                return "could not save: %s" % e
        return ""

    def rules(self):
        got = self._load().get("cameras")
        return got if isinstance(got, dict) else {}

    def rule(self, camera):
        got = self.rules().get(camera)
        return dict(DEFAULT_RULE, **got) if isinstance(got, dict) else dict(DEFAULT_RULE)

    def set_rule(self, camera, mode, seconds, size):
        """(answer, code). What one camera writes down."""
        def number(v, low, high):
            return type(v) in (int, float) and low <= v <= high
        if not (isinstance(camera, str) and camera.strip() and self.settings and mode in MODES
                and number(seconds, 1, 60) and number(size, 0, 0.9)):
            return {"ok": False, "error": "send camera, mode (all, tag or only), "
                                          "seconds (1-60) and size (0-0.9)"}, 400
        rule = {"mode": mode, "seconds": seconds, "size": size}
        why = self._save("cameras", lambda old: dict(old if isinstance(old, dict) else {},
                                                     **{camera: rule}))
        return ({"ok": False, "error": why}, 500) if why else (self.view(), 200)

    # ---- the second copy ---------------------------------------------

    def copy_to(self):
        """The folder an admin asked for, or "" (this PC only)."""
        got = self._load().get("copyTo")
        return got if isinstance(got, str) else ""

    def view(self):
        return {"ok": True, "folder": str(self.root), "copyTo": self.copy_to(),
                "cameras": self.rules(), "defaults": DEFAULT_RULE,
                "error": self.error, "copyError": self.copy_error}

    def set_copy_to(self, value):
        """(answer, code). "" = this PC only."""
        value = value.strip().strip('"') if isinstance(value, str) else None
        if value is None or self.settings is None:
            return {"ok": False, "error": "send copyTo (a folder, or empty)"}, 400
        if value:
            dest, root = Path(value), self.root.resolve()
            if not dest.is_absolute() or not dest.is_dir():
                return {"ok": False, "error": "that folder is not on this PC"}, 400
            if dest.resolve() == root or root in dest.resolve().parents:
                return {"ok": False, "error": "choose a folder outside the log itself"}, 400
        why = self._save("copyTo", lambda old: value)
        if why:
            return {"ok": False, "error": why}, 500
        self.copy_error = ""
        self._wake.set()
        return self.view(), 200

    def sync(self):
        """Copy every log file the other folder does not have. -> how many."""
        to = self.copy_to()
        if not to or not self.root.is_dir():
            self.copy_error = ""
            return 0
        done = 0
        try:
            if not Path(to).is_dir():
                raise OSError("%s is not there now" % to)
            for src in self.root.rglob("*"):
                if not src.is_file():
                    continue
                dst = Path(to) / COPY_NAME / src.relative_to(self.root)
                if dst.is_file() and dst.stat().st_size == src.stat().st_size:
                    continue
                dst.parent.mkdir(parents=True, exist_ok=True)
                part = dst.with_name(dst.name + ".part")
                shutil.copyfile(src, part)
                part.replace(dst)
                done += 1
        except OSError as e:                      # tried again next round
            self.copy_error = "could not copy: %s" % e
            return done
        self.copy_error = ""
        return done

    def start(self, every=60.0):
        def loop():
            while True:
                self._wake.wait(every)
                self._wake.clear()
                self.sync()
        threading.Thread(target=loop, daemon=True).start()
        return self
