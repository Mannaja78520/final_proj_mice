# MICE Camera Manager

Manages USB, ESP32-CAM, and URL cameras through a single owner (`cam_relay`) so multiple apps can share one physical camera.

## Run Modes (Standalone / Hub)

- **Via Hub:** `http://127.0.0.1:8642/app/camera/` (`/api/cameras`, `/api/dev/cam.stream`)

## Connected Apps & Integration

| App | Direction | What is shared |
| --- | --- | --- |
| `apps/faces` | Downstream | Reads `/api/cameras?face=1` and `/api/dev/cam.stream` for `/api/look` |
| `apps/photobooth` & `apps/photobooth-apoe` | Downstream | Optional shared PC camera feed |
| `apps/tv` | Downstream | Live camera preview on venue screens |

## Reuse & Modding

- Configuration lives in `config/` (`config/partners.json`, `config/camera.json` if present) rather than hardcoded URLs.
- See [apps/README.md](../README.md) for the full MICE ecosystem map.
