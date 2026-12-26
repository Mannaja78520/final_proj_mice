"""One class per install step. config/install.json lists the steps and their order.

A step looks at the disk FIRST: a finished step raises Skip, so running the installer again
(to repair, or to update) only does what is missing. A step raises Abort when the install
cannot go on, with a message key from config/install_text.json. Steps named in
config "optionalSteps" only warn when they fail (a friend app that cannot be cloned must
not stop the hub from being installed).
"""
import json
import os
import re
import secrets
import shutil
import socket
import sys
import time
import urllib.request
from pathlib import Path

from .context import Abort, Skip, CODE, registry
from .addons import AddonPicker, loc
from .gitkey import GithubKey
from .apoe import configure_apoe
from .verify import PostInstallVerifier
from . import lockfile
from . import firewall

REGISTRY = {}


def step(cls):
    REGISTRY[cls.name] = cls
    return cls


class Step:
    name = ""

    def __init__(self, ctx):
        self.ctx = ctx
        self.cfg = ctx.config

    def run(self):
        raise NotImplementedError

    # small helpers every step uses --------------------------------------------------------
    def say(self, key, **w):
        self.ctx.say.say(key, **w)

    def warn(self, key, **w):
        self.ctx.say.warn(key, **w)

    def sh(self, cmd, **kw):
        return self.ctx.run.run(cmd, on_line=kw.pop("on_line", None), **kw)

    def tail(self, res, n=6):
        return "\n".join(res.out.splitlines()[-n:])

    def http_ok(self, url, timeout=3):
        try:
            with urllib.request.urlopen(url, timeout=timeout) as r:
                return 200 <= r.status < 500
        except Exception:                                  # noqa: BLE001
            return False


@step
class Preflight(Step):
    name = "preflight"

    def run(self):
        c = self.ctx
        if not c.is_windows and not c.opt.allow_non_windows:
            raise Abort("not_windows")
        if c.is_windows and os.environ.get("PROCESSOR_ARCHITECTURE", "AMD64").upper() == "ARM64":
            raise Abort("arm_windows")
        net = self.cfg["net"]
        bad = c.net.unreachable(net["hosts"])
        if len(bad) == len(net["hosts"]):
            raise Abort("no_internet")
        if bad:
            raise Abort("site_blocked", sites=", ".join(b.split("//")[-1] for b in bad))
        self.say("net_ok")
        if not c.root.exists():
            c.root.mkdir(parents=True)
            c.manifest.add("folder", path=str(c.root))
        probe = c.root / ".write_test"
        try:
            probe.write_text("x")
            probe.unlink()
        except OSError:
            raise Abort("folder_locked", folder=str(c.root))


@step
class HardwareStep(Step):
    name = "hardware"

    def run(self):
        c = self.ctx
        info = c.hw.probe()
        vram = c.hw.vram_nvidia() if any(g["vendor"] == "nvidia" for g in info["gpus"]) else 0.0
        # the processor and the graphics are two separate findings (AMD processor + NVIDIA card, Intel + Radeon ...);
        # the graphics pick the profile, the processor may add a layer on top of it (config/install_profiles.json)
        kinds = c.profiles.detect(info, vram)
        vendor, tier = kinds["vendor"], kinds["tier"]
        info.update({"vendor": vendor, "tier": tier, "vramGB": round(vram, 1), "detectedVendor": vendor, "kinds": kinds})
        gpu_text = ", ".join(g["name"] for g in info["gpus"]) or {"th": "ไม่มี", "en": "none"}[c.say.lang]
        self.say("hw_found", cpu=info["cpu"], ram=info["ramGB"], gpu=gpu_text)
        self.say("hw_split", cpu=c.say.text("kind_cpu_" + kinds["cpuVendor"]), dgpu=c.say.text("kind_gpu_" + kinds["dgpu"]),
                 igpu=c.say.text("kind_gpu_" + kinds["igpu"]), npu=c.say.text("kind_npu_" + ("yes" if kinds["npu"] or kinds["cpuAiChip"] else "no")))
        # the kind of PC: the person's choice (flag, menu, or last time's), else what was detected
        p = self.choose_profile(c.profiles.suggest(vendor, tier), [v for v in (kinds["dgpu"], kinds["igpu"], vendor) if v != "none"])
        p = c.profiles.layered(p, kinds)
        c.profile = p
        for layer in p["layers"]:
            key = "layer_" + layer
            self.say(key)
        info.update({"profile": p["id"], "vendor": p["vendor"], "tier": p["tier"], "faceMode": p["faceMode"], "layers": p["layers"]})
        c.facts["hardware"] = info
        tier = p["tier"]
        self.say("hw_plan_" + tier)
        need = self.need_gb(p)
        probe_dir = c.root if c.root.exists() else c.root.parent
        free = shutil.disk_usage(str(probe_dir)).free / 1073741824.0
        if free < need:
            raise Abort("disk_low", need=round(need), free=round(free, 1), drive=str(probe_dir.anchor or probe_dir))
        self.say("disk_ok", need=round(need), free=round(free))
        c.save_json(c.local / "install_hardware.json", info)

    def choose_profile(self, suggested, vendor):
        """--profile wins, then a menu for a person at the keyboard (Enter takes the suggestion, no answer
        takes it after askSeconds), then the choice saved last time; with nobody there, the suggestion."""
        c, pf = self.ctx, self.ctx.profiles
        want = (c.opt.profile or "").strip().lower()
        if want and want != "auto" and want not in pf.items:
            raise Abort("profile_unknown", id=want, ids=", ".join(pf.ids()))
        if want and want != "auto":
            pid, how = want, "flag"
        elif want == "auto":
            pid, how = suggested, "auto"
        elif pf.saved() and not c.opt.ask_profile:
            pid, how = pf.saved(), "saved"
        elif c.chooser and c.chooser.interactive():
            pid, how = self.menu(suggested), "menu"
        else:
            pid, how = suggested, "auto"
        if how == "saved":
            self.say("profile_saved", name=self.pname(pid))
        elif how in ("flag", "menu") and not pf.fits(pid, vendor):
            c.say.warn("profile_mismatch", name=self.pname(pid))
        if not c.opt.dry_run:
            pf.save(pid, how)
        self.say("profile_chosen", name=self.pname(pid), how=c.say.text("profile_how_" + how))
        if pf.get(pid).get("untested"):                    # said again in the final summary, so it is not missed
            c.say.warn("profile_untested", name=self.pname(pid))
            c.notes.append(("profile_untested", {"name": self.pname(pid)}))
        return pf.get(pid)

    def pname(self, pid):
        return self.ctx.say.text("profile_%s_name" % pid)

    def menu(self, suggested):
        c, pf = self.ctx, self.ctx.profiles
        ids = pf.ids()
        self.say("profile_menu_title")
        for n, pid in enumerate(ids, 1):
            mark = c.say.text("profile_suggested") if pid == suggested else ""
            tag = c.say.text("profile_untested_tag") if pf.get(pid).get("untested") else ""
            c.say.raw("%d. %s%s%s" % (n, self.pname(pid), tag, mark))
            c.say.raw("     " + c.say.text("profile_%s_for" % pid))
            c.say.raw("     " + c.say.text("profile_%s_gets" % pid))
        self.say("profile_prompt", n=ids.index(suggested) + 1, secs=pf.ask_seconds)
        got = c.chooser.pick(len(ids), ids.index(suggested), pf.ask_seconds)
        print(flush=True)
        return ids[got]

    def need_gb(self, profile):
        """The free space this run still wants: every part's size minus what an earlier run already put there.
        A part never counts for more than its own size, so a person's big files do not hide a missing part."""
        left = sum(gb - self.folder_gb(folders, gb) for gb, folders in self.disk_parts(profile))
        return max(left, self.cfg["diskGB"].get("rerunMin", 0))

    def disk_parts(self, profile):
        """[(GB, the folders it ends up in)]"""
        c, d, o = self.ctx, self.cfg["diskGB"], self.cfg["ollama"]
        parts = [(d["base"] + profile.get("approxGB", 0), [c.venv, c.local / "node", c.local / "cache"]),
                 (d[profile.get("diskKey", "ollamaCpu")], [c.ours / o["folder"]])]
        if c.opt.friend_apps:
            parts.append((d["friendApps"], sorted({c.root / Path(a["folder"]).parts[0] for a in self.cfg["friendApps"]})))
        if c.opt.models:
            parts.append((sum(m.get("approxGB", 3) for m in o["models"]), [c.ours / o["modelsFolder"]]))
            hub = Path(os.environ.get("HF_HOME") or Path.home() / ".cache" / "huggingface") / "hub"
            names = [n.split("/")[-1] for n in self.cfg["speech"]["models"]]       # "medium" is kept as models--Systran--faster-whisper-medium
            speech = [p for p in (hub.iterdir() if hub.is_dir() else []) if p.name.endswith(tuple("-" + n for n in names))]
            parts.append((self.cfg["speech"].get("approxGB", 0), speech))
        return parts

    @staticmethod
    def folder_gb(folders, cap):
        """GB in these folders; stops counting at `cap`, so a huge folder costs no time."""
        total, cap = 0, cap * 1073741824.0
        for folder in folders:
            for here, _dirs, files in os.walk(str(folder)):
                for name in files:
                    try:
                        total += os.lstat(os.path.join(here, name)).st_size
                    except OSError:
                        pass
                if total >= cap:
                    return cap / 1073741824.0
        return total / 1073741824.0


@step
class NodeStep(Step):
    name = "node"

    def run(self):
        c = self.ctx
        node_dir = c.local / "node"
        exe = node_dir / ("node.exe" if c.is_windows else "bin/node")
        want = self.cfg["downloads"]["node"]
        sysnode = shutil.which("node")
        if sysnode and self.version(sysnode) == want["major"]:
            c.facts["node"] = str(Path(sysnode).parent)
            c.facts.setdefault("pathDirs", []).append(c.facts["node"])
            raise Skip("skip_have", what="Node.js")
        if exe.exists() and self.version(str(exe)) == want["major"]:
            c.facts["node"] = str(exe.parent)
            c.facts.setdefault("pathDirs", []).append(str(exe.parent))
            raise Skip("skip_have", what="Node.js")
        if not c.opt.friend_apps:
            raise Skip("skip_not_needed")
        self.say("node_get")
        z = c.dl.fetch(want["url"], label="Node.js")
        c.dl.unzip(z, node_dir, strip_top=True)
        c.facts["node"] = str(exe.parent)
        c.facts.setdefault("pathDirs", []).append(str(exe.parent))
        if self.version(str(exe)) != want["major"]:
            raise Abort("tool_broken", what="Node.js")

    def version(self, exe):
        """The major version of a node.exe, 0 when it does not run."""
        res = self.sh([exe, "--version"])
        m = re.match(r"v(\d+)\.", res.out.strip())
        return int(m.group(1)) if res.ok and m else 0


@step
class FfmpegStep(Step):
    """Cameras, face watching and video links all read through ffmpeg; a new PC has none."""
    name = "ffmpeg"

    def run(self):
        c = self.ctx
        if not c.is_windows:
            raise Skip("skip_not_needed")
        if self.found():
            raise Skip("skip_have", what="ffmpeg")
        self.say("ffmpeg_get")
        with c.manifest.programs("ffmpeg"):
            res = self.sh(["winget", "install", "--id", "Gyan.FFmpeg", "-e", "--silent",
                           "--accept-package-agreements", "--accept-source-agreements"])
        if not res.ok and not self.found():      # winget answers "already installed" with a failure code
            raise Abort("tool_broken", what="ffmpeg")

    def found(self):
        base = os.environ.get("LOCALAPPDATA")
        winget = Path(base) / "Microsoft" / "WinGet" if base else None
        return bool(shutil.which("ffmpeg")) or bool(winget and (
            (winget / "Links" / "ffmpeg.exe").is_file() or next(winget.glob("Packages/Gyan.FFmpeg*/*/bin/ffmpeg.exe"), None)))


@step
class PythonEnv(Step):
    name = "python_env"

    def run(self):
        c = self.ctx
        if not c.venv_python.exists():
            self.say("py_make")
            res = self.sh([c.python, "-m", "venv", str(c.venv)])
            if not res.ok or not c.venv_python.exists():
                raise Abort("py_failed", why=self.tail(res))
        req = self.requirements()
        stamp = c.local / "install_requirements.txt"
        if stamp.exists() and stamp.read_text(encoding="utf-8") == req and self.imports_ok():
            raise Skip("skip_have", what="Python packages")
        self.say("py_install")
        self.sh([str(c.venv_python), "-m", "pip", "install", "--disable-pip-version-check", "--upgrade", "pip"])
        stamp.parent.mkdir(parents=True, exist_ok=True)
        stamp.write_text(req, encoding="utf-8")
        res = self.sh([str(c.venv_python), "-m", "pip", "install", "--disable-pip-version-check", "--retries", "5",
                       "-r", str(stamp)], on_line=self.pip_line)
        if not res.ok:
            stamp.unlink()
            raise Abort("py_failed", why=self.tail(res))
        if not self.imports_ok():
            stamp.unlink()
            raise Abort("tool_broken", what="Python packages")

    def pip_line(self, line):
        if line.startswith(("Collecting", "Installing collected", "Successfully")):
            self.ctx.say.raw(line[:100])

    def requirements(self):
        """requirements.txt without the packages config says to skip, plus this GPU vendor's extras."""
        pip = self.cfg["pip"]
        skip = {s.lower() for s in pip["skip"]}
        keep = []
        for raw in (self.ctx.ours / pip["requirements"]).read_text(encoding="utf-8").splitlines():
            line = raw.split("#")[0].strip()
            m = re.match(r"[A-Za-z0-9_.\-]+", line)
            if m and m.group(0).lower() not in skip:
                keep.append(line)
        lock = self.ctx.ours / lockfile.LOCK              # the versions we tested; no lock = loose, as before
        if lock.is_file():
            keep = lockfile.apply(keep, lock.read_text(encoding="utf-8"))
        prof = self.ctx.current_profile() or {}
        keep += prof.get("pipExtras", [])              # what this kind of PC adds (CUDA libraries, OpenVINO ...)
        return "\n".join(keep) + "\n"

    def imports_ok(self):
        res = self.sh([str(self.ctx.venv_python), "-c", "import serial, requests, numpy, faster_whisper, edge_tts"])
        return res.ok


@step
class OptionalPackages(Step):
    name = "optional_packages"

    def run(self):
        """Add-ons from config/install_optional.json (camera control, IR ...): each group is tried alone and only warns."""
        c = self.ctx
        groups = self.cfg.get("optionalPackages")
        if groups is None:
            groups = registry.load(CODE / "config" / "install_optional.json").get("groups", [])
        groups = [g for g in groups if c.is_windows or not g.get("windowsOnly")]
        if not groups:
            raise Skip("opt_none")
        groups = self.pick(groups)
        if not groups:
            raise Skip("opt_unchosen")
        stamp = c.local / "install_optional.json"
        done = set()
        try:
            done = set(json.loads(stamp.read_text(encoding="utf-8")))
        except (OSError, ValueError):
            pass
        failed = []
        for g in groups:
            key = json.dumps(g, sort_keys=True)
            if key in done and self.imports_ok(g) and self.driver_ok(g):
                continue
            self.say("opt_install", name=loc(g.get("name", g["id"]), self.ctx.say.lang))
            ok = self.install_group(g)
            if ok:
                done.add(key)
            elif ok is None:                                  # no yes to the driver: not an error, asked again next time
                self.warn("opt_driver_skipped", name=loc(g.get("name", g["id"]), self.ctx.say.lang))
            else:
                failed.append(loc(g.get("name", g["id"]), self.ctx.say.lang))
                self.warn("opt_failed", name=loc(g.get("name", g["id"]), self.ctx.say.lang))
        stamp.parent.mkdir(parents=True, exist_ok=True)
        stamp.write_text(json.dumps(sorted(done)), encoding="utf-8")
        if failed:
            raise Abort("opt_some_failed", what=", ".join(failed))

    def pick(self, groups):
        """The add-ons the person (or MICE_OPTIONAL, or the recommendation) wants; see addons.py."""
        c = self.ctx
        hw = c.hw
        cams = hw.cameras() if hasattr(hw, "cameras") else []
        vendor = (c.facts.get("hardware") or {}).get("vendor", "")
        seconds = int(self.cfg.get("optionalAskSeconds", 30))
        picker = AddonPicker(groups, c.say, c.chooser, c.say.lang, cams, vendor, c.local / "install_optional_choice.json",
                             option=c.opt.optional, ask_again=c.opt.ask_optional, seconds=seconds)
        chosen = picker.choose()
        names = [loc(g.get("name", g["id"]), c.say.lang) for g in chosen]
        if chosen:
            c.say.say("addon_chosen", names=", ".join(names))
        return chosen

    def install_group(self, g):
        """True = installed, False = failed, None = its driver was not agreed to (the rest of the group is in)."""
        ok = True
        pip = [str(self.ctx.venv_python), "-m", "pip", "install", "--disable-pip-version-check", "--retries", "5"]
        pkgs = g.get("pip", [])
        if pkgs and not self.sh(pip + pkgs).ok:
            ok = all(self.sh(pip + [p]).ok for p in pkgs)        # one broken package must not hide the others
        for w in g.get("winget", []):
            if shutil.which("winget") and not shutil.which(w.get("exe", "")):
                with self.ctx.manifest.programs(w.get("name") or re.escape(w["id"].split(".")[-1])):
                    ok = self.sh(["winget", "install", "--id", w["id"], "-e", "--silent", "--accept-package-agreements",
                                  "--accept-source-agreements"], timeout=900).ok and ok
        if g.get("driver") == "virtual_cam" and self.ctx.is_windows:
            from . import virtual_cam_driver
            seconds = int(self.cfg.get("optionalAskSeconds", 30))
            drv_ok, msg = virtual_cam_driver.install(
                self.ctx.ours,
                manifest=self.ctx.manifest,
                ask=None if self.ctx.opt.optional else lambda q: self.ctx.chooser.confirm(q, seconds),
                lang=self.ctx.say.lang,
                runner=lambda cmd: self.sh(cmd, timeout=180).ok,
            )
            if ok and msg == virtual_cam_driver.DECLINED:
                return None
            ok = drv_ok and ok
        return ok

    def driver_ok(self, g):
        """False when a group's Windows driver is gone, so a repeat install puts it back."""
        if g.get("driver") != "virtual_cam" or not self.ctx.is_windows:
            return True
        from . import virtual_cam_driver
        return virtual_cam_driver.clsid_registered(virtual_cam_driver.driver_spec().get("clsid", ""))

    def imports_ok(self, g):
        mods = g.get("imports", [])
        if not mods:
            return True
        return self.sh([str(self.ctx.venv_python), "-c", "import " + ", ".join(mods)]).ok


@step
class OllamaStep(Step):
    name = "ollama"

    def run(self):
        c = self.ctx
        oc = self.cfg["ollama"]
        dot_ollama = Path(os.environ.get("USERPROFILE") or Path.home()) / ".ollama"
        fresh_dot = not dot_ollama.exists()
        folder = c.ours / oc["folder"]
        exe = folder / ("ollama.exe" if c.is_windows else "ollama")
        models = c.ours / oc["modelsFolder"]
        self.write_override(models)
        c.facts["ollamaExe"] = str(exe)
        c.facts.setdefault("pathDirs", []).append(str(folder))
        if exe.exists() and self.sh([str(exe), "--version"]).ok:
            raise Skip("skip_have", what="Ollama")
        self.say("ollama_get")
        dl = self.cfg["downloads"]
        z = c.dl.fetch(dl["ollama"]["url"], label="Ollama")
        c.dl.unzip(z, folder)
        for extra in (c.current_profile() or {}).get("ollamaPacks", ["ollama"])[1:]:     # e.g. the AMD ROCm files on top
            if extra in dl:
                z2 = c.dl.fetch(dl[extra]["url"], label="Ollama (%s)" % extra)
                import zipfile
                with zipfile.ZipFile(str(z2)) as zf:
                    zf.extractall(str(folder))
        if not self.sh([str(exe), "--version"]).ok:
            raise Abort("tool_broken", what="Ollama")
        if fresh_dot and dot_ollama.exists():
            c.manifest.add("folder", path=str(dot_ollama))

    def write_override(self, models):
        """This PC's own settings over config/local_ai.json (git-ignored): where the models live.
        Other keys a person set there are kept."""
        path = self.ctx.local / "local_ai.json"
        cur = self.ctx.read_json(path)
        cur["modelsDir"] = str(models)
        host = self.cfg["ollama"]["host"]
        if host != registry.load(CODE / "config" / "local_ai.json").get("host"):   # only when this PC uses another port (tests)
            cur["host"] = host
        models.mkdir(parents=True, exist_ok=True)
        self.ctx.save_json(path, cur)


@step
class ModelsStep(Step):
    name = "models"

    def run(self):
        c = self.ctx
        if not c.opt.models:
            raise Skip("skip_not_needed")
        oc = self.cfg["ollama"]
        host = oc["host"]
        env = c.path_env()
        env.update(OLLAMA_HOST=host, OLLAMA_MODELS=str(self.ctx.ours / oc["modelsFolder"]))
        exe = c.facts["ollamaExe"]
        base = "http://" + host
        dot_ollama = Path(os.environ.get("USERPROFILE") or Path.home()) / ".ollama"
        fresh_dot = not dot_ollama.exists()
        started = None
        if not self.http_ok(base + "/api/tags"):
            self.say("models_server")
            # the installer's own short-lived server, started straight from the exe with this PC's folders
            # (not through tools/ollama_serve.py: that one is for the hub and may be older than this installer)
            started = self.ctx.run.spawn([exe, "serve"], cwd=c.ours, env=env)
            for _ in range(60):
                if self.http_ok(base + "/api/tags"):
                    break
                time.sleep(1)
            else:
                self.ctx.run.kill(started)
                raise Abort("ollama_down", host=host)
        try:
            have = self.tags(base)
            for m in oc["models"]:
                if any(t == m["tag"] or t.startswith(m["tag"] + ":") for t in have):
                    self.say("skip_have", what=m["tag"])
                    continue
                self.say("model_get", tag=m["tag"], gb=m.get("approxGB", 3))
                res = self.sh([exe, "pull", m["from"]], env=env, on_line=self.pull_line)
                if not res.ok:
                    raise Abort("model_failed", tag=m["tag"], why=self.tail(res))
                if m["from"] != m["tag"]:
                    # tag it with the settings the voice app was tuned with (plain chat template, no thinking, temperature 0)
                    mf = c.local / "tmp" / ("%s.Modelfile" % m["tag"])
                    mf.parent.mkdir(parents=True, exist_ok=True)
                    mf.write_text("\n".join(["FROM " + m["from"]] + m.get("modelfile", [])) + "\n", encoding="utf-8")
                    res = self.sh([exe, "create", m["tag"], "-f", str(mf)], env=env)
                    if not res.ok:
                        raise Abort("model_failed", tag=m["tag"], why=self.tail(res))
            self.smoke_test(base, oc["models"][0]["tag"])
            self.pick_backend(env)
        finally:
            if started is not None:
                self.ctx.run.kill(started)
            if fresh_dot and dot_ollama.exists():
                c.manifest.add("folder", path=str(dot_ollama))

    def tags(self, base):
        try:
            with urllib.request.urlopen(base + "/api/tags", timeout=5) as r:
                return [m["name"] for m in json.loads(r.read().decode("utf-8")).get("models", [])]
        except Exception:                                  # noqa: BLE001
            return []

    def pull_line(self, line):
        m = re.search(r"(\d+)%", line)
        if m and int(m.group(1)) % 10 == 0 or "success" in line.lower():
            self.ctx.say.raw(line[:90])

    def smoke_test(self, base, tag):
        """One short real answer: proves the model loads on THIS PC and tells how long the first one takes."""
        body = json.dumps({"model": tag, "prompt": "สวัสดี", "stream": False, "options": {"num_predict": 8}}).encode()
        t0 = time.time()
        try:
            req = urllib.request.Request(base + "/api/generate", data=body, headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=600) as r:
                ok = bool(json.loads(r.read().decode("utf-8")).get("response"))
        except Exception:                                  # noqa: BLE001
            ok = False
        secs = round(time.time() - t0, 1)
        info = self.ctx.facts.get("hardware", {})
        info["firstAnswerSeconds"] = secs
        self.ctx.save_json(self.ctx.local / "install_hardware.json", info)
        if not ok:
            raise Abort("model_failed", tag=tag, why="no answer in %s s" % secs)
        self.say("model_ok", secs=secs)

    def pick_backend(self, env):
        """On a PC with only a built-in GPU, let tools/ollama_serve.py measure iGPU vs CPU once.
        Best effort: only when that script knows --bench."""
        script = self.ctx.ours / "tools" / "ollama_serve.py"
        try:
            if "--bench" not in script.read_text(encoding="utf-8"):
                return
        except OSError:
            return
        if not (self.ctx.current_profile() or {}).get("pickBackend"):
            return
        self.say("bench_run")
        self.sh([str(self.ctx.venv_python), str(script), "--bench"], env=env, cwd=self.ctx.ours, timeout=1500)


@step
class SpeechModels(Step):
    name = "speech_model"

    def run(self):
        c = self.ctx
        if not c.opt.models:
            raise Skip("skip_not_needed")
        names = self.cfg["speech"]["models"]
        self.say("speech_get", gb=self.cfg["speech"].get("approxGB", 3))
        cache = Path(os.environ.get("HF_HOME") or Path.home() / ".cache" / "huggingface")
        fresh = not cache.exists()
        res = self.sh([str(c.venv_python), str(Path(__file__).with_name("fetch_speech.py"))] + names,
                      on_line=lambda l: self.ctx.say.raw(l[:90]) if l.startswith(("ok", "get")) else None)
        for line in res.out.splitlines():
            if line.startswith("at "):                      # downloaded by this run (one already in the cache belongs to somebody else)
                c.manifest.add("folder", path=line[3:].strip())
        if fresh and cache.exists():                        # the empty shell goes too, unless another program keeps a model in it
            c.manifest.add("cache", path=str(cache), keepIf="hub/*--*")
        if not res.ok or res.out.count("ok ") < len(names):
            raise Abort("speech_failed", why=self.tail(res))


class NeedsSignin(Abort):
    """The clone was refused for lack of a GitHub login (private repository)."""


@step
class FriendApps(Step):
    name = "friend_apps"

    def run(self):
        c = self.ctx
        if not c.opt.friend_apps:
            raise Skip("skip_not_needed")
        env = c.path_env()
        done, failed, private = [], [], []
        for app in self.cfg["friendApps"]:
            try:
                self.one(app, env)
                done.append(app["name"])
            except NeedsSignin as e:
                private.append((app, e))                    # decided after the public ones are done, so nobody waits for a window
            except Abort as e:
                failed.append(app["name"])
                self.warn(e.key, **e.words)
        for app, first in private:
            try:
                self.one(app, env, signin=True, first=first)
                done.append(app["name"])
            except Abort as e:
                failed.append(app["name"])
                self.warn(e.key, **e.words)
        if failed:
            c.notes.append(("friend_skipped", {"apps": ", ".join(failed)}))
        if not done and failed:
            raise Skip("skip_none")

    def enable_booth_screen(self, path, port):
        data = path.read_bytes()
        if not re.search(rb"(?m)^\s*(?:export\s+)?PHOTOBOOTH_SCREEN_PORT\s*=", data):
            with path.open("ab") as config:
                config.write(f"\nPHOTOBOOTH_SCREEN_PORT={port}\n".encode("ascii"))
        if not re.search(rb"(?m)^\s*(?:export\s+)?PHOTOBOOTH_HUB_URL\s*=", data):
            with path.open("ab") as config:
                config.write(f"\nPHOTOBOOTH_HUB_URL=http://127.0.0.1:{self.ctx.hub_port}\n".encode("ascii"))

    def prepare_apoe_screen(self, app, folder, env):
        root = folder / ".local" / "Main"
        path = root / "config" / "photobooth.env"
        if not path.is_file():
            path.parent.mkdir(parents=True, exist_ok=True)
            python = folder / "backend" / ".venv" / "Scripts" / "python.exe"
            args = ["-m", "photobooth", "init-env", "--instance", "main", "--profile", "prod",
                    "--instance-root", str(root), "--frontend-dist", str(root / "frontend-dist"),
                    "--output", str(path)]
            result = self.sh([str(python), *args], cwd=folder, env=env)
            if not result.ok or not path.is_file():
                raise Abort("friend_update_failed", app=app["name"], why=self.tail(result, 4) or "Main settings were not created")
        self.enable_booth_screen(path, app["screenPort"])

    def prepare_installed_booth(self, app, folder, env):
        backend = folder / "backend"
        root = folder.parent
        config = root / "config" / "photobooth.env"
        python = backend / ".venv" / "Scripts" / "python.exe"
        if not config.is_file() or not python.is_file():
            raise Abort("friend_update_failed", app=app["name"], why="Main settings or Python is missing")
        install = self.sh([str(python), "-m", "pip", "install", "--disable-pip-version-check",
                           "--no-deps", "-r", "requirements-dev.lock"], cwd=backend, env=env, timeout=300)
        if not install.ok:
            raise Abort("friend_update_failed", app=app["name"], why=self.tail(install, 4))
        intent = ["--env-file", str(config), "--expect-root", str(root), "--expect-profile", "prod"]
        check = self.sh([str(python), "-m", "photobooth", "db-check", *intent], cwd=backend, env=env)
        if check.code == 3:
            for action in ("backup", "db-upgrade"):
                result = self.sh([str(python), "-m", "photobooth", action, *intent], cwd=backend, env=env)
                if not result.ok:
                    raise Abort("friend_update_failed", app=app["name"], why=self.tail(result, 4))
        elif not check.ok:
            raise Abort("friend_update_failed", app=app["name"], why=self.tail(check, 4))
        self.enable_booth_screen(config, app["screenPort"])

    def leave_setup_ref(self, git, folder, env):
        """Their source clone goes back to main after setup ran from a tag, so the next `pull --ff-only` has a branch.
        Returns "" or why it could not."""
        branch = self.sh([git, "-C", str(folder), "branch", "--show-current"], env=env)
        if branch.ok and not branch.out.strip():
            back = self.sh([git, "-C", str(folder), "switch", "main"], env=env)
            if not back.ok:
                return self.tail(back, 4) or "git switch main failed"
        return ""

    def follow_main(self, app, git, folder, env):
        """A copy made while its source stood on a tag has a `main` that follows nothing, and a plain pull refuses it."""
        if self.sh([git, "-C", str(folder), "rev-parse", "--abbrev-ref", "main@{upstream}"], env=env).ok:
            return
        remotes = self.sh([git, "-C", str(folder), "remote"], env=env).out.split()
        if len(remotes) != 1:
            raise Abort("friend_update_failed", app=app["name"], why="expected one git remote, found: %s" % (", ".join(remotes) or "none"))
        for args in (["fetch", remotes[0]], ["branch", "--set-upstream-to=%s/main" % remotes[0], "main"]):
            result = self.sh([git, "-C", str(folder), *args], env=env, timeout=300)
            if not result.ok:
                raise Abort("friend_update_failed", app=app["name"], why=self.tail(result, 4))

    def update_installed_booth(self, app, git, folder, env):
        self.follow_main(app, git, folder, env)
        updated = self.sh([git, "-C", str(folder), "pull", "--ff-only"], env=env, timeout=300)
        if not updated.ok:
            raise Abort("friend_update_failed", app=app["name"], why=self.tail(updated, 4))
        self.prepare_installed_booth(app, folder, env)
        self.build_friend_frontend(app, folder, env)

    def build_friend_frontend(self, app, folder, env):
        env = {**env, "PHOTOBOOTH_INSTANCE": "main"}
        frontend = folder / "frontend"
        if not (frontend / "package-lock.json").is_file():
            raise Abort("friend_update_failed", app=app["name"], why="Missing frontend lock file")
        npm = shutil.which("npm.cmd" if self.ctx.is_windows else "npm", path=env["PATH"])
        if not npm:
            raise Abort("friend_nonode", app=app["name"])
        for args in (["ci"], ["run", "build"]):
            result = self.sh([npm, *args], cwd=frontend, env=env, timeout=300)
            if not result.ok:
                raise Abort("friend_update_failed", app=app["name"], why=self.tail(result, 4))

    def can_signin(self):
        """Adding a new key on GitHub needs a person at the screen: not with --no-signin, a scheduled task, a pipe or a test."""
        chooser = self.ctx.chooser
        return bool(self.ctx.opt.signin and chooser and chooser.interactive())

    def one(self, app, env, signin=False, first=None):
        c = self.ctx
        folder = c.root / app["folder"]
        app_folder = c.root / app.get("appFolder", app["folder"])
        git = shutil.which("git")
        if not git:
            raise Abort("friend_nogit", app=app["name"])
        self.say("friend_get", app=app["name"])
        if (folder / ".git").exists():
            if app.get("setupRef"):                         # an earlier run was cut off during their setup
                stuck = self.leave_setup_ref(git, folder, env)
                if stuck:
                    raise Abort("friend_update_failed", app=app["name"], why=stuck)
            if app.get("adapter") == "photobooth-apoe":
                remote = self.sh([git, "-C", str(folder), "remote", "get-url", "origin"], env=env)
                old_urls = {"https://github.com/Mannaja78520/Photobooth-APOE.git",
                            "git@github.com:Mannaja78520/Photobooth-APOE.git"}
                if remote.ok and remote.out.strip() in old_urls:
                    for args in (["fetch", app["repo"], "main"], ["merge", "--ff-only", "FETCH_HEAD"],
                                 ["remote", "set-url", "origin", app["repo"]]):
                        result = self.sh([git, "-C", str(folder), *args], env=env, timeout=300)
                        if not result.ok:
                            raise Abort("friend_update_failed", app=app["name"], why=self.tail(result, 4))
            if not app.get("revision"):
                pulled = self.sh([git, "-C", str(folder), "pull", "--ff-only"], env=env, timeout=300)
                if not pulled.ok and app.get("adapter") == "photobooth-apoe":
                    # Older installs used a detached, verified revision. Join main only
                    # when Git can fast-forward and preserve the local port adjustments.
                    branch = self.sh([git, "-C", str(folder), "branch", "--show-current"], env=env)
                    if branch.ok and not branch.out.strip():
                        fetch = self.sh([git, "-C", str(folder), "fetch", "origin", "main"], env=env, timeout=300)
                        ancestor = fetch.ok and self.sh([git, "-C", str(folder), "merge-base", "--is-ancestor",
                                                       "HEAD", "FETCH_HEAD"], env=env).ok
                        if ancestor:
                            self.sh([git, "-C", str(folder), "switch", "main"], env=env)
                            branch = self.sh([git, "-C", str(folder), "branch", "--show-current"], env=env)
                            if branch.ok and not branch.out.strip():
                                self.sh([git, "-C", str(folder), "switch", "-c", "main", "HEAD"], env=env)
                            pulled = self.sh([git, "-C", str(folder), "pull", "--ff-only", "--set-upstream", "origin", "main"],
                                             env=env, timeout=300)
                if not pulled.ok:
                    raise Abort("friend_update_failed", app=app["name"], why=self.tail(pulled, 4))
        else:
            top = c.root / Path(app["folder"]).parts[0]
            new = not top.exists()
            try:
                self.ssh_clone(git, app, folder, env, first) if signin else self.clone(git, app, folder, env)
            finally:
                if new and top.exists():
                    c.manifest.add("folder", path=str(top))
            if app.get("revision"):
                checkout = self.sh([git, "-C", str(folder), "checkout", "--detach", app["revision"]], env=env)
                if not checkout.ok:
                    raise Abort("friend_setup", app=app["name"], why="Could not select the verified revision")
        if "node" in app.get("needs", []) and "node" not in c.facts:
            raise Abort("friend_nonode", app=app["name"])
        sha = self.sh([git, "-C", str(folder), "rev-parse", "HEAD"], env=env).out.strip()
        if app.get("revision") and sha != app["revision"]:
            # Existing NUC clone from before revision pinning: move to the verified commit if clean.
            status = self.sh([git, "-C", str(folder), "status", "--porcelain"], env=env).out.strip()
            if not status:
                self.sh([git, "-C", str(folder), "fetch", "--quiet", "origin"], env=env, timeout=300)
                if self.sh([git, "-C", str(folder), "checkout", "--detach", app["revision"]], env=env).ok:
                    sha = self.sh([git, "-C", str(folder), "rev-parse", "HEAD"], env=env).out.strip()
            if sha != app["revision"]:
                raise Abort("friend_setup", app=app["name"], why="Existing checkout is not the verified revision")
        if app.get("adapter") == "photobooth-apoe":
            try:
                configure_apoe(folder)
            except (OSError, ValueError) as e:
                raise Abort("friend_setup", app=app["name"], why=str(e)) from e
        stamp = c.local / ("friend_%s.stamp" % app["id"])
        # Apps like Photobooth refuse to re-run first-install into an existing Main folder
        if app.get("doneFile") and (app_folder / app["doneFile"]).exists():
            if app_folder != folder:
                self.update_installed_booth(app, git, app_folder, env)
            elif app.get("adapter") == "photobooth-apoe":
                self.prepare_apoe_screen(app, app_folder, env)
                self.build_friend_frontend(app, app_folder, env)
            if sha and not stamp.exists():
                stamp.write_text(sha + "\n", encoding="utf-8")
            self.say("skip_have", what=app["name"])
            return
        if sha and stamp.exists() and stamp.read_text(encoding="utf-8").strip() == sha:
            if app.get("machineUser"):
                self.ensure_machine_user(app, folder, env)
            if app.get("id") == "reconize":
                self.ensure_face_ov(folder, env)
            self.say("skip_have", what=app["name"])          # their setup ran on exactly this version
            return
        # --only friend_apps skips the hardware step: use what an earlier run saved, else the safe CPU mode
        hw = c.facts.get("hardware") or c.read_json(c.local / "install_hardware.json")
        words = {"faceMode": hw.get("faceMode", "cpu"), "npm": str(Path(c.facts["node"]) / ("npm.cmd" if c.is_windows else "npm")) if "node" in c.facts else "npm"}
        if app.get("needsPython"):
            self.ensure_python(app, env)
        if app.get("nodeCopy"):
            self.ensure_node_copy(app, env)
        if app.get("setupRef"):
            tag = self.sh([git, "-C", str(folder), "checkout", "--detach", app["setupRef"]], env=env)
            if not tag.ok:
                raise Abort("friend_setup", app=app["name"], why=self.tail(tag, 4))
        stuck = ""
        try:
            res, seen, gen_pw = self.run_setup(app, folder, env, words)
        finally:
            if app.get("setupRef"):
                stuck = self.leave_setup_ref(git, folder, env)
        if not res.ok or stuck:                             # their own failure is the one worth reading
            raise Abort("friend_setup", app=app["name"], why=stuck if res.ok else self.tail(res, 4))
        # Preserve the friend's signed first-install baseline, then reach main
        # before the installer exposes the new app in the Hub.
        if app_folder != folder and (app_folder / ".git").exists():
            self.update_installed_booth(app, git, app_folder, env)
        elif app.get("adapter") == "photobooth-apoe":
            self.prepare_apoe_screen(app, app_folder, env)
        if sha:
            stamp.write_text(sha + "\n", encoding="utf-8")
        if app.get("machineUser"):
            self.ensure_machine_user(app, folder, env)
        if app.get("id") == "reconize":
            self.ensure_face_ov(folder, env)
        if gen_pw is not None:
            note = c.local / ("%s_first_login.txt" % app["id"])
            note.write_text("username: admin\npassword: %s\n" % gen_pw, encoding="utf-8")
            c.notes.append(("friend_password", {"app": app["name"], "file": str(note)}))
        elif app.get("secretNote"):
            keep = [l for l in seen if re.search(r"password|รหัส", l, re.I)]
            if keep:
                note = c.local / ("%s_first_login.txt" % app["id"])
                note.write_text("\n".join(keep) + "\n", encoding="utf-8")
                c.notes.append(("friend_password", {"app": app["name"], "file": str(note)}))

    def run_setup(self, app, folder, env, words):
        """Runs THEIR setup script; returns (result, every line it printed, the password we made for it or None)."""
        c = self.ctx
        cmd = [w.format(**words) for w in app["setup"]]
        script = next((w for w in cmd if w.endswith(".ps1")), None)
        if script and not (folder / script.replace("\\", "/")).exists():
            raise Abort("friend_nosetup", app=app["name"], file=script)
        outside = [p for p in (Path(os.path.expanduser(o)) for o in app.get("outside", [])) if not p.exists()]
        seen = []
        gen_pw = secrets.token_urlsafe(12) if app.get("stdinPassword") else None
        extra = {"stdin_text": gen_pw + "\n"} if gen_pw is not None else {}
        res = self.sh(cmd, cwd=folder, env=env, timeout=3600,
                      on_line=lambda l: (seen.append(l), self.ctx.say.raw(l[:90]))[0] if self.interesting(l) else seen.append(l),
                      **extra)
        for p in outside:                                  # what their setup keeps in the user's own folder (face models ...)
            if p.exists():
                c.manifest.add("folder", path=str(p))
        return res, seen, gen_pw

    def ensure_face_ov(self, folder, env):
        """On Intel NPU / iGPU PCs (openvino runtime), install OpenVINO into Reconize and benchmark NPU/iGPU vs CPU once."""
        c = self.ctx
        prof = c.current_profile() or {}
        if "openvino" not in (prof.get("runtimes") or []):
            return
        script = c.ours / "tools" / "face_ov_autotest.py"
        if not script.is_file():
            return
        py = str(c.venv_python) if c.venv_python.exists() else c.python
        self.sh([py, str(script), "--root", str(c.ours), "--friend", str(folder)],
                cwd=c.ours, env=env, timeout=600,
                on_line=lambda l: self.ctx.say.raw("    " + l[:90]))

    def ensure_node_copy(self, app, env):
        """Photobooth expects a plain (non-symlink) Node 24 copy at Dummy\\tools\\node24."""
        c = self.ctx
        dest = c.root / app["nodeCopy"]
        exe_name = "node.exe" if c.is_windows else "node"
        if (dest / exe_name).exists() or (dest / "bin" / "node").exists():
            return
        src = Path(c.facts["node"]) if "node" in c.facts else None
        if src and (src / exe_name).exists():
            ver = self.sh([str(src / exe_name), "--version"], env=env)
            if ver.ok and ver.out.strip().startswith("v24."):
                shutil.copytree(str(src), str(dest), dirs_exist_ok=True)
                return
        z = c.dl.fetch(self.cfg["downloads"]["node"]["url"], label="Node.js 24")
        c.dl.unzip(z, dest, strip_top=True)

    def clone(self, git, app, folder, env):
        """A clone that cannot hang: no hidden sign-in window or prompt (the NUC waited 18 minutes for one,
        2026-12-02), a stalled link ends after lowSpeedSeconds, and a few tries ride over a network blip."""
        g = self.cfg["friendGit"]
        folder.parent.mkdir(parents=True, exist_ok=True)
        cmd = [git, "-c", "http.lowSpeedLimit=%d" % g["lowSpeedBytes"], "-c", "http.lowSpeedTime=%d" % g["lowSpeedSeconds"],
               "clone"] + ([] if app.get("fullClone") else ["--depth", "1"]) + [app["repo"], str(folder)]
        env = dict(env, GIT_TERMINAL_PROMPT="0", GCM_INTERACTIVE="never")
        res = None
        for n in range(1, g["tries"] + 1):
            res = self.sh(cmd, env=env, timeout=g["cloneSeconds"])
            if res.ok:
                return
            if re.search(g["authPattern"], res.out, re.I):   # a private repo: trying again will not help, signing in will
                raise NeedsSignin("friend_clone", app=app["name"], why=self.tail(res, 3), repo=app["repo"], folder=str(folder))
            if n < g["tries"]:
                self.ctx.say.raw(self.ctx.say.text("friend_retry", n=n + 1, tries=g["tries"]))
                time.sleep(g["retrySeconds"])
        raise Abort("friend_clone", app=app["name"], why=self.tail(res, 3), repo=app["repo"], folder=str(folder))

    def ssh_clone(self, git, app, folder, env, first):
        """A private repo: this PC gets its own SSH key, the person adds it on GitHub once, then the clone goes over SSH."""
        g = self.cfg["friendGit"]
        key = GithubKey(self.sh, g["ssh"], Path(os.environ.get("USERPROFILE") or Path.home()), self.ctx.is_windows,
                        made=lambda f: self.ctx.manifest.add("file", path=str(f)))
        url = key.ssh_url(app["repo"])
        if not url:
            raise first
        if key.use_existing() or (key.import_from_drives(getattr(self.ctx.chooser, "secret", None)) and key.use_existing()):    # needs nobody at the screen
            self.say("friend_sshown", app=app["name"], name=key.key.name)
        elif not self.can_signin():                        # signing in or adding a key needs a person
            raise first
        elif self.browser_signin(git, app, folder, env):
            return
        elif not key.make():
            raise Abort("friend_nossh", app=app["name"])
        elif not key.accepted():
            self.say("friend_sshkey", app=app["name"], url=g["ssh"]["newKeyUrl"], pub=key.public(),
                     host=socket.gethostname(), minutes=max(1, g["ssh"]["waitSeconds"] // 60))
            key.open_page()
            if not key.wait():
                raise Abort("friend_sshwait", app=app["name"], url=g["ssh"]["newKeyUrl"])
            self.say("friend_sshok")
        cmd = [git, "-c", "core.sshCommand=" + key.ssh_command(), "clone", "--depth", "1", url, str(folder)]
        res = self.sh(cmd, env=dict(env, GIT_TERMINAL_PROMPT="0"), timeout=g["cloneSeconds"])
        if not res.ok:
            raise Abort("friend_clone", app=app["name"], why=self.tail(res, 3), repo=app["repo"], folder=str(folder))
        if self.ctx.opt.forget_key:                        # "install, then delete the key" (user 2026-12-02)
            key.forget()

    def browser_signin(self, git, app, folder, env):
        """One browser sign-in through Git Credential Manager (the NUC showed it works): the person only logs in, then the
        clone goes over https. True when the repo is cloned; False sends the caller on to the key-on-GitHub way."""
        g = self.cfg["friendGit"]
        self.say("friend_signin", app=app["name"], minutes=max(1, g["signInSeconds"] // 60))
        cmd = [git, "clone", "--depth", "1", app["repo"], str(folder)]
        return self.sh(cmd, env=dict(env, GIT_TERMINAL_PROMPT="0", GCM_INTERACTIVE="always"), timeout=g["signInSeconds"]).ok     # always: not inherited "never"

    def ensure_python(self, app, env):
        """Reconize's own setup looks for `py -3.13` (64-bit) only; put that Python there when it is missing."""
        ver = app["needsPython"]
        probe = lambda: self.sh(["py", "-" + ver, "-c", "import sys"], env=env).ok         # noqa: E731
        if not self.ctx.is_windows or probe():
            return
        self.say("friend_getpython", app=app["name"], ver=ver)
        with self.ctx.manifest.programs("Python"):
            self.get_python(ver, env, probe)
        if not probe():
            raise Abort("friend_nopython", app=app["name"], ver=ver)

    def get_python(self, ver, env, probe):
        key = "python" + ver.replace(".", "")
        if shutil.which("winget"):
            self.sh(["winget", "install", "--id", "Python.Python." + ver, "-e", "--silent", "--accept-package-agreements",
                     "--accept-source-agreements"], env=env, timeout=900)
        if not probe():
            exe = self.ctx.dl.fetch(self.cfg["downloads"][key]["url"], label="Python " + ver)
            self.sh([str(exe), "/quiet", "InstallAllUsers=0", "PrependPath=0", "Include_launcher=1", "Include_test=0", "Shortcuts=0"],
                    env=env, timeout=900)
        local = Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Python" / "Launcher"    # a per-user launcher is not on this run's PATH yet
        if local.is_dir():
            env["PATH"] = str(local) + os.pathsep + env.get("PATH", "")

    def ensure_machine_user(self, app, folder, env):
        """Provision a machine account (e.g. Reconize robot-hub) and write gitignored faces_login.json
        so MICE's face watcher never hits 401 after a one-command install. Safe to re-run."""
        c, mu = self.ctx, app["machineUser"]
        user = mu["username"]
        partner = mu["partnerKey"]
        login_path = c.ours / mu["loginFile"]
        existing = c.read_json(login_path)
        cur = existing.get(partner) if isinstance(existing.get(partner), dict) else {}
        if cur.get("username") == user and cur.get("password"):
            return
        script = folder / mu["script"]
        if not script.is_file():
            raise Abort("friend_machine_failed", app=app["name"], user=user, why="missing %s" % mu["script"])
        venv_py = folder / mu.get("venvPython", "")
        py = str(venv_py) if mu.get("venvPython") and venv_py.is_file() else str(c.venv_python)
        cwd = script.parent.parent
        res = self.sh([py, str(script), "create", "--username", user], cwd=cwd, env=env)
        if not res.ok and (res.code == 2 or "already exists" in res.out):
            res = self.sh([py, str(script), "reset", "--username", user], cwd=cwd, env=env)
        pw = self._parse_machine_password(res.out) if res.ok else ""
        if not res.ok or not pw:
            raise Abort("friend_machine_failed", app=app["name"], user=user, why=self.tail(res, 2) or "no password returned")
        existing[partner] = {"username": user, "password": pw}
        c.save_json(login_path, existing)
        self.say("friend_machine_ok", app=app["name"], user=user)

    @staticmethod
    def _parse_machine_password(text):
        lines = [l.strip() for l in (text or "").splitlines() if l.strip()]
        for i, line in enumerate(lines):
            if "password" in line.lower() and i + 1 < len(lines):
                return lines[i + 1]
        return ""

    @staticmethod
    def interesting(line):
        return bool(re.search(r"^(==>|\[|OK|Done|Creating|Installing|password)", line, re.I))


@step
class Launchers(Step):
    name = "launchers"

    def run(self):
        c = self.ctx
        if not c.is_windows:
            raise Skip("skip_not_needed")
        sup = c.ours / "main_python" / "supervisor.py"
        pyw, py = str(c.venv_pythonw), str(c.venv_python)
        sc = self.cfg["shortcuts"]
        items = [(sc["hub"], pyw, " ".join(['"%s"' % sup, "--open-page"] + c.port_args()), str(c.ours / "main_python"))]
        items.append((sc.get("network", "Fix MICE network"), pyw, '"%s"' % (c.ours / "tools" / "fix_network.py"), str(c.ours)))
        # Data-driven optional shortcuts (e.g. MICE Lab Test) from config/install_optional.json
        opt_sc = registry.load(CODE / "config" / "install_optional.json", {}).get("shortcuts", [])
        for entry in opt_sc:
            if not isinstance(entry, dict) or (entry.get("windowsOnly") and not c.is_windows):
                continue
            name, launcher = str(entry.get("name", "")).strip(), str(entry.get("launcher", "")).strip()
            if name and launcher:
                target = c.ours / launcher
                items.append((name, str(target), str(entry.get("args", "")), str(target.parent)))
        for name, text in (("Update MICE.bat", self.update_bat()), ("Uninstall MICE.bat", self.uninstall_bat())):
            c.manifest.add("file", path=str(c.root / name))
            (c.root / name).write_text(text, encoding="utf-8", newline="")
        if c.ours.parent == c.root:          # the AIs open the folder above the repo: their rules go there too
            sys.path.insert(0, str(c.ours / "tools"))
            import gemini_guard
            import git_guard
            hooks = git_guard.hooks_dir(str(c.ours))
            if hooks:
                git_guard.install(hooks)
            gemini_guard.write_parent(c.ours, create=True)
            said = [gemini_guard.install(Path.home() / ".gemini" / "config", c.ours.as_posix())]
            said += gemini_guard.install_others(c.ours).values()
            for why in said:
                if "left alone" in why:
                    self.warn("guard_failed", why=why)
        ps = c.local / "tmp" / "make_shortcuts.ps1"
        ps.parent.mkdir(parents=True, exist_ok=True)
        ps.write_text(self.ps_script(items, str(c.ours / "main_python" / "nong.ico"), sc.get("remove", [])), encoding="utf-8-sig")
        res = self.sh(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(ps)])
        if not res.ok:
            raise Abort("shortcut_failed", why=self.tail(res))

    def update_bat(self):
        c = self.ctx
        supervisor = c.ours / "main_python" / "supervisor.py"
        install = c.ours / "tools" / "install_MICE.py"
        ports = c.port_args()
        stop = " ".join([f'"{c.venv_python}" "{supervisor}" --stop', *ports])
        reopen = " ".join([f'start "" "{c.venv_pythonw}" "{supervisor}" --open-page', *ports])
        setup = " ".join([f'"{c.venv_python}" "{install}" --root "{c.root}"', *c.repeat_args()])
        lines = ["@echo off", "title MICE update", "chcp 65001 >nul",
                 "echo Updating MICE. Please wait...",
                 f'if exist "{c.root / ".tools" / "git" / "cmd" / "git.exe"}" set "PATH={c.root / ".tools" / "git" / "cmd"};%PATH%"',
                 f'git -C "{c.ours}" pull --ff-only',
                 "if errorlevel 1 goto pull_failed",
                 stop, setup, "if errorlevel 1 goto setup_failed",
                 "pause", "exit /b 0",
                 ":pull_failed", "echo Could not download the MICE update. See the Git error above.",
                 "pause", "exit /b 1",
                 ":setup_failed", "echo MICE setup failed. Reopening the Hub.",
                 reopen, "pause", "exit /b 1"]
        return "\r\n".join(lines) + "\r\n"

    def uninstall_bat(self):
        """Runs a COPY of uninstall.ps1: the folder this .bat and the script sit in is what gets deleted."""
        c = self.ctx
        lines = ["@echo off", "title MICE uninstall", "chcp 65001 >nul", 'cd /d "%TEMP%"',
                 'copy /y "%s" "%%TEMP%%\\mice_uninstall.ps1" >nul' % (c.ours / "uninstall.ps1"), 'set "MICE_ROOT=%s"' % c.root,
                 'start "MICE uninstall" powershell -NoProfile -ExecutionPolicy Bypass -NoExit -File "%TEMP%\\mice_uninstall.ps1" & exit']
        return "\r\n".join(lines) + "\r\n"

    @staticmethod
    def ps_script(items, icon, remove=()):
        q = lambda s: "'" + str(s).replace("'", "''") + "'"           # noqa: E731
        out = ["$ErrorActionPreference = 'Stop'", "$sh = New-Object -ComObject WScript.Shell",
               "$desk = [Environment]::GetFolderPath('Desktop')"]
        for old in remove:                                       # icons an older install made; never anything else
            out.append("Remove-Item -LiteralPath (Join-Path $desk %s) -ErrorAction SilentlyContinue" % q(old))
        for name, target, args, wd in items:
            if target is None:                                   # an internet shortcut
                out.append("Set-Content -Path (Join-Path $desk %s) -Value ('[InternetShortcut]' + [Environment]::NewLine + 'URL=' + %s) -Encoding ASCII"
                           % (q(name + ".url"), q(args)))
                continue
            out += ["$l = $sh.CreateShortcut((Join-Path $desk %s))" % q(name + ".lnk"),
                    "$l.TargetPath = %s" % q(target), "$l.Arguments = %s" % q(args),
                    "$l.WorkingDirectory = %s" % q(wd or str(Path(target).parent)),
                    "$l.IconLocation = %s" % q(icon), "$l.Save()"]
        return "\r\n".join(out) + "\r\n"


@step
class KeepAwake(Step):
    name = "keep_awake"

    def run(self):
        c = self.ctx
        if not c.opt.keep_awake or not c.is_windows:
            raise Skip("skip_not_needed")
        ka = self.cfg["keepAwake"]
        for setting, key, sub, item in (("standby-timeout-ac", "standbyMinutesAc", "SUB_SLEEP", "STANDBYIDLE"),
                                        ("hibernate-timeout-ac", "hibernateMinutesAc", "SUB_SLEEP", "HIBERNATEIDLE"),
                                        ("monitor-timeout-ac", "monitorMinutesAc", "SUB_VIDEO", "VIDEOIDLE")):
            before = self.seconds_now(sub, item)
            if before is not None:
                c.manifest.add("power", setting=setting, sub=sub, item=item, before=before, set=ka[key] * 60)
            self.sh(["powercfg", "/change", setting, str(ka[key])])
        self.say("awake_ok")

    def seconds_now(self, sub, item):
        """The value on mains power now: the last two 0x numbers powercfg prints are mains and battery, in any language."""
        got = re.findall(r"0x([0-9a-fA-F]{8})\b", self.sh(["powercfg", "/query", "SCHEME_CURRENT", sub, item]).out)
        return int(got[-2], 16) if len(got) >= 2 else None


@step
class Firewall(Step):
    name = "firewall"

    def run(self):
        c = self.ctx
        if not c.is_windows:
            raise Skip("skip_not_needed")
        ports = firewall.collect_ports(self.cfg, c.ours, c.hub_port)
        got = firewall.ensure(lambda cmd: self.sh(cmd), c.local / "tmp", ports)
        if got == "have":
            raise Skip("skip_done")
        if got != "done":
            raise Abort("firewall_declined" if got == "declined" else "firewall_failed", ports=",".join(map(str, ports)))
        self.say("firewall_ok", ports=",".join(map(str, ports)))


def windows_user():
    """Who is installing, read BEFORE any Windows "Yes" window (an admin's window may belong to someone else)."""
    name, domain = os.environ.get("USERNAME", ""), os.environ.get("USERDOMAIN", "")
    return domain + "\\" + name if name and domain else name


@step
class Autostart(Step):
    name = "autostart"

    def run(self):
        c = self.ctx
        if not c.opt.autostart or not c.is_windows:
            raise Skip("skip_not_needed")
        a = self.cfg["autostart"]
        sup = c.ours / "main_python" / "supervisor.py"
        ps = c.local / "tmp" / "autostart.ps1"
        ps.parent.mkdir(parents=True, exist_ok=True)
        name = c.opt.task_name or a["taskName"]
        boot = c.opt.boot_start
        run = ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass"]
        path = c.opt.open_path or a.get("openPath", "")
        page = [] if path.lower() in ("", "none") else ["--open-page", "--page-path", path]
        start = ['"%s"' % sup] + c.port_args()
        # an earlier --boot-start stays: a plain repair or update must not turn it back into sign-in only
        if not boot and self.sh(run + ["-Command", self.has_boot_trigger(name)]).code == 10:
            self.page_at_signin(run, ps, name, " ".join(start + page) if page else "")
            raise Skip("skip_done")

        def register(at_boot):
            # a power-on start has no desktop to open a page on: sign-in does that through its own shortcut
            ps.write_text(self.ps_script(name, str(c.venv_pythonw), " ".join(start if at_boot else start + page), str(c.ours / "main_python"),
                                         a["delaySeconds"], boot=at_boot, user=windows_user()), encoding="utf-8-sig")
            elevate = at_boot and not firewall.is_admin()          # a power-on task needs one "Yes" from Windows
            return self.sh(firewall.elevate_command(ps) if elevate else run + ["-File", str(ps)])

        res = register(boot)
        if boot and not res.ok:
            self.warn("autostart_boot_failed")
            boot, res = False, register(False)
        if not res.ok:
            raise Abort("autostart_failed", why=self.tail(res))
        self.page_at_signin(run, ps, name, " ".join(start + page) if boot and page else "")
        self.say("autostart_boot_ok" if boot else "autostart_ok")

    def page_at_signin(self, run, ps, task, args):
        """A shortcut in the person's Startup folder that opens the page; no args = remove it."""
        ps.write_text(self.page_script(task, str(self.ctx.venv_pythonw), args, str(self.ctx.ours / "main_python")),
                      encoding="utf-8-sig")
        if not self.sh(run + ["-File", str(ps)]).ok:
            self.warn("autostart_page_failed")

    @staticmethod
    def page_script(task, exe, args, wd):
        q = lambda s: "'" + str(s).replace("'", "''") + "'"           # noqa: E731
        lines = ["$ErrorActionPreference = 'Stop'",
                 "$lnk = Join-Path ([Environment]::GetFolderPath('Startup')) %s" % q(str(task) + " page.lnk")]
        if args:
            lines += ["$l = (New-Object -ComObject WScript.Shell).CreateShortcut($lnk)",
                      "$l.TargetPath = %s" % q(exe), "$l.Arguments = %s" % q(args),
                      "$l.WorkingDirectory = %s" % q(wd), "$l.Save()"]
        else:
            lines += ["if (Test-Path $lnk) { Remove-Item $lnk }"]
        return "\r\n".join(lines) + "\r\n"

    @staticmethod
    def has_boot_trigger(task):
        """Exit code 10 = the task is there and already starts at power-on."""
        return ("if ((Get-ScheduledTask -TaskName '%s' -ErrorAction SilentlyContinue).Triggers | Where-Object "
                "{ $_.CimClass.CimClassName -eq 'MSFT_TaskBootTrigger' }) { exit 10 }" % str(task).replace("'", "''"))

    @staticmethod
    def ps_script(task, exe, args, wd, delay, boot=False, user=""):
        """boot: also start at power-on, with nobody signed in (S4U: no password is stored). The program then
        runs in Windows' hidden session, so what needs a desktop or speakers may not work there."""
        q = lambda s: "'" + str(s).replace("'", "''") + "'"           # noqa: E731
        return "\r\n".join([
            "$ErrorActionPreference = 'Stop'",
            "$act = New-ScheduledTaskAction -Execute %s -Argument %s -WorkingDirectory %s" % (q(exe), q(args), q(wd)),
            "$me = %s" % (q(user) if user else "$env:USERNAME"),
            "$trg = @(New-ScheduledTaskTrigger -AtLogOn -User $me)",
            *(["$trg += New-ScheduledTaskTrigger -AtStartup"] if boot else []),
            "foreach ($t in $trg) { $t.Delay = 'PT%dS' }" % int(delay),
            # a hub that stops is brought back by the supervisor; if the supervisor itself dies, Windows restarts it
            "$set = New-ScheduledTaskSettingsSet -RestartCount 99 -RestartInterval (New-TimeSpan -Minutes 1) "
            "-ExecutionTimeLimit ([TimeSpan]::Zero) -MultipleInstances IgnoreNew -StartWhenAvailable "
            "-AllowStartIfOnBatteries -DontStopIfGoingOnBatteries",
            "$pri = New-ScheduledTaskPrincipal -UserId $me -LogonType %s -RunLevel Limited" % ("S4U" if boot else "Interactive"),
            "Register-ScheduledTask -TaskName %s -Action $act -Trigger $trg -Settings $set -Principal $pri -Force | Out-Null" % q(task),
        ]) + "\r\n"


@step
class FirstStart(Step):
    name = "first_start"

    def run(self):
        c = self.ctx
        if not c.opt.start_hub:
            raise Skip("skip_not_needed")
        port = c.hub_port
        url = "http://127.0.0.1:%d/api/version" % port
        if self.http_ok(url):
            self.say("hub_already")
        else:
            self.say("hub_starting")
            sup = c.ours / "main_python" / "supervisor.py"
            c.run.start_detached([str(c.venv_pythonw if c.is_windows else c.venv_python), str(sup), "--open-page"] + c.port_args(),
                                 cwd=c.ours / "main_python", env=c.path_env())
            for _ in range(180):
                if self.http_ok(url):
                    break
                time.sleep(1)
            else:
                raise Abort("hub_no_answer", log=str(c.logs / "hub.log"))
        lan = lan_ip()
        if lan.startswith("127."):                          # no network at the moment: do not print the same address twice
            self.say("hub_up_local", url="http://127.0.0.1:%d/" % port)
        else:
            self.say("hub_up", url="http://127.0.0.1:%d/" % port, lan="http://%s:%d/" % (lan, port))
        for app in self.cfg["friendApps"]:                  # tell the hub where the friend apps are (best effort)
            folder = c.root / app.get("appFolder", app["folder"])
            # only an app whose setup finished: a half-installed one would show a tile that does not work (NUC 2026-12-02)
            if folder.is_dir() and (c.local / ("friend_%s.stamp" % app["id"])).exists():
                c.run.run([str(c.venv_python), str(c.ours / "tools" / "add_app.py"), str(folder)],
                          env=dict(os.environ, MICE_HUB="http://127.0.0.1:%d" % port))


@step
class VerifyStep(Step):
    name = "verify"

    def run(self):
        c = self.ctx
        if not c.opt.start_hub:
            raise Skip("skip_not_needed")
        vcfg = self.cfg.get("verify") or {}
        if not vcfg:
            raise Skip("skip_not_needed")
        verifier = PostInstallVerifier(c, vcfg, ffmpeg_found=FfmpegStep(c).found)
        passed, failures = verifier.run()
        if failures:
            summary = "; ".join("%s (%s)" % (n, w) for n, w in failures)
            raise Abort("verify_failed", failures=summary)
        self.say("verify_ok", count=passed)


def lan_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()
