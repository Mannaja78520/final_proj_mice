# OmniVoice helper (the "น้อง" voice)

Weights: `k2-fsa/OmniVoice`, **CC BY-NC: non-commercial use only**.
Needs an NVIDIA card with about 3.5 GB free. Without it the voice app speaks
with the backup voice.

Everything it needs lives in `.local/tts_omni/` (git ignores it):

- `venv/` — Python with `torch` (CUDA) and `omnivoice`
- `hf/` — the downloaded model (`HF_HOME`)
- `reference.wav` — 24 kHz clip of a **synthetic** voice to copy
- `reference.txt` — the words said in that clip

```powershell
python -m venv .local\tts_omni\venv
.local\tts_omni\venv\Scripts\python.exe -m pip install torch torchaudio --index-url https://download.pytorch.org/whl/cu128
.local\tts_omni\venv\Scripts\python.exe -m pip install omnivoice soundfile
```

The voice app starts `server.py` by itself (`config/voice_providers.json`).
When the chosen voice is an own voice it starts with Voice and with the model
preload, because it loads for 40 s or more. Idle unload closes it like the other
models.
The first start downloads the model into `hf/`.
