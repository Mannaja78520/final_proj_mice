# MICE Apps — Integration & Architecture Map

Every app under `apps/` is designed to work **standalone** (direct loopback/partner API) and **integrated** through **MICE Hub** (`:8642`), so booths, games, voice, and robots can be deployed together or independently.

```mermaid
flowchart LR
  QR[QR Face Enrollment<br/>/app/faces/enroll.html or :8769/enroll] -->|POST /api/people + PDPA| FR[Face_Regonize :8000]
  FR -->|WS + /api/look| FW[apps/faces :8769]
  FW <-->|/api/faces/*| HUB[MICE Hub :8642]
  FW -->|Direct /present| VOICE[apps/voice :8767]
  HUB -->|@face /api/gacha/game| GACHA[apps/gacha]
  ALLJAO[apps/all-jao :4173] -->|alljao:win| GACHA
  HUB -.->|Hub mode /api/faces/present| APOE[Kittifirst/APOE Games]
  FW -.->|Direct mode /present| APOE
  HUB -.->|Hub mode /api/faces/present| PB[Kittifirst/Photobooth-APOE :8131]
  FW -.->|Direct mode /present| PB
  CAM[apps/camera] -->|cam_relay| FW
  VOICE --> STUDIO[apps/studio / Nong]
```

## App Directory

| App | Role | Links with | README |
| --- | --- | --- | --- |
| `faces` | Reconize watcher + QR PDPA enrollment | `Face_Regonize`, `voice`, `gacha`, `APOE`, `Photobooth-APOE`, `camera` | [faces/README.md](faces/README.md) |
| `voice` | Multilingual voice assistant | `faces`, `Face_Regonize`, `gacha`, `studio` | [voice/README.md](voice/README.md) |
| `gacha` | Prize dispenser controller | `faces`, `all-jao`, `voice`, `firmware` | [gacha/README.md](gacha/README.md) |
| `all-jao` | Local café games bridge | `All-Jao-Games`, `gacha`, `faces` | [all-jao/README.md](all-jao/README.md) |
| `photobooth` | Standard Photobooth launcher | `ChocolateOwO/Photobooth`, `camera` | [photobooth/README.md](photobooth/README.md) |
| `photobooth-apoe` | APOE Photobooth + Face Gate | `Kittifirst/Photobooth-APOE`, `faces`, `camera` | [photobooth-apoe/README.md](photobooth-apoe/README.md) |
| `camera` | Shared camera owner (`cam_relay`) | `faces`, `photobooth`, `tv` | [camera/README.md](camera/README.md) |
| `studio` | Nong robot studio & choreography | `voice`, `faces`, `firmware` | [studio/README.md](studio/README.md) |
| `tv` | Venue TV & `/guest/` launcher | `photobooth`, `photobooth-apoe`, `APOE`, `camera` | [tv/README.md](tv/README.md) |
| `ai-status` | AI provider & NPU/GPU monitor | `voice`, `faces` | [ai-status/README.md](ai-status/README.md) |
| `room` | Command room: every app's state and pairs | `gacha`, `faces`, `voice`, `camera` | [room/README.md](room/README.md) |
| `lab-test` | RS485 & servo bench diagnostics | `firmware` | [lab-test/README.md](lab-test/README.md) |
| `help` | 4-language unified Help | All `apps/*/help/` | [help/README.md](help/README.md) |
