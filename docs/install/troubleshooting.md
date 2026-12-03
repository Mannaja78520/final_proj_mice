# Install troubleshooting

[← README](../../README.md) · [Install guide](../INSTALL.md) · [Choose your kind of PC](choose-your-pc.md) · [After the install](after-install.md)

**First, run the same install line again.** Most stops (a dropped connection, a closed window, a permission
window nobody answered) are fixed that way. It continues where it stopped and skips what is done.

| What you see | What to do |
|---|---|
| "No internet" (Thai and English) | Connect a cable or WiFi and run the line again. Nothing was changed. |
| One site named as blocked | A firewall blocks it (github.com, pypi.org, ollama.com or huggingface.co). Ask the network administrator to open it. |
| A permission window (Git or Python) | Press Yes. |
| A friend app (Reconize, All-Jao) says it could not be downloaded | A private repository (All-Jao is) needs a GitHub key. The installer tries, in order: a key already in `C:\Users\<you>\.ssh`; a key on a plugged-in USB stick in a folder `mice_keys` (the read-only deploy key `mice_deploy_alljao` + `.pub` made for that repo, or `id_ed25519` + `id_ed25519.pub`, ideally with a passphrase added by `ssh-keygen -p` on a COPY, or a read-only deploy key made only for that repo; passphrase typed once or in `MICE_KEY_PASS`; add `--forget-key` to delete the copy afterwards); one browser sign-in; a new key for this PC to paste at https://github.com/settings/ssh/new. Never put a key in the repo or in a download. Nobody at the screen, or `--no-signin`: that app is skipped, the rest installs; run the line again. |
| "Not tested on real hardware" for AMD | Expected: the AMD kind has not been tried on a real AMD PC. Send the log file if it fails. |
| Not enough disk space | The install needs about 15 GB free. Free some space or use another drive with `$env:MICE_ROOT='D:\Mice'`. |
| You want to start over with a clean PC | Remove MICE with `irm https://raw.githubusercontent.com/Mannaja78520/final_proj_mice/main/uninstall.ps1 \| iex`, then run the install line. |
| "Some things are left" after removing MICE | Restart Windows and run the same remove line again; it names what is left. |
| It stops at the same place twice | Send the log file to the maintainer: `C:\Mice\mice_system\.local\logs\install.log`. |

Wrong kind of PC chosen? See [Choose your kind of PC](choose-your-pc.md#change-the-kind-later).
Every option the installer understands: `python tools/install_mice.py --help` and [docs/INSTALL.md](../INSTALL.md).
