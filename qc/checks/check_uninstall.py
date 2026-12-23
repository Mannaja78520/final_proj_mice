"""Uninstall takes away exactly what the installer put there: nothing of the person's, nothing of another install, no leftovers.

User 2026-12-03: one command that removes everything by itself ("dynamic"), so old leftovers never cause a long QC hunt.
The first uninstall.ps1 removed the auto-start task "MICE Hub" by NAME (it would have stopped the real hub of another
install) and deleted whatever folder MICE_ROOT named, also a developer's working copy.
Runs the REAL uninstall.ps1 in Windows PowerShell on throw-away folders: real processes, shortcuts, one real (never
triggered) scheduled task, read-only files, a path over 260 characters and a link that leads out of the folder.
Power settings, firewall rules, Git/Python removal need a real install: that is the deploy test in a VM, on demand (docs/deploy_test.md).
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path

import qc as F

AREA = "tools"
TITLE = "uninstall removes what the installer made, keeps everything else, and says what is left"


def manifest_unit(t, box):
    from installer.manifest import Manifest
    from installer.steps import KeepAwake, Launchers
    from installer.context import Context
    import registry
    f = box / "unit" / "list.jsonl"
    a, b = Manifest(f, box / "a"), Manifest(f, box / "b")
    t.ok(a.add("power", setting="standby-timeout-ac", before=1800) and not a.add("power", setting="standby-timeout-ac", before=0),
         "a second install run does not write over the value from before the first one")
    b.add("folder", path="B")
    with open(f, "a", encoding="utf-8") as h:
        h.write('{"root": "cut off by a power')
    t.ok([r["before"] for r in a.rows()] == [1800] and len(b.rows()) == 1, "two installs share the file and see only their own lines; a half-written line is ignored",
         f.read_text(encoding="utf-8"))

    class C:
        class run:
            @staticmethod
            def run(cmd, **kw):
                return type("R", (), {"ok": True, "code": 0, "out": "Minimum: 0x00000000\nMax: 0xffffffff\nAktuell AC: 0x00000708\nAktuell DC: 0x0000012c\n"})()
        config, opt = {}, None
    t.eq(KeepAwake(C()).seconds_now("SUB_SLEEP", "STANDBYIDLE"), 1800, "the sleep time on mains power is read from powercfg in any Windows language")

    cfg = registry.load(F.CODE / "config" / "install.json")
    ctx = Context(box / "r", cfg, None, None, None, None, None, None, is_windows=True)
    ctx.ours = box / "r" / "mice_system"
    have = box / "usual"
    have.mkdir()
    ctx.config = {"caches": [{"env": "QC_A", "usual": str(have), "folder": "a"}, {"env": "QC_B", "usual": str(box / "nope"), "folder": "b"},
                             {"env": "QC_C", "usual": str(box / "nope"), "folder": "c"}]}
    env = {"QC_C": "mine"}
    ctx.keep_caches_inside(env)
    t.ok("QC_A" not in env and env["QC_B"].startswith(str(ctx.local)) and env["QC_C"] == "mine",
         "a download cache goes inside our folder only on a PC that does not have one", repr(env))
    bat = Launchers(ctx).uninstall_bat()
    t.ok("%TEMP%\\mice_uninstall.ps1" in bat and "copy /y" in bat and str(ctx.root) in bat and "\r\n" in bat,
         "Uninstall MICE.bat runs a copy from TEMP, not the file that is being deleted", bat)


class Lab:
    """Throw-away installs on this PC. Everything is under `box`, the scheduled tasks carry a random name."""

    def __init__(self, box):
        self.box, self.tag, self.procs, self.tasks = box, uuid.uuid4().hex[:8], [], []
        self.home = box / "home"
        self.lnk = box / "desktop"
        self.docs = box / "docs"
        for d in (self.home, self.lnk, self.docs):
            d.mkdir()
        self.manifest = box / "list" / "m.jsonl"

    def ps(self, text):
        return subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", text], capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=120, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))

    def made(self, root, *rows):
        self.manifest.parent.mkdir(exist_ok=True)           # the uninstaller removes the empty folder with the last line
        with open(self.manifest, "a", encoding="utf-8", newline="") as f:
            for r in rows:
                f.write(json.dumps({"root": str(root), **r}) + "\n")

    def code(self, root, shallow=True):
        """A small mice_system as the bootstrap leaves it: a git copy, the program's own files, and the person's."""
        ours = root / "mice_system"
        (ours / "tools").mkdir(parents=True)
        (ours / "config").mkdir()
        (ours / "tools" / "install_MICE.py").write_text("x")
        (ours / "config" / "install.json").write_text('{ "ourFolder": "mice_system", "friendApps": [{"folder": "Friend_App"}], "ollama": {"folder": ".local/ollama"} }')
        (ours / "show.json").write_text("factory")
        git = ["git", "-c", "user.name=qc", "-c", "user.email=qc@example.invalid", "-c", "commit.gpgsign=false", "-C", str(ours)]
        for cmd in (["init", "-q"], ["add", "."], ["commit", "-q", "-m", "x"]):
            subprocess.run(git + cmd, check=True, capture_output=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        if shallow:
            (ours / ".git" / "shallow").write_text("")
        (ours / "show.json").write_text("my own show")
        (ours / "โชว์.json").write_text("thai name")
        (ours / ".local" / "venv").mkdir(parents=True)
        (ours / ".local" / "venv" / "big.txt").write_text("can be downloaded again")
        (ours / ".local" / "local_ai.json").write_text("{}")
        (ours / ".local" / "install_hardware.json").write_text("{}")
        return ours

    def running(self, root):
        exe = root / "mice_system" / ".local" / "venv" / "tool.exe"
        shutil.copy(os.path.join(os.environ["SystemRoot"], "System32", "PING.EXE"), str(exe))
        p = subprocess.Popen([str(exe), "-n", "600", "127.0.0.1"], stdout=subprocess.DEVNULL, creationflags=0x08000000)
        self.procs.append(p)
        return p

    def shortcut(self, name, target):
        self.ps("$s=(New-Object -ComObject WScript.Shell).CreateShortcut('%s'); $s.TargetPath='%s'; $s.Save()" % (self.lnk / name, target))
        return self.lnk / name

    def task(self, name, exe):
        name = "MICE qc %s %s" % (name, self.tag)
        r = self.ps("Register-ScheduledTask -TaskName '%s' -Action (New-ScheduledTaskAction -Execute '%s') "
                    "-Trigger (New-ScheduledTaskTrigger -Once -At '2099-01-01') -ErrorAction Stop | Out-Null" % (name, exe))
        self.tasks.append(name)
        return name if r.returncode == 0 else None

    def has_task(self, name):
        return "yes" in self.ps("if (Get-ScheduledTask -TaskName '%s' -ErrorAction SilentlyContinue) { 'yes' }" % name).stdout

    def uninstall(self, root, **opts):
        report = self.box / "report.json"
        report.unlink(missing_ok=True)
        env = dict(os.environ, MICE_ROOT=str(root), MICE_MANIFEST=str(self.manifest), MICE_SHORTCUT_DIR=str(self.lnk), MICE_BACKUP_DIR=str(self.docs),
                   MICE_REPORT=str(report), MICE_FW_KEY="HKCU:\\Software\\mice-qc-no-firewall", USERPROFILE=str(self.home), MICE_YES="1")
        for k in ("MICE_DRY", "MICE_TOOLS", "MICE_NO_BACKUP"):
            env.pop(k, None)
        env.update({k: v for k, v in opts.items()})
        r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(F.CODE / "uninstall.ps1")], env=env, cwd=str(self.box),
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=240, stdin=subprocess.DEVNULL, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        rep = json.loads(report.read_text(encoding="utf-8")) if report.exists() else {"result": "no report"}
        return rep, (r.stdout + r.stderr)[-1500:]

    def close(self):
        for p in self.procs:
            p.kill()
        if self.tasks:
            self.ps("; ".join("Unregister-ScheduledTask -TaskName '%s' -Confirm:$false -ErrorAction SilentlyContinue" % n for n in self.tasks))


def windows_runs(t, box):
    lab = Lab(box)
    try:
        # ---- a whole install, made by the installer, beside another one that must survive -------------------------
        root, other = box / "Mice", box / "Mice2"            # the names start the same on purpose
        ours = lab.code(root)
        lab.code(other)
        deep = ours / "node_modules"
        long = "\\\\?\\" + str(deep / ("a" * 120) / ("b" * 120))
        os.makedirs(long)
        with open(long + "\\c.txt", "w") as f:
            f.write("x")
        ro = deep / "readonly.txt"
        ro.write_text("x")
        os.chmod(ro, 0o444)
        precious = box / "precious"
        precious.mkdir()
        (precious / "photo.jpg").write_text("not MICE")
        subprocess.run(["cmd", "/c", "mklink", "/J", str(root / "link"), str(precious)], capture_output=True, check=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        (root / "Friend_App" / "storage").mkdir(parents=True)
        (root / "Friend_App" / "storage" / "face.db").write_text("faces")
        hub = lab.home / ".cache" / "huggingface" / "hub"
        (hub / "models--ours").mkdir(parents=True)
        (hub / "version.txt").write_text("1")                # Hugging Face's own file, left when the last model is gone
        key = lab.home / ".ssh" / "id_ed25519_mice"
        key.parent.mkdir()
        key.write_text("k")
        (key.parent / "id_rsa").write_text("the person's own")
        lab.made(root, {"kind": "folder", "path": str(root)}, {"kind": "folder", "path": str(hub / "models--ours")}, {"kind": "file", "path": str(key)},
                 {"kind": "cache", "path": str(hub.parent), "keepIf": "hub/*--*"},
                 {"kind": "program", "key": "HKCU\\Software\\MICE-qc-not-there", "name": "Gone program"})
        lab.made(other, {"kind": "folder", "path": str(other)})
        proc, proc2 = lab.running(root), lab.running(other)
        mine, theirs = lab.shortcut("MICE Hub.lnk", proc.args[0]), lab.shortcut("Other.lnk", proc2.args[0])
        task, task2 = lab.task("a", proc.args[0]), lab.task("b", proc2.args[0])

        rep, out = lab.uninstall(root, MICE_DRY="1")
        kinds = {x.split()[0] for x in rep.get("found", [])}
        t.ok(rep["result"] == "dry" and {"running", "shortcut", "folder", "file"} <= kinds and proc.poll() is None and (ours / "show.json").exists()
             and mine.exists() and not any(lab.docs.iterdir()), "MICE_DRY=1 lists what belongs to the install and removes nothing", repr(rep) + out)
        rep, out = lab.uninstall(root)
        t.ok(rep["result"] == "clean" and not root.exists() and not rep["left"],
             "one command removes the folder, with a running program, read-only files and a path over 260 characters in it", repr(rep) + out)
        t.ok(proc.poll() is not None and not mine.exists() and (task is None or not lab.has_task(task)),
             "its programs are stopped, its shortcut and its auto-start are gone", repr((proc.poll(), mine.exists(), task)))
        t.ok((precious / "photo.jpg").exists(), "a link that leads out of the folder is removed, what it points to is not")
        t.ok(not (lab.home / ".cache").exists() and not key.exists() and (key.parent / "id_rsa").exists(),
             "what it made in the user's own folder goes too (models, its own key), the person's key stays")
        t.ok(proc2.poll() is None and theirs.exists() and (task2 is None or lab.has_task(task2)) and (other / "mice_system" / "show.json").exists(),
             "another install whose folder name starts the same keeps running, with its shortcut and auto-start")
        left = [json.loads(x)["root"] for x in lab.manifest.read_text(encoding="utf-8").splitlines()]
        t.ok(left == [str(other)], "the list keeps only the other install", repr(left))
        saved = {p.relative_to(next(lab.docs.iterdir())).as_posix(): p.read_text() for p in lab.docs.rglob("*") if p.is_file()} if any(lab.docs.iterdir()) else {}
        t.ok(saved.get("mice_system/show.json") == "my own show" and "mice_system/โชว์.json" in saved and saved.get("Friend_App/storage/face.db") == "faces"
             and "mice_system/.local/local_ai.json" in saved, "the person's own work is copied to Documents first (changed files, new files, a friend app's data)", repr(sorted(saved)))
        t.ok(not any("venv" in k or "node_modules" in k or "install_MICE.py" in k or "photo" in k or "install_hardware" in k for k in saved),
             "the copy leaves out what can be downloaded again", repr(sorted(saved)))
        rep, out = lab.uninstall(root)
        t.ok(rep["result"] == "none", "running it again says there is nothing to remove", repr(rep) + out)

        # ---- the folder was deleted by hand: the rest is still found -----------------------------------------------------
        for p in lab.procs[1:]:
            p.kill()
            p.wait()
        (lab.home / "facemodels").mkdir()
        lab.made(other, {"kind": "folder", "path": str(lab.home / "facemodels")})
        shutil.rmtree(str(other), onerror=lambda f, p, e: (os.chmod(p, 0o666), f(p)))
        rep, out = lab.uninstall(other)
        t.ok(rep["result"] == "clean" and not theirs.exists() and not (lab.home / "facemodels").exists() and not lab.manifest.exists(),
             "the install folder was already deleted by hand: the shortcut, auto-start and models it left behind still go", repr(rep) + out)

        # ---- a folder that was there before MICE, and an install older than the list -----------------------------------------
        old = box / "Stuff"
        (old / "Holiday").mkdir(parents=True)
        (old / "Friend_App").mkdir()
        lab.code(old)
        (old / "Update MICE.bat").write_text("x")
        rep, out = lab.uninstall(old, MICE_NO_BACKUP="1")
        t.ok(rep["result"] == "clean" and sorted(p.name for p in old.iterdir()) == ["Holiday"] and not any("Stuff" in str(p) for p in lab.docs.rglob("*")),
             "an install from before the list: our folder, the friend apps its settings name and the .bat go, a folder of the person stays",
             repr(sorted(p.name for p in old.iterdir())) + repr(rep) + out)

        # ---- when the person's work cannot be saved, nothing is deleted ----------------------------------------------------------
        lock = box / "Locked"
        ours = lab.code(lock)
        holder = subprocess.Popen(["powershell", "-NoProfile", "-Command",
                                   "$f=[IO.File]::Open($env:QC_HOLD,'Open','ReadWrite','None'); 'held'; Start-Sleep 120"], env=dict(os.environ, QC_HOLD=str(ours / "show.json")),
                                  stdout=subprocess.PIPE, text=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        lab.procs.append(holder)
        holder.stdout.readline()
        rep, out = lab.uninstall(lock)
        t.ok(rep["result"] == "nobackup" and (ours / "tools" / "install_MICE.py").exists(), "a file of the person that cannot be copied stops the removal before anything is deleted",
             repr(rep) + out)
        holder.kill()
        holder.wait()

        # ---- folders it must never delete --------------------------------------------------------------------------------------------
        dev = box / "dev"
        lab.code(dev, shallow=False)
        rep, out = lab.uninstall(dev)
        t.ok(rep["result"] == "refused" and (dev / "mice_system" / "show.json").exists(), "a developer's full copy of the code is refused", repr(rep) + out)
        wt = box / "dev2"
        (lab.code(wt) / ".git" / "worktrees" / "x").mkdir(parents=True)
        lab.made(wt, {"kind": "folder", "path": str(wt)})
        rep, out = lab.uninstall(wt)
        t.ok(rep["result"] == "refused" and (wt / "mice_system").exists(), "a copy other working folders hang on is refused even when the list names it", repr(rep) + out)
        for bad, why in ((Path(box.anchor), "a whole drive"), (box, "a folder that holds the user's own folder"), (precious, "a folder that is not MICE")):
            rep, out = lab.uninstall(bad)
            t.ok(rep["result"] == "refused" and (precious / "photo.jpg").exists(), "refused: " + why, repr(rep) + out)
    finally:
        lab.close()


def stalled_tool(t):
    script = r"""
$src = Join-Path (Get-Location) 'uninstall.ps1'
$ast = [System.Management.Automation.Language.Parser]::ParseFile($src, [ref]$null, [ref]$null)
$fn = $ast.Find({param($x) $x -is [System.Management.Automation.Language.FunctionDefinitionAst] -and $x.Name -eq 'Remove-Tools'}, $true)
. ([scriptblock]::Create($fn.Extent.Text))
function Get-Tools { @{key='stuck'; name='Stuck Git'}, @{key='next'; name='Next tool'} }
function Get-Reg($key) {
    $entry = [pscustomobject]@{}
    $entry | Add-Member ScriptMethod GetValue { param($name) $script:uninstallCommand }
    $entry
}
function Start-Process {
    param($file, $ArgumentList, [switch]$PassThru, [switch]$NoNewWindow, $ErrorAction, [switch]$Wait)
    $script:launches++
    $script:launchFile = $file
    $script:launchArgs = $ArgumentList
    if ($Wait -or -not $PassThru) { throw 'Unbounded launch' }
    $process = [pscustomobject]@{}
    $process | Add-Member ScriptMethod WaitForExit {
        param($milliseconds)
        $script:budget = $milliseconds
        $false
    }
    $process
}
function Start-Sleep { throw 'Registry settling should not run after timeout' }
$script:uninstallCommand = 'fake.exe'
$script:Left = @()
Remove-Tools
if ($script:budget -eq 600000 -and $script:launches -eq 1 -and ($script:Left -join ',') -eq 'program Stuck Git') {
    'TIMEOUT_REPORTED'
} else { exit 1 }
function Get-Command {
    param($Name, $CommandType, $ErrorAction)
    if ($Name -eq 'winget.exe') { return [pscustomobject]@{Source='C:\Program Files\WindowsApps\winget.exe'} }
}
$script:uninstallCommand = 'winget uninstall --product-code Gyan.FFmpeg_Test'
$script:Left = @()
Remove-Tools
if ($script:launchFile -eq 'C:\Program Files\WindowsApps\winget.exe' -and
    $script:launchArgs -eq 'uninstall --product-code Gyan.FFmpeg_Test --silent --disable-interactivity --accept-source-agreements') {
    'WINGET_DIRECT'
}
"""
    r = subprocess.run(["powershell", "-NoProfile", "-Command", script],
                       cwd=F.CODE, capture_output=True, text=True, timeout=15, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    t.ok(r.returncode == 0 and "TIMEOUT_REPORTED" in r.stdout,
         "stalled tool is reported without starting the next uninstaller", r.stdout + r.stderr)
    t.ok("WINGET_DIRECT" in r.stdout,
         "FFmpeg's recorded Winget command runs through Winget directly with silent flags", r.stdout + r.stderr)


def run(t):
    sys.path.insert(0, str(F.CODE / "tools"))
    text = (F.CODE / "uninstall.ps1").read_bytes()
    t.ok(all(b < 128 for b in text), "uninstall.ps1 is ASCII only (Thai is \\u escapes) so it survives irm | iex")
    text = text.decode("ascii")
    doc = (F.CODE / "docs" / "INSTALL.md").read_text(encoding="utf-8")
    cmd = next(line.strip("# ").strip() for line in text.splitlines() if "irm " in line and "| iex" in line and "http" in line)
    t.ok(cmd in doc, "docs/INSTALL.md shows the same one command as uninstall.ps1", cmd)
    boot = (F.CODE / "install.ps1").read_text(encoding="ascii")
    t.ok("install_manifest.jsonl" in boot and "install_manifest.jsonl" in text, "the bootstrap and the uninstaller use the same list file")
    t.ok("Keep-Awake $true" in boot and "finally { Keep-Awake $false }" in boot, "the bootstrap keeps a new PC from falling asleep in the middle of the install, and lets go at the end")
    t.ok(text.rfind("Restore-Power") > text.rfind("Remove-Tools"), "uninstall.ps1 restores power settings after Remove-Tools so an idle PC cannot sleep mid-uninstall")
    t.ok("/VERYSILENT /SUPPRESSMSGBOXES /NORESTART" in text and "--disable-interactivity" in text and "Start-Process cmd.exe" in text,
         "Remove-Tools enforces silent flags (Inno Setup, winget) and uses Start-Process to avoid pipe hangs")
    from installer import manifest
    src = "".join((F.CODE / "tools" / "installer" / n).read_text(encoding="utf-8") for n in ("steps.py", "runner.py", "manifest.py")) + boot
    kinds = {k for k in ("folder", "file", "cache", "power", "program", "legacy") if '"%s"' % k in src or "'%s'" % k in src}
    t.ok(len(kinds) == 6 and all("'%s'" % k in text for k in kinds), "every kind of thing the installer writes down has a branch in uninstall.ps1", repr(kinds))
    t.ok(manifest.default_path().name == "install_manifest.jsonl" or os.environ.get("MICE_MANIFEST"), "the Python steps write that file too")

    box = Path(tempfile.mkdtemp(prefix="qc_uninst_"))
    try:
        manifest_unit(t, box)
        if os.name == "nt":
            stalled_tool(t)
            windows_runs(t, box)
    finally:
        if os.name == "nt":
            subprocess.run(["cmd", "/d", "/c", 'rd /s /q "\\\\?\\%s"' % box], capture_output=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        shutil.rmtree(str(box), ignore_errors=True)
