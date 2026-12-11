# Using the MICE Hub's cameras from another program (one list, one stream)

สรุปไทย: ทุกกล้อง (ESP32-CAM, กล้องเว็บแคมของ PC, กล้อง IP/โทรศัพท์ที่เพิ่มในหน้า Cameras, กล้องทดลอง) อยู่ในรายการเดียวของ hub และอ่านภาพได้ด้วยที่อยู่เดียวกันทุกแอป
Windows ให้โปรแกรมเดียวถือกล้องหนึ่งตัว จึงให้ hub เป็นคนเปิดกล้องครั้งเดียวแล้วแจกภาพ แอปอื่นไม่ต้องเปิดกล้องเอง เพิ่มกล้องใหม่ที่ hub แล้วทุกแอปเห็นเอง

Hub address on the same PC: `http://127.0.0.1:8642` (the hub's port can differ; the friend apps get it as `MICE_HUB_URL`).

| What | Request | Answer |
|---|---|---|
| All cameras | `GET /api/cameras` (`?face=1` only the ones the face watcher reads) | `{"ok":true,"cameras":[{"dev","name","kind","live","face","removable"}]}` |
| Live picture | `GET /api/dev/cam.stream?dev=<dev>` | `multipart/x-mixed-replace; boundary=MICE`, one `image/jpeg` per part (about 640 px wide, 10 per second for webcams and links). `503` + `Retry-After` while the camera is busy or not yet delivering |
| One picture | `GET /api/dev/cam.jpg?dev=<dev>` | `image/jpeg` |
| Kinds that can be added | `GET /api/cameras/kinds` | link (an `http(s)://`, `rtsp://`, `rtmp://` address), demo (a test picture) |
| Add / remove (hub login) | `POST /api/cameras/add {name, kind, value}`, `POST /api/cameras/remove {id}` | the new camera is in the list at once; nothing else has to be changed |

`dev` names: `pc:<webcam name>` (this PC's webcam, `pc:` = the first one), `cam:<id>` (added by a person), `wifi:<ip>` (an ESP32-CAM board). A USB-cable ESP32-CAM (`usb:`) cannot stream; use its WiFi address.

Rules for programs that use it:
- Read the list every time you show a choice (cameras come and go); do not store a list.
- Ask for the stream only while somebody looks at it, and close the connection when they stop. The hub opens the camera on the first viewer and lets it go after the last, so a camera that nobody watches is free for any program that wants to open it directly.
- Many viewers are fine: the hub opens the camera once and every reader gets the same pictures.
- Same PC only for programs; other devices on the WiFi go through the hub's own pages (login).

Who uses it now:
- MICE face watcher (`config/faces.json` `look`), Voice, the watch window and recordings: always.
- Face_Regonize CCTV page: since their 2026-11-26 version, when started by the hub (the hub sets `MICE_HUB_URL`, see `config/partners.json` `env`).
- Photobooth: option on branch `mice-hub-camera` of their repo (`PHOTOBOOTH_HUB_URL`), not in their main yet.
- A new program: copy `Face_Regonize/backend/app/services/hub_camera.py` (small, bounded client) or call the two GETs above.
