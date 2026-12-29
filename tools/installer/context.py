"""What every step shares: the folder, the options, the words, and the way it talks to the PC."""
import json
import os
import sys
import time
from pathlib import Path

TOOLS = Path(__file__).resolve().parent.parent
CODE = TOOLS.parent
sys.path.insert(0, str(TOOLS))
import registry  # noqa: E402
from .manifest import Manifest  # noqa: E402
from .profiles import Profiles  # noqa: E402

TEXT = CODE / "config" / "install_text.json"


class Abort(Exception):
    """The install cannot go on. `key` is a message in config/install_text.json."""

    def __init__(self, key, **words):
        super().__init__(key)
        self.key, self.words = key, words


class Skip(Exception):
    """A step has nothing to do on this PC (says why, in plain words)."""

    def __init__(self, key="skip_done", **words):
        super().__init__(key)
        self.key, self.words = key, words


class Messenger:
    """Plain-language lines in Thai or English. `warn` and `fail` print BOTH so nobody is left guessing."""

    def __init__(self, lang="th", out=None, log=None, text_path=TEXT):
        self.table = registry.load(text_path)
        self.lang = lang if lang in self.table else "th"
        self.out = out or sys.stdout
        self.log = log                                     # a callable(str) that also keeps the line
        self._last_bar = 0.0

    def text(self, key, lang=None, **words):
        row = self.table.get(lang or self.lang, {})
        s = row.get(key) or self.table.get("en", {}).get(key) or key
        try:
            return s.format(**words)
        except (KeyError, IndexError):
            return s

    def _emit(self, line):
        try:
            print(line, file=self.out, flush=True)
        except UnicodeEncodeError:
            print(line.encode("ascii", "replace").decode("ascii"), file=self.out, flush=True)
        if self.log:
            self.log(line)

    def say(self, key, **words):
        self._emit(self.text(key, **words))

    def step(self, n, total, key, **words):
        self._emit("")
        self._emit("[%d/%d] %s" % (n, total, self.text(key, **words)))

    def warn(self, key, **words):
        self._emit("  ! " + self.text(key, **words))

    def both(self, key, **words):
        """Thai then English (errors, the final summary)."""
        for lang in ("th", "en"):
            self._emit("  " + self.text(key, lang=lang, **words))

    def raw(self, line):
        self._emit("    " + line)

    def progress(self, label, done, total):
        """One updating line for a download; at most 4 updates a second."""
        now = time.time()
        if done < total and now - self._last_bar < 0.25:
            return
        self._last_bar = now
        pct = int(done * 100 / total) if total else 0
        mb = done / 1048576.0
        line = "    %s  %d%%  (%.0f MB)" % (label, pct, mb) if total else "    %s  %.0f MB" % (label, mb)
        try:
            self.out.write("\r" + line + (" " * 8) + ("\n" if total and done >= total else ""))
            self.out.flush()
        except (OSError, ValueError, UnicodeEncodeError):
            pass
        if self.log and (done >= total or not total):
            self.log(line)


class Options:
    """What the person (or a test) asked for on the command line."""

    def __init__(self, **kw):
        self.lang = kw.get("lang", "th")
        self.only = kw.get("only") or []
        self.skip = kw.get("skip") or []
        self.dry_run = bool(kw.get("dry_run"))
        self.autostart = kw.get("autostart", True)
        self.boot_start = bool(kw.get("boot_start"))
        self.open_path = kw.get("open_path") or ""      # "" = config default, "none" = open no page at sign-in
        self.keep_awake = kw.get("keep_awake", True)
        self.friend_apps = kw.get("friend_apps", True)
        self.models = kw.get("models", True)
        self.start_hub = kw.get("start_hub", True)
        self.allow_non_windows = bool(kw.get("allow_non_windows"))
        self.task_name = kw.get("task_name") or ""
        self.hub_port = kw.get("hub_port")                 # tests: a spare port
        self.profile = kw.get("profile") or ""             # a profile id, or "auto"/"" to take the suggestion
        self.ask_profile = bool(kw.get("ask_profile"))     # show the menu again even if a choice was saved
        self.optional = kw.get("optional") or ""            # add-ons: "all", "none" or ids with commas; empty = ask / recommended
        self.ask_optional = bool(kw.get("ask_optional"))    # ask again even if an earlier answer was saved
        self.forget_key = bool(kw.get("forget_key"))        # remove a key this run copied to ~/.ssh once the clone is done
        self.signin = kw.get("signin", True)               # a private friend repo may open ONE browser sign-in (never when nobody is there)


class Context:
    """Paths + config + the doers. A test builds one with fakes for runner, downloader and net."""

    def __init__(self, root, config, options, say, runner, downloader, net, hardware, python=None, is_windows=None, ours=None,
                 chooser=None, profiles=None, manifest=None):
        self.root = Path(root)
        self.config = config
        self.opt = options
        self.say = say
        self.run = runner
        self.dl = downloader
        self.net = net
        self.hw = hardware
        self.python = python or sys.executable          # the Python that started the installer
        self.is_windows = (os.name == "nt") if is_windows is None else is_windows
        self.ours = Path(ours) if ours else self.root / config["ourFolder"]
        self.local = self.ours / ".local"
        self.logs = self.local / "logs"
        self.venv = self.local / "venv"
        # what this run puts on the PC (uninstall.ps1 reads it); a test that gives none writes inside its own folder
        self.manifest = manifest or Manifest(self.local / "install_manifest.jsonl", self.root)
        self.facts = {}                                    # what earlier steps learned (hardware, node dir ...)
        self.notes = []                                    # lines for the final summary (passwords, skipped apps)
        self.chooser = chooser                             # asks the person (None: nobody is asked)
        self.profiles = profiles or Profiles(CODE, self.local / "install_profile.json")   # the kinds of PC (config/install_profiles.json)
        self.profile = None                                # the chosen profile entry (set by the hardware step)

    # ---- paths used by several steps ----------------------------------------------------------
    @property
    def venv_python(self):
        return self.venv / ("Scripts/python.exe" if self.is_windows else "bin/python")

    @property
    def venv_pythonw(self):
        return self.venv / ("Scripts/pythonw.exe" if self.is_windows else "bin/python")

    @property
    def hub_port(self):
        return int(self.opt.hub_port or self.config.get("hubPort", 8642))

    def current_profile(self):
        """The chosen kind of PC: this run's choice, else the one saved last time (a run with --only skips the choosing)."""
        if self.profile:
            return self.profile
        pid = self.profiles.saved()
        if not pid:
            return None
        try:                                                # the processor's layers, from what this PC showed last time
            kinds = json.loads((self.local / "install_hardware.json").read_text(encoding="utf-8")).get("kinds")
        except (OSError, ValueError):
            kinds = None
        return self.profiles.layered(self.profiles.get(pid), kinds)

    def port_args(self):
        """['--port', 'N'] for the supervisor when this install uses another hub port than the default."""
        return ["--port", str(self.opt.hub_port)] if self.opt.hub_port else []

    def repeat_args(self):
        """The options that make THIS install different from the default, for the Update MICE.bat that runs it again."""
        args = self.port_args()
        default = registry.load(CODE / "config" / "local_ai.json").get("host")
        if self.config["ollama"]["host"] != default:
            args += ["--ollama-host", self.config["ollama"]["host"]]
        return args

    def path_env(self, extra_dirs=()):
        """os.environ with our tool folders first on PATH (Node, Ollama), so friend setups find them."""
        env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8", HF_HUB_DISABLE_SYMLINKS_WARNING="1")   # Windows without symlinks: harmless warning, 8 log lines
        dirs = [str(d) for d in extra_dirs] + [str(d) for d in self.facts.get("pathDirs", [])]
        env["PATH"] = os.pathsep.join(dirs + [env.get("PATH", "")])
        return env

    def stay_awake(self):
        """No sleep while the install runs (an hour on a slow line, and a new PC sleeps after 15 minutes). Ends with this program."""
        if self.is_windows and not self.opt.dry_run:
            import ctypes
            ctypes.windll.kernel32.SetThreadExecutionState(0x80000001)      # ES_CONTINUOUS | ES_SYSTEM_REQUIRED

    def keep_caches_inside(self, env):
        """Download caches (pip, npm ...) go into our folder, so they leave with it. A PC that already has such a cache
        keeps using its own: that one belongs to other programs too (config install.json "caches")."""
        for c in self.config.get("caches", []):
            if env.get(c["env"]) or Path(os.path.expandvars(c["usual"])).exists():
                continue
            env[c["env"]] = str(self.local / "cache" / c["folder"])

    def save_json(self, path, data):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")

    def read_json(self, path, default=None):
        try:
            return json.loads(Path(path).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {} if default is None else default
