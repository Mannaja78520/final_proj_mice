# รายงานตรวจสอบการทำงานซ้ำซ้อนของ AI (2026-12-11)

ขอบเขต: ตรวจสอบเท่านั้น (ไม่แก้โค้ด/กฎ ไม่ commit) เรียงลำดับ **1) ลบที่ไม่จำเป็น → 2) ทำให้ง่าย → 3) ทำส่วนกฎตายตัวให้อัตโนมัติ**

## วิธีประเมินโทเคน/สัปดาห์
- ดึงจาก log จริง 7 วันล่าสุด (นับเฉพาะจำนวน, timestamp, ชื่อคำสั่ง; ไม่เปิดดู secrets):
  - **Claude** (`~/.claude/projects`, 20 ไฟล์, 2,223 turns): รวม `495.84M` โทเคน/สัปดาห์ (ใหม่+output `13.06M`) — รวมจาก `usage` ต่อ turn จริง
  - **Codex** (`~/.codex/sessions`, 10 ไฟล์, 3,682 calls): รวม `570.75M` โทเคน/สัปดาห์ (ใหม่+output `5.90M`) — แบ่งรายกิจกรรมตามสัดส่วน call count **(เดา)**
  - **Gemini/Antigravity**: ไม่มี log กลางในเครื่อง จึงไม่รวมในตัวเลข **(เดา)**

## ตารางจัดอันดับ (Top 5 ขึ้นก่อน)

| อันดับ | กิจกรรม | การดำเนินการ | กฎตายตัว / ตัดสินใจ | โทเคน/สัปดาห์ (รวม / ใหม่) | สคริปต์ หรือ ฮุก | ความเสี่ยง |
|---:|---|---|---|---|---|---|
| 1 | Handoff stubs (`handoff.py take/claim/renew`, `## File status`) | **simplify** | กฎตายตัว (ส่วนเนื้อหาตัดสินใจน้อย) | 89.51M / 1.46M **(Codex เดา)** | รวม `claim+take` + post-commit hook อัปเดต `File status` จาก `git diff` | อัปเดตสถานะไม่ตรงจริงถ้าลืมปิดงาน |
| 2 | Status reports (`handoff.py board`, `git status`, `plan.py`) | **automate** | กฎตายตัว | 77.33M / 2.03M **(Codex เดา)** | `SessionStart` hook / `tools/handoff.py board --brief` 3 บรรทัด | ข้อมูล stale ถ้าไม่ดึงสดก่อนตอบ |
| 3 | QC runs & summaries (`run_qc.py`, `last_run.log`, `sabotage.py`) | **automate** | กฎตายตัว (แก้บั๊กต้องตัดสินใจ) | 66.01M / 0.83M **(Codex เดา)** | pre-push hook รัน `--changed --quiet` + พิมพ์เฉพาะบรรทัด FAIL | หลุด QC ถ้าข้าม hook (มี `git_guard.py` กันอยู่) |
| 4 | Board & header text (`systems.py`, `docs/systems/`, `BRIDGE.md`) | **delete** | กฎตายตัว | 35.81M / 0.36M **(Codex เดา)** | ลบการเขียน `BRIDGE.md` ซ้ำกับ `handoff.py`; รัน `systems.py build` ใน hook | `check_systems` แดงถ้าเพิ่มไฟล์แล้วไม่ rebuild |
| 5 | PR labelling & updating from main (`gh pr`, `batch_land.py`, `rebase`) | **automate** | กฎตายตัว | 25.67M / 0.25M **(Codex เดา)** | `gh pr create` wrapper ติด `auto-merge` + GH Action auto-update main | merge ชนกันหากแก้ไฟล์เดียวกัน (ใช้ `batch-ready`) |
| 6 | Waiting for CI (`gh run watch`, `gh pr checks`, `sleep`) | **delete** | กฎตายตัว | 25.60M / 0.24M **(Codex เดา)** | ลบขั้นตอนรอ CI; ปล่อย `auto-merge.yml` ตรวจและ merge เอง | รู้ช้าเมื่อ CI แดง (แก้ด้วยแจ้งเตือนตอนพัง) |
| 7 | WIP commit & push ทุกรอบ step (`git add/commit/push`) | **simplify** | กฎตายตัว | 19.56M / 0.35M **(Codex เดา)** | ลดเหลือ commit/push เฉพาะจุดเปลี่ยนงานหรือ handoff | เสี่ยงงานหายถ้ารีสตาร์ทเครื่องระหว่าง step **(เดา)** |
| 8 | Rule file generation (`build_ai_rules.py`, อ่านกฎซ้ำ) | **automate** | กฎตายตัว | 19.06M / 0.33M **(Codex เดา)** | pre-commit hook รัน `build_ai_rules.py` เมื่อแก้ `docs/ai_rules/` | ไฟล์กฎไม่ตรงกันถ้าแก้ข้ามโฟลเดอร์ |
| 9 | Quota logging & dispatch (`ai_watch.py`, `codex/gemini_dispatch`) | **automate** | กฎตายตัว | 14.37M / 0.19M **(Codex เดา)** | `tools/ai_dispatch.py` เช็กโควตา+สลับ provider อัตโนมัติ | ส่งงานให้โมเดลผิด tier ถ้า config ไม่ชัด |
| 10 | Changelog stubs (`changelog.py new/build`) | **automate** | กฎตายตัว (เขียนหัวข้อสั้นๆ) | 7.83M / 0.07M **(Codex เดา)** | pre-push hook สร้าง stub จาก commit/branch เมื่อยังไม่มี | ข้อความ changelog หยาบเกินไปสำหรับหน้าเว็บ |
| 11 | PC startup ensure (`pc_assistant_ensure.py`) | **automate** | กฎตายตัว | 4.98M / 0.06M **(Codex เดา)** | ย้ายเข้า `SessionStart` hook ใน `.claude/settings.json` | ชะลอตอนเปิด session ~1–2 วิ **(เดา)** |
| 12 | Web bundle build (`build_web.py`, `help_drift.py`) | **automate** | กฎตายตัว | 3.69M / 0.04M **(Codex เดา)** | pre-commit hook รัน `build_web.py` เมื่อแก้ `parts/` | ลืมตรวจผล build ในเบราว์เซอร์จริง |
| 13 | Model checks (`ai_advisor.py`, `ai_panel.py`) | **keep** | ต้องตัดสินใจ | 3.68M / 0.05M **(Codex เดา)** | คงไว้ใช้เฉพาะงานออกแบบ/บั๊กซับซ้อน | ถ้าทำอัตโนมัติจะเปลืองโทเคนโดยไม่จำเป็น |
| 14 | Shared memory (`memory.py list/add`) | **keep** | ต้องตัดสินใจ | 2.18M / 0.11M **(Codex เดา)** | คงไว้; คัดเฉพาะข้อเท็จจริงถาวร | ขยะใน `MEMORY.md` ถ้าบันทึกทุกเรื่อง |
| 15 | Flaky reruns (`gh run rerun`, รัน QC ซ้ำ) | **automate** | กฎตายตัว | 1.44M / 0.01M **(Codex เดา)** | GH Action auto-rerun 1 ครั้งเมื่อ network/runner error | ซ่อนบั๊ก flaky จริงถ้า rerun เกิน 1 ครั้ง |

## สรุปสิ่งที่ตัด/ทำทันทีได้ก่อน (Quick Wins)
1. **ลบ**: เลิกให้ AI รอ CI (`waiting_ci` = 25.6M/wk) และเลิกอัปเดต `BRIDGE.md` ซ้ำกับ `handoff.py`
2. **ทำให้ง่าย**: รวมคำสั่ง `handoff.py` + ลดความถี่ WIP push (`handoff_stubs` + `git_commit_push` = ~109M/wk)
3. **อัตโนมัติ**: ย้าย `board`, `pc_assistant_ensure.py`, `run_qc --changed --quiet`, `build_ai_rules.py`, `build_web.py` เข้า hook ทั้งหมด
