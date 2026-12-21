"""VirtualBox for the deploy test: find the clean Windows, make a throw-away copy of it, delete the copy.

The clean VM (config base.vm) is only ever read. Everything that changes something checks the name first:
only a VM that starts with config "clonePrefix" can be started, switched off or deleted from here."""
import re
import shutil
import subprocess
import time
import xml.etree.ElementTree as ET
from pathlib import Path

NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


class Problem(Exception):
    """Something the person has to know, in plain words."""


class VBox:
    def __init__(self, cfg, run=None):
        self.cfg = cfg
        self.exe = next((p for p in cfg["vboxmanage"] if Path(p).exists()), shutil.which("VBoxManage"))
        self._run = run or self._real
        self.retry = 2                                       # seconds between tries to delete a copy

    def _real(self, args, timeout=120):
        if not self.exe:
            raise Problem("VirtualBox is not installed on this PC (looked at %s)." % ", ".join(self.cfg["vboxmanage"]))
        try:
            p = subprocess.run([self.exe] + args, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout,
                               stdin=subprocess.DEVNULL, creationflags=NO_WINDOW)
            return p.returncode, p.stdout + p.stderr
        except subprocess.TimeoutExpired:
            return 124, "VBoxManage %s: no answer in %d s" % (args[0], timeout)

    def call(self, *args, timeout=120, ok=False):
        """The output; ok=True returns (worked, output) and never raises."""
        code, out = self._run([str(a) for a in args], timeout)
        if ok:
            return code == 0, out
        if code:
            raise Problem("VirtualBox said no to '%s': %s" % (args[0], out.strip()[-400:]))
        return out

    # ---- looking ------------------------------------------------------------------------------------------
    def vms(self, what="vms"):
        return re.findall(r'^"(.+)" \{[0-9a-f\-]+\}', self.call("list", what), re.M)

    def info(self, vm):
        out = self.call("showvminfo", vm, "--machinereadable")
        return {k.strip('"'): v.strip().strip('"').replace("\\\\", "\\") for k, _, v in (l.partition("=") for l in out.splitlines()) if v}

    def clones(self):
        return [v for v in self.vms() if v.startswith(self.cfg["clonePrefix"])]

    def base_ready(self):
        """The folder of the clean VM, or a plain Problem."""
        b = self.cfg["base"]
        if b["vm"] not in self.vms():
            raise Problem("The clean Windows VM '%s' is not in VirtualBox. docs/deploy_test.md says how to make it once." % b["vm"])
        info = self.info(b["vm"])
        if b["snapshot"] not in [v for k, v in info.items() if k.startswith("SnapshotName")]:
            raise Problem("The VM '%s' has no snapshot called '%s' (a clean Windows with Guest Additions, switched off)." % (b["vm"], b["snapshot"]))
        return Path(info["CfgFile"]).parent

    def login(self, code_dir, folder):
        """(user, password) of Windows in the VM: the git-ignored file, else what VirtualBox's own unattended install left."""
        import json
        f = Path(code_dir) / self.cfg["loginFile"]
        if f.exists():
            d = json.loads(f.read_text(encoding="utf-8-sig"))
            return d["user"], d["password"]
        for x in sorted(Path(folder).glob("Unattended-*autounattend.xml")):
            user = password = None
            for el in ET.parse(str(x)).iter():
                if el.tag.endswith("}AutoLogon"):
                    for k in el.iter():
                        user = k.text if k.tag.endswith("}Username") else user
                        password = k.text if k.tag.endswith("}Value") else password
            if user and password:
                return user, password
        raise Problem("The Windows login of the test VM is not known. Write it once in %s as {\"user\": \"...\", \"password\": \"...\"}." % f)

    # ---- the throw-away copy --------------------------------------------------------------------------------
    def mine(self, vm):
        if not vm.startswith(self.cfg["clonePrefix"]):
            raise Problem("Refusing to change the VM '%s': it is not one of the deploy test's own copies." % vm)
        return vm

    def clone(self, name, folder, memory, cpus):
        b = self.cfg["base"]
        self.call("clonevm", b["vm"], "--snapshot", b["snapshot"], "--options", "link", "--name", self.mine(name),
                  "--basefolder", folder, "--register", timeout=600)
        self.call("modifyvm", name, "--memory", memory, "--cpus", cpus, "--audio-enabled", "off", "--clipboard-mode", "disabled",
                  "--drag-and-drop", "disabled", "--nic1", "nat", "--cpuexecutioncap", "100",
                  "--graphicscontroller", "vboxsvga",        # Windows 11 WDDM Guest Additions freezes on Linux vmsvga at VIDEOIDLE (2026-12-20)
                  "--boot1", "disk", "--boot2", "none", "--boot3", "none", "--boot4", "none")
        self.eject(name)

    def eject(self, name):
        """The snapshot may still hold the Windows install disc: the first real copy started it and installed Windows again (2026-12-03)."""
        for key, value in self.info(self.mine(name)).items():
            m = re.match(r"(.+)-(\d+)-(\d+)$", key)
            if m and re.search(r"\.v?iso$", value, re.I):
                self.call("storageattach", name, "--storagectl", m.group(1), "--port", m.group(2), "--device", m.group(3), "--type", "dvddrive", "--medium", "emptydrive")

    def start(self, name, show=False):
        self.call("startvm", self.mine(name), "--type", "gui" if show else "headless", timeout=300)

    def delete(self, name):
        """Switch off and remove the copy with its disk. Tried a few times: VirtualBox keeps a VM locked for up to a minute after it stops."""
        self.mine(name)
        self.settle(name)
        self.call("controlvm", name, "poweroff", ok=True)
        out = ""
        for n in range(60):
            if n == 8:                                       # 16 s: the copy is off but its program hangs on a cut-off command
                for pid in self.helpers(name, "VBoxHeadless|VirtualBoxVM"):
                    subprocess.run(["taskkill", "/F", "/T", "/PID", pid], capture_output=True, creationflags=NO_WINDOW)
            time.sleep(self.retry)
            worked, out = self.call("unregistervm", name, "--delete", ok=True, timeout=300)
            if worked or name not in self.vms():
                return
        raise Problem("The test copy '%s' could not be deleted: %s" % (name, out.strip()[-300:]))

    def helpers(self, name, programs):
        """Process ids of the VirtualBox programs working for THIS copy."""
        if self._run != self._real:
            return []
        find = ("Get-CimInstance Win32_Process | Where-Object { $_.Name -match '^(%s)' -and ($_.CommandLine -split ' ') -contains '%s' } | "
                "ForEach-Object { $_.ProcessId }" % (programs, self.mine(name)))
        out = subprocess.run(["powershell", "-NoProfile", "-Command", find], capture_output=True, text=True, timeout=60, creationflags=NO_WINDOW).stdout
        return [w for w in out.split() if w.isdigit()]

    def settle(self, name, seconds=90):
        """Let a command an interrupted run left behind finish BEFORE the copy is switched off. Switching off under it hung
        VirtualBox's background service, and no copy could be changed any more until every VM was closed (2026-12-03)."""
        end = time.time() + seconds
        while time.time() < end and self.helpers(name, "VBoxManage"):
            time.sleep(3)

    def stuck(self):
        """The copies VirtualBox itself can no longer read: its background service hangs."""
        return [n for n in self.clones() if "already locked" in self.call("showvminfo", n, "--machinereadable", ok=True)[1]]

    def keys(self, name, codes):
        return self.call("controlvm", self.mine(name), "keyboardputscancode", *codes, ok=True)[0]

    def screenshot(self, name, path):
        if name.startswith(self.cfg["clonePrefix"]):
            self.keys(name, ("2a", "aa"))                    # Shift: a screen that went dark shows its last picture, hours old
            time.sleep(self.retry)
        return self.call("controlvm", name, "screenshotpng", path, ok=True)[0]
