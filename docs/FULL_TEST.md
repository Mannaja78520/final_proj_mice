# Run the full test of a PC with one command

[← README](../README.md) · [Install guide](INSTALL.md) · [Choose your kind of PC](install/choose-your-pc.md)

One command checks that MICE works on this PC and measures how fast every app is on every chip it has.
Open PowerShell and paste:

```
irm https://raw.githubusercontent.com/Mannaja78520/final_proj_mice/main/test.ps1 | iex
```

If MICE is not installed yet it installs it first (the same installer as in the [install guide](INSTALL.md)), then runs the test by itself.
It takes from one to several hours: leave the PC alone and do not open other heavy programs. Close the browser tabs that play video.

## What it runs, in this order

| Step | What it does |
|---|---|
| hardware | Reads the PC: the **processor** and the **graphics** are looked at apart (AMD or Intel processor, NVIDIA, Radeon or built-in graphics, the NPU) |
| qc | The full quality-check suite of this copy of MICE (`python qc/run_qc.py --quiet`) |
| facepack | The secret face test pack (zip): checked, unpacked, handed to the face tests. Left out without a zip |
| videos | A few event videos from the public Drive folder (2 from cam01, 2 from cam02, never all ~200 GB), and a few pictures from each |
| speed | `docs/experiments/2026-12-03_nuc/run_all.py`: every app on every chip pair, speed (average, lowest, highest), memory (RAM and video memory), processor, graphics and NPU use, then the report with charts |

Every chip is named exactly (for example "NPU", "iGPU", "CUDA"), never just "GPU".
The speed step is **skipped** while another program uses the graphics chip above 20 %, because it would measure that program and not MICE. Close it and run the command again.

## The face test pack (secret, never in git)

The 126-person face database and photos are in one zip (`mice_nuc_all.zip`) that is passed in, never downloaded and never committed.
Three ways to give it:

1. A path in the command: `$env:MICE_FACETEST_ZIP='D:\mice_nuc_all.zip'; irm https://raw.githubusercontent.com/Mannaja78520/final_proj_mice/main/test.ps1 | iex`
2. A path to the local tool: `python tools/full_test.py --zip D:\mice_nuc_all.zip` (add `--sha256 1f97b994` to check it is the zip you mean).
3. Nothing: if a person is at the PC a file window opens and you choose the zip. Close the window to skip.

The tool checks the zip is whole, writes its sha256 into the results, unpacks it into its own folder under `.local/full_test/pack` (a file that would
land outside that folder stops the unpack), and finds `facetest.py` inside. Reconize must sit next to MICE (`C:\MICE\Face_Regonize`), the installer puts it there.
Without a zip, everything else still runs and **the summary says plainly that the face tests were not run**.

## The local command

```
python tools/full_test.py                       the same test; asks only for the face zip (a window), if a person is there
python tools/full_test.py --zip PACK.zip        the face pack by path
python tools/full_test.py --qc changed          only the checks of the changed files (default: all); --qc none to leave QC out
python tools/full_test.py --no-videos           do not download the event videos
python tools/full_test.py --label laptop        the name of this PC in the results (default: the computer name)
```

Options for the one-line command go in `$env:MICE_TEST_ARGS`, for example `$env:MICE_TEST_ARGS='--qc none --no-videos'`.

## How far is it? (percent while it runs)

The console prints a line at every step and every 5 minutes, for example `[ 37%] qc (150 of 410 checks) | left about 3 h 05 min, done ~18:40`.
The same is written, every 15 seconds, into the results folder: `PROGRESS.txt` (one line in English and one in Thai) and `progress.json`
(percent, step, parts done, time left, every step's state). Read either from far away without touching the run.
The percent is by **expected minutes** per step (`config/full_test.json` `progress.weights`, first guesses), not by equal steps; a step that is left
out (no face zip, `--qc none`, `--no-videos`) leaves the total at once. Inside QC it counts finished checks, inside the speed step it counts the parts `run_all.py`
prints as `PROGRESS done/total`. The time left is scaled by how fast the finished steps really were. It stays below 100 % until the very end.

## Where the results are

`<MICE>\MICE_system\.local\full_test\<name>-<date>\`

| File | What it is |
|---|---|
| `PROGRESS.txt`, `progress.json` | How many percent is done, the step now and the time left (kept up to date during the run) |
| `SUMMARY.md` | Plain result: each step ok / failed / skipped and why. A list of everything that was left out |
| `experiments/report.md` and `report_*.png` | Tables and charts: for each job the best chip, then every chip with average, lowest and highest. Beside it the older results of other PCs in the repo, for comparison |
| `hardware.json`, `pack.json`, `videos.json` | What the PC is; the zip's name and sha256 (no pictures, no names); which videos came down |
| `qc.log`, `speed.log` | The full text of those steps |

These folders are not in git (`.local`). To keep the numbers, add them to `docs/experiments/experiment-records.md` with the setup, the date and the verdict. Never commit the pack, its results with names, or the videos.

## What is not tested yet

- **AMD is not tested on real hardware.** The AMD kinds of PC (Radeon card, Ryzen with built-in graphics) are decided from the same data and checked against fakes only; the Ryzen AI NPU is only detected, nothing uses it yet.
- Face scoring of the event videos is not automated: the videos and a few pictures per video come down, but `config/full_test.json` `videos.faceCommand` is empty until the face pack's `facetest.py` has a command for them (the NUC did it by hand, see `experiment-records.md`, 2026-12-04).
- The real pack, the real Drive download and a real Windows PC are tested by hand; the QC check `check_full_test` runs the real code against fakes.

## For maintainers

The steps and limits are data in `config/full_test.json`; the code is `tools/full_test.py` and `tools/fulltest/` (`runner.py` the steps, `pack.py` the zip, `videos.py` Drive,
`guard.py` the busy-chip rule). The QC check is `check_full_test`.
