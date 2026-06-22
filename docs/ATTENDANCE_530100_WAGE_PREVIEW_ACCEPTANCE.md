# Nghiem thu preview luong tu cham cong 530100

## 1. Pham vi nghiem thu

- chi ap dung cho `office_code = 530100`
- chi la preview
- khong ghi luong chinh
- khong sua don gia
- khong sua schema
- khong thay cong thuc luong hien huu

## 2. Nguon du lieu

- cham cong: `data/app_data/attendance_530100/attendance_530100.json`
- luong hien co: doc qua `build_payroll_v2(...)`
- khoa ghep: `employee_key`
- trang thai thang: `DRAFT`, `LOCKED`, `UNLOCKED`

## 3. Checklist du lieu

- so lao dong trong cham cong
- so lao dong trong luong
- so lao dong khop hai nguon
- so lao dong chi co trong cham cong
- so lao dong chi co trong luong
- so dong luong `UNALLOCATED`
- so dong cham cong co warning/error
- trang thai thang da `LOCKED` chua

## 4. Checklist UI

- mo duoc man hinh `Cham cong 530100`
- bam `Xem preview luong`
- bang preview hien thi
- co canh bao neu thang chua `LOCKED`
- co block doi soat:
  - `Matched`
  - `Attendance-only`
  - `Payroll-only`
  - `Unallocated`
  - `Warning count`
  - `Formula status`
- neu `payroll_only_count > 0` hoac `unallocated_count > 0`, UI hien:
  - `Cần đối soát dữ liệu trước khi chọn công thức tính tiền.`
- bam `Xuat Excel preview`
- file Excel co du sheet:
  - `Preview_Luong_530100`
  - `ChamCong_Summary`
  - `CanhBao`
  - `DoiSoat`
  - `PayrollOnly`
  - `Unallocated`
  - `GhiChu_CongThuc`

## 5. Checklist doi soat

- `attendance_only_employees` co du cot:
  - `employee_key`
  - `employee_code`
  - `employee_name`
  - `shift_count`
  - `coefficient_sum`
  - `note`
- `payroll_only_employees` co du cot:
  - `employee_key`
  - `employee_code`
  - `employee_name`
  - `wage_current_amount`
  - `payroll_processes`
  - `classification`
  - `note`
- `unallocated_rows` co du cot:
  - `process_code`
  - `process_name`
  - `amount`
  - `note`
- script doi soat chay duoc:

```powershell
.\scripts\check_attendance_530100_wage_reconciliation.ps1 -Month 2026-06
```

## 6. Ket luan nghiem thu

- dat / chua dat
- cac loi con lai
- dieu kien de chuyen sang moc tinh luong chinh thuc:
  - chot duoc cong thuc preview
  - xu ly het attendance-only / payroll-only / unallocated
  - xac nhan thang da `LOCKED`
