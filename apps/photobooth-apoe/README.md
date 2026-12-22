# MICE Photobooth APOE Launcher

Launches the separated APOE Photobooth (:8131 kiosk, :8133 delivery, :8135 TV) with consent-aware Face Gate and paper statistics.

## Run Modes (Standalone / Hub)

- **Standalone:** `http://127.0.0.1:8131/booth`
- **Via Hub:** `http://127.0.0.1:8642/app/photobooth-apoe/`

## Connected Apps & Integration

| App | Direction | What is shared |
| --- | --- | --- |
| `Kittifirst/Photobooth-APOE` (:8131) | Partner | Booth UI, Admin, Face Gate (`/api/booth/face-gate/*`) |
| `apps/faces` (:8769 / Hub :8642) | Upstream | Dual-mode Face Gate checks `/present` and links unregistered guests to `/enroll` |
| `apps/camera` | Optional | Shared PC camera stream for booth/TV screens |

## Reuse & Modding

- Configuration lives in `config/` (`config/partners.json`, `config/photobooth-apoe.json` if present) rather than hardcoded URLs.
- See [apps/README.md](../README.md) for the full MICE ecosystem map.
