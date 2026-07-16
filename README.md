# autoinfo_asset_sale_fix

โมดูลนี้ใช้สำหรับแก้และเสริมงานขาย/จำหน่ายสินทรัพย์ใน Odoo 15 โดยไม่แก้ Odoo Core

ชื่อที่แสดงใน Apps: `AUTO-INFO : Asset Sale/Disposal Fix`

## จุดประสงค์ของโมดูล

- เปลี่ยนการทำงานให้เน้น `Dispose Asset` ชัดเจน
- ซ่อนปุ่มเดิม `Sell or Dispose` ที่ซ้ำซ้อน
- เพิ่มการอ้างอิงเอกสารจาก Asset ไปยัง Bill/Document ได้หลายใบ
- เปิดเอกสารที่ลิงก์ไว้ใน browser tab ใหม่
- คุมสิทธิ์แบบ:
  - ผู้ใช้บัญชีเปิดดูได้
  - แก้ไขได้เฉพาะ System Admin
- ลดความเสี่ยงหน้าเว็บ error จาก action ที่ไม่ส่ง `views`

## ฟีเจอร์หลักที่มีจริง

- ปุ่ม `Dispose Asset` บนฟอร์มสินทรัพย์
- ปุ่ม `Cancel Disposal` (ต้องมีสิทธิ์กลุ่ม reversal)
- แท็บ `Disposal Info` แสดงข้อมูลหลังจำหน่าย
- ช่อง `Additional Bills` และ `Supporting Documents`
- ปุ่ม `Open Additional Bills` และ `Open Supporting Documents`
- หน้า Bill มี `Linked Assets` และปุ่ม `Open Linked Assets`
- การเปิดลิงก์แบบอ่านอย่างเดียวสำหรับผู้ใช้บัญชี
- การคำนวณค่าเสื่อมแบบ safe summary (ไม่ล้มทั้งชุดเมื่อบางรายการผิด)

## ขอบเขต

- ประเภทโมดูล: EXTENDED (ขยายโมดูลเดิม)
- Scope: Case 1 (แก้เฉพาะโมดูลเดียว)
- Odoo ที่รองรับ: 15.0

## Dependency

1. `account`
2. `om_account_asset`
3. `dtr_fixed_assets`
4. `dtr_fixed_assets_report`

## ติดตั้งแบบสั้น

1. วางโฟลเดอร์ `autoinfo_asset_sale_fix` ใน path นี้ `/var/odoo/custom15_autoinfo`
2. รีสตาร์ท Odoo service
3. เข้า Apps แล้วกด Update Apps List
4. ติดตั้งโมดูล `autoinfo_asset_sale_fix`
5. ทดสอบหน้า Asset และหน้า Vendor Bill ตามคู่มือ `docs/user_guide.md`

## เอกสารประกอบ

- `docs/user_guide.md` คู่มือใช้งานรายบทบาท
- `docs/technical_guide.md` คู่มือติดตั้ง/อัปเดต/ถอนติดตั้ง
- `docs/troubleshooting.md` แนวทางแก้ปัญหาที่พบบ่อย

## Ownership

- Dataroot Asia Co., Ltd.
- The Auto-Info Co., Ltd.

## Credits

Development Team: The Auto-Info Co., Ltd. : Dev Team / Mr. Nattanon Vinyangkoon – Project conception, implementation, and thorough review of all deliverables.

AI Coding Assistant: TRAE SOLO / MICROSOFT 365 COPILOT - Utilized to support code generation and productivity improvements under human oversight.

## Changelog Summary

- 2026-07-16
- ทบทวนโค้ดรอบสุดท้ายและยืนยัน flow หลัก
- อัปเดตเอกสารทุกไฟล์ให้ตรงกับโค้ดล่าสุด
- เพิ่มคำเตือนสำคัญแบบสีแดงในช่วงติดตั้ง
- อธิบายสิทธิ์ readonly/admin ให้ชัดเจน
