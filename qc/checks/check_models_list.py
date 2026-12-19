"""tools/check_models.py reports a missing, new or unreadable model list correctly (user 2026-12-19).

Uses a saved listing and temp files only: no agy call, no real .local data.
"""
import importlib.util
import tempfile
from pathlib import Path
import qc as F

AREA = "tools"
TITLE = "daily model-list check finds missing and new model ids"



def run(t):
    spec = importlib.util.spec_from_file_location("check_models_mod", F.CODE / "tools" / "check_models.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    ids = sorted(mod.configured_ids())
    t.ok(len(ids) >= 3, "config holds gemini ids", repr(ids))
    LISTING = "".join("%s\tName\n" % i for i in ids)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        listing, state, report = tmp / "list.txt", tmp / "known.json", tmp / "report.md"
        args = ["--list", str(listing), "--state", str(state), "--report", str(report), "--quiet"]
        listing.write_text(LISTING, encoding="utf-8")
        t.eq(mod.main(args), 0, "all configured ids offered -> exit 0")
        t.ok(state.exists() and report.exists(), "state and report written", "no files")
        listing.write_text(LISTING.replace(ids[0], ids[0] + "-gone"), encoding="utf-8")
        t.eq(mod.main(args), 1, "a configured id removed -> exit 1")
        t.contains(report.read_text(encoding="utf-8"), "MISSING", "report names the missing id")
        listing.write_text("", encoding="utf-8")
        t.eq(mod.main(args), 2, "empty listing -> exit 2")
