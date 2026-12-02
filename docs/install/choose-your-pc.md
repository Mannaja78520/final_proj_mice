# Choose your kind of PC

[← README](../../README.md) · [Install guide](../INSTALL.md) · [After the install](after-install.md) · [Troubleshooting](troubleshooting.md)

The all-in-one install line looks at your PC, **suggests** a kind and asks. Press Enter to take
the suggestion (no answer in one minute takes it too). If you already know your kind, use its own line:
it asks nothing and installs only what that kind needs. Each line is a complete install on its own.

| Kind | For | What it installs |
|---|---|---|
| `nvidia` | A GeForce or RTX card with 4 GB of video memory or more | Ollama, the CUDA libraries for voice and AI, Reconize in graphics-card mode |
| `intel-nuc` | An NUC or Intel Core Ultra laptop with no separate card (built-in graphics, maybe an NPU), such as the MSI Cubi NUC AI | Ollama on the processor and OpenVINO; MICE measures once whether the built-in graphics, the NPU or the processor is fastest and then uses it |
| `amd` | A Radeon card. **Not tested on real AMD hardware yet**: it should install; if it fails, send the log file ([troubleshooting](troubleshooting.md)) | Ollama with AMD's ROCm files; hearing and Reconize run on the processor |
| `cpu` | Any other PC, or a card that is too small | Ollama on the processor only, nothing extra: same quality, each answer takes longer |

Put the text in the second column of the next table in front of the install line, in PowerShell:

| Kind | Put in front |
|---|---|
| `nvidia` | `$env:MICE_PROFILE='nvidia'; ` |
| `intel-nuc` | `$env:MICE_PROFILE='intel-nuc'; ` |
| `amd` | `$env:MICE_PROFILE='amd'; ` |
| `cpu` | `$env:MICE_PROFILE='cpu'; ` |

For example, an NUC:

```
$env:MICE_PROFILE='intel-nuc'; irm https://raw.githubusercontent.com/Mannaja78520/final_proj_mice/main/install.ps1 | iex
```

## Which kind is my PC?

Press Ctrl, Shift and Esc to open Task Manager, open the Performance tab and look at the GPU entries.
A name with NVIDIA or GeForce is `nvidia`. A name with AMD or Radeon is `amd`. Only Intel names (Intel Arc,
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
