# MICE Voice Assistant

Multilingual STT -> LLM -> TTS voice helper (:8767) with speaker identity awareness and prize-question hooks.

## Run Modes (Standalone / Hub)

- **Standalone:** `http://127.0.0.1:8767` (talks directly to `apps/faces :8769` or `Face_Regonize :8000`)
- **Via Hub:** `http://127.0.0.1:8642/app/voice/`

## Connected Apps & Integration

| App | Direction | What is shared |
| --- | --- | --- |
| `apps/faces` (:8769) | Upstream | Reads `/present` / `/presence` to know who is talking |
| `Face_Regonize` (:8000) | Upstream (fallback) | Direct `/api/look` when watcher is offline |
| `apps/gacha` | Downstream | Eligible voice answers can trigger a prize dispense |
| `apps/studio` | Downstream | Sends synchronized speech/gesture cues to the robot |

## Reuse & Modding

- Configuration lives in `config/` (`config/partners.json`, `config/voice.json` if present) rather than hardcoded URLs.
- See [apps/README.md](../README.md) for the full MICE ecosystem map.
