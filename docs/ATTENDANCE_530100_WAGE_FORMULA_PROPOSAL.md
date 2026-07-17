# De xuat cong thuc preview luong tu cham cong 530100

## Nguyen tac chung

- day la tai lieu de xuat, chua phai cong thuc chinh thuc
- chua ghi vao luong chinh
- khong sua don gia
- khong sua schema
- can nghiep vu duyet truoc khi trien khai tinh tien that

## Dieu kien truoc khi chon cong thuc

- phai doi soat xong:
  - `attendance_only_employees`
  - `payroll_only_employees`
  - `unallocated_rows`
- neu con `payroll_only_count > 0` hoac `unallocated_count > 0` thi chua chot cong thuc
- uu tien giu trang thai:
  - `preview_formula_status = PENDING_APPROVAL`

## Phuong an A - Phan bo tuong doi trong noi bo quy luong hien co

### Mo ta

- giu nguyen tong quy luong hien co cua nhom 530100
- dung tong he so / so ca tu cham cong de phan bo lai tuong doi giua cac lao dong
- khong lam tang tong luong thang

### Uu diem

- an toan ve tong quy luong
- khong can thay doi don gia
- phu hop giai doan chuyen tiep

### Nhuoc diem

- nguoi nay tang thi nguoi khac giam
- chi la co che phan bo noi bo

## Phuong an B - Nhan he so len don gia / ca / ngay cong

### Mo ta

- ap he so cham cong nhu he so nhan truc tiep len don gia hoac mot muc tien chuan theo ca
- co the lam thay doi tong tien preview

### Uu diem

- de giai thich theo logic he so
- phan anh ro hon trach nhiem ca truong / KTV

### Nhuoc diem

- can duyet ro cong thuc
- can kiem soat tong quy luong
- de phat sinh chenh lech lon neu doi soat chua xong

## Phuong an C - Chi preview chi so, chua tinh tien

### Mo ta

- giu nhu hien tai
- chi hien thi so ca, he so, canh bao doi soat va luong hien co
- `wage_preview_amount = null`

### Uu diem

- an toan nhat
- khong tao cam giac da co cong thuc chinh thuc
- phu hop giai doan nghiem thu du lieu

### Nhuoc diem

- chua co so tien preview
- can them vong nghiep vu de quyet cong thuc

## Khuyen nghi hien tai

- tiep tuc giu **Phuong an C**
- chi chuyen sang A hoac B sau khi:
  - thang da `LOCKED`
  - xu ly xong payroll-only
  - xu ly xong unallocated
  - nghiep vu duyet cong thuc chinh thuc

## P5A.13c gate

- Khong xem xet chon cong thuc A/B khi `reconciliation_ready = false`.
- Payroll-only va unallocated phai duoc phan loai thu cong bang rule file truoc.
- Cac dong duoc danh dau `exclude_from_formula_preview = true` chi loai tru o preview, khong ghi vao payroll chinh.

## P5A.13d note

- Truoc khi nghiep vu duyet cong thuc A/B, can hoan tat workflow export/import/validate reconciliation rule.
- File `.sample.json` dung de commit; file runtime `.json` uu tien khong commit neu chua duoc redact.

## P5A.13e gate

- Truoc khi nghiep vu duyet cong thuc A/B, can doc them:
  - `summary.payroll_source_status`
  - `summary.possible_match_count`
  - `summary.manual_matches_applied_count`
  - `key_diagnostics`
  - `possible_matches`
- Neu `payroll_source_status = UNALLOCATED_ONLY`, khong duoc ket luan cham cong sai chi dua tren `matched = 0`.
- Neu con `possible_matches`, can xac nhan nghiep vu va chi tao manual employee match rule khi da ro cung mot nguoi.
- Muc nay van giu nguyen: chua chon cong thuc A/B, chua ghi luong chinh, khong sua don gia/schema.

## P5A.13f gate

- Neu `check_payroll_source_530100.ps1` bao `NO_ACTIVE_AMOUNT`, chua duoc ban den cong thuc A/B.
- Truoc khi nghiep vu xem xet cong thuc, can xac dinh ro:
  - pricing metadata co rong khong
  - nhanh SQL co san luong nhung wage = 0 hay khong
  - month filter hien tai co dang dung nam mong doi hay khong
- Muc nay chi chan doan nguon payroll, khong sua cong thuc luong.

## P5A.13g gate

- Truoc khi nghiep vu xem xet cong thuc A/B, can chay them:
  - `.\scripts\check_pricing_khaithac.ps1 -OfficeCode 530100`
- Chi khi pricing diagnostics bao:
  - `PricingSourceStatus = OK`
  - `NonZeroUnitPriceCount > 0`
  - va payroll source khong con `NO_ACTIVE_AMOUNT`
  thi moi du dieu kien noi den cong thuc A/B.
- Neu payroll source da chuyen sang `ONLY_UNALLOCATED`, ket luan hien tai la:
  - pricing metadata da phuc hoi
  - bai toan con lai nam o phan bo xuong tung lao dong
  - tai lieu nay van giu nguyen: chua chon cong thuc A/B, chua ghi luong chinh, khong sua don gia/schema

## P5A.13h preview allocation note

- De nghiep vu xem thu truoc khi chon cong thuc chinh thuc, preview 530100 da co 2 cach phan bo read-only:
  - `A1_COEFFICIENT_WEIGHTED`
  - `A2_SHIFT_COUNT`
- Ket qua nay chi de tham khao, khong phai bang luong chinh thuc va khong ghi vao payroll.

## P5A.13i UI acceptance note

- Da co script check allocation preview rieng cho A1/A2.
- UI da hien ro:
  - allocation method
  - allocation status
  - allocation rounding difference
  - canh bao preview chua ghi vao luong chinh
- Muc nay van giu nguyen:
  - chua chon cong thuc chinh thuc
  - chua ghi luong chinh
  - khong sua don gia/schema

## P5A.13j comparison note

- Da co them lop so sanh doc-rieng giua:
  - `A1_COEFFICIENT_WEIGHTED`
  - `A2_SHIFT_COUNT`
- API:
  - `GET /api/attendance/530100/allocation-comparison?month=YYYY-MM`
  - `GET /api/attendance/530100/allocation-comparison/export?month=YYYY-MM`
- Recommendation chi co 2 muc:
  - `NOT_READY`: thang chua `LOCKED` hoac doi soat chua san sang
  - `READY_FOR_REVIEW`: co the trinh nghiep vu xem A1 la phuong an uu tien
- Muc nay van giu nguyen:
  - chua ghi luong chinh
  - chua chon cong thuc payroll chinh thuc
  - khong sua don gia/schema
