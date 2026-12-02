"""One SSH key per machine for private friend repos (user 2026-12-02, option "a key on each machine").

The person's own private key is never copied anywhere. This makes a NEW key on this PC, in its own file so
an existing key is untouched, shows the public half with the GitHub page where it is added, waits until
GitHub accepts it, and then the clone goes over SSH. The clone stores the key in the repo's own git
config (core.sshCommand), so a later `git pull` needs nothing more."""
import re
import socket
import time
from pathlib import Path


class GithubKey:
    def __init__(self, run, cfg, home, is_windows):
        self.run, self.cfg, self.is_windows = run, cfg, is_windows
        self.key = Path(home) / ".ssh" / cfg["keyName"]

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
        return bool(res.ok and self.public())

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
