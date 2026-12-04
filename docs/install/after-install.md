# After the install

[← README](../../README.md) · [Install guide](../INSTALL.md) · [Choose your kind of PC](choose-your-pc.md) · [Troubleshooting](troubleshooting.md)

- **Start:** double-click **MICE Hub** on the desktop. It also starts by itself when Windows starts, and is
  brought back if it stops, hangs or uses too much memory (it restarts once a night at 04:30).
- **Open the page:** **MICE Hub** opens it, or go to <http://localhost:8642>. There is only this one icon.
- **Stop / Update:** buttons **Stop MICE** and **Update MICE** in the hub's **Settings** (on the PC where MICE runs; press twice). Or run the install line again: it repairs and updates,
  and keeps your projects, sequences, shows and passwords).
- **Where it lives:** `C:\MICE` (the install line with `$env:MICE_ROOT='D:\MICE'` in front uses another folder).
  The program is in `C:\MICE\MICE_system`, the friend apps beside it.
- **Hub login:** the hub asks for its admin login on first use; see the Help page, topic Accounts.
- **Reconize:** its first admin password is shown only once during the install, so the installer saves it in
  `C:\MICE\MICE_system\.local\reconize_first_login.txt`.
- **Photobooth:** the first login is `admin` / `admin123` (factory default). Change it in Photobooth Admin after the first sign-in.
- **Logs:** `C:\MICE\MICE_system\.local\logs\install.log` (the install) and `hub.log` (the hub, rotated, never grows without limit).
- **Left running for days:** to come back after a power cut, also set Windows to sign in by itself and set the
  PC to switch on when the power returns (BIOS).
