# Runbook cham cong 530100

## Muc tieu

Module `Cham cong 530100` luu du lieu noi bo cho buu cuc `530100`, khong ghi vao warehouse va khong noi truc tiep vao payroll.

## Storage

- file chinh:
  - `data/app_data/attendance_530100/attendance_530100.json`
- backup truoc moi lan save:
  - `data/app_data/attendance_530100/backups/attendance_530100_YYYYMMDD_HHMMSS_microseconds.json`
- legacy path cu:
  - `temp/attendance_530100/attendance_530100.json`

He thong se soft-migrate tu file legacy sang file moi neu file moi chua ton tai.

## Trang thai thang

- `DRAFT`: mac dinh, cho phep sua va save
- `LOCKED`: khoa thang, chi cho xem va xuat Excel
- `UNLOCKED`: admin mo khoa lai de sua, can khoa lai sau khi kiem tra

## API

- `GET /api/attendance/530100/labor`
- `GET /api/attendance/530100/template`
- `GET /api/attendance/530100`
- `POST /api/attendance/530100`
- alias tuong thich: `POST /api/attendance/530100/save`
- `GET /api/attendance/530100/export`
- `GET /api/attendance/530100/status?month=YYYY-MM`
- `POST /api/attendance/530100/lock`
- `POST /api/attendance/530100/unlock`
- `GET /api/attendance/530100/history?month=YYYY-MM`
- `GET /api/attendance/530100/wage-preview?month=YYYY-MM`
- `GET /api/attendance/530100/wage-preview/export?month=YYYY-MM`
- `GET /api/attendance/530100/allocation-comparison?month=YYYY-MM`
- `GET /api/attendance/530100/allocation-comparison/export?month=YYYY-MM`
- ca 2 endpoint preview ho tro them `allocation_method=A1_COEFFICIENT_WEIGHTED|A2_SHIFT_COUNT`

## Quyen

- user co quyen buu cuc `530100` duoc xem, tao mau, nhap va save
- chi `admin` duoc `lock` / `unlock`

## Kiem tra du lieu

```powershell
.\scripts\check_attendance_530100_data.ps1
.\scripts\check_attendance_530100_acceptance.ps1
```

## Van hanh

1. chon thang
2. tao mau hoac tai lai du lieu da luu
3. nhap va save bang endpoint:
   - `POST /api/attendance/530100`
   - payload chuan:
     - `office_code: "530100"`
     - `month: "YYYY-MM"` hoac `year` + `month`
     - `rows: [...]`
4. admin khoa thang khi da chot
5. neu can sua, admin mo khoa co ghi ly do
6. xuat Excel neu can

## Preview luong tu cham cong

- chuc nang nay chi o che do `READ_ONLY`
- doc du lieu cham cong 530100 theo thang va doi chieu voi luong hien co cua 530100
- khong ghi vao payroll chinh
- khong sua cong thuc luong, don gia hay schema
- mac dinh uu tien xem thang `LOCKED`
- neu thang `DRAFT` hoac `UNLOCKED`, man hinh se canh bao: `Du lieu cham cong chua chot, chi xem thu.`
- `wage_preview_amount` co the de `null` neu chua co cong thuc PREVIEW duoc duyet
- formula status hien tai: `PENDING_APPROVAL`
- neu payroll source la `ONLY_UNALLOCATED`, he thong cho preview phan bo read-only:
  - `A1_COEFFICIENT_WEIGHTED`: theo tong he so cham cong
  - `A2_SHIFT_COUNT`: theo tong so ca
- canh bao luon hien: preview phan bo chua ghi vao luong chinh
- neu tong trong so = 0, allocation status = `CANNOT_ALLOCATE_ZERO_WEIGHT`

Script preview:

```powershell
.\scripts\check_attendance_530100_wage_preview.ps1 -Month 2026-06
.\scripts\check_attendance_530100_wage_preview.ps1 -Month 2026-06 -AllocationMethod A2_SHIFT_COUNT
.\scripts\check_attendance_530100_allocation_preview.ps1 -Month 2026-06 -AllocationMethod A1_COEFFICIENT_WEIGHTED -ExportExcelCheck
.\scripts\check_attendance_530100_allocation_preview.ps1 -Month 2026-06 -AllocationMethod A2_SHIFT_COUNT -ExportExcelCheck
.\scripts\check_attendance_530100_allocation_comparison.ps1 -Month 2026-06
.\scripts\check_attendance_530100_allocation_comparison.ps1 -Month 2026-06 -ExportExcelCheck
.\\scripts\\check_attendance_530100_allocation_readiness.ps1 -Month 2026-06
```

## So sanh A1/A2

- API so sanh:
  - `GET /api/attendance/530100/allocation-comparison?month=YYYY-MM`
  - `GET /api/attendance/530100/allocation-comparison/export?month=YYYY-MM`
- UI co nut `So sánh A1/A2` de xem 2 phuong an tren cung mot bang.
- Ket qua chi de tham khao nghiep vu:
  - khong ghi vao payroll chinh
  - khong sua don gia
  - khong sua schema
- `recommendation_status = NOT_READY` neu:
  - thang chua `LOCKED`
  - hoac doi soat preview chua san sang
- readiness gate hien doc them:
  - `attendance_only_excluded_count`
  - `attendance_only_rule_matched_count`
  - `attendance_only_rule_missing_count`
  - `attendance_only_needs_review_count`
  - `unallocated_excluded_count`
  - `unallocated_rule_matched_count`
  - `unallocated_rule_missing_count`
  - `unallocated_needs_review_count`
- khi du dieu kien, he thong chi de xuat `READY_FOR_REVIEW`, khong tu dong chon cong thuc chinh thuc.

## Readiness gate truoc khi review

Script readiness:

```powershell
.\scripts\check_attendance_530100_allocation_readiness.ps1 -Month 2026-06
```

Can doc cac cot:

- `MonthStatus`
- `ReconciliationReady`
- `PreviewFormulaStatus`
- `AllocationComparisonStatus`
- `ReadyForReview`
- `BlockingReasons`
- `NextActions`

Neu `ReadyForReview = False`:

1. Khong chon A1/A2 la cong thuc chinh thuc.
2. Neu `MonthStatus <> LOCKED`, vao UI `Cham cong 530100`, kiem tra lai du lieu va bam `Khoa thang`.
3. Neu `ReconciliationReady = False`, lam theo luong:
   - export template doi soat
   - nghiep vu dien `attendance_only_to_classify.csv`, `unallocated_to_classify.csv` va `payroll_only_to_classify.csv` neu co
   - import `DryRun`
   - import that
   - validate rule
   - check reconciliation lai

## Doi soat du lieu preview

- API preview bo sung:
  - `attendance_only_employees`
  - `payroll_only_employees`
  - `unallocated_rows`
- Excel preview bo sung sheet:
  - `DoiSoat`
  - `PayrollOnly`
  - `Unallocated`
- neu `payroll_only_count > 0` hoac `unallocated_count > 0`, UI hien:
  - `Cần đối soát dữ liệu trước khi chọn công thức tính tiền.`

Script doi soat:

```powershell
.\scripts\check_attendance_530100_wage_reconciliation.ps1 -Month 2026-06
.\\scripts\\check_attendance_530100_reconciliation_rule_application.ps1 -Month 2026-06
.\scripts\check_attendance_530100_wage_reconciliation.ps1 -Month 2026-06 -ExportCsv
.\scripts\check_attendance_530100_employee_matching.ps1 -Month 2026-06
.\scripts\check_attendance_530100_employee_matching.ps1 -Month 2026-06 -ExportCsv
.\scripts\check_payroll_source_530100.ps1 -Year 2026 -Month 6 -OfficeCode 530100
.\scripts\check_payroll_source_530100.ps1 -Year 2026 -Month 6 -OfficeCode 530100 -ExportCsv
.\scripts\check_payroll_source_530100_range.ps1 -OfficeCode 530100
.\scripts\check_pricing_khaithac.ps1 -OfficeCode 530100
```

Tai lieu lien quan:

- `docs/ATTENDANCE_530100_WAGE_PREVIEW_ACCEPTANCE.md`
- `docs/ATTENDANCE_530100_WAGE_FORMULA_PROPOSAL.md`
- `docs/ATTENDANCE_530100_WAGE_PREVIEW_RECONCILIATION.md`
- `docs/ATTENDANCE_530100_ALLOCATION_COMPARISON.md`

## Luu y an toan

- khong sua tay file JSON khi app dang chay
- khong dung `temp/attendance_530100` lam storage chinh nua
- module nay khong thay doi cong thuc luong, don gia, schema warehouse
- khong commit du lieu cham cong that, backup, log, export CSV

## Rule file doi soat

- File mau: `config/attendance_530100_reconciliation_rules.json`
- Script tao nhap: `./scripts/init_attendance_530100_reconciliation_rules.ps1 -Month 2026-06`
- Script check se hien them excluded / needs review / reconciliation ready va ly do neu chua ready.
- Runtime rule JSON co BOM UTF-8 van duoc doc dung.
- Rule file co the dung ca `classification`/`manual_classification` va `note`/`manual_note`.

## Manual employee match rule

- Sample file: `config/attendance_530100_employee_match_rules.sample.json`
- Runtime file: `config/attendance_530100_employee_match_rules.json`
- Runtime file khong nen commit neu chua redact du lieu that.
- Chi dung manual match khi nghiep vu da xac nhan cung mot nguoi.
- Preview service khong auto-match fuzzy theo ten.

## Chan doan nguon payroll

- Script `check_payroll_source_530100.ps1` giup tach 4 tinh huong:
  - `NO_ROWS`
  - `NO_EMPLOYEE_ROWS`
  - `NO_ACTIVE_AMOUNT`
  - `ONLY_UNALLOCATED`
- Neu script bao `NO_ACTIVE_AMOUNT`, khong duoc ket luan la loi attendance.
- Can doc them `component_breakdown.sql_totals` va `pricing_row_count` de biet co san luong nhung wage = 0 hay khong.
- Tu P5A.13g, can chay them `.\scripts\check_pricing_khaithac.ps1 -OfficeCode 530100` de biet:
  - `meta.pricing_khaithac` co rong khong
  - warehouse dang doc pricing that hay dang fallback tu file
  - office 530100 co pricing va don gia khac 0 hay chua
- Neu payroll da chuyen tu `NO_ACTIVE_AMOUNT` sang `ONLY_UNALLOCATED`, pricing da phuc hoi va bai toan con lai la phan bo xuong tung ca nhan.

## Export / import / validate rule

- Export template: `./scripts/export_attendance_530100_reconciliation_template.ps1 -Month 2026-06`
- Import dry-run: `./scripts/import_attendance_530100_reconciliation_rules.ps1 -PayrollOnlyCsv <...> -UnallocatedCsv <...> -DryRun`
- Import that: them `-Force` neu can ghi de file runtime.
- Validate rule: `./scripts/validate_attendance_530100_reconciliation_rules.ps1`
