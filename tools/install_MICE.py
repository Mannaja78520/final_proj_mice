#!/usr/bin/env python3
"""Install or repair MICE on this PC (what install.ps1 calls after it has a Python and the code).

    python tools/install_MICE.py                    install in the default folder (config/install.json)
    python tools/install_MICE.py --root D:\\MICE     choose the folder
    python tools/install_MICE.py --dry-run          show the steps only
    python tools/install_MICE.py --only models      run only these steps (comma list); --skip x,y leaves some out
    python tools/install_MICE.py --lang en          English words (default Thai)
    python tools/install_MICE.py --profile nvidia   the kind of PC: nvidia, amd, intel-nuc, amd-apu, cpu (or auto); same as MICE_PROFILE
    python tools/install_MICE.py --ask-profile      show the choice again (the last choice is reused otherwise)
    python tools/install_MICE.py --list-profiles    what each kind of PC installs
    --boot-start  --no-autostart  --no-keep-awake  --no-friend-apps  --no-models  --no-start  --ollama-host 127.0.0.1:11999

Safe to run again at any time: every step checks the disk first and skips what is done.
Design and the list of steps: docs/INSTALL.md, tools/installer/.
"""
import argparse
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from installer.context import Context, Messenger, Options, CODE      # noqa: E402
from installer.manifest import Manifest, default_path                # noqa: E402
from installer.runner import Installer                               # noqa: E402
from installer.system import Chooser, Downloader, Hardware, Net, Runner   # noqa: E402
import registry                                                      # noqa: E402


def build(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root")
    ap.add_argument("--lang", choices=("th", "en"), default=os.environ.get("MICE_LANG", "th") if os.environ.get("MICE_LANG") in ("th", "en") else "th")
    ap.add_argument("--only", default="")
    ap.add_argument("--skip", default="")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--profile", default=os.environ.get("MICE_PROFILE", ""),
                    help="kind of PC (config/install_profiles.json ids) or auto; without it a person is asked, nobody there = auto")
    ap.add_argument("--optional", default=os.environ.get("MICE_OPTIONAL", ""), help="add-ons to install: all, none or ids separated by commas (env MICE_OPTIONAL); default = ask")
    ap.add_argument("--ask-optional", action="store_true", help="ask which add-ons to install again even if an answer was saved")
    ap.add_argument("--forget-key", action="store_true", help="remove a key copied from a USB stick to ~/.ssh once the private repo is cloned")
    ap.add_argument("--no-signin", action="store_true", help="never open a GitHub sign-in window for a private friend repo")
    ap.add_argument("--ask-profile", action="store_true", help="ask for the kind of PC again even if one was chosen before")
    ap.add_argument("--list-profiles", action="store_true", help="print the kinds of PC and what each installs, then stop")
    ap.add_argument("--hub-port", type=int, default=0, help="the hub's port when not 8642 (tests); shortcuts and auto-start carry it")
    ap.add_argument("--task-name", default="", help="Task Scheduler name for auto-start (tests use a throw-away one)")
    ap.add_argument("--open-path", default="", help="page opened at every sign-in, e.g. /guest/ (default from config/install.json); none = open nothing")
    ap.add_argument("--ollama-host", default="", help="host:port for this PC's Ollama (default from config/install.json)")
    ap.add_argument("--boot-start", action="store_true", help="also start MICE at power-on, before anyone signs in")
    for flag in ("autostart", "keep-awake", "friend-apps", "models", "start"):
        ap.add_argument("--no-" + flag, action="store_true")
    a = ap.parse_args(argv)
    config = registry.load(CODE / "config" / "install.json")
    if a.ollama_host:
        config["ollama"]["host"] = a.ollama_host
    opt = Options(lang=a.lang, only=[s for s in a.only.split(",") if s], skip=[s for s in a.skip.split(",") if s],
                  dry_run=a.dry_run, autostart=not a.no_autostart, boot_start=a.boot_start, keep_awake=not a.no_keep_awake,
                  friend_apps=not a.no_friend_apps, models=not a.no_models, start_hub=not a.no_start,
                  open_path=a.open_path, hub_port=a.hub_port or None, task_name=a.task_name,
                  profile=a.profile, ask_profile=a.ask_profile, signin=not a.no_signin, forget_key=a.forget_key, optional=a.optional, ask_optional=a.ask_optional)
    # the code lives in <root>\mice_system; run from somewhere else (a checkout) and its parent is the root
    root = Path(a.root) if a.root else (CODE.parent if CODE.name.lower() == config["ourFolder"].lower() else Path(config["defaultRoot"]))
    # installing from a checkout that is not <root>\\mice_system: that checkout IS our folder
    ours = root / config["ourFolder"]
    ours = ours if ours.exists() else CODE
    say = Messenger(a.lang)
    run = Runner()
    ctx = Context(root, config, opt, say, run, Downloader(ours / ".local" / "downloads", say.progress),
                  Net(config["net"]["timeoutSeconds"]), Hardware(), ours=ours, chooser=Chooser(),
                  manifest=Manifest(default_path(), root))
    ctx.list_profiles = a.list_profiles
    return ctx


def print_profiles(ctx):
    """--list-profiles: the menu without asking anything."""
    say = ctx.say
    for pid in ctx.profiles.ids():
        tag = say.text("profile_untested_tag") if ctx.profiles.get(pid).get("untested") else ""
        say._emit("%s: %s%s" % (pid, say.text("profile_%s_name" % pid), tag))
        say._emit("    " + say.text("profile_%s_for" % pid))
        say._emit("    " + say.text("profile_%s_gets" % pid))


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    ctx = build(argv)
    if getattr(ctx, "list_profiles", False):
        print_profiles(ctx)
        return 0
    ctx.keep_caches_inside(os.environ)
    ctx.stay_awake()
    return Installer(ctx).run()


if __name__ == "__main__":
    sys.exit(main())
