# CHANGELOG

## P5A.13k2-hotfix - Dong bo schema va key matching cho reconciliation rules 530100

* Ngay: 2026-07-17
* Thay doi:
  * Preview service doc duoc rule file runtime co BOM UTF-8 (`utf-8-sig`) thay vi roi ve rule rong.
  * Rule reader/validator nhan ca:
    * `classification` va `manual_classification`
    * `note` va `manual_note`
  * Attendance-only match duoc theo nhieu candidate key:
    * `employee_key`
    * `employee_code`
    * `HRM::employee_code`
  * Unallocated match on dinh theo process key da normalize, khong phu thuoc khac biet Unicode/mojibake.
  * Preview payload bo sung:
    * `rule_key_matched`
    * `candidate_rule_keys`
    * `needs_review`
    * `attendance_only_rule_matched_count`
    * `attendance_only_rule_missing_count`
    * `payroll_only_rule_matched_count`
    * `payroll_only_rule_missing_count`
    * `unallocated_rule_matched_count`
    * `unallocated_rule_missing_count`
  * Tao script chan doan:
    * `scripts/check_attendance_530100_reconciliation_rule_application.ps1`
  * Cap nhat readiness/reconciliation scripts de in ro rule matched/missing.
* Ket qua:
  * Runtime rule hien tai da duoc ap dung.
  * `AttendanceOnlyNeedsReview = 0`
  * `UnallocatedNeedsReview = 0`
  * `ReconciliationReady = True`
  * `ReadyForReview = True`
  * `AllocationComparisonStatus = READY_FOR_REVIEW`
* Nguyen tac:
  * Khong ghi luong chinh.
  * Khong cap nhat payroll.
  * Khong chon A1/A2 la chinh thuc.
  * Khong sua don gia/schema.

## P5A.13k1 - Bo sung rule doi soat attendance-only cho 530100

* Ngay: 2026-07-17
* Thay doi:
  * Mo rong rule file doi soat voi nhom `attendance_only_classification`.
  * Preview service doc rule attendance-only va bo sung:
    * `manual_classification`
    * `manual_note`
    * `exclude_from_formula_preview`
    * `classification_source`
  * Summary bo sung:
    * `attendance_only_excluded_count`
    * `attendance_only_needs_review_count`
  * Export template bo sung:
    * `attendance_only_to_classify.csv`
  * Import rule bo sung tham so:
    * `-AttendanceOnlyCsv`
  * Validate rule bo sung thong ke attendance-only.
  * Export preview Excel bo sung sheet `AttendanceOnly`.
  * UI/readiness bo sung thong tin attendance-only can ra soat.
  * Tang cache-bust frontend len `20260717_attendance_only_rules`.
* Nguyen tac:
  * Co rule attendance-only.
  * Co export/import/validate template attendance-only.
  * Chua chon A1/A2.
  * Chua ghi luong chinh.
  * Khong sua don gia/schema.

## P5A.13k - Hoan tat dieu kien READY_FOR_REVIEW cho phan bo luong 530100

* Ngay: 2026-07-17
* Thay doi:
  * Bo sung readiness gate trong so sanh A1/A2:
    * `ready_for_review`
    * `blocking_reasons`
    * `next_actions`
    * `allocation_comparison_status`
    * `preview_formula_status`
  * Them script:
    * `scripts/check_attendance_530100_allocation_readiness.ps1`
  * UI so sanh A1/A2 hien ro:
    * `ReadyForReview: Co/Khong`
    * ly do dang block
    * next actions de khoa thang va hoan tat doi soat
  * Tai lieu runbook/readme cap nhat readiness gate cho 530100.
  * Tang cache-bust frontend len `20260717_allocation_readiness`.
* Nguyen tac:
  * Chua chon A1/A2 la cong thuc chinh thuc.
  * Chua ghi luong chinh.
  * Chi bo sung readiness gate.
  * Khong sua don gia.
  * Khong sua schema.

## P5A.13j - So sanh A1/A2 va de xuat phuong an phan bo chinh thuc cho 530100

* Ngay: 2026-07-17
* Thay doi:
  * Them service moi `webapp/services/attendance_wage_allocation_comparison_service.py` de so sanh read-only giua:
    * `A1_COEFFICIENT_WEIGHTED`
    * `A2_SHIFT_COUNT`
  * Them API:
    * `GET /api/attendance/530100/allocation-comparison?month=YYYY-MM`
    * `GET /api/attendance/530100/allocation-comparison/export?month=YYYY-MM`
  * Them nut UI `So sánh A1/A2` va bang tong hop chenh lech A1/A2 tren man hinh `Chấm công 530100`.
  * Them script:
    * `scripts/check_attendance_530100_allocation_comparison.ps1`
  * Them tai lieu:
    * `docs/ATTENDANCE_530100_ALLOCATION_COMPARISON.md`
    * cap nhat `docs/ATTENDANCE_530100_WAGE_FORMULA_PROPOSAL.md`
    * cap nhat `docs/ATTENDANCE_530100_RUNBOOK.md`
  * Recommendation chi co tinh chat nghiep vu:
    * `NOT_READY` neu thang chua `LOCKED` hoac doi soat chua san sang
    * `READY_FOR_REVIEW` neu da du dieu kien trinh nghiep vu xem A1
  * Tang cache-bust frontend cho man hinh attendance len `20260717_allocation_comparison`.
* Nguyen tac:
  * Chi doc va so sanh preview.
  * Khong ghi vao payroll chinh.
  * Khong sua cong thuc luong chinh.
  * Khong sua don gia.
  * Khong sua schema.

## P5A.12e1-doc-cleanup - Cap nhat bien ban nghiem thu sau khi bo Tailwind CDN

* Ngay: 2026-07-17
* Thay doi:
  * Cap nhat `docs/ATTENDANCE_530100_ALLOCATION_UI_ACCEPTANCE.md` de khong con mo ta Tailwind CDN error nhu loi hien hanh.
  * Ghi ro `cdn.tailwindcss.com` da duoc loai khoi asset path hien hanh.
  * Ghi ro neu console con dong Tailwind cu thi do la log lich su/cached browser truoc hotfix.
  * Bo sung huong dan xac nhan:
    * mo tab moi hoac `Ctrl + F5`
    * kiem tra page khong con script `cdn.tailwindcss.com`
  * Dong bo ghi chu tuong ung trong `README.md` va `docs/RUNBOOK_LAN_OPERATION.md`.
* Nguyen tac:
  * Chi cap nhat tai lieu.
  * Khong sua logic cham cong/preview luong/API.
  * Khong sua don gia/schema/payroll.

## P5A.12e-hotfix - Don loi Tailwind CDN/CSS console tren layout chung

* Ngay: 2026-07-17
* Thay doi:
  * Bo `cdn.tailwindcss.com` khoi `webapp/static/index.html` va `webapp/static/khl.html`.
  * Chuyen layout chung sang bundle CSS noi bo:
    * `webapp/static/tailwind.source.css`
    * `webapp/static/tailwind.bundle.css`
    * `tailwind.config.js`
  * Chuan hoa cac utility opacity trong source build de tranh `CssSyntaxError` runtime tu `@apply`.
  * Tang cache-bust static len `20260717_hotfix_tailwind_console`.
  * Them test tinh:
    * khong con Tailwind CDN trong HTML phuc vu app
    * bundle CSS noi bo ton tai
    * chuoi loi da biet `text-blue-100/52` va `bg-rose-50/96` khong con trong source build
* Nguyen tac:
  * Chi sua layout/CSS console.
  * Khong sua logic nghiep vu.
  * Khong sua cham cong/luong/don gia/schema.

## P5A.13i - Nghiem thu UI preview phan bo luong A1/A2

* Ngay: 2026-07-17
* Thay doi:
  * Them tai lieu nghiem thu UI:
    * `docs/ATTENDANCE_530100_ALLOCATION_UI_ACCEPTANCE.md`
  * Them script check rieng:
    * `scripts/check_attendance_530100_allocation_preview.ps1`
  * UI preview 530100 lam ro hon:
    * dong canh bao `Day la preview phan bo, chua ghi vao luong chinh.`
    * hien `allocation_method`
    * hien `allocation_status`
    * hien `allocation_rounding_difference`
  * Export preview van phan anh dung `allocation_method` theo query.
  * Them test cho:
    * script allocation preview ton tai
    * export workbook phan anh dung `allocation_method`
    * UI static co canh bao chua ghi luong chinh
* Nguyen tac:
  * Chua ghi luong chinh.
  * Chua cap nhat payroll.
  * Chua chon cong thuc chinh thuc.
  * Khong sua don gia.
  * Khong sua schema.

## P5A.13h - Preview phan bo luong ONLY_UNALLOCATED cho cham cong 530100

* Ngay: 2026-07-16
* Thay doi:
  * Bo sung preview allocation read-only cho truong hop payroll source `ONLY_UNALLOCATED`.
  * Ho tro 2 phuong phap:
    * `A1_COEFFICIENT_WEIGHTED`: phan bo theo tong he so cham cong
    * `A2_SHIFT_COUNT`: phan bo theo tong so ca
  * `attendance_wage_preview_service.py` bo sung:
    * row fields: `allocation_base_shift_count`, `allocation_base_coefficient_sum`, `allocation_weight`, `allocation_ratio`, `allocated_preview_amount`, `allocation_note`
    * summary fields: `allocation_status`, `allocation_method`, `allocation_total_amount`, `allocation_allocated_total`, `allocation_rounding_difference`, `allocation_employee_count`, `allocation_warning_count`
  * Lam tron theo dong va don phan chenh lech vao dong co trong so lon nhat de tong preview bang dung tong unallocated sau khi lam tron.
  * API preview/export 530100 nhan them query `allocation_method`.
  * UI cham cong 530100 bo sung bo chon A1/A2, hien them allocation status / amount / employee count / rounding / warning.
  * Excel preview bo sung them thong tin allocation va sheet `Allocation_Detail`.
  * Script `scripts/check_attendance_530100_wage_preview.ps1` bo sung tham so `-AllocationMethod`.
* Nguyen tac:
  * Chi la preview, khong ghi vao payroll/luong chinh.
  * Khong sua cong thuc luong chinh thuc.
  * Khong sua don gia.
  * Khong sua schema.

## P5A.13g1-hotfix - Sua loi ghi meta.load_audit khi rebuild warehouse

* Ngay: 2026-07-16
* Thay doi:
  * Sua `scripts/rebuild_warehouse.py` de ghi `meta.load_audit` an toan hon.
  * Nguyen nhan loi cu:
    * warning/error text dai, co quote/newline/Unicode
    * script dung string interpolation SQL va dồn nhieu `INSERT` vao mot lenh `sqlcmd -Q` rat dai
    * `meta.load_audit.note` chi co `nvarchar(500)`, de phat sinh loi khi note vuot gioi han
  * Cach xu ly:
    * chuan hoa va truncate note audit ve muc an toan cho `nvarchar(500)`
    * escape quote an toan
    * chuyen ghi audit sang SQL file tam thay vi dồn vao mot command line dai
    * neu chi ghi audit loi, rebuild se ghi `audit_write_failed` / `load_audit status: WARNING` thay vi lam hong ket qua nap du lieu chinh
  * Them test cho warning co:
    * dau nhay don
    * dau nhay kep
    * newline
    * Unicode tieng Viet
    * SQL text dai
* Nguyen tac:
  * Khong sua pricing nghiep vu.
  * Khong sua luong chinh.
  * Khong sua don gia.
  * Khong sua schema neu khong can.

## P5A.13g - Chan doan va khoi phuc pricing metadata khai thac

* Ngay: 2026-07-16
* Thay doi:
  * Them service diagnostics:
    * `webapp/services/pricing_diagnostics_service.py`
  * Them script:
    * `scripts/check_pricing_khaithac.ps1`
  * `cached_pricing()` bo sung metadata nguon va fallback an toan tu `PRICING_FILE` khi `meta.pricing_khaithac` ton tai nhung dang rong.
  * `pricing_for_office(...)` khong con fail im lang khi pricing rows rong; payload se co warning.
  * Xac nhan nguyen nhan payroll 530100 amount = 0 truoc do la:
    * `cached_pricing()` doc `meta.pricing_khaithac` trong warehouse
    * bang nay ton tai nhung rong
    * vi vay `pricing_for_office(...)` tra `{}` va nhanh SQL payroll tinh ra `UnitPrice = 0`
  * Xac nhan da co nguon don gia chinh thuc tu `PRICING_FILE`, khong tu che don gia.
  * Sau khi rebuild warehouse, `meta.pricing_khaithac` da duoc nap lai `2` dong va diagnostics pricing chuyen ve `OK`.
  * Sau khi pricing phuc hoi, payroll source 530100 thang `2026-06` chuyen tu `NO_ACTIVE_AMOUNT` sang `ONLY_UNALLOCATED`; nghia la da co amount nhung chua phan bo den tung ca nhan.
* Nguyen tac:
  * Khong tua sua cong thuc luong.
  * Khong tua sua don gia nghiep vu.
  * Khong ghi luong chinh.
  * Khong chon cong thuc A/B.
  * Khong sua schema.

## P5A.13f - Chan doan nguon payroll 530100 thang 2026-06

* Ngay: 2026-07-16
* Thay doi:
  * Them service diagnostics:
    * `webapp/services/payroll_source_diagnostics_service.py`
  * Them script:
    * `scripts/check_payroll_source_530100.ps1`
    * `scripts/check_payroll_source_530100_range.ps1`
  * Diagnostics bo sung:
    * `raw_row_count`
    * `employee_row_count`
    * `unallocated_row_count`
    * `zero_amount_row_count`
    * `nonzero_amount_row_count`
    * `total_amount`
    * `employee_total_amount`
    * `unallocated_total_amount`
    * `date_range_used`
    * `office_mapping_used`
    * `component_breakdown`
  * Muc tieu la chan doan nguon payroll, chua chon cong thuc A/B, chua ghi luong chinh.
  * Ket qua thuc te can lam ro:
    * payroll co raw rows nhung amount = 0
    * co san luong SQL nhung pricing metadata `meta.pricing_khaithac` dang rong
    * nhanh SQL payroll vi vay khong tinh duoc wage cho 530100 thang 2026-06
* Nguyen tac:
  * Khong ghi luong chinh.
  * Khong cap nhat payroll.
  * Khong sua cong thuc luong hien huu.
  * Khong sua don gia.
  * Khong sua schema.

## P5A.13e - Chan doan va on dinh khoa ghep preview luong 530100

* Ngay: 2026-07-16
* Thay doi:
  * Bo sung diagnostics employee key trong preview:
    * `attendance_keys`
    * `payroll_keys`
    * `matched_keys`
    * `attendance_only_keys`
    * `payroll_only_keys`
    * `key_diagnostics`
    * `possible_matches`
  * Bo sung summary kiem tra nguon payroll:
    * `payroll_raw_row_count`
    * `payroll_employee_row_count`
    * `payroll_unallocated_row_count`
    * `payroll_total_amount`
    * `payroll_personal_amount`
    * `payroll_unallocated_amount`
    * `payroll_source_status`
  * Bo sung canh bao `PAYROLL_HAS_AMOUNT_BUT_NO_EMPLOYEE_ROWS` khi payroll co tien nhung chi con dong unallocated.
  * Them rule file sample cho manual employee match:
    * `config/attendance_530100_employee_match_rules.sample.json`
  * Them script:
    * `scripts/check_attendance_530100_employee_matching.ps1`
  * Export Excel preview bo sung sheet:
    * `KeyDiagnostics`
    * `PossibleMatches`
  * UI preview hien them payroll source status, payroll row counts va possible matches.
* Nguyen tac:
  * Chua chon cong thuc A/B.
  * Chua ghi luong chinh.
  * Chua cap nhat payroll.
  * Khong sua don gia.
  * Khong sua schema.

## P5A.13d - Ho tro nhap va kiem tra rule doi soat luong 530100

* Ngay: 2026-07-16
* Thay doi:
  * Tach file sample/runtime cho reconciliation rule.
  * Them script export template CSV cho payroll-only va unallocated.
  * Them script import rule tu CSV voi `-DryRun`, backup file cu va validate truoc khi ghi.
  * Them script validate rule JSON.
  * Cap nhat preview UI de huong dan quy trinh export -> import -> validate -> check.
* Nguyen tac:
  * Chua ghi luong chinh.
  * Chua cap nhat payroll.
  * Khong sua cong thuc luong hien huu.
  * Khong sua don gia.
  * Khong sua schema.

## P5A.13c - Phan loai du lieu lech preview luong 530100

* Ngay: 2026-06-22
* Thay doi:
  * Them rule file doi soat: `config/attendance_530100_reconciliation_rules.json`.
  * Them script tao rule nhap: `scripts/init_attendance_530100_reconciliation_rules.ps1`.
  * Preview service doc rule file va bo sung field manual classification / exclude flag cho payroll-only va unallocated.
  * Summary bo sung excluded count, needs review count va `reconciliation_ready`.
  * Script check doi soat in them excluded / needs review / ready / reasons.
  * UI preview hien them trang thai doi soat san sang hay chua.
* Nguyen tac:
  * Chua chon cong thuc chinh thuc.
  * Chua ghi luong chinh.
  * Khong sua don gia.
  * Khong sua schema.

## P5A.13b - Doi soat du lieu preview luong 530100

* Ngay: 2026-06-22
* Thay doi:
  * Bo sung chi tiet doi soat trong `attendance_wage_preview_service.py`:
    * `attendance_only_employees`
    * `payroll_only_employees`
    * `unallocated_rows`
  * Bo sung phan loai payroll-only de nghiep vu soat tiep.
  * Bo sung export Excel voi them cac sheet:
    * `DoiSoat`
    * `PayrollOnly`
    * `Unallocated`
  * Bo sung script doi soat va export CSV:
    * `scripts/check_attendance_530100_wage_reconciliation.ps1`
  * Bo sung tai lieu doi soat:
    * `docs/ATTENDANCE_530100_WAGE_PREVIEW_RECONCILIATION.md`
  * UI preview them block summary doi soat va canh bao khi con payroll-only/unallocated.
* Nguyen tac:
  * Khong ghi vao payroll chinh.
  * Khong sua cong thuc tinh luong.
  * Khong sua don gia.
  * Khong sua schema.

## P5A.13 - Preview luong tu cham cong 530100

* Ngay: 2026-06-10
* Thay doi:
  * Them service preview read-only cho cham cong 530100.
  * Them API:
    * `GET /api/attendance/530100/wage-preview?month=YYYY-MM`
    * `GET /api/attendance/530100/wage-preview/export?month=YYYY-MM`
  * Them UI `Xem preview luong` va `Xuat Excel preview` trong man hinh cham cong 530100.
  * Them export Excel preview voi cac sheet:
    * `Preview_Luong_530100`
    * `ChamCong_Summary`
    * `CanhBao`
    * `GhiChu_CongThuc`
* Nguyen tac:
  * Chi preview, khong ghi vao luong chinh.
  * Khong sua cong thuc luong, don gia, schema.
  * Chi ap dung cho buu cuc `530100`.
  * Khi thang chua `LOCKED`, he thong canh bao chi xem thu.
  * Neu chua co cong thuc PREVIEW duoc duyet, `wage_preview_amount` va `difference_amount` co the de `null`.

## P5A.13a - Nghiem thu preview luong va de xuat cong thuc

* Ngay: 2026-06-22
* Thay doi:
  * Bo sung checklist nghiem thu preview:
    * `docs/ATTENDANCE_530100_WAGE_PREVIEW_ACCEPTANCE.md`
  * Bo sung script kiem tra preview:
    * `scripts/check_attendance_530100_wage_preview.ps1`
  * Bo sung tai lieu de xuat cong thuc:
    * `docs/ATTENDANCE_530100_WAGE_FORMULA_PROPOSAL.md`
  * Bo sung summary ro hon trong service preview:
    * `attendance_employee_count`
    * `payroll_employee_count`
    * `matched_employee_count`
    * `attendance_only_count`
    * `payroll_only_count`
    * `unallocated_count`
    * `warning_count`
    * `error_count`
    * `current_wage_total`
    * `preview_wage_total`
    * `difference_total`
    * `preview_formula_status`
* Nguyen tac:
  * Chua chon cong thuc chinh thuc.
  * Chua ghi luong chinh.
  * Khong sua don gia.
  * Khong sua schema.
Lich su thay doi chinh cua du an VNPost Dieu hanh san luong / TTVH-Tinhluong_MOI.

Ghi chu an toan: changelog nay khong ghi mat khau, server that, user SQL that, IP noi bo, Google Sheet ID that hoac du lieu nghiep vu that.

## v0.5a.6b-webapp-lan-task-stability

* Moc: P5A.6b - On dinh webapp LAN va Task Scheduler
* Ngay: 2026-06-10
* Commit: `chua commit`
* File chinh:
  * `scripts/run_webapp_lan.ps1`
  * `scripts/register_webapp_lan_task.ps1`
  * `scripts/check_webapp_lan_task.ps1`
  * `scripts/ensure_webapp_lan_running.ps1`
  * `scripts/check_webapp_lan_runtime.ps1`
  * `tests/test_powershell_scripts.py`
  * `README.md`
  * `docs/RUNBOOK_LAN_OPERATION.md`
  * `CHANGELOG.md`
* Thay doi:
  * Sua script `run_webapp_lan.ps1` parse sach, log ro, foreground uvicorn, va khong bi dung sai boi INFO stderr.
  * Them watchdog `ensure_webapp_lan_running.ps1` de start-if-stopped.
  * Them runtime check `check_webapp_lan_runtime.ps1`.
  * Chuan hoa Task Scheduler action: `powershell.exe -NoProfile -ExecutionPolicy Bypass -File ...`
  * Sua runtime detector va watchdog fallback `netstat` + local HTTP de tranh bao `STOPPED` sai khi PowerShell `-File` doc listener khong on dinh.
  * Them test parse `.ps1` bang PowerShell parser neu co PowerShell trong moi truong.
  * Khong sua logic nghiep vu, khong sua luong, khong sua don gia, khong sua schema.

## v0.5a.11c3-hotfix-storage-securityerror

* Moc: P5A.11c3-hotfix - Sua loi localStorage SecurityError tren webapp
* Ngay: 2026-06-10
* Commit: `chua commit`
* Nguyen nhan:
  * mot so browser/context noi bo chan `localStorage` hoac `sessionStorage`
  * frontend doc truc tiep storage trong boot path va debug API, co the lam JS crash voi `SecurityError`
* Thay doi:
  * them safe storage wrapper trong `webapp/static/js/storage.js`
  * thay toan bo truy cap truc tiep `localStorage` bang wrapper an toan
  * module `Chấm công 530100` khong con phu thuoc bat buoc vao browser storage
  * neu storage bi chan, app dung memory fallback va khong throw loi ra ngoai
  * tang cache-bust static `hotfix_storage_security`
  * them test tinh quet JS de chan truy cap truc tiep `localStorage` / `sessionStorage` ngoai wrapper
  * khong sua payroll, luong, don gia, schema

## v0.5a.11d-attendance-530100-ui-acceptance

* Moc: P5A.11d - Nghiem thu quy trinh UI cham cong 530100
* Ngay: 2026-06-10
* Commit: `chua commit`
* Thay doi:
  * them checklist nghiem thu UI tai `docs/ATTENDANCE_530100_UI_ACCEPTANCE.md`
  * them script `scripts/check_attendance_530100_acceptance.ps1`
  * script in storage, backup, month status, history va kiem tra export workbook noi bo
  * bo sung test static cho menu `Chấm công 530100` va cache-bust frontend
  * bo sung test `unlock` bat buoc co ly do
  * UI attendance hien ro hon panel canh bao va an nut khoa/mo khoa theo quyen
  * quy trinh nghiem thu duoc chot: `DRAFT -> LOCKED -> UNLOCKED -> LOCKED`
  * khong sua payroll, luong, don gia, schema

## v0.5a.12d-frontend-mojibake-cleanup

* Moc: P5A.12d - Sua mojibake tieng Viet con lai tren frontend
* Ngay: 2026-06-10
* Commit: `chua commit`
* Thay doi:
  * ra soat frontend source va giu UTF-8 cho `index.html`, `app.js`, `api.js`, `storage.js`, `utils.js`, `khl.html`, `khl.js`
  * them test `test_frontend_vietnamese_encoding.py` de chan cac marker mojibake pho bien
  * tang cache-bust static `hotfix_frontend_mojibake`
  * giu nguyen font chuan hien tai, khong dua CDN/font file ngoai
  * frontend tiep tuc chi render text tu API, khong tu decode/encode ten buu cuc
  * khong sua payroll, luong, don gia, schema

## v0.5a.11c-hotfix-attendance-530100-save-notfound

* Moc: P5A.11c-hotfix - Sua loi luu cham cong 530100 bao notfound
* Ngay: 2026-06-09
* Commit: `chua commit`
* Nguyen nhan:
  * frontend co rui ro dung JS cache cu
  * backend save truoc do yeu cau payload `year/month` qua chat, de vo khi client gui `month=2026-6` hoac payload cu
  * route cache cu co the goi endpoint `/api/attendance/530100/save` va gap 404/notfound
* Thay doi:
  * endpoint luu chuan van la `POST /api/attendance/530100`
  * them alias tuong thich `POST /api/attendance/530100/save`
  * backend save chap nhan `month: "YYYY-MM"`, `month: "YYYY-M"`, hoac `year` + `month`
  * neu thang chua ton tai thi tu tao month `DRAFT`, khong tra generic `notfound`
  * neu thang `LOCKED` thi tra thong bao ro: `Tháng chấm công đã chốt, không được sửa.`
  * frontend error message hien `HTTP status + message`, va co the kem endpoint khi bat `localStorage.debugApi=1`
  * tang cache-bust JS de Ctrl+F5 nhan ban moi
  * khong sua payroll, luong, don gia, schema

## v0.5a.11b-attendance-530100-backup-archive

* Moc: P5A.11b - Hoan thien backup va archive du lieu cham cong 530100
* Ngay: 2026-06-09
* Commit: `chua commit`
* File chinh:
  * `webapp/repositories/attendance_530100_repository.py`
  * `scripts/archive_legacy_attendance_530100.ps1`
  * `scripts/check_attendance_530100_data.ps1`
  * `tests/test_attendance_530100_repository.py`
  * `tests/test_attendance_530100_service.py`
  * `tests/test_app_imports.py`
  * `docs/ATTENDANCE_530100_RUNBOOK.md`
  * `docs/RUNBOOK_LAN_OPERATION.md`
  * `README.md`
  * `CHANGELOG.md`
* Thay doi:
  * Backup cham cong 530100 dung timestamp co microseconds de tranh ghi de khi luu lien tuc.
  * Them script archive legacy temp co `-DryRun`, `-Force`, log rieng va copy an toan truoc khi di chuyen.
  * Script check attendance hien them thong tin legacy/archive/backup moi nhat/canh bao.
  * Them test export workbook Excel va test backup khong ghi de.
  * Khong noi module cham cong sang payroll/luong.
  * Khong sua logic nghiep vu, khong sua cong thuc, khong sua don gia, khong sua schema.

## v0.5a.11a-attendance-530100-stable-storage

* Moc: P5A.11a - On dinh du lieu cham cong 530100
* Ngay: 2026-06-09
* Commit: `chua commit`
* File chinh:
  * `webapp/repositories/attendance_530100_repository.py`
  * `webapp/services/attendance_530100_service.py`
  * `webapp/routers/attendance_530100.py`
  * `webapp/static/index.html`
  * `webapp/static/js/api.js`
  * `webapp/static/js/app.js`
  * `scripts/check_attendance_530100_data.ps1`
  * `docs/ATTENDANCE_530100_RUNBOOK.md`
  * `docs/RUNBOOK_LAN_OPERATION.md`
  * `README.md`
  * `.gitignore`
* Thay doi:
  * Chuyen storage cham cong 530100 tu `temp/` sang `data/app_data/attendance_530100/attendance_530100.json`.
  * Them soft migration tu file legacy neu storage moi chua ton tai.
  * Backup JSON truoc moi lan save, giu toi da 30 file.
  * Them trang thai thang `DRAFT`, `LOCKED`, `UNLOCKED` va lich su thao tac.
  * Them API status / lock / unlock / history cho module cham cong 530100.
  * Frontend attendance hien badge trang thai, cho khoa/mo khoa/xem lich su, va khoa chinh sua khi thang `LOCKED`.
  * Khong sua logic nghiep vu, khong sua cong thuc luong, khong sua don gia, khong sua schema.

## v0.5a.12c-office-name-unicode-fix

* Moc: P5A.12c - Sua triet de ten buu cuc Unicode trong warehouse meta.office
* Ngay: 2026-06-09
* Commit: `chua commit`
* File chinh:
  * `webapp/utils/office_names.py`
  * `webapp/offices.py`
  * `webapp/repositories/warehouse_repository.py`
  * `webapp/repositories/labor_repository.py`
  * `webapp/services/attendance_530100_service.py`
  * `scripts/rebuild_warehouse.py`
  * `scripts/fix_office_names_unicode.py`
  * `scripts/fix_office_names_unicode.ps1`
  * `scripts/check_office_names_encoding.py`
  * `scripts/check_office_names_encoding.ps1`
  * `tests/test_office_name_encoding.py`
  * `README.md`
  * `docs/RUNBOOK_LAN_OPERATION.md`
  * `CHANGELOG.md`
* Thay doi:
  * Xac dinh loi nam trong du lieu warehouse `meta.office.office_name`, khong phai do font va khong phai do frontend.
  * Them mapping ten buu cuc Unicode chuan theo `office_code`.
  * Them script sua nhanh du lieu hien tai trong `meta.office`.
  * Sua rebuild warehouse de khi ghi `meta.office` va cac frame co `office_code`/`office_name` thi luon ep ve ten chuan.
  * Chuan hoa cac response office metadata ve ten Unicode dung theo mapping.
  * Font `Times New Roman` giu nguyen.
  * Khong sua logic nghiep vu, khong sua cong thuc, khong sua luong, khong sua don gia, khong sua schema.
* Kiem tra:
  * `python -m pytest tests`: `108 passed, 2 warnings`
  * `python -c "import webapp.main; print('import ok')"`: OK
  * `.\.venv\Scripts\python.exe scripts\fix_office_names_unicode.py`: OK
  * `.\scripts\check_office_names_encoding.ps1`: `Office names Unicode: CLEAN`
  * `.\scripts\run_rebuild_warehouse_logged.ps1`: OK, `meta.office: 7 rows`, `ExitCode  : 0`
* Rui ro con lai:
  * Mot so chuoi mojibake giao dien/noi dung cu van con ton tai o cac phan text khac; mốc nay chi sua ten buu cuc theo mapping chuan.

## v0.5a.12b-times-new-roman-font-policy

* Moc: P5A.12b - Chuyen font chuan toan webapp sang Times New Roman
* Ngay: 2026-06-09
* Commit: `chua commit`
* File chinh:
  * `webapp/static/styles.css`
  * `webapp/static/index.html`
  * `tests/test_font_policy.py`
  * `README.md`
  * `docs/RUNBOOK_LAN_OPERATION.md`
  * `CHANGELOG.md`
* Thay doi:
  * Doi font chuan UI toan webapp tu `Arial` sang `Times New Roman`.
  * Giu mot bien font duy nhat: `--app-font-family: "Times New Roman", Times, serif;`.
  * Tiep tuc ep moi khai bao giao dien dung `font-family: var(--app-font-family)`.
  * Khong dung Google Fonts, CDN font hay file font rieng.
  * Cap nhat test policy de fail neu con `Arial`, `Roboto`, `Inter`, `Segoe UI` hoac `font-family` ngoai bien chuan.
  * Khong sua logic nghiep vu, khong sua cong thuc, khong sua luong, khong sua don gia, khong sua schema.
* Kiem tra:
  * `python -m pytest tests`: `103 passed, 2 warnings`
  * `python -c "import webapp.main; print('import ok')"`: OK
* Rui ro con lai:
  * Repo van con mot so chuoi mojibake cu trong giao dien; mốc nay khong xu ly encoding/noi dung.

## v0.5a.12-font-policy

* Moc: P5A.12 - Chuan hoa font chu toan webapp
* Ngay: 2026-06-09
* Commit: `chua commit`
* File chinh:
  * `webapp/static/index.html`
  * `webapp/static/khl.html`
  * `webapp/static/styles.css`
  * `webapp/static/app.js`
  * `tests/test_font_policy.py`
  * `README.md`
  * `docs/RUNBOOK_LAN_OPERATION.md`
  * `CHANGELOG.md`
* Thay doi:
  * Chuan hoa font giao dien ve duy nhat `Arial`.
  * Them CSS variable chuan `--app-font-family: Arial, sans-serif;`.
  * Loai bo Google Fonts khoi `index.html` va `khl.html`.
  * Chuyen cac khai bao `font-family` con lai sang `var(--app-font-family)`.
  * Bo sung test policy de chan `font-family` ngoai chuan va link font ben ngoai.
  * Khong sua logic nghiep vu, khong sua cong thuc, khong sua luong, khong sua don gia, khong sua schema.
* Kiem tra:
  * `python -m pytest tests`: `102 passed, 2 warnings`
  * `python -c "import webapp.main; print('import ok')"`: OK
* Rui ro con lai:
  * `webapp/static/app.js` la file frontend cu; da duoc chuan hoa font de khong vo test policy, nhung van nen tranh mo rong them logic o file nay.

## v0.5a.11-attendance-530100

* Moc: P5A.11 - Bieu cham cong KTC1 530100
* Ngay: 2026-06-09
* Commit: `chua commit`
* File chinh:
  * `webapp/repositories/attendance_530100_repository.py`
  * `webapp/services/attendance_530100_service.py`
  * `webapp/routers/attendance_530100.py`
  * `webapp/main.py`
  * `webapp/static/index.html`
  * `webapp/static/js/api.js`
  * `webapp/static/js/app.js`
  * `tests/test_attendance_530100_service.py`
  * `tests/test_smoke_routes.py`
  * `tests/test_app_imports.py`
  * `README.md`
  * `docs/RUNBOOK_LAN_OPERATION.md`
  * `CHANGELOG.md`
* Thay doi:
  * Them module `Chấm công KTC1 - 530100`, chi ap dung cho buu cuc `530100`.
  * Lay danh sach lao dong tu nguon lao dong hien co, khong viet trung logic doc lao dong.
  * Them 3 ca co dinh `CA1`, `CA2`, `CA3`.
  * Them 2 vai tro `CA_TRUONG` va `KTV`.
  * Them validation he so chat luong:
    * `CA_TRUONG`: toi da `1.2`
    * `KTV`: tu `0.7` den `1.0`
  * Them API:
    * `GET /api/attendance/530100/labor`
    * `GET /api/attendance/530100/template`
    * `GET /api/attendance/530100`
    * `POST /api/attendance/530100`
    * `GET /api/attendance/530100/export`
  * Du lieu cham cong duoc luu noi bo trong `temp/attendance_530100/attendance_530100.json`.
  * Khong sua logic tinh luong, khong sua don gia, khong sua schema warehouse.
* Kiem tra:
  * `python -m pytest tests`: `99 passed, 2 warnings`
  * `python -c "import webapp.main; print('import ok')"`: OK
* Rui ro con lai:
  * Chua co test giao dien trinh duyet cho man hinh cham cong.
  * Du lieu cham cong hien tai la storage JSON noi bo, chua co co che dong bo vao nghiep vu luong.

## v0.5a.9b-operations-health-log-parser-sync

* Moc: P5A.9b - Dong bo parser Health Check voi log rebuild/backup
* Ngay: 2026-06-09
* Commit: `chua commit`
* File chinh:
  * `webapp/services/operations_health_service.py`
  * `scripts/check_operations_health_cli.ps1`
  * `tests/test_operations_health_service.py`
  * `docs/RUNBOOK_LAN_OPERATION.md`
  * `README.md`
  * `CHANGELOG.md`
* Thay doi:
  * Sua parser Operations Health de doc dung log rebuild/backup moi nhat voi format thuc te `ExitCode  : 0`, `Status    : SUCCESS`, `FinishedAt: ...`, `Duration  : ...`.
  * Bo sung doc log an toan theo nhieu encoding, bao gom truong hop log UTF-16 co ky tu NUL.
  * Backup health uu tien nhan `SUCCESS` khi log `ExitCode  : 0` va backup co `warehouse_table_counts.json` status `SUCCESS`.
  * Khong bo auth khoi `/api/system/operations-health`.
  * Khong sua logic nghiep vu, khong sua cong thuc, khong sua luong, khong sua don gia, khong sua schema.
* Kiem tra:
  * `python -m pytest tests`: `95 passed, 1 warning`
  * `python -c "import webapp.main; print('import ok')"`: OK
  * `python -c "from webapp.services.operations_health_service import build_operations_health; print('health import ok')"`: OK
  * `powershell -ExecutionPolicy Bypass -File .\\scripts\\check_operations_health_cli.ps1`: OK, summary `Status: OK`
  * `powershell -ExecutionPolicy Bypass -File .\\scripts\\check_operations_health_cli.ps1 -Json`: OK, payload `status: OK`
* Rui ro con lai:
  * Neu format log van hanh thay doi tiep, parser health se can cap nhat theo format moi thay vi doan mo ta chung chung.

## v0.5a.9a-operations-health-cli

* Moc: P5A.9a - Script CLI kiem tra Operations Health
* Ngay: 2026-06-09
* Commit: `chua commit`
* File chinh:
  * `scripts/check_operations_health_cli.ps1`
  * `docs/RUNBOOK_LAN_OPERATION.md`
  * `README.md`
  * `tests/test_app_imports.py`
  * `CHANGELOG.md`
* Thay doi:
  * Them script `scripts/check_operations_health_cli.ps1` de admin kiem tra Operations Health tu PowerShell ma khong can HTTP login.
  * Script goi truc tiep `build_operations_health()`, ho tro `-Json`, tao log `logs/operations_health_cli_YYYYMMDD_HHMMSS.log`, va khong in secrets.
  * Khong bo auth khoi `/api/system/operations-health`.
  * Khong sua logic webapp, khong sua cong thuc, khong sua luong, khong sua don gia, khong sua schema.
* Kiem tra:
  * `python -m pytest tests`: `92 passed, 1 warning`
  * `python -c "import webapp.main; print('import ok')"`: OK
  * `python -c "from webapp.services.operations_health_service import build_operations_health; print('health import ok')"`: OK
* Rui ro con lai:
  * Script CLI van phu thuoc vao moi truong runtime Windows/warehouse thuc te; khi mot thanh phan khong doc duoc, service se tra `WARNING/UNKNOWN`.

## v0.5a.9-operations-health-check

* Moc: P5A.9 - Bo sung Health Check van hanh
* Ngay: 2026-06-09
* Commit: `chua commit`
* File chinh:
  * `webapp/services/operations_health_service.py`
  * `webapp/routers/system.py`
  * `webapp/static/index.html`
  * `webapp/static/js/api.js`
  * `webapp/static/js/app.js`
  * `tests/test_operations_health_service.py`
  * `tests/test_smoke_routes.py`
  * `docs/RUNBOOK_LAN_OPERATION.md`
  * `docs/WAREHOUSE_REBUILD_RUNBOOK.md`
  * `docs/OPERATIONAL_BACKUP_RUNBOOK.md`
  * `README.md`
  * `CHANGELOG.md`
* Thay doi:
  * Them endpoint `/api/system/operations-health` de tong hop runtime, warehouse, rebuild log, backup log, Task Scheduler va tools/filesystem.
  * Them giao dien `Health Check van hanh` trong tab `Trang thai du lieu`.
  * Endpoint/UI chi hien thi metadata an toan; khong tra ve secret, connection string day du hay noi dung `.env`.
  * Khong sua logic nghiep vu, khong sua cong thuc, khong sua luong, khong sua don gia, khong sua schema.
* Kiem tra:
  * `python -m pytest tests`: `91 passed, 1 warning`
  * `python -c "import webapp.main; print('import ok')"`: OK
  * `python -c "from webapp.services.operations_health_service import build_operations_health; print('health import ok')"`: OK
* Rui ro con lai:
  * Trang thai Task Scheduler va warehouse van phu thuoc may van hanh Windows/SQL thuc te; khi khong doc duoc se tra `WARNING/UNKNOWN` thay vi crash.

## v0.5a.8a-backup-warehouse-counts-fix

* Moc: P5A.8a - Sua loi tao `warehouse_table_counts.json`
* Ngay: 2026-06-09
* Commit: `chua commit`
* File chinh:
  * `scripts/run_backup_operational_logged.ps1`
  * `scripts/check_backup_operational_logs.ps1`
  * `docs/OPERATIONAL_BACKUP_RUNBOOK.md`
  * `docs/RUNBOOK_LAN_OPERATION.md`
  * `CHANGELOG.md`
* Thay doi:
  * Bo `python -c` inline phuc tap trong script backup operational va thay bang file Python tam `_warehouse_counts_export.py` trong thu muc backup timestamp.
  * Sua danh gia trang thai log backup: `FAILED` khi co `SyntaxError`/`POWERSHELL ERROR`/`ExitCode != 0`; `WARNING` khi backup file OK nhung warehouse counts co canh bao; `SUCCESS` khi tao duoc `warehouse_table_counts.json` va `ExitCode  : 0`.
  * Khong sua logic webapp, khong sua cong thuc, khong sua luong, khong sua don gia, khong sua schema.
* Kiem tra:
  * `python -m pytest tests`: OK
  * `python -c "import webapp.main; print('import ok')"`: OK
  * `python -c "import scripts.rebuild_warehouse; print('rebuild import ok')"`: OK
* Rui ro con lai:
  * Backup van phu thuoc warehouse runtime thuc te; script nay chi sua co che export counts va log status cho dung.

## v0.5a.8-operational-backup

* Moc: P5A.8 - Backup van hanh co log
* Ngay: 2026-06-09
* Commit: `chua commit`
* File chinh:
  * `scripts/run_backup_operational_logged.ps1`
  * `scripts/check_backup_operational_logs.ps1`
  * `scripts/register_backup_operational_task.ps1`
  * `scripts/unregister_backup_operational_task.ps1`
  * `scripts/check_backup_operational_task.ps1`
  * `.gitignore`
  * `docs/OPERATIONAL_BACKUP_RUNBOOK.md`
  * `docs/RUNBOOK_LAN_OPERATION.md`
  * `README.md`
  * `CHANGELOG.md`
  * `tests/test_app_imports.py`
* Thay doi:
  * Tao script backup operational co log, backup timestamp, manifest va co gang xuat `warehouse_table_counts.json` neu warehouse runtime san sang.
  * Tao script check log backup va script dang ky/kiem tra/go Scheduled Task `TTVH Operational Backup`.
  * Bo sung runbook backup va cap nhat README, runbook LAN, `.gitignore`.
  * Khong sua logic webapp, khong sua cong thuc, khong sua luong, khong sua don gia, khong sua schema.
* Kiem tra:
  * `python -m pytest tests`: OK
  * `python -c "import webapp.main; print('import ok')"`: OK
  * `python -c "import scripts.rebuild_warehouse; print('rebuild import ok')"`: OK
* Rui ro con lai:
  * Backup warehouse trong buoc nay uu tien metadata/counts an toan. Neu can `.bak` day du thi phai bo sung quy trinh DB backup rieng phu hop voi moi truong SQL Server.

## v0.5a.7a-rebuild-wrapper-stderr-fix

* Moc: P5A.7a - Sua wrapper rebuild coi Python warning/stderr la loi
* Ngay: 2026-06-09
* Commit: `chua commit`
* File chinh:
  * `scripts/run_rebuild_warehouse_logged.ps1`
  * `scripts/check_rebuild_warehouse_logs.ps1`
  * `scripts/rebuild_warehouse.py`
  * `docs/WAREHOUSE_REBUILD_RUNBOOK.md`
  * `docs/RUNBOOK_LAN_OPERATION.md`
  * `CHANGELOG.md`
* Thay doi:
  * Sua wrapper PowerShell de tam thoi dat `ErrorActionPreference=Continue` khi chay Python rebuild, redirect `2>&1`, ghi log va chi fail theo `LASTEXITCODE`.
  * Khong coi rieng `DeprecationWarning` hoac warning stderr la loi PowerShell.
  * Thay `datetime.utcnow()` bang `datetime.now(UTC)` de tranh warning deprecated ma khong doi logic rebuild.
  * Cap nhat script kiem tra log de khong danh dau `FAILED` chi vi warning.
  * Khong sua logic nghiep vu, khong sua cong thuc, khong sua luong, khong sua don gia, khong sua schema.
* Kiem tra:
  * `python -m pytest tests`: OK
  * `python -c "import webapp.main; print('import ok')"`: OK
  * `python -c "import scripts.rebuild_warehouse; print('rebuild import ok')"`: OK
* Rui ro con lai:
  * Rebuild that van phu thuoc SQL runtime, file nguon va quyen ghi `logs`; wrapper nay chi xu ly dung warning/stderr va ghi log ro hon.

## v0.5a.7-rebuild-automation

* Moc: P5A.7 - Tu dong hoa rebuild warehouse va ghi log
* Ngay: 2026-06-08
* Commit: `chua commit`
* File chinh:
  * `scripts/run_rebuild_warehouse_logged.ps1`
  * `scripts/check_rebuild_warehouse_logs.ps1`
  * `scripts/register_rebuild_warehouse_task.ps1`
  * `scripts/unregister_rebuild_warehouse_task.ps1`
  * `scripts/check_rebuild_warehouse_task.ps1`
  * `docs/RUNBOOK_LAN_OPERATION.md`
  * `docs/WAREHOUSE_REBUILD_RUNBOOK.md`
  * `README.md`
  * `CHANGELOG.md`
  * `tests/test_app_imports.py`
* Thay doi:
  * Tao script rebuild warehouse co log timestamp, ghi thong tin bat dau/ket thuc/exit code/thoi luong va redirect stdout/stderr vao log.
  * Tao script kiem tra log rebuild, script dang ky/kiem tra/go Scheduled Task `TTVH Rebuild Warehouse`.
  * Bo sung runbook rebuild warehouse va cap nhat runbook van hanh LAN.
  * Khong sua logic webapp, khong sua cong thuc, khong sua luong, khong sua don gia, khong sua schema.
* Kiem tra:
  * `python -m pytest tests`: OK
  * `python -c "import webapp.main; print('import ok')"`: OK
  * `python -c "import scripts.rebuild_warehouse; print('rebuild import ok')"`: OK
* Rui ro con lai:
  * Script rebuild va task rebuild van phu thuoc moi truong Windows, quyen ghi thu muc `logs`, SQL runtime va cong cu `sqlcmd`/`bcp`.

## v0.5a.5b-lan-run-script-erroraction-fix

* Moc: P5A.5b - Sua ErrorActionPreference khi chay uvicorn
* Ngay: 2026-06-08
* Commit: `chua commit`
* File chinh:
  * `scripts/run_webapp_lan.ps1`
  * `docs/RUNBOOK_LAN_OPERATION.md`
  * `CHANGELOG.md`
* Thay doi:
  * Luu va khoi phuc `ErrorActionPreference` quanh lenh chay `uvicorn`.
  * Dat tam thoi `ErrorActionPreference=Continue` de log `stderr` cua `uvicorn` khong lam script dung som.
  * Giu redirect `2>&1` va stream log qua `Write-Host`.
  * Chi thoat theo `LASTEXITCODE` neu `uvicorn` that su ket thuc voi ma loi.
  * Khong sua logic webapp, khong sua cong thuc, khong sua don gia, khong sua schema.
* Kiem tra:
  * `python -m pytest tests`: OK
  * `python -c "import webapp.main; print('import ok')"`: OK
* Rui ro con lai:
  * Log `uvicorn` van la log console runtime; neu can log quay vong thi phai bo sung co che log rieng.

## v0.5a.6-task-scheduler

* Moc: P5A.6 - Tu dong chay webapp LAN bang Task Scheduler
* Ngay: 2026-06-08
* Commit: `chua commit`
* File chinh:
  * `scripts/register_webapp_lan_task.ps1`
  * `scripts/unregister_webapp_lan_task.ps1`
  * `scripts/check_webapp_lan_task.ps1`
  * `docs/RUNBOOK_LAN_OPERATION.md`
  * `docs/TASK_SCHEDULER_GUIDE.md`
  * `CHANGELOG.md`
* Thay doi:
  * Bo sung script dang ky Scheduled Task `TTVH WebApp LAN` chay `scripts/run_webapp_lan.ps1` tai luc dang nhap Windows.
  * Bo sung script kiem tra task, state, `LastRunTime`, `LastTaskResult` va tinh trang listen port `8501`.
  * Bo sung script go task, co che do hoi xac nhan hoac `-Force`.
  * Cap nhat runbook va them guide rieng cho Task Scheduler.
  * Khong sua logic webapp, khong sua cong thuc, khong sua don gia, khong sua schema.
* Kiem tra:
  * `python -m pytest tests`: OK
  * `python -c "import webapp.main; print('import ok')"`: OK
* Rui ro con lai:
  * Van phu thuoc quyen Windows, Execution Policy va tai khoan dang nhap cua may van hanh.

## v0.5a.5a-lan-run-script-log-fix

* Moc: P5A.5a - Sua log uvicorn trong script LAN
* Ngay: 2026-06-08
* Commit: `chua commit`
* File chinh:
  * `scripts/run_webapp_lan.ps1`
  * `docs/RUNBOOK_LAN_OPERATION.md`
  * `CHANGELOG.md`
* Thay doi:
  * Redirect `stderr` cua `uvicorn` sang `stdout` bang `2>&1` trong script chay LAN.
  * In log qua `Write-Host` de PowerShell khong hien log `INFO` cua `uvicorn` duoi dang `NativeCommandError`.
  * Khong sua logic webapp, khong sua cong thuc, khong sua don gia, khong sua schema.
* Kiem tra:
  * `python -m pytest tests`: OK
  * `python -c "import webapp.main; print('import ok')"`: OK
* Rui ro con lai:
  * Log `uvicorn` van la log console runtime, khong phai file log quay vong.

## v0.5a.5-lan-run-script

* Moc: P5A.5 - Tao script chay webapp LAN
* Ngay: 2026-06-08
* Commit: `chua commit`
* File chinh:
  * `scripts/run_webapp_lan.ps1`
  * `scripts/stop_webapp_port_8501.ps1`
  * `docs/RUNBOOK_LAN_OPERATION.md`
  * `CHANGELOG.md`
* Thay doi:
  * Bo sung script chay LAN bang `uvicorn` voi host uu tien `0.0.0.0` va port doc tu `.env` neu co, mac dinh `8501`.
  * Bo sung script dung process dang listen port `8501`, co che do hoi xac nhan hoac `-Force`.
  * Cap nhat runbook de van hanh bang script thay vi go command thu cong.
  * Chi bo sung script va tai lieu, khong sua logic nghiep vu, khong sua cong thuc, khong sua don gia, khong sua schema.
* Kiem tra:
  * `python -m pytest tests`: OK
  * `python -c "import webapp.main; print('import ok')"`: OK
* Rui ro con lai:
  * Script van phu thuoc PowerShell va quyen firewall/port cua Windows host.

## v0.5a.4-lan-acceptance-closeout

* Moc: P5A.4 - Chot nghiem thu chay LAN
* Ngay: 2026-06-08
* Commit: `chua commit`
* File chinh:
  * `docs/LAN_ACCEPTANCE_RESULT.md`
  * `docs/RUNBOOK_LAN_OPERATION.md`
  * `docs/LAN_DEPLOYMENT_GUIDE.md`
  * `README.md`
  * `CHANGELOG.md`
* Thay doi:
  * Chot bien ban nghiem thu LAN voi local URL `http://127.0.0.1:8501/` va LAN URL `http://10.47.33.10:8501/`.
  * Ghi nhan app da bind `0.0.0.0:8501`, firewall rule `TTVH WebApp 8501` da cau hinh va warehouse rebuild da OK.
  * Bo sung runbook van hanh LAN va guide trien khai LAN noi bo.
  * Chi cap nhat tai lieu, khong sua logic, khong sua cong thuc, khong sua don gia, khong sua schema.
* Kiem tra:
  * `python -m pytest tests`: OK
  * `python -c "import webapp.main; print('import ok')"`: OK
* Rui ro con lai:
  * Van hanh LAN van can quy trinh backup `.env`, backup warehouse va tai khoan SQL rieng cho app.

## v0.5a.2j-operations-capability-metadata

* Moc: P5A.2j - Dong bo capability metadata operations
* Ngay: 2026-06-08
* Commit: `chua commit`
* File chinh:
  * `webapp/services/availability.py`
  * `webapp/services/dashboard_service.py`
  * `webapp/static/js/app.js`
  * `tests/test_dashboard_service.py`
  * `CHANGELOG.md`
* Thay doi:
  * Bo sung `process_status` va `process_messages` khong breaking cho `/api/filters`.
  * Giu nguyen field cu `processes` dang bool de frontend cu va code cu khong vo.
  * Metadata operations gio phan biet `available`, `empty`, `unsupported` theo du lieu thuc te.
  * Frontend dung metadata moi de hien thi chip trang thai ro hon, nhung khong dung metadata de chan tab operations.
  * Khong sua cong thuc tinh luong, khong sua don gia, khong sua schema.
* Kiem tra:
  * `python -m py_compile webapp/main.py`: OK
  * `python -c "import webapp.main; print('import ok')"`: OK
  * `python -m pytest tests`: OK
  * Smoke route: `/api/filters`, `/api/transport`, `/api/collection`, `/api/delivery` khi chua dang nhap tra `401`.
* Rui ro con lai:
  * Metadata `available/empty` van dua tren thang du lieu sau loc office. Neu alias nghiep vu thay doi, trang thai co the doi theo cho du du lieu thuc te chua doi.

## v0.5a.2i-transport-tab-open-fix

* Moc: P5A.2i - Sua loi tab Van chuyen khong mo duoc
* Ngay: 2026-06-08
* Commit: `chua commit`
* File chinh:
  * `webapp/static/js/app.js`
  * `tests/test_operations_service.py`
  * `CHANGELOG.md`
* Thay doi:
  * Frontend khong con chan cung viec mo tab `transport`, `collection`, `delivery` chi vi metadata capability tam thoi chua khop.
  * Khi nguoi dung mo cac tab nay, UI van goi API backend de nhan du lieu that hoac warning/empty-state ro rang.
  * Bo sung test shape co du lieu cho `build_transport()` trong warehouse mode.
  * Khong doi response JSON breaking, khong sua cong thuc tinh luong, khong sua don gia, khong sua schema.
* Kiem tra:
  * `python -m py_compile webapp/main.py`: OK
  * `python -c "import webapp.main; print('import ok')"`: OK
  * `python -m pytest tests`: OK
  * Smoke route: `/api/transport` khi chua dang nhap tra `401`, khong phai `404`.
* Rui ro con lai:
  * Neu capability metadata va alias van chua khop nghiep vu, tab se mo duoc nhung co the hien warning/empty-state thay vi so lieu.

## v0.5a.2h-transport-donvi-aliases

* Moc: P5A.2h - Bo sung alias van chuyen theo DonVi thuc te
* Ngay: 2026-06-08
* Commit: `chua commit`
* File chinh:
  * `webapp/offices.py`
  * `tests/test_transport_repository.py`
  * `CHANGELOG.md`
* Thay doi:
  * Bo sung `transport_aliases` chac chan theo DonVi thuc te trong warehouse.
  * Them `TT KTVC` cho `530100`.
  * Them `BĐ Hương Thủy` cho `536250`.
  * Them `BĐ Phú Lộc` cho `537220`.
  * Them `BĐ Phong Điền` va `BĐ KV HTA-QĐN` cho `535470`.
  * Khong gan `BĐ TT TH-PX` vi chua co can cu nghiep vu chac chan.
  * Khong sua cong thuc tinh luong, khong sua don gia, khong sua schema.
* Kiem tra:
  * `python -m py_compile webapp/main.py`: OK
  * `python -c "import webapp.main; print('import ok')"`: OK
  * `python -m pytest tests`: OK
* Rui ro con lai:
  * `BĐ TT TH-PX` van can xac nhan nghiep vu truoc khi gan vao BCVH cu the.

## v0.5a.2g-labor-ward-commune-mapping

* Moc: P5A.2g - Bo sung mapping lao dong phuong/xa
* Ngay: 2026-06-08
* Commit: `chua commit`
* File chinh:
  * `webapp/offices.py`
  * `tests/test_labor_service.py`
  * `CHANGELOG.md`
* Thay doi:
  * Bo sung `labor_aliases` chac chan de gom lao dong cap phuong/xa ve BCVH quan ly.
  * Them alias `TRUNG TAM VAN HANH` ve `530100`.
  * Them alias `Phuong Huong Thuy`, `Phuong Phu Bai`, `Xa Binh Dien` ve `536250`.
  * Them alias `Xa A Luoi 3` ve `535790`.
  * Them alias `Xa Phu Loc` ve `537220`.
  * Khong tu gan cung `Xa Khe Tre`, `Xa Nam Dong`, `Xa Dan Dien`, `Xa Phu Ho`, `Xa Phu Vang`, `Xa Phu Vinh` vi chua du can cu quan ly.
  * Khong sua cong thuc tinh luong, khong sua don gia, khong sua schema.
* Kiem tra:
  * `python -m py_compile webapp/main.py`: OK
  * `python -c "import webapp.main; print('import ok')"`: OK
  * `python -m pytest tests`: OK
* Rui ro con lai:
  * Cac nhom xa chua xac dinh BCVH quan ly van giu UNMAPPED cho den khi co xac nhan nghiep vu.

## v0.5a.2f-labor-office-mapping

* Moc: P5A.2f - Sua mapping danh muc lao dong theo BCVH
* Ngay: 2026-06-05
* Commit: `chua commit`
* File chinh:
  * `webapp/offices.py`
  * `webapp/services/labor_service.py`
  * `tests/test_labor_service.py`
  * `CHANGELOG.md`
* Thay doi:
  * Bo sung `labor_aliases` rieng cho cac BCVH de map danh muc lao dong theo ten buu cuc van hanh.
  * `labor_office_aliases()` lay them alias lao dong ben canh `name`, `collection_aliases`, `transport_aliases`.
  * Bo sung test map Unicode cho Thuận Hóa, Hương Trà, A Lưới, Hương Thủy, Thuận An, Phú Lộc va KTC1.
  * Khong sua cong thuc tinh luong, khong sua don gia, khong sua schema.
* Kiem tra:
  * `python -m py_compile webapp/main.py`: OK
  * `python -c "import webapp.main; print('import ok')"`: OK
  * `python -m pytest tests`: OK
* Rui ro con lai:
  * Neu file lao dong phat sinh them bien the mojibake moi ngoai tap alias hien co thi can bo sung tiep alias hoac them lop sua chuoi hep hon.

## v0.5a.2d-rebuild-warehouse-import-fix

* Moc: P5A.2d - Sua import rebuild_warehouse sau refactor P4
* Ngay: 2026-06-05
* Commit: `chua commit`
* File chinh:
  * `scripts/rebuild_warehouse.py`
  * `tests/test_app_imports.py`
  * `CHANGELOG.md`
* Thay doi:
  * Bo cac import cu tu `webapp.main` trong `scripts/rebuild_warehouse.py` va chuyen sang import truc tiep tu `offices`, `repositories`, `services` sau refactor P4.
  * Them test import `scripts.rebuild_warehouse` de chan tai phat loi wiring import.
  * Chi sua import/wiring; khong sua logic rebuild, khong sua schema warehouse, khong sua cong thuc tinh luong, khong sua don gia.
* Kiem tra:
  * `python -m py_compile scripts/rebuild_warehouse.py`: OK
  * `python -c "import scripts.rebuild_warehouse; print('import ok')"`: OK
  * `python -m py_compile webapp/main.py`: OK
  * `python -c "import webapp.main; print('import ok')"`: OK
  * `python -m pytest tests`: OK
* Rui ro con lai:
  * Script van phu thuoc vao business logic/service da tach; neu doi ten ham o service/repository thi can cap nhat import truc tiep thay vi quay lai alias trong `webapp.main`.

## v0.5a.2a-operations-empty-diagnostics

* Moc: P5A.2a - Cai thien chan doan du lieu rong operations/KHL
* Ngay: 2026-06-05
* Commit: `1240ba8` Improve empty-data diagnostics for operations and KHL
* File chinh:
  * `webapp/services/operations_service.py`
  * `webapp/services/khl_service.py`
  * `webapp/repositories/transport_repository.py`
  * `webapp/repositories/collection_repository.py`
  * `webapp/repositories/delivery_repository.py`
  * `webapp/static/js/app.js`
  * `webapp/static/khl.js`
  * `tests/test_operations_service.py`
  * `tests/test_khl_service.py`
* Thay doi:
  * Bo sung `diagnostics` an toan cho payload rong cua Vận chuyển, Thu gom va Phat de phan biet file nguon rong, warehouse rong, thang khong co du lieu hoac du lieu bi loc het theo office alias.
  * Chuan hoa them truong `source` cho raw repository cua transport, collection va delivery.
  * Frontend hien canh bao ro hon khi module Vận chuyển, Thu gom, Phat va KHL khong co du lieu, thay vi de man hinh trong.
  * Khong doi response JSON chinh; chi bo sung truong/ warning theo huong tuong thich nguoc.
  * Khong sua cong thuc tinh luong, khong sua don gia.
* Kiem tra:
  * `python -m py_compile webapp/main.py`: OK
  * `python -c "import webapp.main; print('import ok')"`: OK
  * `python -m pytest tests`: 79 passed, 1 warning
* Rui ro con lai:
  * Mot so warning van phu thuoc vao alias office cau hinh dung; neu alias chua day du thi chan doan se bao `office_alias_filtered_out`.
  * Chua bo sung smoke UI tu dong, nen phan hien thi canh bao tren frontend dang duoc bao ve bang test backend va review code.

## v0.4.17-architecture-checkpoint

* Moc: P4.17 - Checkpoint kien truc sau khi bo dependency registration
* Ngay: 2026-06-05
* Commit: `chua commit`
* File chinh:
  * `CHANGELOG.md`
  * `docs/MAIN_REMAINING_DEPENDENCIES.md`
  * `docs/ARCHITECTURE_CURRENT.md`
* Thay doi:
  * Ghi nhan rang `system.py`, `dashboard_service.py`, `operations_service.py`, `wages_service.py` va `report_service.py` khong con registration lon.
  * Cap nhat lai dependency con lai trong `main.py` theo huong alias tuong thich va business core chua tach sau.
  * Bo sung tai lieu `ARCHITECTURE_CURRENT.md` mo ta routers, services, repositories, utils va luong du lieu hien tai.
  * Khong doi response JSON, khong sua cong thuc tinh luong, khong sua don gia.
* Kiem tra:
  * `python -m pytest tests`: 77 passed, 1 warning
  * `python -c "import webapp.main; print('import ok')"`: OK
* Rui ro con lai:
  * Payroll/report core van tap trung o service va chua co bo test nghiep vu that de refactor sau hon.
  * Alias tuong thich trong `main.py` van can giu de tranh vo script/runtime cu.

## v0.4.16-report-service-no-registration

* Moc: P4.16 - Bo report_service dependency registration
* Ngay: 2026-06-05
* Commit: `6139db1` Remove report service dependency registration
* File chinh:
  * `webapp/services/report_service.py`
  * `webapp/main.py`
  * `tests/test_report_service.py`
  * `docs/MAIN_REMAINING_DEPENDENCIES.md`
* Thay doi:
  * `report_service` import truc tiep `build_payroll_board` va `build_payroll_v2` tu `webapp.services.wages_service`.
  * Bo hoan toan `register_report_service_dependencies(...)` va wiring tu `main.py`.
  * Giu nguyen `VALID_REPORT_KINDS`, filename va media type cua report.
  * Khong doi response JSON, khong sua cong thuc tinh luong, khong sua don gia.
* Kiem tra:
  * `python -m py_compile webapp/main.py`: OK
  * `python -m py_compile webapp/services/report_service.py`: OK
  * `python -m py_compile webapp/services/wages_service.py`: OK
  * `python -c "import webapp.main; print('import ok')"`: OK
  * `python -m pytest tests`: 77 passed, 1 warning
* Rui ro con lai:
  * Wiring chinh da gon, nhung payroll/report core van la cum nghiep vu nhay cam chua tach sau hon.

## v0.4.15-system-status-service

* Moc: P4.15 - Tach system business service
* Ngay: 2026-06-05
* Commit: `991622d` Extract system status service
* File chinh:
  * `webapp/services/system_status_service.py`
  * `webapp/routers/system.py`
  * `webapp/main.py`
  * `tests/test_system_status_service.py`
  * `docs/MAIN_REMAINING_DEPENDENCIES.md`
* Thay doi:
  * Tach `build_system_info` va `build_data_status` khoi `webapp/main.py` sang `webapp/services/system_status_service.py`.
  * `webapp/routers/system.py` import truc tiep system business helper tu service moi va bo hoan toan `register_system_dependencies(...)`.
  * `webapp/main.py` chi giu alias mong de tranh vo import cu.
  * Khong doi response JSON, khong sua cong thuc tinh luong, khong sua don gia.
* Kiem tra:
  * `python -m py_compile webapp/main.py`: OK
  * `python -m py_compile webapp/services/system_status_service.py`: OK
  * `python -m py_compile webapp/routers/system.py`: OK
  * `python -c "import webapp.main; print('import ok')"`: OK
  * `python -m pytest tests`: 75 passed, 1 warning
  * Smoke local: `/` 200, `/api/health` 200, `/api/health/config` 200, `/api/health/files` 200, `/api/health/warehouse` 200, `/api/session` 401, `/api/data-status` 401.
* Rui ro con lai:
  * `report_service` van con registration cho `build_payroll_board` va `build_payroll_v2`.
  * Payroll/report core van la cum nhay cam chua tach tiep.

## v0.4.14-delivery-business-service

* Moc: P4.14 - Tach delivery business service
* Ngay: 2026-06-05
* Commit: `bb2c023` Extract delivery business service
* File chinh:
  * `webapp/services/delivery_service.py`
  * `webapp/services/operations_service.py`
  * `webapp/main.py`
  * `tests/test_delivery_service.py`
  * `tests/test_operations_service.py`
  * `docs/MAIN_REMAINING_DEPENDENCIES.md`
* Thay doi:
  * Tach `build_delivery_sql` khoi `webapp/main.py` sang `webapp/services/delivery_service.py`.
  * `operations_service` import truc tiep `build_delivery_sql` tu service moi va bo han `register_operations_service_dependencies(...)`.
  * `main.py` giu alias tuong thich cho `build_delivery_sql`.
  * Khong doi response JSON, khong sua cong thuc tinh luong, khong sua don gia.
* Kiem tra:
  * `python -m py_compile webapp/main.py`: OK
  * `python -m py_compile webapp/services/delivery_service.py`: OK
  * `python -m py_compile webapp/services/operations_service.py`: OK
  * `python -c "import webapp.main; print('import ok')"`: OK
  * `python -m pytest tests`: 72 passed, 1 warning
  * Smoke local: `/` 200, `/api/health` 200, `/api/session` 401, `/api/delivery` 401, `/api/wages` 401, `/api/downloads` 401.
* Rui ro con lai:
  * `report_service` van con registration cho `build_payroll_board` va `build_payroll_v2`.
  * `main.py` van con `build_system_info` va `build_data_status` la callback business-level cho system router.

## v0.4.13-dashboard-window-repository

* Moc: P4.13 - Tach dashboard window repository
* Ngay: 2026-06-05
* Commit: `a17f144` Extract dashboard window repository
* File chinh:
  * `webapp/repositories/dashboard_window_repository.py`
  * `webapp/main.py`
  * `webapp/services/dashboard_service.py`
  * `tests/test_dashboard_window_repository.py`
  * `tests/test_dashboard_service.py`
  * `docs/MAIN_REMAINING_DEPENDENCIES.md`
* Thay doi:
  * Tach `fetch_item_detail_window` va `fetch_transit_service_window` sang repository rieng de phuc vu dashboard/today window-query.
  * `dashboard_service` import truc tiep helper window tu repository moi va bo han `register_dashboard_service_dependencies(...)`.
  * `main.py` giu alias tuong thich cho `fetch_item_detail_window` va `fetch_transit_service_window`.
  * Khong doi response JSON, khong sua cong thuc tinh luong, khong sua don gia.
* Kiem tra:
  * `python -m py_compile webapp/main.py`: OK
  * `python -m py_compile webapp/services/dashboard_service.py`: OK
  * `python -m py_compile webapp/repositories/dashboard_window_repository.py`: OK
  * `python -c "import webapp.main; print('import ok')"`: OK
  * `python -m pytest tests`: 69 passed, 1 warning
  * Smoke local: `/` 200, `/api/health` 200, `/api/session` 401, `/api/filters` 401, `/api/overview` 401, `/api/wages` 401, `/api/downloads` 401.
* Rui ro con lai:
  * `report_service` van con registration cho `build_payroll_board` va `build_payroll_v2`.
  * `operations_service` van con registration cho `build_delivery_sql`.

## v0.4.12-filter-date-shift-service

* Moc: P4.12 - Tach filter/date/shift service
* Ngay: 2026-06-05
* Commit: `cb85472` Extract filter date shift service
* File chinh:
  * `webapp/services/filter_date_service.py`
  * `webapp/main.py`
  * `webapp/services/dashboard_service.py`
  * `webapp/services/wages_service.py`
  * `webapp/services/report_service.py`
  * `webapp/services/operations_service.py`
  * `webapp/repositories/production_repository.py`
  * `webapp/repositories/metadata_repository.py`
  * `scripts/rebuild_warehouse.py`
  * `tests/test_filter_date_service.py`
  * `docs/MAIN_REMAINING_DEPENDENCIES.md`
* Thay doi:
  * Tach `CURRENT_DATE`, `CURRENT_YEAR`, `SHIFT_LABELS`, `SHIFT_ORDER`, `normalize_month`, `normalize_shift`, `month_label`, `month_window`, `analysis_window`, `apply_filters` sang `webapp/services/filter_date_service.py`.
  * `wages_service` bo hoan toan dependency registration va import truc tiep helper filter/date/shift.
  * `dashboard_service`, `report_service`, `operations_service` giam them registration va import truc tiep helper chung tu service moi.
  * `production_repository`, `metadata_repository` va `scripts/rebuild_warehouse.py` dung lai helper/constant tu service moi de giam lap lai logic.
  * Khong doi response JSON, khong sua cong thuc tinh luong, khong sua don gia.
* Kiem tra:
  * `python -m py_compile webapp/main.py`: OK
  * `python -m py_compile webapp/services/filter_date_service.py`: OK
  * `python -c "import webapp.main; print('import ok')"`: OK
  * `python -m pytest tests`: 66 passed, 1 warning
  * Smoke local: `/` 200, `/api/health` 200, `/api/session` 401, `/api/filters` 401, `/api/overview` 401, `/api/wages` 401, `/api/downloads` 401.
* Rui ro con lai:
  * `dashboard_service` van con registration cho `fetch_item_detail_window` va `fetch_transit_service_window`.
  * `report_service` van con registration cho `build_payroll_board` va `build_payroll_v2`.
  * `operations_service` van con registration cho `build_delivery_sql`.

## v0.4.11-reduce-dependency-registration

* Moc: P4.11 - Giam dependency registration
* Ngay: 2026-06-05
* Commit: `901fd1e` Reduce dependency registration
* File chinh:
  * `webapp/main.py`
  * `webapp/services/availability.py`
  * `webapp/services/dashboard_service.py`
  * `webapp/services/operations_service.py`
  * `webapp/services/report_service.py`
  * `webapp/services/wages_service.py`
  * `webapp/repositories/transport_repository.py`
  * `webapp/repositories/collection_repository.py`
  * `webapp/repositories/delivery_repository.py`
  * `webapp/routers/system.py`
  * `docs/MAIN_REMAINING_DEPENDENCIES.md`
* Thay doi:
  * Bo hoan toan registration cua `availability` va repository `transport/collection/delivery`.
  * Giam registration cua `system`, `dashboard_service`, `operations_service`, `report_service`, `wages_service`.
  * Chuyen them dependency sang import truc tiep tu module da tach: pricing, production, metadata, labor, transport rates, utility helpers.
  * Giu alias/wiring can thiet trong `main.py` de tranh vo import cu va giu tuong thich voi script/runtime hien tai.
  * Khong doi response JSON, khong sua cong thuc tinh luong, khong sua don gia.
* Kiem tra:
  * `python -m py_compile webapp/main.py`: OK
  * `python -c "import webapp.main; print('import ok')"`: OK
  * `python -m pytest tests`: 61 passed, 1 warning
  * Smoke local: `/` 200, `/api/health` 200, `/api/session` 401, `/api/transport` 401, `/api/collection` 401, `/api/delivery` 401, `/api/labor-directory` 401, `/api/wages` 401, `/api/downloads` 401.
* Rui ro con lai:
  * `report_service`, `dashboard_service`, `operations_service`, `wages_service` van con mot so registration business-level de tranh vong import va khong dong vao cong thuc.
  * `main.py` van giu mot phan helper chung ve filter/date/shift labels va payroll builders.

## v0.4.10-labor-repository

* Moc: P4.10 - Tach labor repository
* Ngay: 2026-06-05
* Commit: `0e511e0` Extract labor repository
* File chinh:
  * `webapp/repositories/labor_repository.py`
  * `webapp/services/labor_service.py`
  * `tests/test_labor_repository.py`
* Thay doi:
  * Tach phan data access labor sang repository rieng: query `meta.labor_directory`, doc file labor va cache payload labor.
  * `labor_service.py` giu logic normalize, office alias, process guess va crosswalk; `cached_labor_directory()` tro thanh wrapper goi repository.
  * Khong doc du lieu that, khong doi cong thuc, khong doi don gia, khong doi response JSON.
* Kiem tra:
  * `python -m py_compile webapp/main.py`: OK
  * `python -m py_compile webapp/services/labor_service.py`: OK
  * `python -m py_compile webapp/repositories/labor_repository.py`: OK
  * `python -c "import webapp.main; print('import ok')"`: OK
  * `python -m pytest tests`: 61 passed, 1 warning
  * Smoke local: `/` 200, `/api/health` 200, `/api/session` 401, `/api/labor-directory` 401, `/api/transport` 401, `/api/delivery` 401, `/api/wages` 401.
* Rui ro con lai:
  * `labor_repository.cached_labor_directory()` van nhan callback logic tu service de tranh vong import; neu muon giam tiep coupling thi buoc sau nen tach schema/helper dung chung cho labor.
  * `scripts/rebuild_warehouse.py` van di qua `labor_service.cached_labor_directory()` de giu tuong thich.
## v0.4.9-shift-allocation-service

* Moc: P4.9 - Tach KTC1 shift allocation service
* Ngay: 2026-06-05
* Commit: `9793f02` Extract KTC1 shift allocation service
* File chinh:
  * `webapp/services/shift_allocation_service.py`
  * `webapp/main.py`
  * `webapp/services/wages_service.py`
  * `tests/test_shift_allocation_service.py`
  * `tests/test_wages_baseline.py`
* Thay doi:
  * Tach `read_ktc1_shift_schedule` va `allocate_office_wage_by_shift_schedule` sang service rieng.
  * `wages_service.py` import truc tiep 2 helper KTC1 va bo dependency registration tu `main.py`.
  * `main.py` import alias de giu tuong thich cho cac module con tham chieu `webapp.main`.
  * Khong doc du lieu that, khong doi cong thuc, khong doi don gia, khong doi response JSON.
* Kiem tra:
  * `python -m py_compile webapp/main.py`: OK
  * `python -m py_compile webapp/services/shift_allocation_service.py`: OK
  * `python -m py_compile webapp/services/wages_service.py`: OK
  * `python -c "import webapp.main; print('import ok')"`: OK
  * `python -m pytest tests`: 59 passed, 1 warning
  * Smoke local: `/` 200, `/api/health` 200, `/api/session` 401, `/api/wages` 401, `/api/labor-directory` 401.
* Rui ro con lai:
  * `shift_allocation_service` van dung `labor_service` va `BUSINESS_OFFICES` truc tiep; neu muon giam tiep coupling thi buoc sau nen tach repository roster/office metadata sau.
  * Logic KTC1 van co rang buoc thang 03/2026 theo nghiep vu hien tai, chua tong quat hoa.
## v0.4.8-labor-service

* Moc: P4.8 - Tach labor service
* Ngay: 2026-06-04
* Commit: `4b66bcf` Extract labor service
* File chinh:
  * `webapp/services/labor_service.py`
  * `webapp/main.py`
  * `webapp/repositories/transport_repository.py`
  * `webapp/repositories/collection_repository.py`
  * `webapp/repositories/delivery_repository.py`
  * `webapp/services/operations_service.py`
  * `webapp/services/wages_service.py`
  * `scripts/rebuild_warehouse.py`
  * `tests/test_labor_service.py`
* Thay doi:
  * Tach `cached_labor_directory`, `normalize_hrm_code`, `normalize_postman_code`, `labor_employee_key`, `guess_labor_process`, `resolve_business_office_by_name`, `apply_labor_identity_crosswalk`, `apply_labor_identity_crosswalk_to_transport` sang labor service rieng.
  * Giam dependency registration labor tu `main.py` cho transport, delivery, collection, operations service va wages service.
  * `scripts/rebuild_warehouse.py` dung import labor helper truc tiep tu service moi.
  * Khong doc du lieu that, khong doi cong thuc, khong doi don gia, khong doi response JSON.
* Kiem tra:
  * `python -m py_compile webapp/main.py`: OK
  * `python -m py_compile webapp/services/labor_service.py`: OK
  * `python -c "import webapp.main; print('import ok')"`: OK
  * `python -m pytest tests`: 57 passed, 1 warning
  * Smoke local: `/` 200, `/api/health` 200, `/api/session` 401, `/api/labor-directory` 401, `/api/transport` 401, `/api/delivery` 401, `/api/wages` 401.
* Rui ro con lai:
  * `read_ktc1_shift_schedule` va `allocate_office_wage_by_shift_schedule` van o `main.py` vi con gan chat voi wage allocation theo ca.
  * Labor service van dung `warehouse_ready/run_local_sql` de doc `meta.labor_directory`; chua tach sang repository rieng.
## v0.4.7-pricing-service

* Moc: P4.7 - Tach pricing service
* Ngay: 2026-06-04
* Commit: `0c33276` Extract pricing service
* File chinh:
  * `webapp/services/pricing_service.py`
  * `webapp/main.py`
  * `tests/test_pricing_service.py`
* Thay doi:
  * Tach `cached_pricing` va `pricing_for_office` sang service rieng.
  * Tai su dung parser thu gom tu `collection_repository` de tranh nhan doi logic pricing thu gom.
  * `main.py` import lai helper pricing tu service moi de giu tuong thich cho wages, collection repository va script rebuild.
  * Khong doc du lieu that, khong doi don gia, khong doi cong thuc, khong doi response JSON.
* Kiem tra:
  * `python -m py_compile webapp/main.py`: OK
  * `python -m py_compile webapp/services/pricing_service.py`: OK
  * `python -c "import webapp.main; print('import ok')"`: OK
  * `python -m pytest tests`: 54 passed, 1 warning
  * Smoke local: `/` 200, `/api/health` 200, `/api/session` 401, `/api/collection` 401, `/api/wages` 401, `/api/downloads` 401.
* Rui ro con lai:
  * `pricing_service` van phu thuoc parser `parse_collection_pricing_sheet` tu `collection_repository`.
  * Labor loader va mot so helper nghiep vu khac van con o `main.py`.

## v0.4.6.3-delivery-raw-repository

* Moc: P4.6.3 - Tach delivery raw repository
* Ngay: 2026-06-04
* Commit: `cda91d6` Extract delivery raw repository
* File chinh:
  * `webapp/repositories/delivery_repository.py`
  * `webapp/main.py`
  * `webapp/services/availability.py`
  * `webapp/services/operations_service.py`
  * `webapp/services/report_service.py`
  * `tests/test_delivery_repository.py`
  * `tests/test_operations_service.py`
* Thay doi:
  * Tach cum delivery raw gom loader XLSB, cache, enrich detail, month filter va monthly comparison sang repository rieng.
  * Chuyen ca helper SQL phu tro `delivery_months_for_office_sql` va `build_delivery_monthly_comparison_sql` vao repository de `main.py` chi giu `build_delivery_sql`.
  * `operations_service`, `report_service`, `availability` import truc tiep helper delivery tu repository, giam dependency registration tu `main.py`.
  * Khong doc du lieu that, khong doi response JSON, khong sua cong thuc tinh luong, khong sua don gia.
* Kiem tra:
  * `python -m py_compile webapp/main.py`: OK
  * `python -m py_compile webapp/repositories/delivery_repository.py`: OK
  * `python -c "import webapp.main; print('import ok')"`: OK
  * `python -m pytest tests`: 51 passed, 1 warning
  * Smoke local: `/` 200, `/api/health` 200, `/api/session` 401, `/api/delivery` 401, `/api/wages` 401, `/api/downloads` 401.
* Rui ro con lai:
  * Delivery repository van nhan dependency tu `main.py` cho `month_label`, `normalize_hrm_code`, `normalize_postman_code`, `apply_labor_identity_crosswalk` de giu nguyen logic hien co.
  * Pricing/labor loader va mot so helper domain-specific khac van con o `main.py`.

## v0.4.6.2-collection-raw-repository

* Moc: P4.6.2 - Tach collection raw repository
* Ngay: 2026-06-04
* Commit: `7ce55a0` Extract collection raw repository
* File chinh:
  * `webapp/repositories/collection_repository.py`
  * `webapp/main.py`
  * `webapp/services/availability.py`
  * `webapp/services/operations_service.py`
  * `webapp/services/report_service.py`
  * `tests/test_collection_repository.py`
  * `tests/test_operations_service.py`
* Thay doi:
  * Tach cum collection raw gom loader Google Sheets, cache, alias filter, monthly comparison va tinh wage thu gom sang repository rieng.
  * `operations_service`, `report_service`, `availability` import truc tiep helper collection tu repository, giam dependency registration tu `main.py`.
  * `main.py` giu wiring nghiep vu hien co, chi import lai helper collection tu repository moi de giu tuong thich voi script va service khac.
  * Khong doc du lieu that, khong doi response JSON, khong sua cong thuc tinh luong, khong sua don gia.
* Kiem tra:
  * `python -m py_compile webapp/main.py`: OK
  * `python -m py_compile webapp/repositories/collection_repository.py`: OK
  * `python -c "import webapp.main; print('import ok')"`: OK
  * `python -m pytest tests`: 48 passed, 1 warning
  * Smoke local: khong co server dang chay tren `127.0.0.1:8501`, nen khong xac nhan duoc ma HTTP trong turn nay.
* Rui ro con lai:
  * Collection repository van nhan dependency tu `main.py` cho `month_label`, `normalize_hrm_code`, `cached_pricing` de giu nguyen logic hien co.
  * Delivery raw loader, pricing/labor loader va mot so helper domain-specific van con o `main.py`.

## v0.4.6.1-transport-raw-repository

* Moc: P4.6.1 - Tach transport raw repository
* Ngay: 2026-06-04
* Commit: `1270029` Extract transport raw repository
* File chinh:
  * `webapp/repositories/transport_repository.py`
  * `webapp/main.py`
  * `webapp/services/availability.py`
  * `webapp/services/operations_service.py`
  * `webapp/services/report_service.py`
  * `tests/test_transport_repository.py`
  * `tests/test_operations_service.py`
* Thay doi:
  * Tach cum transport raw gom loader file, cache, month filter, alias filter, breakdown va monthly comparison sang repository rieng.
  * `operations_service`, `report_service`, `availability` import truc tiep helper transport tu repository, giam dependency registration tu `main.py`.
  * `main.py` giu wiring nghiep vu hien co, chi import lai helper transport tu repository moi.
  * Khong doc du lieu that, khong doi response JSON, khong sua cong thuc tinh luong, khong sua don gia.
* Kiem tra:
  * `python -m py_compile webapp/main.py`: OK
  * `python -m py_compile webapp/repositories/transport_repository.py`: OK
  * `python -c "import webapp.main; print('import ok')"`: OK
  * `python -m pytest tests`: 45 passed, 1 warning
  * Smoke local: `/`, `/api/health` tra 200; `/api/session`, `/api/transport`, `/api/wages`, `/api/downloads` tra 401 khi chua dang nhap, khong 404.
* Rui ro con lai:
  * Transport repository van nhan mot so dependency nhe tu `main.py` de giu nguyen crosswalk lao dong va dinh dang `month_label`.
  * Collection/delivery raw loaders va pricing/labor loaders van con trong `main.py`.

## v0.4.5-metadata-date-helper

* Moc: P4.5 - Tach metadata/date helper
* Ngay: 2026-06-04
* Commit: `531f19e` Extract metadata date helpers
* File chinh:
  * `webapp/repositories/metadata_repository.py`
  * `webapp/main.py`
  * `tests/test_metadata_repository.py`
* Thay doi:
  * Tao repository metadata de gom `fetch_meta` va `build_days_by_month`.
  * `main.py` import lai cac helper metadata/date nay tu repository moi de giu tuong thich voi wiring hien co.
  * Giu nguyen response JSON, khong chay SQL that, khong sua cong thuc tinh luong, khong sua don gia.
* Kiem tra:
  * `python -m py_compile webapp/main.py`: OK
  * `python -m py_compile webapp/repositories/metadata_repository.py`: OK
  * `python -c "import webapp.main; print('import ok')"`: OK
  * `python -m pytest tests`: 42 passed, 1 warning
  * Smoke local: `/`, `/api/health` tra 200; `/api/session`, `/api/filters`, `/api/overview`, `/api/wages` tra 401 khi chua dang nhap, khong 404.
* Rui ro con lai:
  * Transport/collection/delivery raw loaders, pricing/labor loaders va mot so helper chung van con o `main.py`.
  * `month_window` va `analysis_window` chua tach rieng vi dang duoc dung trong production repository va cac service, nen de lai de tranh mo rong pham vi.

## v0.4.4-production-repository-wrapper

* Moc: P4.4 - Tach production/transit repository wrapper
* Ngay: 2026-06-04
* Commit: `287f374` Extract production transit repository wrapper
* File chinh:
  * `webapp/repositories/production_repository.py`
  * `webapp/main.py`
  * `tests/test_production_repository.py`
* Thay doi:
  * Tao repository wrapper cho san luong va qua giang gom `fetch_item_detail`, `fetch_transit_service`, `fetch_transit_route`, `analysis_data`, `months_for_office`.
  * Giu nguyen cache key, warehouse fallback, source SQL fallback va ten cot DataFrame.
  * `main.py` import lai cac wrapper tu repository moi de giu tuong thich voi service/router hien co.
  * Khong chay SQL that, khong doi response JSON, khong sua cong thuc tinh luong, khong sua don gia.
* Kiem tra:
  * `python -m py_compile webapp/main.py`: OK
  * `python -m py_compile webapp/repositories/production_repository.py`: OK
  * `python -c "import webapp.main; print('import ok')"`: OK
  * `python -m pytest tests`: 39 passed, 1 warning
  * Smoke local: `/`, `/api/health` tra 200; `/api/session`, `/api/filters`, `/api/overview`, `/api/wages` tra 401 khi chua dang nhap, khong 404.
* Rui ro con lai:
  * `build_days_by_month`, `fetch_meta` va cac raw loader transport/collection/delivery van o `main.py`.
  * `fetch_transit_service` source fallback van giu SQL tai repository wrapper vi source repository hien tai chua bao toan dung dieu kien loai tru POS cua wrapper cu.

## v0.4.3-cache-dataframe-utils

* Moc: P4.3 - Tach cache/dataframe utils
* Ngay: 2026-06-04
* Commit: `8b5a54c` Extract cache and dataframe utils
* File chinh:
  * `webapp/utils/__init__.py`
  * `webapp/utils/cache.py`
  * `webapp/utils/dataframe.py`
  * `webapp/main.py`
  * `webapp/repositories/source_sql_repository.py`
  * `scripts/rebuild_warehouse.py`
  * `tests/test_cache_utils.py`
  * `tests/test_dataframe_utils.py`
* Thay doi:
  * Tao module cache dung chung de gom `CACHE_TTL_SECONDS`, cache store va helper `cached_dataframe`, `cached_mapping`.
  * Tao module dataframe dung chung de gom `clean_cell_text`, `clean_code_text`, `normalize_text`, `clean_phone_text`, `safe_float`, `to_int_series`, `to_float_series`.
  * `main.py` import lai cac helper nay tu `webapp.utils` de giu tuong thich, khong doi response JSON.
  * `source_sql_repository.py` va `scripts/rebuild_warehouse.py` chuyen sang dung helper dung chung, giam trung lap xu ly du lieu.
  * Khong doc du lieu that, khong chay SQL that, khong sua cong thuc tinh luong, khong sua don gia.
* Kiem tra:
  * `python -m py_compile webapp/main.py`: OK
  * `python -m py_compile webapp/utils/cache.py`: OK
  * `python -m py_compile webapp/utils/dataframe.py`: OK
  * `python -m py_compile webapp/repositories/source_sql_repository.py`: OK
  * `python -c "import webapp.main; print('import ok')"`: OK
  * `python -m pytest tests`: 35 passed, 1 warning
  * Smoke local: `/`, `/api/health` tra 200; `/api/session`, `/api/filters`, `/api/wages` tra 401 khi chua dang nhap, khong 404.
* Rui ro con lai:
  * `main.py` van con nhieu helper domain-specific cho source SQL, warehouse fallback va raw loaders theo cong doan.
  * Buoc tiep theo nen tach production/transit raw repository hoac cache wrapper theo domain de giam tiep dependency registration.

## v0.4.2-source-sql-repository

* Mốc: P4.2 - Tách Source SQL/BCCP repository
* Ngày: 2026-06-04
* Commit: `53384e1` Extract source SQL repository
* File chính:
  * `webapp/repositories/source_sql_repository.py`
  * `webapp/main.py`
  * `tests/test_source_sql_repository.py`
* Thay đổi:
  * Tạo repository Source SQL/BCCP cho các truy vấn nguồn thuần dùng `run_sql`.
  * Chuyển `fetch_item_detail_source_window`, `fetch_transit_service_source_window`, `fetch_transit_route_source` khỏi `main.py`.
  * `main.py` import lại các hàm này từ repository để giữ tương thích với script/service hiện có.
  * Không chạy SQL thật, không đổi response JSON, không sửa công thức tính lương.
* Kiểm tra:
  * `python -m py_compile webapp/main.py`: OK
  * `python -m py_compile webapp/repositories/source_sql_repository.py`: OK
  * `python -c "import webapp.main; print('import ok')"`: OK
  * `python -m pytest tests`: 29 passed, 1 warning
  * Smoke local: `/`, `/api/health` trả 200; `/api/session`, `/api/filters`, `/api/overview`, `/api/wages` trả 401 khi chưa đăng nhập, không 404.
* Rủi ro còn lại:
  * `fetch_item_detail`, `fetch_transit_service`, `fetch_transit_route`, `analysis_data`, `months_for_office` vẫn ở `main.py` vì còn gắn cache và warehouse fallback.
  * Chưa tách cache helper và warehouse/raw data wrappers cho dashboard/report/wages.

## v0.4.1-warehouse-repository

* Mốc: P4.1 - Tách warehouse repository
* Ngày: 2026-06-04
* Commit: `e88c402` Extract warehouse repository
* File chính:
  * `webapp/repositories/__init__.py`
  * `webapp/repositories/warehouse_repository.py`
  * `webapp/main.py`
  * `tests/test_warehouse_repository.py`
* Thay đổi:
  * Tạo repository warehouse để gom các truy vấn data-status từ `ops.*`, `mart.*`, `meta.load_audit`.
  * Chuyển `normalize_month_list`, `data_status_row`, `warehouse_status_rows` khỏi `main.py`.
  * `main.py` import `data_status_row` và `warehouse_status_rows` từ `webapp.repositories.warehouse_repository`.
  * Không đổi schema warehouse, không đọc dữ liệu thật, không đổi response JSON.
* Kiểm tra:
  * `python -m py_compile webapp/main.py`: OK
  * `python -m py_compile webapp/repositories/warehouse_repository.py`: OK
  * `python -c "import webapp.main; print('import ok')"`: OK
  * `python -m pytest tests`: 26 passed, 1 warning
  * Smoke local: `/`, `/api/health`, `/api/health/warehouse` trả 200; `/api/session`, `/api/data-status` trả 401 khi chưa đăng nhập, không 404.
* Rủi ro còn lại:
  * Các nhánh warehouse trong cache pricing/labor/transport/collection/delivery vẫn còn trong `main.py` vì còn phụ thuộc loader/công thức theo công đoạn.
  * Chưa tách SQL source/BCCP data access.

## v0.3.6-wages-service

* Mốc: P3.5 - Tách wages/payroll service
* Ngày: 2026-06-04
* Commit:
  * `1cff319` Extract wages payroll service from main
  * `af11fbd` Update changelog for wages service split
* File chính:
  * `webapp/services/wages_service.py`
  * `webapp/routers/wages.py`
  * `webapp/main.py`
  * `tests/test_wages_baseline.py`
* Thay đổi:
  * Tách `build_wages_for_office`, `build_payroll_board`, `build_payroll_board_for_office`, `build_payroll_v2` khỏi `main.py`.
  * Tách các helper trực tiếp của wages/payroll như process order, `round_money`, `loai_to_price_key`, giải thích biến động payroll.
  * Router wages import trực tiếp `build_wages_response` từ `webapp.services.wages_service`, bỏ `register_wages_dependencies(...)`.
  * Service vẫn nhận dependency dữ liệu qua `register_wages_service_dependencies(...)` để tránh refactor sâu data layer.
  * Không sửa công thức tính lương, không sửa đơn giá, không đổi response JSON.
* Kiểm tra:
  * `python -m py_compile webapp/main.py`: OK
  * `python -m py_compile webapp/services/wages_service.py`: OK
  * `python -m py_compile webapp/routers/wages.py`: OK
  * `python -c "import webapp.main; print('import ok')"`: OK
  * `python -m pytest tests`: 22 passed, 1 warning
  * Smoke local: `/`, `/api/health` trả 200; `/api/session`, `/api/wages` trả 401 khi chưa đăng nhập, không 404.
* Rủi ro còn lại:
  * Wages service vẫn nhận nhiều helper từ `main.py`; chưa tách sâu repository/data access cho pricing, SQL, collection, transport, delivery.
  * Chưa kiểm thử công thức với dữ liệu thật do phạm vi không đọc dữ liệu thật.

## v0.3.5-wages-baseline-tests

* Mốc: P3.5-prep - Bổ sung test nền wages/payroll
* Ngày: 2026-06-04
* Commit: `98bc7b6`
* File chính:
  * `tests/test_wages_baseline.py`
* Thay đổi:
  * Bổ sung test route `/api/wages` khi chưa đăng nhập trả 401, không 404.
  * Bổ sung test router `webapp.routers.wages` đã được đăng ký trong FastAPI app.
  * Bổ sung test import router wages và kiểm tra `SHIFT_LABELS`, `normalize_month`, `normalize_shift` với dữ liệu giả.
  * Bổ sung test response shape `/api/wages` bằng dependency giả, không dùng dữ liệu thật.
  * Chưa sửa logic tính lương, công thức, đơn giá hoặc response JSON.
* Kiểm tra:
  * `python -m py_compile webapp/main.py`: OK
  * `python -m py_compile webapp/routers/wages.py`: OK
  * `python -m pytest tests`: 22 passed
* Rủi ro còn lại:
  * Test mới chỉ bảo vệ wiring/response shape cấp cao; chưa kiểm chứng công thức lương thật.
  * Chưa tách `wages_service.py`; đây là bước chuẩn bị trước refactor.

## v0.3.4-dashboard-service

* Mốc: P3.4
* Ngày: 2026-06-03
* Commit: `31d541e`
* File chính:
  * `webapp/services/dashboard_service.py`
  * `webapp/routers/dashboard.py`
  * `webapp/main.py`
  * `tests/test_dashboard_service.py`
* Thay đổi:
  * Tách logic dashboard read-only khỏi `main.py` sang `webapp/services/dashboard_service.py`.
  * Router dashboard import trực tiếp service, bỏ `register_dashboard_dependencies(...)`.
  * Service nhận các dependency kỹ thuật qua `register_dashboard_service_dependencies(...)` để tránh refactor sâu nguồn dữ liệu.
  * Giữ nguyên route dashboard và response JSON hiện tại.
* Kiểm tra:
  * `python -m py_compile webapp/main.py`: OK
  * `python -m py_compile webapp/services/dashboard_service.py`: OK
  * `python -m py_compile webapp/routers/dashboard.py`: OK
  * `python -c "import webapp.main; print('import ok')"`: OK
  * `python -m pytest tests`: 18 passed
  * Smoke local: `/`, `/api/health` trả 200; `/api/session`, `/api/filters`, `/api/overview`, `/api/today` trả 401 khi chưa đăng nhập, không 404.
* Rủi ro còn lại:
  * Dashboard service vẫn nhận helper dữ liệu từ `main.py`; chưa tách sâu data repository/dashboard repository.
  * Chưa kiểm thử nội dung dashboard với SQL/Excel thật do phạm vi không đọc dữ liệu thật.

## v0.3.3-operations-service

* Mốc: P3.3
* Ngày: 2026-06-03
* Commit: `47bab0f`
* File chính:
  * `webapp/services/operations_service.py`
  * `webapp/routers/operations.py`
  * `webapp/main.py`
  * `tests/test_operations_service.py`
* Thay đổi:
  * Tách `build_transport`, `build_collection`, `build_delivery`, `build_labor_directory` khỏi `main.py`.
  * Router operations import trực tiếp service, bỏ `register_operations_dependencies(...)`.
  * Service vẫn nhận các helper dữ liệu qua `register_operations_service_dependencies(...)` để tránh refactor sâu nguồn dữ liệu.
* Kiểm tra:
  * `python -m py_compile webapp/main.py`: OK
  * `python -m py_compile webapp/services/operations_service.py`: OK
  * `python -m py_compile webapp/routers/operations.py`: OK
  * `python -m pytest tests`: 17 passed
  * Smoke local: `/`, `/api/health` trả 200; các route operations khi chưa đăng nhập trả 401, không 404.
* Rủi ro còn lại:
  * Chưa kiểm thử nội dung dữ liệu vận hành thật do phạm vi không đọc dữ liệu thật.

## v0.3.2-report-service

* Mốc: P3.2
* Ngày: 2026-06-03
* Commit: `fe1038c`
* File chính:
  * `webapp/services/report_service.py`
  * `webapp/routers/reports.py`
  * `webapp/main.py`
  * `tests/test_report_service.py`
  * `tests/test_smoke_routes.py`
* Thay đổi:
  * Tách các hàm tạo báo cáo khỏi `main.py`.
  * Tạo `VALID_REPORT_KINDS` và `safe_payslip_name`.
  * Router reports import trực tiếp service, bỏ `register_report_dependencies(...)`.
  * Giữ nguyên `FileResponse`, `BackgroundTask`, `media_type`, filename và danh sách kind hợp lệ.
* Kiểm tra:
  * `python -m py_compile webapp/main.py`: OK
  * `python -m py_compile webapp/services/report_service.py`: OK
  * `python -m py_compile webapp/routers/reports.py`: OK
  * `python -m pytest tests`: 16 passed
  * Smoke local cho download routes: 401 khi chưa đăng nhập, không 404.
* Rủi ro còn lại:
  * Service vẫn nhận dependency nghiệp vụ từ `main.py` để tránh refactor sâu.
  * Chưa kiểm thử nội dung Excel thật.

## v0.3.1-khl-service

* Mốc: P3.1
* Ngày: 2026-06-03
* Commit: `7893aaf`
* File chính:
  * `webapp/services/khl_service.py`
  * `webapp/routers/khl.py`
  * `webapp/main.py`
  * `tests/test_khl_service.py`
* Thay đổi:
  * Tách helper KHL khỏi `main.py`.
  * Tách `khl_file_path`, `load_khl_dataframe`, `khl_normalize`, `build_khl_summary`, `build_khl_by_province`, `build_khl_by_bcvh`.
  * Router KHL import trực tiếp service, bỏ dependency registration.
* Kiểm tra:
  * `python -m py_compile webapp/main.py`: OK
  * `python -m py_compile webapp/services/khl_service.py`: OK
  * `python -m py_compile webapp/routers/khl.py`: OK
  * `python -m pytest tests`: 14 passed
* Rủi ro còn lại:
  * Chưa kiểm thử với file KHL thật do phạm vi không mở Excel thật.

## v0.3.0-test-baseline

* Mốc: P3.0
* Ngày: 2026-06-03
* Commit: `e571cb3`
* File chính:
  * `tests/test_app_imports.py`
  * `tests/test_smoke_routes.py`
  * `tests/test_config_safety.py`
  * `tests/test_warehouse_config.py`
  * `requirements.txt`
  * `webapp/config.py`
* Thay đổi:
  * Tạo bộ test nền trước khi refactor service nghiệp vụ.
  * Kiểm tra import app, router đã đăng ký, route smoke khi chưa đăng nhập, an toàn config và warehouse config.
  * Thêm `pytest`, `httpx`.
* Kiểm tra:
  * `python -m py_compile webapp/main.py`: OK
  * `python -m pytest tests`: 11 passed
* Rủi ro còn lại:
  * Test mới chủ yếu bảo vệ import, route và cấu hình; chưa kiểm thử dữ liệu thật.

## v0.2.1-multi-sql-warehouse

* Mốc: P2.7.4
* Ngày: 2026-06-03
* Commit: `1c3393f`
* File chính:
  * `.env.example`
  * `webapp/config.py`
  * `webapp/offices.py`
  * `webapp/db.py`
  * `scripts/rebuild_warehouse.py`
  * `webapp/routers/system.py`
  * `README.md`
  * `docs/LOCAL_ACCEPTANCE_CHECKLIST.md`
* Thay đổi:
  * Hỗ trợ nhiều SQL source theo từng bưu cục.
  * Tách cấu hình warehouse đích riêng khỏi cấu hình source.
  * `DEFAULT_SQL_*` chỉ còn là fallback.
  * `/api/health/config` hiển thị trạng thái cấu hình ở mức OK/WARN, không trả giá trị nhạy cảm.
* Kiểm tra:
  * `python -m py_compile webapp/config.py`: OK
  * `python -m py_compile webapp/offices.py`: OK
  * `python -m py_compile webapp/db.py`: OK
  * `python -m py_compile scripts/rebuild_warehouse.py`: OK
  * Import `webapp.main` và `scripts.rebuild_warehouse`: OK
* Rủi ro còn lại:
  * Cần cấu hình runtime thật trên máy chạy app để kiểm thử kết nối nhiều source.

## P2.7.3-source-failure-tolerance

* Mốc: P2.7.3
* Ngày: 2026-06-03
* Commit: `83a7b59`
* File chính:
  * `scripts/rebuild_warehouse.py`
* Thay đổi:
  * Rebuild warehouse chịu lỗi khi một database bưu cục source không truy cập được.
  * Ghi warning đã redact và tiếp tục nạp dataset khác.
  * Lỗi warehouse đích, schema, `sqlcmd`, `bcp` vẫn fail-fast.
* Kiểm tra:
  * `python -m py_compile scripts/rebuild_warehouse.py`: OK
  * Import script: OK
* Rủi ro còn lại:
  * Cần chạy rebuild thật trong môi trường SQL nội bộ để nghiệm thu warning/audit.

## P2.7.2-rebuild-warehouse-runtime-config

* Mốc: P2.7.2
* Ngày: 2026-06-03
* Commit: `f611dfa`
* File chính:
  * `scripts/rebuild_warehouse.py`
  * `.env.example`
* Thay đổi:
  * Đồng bộ `scripts/rebuild_warehouse.py` với cấu hình DB runtime.
  * Bỏ hard-code server/path/database mặc định trong luồng warehouse khi có cấu hình `.env`.
  * Thêm `BCP_PATH`.
* Kiểm tra:
  * `python -m py_compile scripts/rebuild_warehouse.py`: OK
  * Import script: OK
* Rủi ro còn lại:
  * Không chạy rebuild thật trong môi trường Codex.

## Checkpoint v0.2-router-split

* Mốc: Checkpoint sau P2.11
* Ngày: 2026-06-03
* Commit: `d2071d9`
* File chính:
  * `docs/SYSTEM_MAP_FOR_AI.md`
  * `docs/LOCAL_ACCEPTANCE_CHECKLIST.md`
* Thay đổi:
  * Ghi nhận trạng thái sau khi đã tách router tầng ngoài khỏi `main.py`.
  * Xác nhận `main.py` vẫn còn service/business logic.
  * Cập nhật checklist nghiệm thu local.
* Kiểm tra:
  * `python -m py_compile webapp/main.py`: OK
  * Import `webapp.main`: OK
* Rủi ro còn lại:
  * Các service nghiệp vụ lớn vẫn chưa được tách ở thời điểm checkpoint.

## v0.2-router-split-wages

* Mốc: P2.11
* Ngày: 2026-06-03
* Commit: `f3c7a7c`
* File chính:
  * `webapp/routers/wages.py`
  * `webapp/main.py`
* Thay đổi:
  * Tách route `/api/wages` sang router riêng.
  * Chỉ tách route, không sửa logic tính lương.
* Kiểm tra:
  * Compile router/main: OK
  * Import app: OK
  * Smoke route `/api/wages`: 401 khi chưa đăng nhập, không 404.
* Rủi ro còn lại:
  * Service payroll/wages vẫn chưa tách sâu.

## P2.10-khl-router

* Mốc: P2.10
* Ngày: 2026-06-03
* Commit: `409911a`
* File chính:
  * `webapp/routers/khl.py`
  * `webapp/main.py`
* Thay đổi:
  * Tách route `/khl` và `/api/khl/*` sang router riêng.
  * Giữ nguyên response JSON và frontend KHL.
* Kiểm tra:
  * Compile router/main: OK
  * Import app: OK
* Rủi ro còn lại:
  * Logic xử lý KHL vẫn còn ở `main.py` cho tới P3.1.

## P2.9-operations-router

* Mốc: P2.9
* Ngày: 2026-06-03
* Commit: `d7185a1`
* File chính:
  * `webapp/routers/operations.py`
  * `webapp/main.py`
* Thay đổi:
  * Tách các route `/api/transport`, `/api/collection`, `/api/delivery`, `/api/labor-directory`.
  * Giữ response JSON hiện tại.
* Kiểm tra:
  * Compile router/main: OK
  * Import app: OK
  * Smoke operations routes khi chưa đăng nhập: 401, không 404.
* Rủi ro còn lại:
  * Logic operations vẫn còn ở `main.py` cho tới P3.3.

## P2.8-dashboard-router

* Mốc: P2.8
* Ngày: 2026-06-03
* Commit: `01f4d36`
* File chính:
  * `webapp/routers/dashboard.py`
  * `webapp/main.py`
* Thay đổi:
  * Tách các API dashboard read-only: filters, overview, daily, summary, mix, routes, monthly-comparison, today.
  * Dùng dependency registration để giữ logic build ở `main.py`.
* Kiểm tra:
  * Compile router/main: OK
  * Import app: OK
* Rủi ro còn lại:
  * Dashboard service chưa tách sâu.

## P2.7.1-db-sqlcmd-hardening

* Mốc: P2.7.1
* Ngày: 2026-06-03
* Commit: `840068b`
* File chính:
  * `webapp/db.py`
  * `.env.example`
  * `README.md`
* Thay đổi:
  * Hardening runtime `sqlcmd`.
  * Tách command thật và command đã redact để log/debug an toàn.
  * Hỗ trợ trusted connection qua cấu hình môi trường.
* Kiểm tra:
  * Compile `webapp/db.py`, `webapp/main.py`, `webapp/routers/system.py`: OK
  * Import app: OK
* Rủi ro còn lại:
  * Cần kiểm thử với SQL Server runtime thật.

## P2.7-db-helpers

* Mốc: P2.7
* Ngày: 2026-06-02
* Commit: `8d19129`
* File chính:
  * `webapp/db.py`
  * `webapp/main.py`
  * `webapp/routers/system.py`
* Thay đổi:
  * Tách helper kỹ thuật liên quan SQL Server, SQLCMD và warehouse khỏi `main.py`.
  * Không chuyển các hàm nghiệp vụ `fetch_*`, `build_*`, report hoặc payroll.
* Kiểm tra:
  * Compile DB/router/main: OK
  * Import app: OK
* Rủi ro còn lại:
  * Query nghiệp vụ vẫn ở `main.py`.

## P2.6-reports-router

* Mốc: P2.6
* Ngày: 2026-06-02
* Commit: `29fad35`
* File chính:
  * `webapp/routers/reports.py`
  * `webapp/main.py`
* Thay đổi:
  * Tách các route tải báo cáo: `/api/downloads`, `/api/download-report`, `/api/download-payslip`.
  * Giữ nguyên filename, `media_type`, `FileResponse`, `BackgroundTask`.
* Kiểm tra:
  * Compile router/main: OK
  * Import app: OK
* Rủi ro còn lại:
  * Logic tạo báo cáo vẫn ở `main.py` cho tới P3.2.

## P2.5-availability-service

* Mốc: P2.5
* Ngày: 2026-06-02
* Commit: `8baa4bc`
* File chính:
  * `webapp/services/availability.py`
  * `webapp/main.py`
  * `webapp/routers/auth_routes.py`
  * `webapp/routers/system.py`
* Thay đổi:
  * Tách logic xác định module/công đoạn khả dụng, tháng có dữ liệu và public offices.
  * Giảm dependency giữa router auth/system và `main.py`.
* Kiểm tra:
  * Compile service/router/main: OK
  * Import app: OK
* Rủi ro còn lại:
  * Một số dependency dữ liệu vẫn đăng ký từ `main.py`.

## P2.4-office-metadata

* Mốc: P2.4
* Ngày: 2026-06-02
* Commit: `e7326e8`
* File chính:
  * `webapp/offices.py`
  * `webapp/main.py`
  * `webapp/routers/auth_routes.py`
  * `webapp/routers/system.py`
* Thay đổi:
  * Tách `OfficeConfig`, `OFFICES`, `BUSINESS_OFFICES` và helper bưu cục.
  * Giảm phụ thuộc biến toàn cục trong router.
* Kiểm tra:
  * Compile offices/router/main: OK
  * Import app: OK
* Rủi ro còn lại:
  * Một số resolver vẫn phụ thuộc nghiệp vụ ở các module khác.

## P2.3-auth-router

* Mốc: P2.3
* Ngày: 2026-06-02
* Commit: `0670100`
* File chính:
  * `webapp/routers/auth_routes.py`
  * `webapp/auth.py`
  * `webapp/main.py`
* Thay đổi:
  * Tách các API đăng nhập, đăng xuất, session và quản trị user.
  * Giữ nguyên response JSON.
* Kiểm tra:
  * Compile auth router/main: OK
  * `/api/session` và `/api/users` khi chưa đăng nhập trả 401, không 404.
* Rủi ro còn lại:
  * Cần kiểm thử đầy đủ luồng admin/user thật ở môi trường local.

## P2.2-system-router

* Mốc: P2.2
* Ngày: 2026-06-02
* Commit: `dc5c1db`
* File chính:
  * `webapp/routers/system.py`
  * `webapp/main.py`
* Thay đổi:
  * Tách các route hệ thống: health, config, files, warehouse, data-status, system-info.
  * Dùng `APIRouter`.
* Kiểm tra:
  * Compile system router/main: OK
  * Import app: OK
* Rủi ro còn lại:
  * Một số dependency hệ thống vẫn đăng ký từ `main.py`.

## P2.1-config-auth

* Mốc: P2.1
* Ngày: 2026-06-02
* Commit: `e843169`
* File chính:
  * `webapp/config.py`
  * `webapp/auth.py`
  * `webapp/main.py`
* Thay đổi:
  * Tách cấu hình an toàn sang `webapp/config.py`.
  * Tách xác thực, session, user config sang `webapp/auth.py`.
  * Giữ route và response JSON hiện tại.
* Kiểm tra:
  * Compile `main.py`, `config.py`, `auth.py`: OK
  * Import app: OK
* Rủi ro còn lại:
  * Một số logic nghiệp vụ vẫn nằm trong `main.py`.

## P0/P1-local-lan-health-data-status

* Mốc: P0/P1
* Ngày: 2026-06-02
* Commit chính:
  * `c866c10` - Add local startup and health checks
  * `14695a6` - Harden P0 local and LAN configuration
  * `f1e6024` - Add data status dashboard module
  * `1df0145` - Add local acceptance smoke checks
* File chính:
  * `.env.example`
  * `start_webapp_local.ps1`
  * `start_webapp_lan.ps1`
  * `run_local.bat`
  * `webapp/config.example.json`
  * `scripts/smoke_check.py`
  * `docs/LOCAL_ACCEPTANCE_CHECKLIST.md`
  * `webapp/main.py`
  * `webapp/static/js/api.js`
  * `README.md`
* Thay đổi:
  * Chuẩn hóa chạy local và LAN.
  * Thêm health check: `/api/health`, `/api/health/config`, `/api/health/files`, `/api/health/warehouse`.
  * Tách cấu hình nhạy cảm khỏi code bằng `.env.example` và config mẫu.
  * Thêm module “Trạng thái dữ liệu” qua `/api/data-status`.
  * Thêm script smoke check và checklist nghiệm thu local.
* Kiểm tra:
  * `python -m py_compile webapp/main.py`: OK
  * `python scripts/smoke_check.py`: chạy được khi server local sẵn sàng.
* Rủi ro còn lại:
  * Trạng thái dữ liệu phụ thuộc warehouse/runtime thật.
  * Cần kiểm tra thủ công trước khi mở LAN.






