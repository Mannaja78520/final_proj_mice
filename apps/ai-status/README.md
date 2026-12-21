# MICE AI Status Monitor

Displays local/cloud AI provider health, latency, GPU/NPU readiness, and active model routing.

## Run Modes (Standalone / Hub)

- **Via Hub:** `http://127.0.0.1:8642/app/ai-status/`

## Connected Apps & Integration

| App | Direction | What is shared |
| --- | --- | --- |
| `apps/voice` | Upstream | Reports STT/LLM/TTS provider status |
| `apps/faces` | Upstream | Reports CUDA/OpenVINO face inference readiness |

## Reuse & Modding

- Configuration lives in `config/` (`config/partners.json`, `config/ai-status.json` if present) rather than hardcoded URLs.
- See [apps/README.md](../README.md) for the full MICE ecosystem map.
