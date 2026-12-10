"""Fast-forward an opted-in app and run setup for changed dependency files."""
import fnmatch
import os
import re
import subprocess
import tempfile
from pathlib import Path

NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0
SETUP_TIMEOUT = 300


class AppUpdate:
    def __init__(self, folder, entry=None, env=None, timeout=300):
        entry = entry or {}
        self.folder, self.timeout = Path(folder), timeout
        self.steps = list(entry.get("afterUpdate") or ())
        self.env = dict(env or os.environ, GIT_TERMINAL_PROMPT="0", GCM_INTERACTIVE="never")

    def sh(self, argv, cwd=None, timeout=None, env=None):
        """(ok, text). Never raises, never asks."""
        try:
            r = subprocess.run(argv, cwd=str(cwd or self.folder), capture_output=True, text=True, encoding="utf-8",
                               errors="replace", timeout=timeout or self.timeout, stdin=subprocess.DEVNULL,
                               env=env or self.env, creationflags=NO_WINDOW)
        except (OSError, subprocess.SubprocessError) as e:
            return False, str(e)
        return r.returncode == 0, ((r.stdout or "") + (r.stderr or "")).strip()

    def git(self, *args):
        return self.sh(["git", *args])

    @staticmethod
    def why(text):
        """Git's refusal in words."""
        if "would be overwritten" in text or "commit your changes" in text:
            names = [ln.strip() for ln in text.splitlines() if ln.startswith("\t")][:5]
            return "Files of this app were changed on this PC, so the update was left out: " + ", ".join(names)
        if "fast-forward" in text or "diverg" in text:
            return "This PC has its own changes to this app, so the update was left out."
        if re.search(r"could not resolve host|unable to access|timed out|connection", text, re.I):
            return "The app's page on the internet could not be reached. Check the internet and try again."
        return "The update did not go through. The app is as it was."

    def run(self):
        ok, before = self.git("rev-parse", "HEAD")
        if not ok:
            return {"ok": False, "error": self.why(before), "output": before}
        ok, output = self.git("pull", "--ff-only")
        if not ok:
            return {"ok": False, "error": self.why(output), "output": output[-2000:]}
        ok, delta = self.git("diff", "--name-only", before, "HEAD")
        if not ok:
            return {"ok": False, "error": "Could not check which app files changed.", "output": delta}
        changed = delta.splitlines()
        tried = []
        for step in self.steps:
            if not any(fnmatch.fnmatch(name, pattern) for name in changed for pattern in step["when"]):
                continue
            tried.append(step)
            ready, detail = self.step(step)
            if not ready:
                # Preserve unrelated local edits, and check recovery before claiming it worked.
                reset, recovery = self.git("reset", "--keep", before)
                restored = reset
                if reset:
                    for previous in tried:
                        back, message = self.step(previous)
                        restored &= back
                        if not back:
                            recovery += "\n" + message
                error = ("Setup failed. The previous app version and dependencies were restored."
                         if restored else "Setup failed and recovery was incomplete. Check the details before opening the app.")
                return {"ok": False, "error": error, "output": (detail + "\n" + recovery)[-2000:]}
        return {"ok": True, "changed": bool(changed), "setup": [s["name"] for s in tried], "output": output[-2000:]}

    def step(self, step):
        cwd = self.folder / (step.get("cwd") or "")
        env = dict(self.env, **(step.get("env") or {}))
        ahead = [str((self.folder / p).resolve()) for p in step.get("path") or []]
        key = next((k for k in env if k.upper() == "PATH"), "PATH")
        env[key] = os.pathsep.join(ahead + [env.get(key, "")])
        argv, lock = list(step.get("run") or ()), None
        if step.get("pip"):
            # Their full list of packages, minus the ones their own setup picks per PC (Reconize: graphics
            # card or processor flavour of onnxruntime; both at once break each other).
            p = step["pip"]
            skip = re.compile(p.get("skip") or r"(?!)", re.I)
            try:
                lines = (cwd / p["list"]).read_text(encoding="utf-8").splitlines()
            except (OSError, UnicodeError) as exc:
                return False, str(exc)
            fd, lock = tempfile.mkstemp(suffix=".txt")
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write("\n".join(ln for ln in lines if not skip.match(ln.strip())))
            argv = [str(cwd / p["python"]), "-m", "pip", "install", "--no-deps", "-r", lock]
        elif argv and not Path(argv[0]).is_absolute() and (cwd / argv[0]).is_file():
            argv[0] = str(cwd / argv[0])
        elif os.name == "nt" and argv and not Path(argv[0]).is_absolute():
            argv = ["cmd", "/c", *argv]                           # npm is a .cmd file
        try:
            return self.sh(argv, cwd, SETUP_TIMEOUT, env)
        finally:
            if lock:
                os.unlink(lock)
