"""Every Python a QC run starts imports this first: nothing may open on the user's screen.

qc.py could only stub webbrowser inside its own process. A hub started as a child
(`main.py --alone voice`) still opened a real browser tab on each run. The run puts
this folder on PYTHONPATH (qc/lib/nopop_guard.py); an attempt is written to a file
and fails the run instead of opening anything.
"""
import os
import webbrowser

_LOG = os.environ.get("MICE_QC_OPENED")
if _LOG:
    def _note(what, *_a, **_k):
        with open(os.environ.get("MICE_QC_OPENED", _LOG), "a", encoding="utf-8") as f:
            f.write("%s\n" % what)
        return True

    webbrowser.open = webbrowser.open_new = webbrowser.open_new_tab = _note
    if hasattr(os, "startfile"):
        os.startfile = _note
