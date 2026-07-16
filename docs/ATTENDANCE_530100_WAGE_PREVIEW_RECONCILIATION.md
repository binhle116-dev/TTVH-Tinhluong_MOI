# Doi soat du lieu preview luong 530100

## Muc tieu

- doi chieu du lieu cham cong 530100 voi payroll hien co cua 530100
- nhin ro lao dong khop, lao dong lech va dong luong chua phan bo
- chua chon cong thuc tinh tien chinh thuc
- khong ghi vao payroll chinh
- khong sua cong thuc luong, don gia hay schema

## Nhom doi soat

### Matched

- co ca trong cham cong va payroll
- la nhom on dinh nhat de doi chieu tiep

### Attendance-only

- co trong cham cong nhung chua thay trong payroll hien co
- can kiem tra thieu dong luong, thieu mapping lao dong hoac thang payroll khong co nguoi do

### Payroll-only

- co trong payroll hien co nhung khong thay trong cham cong
- service hien phan loai tham khao:
  - `NO_ATTENDANCE_BUT_HAS_WAGE`
  - `POSSIBLE_OFFICE_SUPPORT`
  - `POSSIBLE_NON_SHIFT_WORK`
  - `MISSING_ATTENDANCE_ENTRY`
  - `UNKNOWN`

Day la phan loai chuan doan de nghiep vu soat tiep, chua phai ket luan tinh luong.

### Unallocated

- dong luong tong hop chua phan bo ca nhan
- can xu ly truoc khi chon cong thuc tinh tien preview/chinh thuc

## Truong du lieu chinh trong API preview

- `summary.matched_employee_count`
- `summary.attendance_only_count`
- `summary.payroll_only_count`
- `summary.unallocated_count`
- `attendance_only_employees`
- `payroll_only_employees`
- `unallocated_rows`

## Script doi soat

```powershell
.\scripts\check_attendance_530100_wage_reconciliation.ps1 -Month 2026-06
```

Export CSV:

```powershell
.\scripts\check_attendance_530100_wage_reconciliation.ps1 -Month 2026-06 -ExportCsv
```

Khi `-ExportCsv`, script tao thu muc:

- `exports/attendance_530100_reconciliation/YYYYMMDD_HHMMSS/`

Va cac file:

- `matched_employees.csv`
- `attendance_only_employees.csv`
- `payroll_only_employees.csv`
- `unallocated_rows.csv`
- `warnings.csv`

## Khuyen nghi nghiep vu hien tai

- tiep tuc giu `preview_formula_status = PENDING_APPROVAL`
- uu tien doi soat xong payroll-only va unallocated
- chi xem xet cong thuc tinh tien khi:
  - thang cham cong da `LOCKED`
  - payroll-only da giai trinh duoc
  - unallocated da xu ly hoac duoc nghiep vu chap thuan ro

## Luu y an toan

- tai lieu nay khong dua ra cong thuc tinh luong moi
- khong thay doi payroll chinh
- khong thay doi schema
- khong xuat secret hay duong dan nhay cam

## P5A.13c update

- Co them rule file doi soat: `config/attendance_530100_reconciliation_rules.json`.
- Service preview doc rule file neu ton tai, neu khong co thi van chay voi default rong.
- Payroll-only va unallocated nay co them:
  - `manual_classification`
  - `manual_note`
  - `exclude_from_formula_preview`
  - `classification_source` (`AUTO` / `MANUAL`)
- Summary bo sung:
  - `payroll_only_excluded_count`
  - `payroll_only_needs_review_count`
  - `unallocated_excluded_count`
  - `unallocated_needs_review_count`
  - `reconciliation_ready`
- Chua duoc phep chon cong thuc A/B khi `reconciliation_ready = false`.

## P5A.13d workflow

1. Export template doi soat
2. Nghiep vu dien classification
3. Import rule bang DryRun
4. Import that
5. Validate rule
6. Check reconciliation
7. Chi khi `ReconciliationReady = true` moi chon cong thuc A/B

Rule file commit-safe: `config/attendance_530100_reconciliation_rules.sample.json`
Rule file runtime: `config/attendance_530100_reconciliation_rules.json`
