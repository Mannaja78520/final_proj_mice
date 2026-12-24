"""Post-install end-to-end verification (tools/installer/steps.py: VerifyStep).

Proves every installed surface actually works before the installer claims success:
  1. Hub core pages (config/install.json verify.hubPages) return HTTP 200.
  2. Voice/STT Python runtime imports cleanly (catches broken PyAV, etc.).
  3. ffmpeg is findable on Windows (cameras / video relay).
  4. When Reconize is installed, main_python/faces_login.json has its machine user
     and the Face Watcher (8769) logs in without 401 (loggedIn == True).
"""
import json
import time
import urllib.error
import urllib.request
from pathlib import Path


class PostInstallVerifier:
    def __init__(self, ctx, cfg, ffmpeg_found=None):
        self.ctx = ctx
        self.cfg = cfg or {}
        self.ffmpeg_found = ffmpeg_found
        self.timeout = int(self.cfg.get("timeoutSeconds", 8))

    def run(self):
        """Return (passed_count, failures_list[(name, reason)])."""
        passed = 0
        failures = []

        for name, ok, why in self._check_hub_pages():
            passed, failures = self._record(name, ok, why, passed, failures)

        ok, why = self._check_python_imports()
        passed, failures = self._record("Python voice/STT runtime", ok, why, passed, failures)

        if self.ctx.is_windows and self.ffmpeg_found is not None:
            ok = bool(self.ffmpeg_found())
            passed, failures = self._record("ffmpeg", ok, "" if ok else "not found on PATH or WinGet", passed, failures)

        fw = self.cfg.get("facesWatcher") or {}
        partner = fw.get("partner")
        if partner and (self.ctx.local / ("friend_%s.stamp" % partner)).exists():
            ok, why = self._check_faces_bridge(fw)
            passed, failures = self._record("Reconize -> MICE bridge", ok, why, passed, failures)

        return passed, failures

    def _record(self, name, ok, why, passed, failures):
        if ok:
            self.ctx.say.say("verify_item_ok", name=name)
            return passed + 1, failures
        self.ctx.say.warn("verify_item_fail", name=name, why=why)
        failures.append((name, why))
        return passed, failures

    def _http_status(self, url, method="GET", timeout=None):
        req = urllib.request.Request(url, method=method)
        try:
            with urllib.request.urlopen(req, timeout=timeout or self.timeout) as r:
                return r.status, r.read().decode("utf-8", errors="replace")
        except urllib.error.HTTPError as e:
            return e.code, ""
        except Exception as e:                                  # noqa: BLE001
            return 0, str(e)

    def _check_hub_pages(self):
        base = "http://127.0.0.1:%d" % self.ctx.hub_port
        results = []
        for path in self.cfg.get("hubPages", []):
            code, err = self._http_status(base + path)
            ok = code == 200
            why = "" if ok else ("HTTP %d" % code if code else err)
            results.append(("Hub " + path, ok, why))
        return results

    def _check_python_imports(self):
        mods = self.cfg.get("pythonImports", [])
        if not mods:
            return True, ""
        res = self.ctx.run.run([str(self.ctx.venv_python), "-c", "import " + ", ".join(mods)])
        if res.ok:
            return True, ""
        tail = " | ".join(res.out.splitlines()[-2:]) if res.out else "exit %d" % res.code
        return False, tail

    def _start_partner(self, base, partner, fw):
        """Start the friend's app and our watcher and wait until the app answers. Returns "" or why it did not.

        VM, 2026-12-24: the hub's answer was thrown away and only the watcher got 45 s, so a first start that was still
        loading, or had died, both ended as the same unhelpful "connection refused"."""
        start_url = base + fw["startPath"]
        health_url = "%s%s?id=%s" % (base, fw.get("healthPath", "/api/partners/health"), partner)
        wait_s = max(1, int(fw.get("partnerWaitSeconds", 300)))
        retry_s = max(0.2, float(fw.get("retrySeconds", 10)))
        began = time.time()
        while True:
            code, body = self._http_status(start_url, method="POST", timeout=30)
            answer = self._json(body)
            theirs = answer.get("reconize") or {}
            if theirs and not theirs.get("ok"):
                return "%s did not start: %s%s" % (partner, theirs.get("error") or theirs.get("detail") or "no reason given",
                                                   self._log_tail(theirs.get("log")))
            if answer.get("watcherError"):
                return "%s%s" % (answer["watcherError"], self._log_tail(answer.get("detail")))
            if code in (401, 403, 404, 405):                # the hub refuses: asking again changes nothing
                return "%s answered HTTP %d" % (fw["startPath"], code)
            again = time.time() + retry_s
            while True:
                if self._json(self._http_status(health_url)[1]).get("up"):
                    return ""
                if time.time() - began >= wait_s:
                    return "%s was started but did not answer within %d s" % (partner, wait_s)
                if time.time() >= again:                    # ask again: a process that died meanwhile is only told by start
                    break
                time.sleep(min(1.5, retry_s))

    @staticmethod
    def _json(body):
        try:
            got = json.loads(body)
        except ValueError:
            return {}
        return got if isinstance(got, dict) else {}

    @staticmethod
    def _log_tail(path, lines=4):
        """The last lines of the program's own log: the reason is in there, and the PC may be far away."""
        try:
            if not path or not Path(path).is_file():
                return ""
            text = Path(path).read_text(encoding="utf-8", errors="replace")
        except OSError:
            return ""
        last = [l.strip()[:200] for l in text.splitlines() if l.strip()][-lines:]
        return " | log: " + " | ".join(last) if last else ""

    def _check_faces_bridge(self, fw):
        partner = fw.get("partner", "reconize")
        login_file = self.ctx.ours / "main_python" / "faces_login.json"
        if not login_file.is_file():
            return False, "main_python/faces_login.json missing"
        try:
            data = json.loads(login_file.read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            return False, "invalid faces_login.json: %s" % e
        creds = data.get(partner) or {}
        if not creds.get("username") or not creds.get("password"):
            return False, "missing credentials for %s in faces_login.json" % partner

        base = "http://127.0.0.1:%d" % self.ctx.hub_port
        start_path = fw.get("startPath")
        if start_path:
            why = self._start_partner(base, partner, fw)
            if why:
                return False, why

        health_url = fw.get("healthUrl", "http://127.0.0.1:8769/health")
        wait_s = max(1, int(fw.get("waitSeconds", 45)))
        deadline = time.time() + wait_s
        last_err = "no response from %s" % health_url
        while True:
            code, body = self._http_status(health_url)
            if code == 200:
                try:
                    info = json.loads(body)
                except ValueError:
                    info = {}
                if info.get("loggedIn") and not info.get("loginError"):
                    return True, ""
                err = info.get("loginError") or info.get("pollError") or info.get("error") or "not logged in yet"
                last_err = err
                if "401" in err or "Unauthorized" in err or "Invalid credentials" in err:
                    return False, err
            elif code:
                last_err = "HTTP %d" % code
            if time.time() >= deadline:
                return False, last_err
            time.sleep(1.5)
