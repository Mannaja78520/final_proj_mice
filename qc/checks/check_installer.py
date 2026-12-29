"""The one-command installer: right steps in the right order, safe to run twice, plain words, no internet is a clear message.

User 2026-12-01: install MICE on any Windows PC or laptop (NVIDIA, AMD, Intel or no GPU) with ONE command; the first real
test is an MSI NUC with no separate GPU. Runs the REAL installer (tools/installer) against fakes for the downloader, the
program runner and the internet check, plus a small real HTTP server standing in for Ollama and the hub.
What a fake cannot prove (a real Windows PC, winget, real downloads) is tested by hand: see handoff/tasks/install-1201.md.
"""
import io
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import qc as F

# A roomy drive for the fresh-install runs: this check must not depend on the free space of the PC that runs it
# (2026-12-03: C: had 24.8 GB, the Intel kind of PC needs about 26 GB, so every fresh install here stopped on disk space).
ROOMY_DISK = lambda _p: shutil._ntuple_diskusage(2 * 1024 ** 4, 10 * 1024 ** 3, 2 * 1024 ** 4 - 10 * 1024 ** 3)  # noqa: E731

AREA = "tools"
TITLE = "the installer picks the backend by hardware, skips what is done, and says plainly what is wrong"


class FakeServer:
    """Stands in for Ollama (/api/tags, /api/generate) and for the hub (/api/version)."""

    def __init__(self):
        outer = self
        self.models = []
        self.faces_logged_in = True
        self.faces_error = ""
        self.fail_paths = set()
        self.partner_start = {"ok": True, "watcher": "started", "watcherError": "", "reconize": {"ok": True}}
        self.partner_up_after, self.starts, self.asked_up = 0, 0, 0     # "up" from the Nth question on

        class H(BaseHTTPRequestHandler):
            def _send(self, body, status=200):
                self.send_response(status)
                self.end_headers()
                self.wfile.write(json.dumps(body).encode())

            def do_GET(self):
                if self.path in outer.fail_paths:
                    self._send({"ok": False}, status=500)
                elif self.path == "/api/tags":
                    self._send({"models": [{"name": m + ":latest"} for m in outer.models]})
                elif self.path.startswith("/api/partners/health"):
                    outer.asked_up += 1
                    self._send({"ok": True, "up": outer.asked_up > outer.partner_up_after})
                elif self.path == "/health":
                    self._send({"ok": True, "loggedIn": outer.faces_logged_in, "loginError": outer.faces_error})
                else:
                    self._send({"name": "mice"})

            def do_POST(self):
                self.rfile.read(int(self.headers.get("Content-Length") or 0))
                if self.path == "/api/faces/start":
                    outer.starts += 1
                    answer = outer.partner_start
                    return self._send(answer(outer.starts) if callable(answer) else answer)
                self._send({"response": "สวัสดีครับ"})

            def log_message(self, *a):
                pass
        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
        self.port = self.srv.server_address[1]
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()

    def close(self):
        self.srv.shutdown()


class FakeDownloader:
    def __init__(self):
        self.fetched = []

    def fetch(self, url, name=None, label=""):
        self.fetched.append(url)
        z = Path(tempfile.mkdtemp(prefix="qc_dl_")) / "x.zip"
        with zipfile.ZipFile(str(z), "w") as f:
            f.writestr("top/node" if "node" in url else "ollama", "bin")
            f.writestr("top/bin/node", "bin")
        return z

    def unzip(self, archive, dest, strip_top=False):
        from installer.system import Downloader
        return Downloader.unzip(archive, dest, strip_top)


class FakeNet:
    def __init__(self, down=()):
        self.down = list(down)

    def unreachable(self, urls):
        return [u for u in urls if any(d in u for d in self.down)] if self.down != ["*"] else list(urls)


class FakeHardware:
    def __init__(self, vendor="none", cpu="Test CPU", vram=0.0, extra=(), npu=False):
        """vendor = the one graphics adapter; extra = more [(vendor, integrated)] (the card beside a built-in one); npu = an Intel NPU."""
        self.vendor, self.cpu, self.vram, self.extra, self.npu = vendor, cpu, vram, list(extra), npu

    def probe(self):
        gpus = [{"name": "Test GPU", "vendor": self.vendor, "cudaRuntime": self.vendor == "nvidia"}] if self.vendor != "none" else []
        gpus += [{"name": "Test GPU %s" % v, "vendor": v, "cudaRuntime": v == "nvidia", "integrated": ig} for v, ig in self.extra]
        return {"cpu": self.cpu, "threads": 8, "ramGB": 16.0, "gpus": gpus, "npu": self.npu,
                "nvidiaSmi": any(g["vendor"] == "nvidia" for g in gpus)}

    def vram_nvidia(self):
        return self.vram

    def cameras(self):
        return list(getattr(self, "cams", []))


class FakeRunner:
    """Records every command; does what the real program would do to the disk, nothing else."""

    def __init__(self, ctx_box, fail=()):
        self.cmds, self.ctx_box, self.fail, self.log = [], ctx_box, fail, None
        self.envs, self.stdins, self.node_version = [], [], "v24.22.3"
        self.py_installed, self.install_works = False, True          # `py -3.13` answers once winget or the installer ran
        self.private, self.accept_after, self.ssh_calls, self.accept_keys, self.signin_works = (), 0, 0, None, False   # repos that answer 401 over https; polls until GitHub knows the key

    def run(self, cmd, cwd=None, env=None, on_line=None, timeout=None, hidden=True, hide=(), stdin_text=None):
        cmd = [str(c) for c in cmd]
        self.cmds.append(cmd)
        self.envs.append(env)
        self.stdins.append(stdin_text)
        text = " ".join(cmd)
        if cmd[0] == "py":
            return type("R", (), {"code": 0 if self.py_installed else 1, "out": "", "ok": self.py_installed})()
        if self.install_works and (cmd[0] == "winget" or "/quiet" in cmd):
            self.py_installed = True
        if cmd[0] == "ssh-keygen" and "-y" in cmd:              # does this key ask for a passphrase?
            ok = Path(cmd[cmd.index("-f") + 1]).read_text().startswith("PLAIN") or not Path(cmd[cmd.index("-f") + 1]).read_text().startswith("ENC")
            return type("R", (), {"code": 0 if ok else 1, "out": "", "ok": ok})()
        if cmd[0] == "ssh-keygen" and "-p" in cmd:              # take the passphrase off
            f = Path(cmd[cmd.index("-f") + 1])
            ok = cmd[cmd.index("-P") + 1] == "good-pass" and f.read_text().startswith("ENC")
            if ok:
                f.write_text("PLAIN-KEY")
            return type("R", (), {"code": 0 if ok else 1, "out": "" if ok else "incorrect passphrase supplied", "ok": ok})()
        if cmd[0] == "ssh-keygen":                              # a new key pair on disk, as the real tool does
            key = Path(cmd[cmd.index("-f") + 1])
            key.write_text("PRIVATE")
            key.with_name(key.name + ".pub").write_text("ssh-ed25519 AAAAnew mice-test")
            return type("R", (), {"code": 0, "out": "", "ok": True})()
        if cmd[0] == "ssh":                                     # GitHub: exit 1 either way, the words tell
            self.ssh_calls += 1
            known = self.ssh_calls > self.accept_after and (self.accept_keys is None or any(k in text for k in self.accept_keys))
            return type("R", (), {"code": 1, "out": "Hi x! You've successfully authenticated" if known else "Permission denied (publickey).", "ok": False})()
        if "clone" in cmd and "https://" in text and any(p in text for p in self.private) and not (self.signin_works and (env or {}).get("GCM_INTERACTIVE") != "never"):
            return type("R", (), {"code": 1, "out": "fatal: Response status code does not indicate success: 401 (Unauthorized)", "ok": False})()
        for bad in self.fail:
            if bad in text:
                return type("R", (), {"code": 1, "out": "boom: " + bad, "ok": False})()
        c = self.ctx_box[0]
        out = ""
        if "clone" in cmd:                                     # a friend repo with its setup script
            dest = Path(cmd[-1])
            (dest / ".git").mkdir(parents=True)
            (dest / "scripts").mkdir()
            (dest / "scripts" / "setup-windows.ps1").write_text("x")
            (dest / "scripts" / "install-main.ps1").write_text("x")
            (dest / "scripts" / "setup-local.ps1").write_text("x")
            (dest / "scripts" / "start-studio.ps1").write_text("http://127.0.0.1:8121\nforeach ($port in 8121, 8123)\n")
            (dest / "START-WEB-APP.cmd").write_text("start http://127.0.0.1:8121/\n")
            (dest / "backend" / "src" / "photobooth" / "core").mkdir(parents=True, exist_ok=True)
            (dest / "backend" / "src" / "photobooth" / "core" / "instance_guard.py").write_text("PortPair(kiosk=8121, delivery=8123, ui=None)\n")
            (dest / "backend" / "scripts").mkdir(parents=True, exist_ok=True)
            (dest / "backend" / "scripts" / "manage_machine_user.py").write_text("x")
        elif "manage_machine_user.py" in text:
            out = "database: app.db\nmachine account 'robot-hub' created. Password (shown once):\nFAKE_ROBOT_PW_999\n"
        elif "rev-parse" in cmd:
            out = "8e5491c9952c0e4d642bc806e93cc53383a12df6" if "Photobooth-APOE" in text else "abc123"
        elif cmd[1:3] == ["-m", "venv"]:
            c.venv_python.parent.mkdir(parents=True, exist_ok=True)
            c.venv_python.write_text("py")
        elif cmd[-1] == "--version":
            out = self.node_version if "node" in cmd[0] else "ollama version 0.40"
        elif "fetch_speech.py" in text:
            out = "\n".join("ok " + n for n in cmd[2:])
        elif "-Mode" in cmd:
            out = "== setup ==\nadmin password: Xyz123abc\n"
        elif "init-env" in cmd and "--output" in cmd:
            Path(cmd[cmd.index("--output") + 1]).write_text("PHOTOBOOTH_INSTANCE=main\n")
        elif "install-main.ps1" in text and cwd:
            main_scripts = Path(cwd).parent.parent / "Main" / "app" / "scripts"
            main_scripts.mkdir(parents=True, exist_ok=True)
            (main_scripts / "run-main.ps1").write_text("x")
            out = "MAIN INSTALLED\n"
        if on_line:
            for l in out.splitlines():
                on_line(l)
        return type("R", (), {"code": 0, "out": out, "ok": True})()

    def spawn(self, cmd, cwd=None, env=None):
        self.cmds.append(["SPAWN"] + [str(c) for c in cmd])
        return object()

    def kill(self, proc):
        self.cmds.append(["KILL"])

    def start_detached(self, cmd, cwd=None, env=None):
        self.cmds.append(["DETACHED"] + [str(c) for c in cmd])


def verify_partner_start(t, setup, Installer, hub_srv, box):
    """The VM run of 2026-12-24: a slow first start must be waited for, a dead one must say why."""
    fine = hub_srv.partner_start

    def go(name, start, up_after):
        hub_srv.partner_start, hub_srv.partner_up_after, hub_srv.starts, hub_srv.asked_up = start, up_after, 0, 0
        try:
            ctx, _, _, out = setup(name, vendor="intel")
            return Installer(ctx).run(), out.getvalue(), hub_srv.starts
        finally:
            hub_srv.partner_start, hub_srv.partner_up_after = fine, 0

    code, said, starts = go("verify_slow", fine, 4)
    t.ok(code == 0 and starts >= 2, "a face app that needs a while to load is waited for, and asked again meanwhile", "%s %s %s" % (code, starts, said[-300:]))
    code, said, _ = go("verify_never", fine, 10 ** 6)
    t.ok(code == 1 and "did not answer within 3 s" in said, "a face app that never answers still fails the install, and says so", said[-400:])
    log = box / "mice_reconize_0.log"
    log.write_text("loading\nImportError: DLL load failed\n", encoding="utf-8")
    dead = {"ok": False, "watcher": "started", "watcherError": "", "reconize": {
        "ok": False, "log": str(log), "error": "the backend part of Reconize stopped on its own (exit 1) - see the log"}}
    code, said, starts = go("verify_dead", lambda n: fine if n == 1 else dead, 10 ** 6)
    t.ok(code == 1 and "stopped on its own (exit 1)" in said and "DLL load failed" in said and starts == 2,
         "a face app that died is reported at once with the last lines of its log", "%s %s" % (starts, said[-500:]))
    code, said, _ = go("verify_nowatch", {**fine, "ok": False, "watcherError": "the face helper is not on this PC"}, 0)
    t.ok(code == 1 and "the face helper is not on this PC" in said, "our own watcher not starting is said in its own words", said[-300:])


def booth_setup_ref(t, S, base_cfg):
    """Real git, no network: their setup runs from its tag, and both copies can be updated from main afterwards."""
    box = Path(tempfile.mkdtemp(prefix="qc_ref_"))

    def git(folder, *args, ok=True):
        r = subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-C", str(folder), *args],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        if ok and r.returncode:
            raise AssertionError("git %s: %s" % (" ".join(args), r.stderr))
        return r.stdout.strip()

    app = next(a for a in base_cfg["friendApps"] if a["id"] == "photobooth")
    ref = app["setupRef"]
    t.ok(app["setup"][-1] == ref, "Photobooth's setup script comes from the same tag it is told to install", repr(app["setup"][-2:]))
    theirs = box / "theirs"
    theirs.mkdir()
    git(theirs, "init", "-q", "-b", "main")
    (theirs / "layout.txt").write_text("Dummy")
    git(theirs, "add", "-A"), git(theirs, "commit", "-qm", "old layout"), git(theirs, "tag", "-a", ref, "-m", "x")
    (theirs / "layout.txt").write_text("Sandbox")
    git(theirs, "commit", "-qam", "new layout")
    source, main_app = box / "Dummy" / "app", box / "Main" / "app"
    source.parent.mkdir(), main_app.parent.mkdir()
    git(box, "clone", "-q", str(theirs), str(source))

    class Shell:                                            # the step's own git calls, really run
        def __init__(self):
            self.seen, self.setup_ok = "", True

        def __call__(self, cmd, cwd=None, env=None, **kw):
            r = subprocess.run([str(c) for c in cmd], cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
            return SimpleNamespace(ok=r.returncode == 0, code=r.returncode, out=r.stdout + (r.stderr if r.returncode else ""))
    step = S.FriendApps.__new__(S.FriendApps)
    step.sh = Shell()
    step.prepare_installed_booth = step.build_friend_frontend = lambda *a: None
    git(source, "checkout", "-q", "--detach", ref)
    t.eq((source / "layout.txt").read_text(), "Dummy", "their setup sees the layout its tag was written for")
    # what their install-main.ps1 does with the source it stands in
    git(box, "clone", "-q", "--no-checkout", "--no-hardlinks", "--origin", "dummy-remote", str(source), str(main_app))
    git(main_app, "checkout", "-q", "--force", "-B", "main", git(source, "rev-parse", "HEAD"))
    t.ok(not step.sh(["git", "-C", str(main_app), "pull", "--ff-only"]).ok, "a plain pull in that copy fails: its main follows nothing")
    t.eq(step.leave_setup_ref("git", source, None), "", "the source goes back to main")
    t.eq(git(source, "branch", "--show-current"), "main", "and stands on main")
    step.update_installed_booth(app, "git", main_app, None)
    t.eq((main_app / "layout.txt").read_text(), "Sandbox", "the installed copy reaches their main")
    (theirs / "layout.txt").write_text("newer")
    git(theirs, "commit", "-qam", "newer"), git(source, "pull", "-q", "--ff-only")
    step.update_installed_booth(app, "git", main_app, None)
    t.eq((main_app / "layout.txt").read_text(), "newer", "and the next update still works")
    git(source, "checkout", "-q", "--detach", ref)
    (source / "layout.txt").write_text("changed by hand")
    t.ok(step.leave_setup_ref("git", source, None) and (source / "layout.txt").read_text() == "changed by hand",
         "a file changed by hand is never thrown away to get back to main: it is reported")


def run(t):
    tools = str(F.CODE / "tools")
    sys.path.insert(0, tools)
    from installer import steps as S
    from installer.context import Context, Messenger, Options
    from installer.runner import Installer
    from installer.profiles import Profiles
    from installer.system import Chooser
    import registry

    base_cfg = registry.load(F.CODE / "config" / "install.json")
    texts = registry.load(F.CODE / "config" / "install_text.json")

    # ---- data files agree with the code -----------------------------------------------------------
    t.ok(set(base_cfg["steps"]) <= set(S.REGISTRY), "every step in config/install.json has a class", repr(set(base_cfg["steps"]) - set(S.REGISTRY)))
    t.ok(set(base_cfg["optionalSteps"]) <= set(base_cfg["steps"]), "optionalSteps are real steps")
    # MICE in capitals, and an older mice_system checkout still finds its own root (names compare without case)
    ps1 = (F.CODE / "install.ps1").read_text(encoding="utf-8")
    t.ok(base_cfg["defaultRoot"] == "C:\\MICE" and base_cfg["ourFolder"] == "MICE_system", "the install folders are in capitals",
         "%s %s" % (base_cfg["defaultRoot"], base_cfg["ourFolder"]))
    t.ok("'C:\\MICE'" in ps1 and "'MICE_system'" in ps1 and "Rename-Cased $Root" in ps1,
         "install.ps1 uses them and renames an older install", "")
    # ---- firewall rule for phones and other PCs (user 2026-12-19) -------------------------------------
    from installer import firewall as FW
    ports = FW.collect_ports(base_cfg, F.CODE, 8642)
    t.ok({8642, 8767, 8769, 8000, 5173, 8121, 8131, 8133, 8135} <= set(ports), "the firewall ports cover the hub, voice, faces, friend apps, Photobooth and APOE", repr(ports))
    apply_ps = FW.apply_script(ports)
    t.ok("-Profile Any" in apply_ps and "-Direction Inbound" in apply_ps and "-Action Allow" in apply_ps and "-Program" not in apply_ps,
         "the rule is inbound, allows every network profile and follows the port, not a program path", apply_ps)
    with tempfile.TemporaryDirectory() as fw_tmp:
        calls = []

        def fake(results):
            it = iter(results)
            return lambda cmd: (calls.append(cmd[:3]), type("R", (), {"ok": next(it), "code": 0})())[1]
        t.eq(FW.ensure(fake([True]), fw_tmp, ports, admin=False), "have", "a rule that is already right asks nothing and runs nothing elevated")
        calls.clear()
        t.eq(FW.ensure(fake([False, True, True]), fw_tmp, ports, admin=True), "done", "an administrator applies the rule directly")
        t.ok(not any("-Verb" in " ".join(c) for c in calls), "no Allow popup when already administrator")
        t.eq(FW.ensure(lambda cmd: type("R", (), {"ok": "fw_check" in " ".join(cmd), "code": 0})(), fw_tmp, ports, admin=True), "have",
             "the check script is what decides")
        seen = []
        res = FW.ensure(lambda cmd: (seen.append(" ".join(cmd)), type("R", (), {"ok": False, "code": 9})())[1], fw_tmp, ports, admin=False)
        t.eq(res, "declined", "saying No to the Windows popup is reported as declined")
        t.ok(any("-Verb RunAs" in s and "-WindowStyle Hidden" in s for s in seen), "a normal user gets the Windows Allow popup, with no extra window", repr(seen[-1:]))
    t.ok("firewall" in base_cfg["steps"] and "MICE-LAN" in ps1 and "MICE-LAN" in (F.CODE / "uninstall.ps1").read_text(encoding="utf-8"),
         "the firewall step runs, install.ps1 asks the one popup upfront and uninstall removes the rule")
    sys.path.insert(0, str(F.CODE / "tools"))
    import install_MICE
    from unittest.mock import patch
    with tempfile.TemporaryDirectory() as work:
        old_tree = Path(work) / "mice_system"
        (old_tree / "config").mkdir(parents=True)
        for name in ("install.json", "install_text.json"):
            shutil.copy(F.CODE / "config" / name, old_tree / "config" / name)
        for extra in (F.CODE / "config").glob("*.json"):
            shutil.copy(extra, old_tree / "config" / extra.name)
        with patch.object(install_MICE, "CODE", old_tree):
            t.eq(str(install_MICE.build([]).root), str(Path(work)), "an old-case folder keeps its own root")
    t.ok(set(texts["th"]) == set(texts["en"]), "Thai and English words have the same keys", repr(set(texts["th"]) ^ set(texts["en"])))
    src = (F.CODE / "tools" / "installer" / "steps.py").read_text(encoding="utf-8") + \
        (F.CODE / "tools" / "installer" / "runner.py").read_text(encoding="utf-8")
    used = set(re.findall(r'(?:Abort|Skip|say|warn|both)\(\s*"([a-z_\-]+)"', src)) | {"step_" + n for n in base_cfg["steps"]} | \
        set(re.findall(r'"(hw_plan_[a-z\-]+|sum_[a-z]+|st_[a-z]+)"', src))
    used |= {"hw_plan_" + x for x in ("gpu", "gpu-other", "igpu", "apu", "cpu")} | {"st_ok", "st_have", "st_skip", "st_warn", "st_fail"}
    used.discard("hw_plan_")
    t.ok(not (used - set(texts["th"])), "every message the code uses has words", repr(used - set(texts["th"])))
    t.ok(not any(re.search("[\u0e00-\u0e7f]", v) for k, v in texts["en"].items()), "English words contain no Thai")
    t.ok(all(re.search("[\u0e00-\u0e7f]", v) for k, v in texts["th"].items() if k.startswith(("step_", "no_", "sum_ok"))),
         "Thai words are Thai")
    voice = registry.load(F.CODE / "config" / "voice_providers.json")
    want = {m["tag"] for m in base_cfg["ollama"]["models"]}
    t.ok("typhoon25-4b" in want and "typhoon25-4b" in json.dumps(voice), "the model the installer pulls is the one the voice app asks for")
    t.ok("Thaweewat/whisper-th-medium-ct2" in base_cfg["speech"]["models"] and "Thaweewat/whisper-th-medium-ct2" in json.dumps(voice),
         "the Thai hearing model the voice app uses is downloaded ahead of time")

    booth_setup_ref(t, S, base_cfg)

    # ---- the bootstrap script ---------------------------------------------------------------------------
    ps = (F.CODE / "install.ps1").read_bytes()
    t.ok(all(b < 128 for b in ps), "install.ps1 is ASCII only (Thai is \\u escapes) so it survives irm | iex")
    text = ps.decode("ascii")
    t.ok(text.count("{") == text.count("}") and text.count("(") == text.count(")"), "install.ps1 braces and brackets balance")
    cmd = re.search(r"#\s+(irm \S+ \| iex)", text)
    t.ok(bool(cmd), "install.ps1 documents its one command")
    doc = (F.CODE / "docs" / "INSTALL.md").read_text(encoding="utf-8")
    t.ok(cmd and cmd.group(1) in doc, "docs/INSTALL.md shows the same command as install.ps1", cmd.group(1) if cmd else "")
    t.ok(not re.search(r"ghp_|github_pat_|password\s*=\s*['\"][^'\"]{3}|api[_-]?key\s*=", text, re.I), "no key or password in the public script")
    # found on the user's PC 2026-12-01: Windows PowerShell 5.1 strips double quotes from an argument it passes to a
    # program, so  python -c 'print("%d" % x)'  became a SyntaxError and a Python that was there was "not found"
    bad_c = [l.strip() for l in text.splitlines() if re.search(r"\s-c\s+'[^']*\"", l)]
    t.ok(not bad_c, "install.ps1 never puts a double quote inside a python -c argument (PowerShell 5.1 strips it)", repr(bad_c))
    t.ok("ErrorActionPreference" in text and "catch" in text and "$M['fail']" not in text, "failures print a plain message, not a red stack")

    # ---- full runs on fakes -------------------------------------------------------------------------------------
    box = Path(tempfile.mkdtemp(prefix="qc_inst_"))
    servers = FakeServer(), FakeServer()
    ollama_srv, hub_srv = servers

    def setup(name, vendor="none", vram=0.0, down=(), fail=(), diskGB=None, opt=None, chooser=None, cpu="Test CPU", extra=(), npu=False):
        root = box / name
        ours = root / "MICE_system"
        (ours / "tools").mkdir(parents=True)
        shutil.copy(str(F.CODE / "requirements.txt"), str(ours / "requirements.txt"))
        for n in ("ollama_serve.py", "add_app.py"):
            shutil.copy(str(F.CODE / "tools" / n), str(ours / "tools" / n))
        cfg = json.loads(json.dumps(base_cfg))
        cfg["ollama"]["host"] = "127.0.0.1:%d" % ollama_srv.port
        cfg["friendGit"]["retrySeconds"] = 0
        if "verify" in cfg and "facesWatcher" in cfg["verify"]:
            cfg["verify"]["facesWatcher"]["healthUrl"] = "http://127.0.0.1:%d/health" % hub_srv.port
            cfg["verify"]["facesWatcher"].update(waitSeconds=2, partnerWaitSeconds=3, retrySeconds=0.3)
        if diskGB is not None:
            cfg["diskGB"]["base"] = diskGB
        out = io.StringIO()
        box_ctx = [None]
        runner = FakeRunner(box_ctx, fail)
        say = Messenger("th", out=out)
        dl = FakeDownloader()
        o = Options(**{"hub_port": hub_srv.port, "allow_non_windows": True, **(opt or {})})
        ctx = Context(root, cfg, o, say, runner, dl, FakeNet(down), FakeHardware(vendor, cpu=cpu, vram=vram, extra=extra, npu=npu), python="/usr/bin/python3",
                      is_windows=False, chooser=chooser)
        box_ctx[0] = ctx
        ollama_srv.models = []
        return ctx, runner, dl, out

    which = lambda n: "/usr/bin/" + n if n in ("git",) else None     # noqa: E731
    with mock.patch.object(S.shutil, "which", which), mock.patch.object(S.shutil, "disk_usage", ROOMY_DISK):
        # Intel-only laptop: CPU/iGPU path
        ctx, runner, dl, out = setup("intel", vendor="intel")
        ollama_srv.models = []
        code = Installer(ctx).run()
        said = out.getvalue()
        t.ok(code == 0, "a fresh install on an Intel-only PC finishes", said[-600:])
        reqs = (ctx.local / "install_requirements.txt").read_text(encoding="utf-8")
        t.ok("faster-whisper" in reqs and "torch" not in reqs.lower().replace("pytorch", "") and "transformers" not in reqs
             and "nvidia-cublas" not in reqs, "Python packages: voice yes, torch and CUDA libraries no", reqs)
        t.ok(json.loads((ctx.local / "local_ai.json").read_text())["modelsDir"].startswith(str(ctx.ours)),
             "the models folder is this PC's own (.local/local_ai.json), not a D: drive")
        t.ok("igpu" in json.dumps(json.loads((ctx.local / "install_hardware.json").read_text())), "the hardware choice is saved")
        flat = [" ".join(c) for c in runner.cmds]
        t.ok(any("pull hf.co/typhoon-ai/typhoon2.5-qwen3-4b-gguf" in c for c in flat) and any(" create typhoon25-4b -f " in c for c in flat),
             "the Thai model is pulled and tagged typhoon25-4b")
        mf = (ctx.local / "tmp" / "typhoon25-4b.Modelfile").read_text(encoding="utf-8")
        t.ok(mf.startswith("FROM hf.co/typhoon-ai/") and "<|im_start|>" in mf and "PARAMETER temperature 0" in mf and "num_ctx 2048" in mf,
             "it gets the same plain chat template and settings as the PC the voice app was tuned on", mf)
        t.ok(any("fetch_speech.py" in c and "Thaweewat" in c for c in flat), "the Thai hearing model is fetched ahead of time")
        t.ok(any("-Mode cpu" in c for c in flat), "Reconize is set up in CPU mode without an NVIDIA card")
        t.ok("MICE พร้อมแล้ว" in said or "MICE เปิดอยู่แล้ว" in said, "the hub is reported running", said[-500:])
        t.ok((ctx.local / "reconize_first_login.txt").exists() and "Xyz123abc" in (ctx.local / "reconize_first_login.txt").read_text(),
             "the first admin password Reconize prints is saved for the user")
        pb_idx = next((i for i, c in enumerate(flat) if "install-main.ps1" in c), None)
        pb_pw = (runner.stdins[pb_idx] or "").strip() if pb_idx is not None else ""
        t.ok(pb_idx is not None and not pb_pw and "-AdminPasswordStdin" not in flat[pb_idx],
             "Photobooth gets no generated password: its script sets the factory login admin / admin123 itself", repr((pb_idx, pb_pw)))
        ref = next(a["setupRef"] for a in base_cfg["friendApps"] if a["id"] == "photobooth")
        out_i = next((i for i, c in enumerate(flat) if "checkout --detach " + ref in c), -1)
        back_i = next((i for i, c in enumerate(flat) if "switch main" in c and i > out_i), -1)
        t.ok(0 <= out_i < (pb_idx or 0) < back_i, "Photobooth: tag checked out, their setup, then back to main", repr((out_i, pb_idx, back_i)))
        t.ok(any("Photobooth" in c and "--depth" not in c for c in flat if "clone" in c),
             "Photobooth is cloned with full tags so -Release finds its annotated tag")
        t.ok((ctx.root / "Photobooth" / "Dummy" / "tools" / "node24").is_dir(),
             "Photobooth gets a plain Node 24 copy at Dummy/tools/node24")
        t.ok(any("add_app.py" in c and "Main" in c and "Photobooth" in c and "Dummy" not in c for c in flat),
             "Photobooth registers Main/app (not Dummy/app) with the hub", "\n".join(c for c in flat if "add_app.py" in c))
        t.ok("ติดตั้งเสร็จแล้ว" in said or "ติดตั้งเสร็จ แต่" in said, "the summary says it is finished", said[-400:])
        t.ok(flat.index(next(c for c in flat if "-m venv" in c)) < flat.index(next(c for c in flat if "pull " in c)),
             "the Python space is made before the model is pulled (steps run in order)")

        # run it again: nothing is downloaded or installed twice
        n_before, f_before = len(runner.cmds), len(dl.fetched)
        ollama_srv.models = ["typhoon25-4b"]
        ctx2 = ctx
        out2 = io.StringIO()
        ctx2.say.out = out2
        code2 = Installer(ctx2).run()
        flat2 = [" ".join(c) for c in runner.cmds[n_before:]]
        t.ok(code2 == 0, "running the installer again finishes", out2.getvalue()[-500:])
        t.ok(len(dl.fetched) == f_before, "second run: nothing is downloaded again")
        t.ok("skipped" not in out2.getvalue().lower() and "ข้าม" not in out2.getvalue().split("====")[-1],
             "a step that was already installed is shown as 'already installed (checked)', never as 'skipped' (it read as 'not done', user 2026-12-02)", out2.getvalue()[-700:])
        t.ok(any(l.split()[0] in ("python_env", "node") and "ตรวจแล้ว" in l for l in out2.getvalue().splitlines()[-25:] if l.split()),
             "the summary lists the finished steps as already installed and checked", out2.getvalue()[-700:])
        t.ok(not any(" pull hf.co" in c or " create " in c or "pip install" in c and "-r" in c or "npm ci" in c or "-Mode" in c or "install-main.ps1" in c for c in flat2),
             "second run: no model pulled, no packages reinstalled, no friend setup repeated for the same version", "\n".join(flat2))

        # NVIDIA: GPU libraries for Whisper, Reconize in GPU mode
        ctx, runner, dl, out = setup("nvidia", vendor="nvidia", vram=12.0)
        code = Installer(ctx).run()
        reqs = (ctx.local / "install_requirements.txt").read_text(encoding="utf-8")
        t.ok(code == 0 and "nvidia-cublas-cu12" in reqs and "nvidia-cudnn-cu12" in reqs, "NVIDIA: the CUDA libraries for Whisper are added", out.getvalue()[-300:])
        t.ok(any("-Mode gpu" in " ".join(c) for c in runner.cmds), "NVIDIA: Reconize is set up in GPU mode")
        ctx, runner, dl, out = setup("smallnv", vendor="nvidia", vram=2.0)
        Installer(ctx).run()
        t.ok(json.loads((ctx.local / "install_hardware.json").read_text())["tier"] == "cpu",
             "an NVIDIA card with under 4 GB counts as CPU-only")
        ctx, runner, dl, out = setup("amd", vendor="amd")
        Installer(ctx).run()
        t.ok(any("rocm" in u for u in dl.fetched), "AMD: the ROCm Ollama pack is added")

        # ---- kinds of PC (user 2026-12-02): the person can choose; only what that kind needs is installed -------------
        profs = registry.load(F.CODE / "config" / "install_profiles.json")["profiles"]
        ids = [p["id"] for p in profs]
        t.ok(ids == ["nvidia", "amd", "intel-nuc", "amd-apu", "cpu"] and len(set(ids)) == len(ids), "the kinds of PC are nvidia, amd, intel-nuc, amd-apu, cpu", repr(ids))
        t.ok(all(all(texts[l].get("profile_%s_%s" % (i, k)) for l in ("th", "en") for k in ("name", "for", "gets")) for i in ids),
             "every kind of PC has its name, who it is for and what it installs in Thai and English")
        t.ok(all(p["ollamaPacks"][0] in base_cfg["downloads"] and set(p["ollamaPacks"]) <= set(base_cfg["downloads"]) and p["diskKey"] in base_cfg["diskGB"]
                 for p in profs), "every kind of PC names downloads and a disk size that exist in config/install.json")
        pf = Profiles(F.CODE, box / "none.json")
        t.ok([pf.suggest("nvidia", "gpu"), pf.suggest("amd", "gpu-other"), pf.suggest("intel", "igpu"), pf.suggest("amd", "apu"), pf.suggest("none", "cpu"),
              pf.suggest("nvidia", "cpu")] == ["nvidia", "amd", "intel-nuc", "amd-apu", "cpu", "cpu"],
             "the detected hardware suggests the matching kind (a small NVIDIA card suggests cpu)")
        t.ok(pf.get("amd").get("untested") and pf.get("amd-apu").get("untested") and not pf.get("nvidia").get("untested"),
             "both AMD kinds are marked as not tested on real hardware")

        class Asker:
            """A person at the keyboard: answers `idx` (None = just Enter) and remembers what was shown."""
            def __init__(self, idx=None, interactive=True):
                self.idx, self.asked, self.is_tty = idx, [], interactive

            def interactive(self):
                return self.is_tty

            def pick(self, count, default, seconds):
                self.asked.append((count, default, seconds))
                return default if self.idx is None else self.idx

        # NVIDIA PC, the person chooses 'cpu': no CUDA libraries, Reconize on the processor
        asker = Asker(idx=4)
        ctx, runner, dl, out = setup("nv_cpu", vendor="nvidia", vram=12.0, chooser=asker)
        code = Installer(ctx).run()
        said = out.getvalue()
        reqs = (ctx.local / "install_requirements.txt").read_text(encoding="utf-8")
        t.ok(code == 0 and asker.asked == [(5, 0, 60)] and "nvidia-cublas" not in reqs and any("-Mode cpu" in " ".join(c) for c in runner.cmds)
             and not any("-Mode gpu" in " ".join(c) for c in runner.cmds), "an NVIDIA PC where the person chose CPU-only gets none of the CUDA pieces", said[-500:])
        t.ok(all(x in said for x in ("1. NVIDIA", "2. AMD", "3. Intel", "4. AMD", "5. ")) and "แนะนำสำหรับเครื่องนี้" in said.split("2. AMD")[0].split("1. NVIDIA")[1],
             "the menu lists the five kinds and marks the suggested one", said[:900])
        t.ok(json.loads((ctx.local / "install_profile.json").read_text())["id"] == "cpu", "the choice is saved")
        # run again: nobody is asked, last time's choice is used and said
        asker2 = Asker(idx=0)
        ctx.chooser = asker2
        ctx.say.out = io.StringIO()
        Installer(ctx).run()
        t.ok(not asker2.asked and "เลือกไว้ครั้งก่อน" in ctx.say.out.getvalue(), "the second run does not ask again and says it uses the saved choice", ctx.say.out.getvalue()[:400])
        # --ask-profile shows the menu again and the new choice wins
        ctx3 = ctx
        ctx3.profile = None
        ctx3.opt.ask_profile = True
        asker3 = Asker(idx=0)
        ctx3.chooser = asker3
        ctx3.say.out = io.StringIO()
        Installer(ctx3).run()
        t.ok(len(asker3.asked) == 1 and json.loads((ctx3.local / "install_profile.json").read_text())["id"] == "nvidia",
             "--ask-profile asks again and the new choice is saved")

        # nobody at the keyboard (a pipe, a scheduled task): the suggestion is taken, nothing is asked
        asker4 = Asker(interactive=False)
        ctx, runner, dl, out = setup("nobody", vendor="intel", chooser=asker4)
        code = Installer(ctx).run()
        reqs = (ctx.local / "install_requirements.txt").read_text(encoding="utf-8")
        t.ok(code == 0 and not asker4.asked and "openvino==" in reqs and "openvino-genai" in reqs and "nvidia-cublas" not in reqs
             and json.loads((ctx.local / "install_profile.json").read_text())["id"] == "intel-nuc",
             "with nobody to ask, an Intel-only PC gets the Intel NUC kind (OpenVINO, no CUDA)", reqs)
        ctx, runner, dl, out = setup("cpuonly", vendor="none")
        Installer(ctx).run()
        reqs = (ctx.local / "install_requirements.txt").read_text(encoding="utf-8")
        t.ok("openvino" not in reqs and "nvidia" not in reqs, "the processor-only kind installs nothing extra", reqs)

        # ---- the processor and the graphics card are separate (user 2026-12-04): every combination gets its own runtime ----
        def combo(name, **kw):
            ctx, runner, dl, out = setup(name, **kw)
            code = Installer(ctx).run()
            reqs = (ctx.local / "install_requirements.txt").read_text(encoding="utf-8")
            saved = json.loads((ctx.local / "install_hardware.json").read_text())
            return ctx, code, reqs, saved, dl, out.getvalue()
        ULTRA, RYZEN = "Intel(R) Core(TM) Ultra 9 275HX", "AMD Ryzen 7 8840U w/ Radeon 780M Graphics"
        ctx, code, reqs, saved, dl, said = combo("c_intel_nv", vendor="nvidia", vram=12.0, cpu=ULTRA, extra=[("intel", True)], npu=True)
        t.ok(code == 0 and saved["profile"] == "nvidia" and saved["layers"] == ["intel-openvino"] and "nvidia-cublas" in reqs and "openvino==" in reqs
             and saved["kinds"]["cpuVendor"] == "intel" and saved["kinds"]["dgpu"] == "nvidia" and saved["kinds"]["igpu"] == "intel",
             "Intel Core Ultra + NVIDIA card: CUDA for the card AND OpenVINO for the Intel graphics and NPU", reqs + said[-300:])
        t.ok("OpenVINO" in said and "การ์ดจอแยก = NVIDIA" in said, "the install says the processor and the graphics were looked at apart", said[:800])
        t.ok("openvino" in " ".join((ctx.current_profile() or {}).get("runtimes", [])) and ctx.current_profile()["layers"] == ["intel-openvino"],
             "a later run that only re-does one step (no choosing) still gets the processor's layer")
        ctx, code, reqs, saved, dl, said = combo("c_amd_nv", vendor="nvidia", vram=12.0, cpu="AMD Ryzen 9 7945HX", extra=[("amd", True)])
        t.ok(code == 0 and saved["profile"] == "nvidia" and saved["layers"] == [] and "nvidia-cublas" in reqs and "openvino" not in reqs
             and saved["kinds"]["cpuVendor"] == "amd", "AMD processor + NVIDIA card: CUDA only, nothing Intel", reqs)
        ctx, code, reqs, saved, dl, said = combo("c_intel_amd", vendor="amd", cpu="Intel(R) Core(TM) i7-13700K", extra=[("intel", True)])
        t.ok(code == 0 and saved["profile"] == "amd" and any("rocm" in u for u in dl.fetched) and "openvino==" in reqs and "nvidia" not in reqs,
             "Intel processor + Radeon card: the AMD files for the card and OpenVINO for the Intel graphics", reqs)
        ctx, code, reqs, saved, dl, said = combo("c_amd_only", vendor="amd", cpu="AMD Ryzen 5 5600")
        t.ok(code == 0 and saved["profile"] == "amd" and any("rocm" in u for u in dl.fetched) and "openvino" not in reqs and "nvidia" not in reqs,
             "AMD processor + Radeon card (all AMD): the AMD files, nothing Intel or NVIDIA", reqs)
        ctx, code, reqs, saved, dl, said = combo("c_apu", vendor="none", cpu=RYZEN, extra=[("amd", True)])
        t.ok(code == 0 and saved["profile"] == "amd-apu" and saved["tier"] == "apu" and not any("rocm" in u for u in dl.fetched)
             and "openvino" not in reqs and "ยังไม่ได้ทดสอบกับเครื่องจริง" in said and saved["kinds"]["cpuAiChip"],
             "AMD Ryzen with built-in Radeon graphics only: its own kind, no ROCm, plainly 'not tested', the Ryzen AI chip noted", said[-500:])
        ctx, code, reqs, saved, dl, said = combo("c_amd_cpu", vendor="none", cpu="AMD Ryzen 5 5600X")
        t.ok(code == 0 and saved["profile"] == "cpu" and "openvino" not in reqs, "AMD processor with no graphics: the processor-only kind")
        ctx, code, reqs, saved, dl, said = combo("c_nuc", vendor="none", cpu=ULTRA, extra=[("intel", True)], npu=True)
        t.ok(code == 0 and saved["profile"] == "intel-nuc" and saved["layers"] == [] and reqs.count("openvino==") == 1,
             "Intel with built-in graphics and an NPU and no card: the NUC kind, OpenVINO once (no layer on itself)", reqs)
        ctx, code, reqs, saved, dl, said = combo("c_smallnv", vendor="nvidia", vram=2.0, cpu="Intel(R) Core(TM) i7-1165G7", extra=[("intel", True)])
        t.ok(saved["profile"] == "intel-nuc" and "nvidia-cublas" not in reqs,
             "a card under 4 GB is not used, and the Intel built-in graphics next to it is", reqs)

        # the flag: --profile amd on a PC with no card; says it is untested, warns about the card, takes the AMD files
        ctx, runner, dl, out = setup("flagamd", vendor="none", opt={"profile": "amd"}, chooser=Asker(idx=0))
        code = Installer(ctx).run()
        said = out.getvalue()
        t.ok(code == 0 and any("rocm" in u for u in dl.fetched) and said.count("ยังไม่ได้ทดสอบกับเครื่องจริง") >= 2 and "ไม่พบการ์ดจอ" in said,
             "--profile amd: the ROCm files, a plain 'not tested on real hardware' (twice: when chosen and in the summary), and a note that no AMD card shows", said[-700:])
        ctx, runner, dl, out = setup("autoprof", vendor="nvidia", vram=8.0, opt={"profile": "auto"}, chooser=Asker(idx=4))
        Installer(ctx).run()
        t.ok(json.loads((ctx.local / "install_profile.json").read_text())["id"] == "nvidia", "--profile auto takes the suggestion and does not ask")
        ctx, runner, dl, out = setup("badprof", vendor="nvidia", vram=8.0, opt={"profile": "quantum"})
        code = Installer(ctx).run()
        t.ok(code == 1 and "quantum" in out.getvalue() and "intel-nuc" in out.getvalue() and not runner.cmds and not dl.fetched,
             "an unknown kind of PC stops at once, names the real ones, and installs nothing", out.getvalue()[-400:])

        # the person's answer is read with a time limit; no answer takes the suggestion
        ch = Chooser()
        keys = iter(list("7\n") + list("2\n"))
        with mock.patch.object(ch, "_key", lambda wait: next(keys)):
            t.ok(ch.pick(4, 0, 30) == 1, "a wrong number asks again; a right one is taken")
        with mock.patch.object(ch, "_key", lambda wait: None):
            t.ok(ch.pick(4, 2, 0) == 2, "no answer in time takes the suggestion")

        # the hardware thread's file wins over ours for what the hardware needs (one source), ids it lacks are left alone
        tmp = Path(tempfile.mkdtemp(prefix="qc_prof_"))
        (tmp / "config").mkdir()
        shutil.copy(str(F.CODE / "config" / "install_profiles.json"), str(tmp / "config" / "install_profiles.json"))
        (tmp / "config" / "hardware_profiles.json").write_text(json.dumps(
            {"profiles": [{"id": "intel-nuc", "pipExtras": ["openvino==9.9"], "runtimes": ["openvino", "x"]}, {"id": "nope", "pipExtras": ["z"]}]}), encoding="utf-8")
        merged = Profiles(tmp, tmp / "p.json")
        t.ok(merged.get("intel-nuc")["pipExtras"] == ["openvino==9.9"] and merged.get("intel-nuc")["ollamaPacks"] == ["ollama"]
             and merged.get("cpu")["pipExtras"] == [] and merged.ids() == ids,
             "config/hardware_profiles.json overrides pipExtras/runtimes per id; the installer keeps its own packaging; unknown ids are ignored")
        # the real file's shape (a dict by id, its own match tiers 'any'/'integrated'/'none'): the suggestion must still work
        (tmp / "config" / "hardware_profiles.json").write_text(json.dumps({
            "nvidia": {"id": "nvidia", "match": {"vendor": "nvidia", "tier": "any"}, "pipExtras": ["x"]},
            "intel-nuc": {"id": "intel-nuc", "match": {"vendor": "intel", "tier": "integrated"}},
            "cpu": {"id": "cpu", "match": {"vendor": "none", "tier": "none"}}}), encoding="utf-8")
        merged = Profiles(tmp, tmp / "p.json")
        t.ok([merged.suggest("nvidia", "gpu"), merged.suggest("intel", "igpu"), merged.suggest("none", "cpu")] == ["nvidia", "intel-nuc", "cpu"]
             and merged.get("nvidia")["pipExtras"] == ["x"],
             "a hardware file keyed by id with its own match tiers still merges, and the suggestion still picks the right kind")
        shutil.rmtree(str(tmp), ignore_errors=True)

        # no internet: a clear message in BOTH languages, nothing touched
        ctx, runner, dl, out = setup("offline", down=["*"])
        code = Installer(ctx).run()
        said = out.getvalue()
        t.ok(code == 1, "no internet: the install stops")
        t.ok("ไม่มีอินเทอร์เน็ต" in said and "no internet" in said.lower(), "no internet: the message is in Thai and English", said[-500:])
        t.ok(not runner.cmds and not dl.fetched and not (ctx.local / "venv").exists(), "no internet: nothing was run, downloaded or created")
        ctx, runner, dl, out = setup("blocked", down=["huggingface"])
        code = Installer(ctx).run()
        t.ok(code == 1 and "huggingface.co" in out.getvalue() and not runner.cmds, "one site blocked: it is named", out.getvalue()[-400:])

        # disk too small
        ctx, runner, dl, out = setup("tiny", diskGB=10 ** 9)
        code = Installer(ctx).run()
        t.ok(code == 1 and "GB" in out.getvalue() and not runner.cmds, "too little disk: stops before downloading anything", out.getvalue()[-300:])
        ended = [ln for ln in Installer(ctx).log_file.read_text(encoding="utf-8").splitlines() if "=== install ended" in ln]
        t.ok(len(ended) == 1 and "code 1 | hardware: Not enough disk" in ended[0] and ended[0].endswith("==="), "the log's last line says how the run ended and why", repr(ended))

        # a second run asks only for what is still missing (the test PC of 2026-12-24 had 11 GB of the 26 already and was refused)
        ctx, runner, dl, out = setup("rerun")
        step, whole = S.HardwareStep(ctx), {"diskKey": "ollamaCpu", "approxGB": 0}
        with mock.patch.dict(os.environ, {"HF_HOME": str(box / "rerun_hf")}):
            all_gb = step.need_gb(whole)

            real_lstat, sizes = os.lstat, {}

            def put(folder, gb):
                Path(folder).mkdir(parents=True, exist_ok=True)
                (Path(folder) / "big.bin").write_bytes(b"x")
                sizes[os.path.join(str(folder), "big.bin")] = gb * 1024 ** 3

            def lstat(path, *a, **k):
                got = real_lstat(path, *a, **k)
                return SimpleNamespace(st_size=sizes[str(path)], st_mode=got.st_mode) if str(path) in sizes else got

            with mock.patch.object(S.os, "lstat", lstat):
                put(ctx.venv / "Lib", 4)
                t.ok(abs(all_gb - step.need_gb(whole) - 4) < 0.01, "a second run takes off what the first one already put there", repr((all_gb, step.need_gb(whole))))
                put(ctx.venv / "Lib", 500)
                put(ctx.root / "my videos", 900)
                t.ok(abs(all_gb - step.need_gb(whole) - base_cfg["diskGB"]["base"]) < 0.01, "a part never counts for more than its own size, and a person's own files count for nothing",
                     repr((all_gb, step.need_gb(whole))))
                put(box / "rerun_hf" / "hub" / "models--Systran--faster-whisper-medium", 1)
                put(box / "rerun_hf" / "hub" / "models--somebody--other-model", 90)
                t.ok(abs(all_gb - step.need_gb(whole) - base_cfg["diskGB"]["base"] - 1) < 0.01, "our hearing models count, other programs' models do not", repr(step.need_gb(whole)))
                for gb, folders in step.disk_parts(whole):
                    put(Path(folders[0]), 99)
                t.eq(step.need_gb(whole), base_cfg["diskGB"]["rerunMin"], "with everything there it still wants a little free space")

        # a friend app that cannot be cloned must not stop the install, and must not wait on a hidden sign-in (NUC 2026-12-02)
        ctx, runner, dl, out = setup("privatefriend", fail=(" clone ",))
        code = Installer(ctx).run()
        said = out.getvalue()
        clones = [(c, e) for c, e in zip(runner.cmds, runner.envs) if "clone" in c]
        t.ok(code == 0 and len(clones) == len(base_cfg["friendApps"]) * base_cfg["friendGit"]["tries"] and "Reconize" in said and "All-Jao" in said and "Photobooth" in said,
             "a friend repo that cannot be cloned is tried a few times, then skipped and named; the hub still installs", said[-500:])
        t.ok(all(e.get("GIT_TERMINAL_PROMPT") == "0" and e.get("GCM_INTERACTIVE") == "never" for _, e in clones),
             "a clone never waits for a sign-in prompt or window nobody sees (the NUC waited 18 minutes)")
        t.ok(all(any(a.startswith("http.lowSpeedTime=") for a in c) for c, _ in clones), "a stalled link ends a clone after seconds, not 15 minutes")
        t.ok("git clone https://github.com/ChocolateOwO/Face_Regonize.git" in said, "the message tells how to sign in once by cloning it yourself", said[-900:])
        t.ok(not any("add_app.py" in " ".join(c) for c in runner.cmds), "an app that was not installed is not added to the hub")
        # a private repo (401): public apps first, then THIS PC makes its own SSH key; the person's own key is never used (user 2026-12-02)
        class Chooser2:
            def __init__(self, yes):
                self.yes = yes

            def interactive(self):
                return self.yes

            def pick(self, count, default, seconds):          # the kind-of-PC menu: Enter takes the suggestion
                return default

        def private_run(name, yes=True, signin=True, accept_after=2, wait=5, preexisting=False, own=None, accept_keys=None):
            home = Path(tempfile.mkdtemp(prefix="qc_home_"))
            if preexisting:
                (home / ".ssh").mkdir()
                (home / ".ssh" / "id_ed25519_mice").write_text("PRIVATE-KEEP")
                (home / ".ssh" / "id_ed25519_mice.pub").write_text("ssh-ed25519 AAAAold mice-old")
            if own:                                            # the person copied their own key here (USB stick)
                (home / ".ssh").mkdir(exist_ok=True)
                (home / ".ssh" / own).write_text("THEIR-PRIVATE-KEY")
                (home / ".ssh" / (own + ".pub")).write_text("ssh-ed25519 AAAAtheirs me")
            with mock.patch.dict(os.environ, {"USERPROFILE": str(home)}):
                ctx, runner, dl, out = setup(name, chooser=Chooser2(yes), opt={"signin": signin})
                runner.private, runner.accept_after, runner.accept_keys = ("All-Jao",), accept_after, accept_keys
                ctx.config["friendGit"]["ssh"].update(pollSeconds=0, waitSeconds=wait)
                code = Installer(ctx).run()
            return code, runner, out.getvalue(), home

        code, runner, said, home = private_run("sshkey")
        sshclone = [c for c in runner.cmds if "clone" in c and "git@github.com:Kittifirst/All-Jao-Games.git" in c]
        t.ok(code == 0 and len(sshclone) == 1 and any(a.startswith("core.sshCommand=") and "id_ed25519_mice" in a for a in sshclone[0]),
             "a private repo: this PC makes its own key, waits until GitHub accepts it, then clones over SSH and keeps the key in the repo config", said[-500:])
        t.ok(sum(1 for c in runner.cmds if c[0] == "ssh-keygen") == 1 and (home / ".ssh" / "id_ed25519_mice.pub").exists(),
             "exactly one new key is made, in its own file")
        t.ok("https://github.com/settings/ssh/new" in said and "ssh-ed25519 AAAAnew" in said,
             "the person is shown the public key and the GitHub page where it is added", said[-600:])
        https = [e for c, e in zip(runner.cmds, runner.envs) if "clone" in c and "All-Jao" in " ".join(c) and "https://" in " ".join(c)]
        t.ok(len(https) == 2 and https[0].get("GCM_INTERACTIVE") == "never" and https[1].get("GCM_INTERACTIVE") == "always",
             "a 401 is not retried over https: one try that never prompts, then ONE sign-in clone that may open the browser", repr([e.get("GCM_INTERACTIVE") for e in https]))
        code, runner, said, home = private_run("sshkeep", preexisting=True, accept_after=0)
        t.ok(not any(c[0] == "ssh-keygen" for c in runner.cmds) and (home / ".ssh" / "id_ed25519_mice").read_text() == "PRIVATE-KEEP"
             and "settings/ssh/new" not in said, "a key made on an earlier run is reused and never overwritten; no second sign-up")
        # the person's own key copied to this PC: used as it is, no new key, no sign-up page; it is never read into the log
        code, runner, said, home = private_run("sshown", own="id_ed25519", accept_after=0, accept_keys=("id_ed25519",))
        sshclone = [c for c in runner.cmds if "clone" in c and "git@github.com:Kittifirst/All-Jao-Games.git" in c]
        t.ok(code == 0 and len(sshclone) == 1 and any(a.startswith("core.sshCommand=") and "id_ed25519" in a and "_mice" not in a for a in sshclone[0])
             and not any(c[0] == "ssh-keygen" for c in runner.cmds) and "settings/ssh/new" not in said and "THEIR-PRIVATE-KEY" not in said
             and (home / ".ssh" / "id_ed25519").read_text() == "THEIR-PRIVATE-KEY",
             "a key the person copied to ~/.ssh is used as it is: no new key, no sign-up page, never printed or changed", said[-500:])
        code, runner, said, home = private_run("sshownquiet", yes=False, own="id_ed25519", accept_after=0, accept_keys=("id_ed25519",))
        t.ok(code == 0 and any("clone" in c and "git@github.com:Kittifirst/All-Jao-Games.git" in c for c in runner.cmds),
             "an unattended run uses a key already on the PC (nobody is needed for that)", said[-300:])
        code, runner, said, home = private_run("sshownbad", own="id_ed25519", accept_keys=("id_ed25519_mice",))
        t.ok(code == 0 and sum(1 for c in runner.cmds if c[0] == "ssh-keygen") == 1 and (home / ".ssh" / "id_ed25519").read_text() == "THEIR-PRIVATE-KEY"
             and "settings/ssh/new" in said, "a copied key GitHub does not accept falls back to the per-PC key and is left untouched", said[-400:])
        # one browser sign-in (Git Credential Manager) comes before a key is made: the person only logs in
        def signin_run(name, works):
            home = Path(tempfile.mkdtemp(prefix="qc_home_"))
            with mock.patch.dict(os.environ, {"USERPROFILE": str(home)}):
                ctx, runner, dl, out = setup(name, chooser=Chooser2(True), opt={"signin": True})
                runner.private, runner.signin_works, runner.accept_after = ("All-Jao",), works, 10 ** 6
                ctx.config["friendGit"]["ssh"].update(pollSeconds=0, waitSeconds=0)
                code = Installer(ctx).run()
            return code, runner, out.getvalue()

        code, runner, said = signin_run("signinok", True)
        t.ok(code == 0 and not any(c[0] == "ssh-keygen" for c in runner.cmds) and "settings/ssh/new" not in said and "GitHub" in said,
             "a private repo: the browser sign-in works, so no key is made at all", said[-300:])
        code, runner, said = signin_run("signinfail", False)
        t.ok(any(c[0] == "ssh-keygen" for c in runner.cmds), "no sign-in: the per-PC key way is the last resort")

        # a key on a USB stick (folder mice_keys): copied to ~/.ssh, passphrase typed once or from MICE_KEY_PASS, never logged
        def stick_run(name, content, typed=("good-pass",), envpass=None, forget=False):
            home, stick = Path(tempfile.mkdtemp(prefix="qc_home_")), Path(tempfile.mkdtemp(prefix="qc_stick_"))
            (stick / "mice_keys").mkdir()
            (stick / "mice_keys" / "id_ed25519").write_text(content)
            (stick / "mice_keys" / "id_ed25519.pub").write_text("ssh-ed25519 AAAAstick me")
            asked = list(typed)

            class Typing(Chooser2):
                def secret(self, prompt):
                    return asked.pop(0) if asked else ""
            envp = {"USERPROFILE": str(home)}
            if envpass:
                envp["MICE_KEY_PASS"] = envpass
            with mock.patch.dict(os.environ, envp):
                ctx, runner, dl, out = setup(name, chooser=Typing(True), opt={"forget_key": forget})
                runner.private, runner.accept_after, runner.accept_keys = ("All-Jao",), 0, ("id_ed25519",)
                ctx.config["friendGit"]["ssh"].update(pollSeconds=0, waitSeconds=0, dropRoots=[str(stick)])
                code = Installer(ctx).run()
            return code, runner, out.getvalue(), home, stick

        code, runner, said, home, stick = stick_run("stickplain", "PLAIN-KEY")
        t.ok(code == 0 and any("clone" in c and "git@github.com:Kittifirst/All-Jao-Games.git" in c for c in runner.cmds)
             and (home / ".ssh" / "id_ed25519").read_text() == "PLAIN-KEY" and (stick / "mice_keys" / "id_ed25519").read_text() == "PLAIN-KEY",
             "a key on a USB stick is copied to ~/.ssh and used; the stick is not changed", said[-400:])
        code, runner, said, home, stick = stick_run("stickenc", "ENC-KEY")
        t.ok(code == 0 and (home / ".ssh" / "id_ed25519").read_text() == "PLAIN-KEY" and (stick / "mice_keys" / "id_ed25519").read_text() == "ENC-KEY"
             and "good-pass" not in said and "ENC-KEY" not in said,
             "a passphrase-protected key on the stick: typed once, removed from the copy in ~/.ssh only, the stick keeps it encrypted", said[-400:])
        code, runner, said, home, stick = stick_run("stickenv", "ENC-KEY", typed=(), envpass="good-pass")
        t.ok(code == 0 and (home / ".ssh" / "id_ed25519").exists() and any("clone" in c and "git@github.com" in " ".join(c) for c in runner.cmds),
             "MICE_KEY_PASS supplies the passphrase for an unattended install")
        code, runner, said, home, stick = stick_run("stickwrong", "ENC-KEY", typed=("no", "no", "no"))
        t.ok(not (home / ".ssh" / "id_ed25519").exists() and not any("clone" in c and "git@github.com" in " ".join(c) and "id_ed25519_mice" not in " ".join(c) for c in runner.cmds),
             "a wrong passphrase leaves nothing behind in ~/.ssh and the key is not used", said[-300:])
        code, runner, said, home, stick = stick_run("stickforget", "PLAIN-KEY", forget=True)
        t.ok(code == 0 and not (home / ".ssh" / "id_ed25519").exists() and (stick / "mice_keys" / "id_ed25519").exists(),
             "--forget-key removes the copy in ~/.ssh after the clone, never the key on the stick")
        from installer.system import Runner
        notes = []
        Runner(log=notes.append).run([sys.executable, "-c", "pass", "hunter2-secret"], hide=("hunter2-secret",))
        t.ok(notes and not any("hunter2-secret" in n for n in notes), "a passphrase never reaches the install log")

        for name, kw in (("sshnobody", {"yes": False}), ("sshoptout", {"signin": False})):
            code, runner, said, home = private_run(name, **kw)
            t.ok(code == 0 and not any(c[0] == "ssh-keygen" for c in runner.cmds) and "git clone https://github.com/Kittifirst/All-Jao-Games.git" in said
                 and not (home / ".ssh").exists(), "with nobody at the screen (or --no-signin) no key is made; the message tells how to do it by hand (%s)" % name, said[-300:])
        code, runner, said, home = private_run("sshlate", accept_after=10 ** 6, wait=0)
        t.ok(code == 0 and not any("git@github.com" in " ".join(c) and "clone" in c for c in runner.cmds),
             "a key never added: the app is skipped, the rest installs, the run still ends well", said[-300:])
        t.ok("settings/ssh/new" in said and "รัน" in said.split("settings/ssh/new")[-1], "the skip message says what to do next", said[-300:])

        # setup fails after a good clone: still no hub tile for it
        ctx, runner, dl, out = setup("setupfail", fail=("-Mode",))
        Installer(ctx).run()
        t.ok(not any("add_app.py" in " ".join(c) and "Face_Regonize" in " ".join(c) for c in runner.cmds),
             "a friend app whose setup failed gets no hub tile (a half-installed Reconize showed a broken tile)")

        # add-ons (config/install_optional.json, camera control): one broken package must not hide the others or stop the install
        ctx, runner, dl, out = setup("addons", fail=("badpkg",), opt={"only": ["optional_packages"]})
        ctx.config["optionalPackages"] = [{"id": "cam", "name": "Camera control", "pip": ["goodpkg", "badpkg"]},
                                          {"id": "ir", "name": "IR", "pip": ["irpkg"]}]
        code = Installer(ctx).run()
        pips = [c[-1] for c in runner.cmds if "pip" in c and "install" in c]
        t.ok(code == 0 and "badpkg" in pips and "goodpkg" in pips and "irpkg" in pips,
             "an add-on package that fails is retried alone, the next group still installs, and the install still ends well", repr(pips) + out.getvalue()[-300:])
        t.ok("Camera control" in out.getvalue() and "IR" in out.getvalue().split("Camera control", 1)[1],
             "the failed add-on is named in plain words", out.getvalue()[-400:])
        runner.cmds.clear()
        Installer(ctx).run()
        t.ok(not any("irpkg" in " ".join(c) for c in runner.cmds), "a finished add-on is not installed again on a re-run")
        # the real config/install_optional.json (no test override) must load: a NameError here warned on every real install (found 2026-12-02)
        ctx, runner, dl, out = setup("realaddons", opt={"only": ["optional_packages"]})
        ctx.config.pop("optionalPackages", None)
        code = Installer(ctx).run()
        t.ok(code == 0 and "NameError" not in (ctx.local / "logs" / "install.log").read_text(encoding="utf-8"),
             "the add-on step reads the real config/install_optional.json without crashing", out.getvalue()[-300:])
        # the add-on checklist (user 2026-12-02: the step should ASK, recommended ones ticked, Enter takes them)
        groups = [{"id": "camera-extras", "name": {"th": "ส่วนเสริมกล้อง", "en": "Camera extras"}, "about": {"en": "BRIO field of view and IR"},
                   "pip": ["campkg"], "recommendWhen": {"camera": "BRIO|IR"}},
                  {"id": "other", "name": "Other", "pip": ["otherpkg"], "recommended": False}]

        class Asker(Chooser2):
            def __init__(self, answer):
                super().__init__(True)
                self.answer, self.shown = answer, 0

            def checklist(self, count, default, seconds):
                self.shown += 1
                self.default = set(default)
                return set(self.answer) if self.answer is not None else set(default)

        def addons_run(name, answer=None, cams=(), chooser=None, opt=None, reuse=None):
            ctx, runner, dl, out = reuse or setup(name, chooser=chooser if chooser is not None else Asker(answer),
                                                  opt=dict({"only": ["optional_packages"]}, **(opt or {})))
            ctx.config["optionalPackages"] = groups
            if not reuse:
                ctx.hw.cams = list(cams)
            Installer(ctx).run()
            return ctx, runner, [c[-1] for c in runner.cmds if "pip" in c and "install" in c], out.getvalue()

        ctx, runner, pips, said = addons_run("addonrec", cams=("Logitech BRIO Ultra HD Pro",))
        t.ok(ctx.chooser.default == {0} and pips == ["campkg"],
             "a camera add-on is ticked when a BRIO is plugged in, Enter (no change) installs just that one", repr((ctx.chooser.default, pips)))
        t.ok("(แนะนำ)" in said and "ส่วนเสริมกล้อง" in said and "BRIO" in said, "the list shows each add-on's name and what it is for, the recommended one marked", said[:600])
        ctx, runner, pips, said = addons_run("addonnocam", cams=())
        t.ok(ctx.chooser.default == set() and pips == [], "no BRIO: nothing is ticked, nothing is installed, no questions about it later", repr(pips))
        ctx, runner, pips, said = addons_run("addonpick", answer={1})
        t.ok(pips == ["otherpkg"], "what the person ticks is what gets installed", repr(pips))
        ctx.chooser.shown = 0
        runner.cmds.clear()
        Installer(ctx).run()
        t.ok(ctx.chooser.shown == 0 and not any("pip" in c and "install" in c and "otherpkg" in c for c in runner.cmds),
             "the answer is remembered: a re-run does not ask again and does not install it twice")
        ctx.opt.ask_optional = True
        Installer(ctx).run()
        t.ok(ctx.chooser.shown == 1, "--ask-optional asks again")
        for value, want in (("all", ["campkg", "otherpkg"]), ("none", []), ("other", ["otherpkg"]), ("camera-extras,other", ["campkg", "otherpkg"])):
            ctx, runner, pips, said = addons_run("addonenv_" + value.replace(",", "_"), opt={"optional": value}, chooser=Asker(None))
            t.ok(pips == want and ctx.chooser.shown == 0, "MICE_OPTIONAL=%s installs %s without asking" % (value, want), repr(pips))
        ctx, runner, pips, said = addons_run("addonquiet", cams=("Laptop IR camera",), chooser=Chooser2(False))
        t.ok(pips == ["campkg"], "nobody at the screen: the recommended add-ons are installed, the install is not held up", repr(pips))
        from installer.system import Chooser as RealChooser
        keys = iter(list("1 3\n"))
        RealChooser._key = staticmethod(lambda wait: next(keys, None))
        keys = iter(list("1 3\n"))
        t.ok(RealChooser().checklist(3, {0}, 5) == {2}, "typing numbers toggles them on the recommended ones (1 untick, 3 tick)")
        keys = iter(list("a\n"))
        t.ok(RealChooser().checklist(3, {0}, 5) == {0, 1, 2}, "a ticks all")
        keys = iter(list("\n"))
        t.ok(RealChooser().checklist(3, {1}, 5) == {1}, "Enter alone keeps the recommended ones")
        keys = iter([])
        t.ok(RealChooser().checklist(3, {1}, 0.3) == {1}, "no answer in time keeps the recommended ones")
        ctx, runner, dl, out = setup("noaddons", opt={"only": ["optional_packages"]})
        ctx.config["optionalPackages"] = []
        Installer(ctx).run()
        t.ok(not any("pip" in c for c in runner.cmds), "with no add-ons listed the step installs nothing")
        # default path: loads config/install_optional.json via registry (NUC log 2026-12-02 hit NameError: registry)
        ctx, runner, dl, out = setup("defaultaddons", opt={"only": ["optional_packages"]})
        code = Installer(ctx).run()
        t.ok(code == 0 and "NameError" not in out.getvalue(),
             "optional_packages loads config/install_optional.json without crashing", out.getvalue()[-300:])

        # Node: both Photobooth apps accept Node 24 only, so any other system Node is not enough (real install on GitHub's Windows 2026-12-24)
        which_node = lambda n: "/usr/bin/" + n if n in ("git", "node") else None             # noqa: E731
        for ver, portable in (("v22.24.0", True), ("v24.0.0", False), ("v24.19.0", False), ("v25.1.0", True)):
            with mock.patch.object(S.shutil, "which", which_node):
                ctx, runner, dl, out = setup("node" + ver)
                runner.node_version = ver                       # the fake keeps saying this one, so a download then ends in tool_broken: fine here
                try:
                    S.NodeStep(ctx).run()
                except Exception:                               # noqa: BLE001 - Skip when it was enough, Abort when the fake stays old
                    pass
            t.ok(any("nodejs.org" in u for u in dl.fetched) == portable,
                 "Node %s: %s" % (ver, "not the major the friend apps need, the portable Node is downloaded" if portable else "is enough, nothing downloaded"), repr(dl.fetched))

        # started from PowerShell 7: its module folders must not reach the Windows PowerShell of a friend's setup
        from installer import system as SY
        given = {"PSModulePath": "C:/7/Modules", "PATH": "x"}
        with mock.patch.object(SY.subprocess, "Popen", side_effect=OSError("not started")) as popen:
            for start in ("run", "spawn", "start_detached"):
                try:
                    getattr(SY.Runner(), start)(["x"], env=given)
                except OSError:
                    pass
            with mock.patch.dict(SY.os.environ, {"PSModulePath": "C:/7/Modules"}):
                SY.Runner().run(["x"])
        envs = [c.kwargs["env"] for c in popen.call_args_list]
        t.ok(len(envs) == 4 and all("PSMODULEPATH" not in {k.upper() for k in e} for e in envs) and envs[0] == {"PATH": "x"},
             "no program the installer starts gets the PowerShell module path of PowerShell 7", repr(envs[:3]))
        with mock.patch.dict(SY.os.environ, {"PSModulePath": "C:/7/Modules"}), mock.patch.object(SY.subprocess, "run", side_effect=OSError("not started")) as asked:
            SY.Net._warm_win_tls("https://x")
            SY.Hardware._powershell("x")
        t.ok(len(asked.call_args_list) == 2 and all("PSMODULEPATH" not in {k.upper() for k in c.kwargs["env"]} for c in asked.call_args_list),
             "the questions the installer asks Windows PowerShell do not get it either")
        import resource_hardware as RH
        with mock.patch.dict(RH.os.environ, {"PSModulePath": "C:/7/Modules"}), mock.patch.object(RH.os, "name", "nt"), \
                mock.patch.object(RH.subprocess, "run", side_effect=OSError("not started")) as asked:
            RH._read_windows_devices()
        t.ok(len(asked.call_args_list) == 1 and "PSMODULEPATH" not in {k.upper() for k in asked.call_args.kwargs["env"]},
             "the search for the graphics card and NPU does not get it either")
        t.ok("PSModulePath" in given, "the caller's own environment is not changed")

        # Python 3.13 for Reconize: installed when `py -3.13` is missing (winget first, else python.org), a plain stop when that fails
        app = base_cfg["friendApps"][0]
        for label, have_winget, works in (("winget", True, True), ("python.org", False, True), ("nothing works", False, False)):
            which_w = lambda n, w=have_winget: "/usr/bin/" + n if n == "git" or (n == "winget" and w) else None    # noqa: E731
            with mock.patch.object(S.shutil, "which", which_w):
                ctx, runner, dl, out = setup("py313_" + label.replace(" ", "_").replace(".", ""))
                runner.install_works = works
                ctx.is_windows = True
                step_obj = S.FriendApps(ctx)
                try:
                    step_obj.ensure_python(app, {})
                    err = None
                except Exception as e:                                                        # noqa: BLE001
                    err = e
            flat_p = [" ".join(c) for c in runner.cmds]
            if works:
                t.ok(err is None and any("winget install --id Python.Python.3.13" in c for c in flat_p) == have_winget
                     and any("python-3.13" in u for u in dl.fetched) == (not have_winget),
                     "Python 3.13 for Reconize is installed through %s when `py -3.13` is missing" % label, repr((err, flat_p, dl.fetched)))
            else:
                t.ok(getattr(err, "key", "") == "friend_nopython", "when Python 3.13 cannot be installed Reconize is skipped with a plain message", repr(err))
        ctx, runner, dl, out = setup("py313_have")
        runner.py_installed, ctx.is_windows = True, True
        S.FriendApps(ctx).ensure_python(app, {})
        t.ok([c for c in runner.cmds if c[0] != "py"] == [] and not dl.fetched, "Python 3.13 already there: nothing is installed")

        # --only node,friend_apps skips the hardware step: it crashed on a missing 'hardware' fact (real PC run 2026-12-01)
        ctx, runner, dl, out = setup("onlyfriend", opt={"only": ["node", "friend_apps"]})
        code = Installer(ctx).run()
        t.ok(code == 0 and "KeyError" not in out.getvalue() and any("-Mode cpu" in " ".join(c) for c in runner.cmds),
             "--only friend_apps without the hardware step still sets Reconize up (safe CPU mode)", out.getvalue()[-500:])

        # a failed model pull is a real failure with a plain, resumable message
        ctx, runner, dl, out = setup("badpull", fail=(" pull ",))
        code = Installer(ctx).run()
        t.ok(code == 1 and "typhoon25-4b" in out.getvalue() and "continues" in out.getvalue(), "a failed model download stops with a message that says it resumes",
             out.getvalue()[-400:])

        booth_config = ctx.root / "booth-screen.env"
        booth_config.parent.mkdir(parents=True, exist_ok=True)
        booth_config.write_bytes(b"PHOTOBOOTH_INSTANCE=main")
        steps = S.FriendApps(ctx)
        steps.enable_booth_screen(booth_config, 8125)
        steps.enable_booth_screen(booth_config, 9999)
        t.eq(booth_config.read_bytes(), f"PHOTOBOOTH_INSTANCE=main\nPHOTOBOOTH_SCREEN_PORT=8125\n\nPHOTOBOOTH_HUB_URL=http://127.0.0.1:{ctx.hub_port}\n".encode(),
             "first install enables the TV screen and update preserves a configured port")

        # another hub port (tests, side installs): the shortcuts and auto-start carry it, so "MICE stop" never stops the real hub
        ctx, runner, dl, out = setup("sideport", opt={"hub_port": hub_srv.port})
        t.ok(ctx.port_args() == ["--port", str(hub_srv.port)], "a non-default hub port is passed to the supervisor")
        bat = S.Launchers(ctx).update_bat()
        t.ok("--port %d" % hub_srv.port in bat and "--ollama-host 127.0.0.1:%d" % ollama_srv.port in bat and "\r\n" in bat,
             "Update MICE.bat runs the installer again with the same port and Ollama options", bat)
        t.ok(bat.index("pull --ff-only") < bat.index("goto pull_failed") < bat.index("--stop")
             and ":pull_failed" in bat and ":setup_failed" in bat and "--open-page" in bat,
             "a failed download leaves the Hub up and a failed setup reopens it", bat)
        # ONE desktop icon (user 2026-12-02); the icons older installs made are removed again, by their exact names only
        sc = base_cfg["shortcuts"]
        script = S.Launchers.ps_script([(sc["hub"], "pyw", "a", "wd")], "ico", sc["remove"])
        t.ok(script.count("CreateShortcut") == 1 and "MICE Hub.lnk" in script and "MICE stop" not in script.split("Remove-Item")[0]
             and "MICE update" not in script.split("Remove-Item")[0] and ".url" not in script.split("CreateShortcut")[0].split("Remove-Item", 1)[0],
             "the installer makes ONE desktop shortcut, MICE Hub", script)
        t.ok(all("Remove-Item -LiteralPath (Join-Path $desk '%s')" % n in script for n in sc["remove"]) and "-Recurse" not in script
             and set(sc["remove"]) == {"MICE Hub page.url", "MICE stop.lnk", "MICE update.lnk"},
             "the three icons older installs made are removed again, those exact files on the Desktop only")
        ctx, runner, dl, out = setup("defaultport")
        ctx.opt.hub_port = None
        t.ok(ctx.port_args() == [], "the default hub port adds nothing")

        # dry run changes nothing
        ctx, runner, dl, out = setup("dry", opt={"dry_run": True})
        shutil.rmtree(str(ctx.root / "MICE_system" / ".local"), ignore_errors=True)
        code = Installer(ctx).run()
        t.ok(code == 0 and not runner.cmds and not (ctx.local).exists(), "--dry-run only lists the steps")

        # Reconize machineUser auto-setup writes faces_login.json and verify catches 401 / broken Hub pages
        ctx, runner, dl, out = setup("verify_ok", vendor="intel")
        code = Installer(ctx).run()
        login_f = ctx.ours / "main_python" / "faces_login.json"
        login_d = json.loads(login_f.read_text(encoding="utf-8")) if login_f.is_file() else {}
        t.ok(code == 0 and login_d.get("reconize", {}).get("username") == "robot-hub" and login_d["reconize"].get("password") == "FAKE_ROBOT_PW_999",
             "installer auto-creates Reconize robot-hub machine user and writes main_python/faces_login.json", repr(login_d))

        # Verify fails loudly on Reconize 401 (never pretends install succeeded)
        hub_srv.faces_logged_in, hub_srv.faces_error = False, "HTTP 401 Unauthorized"
        try:
            ctx_401, _, _, out_401 = setup("verify_401", vendor="intel")
            code_401 = Installer(ctx_401).run()
            t.ok(code_401 == 1 and "401" in out_401.getvalue(),
                 "post-install verify fails when Reconize -> MICE returns 401", out_401.getvalue()[-400:])
        finally:
            hub_srv.faces_logged_in, hub_srv.faces_error = True, ""

        verify_partner_start(t, setup, Installer, hub_srv, box)

        # Verify fails loudly when a core Hub page returns 500
        hub_srv.fail_paths = {"/studio/"}
        try:
            ctx_500, _, _, out_500 = setup("verify_500", vendor="intel")
            code_500 = Installer(ctx_500).run()
            t.ok(code_500 == 1 and "/studio/" in out_500.getvalue(),
                 "post-install verify fails when a core Hub page is broken", out_500.getvalue()[-400:])
        finally:
            hub_srv.fail_paths = set()

    # ---- the pieces that only run on Windows are still exercised as text ----------------------------------------------
    ps_sc = S.Launchers.ps_script([("MICE Hub", "C:\\x\\pythonw.exe", '"C:\\a b\\s.py" --open-page', "C:\\a b"),
                                   ("Page", None, "http://127.0.0.1:8642/", "")], "C:\\i.ico")
    t.ok("CreateShortcut" in ps_sc and "[InternetShortcut]" in ps_sc and ps_sc.count("$l.Save()") == 1, "the shortcut script makes a program shortcut and a page shortcut")
    ps_a = S.Autostart.ps_script("MICE Hub", "C:\\p\\pythonw.exe", '"C:\\s.py"', "C:\\m", 30)
    t.ok("-AtLogOn" in ps_a and "-RestartCount" in ps_a and "-AtStartup" not in ps_a and "PT30S" in ps_a,
         "the auto-start task runs at sign-in (not as a hidden service) and restarts itself if it dies")
    ps_b = S.Autostart.ps_script("MICE Hub", "C:\\p\\pythonw.exe", '"C:\\s.py"', "C:\\m", 30, boot=True, user="PC\\me")
    t.ok("-AtStartup" in ps_b and "-AtLogOn" in ps_b and "-LogonType S4U" in ps_b and "'PC\\me'" in ps_b,
         "--boot-start adds a power-on trigger that needs no sign-in and stores no password")
    t.ok("S4U" not in ps_a, "without --boot-start the task stays a normal sign-in task")
    t.ok("'' " not in ps_a and "O''Brien" in S.Autostart.ps_script("O'Brien", "e", "a", "w", 1), "quotes in a task name or path are escaped")

    ps_p = S.Autostart.page_script("MICE Hub", "C:\\p\\pythonw.exe", '"C:\\s.py" --open-page --page-path /guest/', "C:\\m")
    t.ok("Startup" in ps_p and "--page-path /guest/" in ps_p and "$l.Save()" in ps_p,
         "a power-on PC gets a sign-in shortcut that opens the guest page")
    t.ok("Remove-Item" in S.Autostart.page_script("MICE Hub", "e", "", "w"), "without a page that shortcut is removed")

    # ---- Photobooth APOE port separation & existing NUC migration ------------------------------------------
    from installer.apoe import configure_apoe
    apoe_box = Path(tempfile.mkdtemp(prefix="qc_apoe_"))
    try:
        (apoe_box / "backend/src/photobooth/core").mkdir(parents=True)
        (apoe_box / "scripts").mkdir(parents=True)
        (apoe_box / ".local/Main/config").mkdir(parents=True)
        (apoe_box / "backend/src/photobooth/core/instance_guard.py").write_bytes(b"PortPair(kiosk=8121, delivery=8123, ui=None)\n")
        (apoe_box / "scripts/start-studio.ps1").write_bytes(b"http://127.0.0.1:8121\nforeach ($port in 8121, 8123)\n")
        (apoe_box / "START-WEB-APP.cmd").write_bytes(b"start http://127.0.0.1:8121/\n")
        (apoe_box / ".local/Main/config/photobooth.env").write_bytes(b"PHOTOBOOTH_KIOSK_PORT=8121\nPHOTOBOOTH_DELIVERY_PORT=8123\n")
        configure_apoe(apoe_box)
        configure_apoe(apoe_box)                               # idempotent second run
        env_txt = (apoe_box / ".local/Main/config/photobooth.env").read_text(encoding="utf-8")
        man = json.loads((apoe_box / "mice-app.json").read_text(encoding="utf-8"))
        t.ok("PHOTOBOOTH_KIOSK_PORT=8131" in env_txt and "PHOTOBOOTH_DELIVERY_PORT=8133" in env_txt,
             "ApoeAdapter migrates stock 8121/8123 photobooth.env on an existing NUC to 8131/8133", env_txt)
        t.ok(man.get("id") == "photobooth-apoe" and man.get("kind") == "partner",
             "ApoeAdapter writes the photobooth-apoe partner manifest", repr(man))
        t.eq((apoe_box / ".local/Main/config/admin-password.txt").read_text(encoding="utf-8").strip(), "admin123",
             "ApoeAdapter seeds admin123 when no password file exists")
        (apoe_box / ".local/Main/config/photobooth.env").write_bytes(b"PHOTOBOOTH_KIOSK_PORT=9999\nPHOTOBOOTH_DELIVERY_PORT=9998\n")
        try:
            configure_apoe(apoe_box)
            t.ok(False, "ApoeAdapter refuses unknown custom ports in photobooth.env", "accepted")
        except ValueError:
            t.ok(True, "ApoeAdapter refuses unknown custom ports in photobooth.env", "")
    finally:
        shutil.rmtree(apoe_box, ignore_errors=True)

    for s in servers:
        s.close()
