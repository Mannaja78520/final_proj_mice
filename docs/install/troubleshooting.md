# Install troubleshooting

[← README](../../README.md) · [Install guide](../INSTALL.md) · [Choose your kind of PC](choose-your-pc.md) · [After the install](after-install.md)

**First, run the same install line again.** Most stops (a dropped connection, a closed window, a permission
window nobody answered) are fixed that way. It continues where it stopped and skips what is done.

| What you see | What to do |
|---|---|
| "No internet" (Thai and English) | Connect a cable or WiFi and run the line again. Nothing was changed. |
| One site named as blocked | A firewall blocks it (github.com, pypi.org, ollama.com or huggingface.co). Ask the network administrator to open it. |
| A permission window (Git or Python) | Press Yes. |
| A friend app (Reconize, All-Jao) says it could not be downloaded | If it is a private repository (All-Jao is) the installer makes a new SSH key for this PC, shows it and opens https://github.com/settings/ssh/new: paste it there once, the install carries on by itself. If you were away or used `--no-signin`, that app is skipped; add the key (the message shows it) and run the line again. Delete the key later at github.com/settings/keys if the PC is lost. |
| "Not tested on real hardware" for AMD | Expected: the AMD kind has not been tried on a real AMD PC. Send the log file if it fails. |
| Not enough disk space | The install needs about 15 GB free. Free some space or use another drive with `$env:MICE_ROOT='D:\Mice'`. |
| It stops at the same place twice | Send the log file to the maintainer: `C:\Mice\mice_system\.local\logs\install.log`. |

Wrong kind of PC chosen? See [Choose your kind of PC](choose-your-pc.md#change-the-kind-later).
Every option the installer understands: `python tools/install_mice.py --help` and [docs/INSTALL.md](../INSTALL.md).
