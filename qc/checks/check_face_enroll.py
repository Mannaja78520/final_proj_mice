"""QR face enrollment: PDPA consent, real-time alias check, standalone & Hub routes."""
import base64
import json
import os
import subprocess
import sys
import tempfile
import threading
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

_ROOT = str(Path(__file__).resolve().parents[2])
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from apps.faces.enroll import BackupSettings, EnrollConfig, FaceEnroller, SheetBackup

AREA = "faces"
TITLE = "QR face enrollment enforces PDPA consent, checks duplicates, and backs up to Sheet"


class _FakeReconize(BaseHTTPRequestHandler):
    people = []
    consents = []
    backups = []

    def _send(self, obj, code=200):
        raw = json.dumps(obj).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):                                        # noqa: N802
        if self.path.startswith("/api/people/next-id"):
            return self._send({"next_id": "P%03d" % (len(self.people) + 1)})
        if self.path.startswith("/api/people"):
            return self._send({"items": list(self.people)})
        return self._send({"detail": "not found"}, 404)

    def do_POST(self):                                       # noqa: N802
        n = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(n)
        if self.path == "/api/people":
            text = raw.decode("utf-8", errors="ignore")
            pid = "P%03d" % (len(self.people) + 1)
            alias = "Guest"
            for part in text.split('name="first_name"\r\n\r\n')[1:]:
                alias = part.split("\r\n", 1)[0].strip()
                break
            row = {"id": "id-%d" % (len(self.people) + 1), "participant_id": pid, "first_name": alias}
            self.people.append(row)
            return self._send(row, 200)
        if self.path == "/api/pdpa/record":
            body = json.loads(raw.decode("utf-8") or "{}")
            self.consents.append(body)
            return self._send({"recorded": len(body.get("person_ids") or [])}, 200)
        if self.path == "/sheet-backup":
            self.backups.append(json.loads(raw.decode("utf-8") or "{}"))
            return self._send({"ok": True}, 200)
        return self._send({"detail": "not found"}, 404)

    def log_message(self, *a):
        pass


def _backup_switch(t):
    with tempfile.TemporaryDirectory() as tmp:
        store = BackupSettings(Path(tmp) / "faces_backup.json")
        plain = EnrollConfig({"enroll": {}})
        url = "https://script.google.com/macros/s/fake/exec"
        got, code = store.save({"on": True}, plain)
        t.ok(code == 400, "backup cannot be switched on with no address", got)
        got, code = store.save({"on": True, "url": "https://example.com/x"}, plain)
        t.ok(code == 400, "only a Google web app address is accepted", got)
        got, code = store.save({"on": True, "url": url, "secret": "s1"}, plain)
        t.ok(code == 200 and got["on"] and got["secretSet"], "address and secret save", got)
        t.ok(url not in json.dumps(got) and "s1" not in json.dumps(got),
             "the answer never carries the address or secret", got)
        used = store.apply(EnrollConfig({"enroll": {}}))
        t.ok(used.sheet_backup_url == url and used.sheet_backup_secret == "s1",
             "the saved choice reaches the enroller", used.sheet_backup_url)
        store.save({"on": False}, plain)
        used = store.apply(EnrollConfig({"enroll": {"sheetBackupUrl": url}}))
        t.ok(used.sheet_backup_url == "", "off beats the address in config", used.sheet_backup_url)
        got, code = store.save({"on": True}, plain)
        t.ok(code == 200 and got["on"], "switching on again keeps the address", got)
        got, _ = store.save({"on": True, "url": url + "2"}, plain)
        t.ok(not got["secretSet"], "a new address drops the old secret", got)


def _as_the_hub_runs_it(t):
    """The watcher as a program sees it: only apps/faces on the path, no
    MICE_FACES_CONFIG, started from another folder (#595 crashed exactly here)."""
    code = (
        "import sys, threading, json, urllib.request\n"
        "sys.path.insert(0, sys.argv[1])\n"
        "import service\n"
        "from http.server import ThreadingHTTPServer\n"
        "service.Handler.state = service.State('reconize')\n"
        "service.Handler.state.enroller()\n"
        "w = ThreadingHTTPServer(('127.0.0.1', 0), service.Handler)\n"
        "threading.Thread(target=w.serve_forever, daemon=True).start()\n"
        "base = 'http://127.0.0.1:%d' % w.server_address[1]\n"
        "for path, head in (('/backup', {}), ('/presence', {'Origin': 'http://example.invalid'})):\n"
        "    with urllib.request.urlopen(urllib.request.Request(base + path, headers=head), timeout=10) as r:\n"
        "        print('ANSWER', path, r.status)\n"
    )
    env = {k: v for k, v in os.environ.items() if k != "MICE_FACES_CONFIG"}
    with tempfile.TemporaryDirectory() as away:
        got = subprocess.run([sys.executable, "-c", code, str(Path(_ROOT) / "apps" / "faces")],
                             cwd=away, env=env, capture_output=True, text=True, timeout=60)
    for path in ("/backup", "/presence"):
        t.ok("ANSWER %s 200" % path in got.stdout,
             "the watcher run as a program answers " + path, got.stderr[-600:])


def run(t):
    _as_the_hub_runs_it(t)
    _backup_switch(t)
    _FakeReconize.people = [{"id": "id-0", "participant_id": "P000", "first_name": "MiceFan"}]
    _FakeReconize.consents = []
    _FakeReconize.backups = []
    srv = ThreadingHTTPServer(("127.0.0.1", 0), _FakeReconize)
    port = srv.server_address[1]
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    try:
        base = "http://127.0.0.1:%d" % port
        backup = SheetBackup(base + "/sheet-backup", secret="sec1", timeout=5.0)
        enr = FaceEnroller(base, lambda: "tok-1", config=EnrollConfig({"enroll": {}}), backup=backup)

        # 1. Real-time alias availability + duplicate suggestion
        got, code = enr.check_alias("MiceFan")
        t.ok(code == 200 and not got["available"] and got["suggested"] == "MiceFan-2",
             "duplicate alias is detected and suggests MiceFan-2", (code, got))
        got2, code2 = enr.check_alias("NewPlayer")
        t.ok(code2 == 200 and got2["available"], "unused alias is available", (code2, got2))

        # 2. PDPA consent is mandatory
        fake_jpg = base64.b64encode(b"\xff\xd8\xff\xe0" + b"0" * 400).decode("ascii")
        no_c, no_code = enr.enroll({"alias": "NewPlayer", "consent": False, "photo_b64": fake_jpg})
        t.ok(no_code == 400 and not no_c["ok"], "enrollment without PDPA consent is refused", (no_code, no_c))

        # 3. Duplicate alias refused on POST with suggestion
        dup_r, dup_code = enr.enroll({"alias": "MiceFan", "consent": True, "photo_b64": fake_jpg})
        t.ok(dup_code == 409 and dup_r.get("duplicate") and dup_r.get("suggested") == "MiceFan-2",
             "duplicate alias on submit returns 409 + suggestion", (dup_code, dup_r))

        # 4. Successful enrollment creates person, records PDPA consent, queues Sheet backup
        ok_r, ok_code = enr.enroll({
            "alias": "NewPlayer",
            "consent": True,
            "party_mode": "group",
            "group_size": 3,
            "photo_b64": "data:image/jpeg;base64," + fake_jpg,
        })
        t.ok(ok_code == 200 and ok_r.get("ok") and ok_r.get("consent_recorded"),
             "valid enrollment succeeds and records PDPA consent", (ok_code, ok_r))
        t.ok(len(_FakeReconize.consents) == 1 and _FakeReconize.consents[0].get("choice") == "consented",
             "PDPA consent record sent to Face_Regonize", _FakeReconize.consents)

        # Wait briefly for async Sheet backup thread
        import time
        for _ in range(20):
            if _FakeReconize.backups:
                break
            time.sleep(0.05)
        t.ok(len(_FakeReconize.backups) == 1 and _FakeReconize.backups[0].get("secret") == "sec1"
             and _FakeReconize.backups[0].get("alias") == "NewPlayer",
             "async Google Sheet/Drive backup receives enrollment payload", _FakeReconize.backups)
    finally:
        srv.shutdown()
        srv.server_close()
