# MICE Help Center

Unified 4-language (TH/EN/ZH/JA) user manual built from each app's `help/` folder.

## Run Modes (Standalone / Hub)

- **Via Hub:** `http://127.0.0.1:8642/help.html`

## Connected Apps & Integration

| App | Direction | What is shared |
| --- | --- | --- |
| All `apps/*/help/` | Upstream | Aggregated by `python tools/build_web.py` into `help.html` |

## Reuse & Modding

- Configuration lives in `config/` (`config/partners.json`, `config/help.json` if present) rather than hardcoded URLs.
- See [apps/README.md](../README.md) for the full MICE ecosystem map.
