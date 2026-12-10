"""The secret face test pack (a zip with the 126-person database, registration and scan photos; never in git).

The person gives its path (argument or MICE_FACETEST_ZIP) or picks it in a window; this class checks it (zip is whole,
sha256 as the person gave it, or recognised as the known pack) and unpacks it into its own new folder without letting
a file escape that folder. Pictures and names are never copied anywhere else by this tool."""
import hashlib
import os
import zipfile
from pathlib import Path


class PackError(Exception):
    pass


class FacePack:
    def __init__(self, known=()):
        self.known = list(known)                       # [{"name", "prefix", "suffix"}] of packs we have seen (config/full_test.json)

    # ---- where the zip is ------------------------------------------------------------------------
    @staticmethod
    def pick_in_window(title="Choose the face test zip (mice_nuc_all.zip)"):
        """A plain file window. None when there is no screen, no tkinter, or the person closes it."""
        try:
            import tkinter
            from tkinter import filedialog
            root = tkinter.Tk()
            root.withdraw()
            root.attributes("-topmost", True)
            try:
                got = filedialog.askopenfilename(title=title, filetypes=[("Zip", "*.zip"), ("All files", "*.*")])
            finally:
                root.destroy()
            return got or None
        except Exception:                              # no display, no tkinter: the caller says so and skips
            return None

    # ---- checking --------------------------------------------------------------------------------
    @staticmethod
    def sha256(path):
        h = hashlib.sha256()
        with open(path, "rb") as f:
            for block in iter(lambda: f.read(1 << 20), b""):
                h.update(block)
        return h.hexdigest()

    def verify(self, path, expected=None):
        """{"path","bytes","sha256","how"}; how = given (matches the sha the person typed) | known:<name> | unchecked.
        Raises PackError for a missing file, a broken zip or a sha256 that is not the one given."""
        p = Path(path)
        if not p.is_file():
            raise PackError("no such file: %s" % p)
        if not zipfile.is_zipfile(p):
            raise PackError("%s is not a zip file" % p.name)
        digest = self.sha256(p)
        if expected and not digest.startswith(expected.strip().lower()):
            raise PackError("sha256 of %s is %s, not the %s you gave" % (p.name, digest, expected))
        with zipfile.ZipFile(p) as z:
            bad = z.testzip()
        if bad:
            raise PackError("the zip is damaged at %s" % bad)
        how = "given" if expected else "unchecked"
        for k in self.known:
            if digest.startswith(k["prefix"]) and digest.endswith(k["suffix"]):
                how = "known:" + k["name"]
        return {"path": str(p), "bytes": p.stat().st_size, "sha256": digest, "how": how}

    # ---- unpacking -------------------------------------------------------------------------------
    @staticmethod
    def unpack(path, dest):
        """Extract into `dest` (made if needed). A name that would land outside dest stops the whole thing."""
        dest = Path(dest).resolve()
        dest.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(path) as z:
            for info in z.infolist():
                target = (dest / info.filename).resolve()
                if dest not in target.parents and target != dest:
                    raise PackError("the zip has a file outside its folder: %s" % info.filename)
            z.extractall(dest)
        return dest

    @staticmethod
    def find_facetest(folder, depth=4):
        """The folder that holds facetest.py (run_all.py --facetest wants it), or None."""
        base = Path(folder)
        for root, dirs, files in os.walk(base):
            if "facetest.py" in files:
                return Path(root)
            dirs[:] = [d for d in dirs if len(Path(root, d).relative_to(base).parts) < depth]
        return None
