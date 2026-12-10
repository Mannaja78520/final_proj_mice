"""The always-on hub: comes back after a crash or a hang, grows no log, fills no disk, restarts once a day.

User 2026-12-01: the venue PC runs for days and the first real test is a soak on a NUC. Everything here
runs the REAL supervisor (main_python/supervisor.py) against small throw-away child programs with short
settings: a child that crashes, one that hangs without answering, one that grows in memory, a healthy one.
"""
import os
import socket
import sys
import tempfile
import threading
import time
from datetime import datetime
from pathlib import Path

import qc as F

AREA = "unattended"
TITLE = "the supervisor restarts a crashed or hung hub, caps log and disk, one planned restart a day"

CHILD = r'''
import sys, time, http.server
mode, port = sys.argv[1], int(sys.argv[2])
print("child up", mode, flush=True)
if mode == "crash":
    time.sleep(0.4); sys.exit(3)
blob = bytearray(80 * 1024 * 1024) if mode == "fat" else b""
for i in range(0, len(blob), 4096):
    blob[i] = 1                                      # touch the pages so they count
if mode == "hang":
    time.sleep(600)
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200); self.end_headers(); self.wfile.write(b"mice")
    def do_POST(self):                               # /api/quit: answer, then end like the real hub does
        body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        open(__file__ + ".quit", "wb").write(body)
        self.send_response(200); self.end_headers(); self.wfile.write(b"{}")
        import os, threading; threading.Timer(0.1, lambda: os._exit(0)).start()
    def log_message(self, *a): pass
http.server.ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()
'''


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


def wait_for(cond, seconds=30):
    end = time.time() + seconds
    while time.time() < end:
        if cond():
            return True
        time.sleep(0.1)
    return False


def run(t):
    sys.path.insert(0, str(F.CODE / "main_python"))
    import supervisor as S

    box = Path(tempfile.mkdtemp(prefix="qc_sup_"))
    child = box / "child.py"
    child.write_text(CHILD, encoding="utf-8")

    def make(mode, **over):
        port = free_port()
        cfg = S.load_config()
        cfg.update(hubPort=port, healthEverySeconds=0.3, startGraceSeconds=0.6, healthFailsToRestart=2,
                   backoffStartSeconds=0.2, backoffMaxSeconds=0.6, stableSeconds=600, dailyRestartAt="",
                   maxMemoryMB=0, pruneEveryMinutes=9999, logMaxMB=1)
        cfg.update(over)
        root = box / ("root_%s_%d" % (mode, port))
        (root / ".local").mkdir(parents=True)
        sup = S.Supervisor([sys.executable, "-u", str(child), mode, str(port)], box, cfg, root=root, tick=0.1)
        return sup, root

    def start(sup):
        th = threading.Thread(target=sup.run, daemon=True)
        th.start()
        return th

    def stop(sup, th):
        sup.stop_flag.set()
        th.join(40)

    # ---- the shipped settings are sane --------------------------------------------------------
    cfg = S.load_config()
    t.ok(all(k in cfg for k in S.DEFAULTS), "config/supervisor.json carries every setting the supervisor reads")
    t.ok(cfg["logFolder"].startswith(".local/") and all(not Path(r["folder"]).is_absolute() and ".." not in r["folder"]
                                                         for r in cfg["prune"]),
         "logs and every prune folder are inside the install, never an absolute or .. path")
    t.ok(cfg["backoffStartSeconds"] <= cfg["backoffMaxSeconds"] and cfg["minFreeGB"] > 0 and cfg["logMaxMB"] * cfg["logKeep"] < 100,
         "restart wait grows to a cap; the log can never use 100 MB")

    # ---- a healthy hub is left alone ------------------------------------------------------------
    opened = []
    sup, root = make("ok")
    sup.open_page = opened.append
    th = start(sup)
    t.ok(wait_for(lambda: sup.last_health is True and opened), "a healthy hub is seen answering and the page opens ONCE",
         "health=%r opened=%r" % (sup.last_health, opened))
    t.ok(len(opened) == 1 and opened[0].endswith("/admin"), "the desktop shortcut opens the operator page on first start", repr(opened))
    time.sleep(1.5)
    t.ok(sup.restarts == 0 and len(opened) == 1, "a healthy hub is never restarted and the page does not reopen",
         "restarts=%d opened=%r" % (sup.restarts, opened))
    stop(sup, th)
    t.ok(sup.proc is None, "stopping the supervisor stops the hub too")
    asked = Path(str(child) + ".quit")
    t.eq(asked.read_bytes(), b'{"all": true}', "a person's Stop tells the hub to end every app")
    t.ok((root / ".local/logs/hub.log").exists() and b"child up ok" in (root / ".local/logs/hub.log").read_bytes(),
         "the hub's own output is kept in .local/logs/hub.log")

    # ---- a crash: restarted again and again with a growing wait --------------------------------------
    sup, root = make("crash")
    th = start(sup)
    t.ok(wait_for(lambda: sup.restarts >= 3), "a hub that keeps crashing is restarted every time", "restarts=%d" % sup.restarts)
    t.ok(sup.last_reason.startswith("the hub stopped by itself"), "and the reason says it exited", sup.last_reason)
    t.ok(0.2 <= sup.backoff <= 0.6 + 1e-9, "the wait before the next try grows but stops at the cap", "backoff=%s" % sup.backoff)
    stop(sup, th)

    # ---- a hang: alive but silent ---------------------------------------------------------------------
    sup, root = make("hang")
    th = start(sup)
    t.ok(wait_for(lambda: sup.restarts >= 1), "a hub that is alive but never answers is killed and restarted",
         "restarts=%d" % sup.restarts)
    t.ok("stopped answering" in sup.last_reason, "the reason says it stopped answering", sup.last_reason)
    stop(sup, th)

    # ---- memory growth --------------------------------------------------------------------------------
    sup, root = make("fat", maxMemoryMB=40, maxMemoryShare=0, memoryChecksToRestart=2)
    th = start(sup)
    t.ok(wait_for(lambda: sup.restarts >= 1, 40), "a hub using more memory than the limit is restarted on purpose",
         "restarts=%d mem=%.0f" % (sup.restarts, sup.last_mem))
    t.ok("memory" in sup.last_reason, "the reason names memory", sup.last_reason)
    stop(sup, th)

    # the NUC case: all apps up (8368 MB) on 16 GB is normal work, not a leak
    shipped = S.load_config()
    t.ok(S.memory_limit_mb(shipped, 15900) > 8368, "all apps running on a 16 GB PC stays under the limit",
         "%.0f" % S.memory_limit_mb(shipped, 15900))
    t.eq(S.memory_limit_mb(dict(shipped, maxMemoryMB=0), 15900), 0, "maxMemoryMB 0 still turns the guard off")
    t.ok(S.total_ram_mb() > 500, "this PC's memory can be read", "%.0f" % S.total_ram_mb())
    links = box / "Microsoft" / "WinGet" / "Links"
    links.mkdir(parents=True)
    t.ok(str(links) in S.tool_path({"LOCALAPPDATA": str(box), "PATH": "x"})["PATH"], "the hub finds winget's ffmpeg", "")

    packed = box / "Microsoft" / "WinGet" / "Packages" / "Gyan.FFmpeg_x" / "ffmpeg-9" / "bin"
    packed.mkdir(parents=True)
    t.ok(str(packed) in S.tool_path({"LOCALAPPDATA": str(box), "PATH": "x"})["PATH"],
         "a portable winget ffmpeg (no Links shim) is found too", "")

    # ---- one planned restart a day (clock injected, no waiting) ----------------------------------------
    sup, root = make("ok", dailyRestartAt="04:30")
    sup.now = lambda: datetime(2026, 12, 2, 4, 31)
    sup.start_child()
    sup.started_at -= 3600
    t.ok(sup.check() == "daily", "after the daily time the hub is restarted once", sup.last_reason)
    sup.started_at -= 3600
    t.ok(sup.check() != "daily", "and not again the same day")
    sup.now = lambda: datetime(2026, 12, 2, 4, 10)
    sup.last_daily = ""
    sup.started_at -= 3600
    t.ok(sup.check() != "daily", "before the daily time nothing happens")
    sup.stop_child("test end")
    t.eq(asked.read_bytes(), b'{"all": false}', "a restart leaves the other apps running")

    # ---- the log never grows past its cap ----------------------------------------------------------------
    log = S.RotatingLog(box / "logs" / "x.log", 1000, 3)
    for i in range(200):
        log.write("line %03d %s\n" % (i, "x" * 40))
    log.close()
    files = sorted((box / "logs").glob("x.log*"))
    total = sum(f.stat().st_size for f in files)
    t.ok(len(files) <= 3 and total <= 3 * 1000 + 100, "the log keeps at most N files of the capped size",
         "%d files, %d bytes" % (len(files), total))
    t.ok(b"line 199" in (box / "logs" / "x.log").read_bytes(), "the newest lines are in the live file")

    # ---- the disk guard removes OLD logs and temp files only ---------------------------------------------
    root = box / "diskroot"
    for d in (".local/logs", ".local/tmp", ".local/projects", "_out"):
        (root / d).mkdir(parents=True)
    old = time.time() - 30 * 86400
    fresh_old = time.time() - 600
    keepers = [root / ".local/projects/song.json", root / ".local/logs/notes.txt"]
    for f in [root / ".local/logs/a.log", root / ".local/logs/a.log.1", root / ".local/tmp/x.bin", root / "_out/y"] + keepers:
        f.write_text("x")
        os.utime(str(f), (old, old))
    (root / ".local/logs/new.log").write_text("x")
    (root / ".local/logs/recent.log").write_text("x")
    os.utime(str(root / ".local/logs/recent.log"), (fresh_old, fresh_old))
    rules = [{"folder": ".local/logs", "match": "*.log*", "olderThanDays": 14},
             {"folder": ".local/tmp", "match": "*", "olderThanDays": 2}, {"folder": "_out", "match": "*", "olderThanDays": 14},
             {"folder": "../outside", "match": "*", "olderThanDays": 0}]
    (box / "outside").mkdir()
    (box / "outside" / "precious").write_text("x")
    os.utime(str(box / "outside" / "precious"), (old, old))
    guard = S.DiskGuard(root, rules, 1)
    gone = {Path(p).name for p in guard.prune()}
    t.ok({"a.log", "a.log.1", "x.bin", "y"} <= gone, "old logs, temp and _out files are removed", repr(gone))
    t.ok(all(k.exists() for k in keepers) and (root / ".local/logs/new.log").exists(),
         "projects, notes that are not logs and new logs are never touched")
    t.ok((box / "outside" / "precious").exists(), "a rule that points outside the install does nothing")
    guard2 = S.DiskGuard(root, rules, 10 ** 9)                      # disk "low": even a 1-day-old log goes, a 10-minute-old one stays
    (root / ".local/logs/day.log").write_text("x")
    os.utime(str(root / ".local/logs/day.log"), (time.time() - 7200, time.time() - 7200))
    gone2 = {Path(p).name for p in guard2.prune(force=True)}
    t.ok("day.log" in gone2 and (root / ".local/logs/recent.log").exists() and (root / ".local/projects/song.json").exists(),
         "when the disk is low, more logs go (not the last hour's) and still never a project", repr(gone2))

    # ---- one supervisor per PC, and --stop reaches it ---------------------------------------------------------
    port = free_port()
    first = S.lock_socket(port)
    t.ok(first is not None and S.lock_socket(port) is None, "a second supervisor on the same PC is refused")
    first.close()
    sup, root = make("ok")
    lock = S.lock_socket(port)
    S.serve_commands(lock, sup)
    th = start(sup)
    t.ok(wait_for(lambda: sup.proc is not None), "the supervisor is running")
    cfgfile = box / "sup.json"
    cfgfile.write_text('{"lockPort": %d}' % port, encoding="utf-8")
    t.eq(S.main(["--stop", "--config", str(cfgfile), "--root", str(root)]), 0, "--stop reaches the running supervisor")
    th.join(40)
    t.ok(not th.is_alive() and sup.proc is None, "and both the supervisor and its hub end")
    lock.close()

    # ---- a hub is already on the port: ours leaves with exit 0 and must NOT be restarted in a loop ----------------
    other, _ = make("ok")
    other_port = other.cfg["hubPort"]
    holder = __import__("subprocess").Popen([sys.executable, "-u", str(child), "ok", str(other_port)])
    sup, root = make("ok", hubPort=other_port, healthEverySeconds=0.2, healthFailsToRestart=2)
    sup.cmd = [sys.executable, "-c", "print('a hub is already running on port')"]
    try:
        t.ok(wait_for(lambda: S.HealthProbe("http://127.0.0.1:%d/" % other_port).ok(), 20), "(the other hub is up)")
        sup.start_child()
        sup.proc.wait(10)
        t.ok(sup.check() == "adopted" and sup.restarts == 0 and sup.state == "watching another hub",
             "a hub that leaves because one already answers is watched, not restarted", "%s %d" % (sup.state, sup.restarts))
        for _ in range(3):
            time.sleep(0.25)
            sup.check()
        t.ok(sup.restarts == 0 and sup.proc is None, "and it stays that way while the other hub answers")
        holder.kill()
        holder.wait(10)
        sup.cmd = [sys.executable, "-u", str(child), "ok", str(other_port)]
        t.ok(wait_for(lambda: sup.check() == "taken-over" or sup.proc is not None, 20), "when the other hub is gone, ours is started")
    finally:
        holder.kill()
        sup.stop_child("test end")

    # ---- under pythonw (the desktop shortcut) the hub is still started with the console python -------------------
    fake = box / "py"
    fake.mkdir()
    (fake / "pythonw.exe").write_text("x")
    t.ok(S.console_python(fake / "pythonw.exe") == str(fake / "pythonw.exe"), "no python.exe beside pythonw: it keeps what it has")
    (fake / "python.exe").write_text("x")
    t.ok(S.console_python(fake / "pythonw.exe") == str(fake / "python.exe"), "pythonw.exe becomes python.exe for the hub (real stdout, still no window)")

    # ---- clicking MICE Hub (--open-page) while already running opens the web page instead of doing nothing ------
    reopen_lock_port = free_port()
    reopen_hub_port = free_port()
    reopen_lock = S.lock_socket(reopen_lock_port)
    try:
        reopen_cfg = box / "sup_reopen.json"
        reopen_cfg.write_text('{"lockPort": %d, "hubPort": %d}' % (reopen_lock_port, reopen_hub_port), encoding="utf-8")
        opened_urls = []
        t.eq(S.main(["--open-page", "--config", str(reopen_cfg), "--root", str(root)], open_page=opened_urls.append), 0,
             "--open-page exits 0 when another supervisor already holds the lock")
        t.eq(opened_urls, ["http://127.0.0.1:%d/admin" % reopen_hub_port],
             "clicking MICE Hub while already running opens the hub page in the browser")
        silent_urls = []
        t.eq(S.main(["--config", str(reopen_cfg), "--root", str(root)], open_page=silent_urls.append), 0,
             "without --open-page exits 0 silently when already running")
        t.eq(silent_urls, [], "without --open-page does not open a browser window")
    finally:
        if reopen_lock:
            reopen_lock.close()

    # ---- the hub itself can be started without opening a window -------------------------------------------------
    src = (F.CODE / "main_python" / "main.py").read_text(encoding="utf-8")
    t.ok('"--no-browser" in argv' in src and "MICE_NO_BROWSER" in src, "main.py takes --no-browser so a restart never pops a window")
    t.ok('alone.arg(sys.argv[1:], "port")' in src and "supervisor.py passes it" in (F.CODE / "main_python" / "supervisor.py").read_text(encoding="utf-8") or '"--port", str(cfg["hubPort"])' in (F.CODE / "main_python" / "supervisor.py").read_text(encoding="utf-8"),
         "the hub takes --port and the supervisor passes its configured port, so a side-port hub never meets the real one")
