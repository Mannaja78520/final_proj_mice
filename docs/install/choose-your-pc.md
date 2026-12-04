# Choose your kind of PC

[← README](../../README.md) · [Install guide](../INSTALL.md) · [After the install](after-install.md) · [Troubleshooting](troubleshooting.md)

The all-in-one install line looks at your PC, **suggests** a kind and asks. Press Enter to take
the suggestion (no answer in one minute takes it too). If you already know your kind, use its own line:
it asks nothing and installs only what that kind needs. Each line is a complete install on its own.

| Kind | For | What it installs |
|---|---|---|
| `nvidia` | A GeForce or RTX card with 4 GB of video memory or more | Ollama, the CUDA libraries for voice and AI, Reconize in graphics-card mode |
| `intel-nuc` | An NUC or Intel Core Ultra laptop with no separate card (built-in graphics, maybe an NPU), such as the MSI Cubi NUC AI | Ollama on the processor and OpenVINO; MICE measures once whether the built-in graphics, the NPU or the processor is fastest and then uses it |
| `amd-apu` | An AMD Ryzen with Radeon built-in graphics and no separate card, such as a mini PC. **Not tested on real AMD hardware yet** | Ollama; MICE measures once whether the built-in graphics (Vulkan) or the processor is faster; hearing and Reconize run on the processor |
| `amd` | A Radeon card. **Not tested on real AMD hardware yet**: it should install; if it fails, send the log file ([troubleshooting](troubleshooting.md)) | Ollama with AMD's ROCm files; hearing and Reconize run on the processor |
| `cpu` | Any other PC, or a card that is too small | Ollama on the processor only, nothing extra: same quality, each answer takes longer |

Put the text in the second column of the next table in front of the install line, in PowerShell:

| Kind | Put in front |
|---|---|
| `nvidia` | `$env:MICE_PROFILE='nvidia'; ` |
| `intel-nuc` | `$env:MICE_PROFILE='intel-nuc'; ` |
| `amd` | `$env:MICE_PROFILE='amd'; ` |
| `amd-apu` | `$env:MICE_PROFILE='amd-apu'; ` |
| `cpu` | `$env:MICE_PROFILE='cpu'; ` |

For example, an NUC:

```
$env:MICE_PROFILE='intel-nuc'; irm https://raw.githubusercontent.com/Mannaja78520/final_proj_mice/main/install.ps1 | iex
```

## The processor and the graphics card are different things

The installer looks at them **apart**: an AMD processor can sit beside an NVIDIA card, an Intel one beside a Radeon.
The graphics (the separate card, else the built-in graphics) choose the kind; an Intel processor with built-in graphics or an NPU
adds OpenVINO **on top** of that kind, so the NPU and the built-in graphics still help beside a big card.

| Processor | Graphics | Kind installed | Runtime |
|---|---|---|---|
| Intel or AMD | NVIDIA card, 4 GB or more | `nvidia` | CUDA |
| Intel (built-in graphics or NPU) | NVIDIA card, 4 GB or more | `nvidia` + OpenVINO layer | CUDA for the card, OpenVINO for the Intel graphics and NPU |
| AMD | NVIDIA card, 4 GB or more | `nvidia` | CUDA |
| Intel or AMD | Radeon card | `amd` | Ollama's AMD files (ROCm, Vulkan tried by the same Ollama); hearing and faces on the processor |
| Intel (built-in graphics or NPU) | Radeon card | `amd` + OpenVINO layer | the above, plus OpenVINO for the Intel parts |
| Intel Core Ultra or other Intel | built-in graphics (maybe an Intel Arc card), no other card | `intel-nuc` | OpenVINO |
| AMD Ryzen | Radeon built-in graphics, no card | `amd-apu` | Ollama on the built-in graphics (Vulkan) if that measures faster than the processor; the rest on the processor |
| AMD (no built-in graphics) or anything else | none, or a card under 4 GB | `cpu` | the processor |

The old names `nvidia`, `amd`, `intel-nuc` and `cpu` work exactly as before (`MICE_PROFILE`, `--profile`); `amd-apu` is the new one. The install shows what it found
(`processor = ..., separate graphics card = ..., built-in graphics = ..., AI chip (NPU) = ...`) so you can see why it suggested a kind.

**AMD is not tested on real hardware.** The two AMD kinds and the Ryzen AI NPU (only detected, nothing uses it yet) are decided from data and checked against fakes;
the install says so in its log and in the summary. DirectML is not used: onnxruntime-directml would replace the CUDA/OpenVINO packages the apps need.

## Which kind is my PC?

Press Ctrl, Shift and Esc to open Task Manager, open the Performance tab and look at the GPU entries.
A name with NVIDIA or GeForce is `nvidia`. A name with AMD or Radeon is `amd`, or `amd-apu` when it is only the built-in "AMD Radeon(TM) Graphics" of a Ryzen processor. Only Intel names (Intel Arc,
Intel UHD), with an NPU entry on a newer PC, is `intel-nuc`. If you are not sure, use the all-in-one line.

## Change the kind later

```
$env:MICE_ARGS='--ask-profile'; irm https://raw.githubusercontent.com/Mannaja78520/final_proj_mice/main/install.ps1 | iex
```

It shows the list again. Packages of the old kind that are already installed stay (harmless).

## For maintainers

The kinds are data in `config/install_profiles.json`. A new kind is an entry there, its words in
`config/install_text.json` and a line in the Help page. What the hardware itself needs (runtimes,
packages, drivers) comes from `config/hardware_profiles.json` when it exists. `python tools/install_mice.py --list-profiles` prints them.
