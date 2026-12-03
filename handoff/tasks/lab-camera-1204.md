# Camera test with real cameras on the NUC (user runs it 2026-12-04)

Owner: claude
Status: waiting for the cameras (not run: none connected on 2026-12-03)

Branch: -
Last commit: -
Plan: -
Updated: -

## ทดสอบกล้องจริง (ทำตามลำดับ ใช้เวลาประมาณ 15 นาที)
เตรียม: ต่อกล้อง USB / เปิดบอร์ด ESP32-CAM ให้อยู่ WiFi วงเดียวกับ NUC แล้วเปิด Hub

0. รีสตาร์ท NUC หนึ่งครั้งก่อนเริ่ม แล้วเปิด Hub ใหม่ (เพื่อให้ Reconize ใช้ GPU+NPU) เช็คว่าท้ายไฟล์ `C:\MICE\MICE_system\.local\face\face_openvino.log` มีบรรทัด `applied` ของวันนี้หลังเปิด Reconize
1. เปิด PowerShell ที่ `C:\MICE\MICE_system\.claude\worktrees\reverent-einstein-ef3fe3` (สคริปต์นี้ยังไม่เข้า main) รัน `C:\MICE\MICE_system\.local\venv\Scripts\python.exe tools\cam_day.py` ต้องขึ้น PASS ทุกกล้อง (รูปอยู่ใน `.local\cam_day` ของโฟลเดอร์นั้น)
2. หน้า Cameras (`/app/camera/`): เห็นภาพสดครบทุกตัว เปิดดูซ้อน 2 หน้าต่างได้ และกดถ่ายภาพได้
3. กดเพิ่มกล้องเครือข่าย 1 ตัว (ถ้ามี) แล้วลบออก
4. บอร์ด ESP32-CAM: เข้า Settings ที่การ์ด ลองปรับความละเอียด ภาพต้องเปลี่ยน
5. Reconize: เปิดจาก Hub ลงทะเบียนหน้า 1 คน แล้วเดินผ่านกล้อง ต้องจำชื่อได้ ลองคนแปลกหน้า 1 คนต้องไม่ทักเป็นคนอื่น
6. Faces (`/app/faces/`): ติ๊กกล้องที่ใช้จำหน้า แล้วดูว่าชื่อขึ้นในหน้า Faces และ Voice ทักทายถูกคน
7. เปิดกล้อง 2 ตัวพร้อมกันกับ Reconize นาน 5 นาที ดู Task Manager ว่า NPU ทำงาน และภาพไม่ค้าง
8. Photobooth และ Photobooth APOE: ถ่าย 1 รอบต่อแอป ต้องได้รูป (ปิดแอปกล้องอื่นก่อนถ้ากล้องไม่ว่าง)

จดผล: ข้อไหนไม่ผ่านให้ถ่ายรูปหน้าจอ แล้วส่งกลับพร้อมไฟล์ `C:\MICE\MICE_system\.claude\worktrees\reverent-einstein-ef3fe3\.local\cam_day\result.json`

## Next
1. After the user's run: record the numbers in docs/experiments/experiment-records.md.
