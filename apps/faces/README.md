# MICE Faces (Reconize Watcher & QR Enrollment)

Watches Face_Regonize (:8000) via WebSocket/history/look, exposes loopback API (:8769), and provides self-service QR face enrollment with PDPA consent.

## Run Modes (Standalone / Hub)

- **Standalone:** `http://127.0.0.1:8769` (`/present`, `/state`, `/presence`, `/rules`, `/enroll`, `/enroll/check`)
- **Via Hub:** `http://127.0.0.1:8642/app/faces/` (`/api/faces/present`, `/api/faces/state`, `/api/faces/rules`, `/api/faces/enroll`)

## Connected Apps & Integration

| App | Direction | What is shared |
| --- | --- | --- |
| `Face_Regonize` (:8000) | Upstream | Identity matching, `/api/look`, `/api/people`, `/api/pdpa/record` |
| `apps/voice` | Downstream | Reads `/present` & `/state` to greet and address the speaker by alias |
| `apps/gacha` & `apps/all-jao` | Downstream | Resolves `@face` via Hub `/api/faces/present` for player/prize attribution |
| `Kittifirst/APOE` | Downstream | Dual-mode (`auto`/`hub`/`direct`) reads `/present` (alias/id only) |
| `Kittifirst/Photobooth-APOE` | Downstream | Dual-mode Face Gate checks `/present` + links guests to `/enroll` |
| `apps/camera` | Upstream | Shared camera frames via Hub `cam_relay` (`/api/dev/cam.stream`) |

## Reuse & Modding

- Configuration lives in `config/` (`config/partners.json`, `config/faces.json` if present) rather than hardcoded URLs.
- See [apps/README.md](../README.md) for the full MICE ecosystem map.
