# MICE Gacha (Prize Dispensers)

Controls ESP32 prize dispensers over USB, RS485, or WiFi, with per-person/per-event limits, Google Sheet sync, and game webhooks.

## Run Modes (Standalone / Hub)

- **Via Hub:** `http://127.0.0.1:8642/app/gacha/` (`/api/gacha/dispense`, `/api/gacha/game`, `/api/gacha/can`)

## Connected Apps & Integration

| App | Direction | What is shared |
| --- | --- | --- |
| `apps/faces` | Upstream | Resolves `person: "@face"` to the nearest consented alias via `/present` |
| `apps/all-jao` | Upstream | Game win events trigger `/api/gacha/game` |
| `apps/voice` | Upstream | Voice Q&A triggers prize dispensing |
| `firmware/mice_gacha` | Downstream | Sends `GDISPENSE` / `GSTOCK` commands over USB/RS485/WiFi |

## Reuse & Modding

- Configuration lives in `config/` (`config/partners.json`, `config/gacha.json` if present) rather than hardcoded URLs.
- See [apps/README.md](../README.md) for the full MICE ecosystem map.
