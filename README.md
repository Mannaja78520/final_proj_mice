# MICE — code

Software for the **MICE** event installation (Meetings, Incentives, Conferences, Exhibitions): the ESP32 firmware
every module board runs, the PC hub that finds and controls them, the voice and face apps, the humanoid pose editor,
and the experiment plan used to test the whole thing.

## Contents

- [Installation](#installation): [Requirements](#requirements) · [Quick install](#quick-install) · [What gets installed](#what-gets-installed) · [Choose your hardware](#choose-your-hardware) · [Recommended hardware](#recommended-hardware) · [After the install](#after-the-install) · [Troubleshooting](#troubleshooting)
- [About the system](#about-the-system)
- [Folders](#folders)

## Installation

ติดตั้งด้วยคำสั่งเดียวบน Windows: เปิด PowerShell, วางบรรทัดข้างล่าง, กด Enter.

### Requirements

- Windows 10 or 11, 64-bit (Windows on ARM is not supported)
- An internet connection during the install
- About 15 GB of free disk space
- 16 GB of memory is enough (the voice, the local AI and face recognition use about 8 GB between them, before the hub and a browser); 32 GB gives more room when the cameras run too
- A graphics card is **not** required. An NVIDIA card makes the voice and AI much faster; every other PC works on the processor

### Quick install

Open **PowerShell**, paste this line and press **Enter**:

```powershell
irm https://raw.githubusercontent.com/Mannaja78520/final_proj_mice/main/install.ps1 | iex
```

The first install takes about 20 to 40 minutes. Keep the window open. A window may ask for permission while Git
or Python is installed: press **Yes**. If it stops or the internet drops, paste the same line again: it continues
where it stopped and skips what is done. With no internet it says so in Thai and English and changes nothing.

To remove MICE again, with everything the installer made (your own work is saved to Documents first):

```powershell
irm https://raw.githubusercontent.com/Mannaja78520/final_proj_mice/main/uninstall.ps1 | iex
```

### What gets installed

| Step | What happens |
|---|---|
| Check | Windows, internet and disk space |
| Tools | Git, Python 3.13 and Node.js if they are missing |
| MICE | The program, in `C:\MICE\MICE_system` |
| Python packages | In their own environment (`.local\venv`), nothing system-wide |
| Local AI | Ollama and the Thai model `typhoon25-4b`, which run on this PC without internet |
| Voice | The Thai speech-hearing models, downloaded ahead of time |
| Friend apps | Reconize (faces) and All-Jao (games), set up with their own installers |
| Desktop | One shortcut, MICE Hub (Update and Stop MICE are buttons in the hub's Settings) |
| Always on | The PC stays awake on mains power, and MICE starts by itself at Windows sign-in and is restarted if it stops |

### Choose your hardware

The install line looks at your PC, **suggests** a kind and asks; press Enter to take the suggestion
(no answer within a minute takes it too). If you already know your kind, put its text in front of the install line:
it asks nothing and installs only what that kind needs.

| Kind | For | Put in front of the install line |
|---|---|---|
| `nvidia` | GeForce or RTX card with 4 GB of video memory or more | `$env:MICE_PROFILE='nvidia'; ` |
| `intel-nuc` | Intel Core Ultra mini PC or laptop with built-in graphics and NPU, no separate card (adds OpenVINO) | `$env:MICE_PROFILE='intel-nuc'; ` |
| `amd` | Radeon card. **Not tested on real AMD hardware yet** | `$env:MICE_PROFILE='amd'; ` |
| `amd-apu` | AMD Ryzen with Radeon built-in graphics, no separate card. **Not tested on real AMD hardware yet** | `$env:MICE_PROFILE='amd-apu'; ` |
| `cpu` | Any other PC. Works everywhere, same quality, slower answers | `$env:MICE_PROFILE='cpu'; ` |

The processor and the graphics card are looked at apart (AMD or Intel processor, NVIDIA, Radeon or built-in graphics), so an AMD processor with an NVIDIA card gets CUDA and an Intel processor with a Radeon card gets the AMD files plus OpenVINO.
Details, the full table, how to tell which kind you have, and how to change it later: [Choose your kind of PC](docs/install/choose-your-pc.md).

To test a PC after the install, one line runs the quality checks and measures every app on every chip (the secret face pack is passed as a zip path or chosen in a window): [Run the full test](docs/FULL_TEST.md).

```powershell
irm https://raw.githubusercontent.com/Mannaja78520/final_proj_mice/main/test.ps1 | iex
```

### Recommended hardware

| Option | Spoken answer | Notes |
|---|---|---|
| **PC or laptop with an NVIDIA card** (12 GB RTX laptop measured) | about 2.7 s | Fastest; voice, faces and cameras run together on the card. Install kind `nvidia` |
| **MSI Cubi NUC AI** (Core Ultra 7 155H, model 1UMG-040BTW), no separate card | about 16 to 20 s (estimate) | Small, quiet and low power for an event box. 16 GB of memory is enough: it holds the voice, the AI and face recognition (about 8 GB) with room for the hub, but not much to spare, and the built-in graphics shares that memory when it is used. Two memory sticks (dual channel) matter for speed. Install kind `intel-nuc`. Estimated from a test that emulated the chip on a PC (the estimate does not depend on the memory size); measurement on the real unit is still to come |
| Any other PC, processor only | slower than the NUC | Install kind `cpu`. Works, but the answers take longer |

The measurements behind these numbers are in [docs/experiments/experiment-records.md](docs/experiments/experiment-records.md).

### After the install

Double-click **MICE Hub** on the desktop (it also starts by itself when Windows starts); it opens
<http://localhost:8642>. **Update MICE** and **Stop MICE** are buttons in the hub's **Settings** (on the PC where MICE runs).
To repair or update, you can also run the install line again.
Everything is in `C:\MICE` (another folder: `$env:MICE_ROOT='D:\MICE'` in front of the install line).
More: [After the install](docs/install/after-install.md).

### Troubleshooting

Run the same install line again first: most stops are fixed that way. Still stuck? Send the log file
`C:\MICE\MICE_system\.local\logs\install.log` to the maintainer. More: [Troubleshooting](docs/install/troubleshooting.md)
and the [full install guide](docs/INSTALL.md) (every option, other ways to install, the always-on setup).

## About the system

The installation is a set of **modules**. A module is one ESP32 board with its
own ID, name and type, its own website, an SD card, and two links to the world
at once — **RS485** and **WiFi**. Every module runs the *same* firmware binary;
what it *is* is chosen after flashing (`SET TYPE lift|nong` + reboot).

Module types today:

| Type | What it is |
|---|---|
| `lift` | motor lift that moves between stages, RGB strip, speaker, stage tracking |
| `nong` | humanoid upper body — 2 arms (universal shoulder + universal elbow), waist, shrug |
| `blank` | fresh board, not configured yet |

## ผลงานที่เปิดใช้งานได้

เปิด [ผลงานล่าสุด](results/index.html) หรือเลือก “ผลงานล่าสุด” ในหน้าแรก Hub
ไฟล์เปิดใน Nong Studio พร้อมเพลงอยู่ใน `results/bundles/` วิดีโอและรายงานอยู่ใน `results/cheer/`
โฟลเดอร์นี้เป็นข้อมูลเฉพาะเครื่อง ไม่รวมเพลงหรือไฟล์ผู้ใช้เข้า Git และไม่มีไอคอน Desktop ที่สร้างให้อัตโนมัติ

## Folders

```
firmware/                 ESP32 firmware — one binary for every module type
main_python/              MICE Control Hub — the PC program you start first
nong/main_python_set_nong Nong Studio — 3D pose & sequence editor for the humanoid
apps/                     apps the hub serves (voice, faces, gacha, camera, ...)
config/                   settings and registries, one JSON per subject
tools/ qc/ docs/          developer tools, the QC suite, plan and system headers
scient_test/              the experiment plan: tests, tools, measured results
```

The full map of every root folder is [docs/LAYOUT.md](docs/LAYOUT.md), generated
from `config/layout.json`. Nothing new goes loose at the root: working copies
live in `.staging/<task>`, tool output in `_out/` (QC check_root_tidy).

Installing on another PC, with only some of the apps: [docs/INSTALL.md](docs/INSTALL.md).
Adding, removing or updating an app without code: [docs/extensions.md](docs/extensions.md).

Each folder has its own README with the full detail. Start with the one you
need:

### [firmware/](firmware/) — the module firmware

PlatformIO / ESP32 (`nodemcu-32s`). Shared core services (identity in NVS,
runtime pin map, command router, RS485 bus, web portal, SD store, audio, RGB,
sequence player) plus one folder per module type in `src/modules/`.

One binary per module type — a board carries only its own module's code and
web page:

```
pio run -e mice_nong             # the humanoid
pio run -e mice_lift             # the lift
pio run -e mice_blank            # core only, for a board that is not a module yet
pio run -e mice_module_firmware  # every type in one binary (legacy, kept for now)
```

**[firmware/COMMANDS.md](firmware/COMMANDS.md) is the authoritative reference**
for the command language — the same commands work over the website, the HTTP
API, USB serial, RS485 and inside sequence YAML.

### [main_python/](main_python/) — MICE Control Hub

The first page of everything. Start it and it scans the network for modules by
itself; no typing IPs.

```
MiceHub.exe          Windows (or run_hub.bat)
python main.py       any OS with Python 3.8+ (Ubuntu: sh run_hub.sh)
```

Opens `http://127.0.0.1:8642/` and also prints a WiFi URL that phones and other
laptops on the same network can open. It serves each module's own page over
WiFi **or** USB/RS485, so the UI is identical on every transport, and it hosts
Nong Studio at `/studio/`.

### [nong/main_python_set_nong/](nong/main_python_set_nong/) — Nong Studio

Blender-style editor for the `nong` humanoid: pose the 3D model (drag the servo
rings, or drag the wrist ball for IK), add keyframes like a video editor, and
export a `/moves/*.yaml` sequence onto the module's SD card. Standard library
only; three.js is vendored so it works offline.

```
python main.py       # or double-click run_nong_studio.bat
```

10 logical joints, order everywhere:
`L_SH_P L_SH_R L_EL_P L_EL_R R_SH_P R_SH_R R_EL_P R_EL_R WAIST SHRUG`
(degrees, neutral 90). The keyframe timing formula here is the same one the
firmware uses, so the plan and the real robot stay matched.

### [scient_test/](scient_test/) — the experiment folder

Controlled tests written as experiments: every test names its **Independent
Variable** (the one thing changed), its **Dependent Variable** (what is
measured) and its **Control Variables**. Five test files — `nong` module, `lift`
module, and RS485 / WiFi / USB each on their own — plus `tools/bench.py` for
latency and loss measurements and `results/*.csv` sheets to fill in. Nothing in
here modifies the robot's code.

### [tools/auto_click/](tools/auto_click/)

A standalone `pyautogui` script that waits for a time, finds a button image on
screen and clicks it. Not part of the robot; kept here because it lives with
the rest of the project's tooling.

## Hardware quick reference

| Function | Pins |
|---|---|
| Motor driver (lift) | IN_A 33, IN_B 32 |
| Encoder (lift) | A 25, B 26 |
| Limit switches (lift, active LOW) | top 22, bottom 21 |
| Nong servos 1–8 (signal) | 32, 33, 25, 26, 21, 22, 27, 14 |
| RS485 (UART2) | RX 16, TX 17, DE+/RE 4 |
| microSD (VSPI) | CS 5, SCK 18, MISO 19, MOSI 23 |
| WS2812B strip | 13 |
| I2S amp (MAX98357A) | BCLK 27, LRC 14, DIN 2 |

These are only **defaults** — each board's real pin map lives in its NVS and is
set from the website's "Hardware pins" card, no recompile. Nong servos as
built: PDI-1181MG shoulders (270°), MG90S elbows (180°), TianKongRC 35 kg waist
(270°), MG90S shrug — servo type, gear ratio, pulse range and max °/s are per
joint and changeable at runtime.

Power servos from a separate 5 V supply with common ground; eight MG90S can
pull several amps.

## Just give me the part I need

Three ways in, smallest first. Every command below was run to check it works,
and the sizes are what it actually downloaded.

**1 · Only the app — one file, nothing to install (≈19 MB).**
The `app` branch holds the built hub and nothing else, so this is the whole
download:

```
git clone --branch app --depth 1 https://github.com/Mannaja78520/final_proj_mice.git
```

Then run `MiceHub.exe`. No Python, no PlatformIO, no repository. If you have no
git, the same file downloads from the branch page on GitHub with the **Code →
Download ZIP** button.

**2 · One branch, without the history (≈24 MB).**
`--depth 1` takes the current state only — every past commit is what makes a
full clone big:

```
git clone --branch main --depth 1 https://github.com/Mannaja78520/final_proj_mice.git
```

**3 · One folder out of the repository, without the rest.**
For working on the hub without downloading the firmware, or the other way
round:

```
git clone --filter=blob:none --sparse --depth 1 https://github.com/Mannaja78520/final_proj_mice.git
cd final_proj_mice
git sparse-checkout set main_python
```

Swap `main_python` for `firmware`, or `nong/main_python_set_nong`, or name
several at once. `git sparse-checkout disable` brings everything back without
re-downloading.

> The repository root **is** this `code` folder, so the path is `main_python`
> and not `code/main_python` — a full clone of the parent project is not what
> these URLs give you.

## Getting started

1. Flash any ESP32 with `firmware/` — `pio run -e mice_nong -t upload` (or
   `-e mice_lift`, or `-e mice_blank` if the board is not a module yet).
2. The board boots as **MOD-XXXXXX**, type `blank`. Open its website (it starts
   its own AP if it cannot reach WiFi), set ID / name / type, reboot. The type
   list offers what this binary was built with.
3. Run the hub (`main_python/`) on a PC on the same network — the module shows
   up in the list.
4. For a `nong` board, open Nong Studio from the hub, build a sequence, export
   the YAML to the SD card's `/moves/`, then run it with `MOVE <file>`.

## Complete Installation & Multi-App Simultaneous Running Guide

All system components and partner applications run simultaneously on dedicated, non-overlapping ports:

| Application / Service | Default Port | Role & Function | Launch Command |
|---|---|---|---|
| **MICE Control Hub** | `8642` | Main robot orchestrator, web dashboard, module bus scanner | `dist/MiceHub.exe` or `python main_python/main.py` |
| **Voice AI Service** | `8767` | Speech-to-text, neural TTS voice synthesis, Q&A | `python apps/voice/service.py` (or via Hub button) |
| **All-Jao Games** | `8080` | Interactive mini-games (Claw, Matching, Quiz, Wheel) | `python -m http.server 8080` (or via Hub button) |
| **Reconize** (Face App) | `5173` / `8000` | Facial recognition, visitor log & camera events | `start.bat` in `Face_Regonize` |
| **Photobooth** | `8121` / `8123` | Event photo booth: frames, stickers, QR code to take photos home | `scripts\run-main.ps1` in `C:\Photobooth\Main\app` (or via Hub button) |

---

### Step 1: Install Prerequisites

- **Python**: Version 3.10 to 3.12 recommended.
- **Git**: Installed and configured.
- Install python dependencies:
  ```bash
  pip install -r requirements.txt
  ```

---

### Step 2: Running Everything Together

You can run all 4 apps at the exact same time without port conflicts:

#### 1. Start MICE Hub (Port 8642)
From the repository root:
```bash
python main_python/main.py
```
*(Or launch prebuilt `dist/MiceHub.exe`)*
- Open browser: **`http://127.0.0.1:8642/`**

#### 2. Start Voice AI Service (Port 8767)
From the repository root:
```bash
python apps/voice/service.py
```
*(Or navigate to Hub -> 🎤 Voice -> Click "▶ Start AI Model")*
- Features: Select voice & language (`th-TH-PremwadeeNeural` ⭐, `en-US-JennyNeural` ⭐, etc.).
- Offline STT (Faster-Whisper) + Microsoft Neural TTS + instant FAQ engine.

#### 3. Start All-Jao Games (Port 8080)
From the Hub dashboard, click the **🎮 All-Jao Games** tile, then click **"▶ Start Game Server"** or **"Open All-Jao Games"**.
Alternatively, start the server manually in terminal:
```bash
python -m http.server 8080 --directory "E:/final_proj/mice/All-Jao-Games"
```
- Open browser: **`http://127.0.0.1:8080/`**
- Mini-games suite: Claw Machine, Card Matching, Quiz Game, and Wheel of Fortune.

#### 4. Start Reconize Face App (Ports 5173 & 8000)
From the Hub dashboard, click the **👋 Reconize** tile, then run `start.bat` in `E:/final_proj/mice/Face_Regonize`.
- Web UI: **`http://127.0.0.1:5173/`**
- API: **`http://127.0.0.1:8000/`**

#### 5. Start Photobooth (Ports 8121 & 8123)
From the Hub dashboard, click the **📸 Photobooth** tile, then click **"Open booth screen"** or **"Open admin"**.
The hub starts the installed Main copy (`C:\Photobooth\Main`, never the Dummy dev copy) if it is not running.
The first start also opens a browser tab that pairs itself as the booth screen.
Alternatively, start it manually in PowerShell:
```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File C:\Photobooth\Main\app\scripts\run-main.ps1
```
- Booth (guests): **`http://127.0.0.1:8121/booth`**
- Admin (organizers): **`http://127.0.0.1:8121/admin`**
- Guests' phones download photos on port `8123` (same Wi-Fi only).
- Photobooth blocks being shown inside another page, so the hub opens it in a new tab.
- Where it lives is set in `config/partners.json` (entry `photobooth`).

---

### Step 3: Verification & QC Testing

Verify all MICE components pass the quality gate:
```bash
python qc/run_qc.py "voice"
```
Or run the full QC suite:
```bash
python qc/run_qc.py
```

## Not in this repository

`.pio/` (PlatformIO build output and downloaded libraries, ~230 MB) and other
build trees are ignored — `pio run` regenerates them. The CAD models live
outside this folder, in `../model/`. Partner app sources (`All-Jao-Games`, `Face_Regonize`
and `Photobooth`) are maintained in their respective author repositories.
