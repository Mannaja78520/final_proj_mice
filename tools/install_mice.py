#!/usr/bin/env python3
"""Install or repair MICE on this PC (what install.ps1 calls after it has a Python and the code).

    python tools/install_mice.py                    install in the default folder (config/install.json)
    python tools/install_mice.py --root D:\\Mice     choose the folder
    python tools/install_mice.py --dry-run          show the steps only
    python tools/install_mice.py --only models      run only these steps (comma list); --skip x,y leaves some out
    python tools/install_mice.py --lang en          English words (default Thai)
    --no-autostart  --no-keep-awake  --no-friend-apps  --no-models  --no-start  --ollama-host 127.0.0.1:11999

Safe to run again at any time: every step checks the disk first and skips what is done.
Design and the list of steps: docs/INSTALL.md, tools/installer/.
"""
import argparse
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from installer.context import Context, Messenger, Options, CODE      # noqa: E402
from installer.runner import Installer                               # noqa: E402
from installer.system import Downloader, Hardware, Net, Runner       # noqa: E402
import registry                                                      # noqa: E402


def build(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root")
    ap.add_argument("--lang", choices=("th", "en"), default=os.environ.get("MICE_LANG", "th") if os.environ.get("MICE_LANG") in ("th", "en") else "th")
    ap.add_argument("--only", default="")
    ap.add_argument("--skip", default="")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--hub-port", type=int, default=0, help="the hub's port when not 8642 (tests); shortcuts and auto-start carry it")
    ap.add_argument("--task-name", default="", help="Task Scheduler name for auto-start (tests use a throw-away one)")
    ap.add_argument("--ollama-host", default="", help="host:port for this PC's Ollama (default from config/install.json)")
    for flag in ("autostart", "keep-awake", "friend-apps", "models", "start"):
        ap.add_argument("--no-" + flag, action="store_true")
    a = ap.parse_args(argv)
    config = registry.load(CODE / "config" / "install.json")
    if a.ollama_host:
        config["ollama"]["host"] = a.ollama_host
    opt = Options(lang=a.lang, only=[s for s in a.only.split(",") if s], skip=[s for s in a.skip.split(",") if s],
                  dry_run=a.dry_run, autostart=not a.no_autostart, keep_awake=not a.no_keep_awake,
                  friend_apps=not a.no_friend_apps, models=not a.no_models, start_hub=not a.no_start,
                  hub_port=a.hub_port or None, task_name=a.task_name)
    # the code lives in <root>\mice_system; run from somewhere else (a checkout) and its parent is the root
    root = Path(a.root) if a.root else (CODE.parent if CODE.name == config["ourFolder"] else Path(config["defaultRoot"]))
    # installing from a checkout that is not <root>\\mice_system: that checkout IS our folder
    ours = root / config["ourFolder"]
    ours = ours if ours.exists() else CODE
    say = Messenger(a.lang)
    run = Runner()
    ctx = Context(root, config, opt, say, run, Downloader(ours / ".local" / "downloads", say.progress),
                  Net(config["net"]["timeoutSeconds"]), Hardware(), ours=ours)
    return ctx


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    return Installer(build(argv)).run()


if __name__ == "__main__":
    sys.exit(main())
