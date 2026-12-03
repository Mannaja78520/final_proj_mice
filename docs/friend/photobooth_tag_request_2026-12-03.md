# Photobooth: ขอแท็กใหม่ (2026-12-03)

เจ้าของ repo Photobooth ช่วยออกแท็ก `dummy-patch-009-...` ที่รวมคอมมิต `e044d0e` ขึ้นไป

เหตุผล: คอมมิตนั้นเพิ่ม `admin-set-password --factory-default` และ `install-main.ps1` ตั้งรหัสเริ่มต้น
`admin` / `admin123` ให้เอง ตัวติดตั้งของเราใช้แท็ก `dummy-patch-008-sticker-corner-handles` ซึ่งเก่ากว่า
จึงยังได้รหัสสุ่มที่แสดงบนหน้าจอ แท็กเก่าไม่มีคำสั่งอื่นที่ตั้งรหัส 8 ตัวอักษรได้ (โปรไฟล์ prod บังคับ 12 ตัวขึ้นไป)

เมื่อได้แท็กใหม่ เราจะเปลี่ยน `-Release` ใน `config/install.json` ให้ตรงกัน
