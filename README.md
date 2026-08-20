# VNPost Dieu hanh san luong

Webapp FastAPI dung de theo doi san luong van hanh, cong doan, lao dong va tien luong theo buu cuc.

> AI agent lam viec trong repo nay: bat dau tu [`README_AI.md`](README_AI.md) truoc, khong tu y doc file khac ma bo qua buoc nay.

## Chuan hoa font giao dien

- Toan bo webapp dung duy nhat font `Times New Roman`.
- CSS variable chuan: `--app-font-family: "Times New Roman", Times, serif;`
- Moi khai bao giao dien moi phai dung `font-family: var(--app-font-family)`.
- Khong dung Google Fonts, CDN font hoac file font rieng trong repo.
- Layout chung da bo Tailwind CDN runtime; frontend dung CSS noi bo `webapp/static/tailwind.bundle.css`.
- HTML phai giu `<meta charset="UTF-8">` va file text frontend phai luu UTF-8.
- Frontend da duoc quet mojibake va giu cache-bust moi `20260717_attendance_only_rules` de nguoi dung chi can `Ctrl + F5`.
- Neu DevTools Console van con dong Tailwind CDN sau hotfix, hay mo tab moi hoac `Ctrl + F5`; do thuong la log lich su/cached browser truoc khi doi asset path.

## Chuan hoa ten buu cuc Unicode

- Loi mojibake ten buu cuc da duoc xac dinh nam trong du lieu warehouse `meta.office.office_name`.
- He thong da them mapping chuan theo `office_code` de buoc API va rebuild dung ten Unicode dung.
- Script sua nhanh du lieu hien tai:

```powershell
.\.venv\Scripts\python.exe scripts\fix_office_names_unicode.py
.\scripts\check_office_names_encoding.ps1
```

- Font `Times New Roman` giu nguyen, khong lien quan den fix Unicode ten buu cuc nay.
- Frontend chi render text UTF-8; khong tu decode/encode ten buu cuc tren trinh duyet.

## Chấm công KTC1 - 530100

He thong co them module rieng `Chấm công 530100`:

- chi ap dung cho buu cuc `530100`
- lay danh sach lao dong tu nguon lao dong hien co
- co 3 ca co dinh: `CA1`, `CA2`, `CA3`
- co 2 vai tro: `CA_TRUONG`, `KTV`
- kiem soat he so chat luong:
  - `CA_TRUONG`: toi da `1.2`
  - `KTV`: tu `0.7` den `1.0`
- khong sua logic tinh luong, khong sua don gia, khong sua schema warehouse

Storage:

- `data/app_data/attendance_530100/attendance_530100.json`
- backup truoc moi lan save tai `data/app_data/attendance_530100/backups/`
- backup filename co microseconds, khong ghi de du luu lien tuc
- support soft migration tu `temp/attendance_530100/attendance_530100.json`
- trang thai thang: `DRAFT`, `LOCKED`, `UNLOCKED`
- chi admin duoc khoa/mo khoa
- frontend da dung safe storage wrapper cho `localStorage` va `sessionStorage`
- neu browser chan storage va nem `SecurityError`, app dung memory fallback va menu `Chấm công 530100` van mo duoc

Script kiem tra:

```powershell
.\scripts\check_attendance_530100_data.ps1
.\scripts\check_attendance_530100_acceptance.ps1
```

Archive legacy:

```powershell
.\scripts\archive_legacy_attendance_530100.ps1 -DryRun
```

API:

- `/api/attendance/530100/labor`
- `/api/attendance/530100/template`
- `/api/attendance/530100`
- `/api/attendance/530100/export`
- `/api/attendance/530100/status`
- `/api/attendance/530100/lock`
- `/api/attendance/530100/unlock`
- `/api/attendance/530100/history`
- `/api/attendance/530100/wage-preview?month=YYYY-MM`
- `/api/attendance/530100/wage-preview/export?month=YYYY-MM`
- `/api/attendance/530100/allocation-comparison?month=YYYY-MM`
- `/api/attendance/530100/allocation-comparison/export?month=YYYY-MM`
- ca 2 endpoint preview ho tro them `allocation_method=A1_COEFFICIENT_WEIGHTED|A2_SHIFT_COUNT`

Preview luong 530100:

- chi la du lieu `READ_ONLY`
- doc cham cong 530100 va luong hien co cua 530100 de doi chieu
- khong ghi vao payroll chinh
- khong sua cong thuc luong, don gia hay schema
- neu thang chua `LOCKED`, UI se hien canh bao chi xem thu
- formula status hien tai: `PENDING_APPROVAL`
- khi payroll source la `ONLY_UNALLOCATED`, UI co the preview phan bo read-only:
  - `A1_COEFFICIENT_WEIGHTED`: theo tong he so cham cong
  - `A2_SHIFT_COUNT`: theo tong so ca
- tong preview duoc lam tron theo dong va giu bang dung tong unallocated sau khi lam tron
- tai lieu nghiem thu: `docs/ATTENDANCE_530100_WAGE_PREVIEW_ACCEPTANCE.md`
- tai lieu de xuat cong thuc: `docs/ATTENDANCE_530100_WAGE_FORMULA_PROPOSAL.md`
- tai lieu doi soat preview: `docs/ATTENDANCE_530100_WAGE_PREVIEW_RECONCILIATION.md`
- script doi soat: `scripts/check_attendance_530100_wage_reconciliation.ps1`
- script check allocation preview: `scripts/check_attendance_530100_allocation_preview.ps1`
- script so sanh A1/A2: `scripts/check_attendance_530100_allocation_comparison.ps1`
- script readiness gate: `scripts/check_attendance_530100_allocation_readiness.ps1`
- script chan doan ap rule doi soat: `scripts/check_attendance_530100_reconciliation_rule_application.ps1`
- script chan doan khoa ghep: `scripts/check_attendance_530100_employee_matching.ps1`
- script chan doan nguon payroll: `scripts/check_payroll_source_530100.ps1`
- script so sanh nhanh 2026-05/06/07: `scripts/check_payroll_source_530100_range.ps1`
- script chan doan pricing khai thac: `scripts/check_pricing_khaithac.ps1`
- diagnostics moi:
  - `attendance_keys`
  - `payroll_keys`
  - `matched_keys`
  - `attendance_only_keys`
  - `payroll_only_keys`
  - `key_diagnostics`
  - `possible_matches`
- summary moi:
  - `payroll_source_status`
  - `payroll_employee_row_count`
  - `payroll_unallocated_row_count`
  - `possible_match_count`
  - `manual_matches_applied_count`
- export preview Excel bo sung cac sheet: `DoiSoat`, `PayrollOnly`, `Unallocated`
- export preview Excel bo sung them: `KeyDiagnostics`, `PossibleMatches`, `Allocation_Detail`
- tai lieu nghiem thu UI allocation: `docs/ATTENDANCE_530100_ALLOCATION_UI_ACCEPTANCE.md`
- tai lieu so sanh A1/A2: `docs/ATTENDANCE_530100_ALLOCATION_COMPARISON.md`
- neu nghiep vu can de xuat phuong an, dung them tai lieu: `docs/ATTENDANCE_530100_WAGE_FORMULA_PROPOSAL.md`
- readiness gate chi cho phep `READY_FOR_REVIEW` khi:
  - thang da `LOCKED`
  - `ReconciliationReady = true`
- `ReconciliationReady` se van = `false` neu con:
  - `attendance_only` chua phan loai
  - `unallocated` chua phan loai
- readiness gate khong tu khoa thang, khong tu import rule, khong chon A1/A2 la chinh thuc.
- script export/import/validate rule da ho tro them nhom `attendance_only`.
- service/runtime rule doc duoc ca file JSON co BOM UTF-8 va nhan ca `classification`/`manual_classification`, `note`/`manual_note`.
- readiness/reconciliation summary hien them so rule matched/missing cho attendance-only, payroll-only va unallocated.
- neu con `payroll_only` hoac `unallocated`, UI se canh bao: `C?n ??i so?t d? li?u tr??c khi ch?n c?ng th?c t?nh ti?n.`
- neu payroll co tien nhung khong co dong ca nhan, UI se canh bao ro day la van de nguon payroll/unallocated, khong tu dong quy loi cho cham cong.
- neu payroll source status la `NO_ACTIVE_AMOUNT`, can kiem tra them pricing metadata va nhanh SQL payroll thay vi tiep tuc soat employee_key.
- neu pricing diagnostics bao `meta.pricing_khaithac` rong thi can kiem tra va rebuild warehouse de nap lai pricing metadata truoc khi tiep tuc soat preview.
- sau khi pricing da phuc hoi, payroll 530100 co the chuyen sang `ONLY_UNALLOCATED`; khi do bai toan con lai la phan bo ca nhan, khong con la thieu don gia.

Checklist nghiem thu UI:

- `docs/ATTENDANCE_530100_UI_ACCEPTANCE.md`
- quy trinh nghiem thu: `DRAFT -> LOCKED -> UNLOCKED -> LOCKED`

## Prerequisites

- Windows
- Python 3.11+
- `sqlcmd` neu can doc SQL Server truc tiep
- Quyen truy cap cac nguon du lieu runtime noi bo neu can chay day du nghiep vu

## Cai dat local

1. Clone repo.
2. Tao file `.env` tu `.env.example`.
3. Dien cac bien can thiet trong `.env`; khong commit file `.env`.
4. Tao `webapp\config.json` tu `webapp\config.example.json`; khong commit file `webapp\config.json`.
5. Doi ngay mat khau mau trong `webapp\config.json` truoc khi dung that.

Bien cau hinh chinh:

```text
APP_ENV=local
APP_HOST=127.0.0.1
APP_PORT=8501
APP_COOKIE_SECURE=false
DEFAULT_SQL_SERVER=
DEFAULT_SQL_USERNAME=
DEFAULT_SQL_PASSWORD=
SQL_TRUSTED_CONNECTION=false
WAREHOUSE_SQL_SERVER=
WAREHOUSE_SQL_USERNAME=
WAREHOUSE_SQL_PASSWORD=
WAREHOUSE_SQL_TRUSTED_CONNECTION=false
WAREHOUSE_DB_NAME=TTVH_OPERATION_WAREHOUSE
USE_WAREHOUSE_DB=true
OFFICE_530100_SQL_SERVER=
OFFICE_530100_SQL_DATABASE=BCCP530100_2024
OFFICE_530100_SQL_USERNAME=
OFFICE_530100_SQL_PASSWORD=
OFFICE_530100_SQL_TRUSTED_CONNECTION=false
```

## Chay local

PowerShell:

```powershell
.\start_webapp_local.ps1
```

Neu Windows chan chay script:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\start_webapp_local.ps1
```

Chay bang file bam dup tren Windows:

```bat
run_local.bat
```

Link local:

```text
http://127.0.0.1:8501/
```

Script local se tu tao `.venv`, cai `requirements.txt` khi can, tao `logs/`, chay Uvicorn tren `127.0.0.1:8501` va mo trinh duyet.

## Chay LAN

Chi chay LAN sau khi local va health check da on dinh.

PowerShell:

```powershell
.\start_webapp_lan.ps1
```

Script van hanh/kiem tra LAN:

```powershell
.\scripts\run_webapp_lan.ps1
.\scripts\ensure_webapp_lan_running.ps1
.\scripts\check_webapp_lan_runtime.ps1
.\scripts\check_webapp_lan_task.ps1
```

Ghi chu:

- runtime check/watchdog uu tien doc listener bang `Get-NetTCPConnection`, fallback `netstat`
- neu listener khong doc duoc nhung local HTTP da phan hoi thi script se bao `RUNNING_HTTP_ONLY`, khong bao sai `STOPPED`

Task Scheduler:

- task name: `TTVH WebApp LAN`
- action: `powershell.exe -NoProfile -ExecutionPolicy Bypass -File "<repo>\\scripts\\run_webapp_lan.ps1"`
- working directory: root repo

Mac dinh LAN bind:

```text
0.0.0.0:8501
```

Neu `.env` co `APP_HOST` hoac `APP_PORT`, script LAN se dung gia tri trong `.env`.

Link LAN:

```text
http://<IP-noi-bo-cua-may-chay-app>:8501/
```

Truoc khi chay LAN:

- Dat `APP_HOST=0.0.0.0` trong `.env` neu muon may khac trong LAN truy cap.
- Kiem tra firewall cho port `8501`.
- Dat `APP_COOKIE_SECURE=false` khi chay HTTP noi bo; chi dat `true` khi co HTTPS.
- Dam bao `.env` va `webapp\config.json` chi nam tren may chay app.

## Cau hinh SQL an toan khi chay LAN

He thong co 2 nhom SQL rieng:

- SQL nguon theo tung buu cuc: `OFFICE_<ma_buu_cuc>_SQL_*`.
- SQL warehouse dich: `WAREHOUSE_SQL_*` va `WAREHOUSE_DB_NAME`.

`DEFAULT_SQL_*` chi la fallback khi office chua co bien rieng. Khong dung mot `DEFAULT_SQL_SERVER` cho tat ca neu cac database BCCP nam tren nhieu server.

Vi du:

```text
OFFICE_530100_SQL_SERVER=
OFFICE_530100_SQL_DATABASE=BCCP530100_2024
OFFICE_530100_SQL_USERNAME=
OFFICE_530100_SQL_PASSWORD=
OFFICE_530100_SQL_TRUSTED_CONNECTION=false

WAREHOUSE_SQL_SERVER=
WAREHOUSE_SQL_USERNAME=
WAREHOUSE_SQL_PASSWORD=
WAREHOUSE_SQL_TRUSTED_CONNECTION=false
WAREHOUSE_DB_NAME=TTVH_OPERATION_WAREHOUSE
```

Uu tien Windows authentication/trusted connection neu moi truong cho phep. Neu dung SQL auth, nen dung user read-only cho SQL nguon va user rieng cho warehouse dich. Khong dung `sa` neu co the. Mat khau chi dat trong `.env`, khong commit, khong gui qua chat, khong ghi vao README/file mau.

Kiem tra tung nguon bang `sqlcmd` tren may chay app:

```powershell
sqlcmd -S <source-server> -d <source-database> -U <readonly-user> -P <password> -Q "SELECT 1"
sqlcmd -S <warehouse-server> -d TTVH_OPERATION_WAREHOUSE -U <warehouse-user> -P <password> -Q "SELECT 1"
```

Neu dung trusted connection, thay `-U ... -P ...` bang `-E`.

## Kiem tra health

```text
http://127.0.0.1:8501/api/health
http://127.0.0.1:8501/api/health/config
http://127.0.0.1:8501/api/health/files
http://127.0.0.1:8501/api/health/warehouse
```

Health API chi tra ve `OK`, `WARN`, `ERROR`, message va cac ten hang muc kiem tra. API khong tra ve mat khau, token, SQL password, du lieu luong/nhan su hoac noi dung file runtime.

Them endpoint van hanh:

- `/api/system/operations-health`: tong hop runtime, warehouse, rebuild log, backup log, Scheduled Task va tools/filesystem an toan cho quan tri.

Them script CLI noi bo:

- `.\scripts\check_operations_health_cli.ps1`: kiem tra Operations Health tu PowerShell ma khong can HTTP login.
- Health parser da doc dung log rebuild/backup moi nhat, bao gom ca log UTF-16 va format `ExitCode  : 0` / `Status    : SUCCESS`.
- `.\scripts\check_pricing_khaithac.ps1 -OfficeCode 530100`: kiem tra nhanh source pricing khai thac, row count, office count, non-zero unit price count va warning fallback.
- `scripts/rebuild_warehouse.py` da duoc sua phan ghi `meta.load_audit`:
  - note audit duoc sanitize/truncate an toan theo gioi han cot
  - quote/newline/Unicode khong con de lam vo lenh ghi audit
  - audit duoc ghi qua SQL file tam thay vi nhet vao mot `sqlcmd -Q` qua dai
  - neu chi audit warning thi khong lam mat ket qua nap du lieu chinh

## Tai lieu

- `CHANGELOG.md`: lich su thay doi va cac moc nang cap du an.
- `docs/LOCAL_ACCEPTANCE_CHECKLIST.md`: checklist nghiem thu local truoc khi chay LAN.
- `docs/LAN_ACCEPTANCE_RESULT.md`: bien ban nghiem thu chay LAN webapp TTVH.
- `docs/RUNBOOK_LAN_OPERATION.md`: runbook van hanh LAN, health check, firewall, rebuild va xu ly su co.
- `docs/WAREHOUSE_REBUILD_RUNBOOK.md`: runbook rebuild warehouse, log van hanh va task rebuild dinh ky.
- `docs/TASK_SCHEDULER_GUIDE.md`: huong dan tao, kiem tra va go Scheduled Task van hanh.
- `docs/OPERATIONAL_BACKUP_RUNBOOK.md`: runbook backup van hanh co log va task backup dinh ky.
- `docs/LAN_DEPLOYMENT_GUIDE.md`: huong dan trien khai LAN noi bo.
- `docs/ARCHITECTURE_CURRENT.md`: so do kien truc hien tai theo tang.
- `docs/SYSTEM_MAP_FOR_AI.md`: ban do he thong cho tro ly AI/nguoi phat trien tiep theo.

## KHL dashboard

- Dat `KHL_FILE_PATH` trong `.env` de tro den file KHL runtime.
- Mo `http://127.0.0.1:8501/khl` sau khi dang nhap.

## Quy tac khong commit

Khong commit cac file/thong tin sau:

- `.env`
- `webapp/config.json`
- file Excel/PDF/DOCX/ZIP/RAR/7Z that
- du lieu luong, du lieu nhan su, so dien thoai
- mat khau, token, SQL Server noi bo, Google Sheet ID that
- thu muc `data/`, `backup/`, `exports/`, `logs/`, `temp/`

## Attendance 530100 reconciliation rules

- Rule file mau: `config/attendance_530100_reconciliation_rules.json`
- Script tao file nhap: `scripts/init_attendance_530100_reconciliation_rules.ps1`
- Preview 530100 bo sung `reconciliation_ready`; khi false he thong chi cho doi soat, chua chon cong thuc chinh thuc.

- Reconciliation rule sample: `config/attendance_530100_reconciliation_rules.sample.json`
- Reconciliation rule runtime: `config/attendance_530100_reconciliation_rules.json`
- Export/import/validate tooling: `scripts/export_attendance_530100_reconciliation_template.ps1`, `scripts/import_attendance_530100_reconciliation_rules.ps1`, `scripts/validate_attendance_530100_reconciliation_rules.ps1`
