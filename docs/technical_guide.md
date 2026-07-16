# คู่มือเทคนิค

## 1. การติดตั้ง

<span style="color:red"><strong>คำเตือนสำคัญมาก</strong></span>

<span style="color:red">1. ถ้ามีการอัปโค้ดโมดูลนี้แล้วไม่รัน `-u autoinfo_asset_sale_fix` ให้ครบ ระบบอาจเปิดหน้าจอไม่ขึ้น หรือเจอ error แนว `action.views is not iterable` และ `UndefinedColumn` ได้</span>

<span style="color:red">2. ถ้า `web.base.url` ผิด ปุ่มเปิดเอกสารแบบ new tab อาจพาไป URL ผิด หรือเปิดหน้าไม่ได้</span>

<span style="color:red">3. ถ้า environment จริงมีข้อบังคับจากบัญชีหรือโมดูลอื่น การ `Cancel Disposal` อาจยกเลิก journal ที่ post แล้วไม่ได้อัตโนมัติ ต้องตรวจในฐานทดสอบก่อนเสมอ</span>

### 1.1 ก่อนติดตั้ง

1. เตรียม Odoo 15 ให้พร้อม
2. ตรวจว่า dependency ติดตั้งครบ
3. สำรองฐานข้อมูลก่อนทุกครั้ง
4. วางโฟลเดอร์ `autoinfo_asset_sale_fix` ใน path นี้ `/var/odoo/custom15_autoinfo`

### 1.2 ขั้นตอนติดตั้ง

1. รีสตาร์ท Odoo service
2. เข้าเมนู Apps
3. กด `Update Apps List`
4. ค้นหา `AUTO-INFO : Asset Sale/Disposal Fix`
5. กด Install
6. เปิดหน้า Asset 1 รายการเพื่อลองว่าฟอร์มเปิดได้
7. เปิด Vendor Bill 1 รายการเพื่อลองว่าหน้า `Other Info` เปิดได้

### 1.3 ติดตั้งผ่าน CLI

1. ใช้คำสั่งตัวอย่างนี้

```bash
./odoo-bin -d <db_name> -i autoinfo_asset_sale_fix --stop-after-init
```

2. ตรวจ log ว่าไม่มี traceback
3. รีสตาร์ท service หลังติดตั้งเสร็จ

## 2. การอัปเดต

### 2.1 ขั้นตอนอัปเดตมาตรฐาน

1. สำรองฐานข้อมูล
2. วางโค้ดเวอร์ชันใหม่ทับของเดิม
3. รีสตาร์ท Odoo service
4. รันอัปเดตโมดูล

```bash
./odoo-bin -d <db_name> -u autoinfo_asset_sale_fix --stop-after-init
```

5. รีสตาร์ท Odoo service อีกรอบ
6. เปิดหน้า Asset และ Vendor Bill ทดสอบทันที

### 2.2 จุดที่ต้องเช็กหลังอัปเดต

1. ปุ่ม `Dispose Asset` ยังขึ้น
2. ปุ่ม `Cancel Disposal` ยังขึ้นเฉพาะคนที่มีสิทธิ์
3. ปุ่ม `Open Additional Bills` เปิด tab ใหม่ได้
4. ปุ่ม `Open Supporting Documents` เปิด tab ใหม่ได้
5. หน้า Bill เปิด `Open Linked Assets` ได้
6. ผู้ใช้บัญชีเข้าได้แบบดูอย่างเดียว
7. System Admin เข้าและแก้ไขได้

## 3. การถอนติดตั้ง

1. สำรองฐานข้อมูลก่อน
2. เข้า Apps
3. ค้นหา `autoinfo_asset_sale_fix`
4. กด Uninstall
5. รอให้ระบบลบ view, group, access, field relation ของโมดูลนี้
6. รีสตาร์ท Odoo service
7. เปิดหน้า Asset และ Bill เพื่อตรวจว่าไม่มี view ค้าง

## 4. หมายเหตุทางเทคนิค

1. โมดูลนี้เป็นโมดูลขยายของระบบ Asset เดิม
2. โมดูลนี้ไม่แก้ Odoo Core
3. โมดูลนี้ซ่อนปุ่มเดิม `Sell or Dispose`
4. โมดูลนี้เพิ่มฟิลด์เชื่อมโยงเอกสารที่ Asset และ Move
5. โมดูลนี้ใช้ `ir.actions.act_url` เพื่อเปิดเอกสารแบบ new tab
6. โมดูลนี้ใช้ readonly view เพื่อให้ผู้ใช้บัญชีดูได้แต่แก้ไม่ได้
7. โมดูลนี้มี migration รองรับชื่อเก่า `sale_*` ไป `disposal_*`
8. โมดูลนี้ไม่มี controller
9. โมดูลนี้ไม่มี demo data

## 5. ภาพรวมโครงสร้าง

1. `__manifest__.py` เก็บข้อมูลโมดูลและรายการไฟล์โหลด
2. `models/account_asset.py` เก็บ logic disposal, open link, safe depreciation
3. `models/account_move.py` เก็บ logic linked assets ฝั่งเอกสาร
4. `wizard/asset_disposal_wizard.py` เก็บ popup ยืนยัน disposal
5. `wizard/asset_depreciation_confirmation_wizard.py` เก็บ summary ตอนรันค่าเสื่อม
6. `views/account_asset_disposal_views.xml` เก็บปุ่มและฟิลด์ฝั่ง Asset
7. `views/account_move_views.xml` เก็บ readonly views และ linked assets ฝั่ง Bill
8. `security/` เก็บ access และกลุ่มสิทธิ์ reversal
9. `report/` เก็บ logic รายงานที่เกี่ยวข้อง
10. `migrations/` เก็บ logic ช่วยอัปเกรดจากฐานเดิม
11. `docs/` เก็บเอกสารประกอบ

## 6. Dependency Notes

1. `account` ใช้สำหรับ account.move และบัญชี
2. `om_account_asset` ใช้เป็นฐานของหน้าสินทรัพย์
3. `dtr_fixed_assets` ใช้ร่วมกับ flow และรายงานสินทรัพย์
4. `dtr_fixed_assets_report` ใช้ร่วมกับ report ที่โมดูลนี้กรองข้อมูล

## 7. สิทธิ์การใช้งาน

1. `account.group_account_user`
   ใช้เปิดดู linked documents และ linked assets ได้
2. `base.group_system`
   ใช้เปิดและแก้ไขปลายทางได้เต็ม
3. `autoinfo_asset_sale_fix.group_asset_disposal_reversal`
   ใช้กด `Cancel Disposal`

## 8. จุดเสี่ยงที่ต้องรู้

1. ถ้าลืม `-u` โมดูลหลังเปลี่ยนโค้ด view/action มีโอกาสหน้าเว็บพัง
2. ถ้า dependency ไม่ครบ โมดูลจะติดตั้งไม่ได้
3. ถ้า rights ไม่ถูก ผู้ใช้จะมองไม่เห็นปุ่มหรือเปิดปลายทางไม่ได้
4. ถ้า `web.base.url` ไม่ตรง domain จริง ปุ่มเปิดเอกสาร new tab จะผิด
5. ถ้า journal disposal ถูกกฎจากโมดูลอื่นล็อกไว้ การยกเลิก disposal อาจหยุดที่ขั้น reset/unlink

## 9. Best Practice สำหรับอัปเดต

1. ใช้ฐานทดสอบก่อน production
2. รัน install หรือ update ผ่าน CLI ทุกครั้งที่เปลี่ยนโค้ด
3. ทดสอบด้วยผู้ใช้บัญชี 1 คน และ admin 1 คน
4. ทดสอบ Asset เดี่ยว และ Bill ที่มีหลาย Asset
5. ตรวจ log หลัง update ทุกครั้ง

## 10. Credits

Development Team: The Auto-Info Co., Ltd. : Dev Team / Mr. Nattanon Vinyangkoon – Project conception, implementation, and thorough review of all deliverables.

AI Coding Assistant: TRAE SOLO / MICROSOFT 365 COPILOT - Utilized to support code generation and productivity improvements under human oversight.
