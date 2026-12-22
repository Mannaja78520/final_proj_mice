บางส่วน (Partly) — หน้าเว็บ `faces`, `camera`, `gacha` และ `all-jao` (game) ดึงหรือส่งข้อมูลใบหน้าผ่าน **MICE Hub** (`:8642`) แต่ **Voice** (`apps/voice/face_link.py`) และ **Face Watcher** (`apps/faces/service.py`, `:8769`) คุยตรงกับ **Face_Regonize** (`:8000`) และ Voice ยังคุยตรงกับ `:8769` ด้วย ไม่ได้ผ่าน Hub ส่วน `tv`, `photobooth`, `photobooth-apoe` ไม่มีการเรียกข้อมูลใบหน้าในโค้ดของรีโปนี้

> ขอบเขต: อ่านโค้ดอย่างเดียว (Read-only) ใน branch `claude/face-data-map` ไม่แก้โค้ด ไม่แตะรีโปเพื่อน ไม่เริ่ม/หยุดแอปใด ๆ
> หมายเหตุ: ไม่มีโฟลเดอร์ `apps/game/` ในรีโปนี้ แอปเกมที่เชื่อมกับ Hub คือ `apps/all-jao/` (`config/partners.json:15-73`)

## แผนภาพการเชื่อมต่อ (Who talks to whom)

```mermaid
flowchart LR
  subgraph External["โปรแกรมภายนอก / กล้อง"]
    FR["Face_Regonize (Reconize)\n127.0.0.1:8000"]
    CAM["USB / ESP32-CAM / URL camera"]
    AJ["All-Jao Games\n127.0.0.1:4173"]
    PB["Photobooth :8121\nPhotobooth APOE :8131"]
  end

  subgraph Hub["MICE Hub (:8642)"]
    CR["cam_relay.py\n/api/dev/cam.stream"]
    HAF["hub_api_faces.py\n/api/faces/state|rules|start"]
    HAG["hub_api_gacha.py\n/api/gacha/* (@face)"]
    HAC["hub_api_cameras.py\n/api/cameras?face=1\n/api/cameras/face"]
    PL["partner_launch.py\nenv MICE_HUB_URL"]
  end

  subgraph Helpers["บริการภายใน (Loopback)"]
    FW["apps/faces/service.py\nFace Watcher (:8769)\n/state /present /presence /rules"]
    LK["apps/faces/look.py\nLooker"]
    VS["apps/voice/service.py\n+ face_link.py"]
  end

  subgraph UI["หน้าเว็บ (ผ่าน Hub)"]
    UF["apps/faces/index.html"]
    UC["apps/camera/app.js"]
    UG["apps/gacha/index.html"]
    UAJ["apps/all-jao/link.js"]
    UTV["apps/tv/"]
    UPB["apps/photobooth/index.html"]
  end

  CAM --> CR
  FR -- "WS /api/node/events-feed\n& poll /api/history" --> FW
  FR -- "GET /api/auth/me\nPOST /api/auth/login" --> FW
  CR -- "cam.stream?dev=..." --> LK
  LK -- "POST /api/look\n(เมื่อ openapi.json มี)" --> FR
  HAC -- "GET /api/cameras?face=1" --> LK
  PL -. "MICE_HUB_URL={hub}\n(เมื่อ Hub เป็นคนเปิด)" .-> FR

  FW -- "GET /state /rules" --> HAF
  HAF -- "POST /rules" --> FW
  UF --> HAF

  UC -- "POST /api/cameras/face" --> HAC

  FW -- "GET /present?seconds=10" --> HAG
  UG -- "@face" --> HAG
  UAJ -- "POST /api/gacha/game\ndefaultPerson=@face" --> HAG
  AJ --> UAJ

  FW -- "GET /present /state /presence\n(ตรง ไม่ผ่าน Hub)" --> VS
  FR -- "GET /api/settings, /api/node/status,\n/api/history, POST /api/look|/upload\n(ตรง ไม่ผ่าน Hub)" --> VS

  FW -- "POST /api/speak (ทักทาย)" --> Hub
```

## ตารางสรุปรายแอป

| แอป | รับข้อมูลใบหน้าผ่าน Hub หรือไม่ | เส้นทางจริง | หมายเหตุ |
| --- | --- | --- | --- |
| **faces (UI)** `apps/faces/index.html` | **ผ่าน Hub** | `/api/faces/state`, `/api/faces/rules`, `/api/faces/start` -> Hub -> `:8769` | ตั้งใจให้เบราว์เซอร์บน WiFi ไม่ยิง `:8769` เอง |
| **faces (watcher)** `apps/faces/service.py` | **ไม่ผ่าน Hub** (ต่อไป `:8000` ตรง) | WS `/api/node/events-feed`, poll `/api/history`, login `/api/auth/login`, check `/api/auth/me`, present `/api/node/{id}/present` | อ่านภาพกล้องผ่าน Hub (`cam_relay`) เพื่อส่งต่อไป `POST /api/look` ของ `:8000` |
| **camera** `apps/camera/app.js` | **ผ่าน Hub** | `POST /api/cameras/face` ตั้งค่าสวิตช์ว่ากล้องไหนให้ Face Watcher ใช้ | Hub ส่งรายการกล้องที่เปิดสวิตช์ให้ `look.py` ผ่าน `GET /api/cameras?face=1` |
| **gacha** `apps/gacha/`, `hub_api_gacha.py` | **ผ่าน Hub** | เมื่อ `person == "@face"` Hub เรียก `hub_api_faces.ask("GET", what="/present?seconds=10")` | **พบจุดเสี่ยง/บั๊ก:** `hub_api_gacha.py:196` อ่านคีย์ `name` แต่ `/present` ส่งคีย์ `who` (ดูด้านล่าง) |
| **game (`all-jao`)** `apps/all-jao/link.js` | **ผ่าน Hub** | เกมส่ง `alljao:win` -> `link.js` `POST /api/gacha/game` โดย `defaultPerson: "@face"` | Hub เป็นคนแปล `@face` ด้วย `face_now()` ใน `hub_api_gacha.py` |
| **voice** `apps/voice/face_link.py` | **ไม่ผ่าน Hub** (ตรงทั้ง `:8769` และ `:8000`) | หลัก: `GET :8769/present`, fallback `:8769/state`, presence `:8769/presence`; ตรงไป `:8000`: login, `/api/settings`, `/api/node/status`, `/api/history`, `/api/look` (หรือ `/api/recognition/upload` ถ้ามี `persist=false`) | ไม่ผ่าน `hub_api_faces.py` เลย |
| **tv** `apps/tv/` | **ไม่ใช้ข้อมูลใบหน้า** | ไม่พบการเรียก `face`, `8769`, `8000`, `reconize` ใน `apps/tv/` | ตรวจด้วย `git grep` |
| **photobooth / photobooth-apoe** | **ไม่ใช้ข้อมูลใบหน้า** | `apps/photobooth/index.html` ใช้ `MICE.PartnerPage("photobooth")` เปิด `:8121` / `:8131` อย่างเดียว | ไม่พบลิงก์ข้อมูลใบหน้ากับ Hub หรือ `:8769` ในรีโปนี้ |

## รายการเส้นเชื่อมพร้อมหลักฐาน (`file:line`)

| # | ต้นทาง -> ปลายทาง | ช่องทาง / Endpoint | หลักฐาน | สถานะ |
| --- | --- | --- | --- | --- |
| 1 | `config/faces.json` กำหนดที่อยู่ Watcher และ Hub | `service: http://127.0.0.1:8769`, `hub: http://127.0.0.1:8642` | `config/faces.json:12`, `config/faces.json:17` | verified-in-code |
| 2 | `config/partners.json` กำหนดที่อยู่ Face_Regonize และ API ที่ขอ | `api: http://127.0.0.1:8000`, `asks.look: /api/look`, `asks.present: /api/node/{node_id}/present` | `config/partners.json:153`, `config/partners.json:170-185` | verified-in-code |
| 3 | `Face_Regonize` -> `apps/faces/service.py` | WS `/api/node/events-feed?token={token}&include=presence` | `config/partners.json:274`, `apps/faces/service.py:1124-1127` | verified-in-code |
| 4 | `Face_Regonize` -> `apps/faces/service.py` | Poll `/api/history?page_size=100&after_seq={after_seq}` (เริ่มที่ `latest_seq`) | `config/partners.json:291-294`, `apps/faces/service.py:1093` | verified-in-code |
| 5 | `apps/faces/service.py` -> `Face_Regonize` | `POST /api/auth/login` และ `GET /api/auth/me` | `apps/faces/service.py:249-255`, `apps/faces/service.py:301-303` | verified-in-code |
| 6 | `apps/faces/service.py` -> `Face_Regonize` | `GET /api/node/{id}/present` (เฉพาะเมื่อ `/openapi.json` มี) | `apps/faces/service.py:527-531`, `apps/faces/friend_api.py:163-179` | verified-in-code |
| 7 | `apps/faces/look.py` <- Hub `cam_relay` | `/api/dev/cam.stream?dev=<dev>` (opt-in `&stream=face`) | `apps/faces/look.py:45-61`, `main_python/cam_relay.py:347,390,473` | verified-in-code |
| 8 | `apps/faces/look.py` -> `Face_Regonize` | `POST /api/look` (เฉพาะเมื่อ `/openapi.json` มี และต้องตอบ `"kept": false`) | `apps/faces/look.py:92-125`, `apps/faces/friend_api.py:132-160` | verified-in-code |
| 9 | `apps/faces/look.py` <- Hub Cameras API | `GET /api/cameras?face=1` (sync ทุก 10 วินาที) | `apps/faces/look.py:157-172`, `main_python/hub_api_cameras.py:57-62` | verified-in-code |
| 10 | Hub `partner_launch.py` -> `Face_Regonize` | ส่ง env `MICE_HUB_URL={hub}` (และ `MICE_HUB_GPU_LEASE=1`, `RECONIZE_HYBRID_EMBED=1`) ตอน Hub เปิด Reconize | `config/partners.json:214-218`, `main_python/partner_launch.py:127-133` | verified-in-code (ฝั่งรับในรีโปเพื่อนไม่ได้ตรวจซ้ำในงานนี้ -> inferred ว่าใช้เมื่อมีตัวแปร) |
| 11 | `apps/faces/service.py` เปิด loopback API | `GET /health`, `/state`, `/rules`, `/presence`, `/present`; `POST /count`, `/rules`, `/act` (ไม่ตั้ง CORS) | `apps/faces/service.py:944-1010` | verified-in-code |
| 12 | Hub `hub_api_faces.py` <-> Watcher `:8769` | `GET /api/faces/state` -> `/state`; `GET/POST /api/faces/rules` -> `/rules`; `POST /api/faces/start` | `main_python/hub_api_faces.py:41,54-62,126-162` | verified-in-code |
| 13 | `apps/faces/index.html` -> Hub `hub_api_faces.py` | `MICE.Api.post("/api/faces/start")`, `MICE.Api.get("/api/faces/state")`, `fetch("/api/faces/rules")` | `apps/faces/index.html:182,227,327,475` | verified-in-code |
| 14 | `apps/camera/app.js` -> Hub `hub_api_cameras.py` | `POST /api/cameras/face` (`{dev, on}`) | `apps/camera/app.js:175-176`, `main_python/hub_api_cameras.py:69,94` | verified-in-code |
| 15 | `apps/gacha/index.html` -> Hub `hub_api_gacha.py` | ส่ง `person: "@face"` ไปที่ `/api/gacha/dispense|can|random|game` | `apps/gacha/index.html:66`, `main_python/hub_api_gacha.py:304-324` | verified-in-code |
| 16 | `apps/all-jao/link.js` -> Hub `hub_api_gacha.py` | `POST /api/gacha/game` โดยใช้ `defaultPerson: "@face"` จาก `config/partners.json` | `config/partners.json:58`, `apps/all-jao/link.js:48-55` | verified-in-code |
| 17 | Hub `hub_api_gacha.py` -> Watcher `:8769` | `face_now()` เรียก `_hub.hub_api_faces.ask("GET", what="/present?seconds=10")` | `main_python/hub_api_gacha.py:188-196` | verified-in-code |
| 18 | `apps/voice/face_link.py` -> Watcher `:8769` | `GET /present?camera=...&seconds=120`, fallback `GET /state`, presence `GET /presence` | `apps/voice/face_link.py:92-151,164-179` | verified-in-code |
| 19 | `apps/voice/face_link.py` -> `Face_Regonize` | `POST /api/auth/login`, `GET /api/settings`, `GET /api/node/status`, `GET /api/history` (fallback เมื่อ watcher ล่ม), `POST /api/look` (หรือ `/api/recognition/upload?persist=false`) | `apps/voice/face_link.py:259-265,288-295,319-325,380-431,455-520` | verified-in-code |
| 20 | `apps/tv/` | ไม่พบการเรียกข้อมูลใบหน้า | `git grep` บน `apps/tv/` (0 ผลลัพธ์) | verified-in-code |
| 21 | `apps/photobooth/index.html` | เปิด partner `photobooth` (`:8121`) อย่างเดียว ไม่มีข้อมูลใบหน้า | `apps/photobooth/index.html:34-38`, `config/partners.json:89-120` | verified-in-code |

## ข้อสังเกตสำคัญที่พบระหว่างตรวจสอบ (ไม่ได้แก้โค้ด)

- **คีย์ไม่ตรงกันใน `gacha` / `all-jao` (`@face`)** (ยืนยันด้วยการรันจริงแล้ว):
  - `main_python/hub_api_gacha.py:196` อ่าน `(people[0].get("name") or "")` จากคำตอบของ `GET /present?seconds=10`
  - แต่ `apps/faces/friend_api.py:92` (เส้นทาง `look`) และ `apps/faces/service.py:546` (เส้นทาง `feed`) ส่งคีย์ `"who"` (ไม่มีคีย์ `"name"`)
  - ทดสอบแบบจำลองคำตอบ `/present` (ไม่แตะหุ่นยนต์หรือแอปที่รันอยู่, ไม่แก้โค้ด):
    ```powershell
    python -c "import sys, types; sys.path.insert(0, 'main_python'); import hub_api_gacha as g; g._hub = types.SimpleNamespace(hub_api_faces=types.SimpleNamespace(ask=lambda method, what: ({'people': [{'who': 'Alice', 'known': True}]}, 200))); print('with who:', repr(g.face_now())); g._hub.hub_api_faces.ask = lambda method, what: ({'people': [{'name': 'Alice', 'known': True}]}, 200); print('with name:', repr(g.face_now()))"
    ```
  - ผลลัพธ์:
    ```text
    with who: ''
    with name: 'Alice'
    ```
  - สรุป: `face_now()` คืนค่า `""` เมื่อ `/present` ส่งคีย์ `"who"` ตามสัญญาปัจจุบัน จึงทำให้ `@face` หาชื่อคนไม่เจอ (แนะนำเปิด task แยกเพื่อแก้และเพิ่ม regression test)
- **ความซ้ำซ้อนของทางผ่าน**:
  - `hub_api_faces.py` เป็นตัวกลางให้หน้าเว็บ (`apps/faces/index.html`) และ `hub_api_gacha.py`
  - แต่ `apps/voice/face_link.py` ไม่ผ่าน Hub โดยต่อตรงไปทั้ง `:8769` และ `:8000` (รวมถึงเก็บ login/token และ fallback poll `/api/history` เอง)
- **ข้อควรระวังเรื่องกล้อง**:
  - `apps/camera/app.js:130` ระบุให้เลือกกล้อง USB/ESP32-CAM ผ่านสวิตช์ของ Hub เท่านั้น อย่าเลือกกล้องตัวเดียวกันใน Face_Regonize ซ้ำ เพราะ USB/ESP32-CAM รับได้ทีละ 1 การเชื่อมต่อ
