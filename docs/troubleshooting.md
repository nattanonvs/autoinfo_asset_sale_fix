# การแก้ปัญหา

## 1. ปัญหาที่พบบ่อย

### 1.1 ติดตั้งโมดูลไม่ได้

ให้เช็กตามนี้

1. เช็กว่า dependency ติดตั้งครบ
2. เช็กว่า path โมดูลอยู่ที่ `/var/odoo/custom15_autoinfo` ถูกต้อง
3. เช็กว่า XML โหลดได้
4. เช็ก log ของ Odoo
5. เช็กว่าชื่อโฟลเดอร์คือ `autoinfo_asset_sale_fix`

### 1.2 กดปุ่มแล้วหน้าเว็บขึ้น `action.views is not iterable`

สาเหตุที่พบบ่อย

1. อัปโค้ดแล้ว แต่ยังไม่รัน update โมดูล
2. service ยังใช้ cache เก่า

วิธีแก้

1. สำรองฐานข้อมูล
2. รันคำสั่งนี้

```bash
./odoo-bin -d <db_name> -u autoinfo_asset_sale_fix --stop-after-init
```

3. รีสตาร์ท Odoo service
4. ล้าง cache browser
5. ทดสอบกดปุ่มใหม่

### 1.3 เปิดระบบแล้วเจอ field หาย หรือ `UndefinedColumn`

สาเหตุที่พบบ่อย

1. database schema ยังไม่อัปเดต
2. มีการวางโค้ดใหม่ทับของเดิม แต่ไม่ได้ `-u` โมดูล

วิธีแก้

1. สำรองฐานข้อมูล
2. รัน update โมดูล
3. รีสตาร์ท service
4. เปิด log เช็กอีกครั้ง

### 1.4 มองไม่เห็นปุ่ม `Dispose Asset`

ให้เช็กตามนี้

1. เปิดฟอร์มสินทรัพย์
2. เช็กว่าสถานะเป็น `open`
3. เช็กว่ายังไม่ถูก dispose
4. เช็กว่าหน้า view โหลดโมดูลนี้แล้ว

### 1.5 กด `Cancel Disposal` ไม่ได้

ให้เช็กตามนี้

1. ผู้ใช้ต้องมีสิทธิ์กลุ่ม `Asset Disposal Reversal`
2. สินทรัพย์ต้องถูกจำหน่ายแล้ว
3. ต้องมี `Disposal Journal Entry`
4. journal entry ต้องกลับเป็น draft ได้ตามกติกาของระบบจริง

### 1.6 เปิด Additional Bills หรือ Supporting Documents ไม่ได้

ให้เช็กตามนี้

1. ผู้ใช้ต้องอยู่ใน `account.group_account_user` หรือ `base.group_system`
2. เอกสารต้องถูกลิงก์ไว้จริง
3. `web.base.url` ต้องถูกต้อง
4. browser ต้องเปิด tab ใหม่ได้

### 1.7 เปิดแล้วเข้าได้แต่แก้ไขไม่ได้

อันนี้เป็นพฤติกรรมที่ตั้งใจ

1. ผู้ใช้บัญชีทั่วไปจะเข้าแบบดูอย่างเดียว
2. คนที่แก้ไขได้เต็มคือ `System Admin`

### 1.8 บันทึก `Additional Bills` ไม่ได้

ให้เช็กตามนี้

1. อย่าเลือกใบเดียวกับ `Invoice` หลัก
2. บันทึกใหม่อีกครั้ง
3. ดูว่ามีข้อความเตือนเรื่องเลือกซ้ำหรือไม่

### 1.9 หน้า Bill ไม่เห็น `Linked Assets`

ให้เช็กตามนี้

1. เอกสารนั้นต้องถูกลิงก์กับ Asset จริง
2. ลองเปิด Asset แล้วบันทึกใหม่อีกครั้ง
3. เช็กว่าลิงก์อยู่ใน `Invoice`, `Additional Bills`, หรือ `Supporting Documents`

### 1.10 รันค่าเสื่อมแล้วมีข้อความเตือน

ให้ทำตามนี้

1. อ่านข้อความสรุป
2. ดูว่าสินทรัพย์ตัวไหนผิดพลาด
3. เปิดสินทรัพย์ตัวนั้นไปแก้ข้อมูล
4. รันใหม่อีกครั้ง

## 2. วิธีฟื้นตัวแบบง่าย

1. สำรองฐานข้อมูลก่อนทุกครั้ง
2. รีสตาร์ท Odoo service
3. รัน `-u autoinfo_asset_sale_fix`
4. ลองเปิดฟอร์ม Asset ใหม่
5. ลองเปิด Vendor Bill ใหม่
6. ถ้ายังไม่ได้ ให้ดู log ต่อทันที

## 3. คำสั่งที่ใช้บ่อย

### 3.1 อัปเดตโมดูล

```bash
./odoo-bin -d <db_name> -u autoinfo_asset_sale_fix --stop-after-init
```

### 3.2 ติดตั้งโมดูล

```bash
./odoo-bin -d <db_name> -i autoinfo_asset_sale_fix --stop-after-init
```

### 3.3 ดู log แบบตามสด

```bash
tail -f /var/log/odoo/odoo-server.log
```

### 3.4 หา traceback เร็ว ๆ

```bash
grep -n "Traceback\|ERROR\|action.views is not iterable\|UndefinedColumn" /var/log/odoo/odoo-server.log
```

## 4. Known Issues

1. warning จากโมดูลอื่นในระบบอาจยังขึ้นใน log
2. warning แบบ deprecation ไม่ใช่ blocker ของโมดูลนี้
3. บาง environment อาจไม่ยอมให้ journal ที่ post แล้วถูกยกเลิกอัตโนมัติ

## 5. Recovery Guidance

1. ถ้าหน้าจอพังหลังวางโค้ดใหม่ ให้ update โมดูลก่อนทำอย่างอื่น
2. ถ้า production มีปัญหา ให้คืน backup แล้วทดสอบใน staging ก่อน
3. ถ้าปุ่มเปิดเอกสารไป URL ผิด ให้เช็ก `web.base.url`
4. ถ้าปัญหาเกิดเฉพาะ user บางคน ให้เช็ก group สิทธิ์ก่อน

## Credits

Development Team: The Auto-Info Co., Ltd. : Dev Team / Mr. Nattanon Vinyangkoon – Project conception, implementation, and thorough review of all deliverables.

AI Coding Assistant: TRAE SOLO / MICROSOFT 365 COPILOT - Utilized to support code generation and productivity improvements under human oversight.
