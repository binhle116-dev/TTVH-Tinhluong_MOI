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
- da co rule thu cong cho attendance-only:
  - `MISSING_PAYROLL_ENTRY`
  - `VALID_ATTENDANCE_ONLY_FOR_ALLOCATION`
  - `EXCLUDE_FROM_ATTENDANCE_PREVIEW`
  - `NEEDS_PAYROLL_MAPPING`
  - `UNKNOWN`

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
- `summary.attendance_only_excluded_count`
- `summary.attendance_only_rule_matched_count`
- `summary.attendance_only_rule_missing_count`
- `summary.attendance_only_needs_review_count`
- `summary.payroll_only_count`
- `summary.unallocated_count`
- `summary.unallocated_rule_matched_count`
- `summary.unallocated_rule_missing_count`
- `summary.payroll_source_status`
- `summary.payroll_employee_row_count`
- `summary.payroll_unallocated_row_count`
- `summary.possible_match_count`
- `summary.manual_matches_applied_count`
- `attendance_only_employees`
  - co them:
    - `manual_classification`
    - `manual_note`
    - `exclude_from_formula_preview`
    - `classification_source`
    - `rule_key_matched`
    - `candidate_rule_keys`
    - `needs_review`
- `payroll_only_employees`
- `unallocated_rows`
- `attendance_keys`
- `payroll_keys`
- `matched_keys`
- `attendance_only_keys`
- `payroll_only_keys`
- `key_diagnostics`
- `possible_matches`

## Script doi soat

```powershell
.\scripts\check_attendance_530100_wage_reconciliation.ps1 -Month 2026-06
.\\scripts\\check_attendance_530100_reconciliation_rule_application.ps1 -Month 2026-06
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

Template de nghiep vu dien rule:

```powershell
.\scripts\export_attendance_530100_reconciliation_template.ps1 -Month 2026-06
```

Se tao them:

- `attendance_only_to_classify.csv`
- `payroll_only_to_classify.csv`
- `unallocated_to_classify.csv`

Script chan doan khoa ghep:

```powershell
.\scripts\check_attendance_530100_employee_matching.ps1 -Month 2026-06
.\scripts\check_attendance_530100_employee_matching.ps1 -Month 2026-06 -ExportCsv
```

Neu `-ExportCsv`, script tao them:

- `exports/attendance_530100_employee_matching/YYYYMMDD_HHMMSS/`
- `attendance_keys.csv`
- `payroll_keys.csv`
- `matched_keys.csv`
- `attendance_only_keys.csv`
- `payroll_only_keys.csv`
- `possible_matches.csv`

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
- Rule reader nhan ca `classification`/`manual_classification` va `note`/`manual_note`.
- Runtime JSON co BOM UTF-8 van duoc doc dung.
- Attendance-only match duoc theo `employee_key`, `employee_code`, `HRM::employee_code`.
- Unallocated match theo process key da normalize, on dinh hon khi file rule co Unicode/mojibake.
- Chua duoc phep chon cong thuc A/B khi `reconciliation_ready = false`.

## P5A.13d workflow

1. Export template doi soat
2. Nghiep vu dien classification
3. Import rule bang DryRun
4. Import that
5. Validate rule
6. Check reconciliation
7. Chi khi `ReconciliationReady = true` moi chon cong thuc A/B

Cho mốc attendance-only/unallocated:

- import dry-run:
  - `.\scripts\import_attendance_530100_reconciliation_rules.ps1 -AttendanceOnlyCsv <...> -UnallocatedCsv <...> -DryRun`
- validate:
  - `.\scripts\validate_attendance_530100_reconciliation_rules.ps1`
- readiness:
  - `.\scripts\check_attendance_530100_allocation_readiness.ps1 -Month 2026-06`

Rule file commit-safe: `config/attendance_530100_reconciliation_rules.sample.json`
Rule file runtime: `config/attendance_530100_reconciliation_rules.json`

## P5A.13e key diagnostics

- Preview service da bo sung diagnostics employee_key de giai thich ro matched/attendance-only/payroll-only.
- Service chi auto-match khi key suy dien trung nhau theo uu tien `employee_code`, fallback `employee_name` da normalize.
- Khong auto-match theo fuzzy name.
- Neu ten normalize giong nhau nhung key khac nhau, service dua vao `possible_matches`.
- Neu nghiep vu xac nhan cung mot nguoi, co the tao runtime rule:
  - sample: `config/attendance_530100_employee_match_rules.sample.json`
  - runtime: `config/attendance_530100_employee_match_rules.json`
- Neu payroll co tong tien nhung khong co dong ca nhan, `payroll_source_status` se bao ro `UNALLOCATED_ONLY` thay vi chi hien `matched = 0`.

## P5A.13f payroll source diagnostics

- Co them script:
  - `.\scripts\check_payroll_source_530100.ps1 -Year 2026 -Month 6 -OfficeCode 530100`
  - `.\scripts\check_payroll_source_530100.ps1 -Year 2026 -Month 6 -OfficeCode 530100 -ExportCsv`
  - `.\scripts\check_payroll_source_530100_range.ps1 -OfficeCode 530100`
- Muc tieu cua script nay la xac dinh:
  - raw payroll rows co ton tai khong
  - employee rows co ton tai khong
  - amount co khac 0 khong
  - payload mat do filter month/year, do office mapping, hay do pricing/source pipeline
- Ket qua chan doan hien tai can nhin cung voi `payroll_source_status` va `component_breakdown`.

## P5A.13g pricing gate

- Neu `check_payroll_source_530100.ps1` bao `NO_ACTIVE_AMOUNT`, can chay them:
  - `.\scripts\check_pricing_khaithac.ps1 -OfficeCode 530100`
- Muc tieu:
  - xac dinh `meta.pricing_khaithac` co du lieu hay dang rong
  - xac dinh warehouse dang doc pricing that hay dang fallback tu `PRICING_FILE`
  - xac dinh pricing cho 530100 co don gia khac 0 hay chua
- Sau khi pricing duoc phuc hoi, payroll source 530100 co the chuyen sang `ONLY_UNALLOCATED`.
- Khi da o trang thai `ONLY_UNALLOCATED`, bai toan chinh la doi soat va phan bo ca nhan; khong tiep tuc quy toan bo loi cho attendance hoac cho pricing metadata.

## P5A.13h allocation preview

- Preview 530100 da ho tro xem thu phan bo read-only cho payroll source `ONLY_UNALLOCATED`.
- Co 2 cach xem:
  - `A1_COEFFICIENT_WEIGHTED`: theo tong he so cham cong
  - `A2_SHIFT_COUNT`: theo tong so ca
- Day van chi la preview nghiep vu, khong ghi vao luong chinh, khong sua don gia, khong sua schema.

## P5A.13i UI acceptance

- Da bo sung script:
  - `.\scripts\check_attendance_530100_allocation_preview.ps1 -Month 2026-06 -AllocationMethod A1_COEFFICIENT_WEIGHTED`
  - `.\scripts\check_attendance_530100_allocation_preview.ps1 -Month 2026-06 -AllocationMethod A2_SHIFT_COUNT`
- Muc tieu la nghiem thu rieng cho preview allocation A1/A2 tren UI va export.
- Tai lieu checklist: `docs/ATTENDANCE_530100_ALLOCATION_UI_ACCEPTANCE.md`
