# MICE Nong Studio

Robot choreography, servo calibration, motion timeline, and live control UI for Nong.

## Run Modes (Standalone / Hub)

- **Via Hub:** `http://127.0.0.1:8642/studio/`

## Connected Apps & Integration

| App | Direction | What is shared |
| --- | --- | --- |
| `apps/voice` | Upstream | Triggers robot gestures alongside spoken responses |
| `apps/faces` | Upstream | Greeting rules can trigger saved robot moves via `/api/speak` |
| `firmware/mice_nong` | Downstream | Sends servo/motion commands over USB/RS485/WiFi |

## Reuse & Modding

- Configuration lives in `config/` (`config/partners.json`, `config/studio.json` if present) rather than hardcoded URLs.
- See [apps/README.md](../README.md) for the full MICE ecosystem map.
