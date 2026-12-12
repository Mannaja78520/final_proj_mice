"""The one-command installer (install.ps1 -> tools/install_MICE.py). See docs/INSTALL.md.

    context.py   Context (paths, options, config), Messenger (th/en words), errors
    system.py    the things that touch the PC: Runner, Downloader, Net, Hardware
    steps.py     one class per step; config/install.json says which run and in what order
    runner.py    Installer: runs the steps, writes the log, prints the summary
"""
