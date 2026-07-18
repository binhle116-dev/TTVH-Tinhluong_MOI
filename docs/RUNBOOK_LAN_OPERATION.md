# Runbook van hanh LAN webapp TTVH

## 1. Chay app thu cong

Luu y giao dien:

- Font chuan toan webapp la `Times New Roman`.
- CSS variable chuan: `--app-font-family: "Times New Roman", Times, serif;`
- Khong dua Google Fonts/CDN font vao `webapp/static`.
- Layout chung dung bundle CSS noi bo `tailwind.bundle.css`; khong phu thuoc `cdn.tailwindcss.com` khi van hanh.
- HTML frontend phai giu `<meta charset="UTF-8">` va luu UTF-8 de tranh loi hien thi tieng Viet.
- Neu nguoi dung van thay chuoi kiem `HuÃ¡ÂºÂ¿`, `ThuÃ¡ÂºÂ­n HÃƒÂ³a`, `ChÃ¡ÂºÂ¥m cÃƒÂ´ng` tren giao dien, restart tab va `Ctrl + F5` de nhan static version `20260717_attendance_only_rules`.
- Neu DevTools Console con log cu cua Tailwind CDN, mo tab moi hoac reload man hinh sau `Ctrl + F5`; HTML moi khong con nap `cdn.tailwindcss.com`, va dong cu neu con thuong la lich su console truoc hotfix.

```powershell
.\.venv\Scripts\python.exe -m uvicorn webapp.main:app --host 0.0.0.0 --port 8501
```

Khuyen nghi dung script van hanh:

```powershell
.\scripts\run_webapp_lan.ps1
```

Script se:

- chuyen ve root repo
- kiem tra `.venv\Scripts\python.exe`
- kiem tra import `webapp.main`
- doc `APP_HOST` va `APP_PORT` tu `.env` neu co
- ep host `0.0.0.0` de mo LAN
- in ra Local URL va LAN URL goi y
- tam thoi dat `ErrorActionPreference=Continue` khi chay `uvicorn`
- redirect log `uvicorn` tu stderr sang stdout de PowerShell khong hien `INFO` duoi dang `NativeCommandError` va khong lam script dung som
- ghi log vao `logs/webapp_lan_YYYYMMDD_HHMMSS.log`
- neu port da listen roi thi khong start them process moi

Neu muon app tu chay khi dang nhap Windows, dang ky Scheduled Task:

```powershell
.\scripts\register_webapp_lan_task.ps1
```

Kiem tra task:

```powershell
.\scripts\check_webapp_lan_task.ps1
```

Xoa task:

```powershell
.\scripts\unregister_webapp_lan_task.ps1
```

Watchdog:

```powershell
.\scripts\ensure_webapp_lan_running.ps1
```

Runtime check:

```powershell
.\scripts\check_webapp_lan_runtime.ps1
```

Ghi chu runtime detection:

- Script uu tien doc listener bang `Get-NetTCPConnection`.
- Neu khong doc duoc on dinh trong context PowerShell `-File`, script fallback `netstat`.
- Neu van khong thay listener nhung `http://127.0.0.1:8501/` tra loi, script hien `RUNNING_HTTP_ONLY` thay vi bao `STOPPED` sai.

## 2. Kiem tra app dang nghe port

```powershell
Get-NetTCPConnection -LocalPort 8501 -State Listen
```

Ky vong:

- Co dong dang listen tren port `8501`
- Neu chi thay `127.0.0.1:8501` thi LAN chua truy cap duoc
- Can thay app bind `0.0.0.0:8501` hoac dia chi LAN cua may

Watchdog se tu:

- kiem tra port `8501`
- neu da listen thi thoat `0`
- neu khong doc duoc listener nhung local HTTP da phan hoi thi cung coi la app dang chay
- neu chua listen thi thu `Start-ScheduledTask`
- neu task khong co/khong start duoc thi fallback `Start-Process` script run
- cho 12 giay va kiem tra lai

## 3. Cach dung app

```powershell
Stop-Process -Id <PID> -Force
```

Khuyen nghi dung script:

```powershell
.\scripts\stop_webapp_port_8501.ps1
```

Hoac bo qua xac nhan:

```powershell
.\scripts\stop_webapp_port_8501.ps1 -Force
```

Neu script bao `Access is denied`, xu ly theo thu tu sau:

- Mo PowerShell bang `Run as administrator`, roi chay lai script
- Hoac dung lenh:

```powershell
taskkill /PID <PID> /F
```

## 4. Mo firewall bang Administrator

Mo PowerShell bang quyen Administrator, sau do tao rule:

```powershell
New-NetFirewallRule -DisplayName "TTVH WebApp 8501" -Direction Inbound -Action Allow -Protocol TCP -LocalPort 8501
```

Neu gap `Access is denied`, can mo PowerShell Administrator.

## 5. Kiem tra firewall rule

```powershell
Get-NetFirewallRule -DisplayName "TTVH WebApp 8501"
```

## 6. Kiem tra tu may khac

```powershell
Test-NetConnection 10.47.33.10 -Port 8501
```

Neu thanh cong, mo trinh duyet:

```text
http://10.47.33.10:8501/
```

## 7. Kiem tra health

- `/api/health`
- `/api/health/config`
- `/api/health/files`
- `/api/health/warehouse`
- `/api/system/operations-health`

Vi du:

```text
http://10.47.33.10:8501/api/health
http://10.47.33.10:8501/api/health/config
http://10.47.33.10:8501/api/health/files
http://10.47.33.10:8501/api/health/warehouse
http://10.47.33.10:8501/api/system/operations-health
```

`/api/system/operations-health` tong hop health check van hanh cho:

- runtime webapp
- warehouse va row count bang chinh
- rebuild log moi nhat

Chan doan preview luong 530100 khong can login HTTP:

```powershell
.\scripts\check_attendance_530100_employee_matching.ps1 -Month 2026-06
.\scripts\check_attendance_530100_employee_matching.ps1 -Month 2026-06 -ExportCsv
```

Script in:

- `AttendanceEmployeeCount`
- `PayrollEmployeeCount`
- `MatchedEmployees`
- `AttendanceOnlyEmployees`
- `PayrollOnlyEmployees`
- `UnallocatedRows`
- `PayrollSourceStatus`
- `PossibleMatches`
- `ManualMatchesApplied`

Chan doan ap rule reconciliation 530100:

```powershell
.\scripts\check_attendance_530100_reconciliation_rule_application.ps1 -Month 2026-06
```

Script nay giup xac dinh:

- runtime rule file co duoc doc hay khong, ke ca khi JSON co BOM UTF-8
- attendance-only dang match theo `employee_key`, `employee_code` hay `HRM::employee_code`
- unallocated dang match vao process key nao
- dong nao con `needs_review = true`

Chan doan nguon payroll 530100:

```powershell
.\scripts\check_payroll_source_530100.ps1 -Year 2026 -Month 6 -OfficeCode 530100
.\scripts\check_payroll_source_530100.ps1 -Year 2026 -Month 6 -OfficeCode 530100 -ExportCsv
.\scripts\check_payroll_source_530100_range.ps1 -OfficeCode 530100
```

Dung script nay khi preview luong 530100 bao `MatchedEmployees = 0` va `PayrollSourceStatus = NO_ACTIVE_AMOUNT`.

Chan doan pricing khai thac cho payroll SQL 530100:

```powershell
.\scripts\check_pricing_khaithac.ps1 -OfficeCode 530100
.\scripts\check_pricing_khaithac.ps1 -OfficeCode 530100 -ExportCsv
```

Dung script nay khi:

- `check_payroll_source_530100.ps1` bao `NO_ACTIVE_AMOUNT`
- `component_breakdown.sql_totals` co san luong nhung `items_wage = 0` hoac `transit_wage = 0`
- can phan biet `meta.pricing_khaithac` rong, warehouse chua nap pricing, hay pricing khong map duoc cho office

Neu script bao:

- `PricingTableExists = True`, `WarehousePricingRows = 0`, `PricingSource = warehouse+file_fallback`: warehouse rong nhung source pricing chinh thuc van ton tai
- `PricingSourceStatus = OK` va `NonZeroUnitPriceCount > 0`: pricing da san sang
- payroll da co amount nhung `EmployeeRows = 0`: van de con lai la `ONLY_UNALLOCATED`, khong con la thieu pricing

## 7b. Kiem tra runtime LAN tong hop

```powershell
.\scripts\check_webapp_lan_runtime.ps1
```

Script se hien:

- port `8501` co listen khong
- PID/process name neu co
- local URL
- LAN URL goi y
- task scheduler status
- latest log
- goi y khac phuc neu dang stopped

## 8. Xu ly loi thuong gap

- `ERR_CONNECTION_REFUSED`
  - chay `.\scripts\check_webapp_lan_runtime.ps1`
  - neu port khong listen, chay `.\scripts\ensure_webapp_lan_running.ps1`
- Port 8501 chua listen
  - kiem tra `LastTaskResult`
  - kiem tra latest `webapp_lan_*.log`
- Task `LastTaskResult` khac `0`
  - mo log moi nhat
  - chay thu cong `.\scripts\run_webapp_lan.ps1`
- Script PowerShell parse loi
  - chay lai tu repo moi nhat
  - kiem tra bang `pytest` parse test cho `.ps1`
- Firewall LAN
  - kiem tra rule `TTVH WebApp 8501`
  - dam bao app bind `0.0.0.0`, khong phai `127.0.0.1`

## 7a. Kiem tra cham cong 530100

Storage on dinh cua module cham cong:

- `data/app_data/attendance_530100/attendance_530100.json`
- backup auto: `data/app_data/attendance_530100/backups/`
- backup file co microseconds de tranh ghi de khi luu lien tuc

Kiem tra nhanh:

```powershell
.\scripts\check_attendance_530100_data.ps1
.\scripts\check_attendance_530100_acceptance.ps1
```

Archive legacy an toan:

```powershell
.\scripts\archive_legacy_attendance_530100.ps1 -DryRun
.\scripts\archive_legacy_attendance_530100.ps1
```

Quy tac van hanh:

- user buu cuc `530100` duoc nhap va luu
- chi `admin` duoc `LOCK` / `UNLOCK`
- thang `LOCKED` chi cho xem va xuat Excel
- `UNLOCK` bat buoc co ly do
- khong xoa tay file legacy trong `temp`, dung script archive
- endpoint luu chuan: `POST /api/attendance/530100`
- payload uu tien: `office_code=530100`, `month=YYYY-MM`, `rows=[...]`
- he thong van giu alias `POST /api/attendance/530100/save` de tranh 404 voi client cache cu
- preview luong read-only:
  - `GET /api/attendance/530100/wage-preview?month=YYYY-MM`
  - `GET /api/attendance/530100/wage-preview/export?month=YYYY-MM`
  - chi de doi chieu cham cong voi luong hien co, khong ghi vao payroll chinh
  - formula status hien tai: `PENDING_APPROVAL`
  - script kiem tra: `.\scripts\check_attendance_530100_wage_preview.ps1 -Month 2026-06`
- quy trinh nghiem thu UI chuan: `DRAFT -> LOCKED -> UNLOCKED -> LOCKED`
- checklist chi tiet nam tai `docs/ATTENDANCE_530100_UI_ACCEPTANCE.md`
- backup log moi nhat
- Task Scheduler
- thu muc `logs`, `backups/operational`
- cong cu `sqlcmd`, `bcp`, `powershell`

Trang thai tong hop:

- `OK`: cac thanh phan chinh on dinh
- `WARNING`: co thanh phan thieu/khong doc duoc nhung app van chay
- `FAILED`: co loi nghiem trong can xu ly

Neu can kiem tra tu PowerShell ma khong qua HTTP/login:

```powershell
.\scripts\check_operations_health_cli.ps1
.\scripts\check_operations_health_cli.ps1 -Json
```

Script nay goi truc tiep `build_operations_health()` trong code backend, tao log timestamp trong `logs\operations_health_cli_*.log`, va van giu auth cua endpoint HTTP.
Parser health da dong bo voi format log rebuild/backup moi nhat, ke ca truong hop log co khoang trang khac nhau quanh `ExitCode`, `Status`, `FinishedAt`, `Duration` hoac duoc ghi bang UTF-16.

## 7c. Loi `localStorage` / `sessionStorage` bi chan

Mot so trinh duyet, che do bao mat, embedded browser, hoac tai lieu mo trong context han che co the nem:

- `SecurityError: Failed to read the 'localStorage' property from 'Window'`

He thong da dung safe storage wrapper:

- moi truy cap `localStorage` / `sessionStorage` deu di qua `try/catch`
- neu browser chan storage, app dung memory fallback
- khong crash menu/tab, dac biet la `Cháº¥m cÃ´ng 530100`

Neu nguoi dung van thay JS cu:

1. restart tab
2. `Ctrl + F5`
3. kiem tra file JS moi da co query version `hotfix_storage_security`

## 7a. Sua ten buu cuc Unicode trong warehouse

Neu dropdown/API hien ten buu cuc dang `HuÃ¡ÂºÂ¿`, `HÃƒÂ³a`, `LÃ†Â°Ã¡Â»â€ºi`... thi loi nam o `meta.office.office_name`, khong phai do font.

Sua nhanh du lieu hien tai:

```powershell
.\.venv\Scripts\python.exe scripts\fix_office_names_unicode.py
```

Hoac:

```powershell
.\scripts\fix_office_names_unicode.ps1
```

Kiem tra lai encoding:

```powershell
.\scripts\check_office_names_encoding.ps1
```

Ky vong:

- `KTC1 Huáº¿ 1`
- `BCVH Thuáº­n HÃ³a`
- `BCVH HÆ°Æ¡ng TrÃ `
- `BCVH A LÆ°á»›i`
- `BCVH HÆ°Æ¡ng Thá»§y`
- `BCVH Thuáº­n An`
- `BCVH PhÃº Lá»™c`

Script check se exit `0` neu sach va exit `1` neu con dau hieu mojibake.

## 8. Rebuild warehouse

```powershell
.\.venv\Scripts\python.exe scripts\rebuild_warehouse.py
```

Khong chay rebuild neu chua san sang SQL source/warehouse va file runtime.

Khuyen nghi dung script co log:

```powershell
.\scripts\run_rebuild_warehouse_logged.ps1
```

Kiem tra log rebuild:

```powershell
.\scripts\check_rebuild_warehouse_logs.ps1
.\scripts\check_rebuild_warehouse_logs.ps1 -Tail 80
```

Luu y:

- Python co the ghi warning ra `stderr`
- wrapper rebuild da duoc dieu chinh de khong coi warning stderr nhu `DeprecationWarning` la loi PowerShell
- trang thai rebuild duoc quyet dinh theo `ExitCode` thuc te va noi dung log loi that
- rebuild da duoc sua de khi ghi `meta.office` luon ep ten buu cuc ve mapping Unicode chuan theo `office_code`
- neu can khoi phuc pricing metadata khai thac, co the dung `.\scripts\check_pricing_khaithac.ps1` truoc va sau rebuild de xac nhan `WarehousePricingRows`
- hotfix `P5A.13g1` da sua phan ghi `meta.load_audit`:
  - note audit duoc sanitize/truncate de khong vuot gioi han cot
  - quote/newline/Unicode trong warning khong con lam vo lenh ghi audit
  - audit duoc ghi qua SQL file tam, tranh command line `sqlcmd -Q` qua dai
  - neu chi audit gap van de, log se hien `audit_write_failed` / `load_audit status: WARNING`

Dang ky task rebuild hang ngay:

```powershell
.\scripts\register_rebuild_warehouse_task.ps1 -At "05:30"
```

Kiem tra task rebuild:

```powershell
.\scripts\check_rebuild_warehouse_task.ps1
```

Go task rebuild:

```powershell
.\scripts\unregister_rebuild_warehouse_task.ps1
```

Backup van hanh co log:

```powershell
.\scripts\run_backup_operational_logged.ps1
```

Kiem tra log backup:

```powershell
.\scripts\check_backup_operational_logs.ps1
.\scripts\check_backup_operational_logs.ps1 -Tail 80
```

Luu y:

- Phan export `warehouse_table_counts.json` trong backup khong con dung `python -c` inline de tranh loi quote/string
- Neu backup file thanh cong nhung warehouse counts gap loi, log se bao `WARNING` thay vi `SUCCESS`

Dang ky task backup:

```powershell
.\scripts\register_backup_operational_task.ps1 -At "22:30"
```

Kiem tra task backup:

```powershell
.\scripts\check_backup_operational_task.ps1
```

Go task backup:

```powershell
.\scripts\unregister_backup_operational_task.ps1
```

## 9. Loi thuong gap

### 9.0 Cháº¥m cÃ´ng KTC1 - 530100

- Module `Cháº¥m cÃ´ng 530100` chi ap dung cho buu cuc `530100`.
- Danh sach lao dong lay tu nguon lao dong hien co cua he thong.
- Neu tai khoan khong co quyen `530100`, tab nay se bi an.
- Du lieu cham cong duoc luu noi bo, khong ghi sang warehouse va khong sua logic tinh luong hien tai.

### 9.1 Chi vao duoc `127.0.0.1` nhung khong vao duoc IP LAN

Nguyen nhan thuong gap:

- App dang bind `127.0.0.1`
- Firewall chua mo
- May khac trong LAN khong route duoc toi may chu

Cach xu ly:

- Chay app voi `--host 0.0.0.0`
- Kiem tra `Get-NetTCPConnection -LocalPort 8501 -State Listen`
- Kiem tra firewall rule

### 9.2 Port `8501` chua listen

Nguyen nhan:

- App chua chay
- App crash som khi start
- Port dang bi chiem

Cach xu ly:

- Xem log terminal khi chay `uvicorn`
- Kiem tra process Python
- Doi port tam thoi neu can

### 9.3 Firewall `Access is denied`

Nguyen nhan:

- Chay PowerShell khong co quyen Administrator

Cach xu ly:

- Dong PowerShell hien tai
- Mo PowerShell Administrator
- Tao lai rule firewall

### 9.4 App dang bind `127.0.0.1` thay vi `0.0.0.0`

Nguyen nhan:

- Chay sai command
- `.env` van de host local

Cach xu ly:

- Dung command:

```powershell
.\.venv\Scripts\python.exe -m uvicorn webapp.main:app --host 0.0.0.0 --port 8501
```

- Kiem tra `APP_HOST=0.0.0.0`

### 9.5 Warehouse `WARN`

Nguyen nhan:

- Chua rebuild
- SQL warehouse chua san sang
- Bang dich rong

Cach xu ly:

- Kiem tra `/api/health/warehouse`
- Rebuild warehouse
- Kiem tra cau hinh SQL warehouse trong `.env`

### 9.6 SQL source timeout

Nguyen nhan:

- SQL source cham
- Mang noi bo co van de
- Query source dang cho

Cach xu ly:

- Kiem tra ket noi SQL source
- Thu lai trong gio it tai
- Kiem tra health/config va log van hanh

### 9.7 Warehouse DB khong ket noi duoc

Nguyen nhan:

- Sai cau hinh warehouse trong `.env`
- SQL Server dich chua san sang

Cach xu ly:

- Kiem tra `/api/health/warehouse`
- Kiem tra `.env`
- Xem log rebuild moi nhat

### 9.8 Thieu `bcp`

Nguyen nhan:

- `BCP_PATH` sai hoac `bcp.exe` chua co

Cach xu ly:

- Kiem tra `BCP_PATH` trong `.env`
- Cai dat SQL command line tools neu can

### 9.9 Thieu `sqlcmd`

Nguyen nhan:

- `SQLCMD_PATH` sai hoac `sqlcmd` chua co

Cach xu ly:

- Kiem tra `SQLCMD_PATH` trong `.env`
- Cai dat SQL command line tools neu can

### 9.10 Sai `.env`

Nguyen nhan:

- Thieu bien cau hinh SQL source/warehouse
- Port, host hoac trusted connection dat sai

Cach xu ly:

- Doi chieu `.env.example`
- Khong ghi mat khau vao log

### 9.11 Thieu file nguon

Nguyen nhan:

- File runtime can thiet chua co hoac sai duong dan

Cach xu ly:

- Kiem tra `/api/health/files`
- Kiem tra log rebuild

### 9.12 Khong ghi duoc thu muc `logs`

Nguyen nhan:

- Tai khoan chay script khong co quyen ghi

Cach xu ly:

- Kiem tra quyen thu muc repo
- Chay lai bang tai khoan co quyen phu hop

### 9.13 Thieu quyen ghi thu muc backup

Nguyen nhan:

- Tai khoan van hanh khong ghi duoc vao `backups\operational`

Cach xu ly:

- Kiem tra quyen ghi cua thu muc backup
- Chay lai bang tai khoan co quyen phu hop

### 9.14 Sai `.env` hoac thieu file cau hinh khi backup

Nguyen nhan:

- `.env` khong ton tai tren may van hanh
- file cau hinh bo sung khong co san

Cach xu ly:

- Kiem tra log backup
- Khoi phuc lai `.env` tu ban backup an toan neu can

### 9.15 Scheduled Task khong chay

Nguyen nhan:

- Task chua dang ky dung script
- Execution Policy chan PowerShell
- Working directory sai
- Port `8501` dang bi chiem

Cach xu ly:

- Chay `.\scripts\check_webapp_lan_task.ps1`
- Kiem tra `LastTaskResult`
- Dang ky lai bang `.\scripts\register_webapp_lan_task.ps1 -Force`
- Kiem tra port `8501` co dang bi process khac chiem hay khong

## Attendance 530100 wage reconciliation

- preview wage 530100 van la read-only, khong ghi payroll chinh.
- neu payroll source = `ONLY_UNALLOCATED`, co the xem thu preview allocation bang:
  - `.\scripts\check_attendance_530100_wage_preview.ps1 -Month 2026-06`
  - `.\scripts\check_attendance_530100_wage_preview.ps1 -Month 2026-06 -AllocationMethod A2_SHIFT_COUNT`
  - `.\scripts\check_attendance_530100_allocation_preview.ps1 -Month 2026-06 -AllocationMethod A1_COEFFICIENT_WEIGHTED -ExportExcelCheck`
  - `.\scripts\check_attendance_530100_allocation_preview.ps1 -Month 2026-06 -AllocationMethod A2_SHIFT_COUNT -ExportExcelCheck`
  - `.\scripts\check_attendance_530100_allocation_comparison.ps1 -Month 2026-06`
  - `.\scripts\check_attendance_530100_allocation_comparison.ps1 -Month 2026-06 -ExportExcelCheck`
  - `.\scripts\check_attendance_530100_allocation_readiness.ps1 -Month 2026-06`
  - `.\scripts\export_attendance_530100_reconciliation_template.ps1 -Month 2026-06`
  - `.\scripts\import_attendance_530100_reconciliation_rules.ps1 -AttendanceOnlyCsv <...> -UnallocatedCsv <...> -DryRun`
  - `.\scripts\validate_attendance_530100_reconciliation_rules.ps1`
- UI 530100 co bo chon `A1_COEFFICIENT_WEIGHTED` / `A2_SHIFT_COUNT`; day chi la preview, khong ghi vao luong chinh.
- script doi soat noi bo:
  - `.\scripts\check_attendance_530100_wage_reconciliation.ps1 -Month 2026-06`
  - them `-ExportCsv` neu can xuat file doi soat vao `exports/attendance_530100_reconciliation/`.
- khi UI hien canh bao `C?n ??i so?t d? li?u tr??c khi ch?n c?ng th?c t?nh ti?n.` thi chua chot cong thuc preview/chinh thuc.

## Attendance 530100 reconciliation rules

- Khoi tao file nhap rule: `./scripts/init_attendance_530100_reconciliation_rules.ps1 -Month 2026-06`
- Check doi soat: `./scripts/check_attendance_530100_wage_reconciliation.ps1 -Month 2026-06`
- `reconciliation_ready = false` nghia la chua du dieu kien chon cong thuc preview/chinh thuc.

## Attendance 530100 reconciliation tooling

- Export template CSV cho nghiep vu: `./scripts/export_attendance_530100_reconciliation_template.ps1 -Month 2026-06`
- Import rule tu CSV: `./scripts/import_attendance_530100_reconciliation_rules.ps1 ... -DryRun`
- Validate rule JSON: `./scripts/validate_attendance_530100_reconciliation_rules.ps1`


