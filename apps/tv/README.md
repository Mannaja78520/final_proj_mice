# MICE TV & Guest Display

Venue TV / touchscreen display controller and guest activity launcher (`/guest/`).

## Run Modes (Standalone / Hub)

- **Via Hub:** `http://127.0.0.1:8642/app/tv/` and `http://127.0.0.1:8642/guest/`

## Connected Apps & Integration

| App | Direction | What is shared |
| --- | --- | --- |
| `apps/photobooth` & `apps/photobooth-apoe` | Downstream | Opens booth guest screens on touch TVs |
| `Kittifirst/APOE` | Downstream | Launches café games from the guest menu |
| `apps/camera` | Upstream | Optional live camera feed |

## Reuse & Modding

- Configuration lives in `config/` (`config/partners.json`, `config/tv.json` if present) rather than hardcoded URLs.
- See [apps/README.md](../README.md) for the full MICE ecosystem map.
