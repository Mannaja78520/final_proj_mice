"""Runs the steps in the order config/install.json says, keeps the log, prints the summary."""
import time
import traceback
from datetime import datetime

from .context import Abort, Skip
from .steps import REGISTRY


class Installer:
    def __init__(self, ctx):
        self.ctx = ctx
        self.say = ctx.say
        self.results = []                                   # [(step name, "ok"|"have"|"skip"|"warn"|"fail")]
        self._buffer = []
        self.why = ""                                       # the step that stopped the install and its reason, in English
        self.say.log = self.log
        ctx.run.log = self.log

    # ---- the log (starts in memory; goes to the file as soon as the folder exists) ---------------
    @property
    def log_file(self):
        return self.ctx.logs / "install.log"

    def log(self, line):
        stamp = datetime.now().strftime("%H:%M:%S")
        self._buffer.append("%s %s" % (stamp, line))
        try:
            self.log_file.parent.mkdir(parents=True, exist_ok=True)
            with open(self.log_file, "a", encoding="utf-8") as f:
                f.write("\n".join(self._buffer) + "\n")
            self._buffer = []
        except OSError:
            pass                                            # folder not usable yet: kept in memory

    def names(self):
        c = self.ctx
        names = [n for n in c.config["steps"] if n in REGISTRY]
        if c.opt.only:
            names = [n for n in names if n in c.opt.only]
        return [n for n in names if n not in c.opt.skip]

    def status_of(self, key):
        """How a step that ended with Skip(key) is shown: "have" = checked and already installed, "warn" = something is
        missing, else "skip" = not needed here (config install.json haveKeys / warnKeys; "skipped" read as "not done")."""
        c = self.ctx.config
        if key in c.get("haveKeys", ["skip_have", "skip_done"]):
            return "have"
        return "warn" if key in c.get("warnKeys", ["skip_none"]) else "skip"

    # ---- one run ---------------------------------------------------------------------------------
    def run(self):
        c, names = self.ctx, self.names()
        if c.opt.dry_run:
            self.say.log = None                             # a dry run writes nothing, not even the log
            self.say.say("dry_title")
            for i, n in enumerate(names, 1):
                self.say.step(i, len(names), "step_" + n)
            return 0
        self.log("=== install started %s, root %s ===" % (datetime.now().isoformat(timespec="seconds"), c.root))
        if not any(r.get("kind") in ("folder", "legacy") for r in c.manifest.rows()) and (c.local / "install_requirements.txt").exists():
            c.manifest.add("legacy")                        # installed before the list existed: uninstall.ps1 goes by the known folder names
        self.say.say("banner")
        optional = set(c.config.get("optionalSteps", []))
        code = 0
        for i, name in enumerate(names, 1):
            self.say.step(i, len(names), "step_" + name)
            t0 = time.time()
            try:
                REGISTRY[name](c).run()
                self.results.append((name, "ok"))
            except Skip as s:
                self.say.say(s.key, **s.words)
                self.results.append((name, self.status_of(s.key)))
            except Abort as a:
                code = self.fail(name, a, name in optional) or code
                if code:
                    break
            except KeyboardInterrupt:
                self.say.both("interrupted")
                self.ended(130, "%s: stopped by the person" % name)
                return 130
            except Exception as e:                          # noqa: BLE001 - never a raw traceback for a newcomer
                self.log(traceback.format_exc())
                code = self.fail(name, Abort("unexpected", why="%s: %s" % (type(e).__name__, str(e)[:120])), name in optional) or code
                if code:
                    break
            self.log("  (%s took %.0f s)" % (name, time.time() - t0))
        self.summary(code)
        self.ended(code, self.why)
        return code

    def ended(self, code, why=""):
        """The last line of every run, for programs: the deploy test reads it (tools/deploy_vm/guest.ps1). No line = the run was cut off."""
        self.log("=== install ended, code %d%s ===" % (code, " | " + " ".join(why.split()) if why else ""))

    def fail(self, name, abort, is_optional):
        if is_optional:
            self.say.warn(abort.key, **abort.words)
            self.results.append((name, "warn"))
            return 0
        self.say.both(abort.key, **abort.words)
        self.why = "%s: %s" % (name, self.say.text(abort.key, lang="en", **abort.words))
        self.results.append((name, "fail"))
        return 1

    def summary(self, code):
        s = self.say
        s._emit("")
        s._emit("=" * 60)
        for name, st in self.results:
            s._emit("  %-14s %s" % (name, s.text("st_" + st)))
        s._emit("")
        warned = any(st == "warn" for _, st in self.results)
        if code:
            s.both("sum_fail")
        else:
            s.say("sum_warn" if warned else "sum_ok")
        for key, words in self.ctx.notes:
            s.say(key, **words)
        if not code:
            s.say("sum_login")
            if ("launchers", "ok") in self.results:
                s.say("sum_shortcuts")
        s.say("sum_log", file=str(self.log_file))
