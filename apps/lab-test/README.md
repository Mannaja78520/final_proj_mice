# MICE Hardware Lab Test

Guided bench diagnostics for RS485 bus census, servo torque/range checks, and hardware verification.

## Run Modes (Standalone / Hub)

- **Via Hub:** `http://127.0.0.1:8642/app/lab-test/`

## Connected Apps & Integration

| App | Direction | What is shared |
| --- | --- | --- |
| `firmware/mice_nong` & `firmware/mice_gacha` | Downstream | Runs hardware bus/servo/dispenser diagnostics |

## Reuse & Modding

- Configuration lives in `config/` (`config/partners.json`, `config/lab-test.json` if present) rather than hardcoded URLs.
- See [apps/README.md](../README.md) for the full MICE ecosystem map.
