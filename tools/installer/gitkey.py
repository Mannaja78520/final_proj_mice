"""The SSH key a private friend repo is cloned with (user 2026-12-02).

1. A key already in ~/.ssh is used when GitHub accepts it.
2. Else a key on a plugged-in drive (a USB stick with a `mice_keys` folder holding the person's own id_ed25519 and
   .pub) is copied to ~/.ssh and used. The key on the stick should carry a passphrase (ssh-keygen -p on a COPY, OpenSSH's
   own bcrypt encryption); it is typed once (or MICE_KEY_PASS) and removed from the copy in ~/.ssh, never logged. The installer never carries a key anywhere itself: the repo is public, no
   key may be in it or in any download.
3. (The caller then tries a one-time browser sign-in.) Last: a NEW key is made for this PC in its own file (an existing key is untouched), its public half is shown
   with the GitHub page where it is added, and the installer waits until GitHub accepts it.
The clone stores the key in the repo's own git config (core.sshCommand), so a later `git pull` needs nothing more."""
import os
import re
import shutil
import socket
import string
import time
from pathlib import Path


class GithubKey:
    def __init__(self, run, cfg, home, is_windows, made=None):
        self.made = made or (lambda path: None)              # told about every key file this class creates (the uninstall list)
        self.run, self.cfg, self.is_windows = run, cfg, is_windows
        self.key = Path(home) / ".ssh" / cfg["keyName"]
        self.imported = []                                   # key files this run copied in (--forget-key removes them again)

    # ---- pieces -------------------------------------------------------------------------------------
    def ssh_url(self, repo):
        """https://github.com/owner/name.git -> git@github.com:owner/name.git (None for another host)."""
        m = re.match(r"https://github\.com/([^/]+)/([^/]+?)(\.git)?/?$", repo)
        return "git@github.com:%s/%s.git" % (m.group(1), m.group(2)) if m else None

    def ssh_command(self):
        """No agent, no other key, no question on the first connection, never a password prompt."""
        return "ssh -i %s -o IdentitiesOnly=yes -o StrictHostKeyChecking=accept-new -o BatchMode=yes" % str(self.key).replace("\\", "/")

    def public(self):
        try:
            return self.key.with_name(self.key.name + ".pub").read_text(encoding="utf-8").strip()
        except OSError:
            return ""

    def make(self):
        """True when the key file exists (made now or earlier)."""
        if self.key.exists() and self.public():
            return True
        self.key.parent.mkdir(parents=True, exist_ok=True)
        res = self.run(["ssh-keygen", "-t", "ed25519", "-N", "", "-C", "mice-%s" % socket.gethostname(), "-f", str(self.key)])
        for f in (self.key, Path(str(self.key) + ".pub")):
            if f.exists():
                self.made(f)
        return bool(res.ok and self.public())

    def use_existing(self):
        """True when one of the usual key files in ~/.ssh is accepted by GitHub (self.key then points at it)."""
        for name in self.cfg["tryKeys"]:
            cand = self.key.with_name(name)
            if not cand.exists():
                continue
            self.key = cand
            if self.accepted() or (self.is_windows and self.fix_access() and self.accepted()):
                return True
        self.key = self.key.with_name(self.cfg["keyName"])
        return False

    def drives(self):
        """Folders to look in for a key to copy: the drive roots (not the system drive), or the config override (tests)."""
        if self.cfg.get("dropRoots") is not None:
            return [Path(r) for r in self.cfg["dropRoots"]]
        if not self.is_windows:
            return []
        system = os.environ.get("SystemDrive", "C:").upper()
        return [Path(l + ":/") for l in string.ascii_uppercase if (l + ":") != system and Path(l + ":/").exists()]

    def needs_passphrase(self, path):
        return not self.run(["ssh-keygen", "-y", "-P", "", "-f", str(path)]).ok

    def unlock(self, path, ask):
        """Take the passphrase off the COPY in ~/.ssh (so ssh works unattended). False when it was not given or is wrong."""
        env_word = os.environ.get("MICE_KEY_PASS", "")
        for attempt in range(self.cfg["passphraseTries"]):
            word = env_word if attempt == 0 and env_word else (ask(self.cfg["askWord"]) if ask else "")
            if not word:
                return False                                    # nobody can type, or the person pressed Enter: skip this key
            if self.run(["ssh-keygen", "-p", "-P", word, "-N", "", "-f", str(path)], hide=(word,)).ok:
                return True
        return False

    def import_from_drives(self, ask=None):
        """Copy a key from a plugged-in drive into ~/.ssh (never over a file that is there). True when something was copied."""
        got = False
        for root in self.drives():
            folder = root / self.cfg["dropFolder"]
            for name in self.cfg["tryKeys"]:
                src, dest = folder / name, self.key.with_name(name)
                if src.is_file() and not dest.exists():
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(str(src), str(dest))
                    if (folder / (name + ".pub")).is_file():
                        shutil.copyfile(str(folder / (name + ".pub")), str(dest) + ".pub")
                    if self.is_windows:
                        self.key = dest
                        self.fix_access()
                    if self.needs_passphrase(dest) and not self.unlock(dest, ask):
                        for f in (dest, Path(str(dest) + ".pub")):   # still encrypted and useless here: leave nothing behind
                            f.unlink(missing_ok=True)
                        continue
                    self.imported.append(dest)
                    for f in (dest, Path(str(dest) + ".pub")):
                        if f.exists():
                            self.made(f)
                    got = True
        return got

    def forget(self):
        """Remove what this run copied to ~/.ssh (the key on the stick stays where the person keeps it)."""
        for f in self.imported:
            for p in (f, Path(str(f) + ".pub")):
                p.unlink(missing_ok=True)
        self.imported = []

    def fix_access(self):
        """ssh refuses a private key other accounts can read, and a key copied from a USB stick usually is."""
        user = os.environ.get("USERNAME", "")
        return bool(user) and self.run(["icacls", str(self.key), "/inheritance:r", "/grant:r", "%s:R" % user]).ok

    def accepted(self):
        """GitHub answers `ssh -T` with exit code 1 and 'successfully authenticated' when the key is known."""
        res = self.run(self.ssh_command().split() + ["-T", "git@github.com"], timeout=60)
        return "successfully authenticated" in res.out.lower()

    def wait(self):
        end = time.time() + self.cfg["waitSeconds"]
        while True:
            if self.accepted():
                return True
            if time.time() >= end:
                return False
            time.sleep(self.cfg["pollSeconds"])

    def open_page(self):
        if self.is_windows:
            self.run(["cmd", "/c", "start", "", self.cfg["newKeyUrl"]])
