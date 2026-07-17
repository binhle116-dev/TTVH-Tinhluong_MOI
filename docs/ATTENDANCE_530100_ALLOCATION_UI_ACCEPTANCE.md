# Nghiem thu UI preview phan bo luong A1/A2 cho cham cong 530100

## Thoi diem

- Ngay nghiem thu ky thuat: 2026-07-17

## Pham vi

- Chi preview cho buu cuc `530100`
- Khong ghi luong chinh
- Khong cap nhat payroll
- Khong sua cong thuc luong chinh thuc
- Khong sua don gia
- Khong sua schema

## Checklist nghiem thu

### 1. Khoi dong webapp

- [x] Chay `.\scripts\check_webapp_lan_runtime.ps1`
- [x] `ListenStatus = RUNNING`
- [x] `LocalHttpStatus = 200`

Ket qua:

- `ListenStatus = RUNNING`
- `LocalHttpStatus = 200`
- `LocalURL = http://127.0.0.1:8501/`

### 2. Mo module

- [x] Mo `http://127.0.0.1:8501/`
- [x] Khong loi 404
- [x] Khong thay crash `localStorage SecurityError` tren man hinh dang nhap
- [x] Chuoi UI login/doc snapshot hien thi UTF-8 dung, khong thay mojibake o man hinh dang nhap
- [ ] Dang nhap thanh cong trong browser nghiem thu cua Codex
- [ ] Man hinh browser nghiem thu khong con console error Tailwind CDN

Ghi chu:

- Codex mo duoc webapp that trong in-app browser.
- Browser dang dung dung man hinh dang nhap va khong gap 404 / crash JS.
- Buoc dang nhap nguoi dung that chua hoan tat trong Codex do khong co credential runtime de dang nhap thay nguoi van hanh.
- Trong luc reload browser, Codex phat hien them mot nhom console error Tailwind CDN lien quan `@apply` va opacity utility tren layout chung. Day la technical debt UI san co, khong nam trong logic allocation A1/A2.

### 3. Chon thang

- [ ] Chon thang `2026-06` tren UI da dang nhap
- [ ] Du lieu cham cong hien thi day du
- [ ] Trang thai thang hien thi ro rang

Ghi chu:

- Da xac nhan bang script/service: `Month = 2026-06`, `MonthStatus = UNLOCKED`.
- Buoc click tren UI sau dang nhap can nguoi van hanh xac nhan them.

### 4. Xem preview luong A1

- [x] Script check A1 chay thanh cong
- [x] `AllocationStatus = PREVIEW_ONLY`
- [x] Co `AllocationTotal`
- [x] Co `AllocatedPreviewTotal`
- [x] Co `RoundingDifference`
- [x] Co `AllocationEmployees`
- [x] UI da co canh bao preview chua ghi luong chinh
- [x] Bang UI da co cot trong so / ty le / tien preview / ghi chu phan bo
- [ ] Walkthrough A1 day du tren UI da dang nhap

Ket qua script A1:

- `AllocationMethod = A1_COEFFICIENT_WEIGHTED`
- `AllocationStatus = PREVIEW_ONLY`
- `AllocationTotal = 33680705`
- `AllocatedPreviewTotal = 33680705`
- `RoundingDifference = 0`
- `AllocationEmployees = 5`

### 5. Xem preview luong A2

- [x] Script check A2 chay thanh cong
- [x] Tong phan bo sau lam tron van khop tong payroll unallocated
- [x] Export theo `allocation_method=A2_SHIFT_COUNT` duoc ho tro
- [ ] Walkthrough A2 day du tren UI da dang nhap

Ket qua script A2:

- `AllocationMethod = A2_SHIFT_COUNT`
- `AllocationStatus = PREVIEW_ONLY`
- `AllocationTotal = 33680705`
- `AllocatedPreviewTotal = 33680705`
- `RoundingDifference = 0`
- `AllocationEmployees = 5`

### 6. Export Excel A1

- [x] Script/export A1 tao file preview thanh cong
- [x] Co cac sheet:
  - `Preview_Luong_530100`
  - `ChamCong_Summary`
  - `CanhBao`
  - `GhiChu_CongThuc`
  - `DoiSoat`
  - `PayrollOnly`
  - `Unallocated`
  - `KeyDiagnostics`
  - `PossibleMatches`
  - `Allocation_Detail`
- [x] Tong A1 khop tong payroll unallocated sau lam tron
- [ ] Click export A1 tren UI da dang nhap

### 7. Export Excel A2

- [x] Script/export A2 tao file preview thanh cong
- [x] Tong A2 khop tong payroll unallocated sau lam tron
- [x] Workbook phan anh dung `allocation_method = A2_SHIFT_COUNT`
- [ ] Click export A2 tren UI da dang nhap

### 8. Canh bao nghiep vu

- [x] UI static co dong noi bat:
  - `Day la preview phan bo, chua ghi vao luong chinh.`
- [x] UI co hien `allocation_method`
- [x] UI co hien `allocation_status`
- [x] UI co hien `allocation_rounding_difference`
- [x] Service van tra canh bao:
  - `Du lieu cham cong chua chot, chi xem thu.`
  - `Du lieu doi soat chua san sang, ket qua phan bo chi de tham khao.`

### 9. Ket luan nghiem thu

Trang thai hien tai:

- Dat nghiem thu ky thuat cho preview allocation A1/A2:
  - service
  - API query `allocation_method`
  - export Excel
  - script check
  - UI static/copy/cot hien thi
- Chua ghi nhan xong buoc dang nhap va click day du trong browser nghiem thu cua Codex do thieu credential runtime.
- Chua the ket luan UI browser "sach loi hoan toan" vi con residual Tailwind CDN `CssSyntaxError` tren layout chung, khong truc tiep nam trong logic preview allocation.

Dieu kien de chuyen sang chot cong thuc chinh thuc:

1. Dang nhap UI bang tai khoan van hanh co quyen `530100`
2. Xac nhan walkthrough A1/A2 tren UI that
3. Xac nhan doi soat nghiep vu da san sang
4. Nghiep vu chon cong thuc chinh thuc bang quyet dinh rieng

Loi con lai / blocker:

- Blocker duy nhat trong turn nay: Codex khong co credential runtime de hoan tat buoc login UI that.
- Residual frontend debt ngoai pham vi allocation: mot so class Tailwind CDN trong `index.html` con gay console error runtime va can duoc chuan hoa neu muon bien ban UI "khong loi console".
