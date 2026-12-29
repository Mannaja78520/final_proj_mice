# MICE Command room

One screen for every app: what is on, a few numbers, what needs a person, and which apps work together. Staff only.

**Technician page** (`/app/room/tech.html`, from `main_python/tech_room.py`): boards, USB ports, cameras in use, open reports, log errors (administrators). It reads only what the Hub already knows; **Search again** is the one thing that searches.

## Run Modes (Standalone / Hub)

- **Via Hub:** `http://127.0.0.1:8642/app/room/`
- **Beside standalone apps:** `/app/room/` on any app started with `--alone`. It is listed once two apps run on this PC.

## Connected Apps & Integration

| App | Direction | What is shared |
| --- | --- | --- |
| `apps/gacha` | Upstream | Prizes given and refused in this event |
| `apps/faces` | Upstream | Whether faces are being followed |
| `apps/voice` | Upstream | Whether the voice helper runs |
| `apps/camera` | Upstream | Number of cameras added |
| Friend apps | Upstream | On or off, and Start |

## Reuse & Modding

- Pairs and hidden apps: `config/room.json`.
- A new number for an app: one `of_<app id>` method in `main_python/command_room.py`.
- See [apps/README.md](../README.md) for the full MICE ecosystem map.

## Do not change without the user

- Only logged-in staff see it. It shows and starts apps; it never stops one or changes a setting.
