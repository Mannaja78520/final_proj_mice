# The deploy test (install MICE in a throw-away Windows PC)

User 2026-12-03: simulate a real install in a VM, only when asked, and choose how. `python qc/run_qc.py` never starts it
(`check_deploy_qc` holds that); it takes from half an hour to several hours (it downloads what a customer downloads), so ask for it before a release or after an installer change.

    python tools/deploy_qc.py                       what can be chosen, and whether this PC is ready
    python tools/deploy_qc.py run                   quick, main version, kind of PC picked by itself
    python tools/deploy_qc.py run --level full      AI models, friend apps, a Windows restart, a second run of the command
    python tools/deploy_qc.py run --profile intel-nuc     or nvidia, amd, cpu, all, or several with commas
    python tools/deploy_qc.py run --ref my-branch   a version that is pushed but not merged (the VM installs from GitHub)
    python tools/deploy_qc.py run --steps install,check --keep --show    part of it, and keep the PC to look at
    python tools/deploy_qc.py clean                 delete test PCs an interrupted run left behind
    python tools/deploy_qc.py last                  the last result again

| Step | What it proves |
|---|---|
| install | the one command works on a Windows that never had Git, Python or the Visual C++ Runtime |
| check | the hub answers, one desktop icon, an auto-start task, the voice packages load, the list of made things exists |
| reboot + check | after a Windows restart MICE comes back by itself |
| repeat + check | running the command again repairs and does not double anything |
| uninstall | `uninstall.ps1` ends with "clean" |
| leftovers | programs, tasks, services, shortcuts, folders, PATH, variables, firewall and power settings are the same as before the install. Does not trust the installer's own list |

## How it works

- `config/deploy_qc.json`: the levels and their steps, the VM's memory, what Windows changes by itself ("windowsNoise").
  Something new in "leftovers" is a fault of the installer's list (`tools/installer/manifest.py`): fix that, do not add it to the noise.
- `tools/deploy_vm/vbox.py`: every run makes its own linked clone of the clean snapshot and deletes it. It refuses to
  change a VM whose name does not start with `mice-deploy-`.
- `tools/deploy_vm/guest.py` + `guest.ps1`: each step runs from a scheduled task on the signed-in desktop of the test PC
  with administrator rights, as after pressing Yes once.
- `tools/deploy_vm/session.py`: memory and disk first (a short PC gives the VM less memory, under 4 GB it is refused and
  the running VMs are named), then the steps, then the verdict.
- It waits while a normal QC run is going on (`--now` does not). With `--wait` it also waits until the PC has enough free memory.
- Results: `_out/deploy_qc/<time>_<level>_<kind>/`: `result.json`, the window's text and `install.log` of each step, a picture of the screen.

## The same test on GitHub's Windows (when VirtualBox freezes)

GitHub lends a real Windows PC for up to six hours and throws it away afterwards. `.github/workflows/install-test.yml` runs the
same steps there (`tools/deploy_vm/on_github.py`). It starts only when somebody asks:

- put the label `install-test` (the program only) or `install-test-full` (AI models and friend apps too) on a PR. To run again, take the label off and put it back.
- or start it by hand: GitHub, Actions, Install test, Run workflow.

The answer is the file `result.json` in the download `install-test-quick` or `install-test-full` of that run.
It does not prove: a Windows without Git and Python (GitHub's PC has them), a restart of Windows, and private friend repos.

## What it cannot prove

The VM has no graphics card, NPU, camera or microphone. `--profile nvidia` proves the packages install, not that the card
is used. All-Jao is a private repository: without a key in the VM it is skipped with a warning.

## The clean Windows (once per PC)

This PC has it: `mice-win11-test`, snapshot `clean-win11` (made 2026-12-03 from the Windows 11 ISO, with Guest Additions and
automatic sign-in). Never start or change that snapshot. On another PC make a VM with VirtualBox's unattended install
(Windows 11 ISO, 50 GB disk, EFI, TPM 2.0, Guest Additions on), switch it off, take a snapshot and put both names in
`config/deploy_qc.json`. The Windows login is read from the file VirtualBox leaves beside the VM, or from the git-ignored
`.local/deploy_vm.json` (`{"user": "...", "password": "..."}`).
