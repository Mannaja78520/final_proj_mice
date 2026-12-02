"""The one-command installer: right steps in the right order, safe to run twice, plain words, no internet is a clear message.

User 2026-12-01: install MICE on any Windows PC or laptop (NVIDIA, AMD, Intel or no GPU) with ONE command; the first real
test is an MSI NUC with no separate GPU. Runs the REAL installer (tools/installer) against fakes for the downloader, the
program runner and the internet check, plus a small real HTTP server standing in for Ollama and the hub.
What a fake cannot prove (a real Windows PC, winget, real downloads) is tested by hand: see handoff/tasks/install-1201.md.
"""
import io
import json
import re
import shutil
import socket
import sys
import tempfile
import threading
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock

import qc as F

AREA = "tools"
TITLE = "the installer picks the backend by hardware, skips what is done, and says plainly what is wrong"


class FakeServer:
    """Stands in for Ollama (/api/tags, /api/generate) and for the hub (/api/version)."""

    def __init__(self):
        outer = self
        self.models = []

        class H(BaseHTTPRequestHandler):
            def _send(self, body):
                self.send_response(200)
                self.end_headers()
                self.wfile.write(json.dumps(body).encode())

            def do_GET(self):
                if self.path == "/api/tags":
                    self._send({"models": [{"name": m + ":latest"} for m in outer.models]})
                else:
                    self._send({"name": "mice"})

            def do_POST(self):
                self.rfile.read(int(self.headers.get("Content-Length") or 0))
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
    def __init__(self, vendor="none", cpu="Test CPU", vram=0.0):
        self.vendor, self.cpu, self.vram = vendor, cpu, vram

    def probe(self):
        gpus = [{"name": "Test GPU", "vendor": self.vendor, "cudaRuntime": self.vendor == "nvidia"}] if self.vendor != "none" else []
        return {"cpu": self.cpu, "threads": 8, "ramGB": 16.0, "gpus": gpus, "nvidiaSmi": self.vendor == "nvidia"}

    def vram_nvidia(self):
        return self.vram


class FakeRunner:
    """Records every command; does what the real program would do to the disk, nothing else."""

    def __init__(self, ctx_box, fail=()):
        self.cmds, self.ctx_box, self.fail, self.log = [], ctx_box, fail, None

    def run(self, cmd, cwd=None, env=None, on_line=None, timeout=None, hidden=True):
        cmd = [str(c) for c in cmd]
        self.cmds.append(cmd)
        text = " ".join(cmd)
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
        elif "rev-parse" in cmd:
            out = "abc123"
        elif cmd[1:3] == ["-m", "venv"]:
            c.venv_python.parent.mkdir(parents=True, exist_ok=True)
            c.venv_python.write_text("py")
        elif cmd[-1] == "--version":
            out = "v24.22.3" if "node" in cmd[0] else "ollama version 0.40"
        elif "fetch_speech.py" in text:
            out = "\n".join("ok " + n for n in cmd[2:])
        elif "-Mode" in cmd:
            out = "== setup ==\nadmin password: Xyz123abc\n"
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


def run(t):
    tools = str(F.CODE / "tools")
    sys.path.insert(0, tools)
    from installer import steps as S
    from installer.context import Context, Messenger, Options
    from installer.runner import Installer
    import registry

    base_cfg = registry.load(F.CODE / "config" / "install.json")
    texts = registry.load(F.CODE / "config" / "install_text.json")

    # ---- data files agree with the code -----------------------------------------------------------
    t.ok(set(base_cfg["steps"]) <= set(S.REGISTRY), "every step in config/install.json has a class", repr(set(base_cfg["steps"]) - set(S.REGISTRY)))
    t.ok(set(base_cfg["optionalSteps"]) <= set(base_cfg["steps"]), "optionalSteps are real steps")
    t.ok(set(texts["th"]) == set(texts["en"]), "Thai and English words have the same keys", repr(set(texts["th"]) ^ set(texts["en"])))
    src = (F.CODE / "tools" / "installer" / "steps.py").read_text(encoding="utf-8") + \
        (F.CODE / "tools" / "installer" / "runner.py").read_text(encoding="utf-8")
    used = set(re.findall(r'(?:Abort|Skip|say|warn|both)\(\s*"([a-z_\-]+)"', src)) | {"step_" + n for n in base_cfg["steps"]} | \
        set(re.findall(r'"(hw_plan_[a-z\-]+|sum_[a-z]+|st_[a-z]+)"', src))
    used |= {"hw_plan_" + x for x in ("gpu", "gpu-other", "igpu", "cpu")} | {"st_ok", "st_skip", "st_warn", "st_fail"}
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

    def setup(name, vendor="none", vram=0.0, down=(), fail=(), diskGB=None, opt=None):
        root = box / name
        ours = root / "mice_system"
        (ours / "tools").mkdir(parents=True)
        shutil.copy(str(F.CODE / "requirements.txt"), str(ours / "requirements.txt"))
        for n in ("ollama_serve.py", "add_app.py"):
            shutil.copy(str(F.CODE / "tools" / n), str(ours / "tools" / n))
        cfg = json.loads(json.dumps(base_cfg))
        cfg["ollama"]["host"] = "127.0.0.1:%d" % ollama_srv.port
        if diskGB is not None:
            cfg["diskGB"]["base"] = diskGB
        out = io.StringIO()
        box_ctx = [None]
        runner = FakeRunner(box_ctx, fail)
        say = Messenger("th", out=out)
        dl = FakeDownloader()
        o = Options(**{"hub_port": hub_srv.port, "allow_non_windows": True, **(opt or {})})
        ctx = Context(root, cfg, o, say, runner, dl, FakeNet(down), FakeHardware(vendor, vram=vram), python="/usr/bin/python3",
                      is_windows=False)
        box_ctx[0] = ctx
        ollama_srv.models = []
        return ctx, runner, dl, out

    which = lambda n: "/usr/bin/" + n if n in ("git",) else None     # noqa: E731
    with mock.patch.object(S.shutil, "which", which):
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
        t.ok(not any(" pull hf.co" in c or " create " in c or "pip install" in c and "-r" in c or "npm ci" in c or "-Mode" in c for c in flat2),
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

        # a friend app that cannot be cloned must not stop the install
        ctx, runner, dl, out = setup("privatefriend", fail=("git clone",))
        code = Installer(ctx).run()
        t.ok(code == 0 and "Reconize" in out.getvalue(), "a friend repo that cannot be cloned is skipped and named; the hub still installs", out.getvalue()[-500:])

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

        # another hub port (tests, side installs): the shortcuts and auto-start carry it, so "MICE stop" never stops the real hub
        ctx, runner, dl, out = setup("sideport", opt={"hub_port": hub_srv.port})
        t.ok(ctx.port_args() == ["--port", str(hub_srv.port)], "a non-default hub port is passed to the supervisor")
        bat = S.Launchers(ctx).update_bat()
        t.ok("--port %d" % hub_srv.port in bat and "--ollama-host 127.0.0.1:%d" % ollama_srv.port in bat and "\r\n" in bat,
             "Update MICE.bat runs the installer again with the same port and Ollama options", bat)
        ctx, runner, dl, out = setup("defaultport")
        ctx.opt.hub_port = None
        t.ok(ctx.port_args() == [], "the default hub port adds nothing")

        # dry run changes nothing
        ctx, runner, dl, out = setup("dry", opt={"dry_run": True})
        shutil.rmtree(str(ctx.root / "mice_system" / ".local"), ignore_errors=True)
        code = Installer(ctx).run()
        t.ok(code == 0 and not runner.cmds and not (ctx.local).exists(), "--dry-run only lists the steps")

    # ---- the pieces that only run on Windows are still exercised as text ----------------------------------------------
    ps_sc = S.Launchers.ps_script([("MICE Hub", "C:\\x\\pythonw.exe", '"C:\\a b\\s.py" --open-page', "C:\\a b"),
                                   ("Page", None, "http://127.0.0.1:8642/", "")], "C:\\i.ico")
    t.ok("CreateShortcut" in ps_sc and "[InternetShortcut]" in ps_sc and ps_sc.count("$l.Save()") == 1, "the shortcut script makes a program shortcut and a page shortcut")
    ps_a = S.Autostart.ps_script("MICE Hub", "C:\\p\\pythonw.exe", '"C:\\s.py"', "C:\\m", 30)
    t.ok("-AtLogOn" in ps_a and "-RestartCount" in ps_a and "-AtStartup" not in ps_a and "PT30S" in ps_a,
         "the auto-start task runs at sign-in (not as a hidden service) and restarts itself if it dies")
    t.ok("'' " not in ps_a and "O''Brien" in S.Autostart.ps_script("O'Brien", "e", "a", "w", 1), "quotes in a task name or path are escaped")

    for s in servers:
        s.close()
