# MICE Photobooth Launcher (Standard)

Launches and embeds the standard Photobooth partner (:8121 kiosk, :8125 TV screen) inside MICE Hub and the `/guest/` launcher.

## Run Modes (Standalone / Hub)

- **Standalone:** `http://127.0.0.1:8121/booth`
- **Via Hub:** `http://127.0.0.1:8642/app/photobooth/`

## Connected Apps & Integration

| App | Direction | What is shared |
| --- | --- | --- |
| `ChocolateOwO/Photobooth` (:8121) | Partner | Booth capture, frames, stickers, QR delivery |
| `apps/camera` | Optional | Shared PC camera stream for booth/TV screens |

## Reuse & Modding

- Configuration lives in `config/` (`config/partners.json`, `config/photobooth.json` if present) rather than hardcoded URLs.
- See [apps/README.md](../README.md) for the full MICE ecosystem map.
