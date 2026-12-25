"""Who was seen, at which camera, when: folders a person can browse.

    cctv/activity/<camera>/<name(codename)>/2026-12-25_14-03-05.txt  (+ .jpg)

User 2026-12-25: keep a log and open it to check the face app got the right
person. The text is always written. The picture is written only when the
admin ticked "keep pictures" for that camera (Faces page); the caller decides
that, this file never asks. cctv/ is not in git. An admin may also name a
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
_DEVICE_NAMES = {"CON", "PRN", "AUX", "NUL"} | {
    "%s%d" % (p, n) for p in ("COM", "LPT") for n in range(1, 10)}


def safe_name(text, fallback="unknown"):
    """`text` as one folder name Windows accepts; never a path."""
    out = "".join("_" if c in '<>:"/\\|?*' or ord(c) < 32 else c for c in str(text or ""))
    out = out.strip(" .")[:80].rstrip(" .")
    if not out:
        return fallback
    return "_" + out if out.split(".")[0].strip().upper() in _DEVICE_NAMES else out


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
        self._last = {}                           # (camera, who) -> when last seen
        self._lock = threading.Lock()
        self._set = threading.Lock()   # Windows cannot replace a file being read

    def see(self, camera, face, when="", source="", jpeg=None):
        """One face in one picture. -> the text file written, or None."""
        stamp = local_when(when) or datetime.now()
        known = bool(face.get("known"))
        who = str((face.get("who") or face.get("id") or "") if known else "")
        code = str(face.get("codename") or "")
        key = (camera, who or code or "unknown")
        with self._lock:
            before = self._last.get(key)
            self._last[key] = stamp
            if before is not None and abs((stamp - before).total_seconds()) <= self.gap:
                return None
            if len(self._last) > 2000:
                self._last = {key: stamp}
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
            base = stamp.strftime("%Y-%m-%d_%H-%M-%S")
            n, path = 1, folder / (base + ".txt")
            while path.exists():
                n += 1
                path = folder / ("%s_%d.txt" % (base, n))
            if jpeg:
                path.with_suffix(".jpg").write_bytes(jpeg)
            box = face.get("box")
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
                ("picture", path.with_suffix(".jpg").name if jpeg else "-"),
            )), encoding="utf-8")
        except OSError as e:                      # a full disk never stops the watcher
            self.error = "could not write the sighting log: %s" % e
            return None
        self.error = ("the disk is nearly full: sightings are written without pictures"
                      if full else "")
        self._wake.set()
        return path

    # ---- the second copy ---------------------------------------------

    def copy_to(self):
        """The folder an admin asked for, or "" (this PC only)."""
        try:
            with self._set:
                text = self.settings.read_text(encoding="utf-8")
            got = json.loads(text).get("copyTo")
        except (AttributeError, OSError, ValueError):
            return ""
        return got if isinstance(got, str) else ""

    def view(self):
        return {"ok": True, "folder": str(self.root), "copyTo": self.copy_to(),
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
        try:
            self.settings.parent.mkdir(parents=True, exist_ok=True)
            temp = self.settings.with_suffix(".tmp")
            temp.write_text(json.dumps({"copyTo": value}), encoding="utf-8")
            with self._set:
                os.replace(temp, self.settings)
        except OSError as e:
            return {"ok": False, "error": "could not save: %s" % e}, 500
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
