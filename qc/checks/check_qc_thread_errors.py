"""QC fails when a background thread raises an unhandled exception."""
import threading
import types

import qc as F

AREA = "tooling"
TITLE = "run_check turns unhandled background-thread exceptions into failures"


def run(t):
    prev_hook = threading.excepthook

    def _failing(case):
        def boom():
            raise RuntimeError("background boom")
        th = threading.Thread(target=boom, name="qc-boom-thread")
        th.start()
        th.join(5)
        case.ok(True, "main thread assertion passed")

    case, _secs, crash = F.run_check(types.SimpleNamespace(__name__="boom", TITLE="boom", run=_failing))
    t.eq(crash, None, "thread failure does not lose collected results as a crash")
    t.eq(len(case.failed), 1, "unhandled thread exception is recorded as a failure")
    t.contains(case.failed[0][1], "qc-boom-thread", "failure label names the thread")
    t.contains(case.failed[0][2], "RuntimeError: background boom", "failure detail keeps traceback")
    t.ok(threading.excepthook is prev_hook, "run_check restores threading.excepthook after failure")

    def _clean_and_sysexit(case):
        def quiet_exit():
            raise SystemExit(0)
        th = threading.Thread(target=quiet_exit, name="qc-exit-thread")
        th.start()
        th.join(5)
        case.ok(True, "clean thread completed")

    clean, _secs, crash = F.run_check(types.SimpleNamespace(__name__="clean", TITLE="clean", run=_clean_and_sysexit))
    t.eq(crash, None, "SystemExit in background thread does not crash run_check")
    t.eq(len(clean.failed), 0, "SystemExit in background thread is not treated as a failure")
    t.ok(threading.excepthook is prev_hook, "run_check restores threading.excepthook after clean run")
