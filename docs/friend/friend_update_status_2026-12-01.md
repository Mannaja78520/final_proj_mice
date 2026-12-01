# เพื่อน update 2026-12-01: อะไรเสร็จแล้ว ฝั่งเราทำอะไร เหลืออะไรให้เพื่อน

ตรวจโค้ดเพื่อนที่ pull มาแล้ว (อ่านอย่างเดียว ไม่แก้): **Face_Regonize `46e958b`** (ใหม่ 16 commits จาก `26129fa` ที่เราตรวจรอบก่อน)
**Photobooth `d11cffa`** และ **All-Jao-Games `863255f`** ไม่มี commit ใหม่ของเพื่อน (มีแค่ Help ที่เราใส่เอง) ดังนั้นข้อขอของสองแอปนี้ยังเหลือครบ

ฉบับนี้ใช้คู่กับ `friend_requests_to_send_2026-11-26.md` (เลขข้อตามฉบับนั้น) ข้อที่เสร็จแล้วตัดออกจากรายการที่ต้องส่ง

## ข้อของเราที่เพื่อนทำแล้ว (Face_Regonize) และฝั่งเราต่อให้แล้ว

| ข้อ | เพื่อนทำ | หลักฐาน (ในโค้ดเพื่อน) | ฝั่งเรา |
|---|---|---|---|
| 1 JWT_SECRET / admin123 | ติดตั้งใหม่สร้างค่าสุ่ม, เตือนตอน start, `GET /api/system/security`, แบนเนอร์ใน admin | `security_defaults.py`, `scripts/init_env.py` | watcher บอกว่าใช้บัญชีแบบไหน และถ้า login ค่าโรงงาน `admin/admin123` ถูกปฏิเสธ จะบอกให้สร้าง `robot-hub` |
| 2 กล้องจาก hub (Face) | หน้า CCTV รายการกล้อง + สตรีมของ hub (`MICE_HUB_URL`) | `hub_camera.py`, `api/hub_cameras.py` | **hub ตั้ง `MICE_HUB_URL` ให้เองตอนเปิด Reconize** (รูปแบบ `/api/cameras` และ `/api/dev/cam.stream` ตรงกับของเรา) |
| 3 หลีกทางเสียง + คิว GPU | งานเบื้องหลังทุกตัวผ่าน `engine.hold(BACKGROUND)` และขอคิว `background` จาก hub (`MICE_HUB_GPU_LEASE=1`, fail-open) รวม backfill ตัวตน | `hub_scheduler.py`, `identity_backfill_service.py` | hub ตั้ง `MICE_HUB_GPU_LEASE=1` ให้เอง (`config/scheduler.json` มีคลาส `background` และ `speech` อยู่แล้ว) |
| 6 batch embedding | hybrid แบบ opt-in (`RECONIZE_HYBRID_EMBED=1`) และ `/api/look/batch` ใช้ shape เดียวกับ `/api/look` | `engine.py`, `docs/experiments/2026-12-01-hub-followups.md` C2 | hub ตั้ง `RECONIZE_HYBRID_EMBED=1` ให้เอง (เพื่อนปิดไว้เพราะ RTX 4050 6 GB ของเพื่อน; เครื่องเรา 12 GB วัดแล้ว p95 665 → 64 ms; ถ้า VRAM ไม่พอเพื่อนเช็คเองและกลับไปลูปเดิม) |
| 7 มือถือ / `?lang=` | sidebar ยุบที่ <768 px, หน้า 404, จำ `?lang` | `Layout.tsx`, `language.ts` | ไม่ต้องทำ (ข้อความในหน้ายังเป็นอังกฤษอย่างเดียว) |
| 8 `person_id`, บัญชี machine | `person_id` ใน `/api/people`; `robot-hub` ใช้ได้ทุกเส้นที่เราเรียก | `api/people.py`, `docs/robot-integration-api.md` | อ่านบทบาทจาก `/api/auth/me` (ดูใน `/health` ของ watcher: `accountRole`) |
| 18 video-scheduler กิน CPU | แก้แล้ว (เพื่อนวัด 20-24% → 0.4-0.5% ของ 1 คอร์) | `video_scheduler.py`, `local_video_experiment.py` | ไม่ต้องทำ |
| P3-12 `detected_at` +07:00 | มีอยู่แล้ว | `api/history.py` | — |

อื่น ๆ ที่เพื่อนเพิ่มและเรารับแล้ว: รายการกล้อง hub ตอบภายใน 3 วิ มี "รายการล่าสุด" สำรอง (C5 — ฝั่ง hub ของเราเองก็แก้ให้ตอบทันทีแล้วใน PR #296 จึงแทบไม่ต้องใช้ตัวสำรอง)

## เพื่อนประเมินแล้วไม่ทำ เรารับ (ไม่ต้องทำอีก)
- ข้อ 9 (`gpu_mem_limit`, threads) และข้อ 10 (decode ย่อ) — เพื่อนวัดว่าไม่ต่าง/จำนวนหน้าเปลี่ยน
- ข้อ 16 NVENC ของกล้อง (กล้องส่งภาพดิบ), ข้อ 17 AMD/DirectML (รอการ์ดจริง)
- C4 วอร์มโมเดลด้วยภาพหน้าคนจริง — เพื่อนทดลองแล้วไม่ปล่อย (หน้าแรกเร็วขึ้นแต่เปิดช้าลง 2.3-3.6 วิ)

## คำถามที่เพื่อนถามฝั่ง hub: คำตอบ
1. **webhook ตอนจำคนได้ (P3-13a): ไม่ต้องทำ** watcher ของเราฟัง `events-feed` (WebSocket) เป็นหลัก และอ่าน `/api/history` ตามทันอยู่แล้ว จึงไม่ต้องมีตัวรับที่ hub
2. **login:** hub ใช้ `main_python/faces_login.json` (ไม่อยู่ใน git) ใส่ `robot-hub` ตามเอกสารเพื่อน ตอนนี้ PC นี้ยังไม่มีไฟล์นี้ (ใช้ `admin/admin123` ค่าโรงงาน) — ดูหัวข้อ "ที่ต้องทำเองบน PC"
3. **ห้ามสแกนกล้องซ้ำ:** hub สแกนกล้อง PC (`config/faces.json look`) ที่ 4 ภาพ/วินาที ถ้าตั้งสถานี CCTV ของ Reconize ให้ใช้กล้องตัวเดียวกัน จะรันจำนวนครั้งสองเท่า ให้เลือกทางใดทางหนึ่ง
4. **ลิงก์ภาษา:** hub แนบ `?lang=` ให้อยู่แล้ว

## เหลือให้เพื่อนทำ (ยังไม่มีการเปลี่ยนแปลงในโค้ดเพื่อน)
**All-Jao-Games** (ฉบับ 2026-11-26): **เราแก้ให้แล้วบน branch `mice-hub-fields` ของเพื่อน** (user อนุญาต 2026-12-01; ยังไม่ merge เข้า main ของเพื่อน): รายการเกมกลาง `games.json` + `GET /api/games` (แต่ละเกมบอกเองว่าผลอยู่ที่ไหน ชื่อผู้เล่นมาจากช่องไหน/ฟิลด์ไหน และ prize id ไหนไม่ได้รางวัล; เพิ่มเกมใหม่ = เพิ่มบรรทัดในไฟล์), quiz ส่ง `result.total`, วงล้อส่ง `result.noPrize`, เกมจับคู่มีช่องชื่อ, ป้าย `???????????` เป็น «ชื่อผู้เล่น»; ฝั่ง hub อ่านรายการนี้ผ่าน proxy (ถ้าไม่มีก็ใช้ค่าใน partners.json เหมือนเดิม) ทดสอบ node --test 28/28 + QC เบราว์เซอร์ฝั่งเรา เหลือ: admin `1234` ในเบราว์เซอร์, ที่อยู่ hub จากค่าตั้ง, server เปิดเอง + หยุดวาดเมื่อ `document.hidden`
**Photobooth:** ข้อ 2 รับกล้องเป็นลิงก์ MJPEG ของ hub (+ `h264_nvenc`); ข้อ 5 รับ Bearer ที่ localhost / บอกขั้นตอนจับคู่ / ส่ง event `session.finished`; ข้อ 12 `/api/health` ไม่ต้อง login; ข้อ 14 ชื่อจาก Reconize, frame-ancestors สำหรับ hub, endpoint อ่านอย่างเดียว
**Face_Regonize (P3 ที่เพื่อนเลื่อน):** `want=persons`, โหลดโมเดลตอนใช้ครั้งแรกแล้วปล่อยเมื่อว่าง, TensorRT/DirectML — ทำเมื่อพร้อม ไม่เร่ง

## ปัญหาฝั่งเพื่อนที่พบรอบนี้
ไม่พบบั๊กใหม่ในโค้ดที่เพื่อนเพิ่ม (อ่านรูปแบบการเรียก hub ทั้งสองทางเทียบกับ hub ของเรา ตรงกัน) สิ่งที่ยังไม่ได้ยืนยันกับของจริง (เพื่อนเขียนไว้เองใน `launch-readiness-2026-11-26.md` "Still unverified"): กล้องของ hub จริง, เสียงจริงตอนโหลดหนัก, รุ่นที่ release จริงของตัวอัปเดต
สิ่งเดียวที่ควรบอกเพื่อน: ข้อมูลวัดของเรา (RTX 5070 Ti 12 GB, ทุกแอปรันพร้อมกัน) ชี้ว่า hybrid ได้ผลดีกว่าที่เพื่อนวัดบน RTX 4050 6 GB — ถ้าเพื่อนจะเปลี่ยนค่าเริ่มต้น ให้ตัดสินจากการ์ดที่ VRAM ว่างพอ (โค้ดเช็ค VRAM อยู่แล้ว) ไม่ต้องรีบ เพราะ hub เปิดให้เองบนเครื่องเรา

## ที่ต้องทำเองบน PC นี้ (ไม่ใช่งานเพื่อน)
- สร้างบัญชี `robot-hub` ใน Reconize: `cd Face_Regonize\backend` แล้ว `.venv\Scripts\python.exe scripts\manage_machine_user.py create --username robot-hub` (แสดงรหัสครั้งเดียว) แล้วเขียนลง `main_python\faces_login.json` เป็น `{"reconize": {"username": "robot-hub", "password": "..."}}` ฝั่งเราไม่ทำให้เองเพราะเป็นการเขียนฐานข้อมูลในโฟลเดอร์ของเพื่อน
- ตั้ง `JWT_SECRET` / รหัส admin ตามขั้นตอนใน `docs/launch-readiness-2026-11-26.md` ของเพื่อน (`.env` บน PC นี้ตั้งค่าไว้แล้วทั้งสองค่า)
- git ในโฟลเดอร์ Face_Regonize บน PC นี้แสดงไฟล์ "แก้ไข" 56 ไฟล์ที่ต่างกันแค่ตัวขึ้นบรรทัด (CRLF) — ไม่ใช่งานของเพื่อน ไม่กระทบการ pull แต่ถ้า pull ไม่ผ่านให้บอก
