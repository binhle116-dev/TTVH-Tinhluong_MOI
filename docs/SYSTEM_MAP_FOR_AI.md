# System Map for AI - VNPost Dieu hanh san luong

Pham vi doc: tai lieu nay duoc lap tu ma nguon va file cau hinh mau, khong mo `data/`, `backup/`, `exports/`, `logs/`, `temp/`, khong mo file Excel/PDF/DOCX/archive va khong sao chep mat khau/token/du lieu nhan su/luong thuc te.

Commit tham chieu ban dau cho mot so permalink cu: `b97ae48b55c2fcdc02936dc673c9b4e60c77e412`.

Checkpoint hien tai sau P2.11: `f3c7a7c884e8f203f7c17a174124928f8feb9478`.

Base permalink: `https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/`

Luu y: mot so permalink theo dong trong cac muc cu co the da lech sau cac buoc tach router P2.2-P2.11. Uu tien xem muc `Checkpoint v0.2-router-split` ben duoi de nam kien truc hien tai.

## Checkpoint v0.2-router-split

Trang thai tai commit `f3c7a7c884e8f203f7c17a174124928f8feb9478`:

- Router tang ngoai da duoc tach khoi `webapp/main.py`.
- `webapp/main.py` van la entry point FastAPI va van con nhieu service/business logic, ham build KPI, ham doc/chuan hoa du lieu, ham tao bao cao va logic tinh luong.
- Chua tach sau payroll/wages service; `webapp/routers/wages.py` chi boc route `/api/wages` va goi dependency tu `main.py`.
- Chua tach sau report service; `webapp/routers/reports.py` chi boc route download/report va goi dependency tao report tu `main.py`.
- Chua tach sau KHL service; `webapp/routers/khl.py` chi boc route KHL va goi dependency `load_khl_dataframe`, `_khl_normalize`, `_khl_file_path` tu `main.py`.
- Response JSON duoc giu nguyen theo muc tieu refactor he thong; cac buoc P2.2-P2.11 khong co chu dich thay doi contract frontend.
- Chua tao git tag trong Codex. Lenh tag goi y neu can danh dau checkpoint:

```powershell
git tag v0.2-router-split
git push origin v0.2-router-split
```

### Kien truc module hien tai

| File/module | Vai tro hien tai |
|---|---|
| `webapp/config.py` | Tap trung cau hinh an toan tu env/path runtime, host/port, SQLCMD, warehouse, file path runtime. |
| `webapp/auth.py` | Payload auth/user, session, config user, password hash/verify, dependency `require_auth`/`require_admin`. |
| `webapp/offices.py` | Metadata buu cuc, mapping business/sql office va resolver office theo user. |
| `webapp/db.py` | Helper ky thuat SQLCMD/SQL Server/warehouse, redaction command/password, trusted connection runtime. |
| `webapp/services/availability.py` | Helper trang thai cong doan, thang/ngay co du lieu, danh sach office public theo user. |
| `webapp/routers/system.py` | Health, config/files/warehouse health, system-info, data-status. |
| `webapp/routers/auth_routes.py` | Login/logout/session va quan tri user. |
| `webapp/routers/reports.py` | Downloads, report Excel, payslip download. |
| `webapp/routers/dashboard.py` | Dashboard read-only: filters, overview, daily, summary, mix, routes, monthly-comparison, today. |
| `webapp/routers/operations.py` | Cong doan van hanh: transport, collection, delivery, labor-directory. |
| `webapp/routers/khl.py` | Trang va API KHL: `/khl`, `/api/khl/summary`, `/api/khl/by-province`, `/api/khl/by-bcvh`. |
| `webapp/routers/wages.py` | API tien luong `/api/wages`, chi tach route va giu logic tinh luong trong `main.py`. |

### Router registration hien tai

`webapp/main.py` khoi tao `FastAPI`, mount static, dang ky dependency cho cac router, sau do include:

- `auth_router`
- `dashboard_router`
- `khl_router`
- `operations_router`
- `reports_router`
- `system_router`
- `wages_router`

### Gioi han con lai sau checkpoint

- `main.py` van can tiep tuc tach service/repository theo module nghiep vu o P3.
- Payroll/wages can bo test nghiep vu rieng truoc khi tach sau hon.
- Report generation can tach service va test filename/media_type/cleanup rieng.
- KHL service can tach doc/chuan hoa workbook, dong thoi kiem soat viec tra path file runtime.
- Cac permalink cu trong tai lieu nay can cap nhat neu dung lam tai lieu chinh thuc cho AI khac.

## A. Tong quan he thong

- Framework backend: FastAPI, chay bang Uvicorn. Entry point backend la `webapp.main:app`.
- Frontend: HTML/CSS/JavaScript tinh trong `webapp/static/`, mount qua FastAPI StaticFiles.
- App chinh: dashboard dieu hanh san luong theo buu cuc, thang, ngay, ca, cong doan.
- Cong mac dinh: `8501`.
- Chay local: `start_webapp_local.ps1` hoac `run_local.bat`, host `127.0.0.1`, URL `http://127.0.0.1:8501/`.
- Chay LAN: `start_webapp_lan.ps1`, bind `0.0.0.0`, URL LAN noi bo; script nay dang hard-code project path va IP noi bo.
- Backend entry point: [`webapp/main.py#L6157-L6158`](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/webapp/main.py#L6157-L6158).
- Frontend entry point: [`webapp/static/index.html`](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/webapp/static/index.html), [`webapp/static/js/app.js#L1793-L1969`](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/webapp/static/js/app.js#L1793-L1969).
- KHL dashboard entry point: [`/khl`](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/webapp/main.py#L6548-L6553) va [`webapp/static/khl.html`](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/webapp/static/khl.html).

## B. Cau truc thu muc

```text
.
|-- database/
|   |-- init_warehouse.sql
|   |-- README_WAREHOUSE.md
|   |-- delivery_slp_sync/        (khong doc noi dung; du lieu dong bo SFTP)
|   `-- _tmp/                     (khong doc noi dung; tam cho dong bo)
|-- docs/
|   `-- SYSTEM_MAP_FOR_AI.md
|-- scripts/
|   |-- rebuild_warehouse.py
|   |-- sync_sftp_delivery_slp.py
|   |-- daily_refresh_delivery_khaithac.py
|   |-- audit_*.py
|   `-- refresh_*.py
|-- webapp/
|   |-- main.py
|   |-- config.example.json
|   |-- config.json               (ignored/private, khong dua vao Git)
|   `-- static/
|       |-- index.html
|       |-- khl.html
|       |-- styles.css
|       |-- app.js                 (legacy/old UI refs)
|       |-- khl.js
|       `-- js/
|-- AGENTS.md
|-- README.md
|-- requirements.txt
|-- start_webapp_local.ps1        (local, chua commit)
|-- run_local.bat                 (local, chua commit)
|-- start_webapp_lan.ps1
`-- export_*.py / *.sql           (script xuat/phan tich rieng)
```

Vai tro chinh:

- `webapp/`: ung dung FastAPI va frontend.
- `webapp/static/js/`: UI dashboard chinh, API client, render module.
- `database/`: schema warehouse va tai lieu van hanh warehouse.
- `scripts/`: refresh warehouse, dong bo SFTP, audit/crosswalk.
- `README.md`: huong dan setup/chay.
- `AGENTS.md`: quy tac an toan cho AI/Codex.
- `.gitignore`: chan data/noi bo/Office/env/log/runtime artifacts.

## C. Danh sach file quan trong

| File | Vai tro | Ham/class quan trong | Link | Rui ro |
|---|---|---|---|---|
| `webapp/main.py` | Backend FastAPI, config, auth, data loading, tinh KPI, export Excel | `OfficeConfig`, `LoginPayload`, `UserUpsertPayload`, `run_sql`, `run_local_sql`, `cached_*`, `build_*`, `create_*report`, `api_*` | [`webapp/main.py`](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/webapp/main.py) | Qua lon, gom nhieu bounded context; co cau hinh/credential/path local hard-code can externalize |
| `webapp/static/js/app.js` | Dieu phoi UI dashboard chinh, state, module switching, refresh data | `refreshData`, `initAuthenticated`, `bindEvents`, `renderDownloads`, `renderSystemInfo` | [`webapp/static/js/app.js#L1793-L1969`](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/webapp/static/js/app.js#L1793-L1969) | File frontend lon, nhieu render function trong mot file |
| `webapp/static/js/api.js` | API client frontend | `requestJson`, `api.login`, `api.filters`, `api.wages`, `api.users` | [`webapp/static/js/api.js#L1-L93`](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/webapp/static/js/api.js#L1-L93) | Can dong bo voi route backend; co route frontend legacy khong ton tai trong backend cu |
| `webapp/static/index.html` | HTML dashboard chinh | Layout/module panels | [`webapp/static/index.html`](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/webapp/static/index.html) | Phu thuoc ID DOM dung voi JS |
| `webapp/static/khl.js` | Frontend KHL dashboard | `reloadAll`, `ensureSession`, `doLogin`, `requestJson` | [`webapp/static/khl.js#L1-L182`](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/webapp/static/khl.js#L1-L182) | `doLogin` dang goi sai endpoint login; phu thuoc file KHL runtime |
| `webapp/config.example.json` | Mau cau hinh user dang nhap | JSON auth users mau | [`webapp/config.example.json`](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/webapp/config.example.json) | File that `webapp/config.json` bi ignore vi co thong tin nhay cam |
| `.env.example` | Mau bien moi truong | `WEBAPP_HOST`, `WEBAPP_PORT`, SQL vars, SQLCMD override | [`.env.example`](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/.env.example) | Khong nen dua gia tri SQL that vao `.env`/commit |
| `database/init_warehouse.sql` | Tao schema/table/index warehouse | `meta.*`, `ops.*`, `mart.*`, `meta.load_audit` | [`database/init_warehouse.sql#L11-L400`](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/database/init_warehouse.sql#L11-L400) | Can migration/versioning thay vi init monolithic |
| `database/README_WAREHOUSE.md` | Mo ta warehouse va refresh | DB, nhom bang, quy trinh refresh | [`database/README_WAREHOUSE.md`](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/database/README_WAREHOUSE.md) | Co lenh van hanh phu thuoc `sqlcmd` |
| `scripts/rebuild_warehouse.py` | Tao/cap nhat warehouse, load tu SQL/Excel/Google/SFTP | `ensure_tools`, `run_sqlcmd`, `load_table`, `production_and_transit_frames`, `mart_frames`, `main` | [`scripts/rebuild_warehouse.py#L59-L906`](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/scripts/rebuild_warehouse.py#L59-L906) | Doc nhieu nguon runtime, can chay trong moi truong du du lieu va credential |
| `scripts/sync_sftp_delivery_slp.py` | Dong bo SFTP cho cong doan Phat | `SyncStats`, `sync_files`, `sync_files_winscp`, `main` | [`scripts/sync_sftp_delivery_slp.py#L30-L180`](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/scripts/sync_sftp_delivery_slp.py#L30-L180) | SFTP credential phai doc tu env/secret, khong hard-code/commit |
| `scripts/daily_refresh_delivery_khaithac.py` | Chay sync SFTP + rebuild warehouse hang ngay | `run_step`, `main` | [`scripts/daily_refresh_delivery_khaithac.py#L13-L30`](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/scripts/daily_refresh_delivery_khaithac.py#L13-L30) | Can logging/alert neu task fail |
| `start_webapp_lan.ps1` | Start app cho LAN | port check, uvicorn bind LAN | [`start_webapp_lan.ps1#L1-L44`](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/start_webapp_lan.ps1#L1-L44) | Hard-code path va IP LAN; nen config hoa truoc production |
| `start_webapp_local.ps1` | Start app local, tu tao venv/log, bind loopback | `Test-PortListening`, venv setup, uvicorn local | Chua co permalink theo SHA; local path `start_webapp_local.ps1` | Moi tao, can commit/push neu muon link GitHub |

## D. Danh sach API routes

| Method | Path | Ham xu ly | Module | Input chinh | Output chinh | Link |
|---|---|---|---|---|---|---|
| GET | `/` | `index` | Frontend shell | Cookie auth | HTML dashboard | [`main.py#L6163-L6171`](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/webapp/main.py#L6163-L6171) |
| POST | `/api/login` | `api_login` | Dang nhap | body `username`, `password` | session cookie, username | [`main.py#L6175-L6197`](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/webapp/main.py#L6175-L6197) |
| POST | `/api/logout` | `api_logout` | Dang nhap | cookie `auth_token` | xoa cookie | [`main.py#L6201-L6206`](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/webapp/main.py#L6201-L6206) |
| GET | `/api/session` | `api_session` | Dang nhap/phan quyen | cookie | user, offices, default office | [`main.py#L6210-L6217`](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/webapp/main.py#L6210-L6217) |
| GET | `/api/filters` | `api_filters` | Bo loc | query `office`, `module` | months, days, shifts, offices | [`main.py#L6221-L6237`](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/webapp/main.py#L6221-L6237) |
| GET | `/api/overview` | `api_overview` | Tong quan | `office`, `month` | KPI tong quan | [`main.py#L6241-L6242`](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/webapp/main.py#L6241-L6242) |
| GET | `/api/daily` | `api_daily` | San luong ngay/ca | `office`, `month` | list daily rows | [`main.py#L6246-L6247`](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/webapp/main.py#L6246-L6247) |
| GET | `/api/summary` | `api_summary` | San luong ngay/ca | `office`, `month`, `day`, `shift` | summary scope | [`main.py#L6251-L6258`](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/webapp/main.py#L6251-L6258) |
| GET | `/api/mix` | `api_mix` | Co cau dich vu | `office`, `month`, `day`, `shift` | item/transit mix | [`main.py#L6262-L6269`](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/webapp/main.py#L6262-L6269) |
| GET | `/api/routes` | `api_routes` | Tuyen/qua giang | `office`, `month`, `day`, `shift` | route rows | [`main.py#L6273-L6280`](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/webapp/main.py#L6273-L6280) |
| GET | `/api/monthly-comparison` | `api_monthly_comparison` | Tong quan | `office` | month comparison | [`main.py#L6284-L6285`](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/webapp/main.py#L6284-L6285) |
| GET | `/api/today` | `api_today` | Hom nay | `office` | today's production/transit | [`main.py#L6289-L6306`](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/webapp/main.py#L6289-L6306) |
| GET | `/api/transport` | `api_transport` | Van chuyen | `office`, `month` | transport summary/breakdowns | [`main.py#L6310-L6316`](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/webapp/main.py#L6310-L6316) |
| GET | `/api/collection` | `api_collection` | Thu gom | `office`, `month` | collection summary/detail | [`main.py#L6320-L6326`](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/webapp/main.py#L6320-L6326) |
| GET | `/api/labor-directory` | `api_labor_directory` | Lao dong | `office` | labor directory rows | [`main.py#L6330-L6332`](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/webapp/main.py#L6330-L6332) |
| GET | `/api/downloads` | `api_downloads` | Xuat bao cao | `office` | downloadable month list | [`main.py#L6336-L6338`](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/webapp/main.py#L6336-L6338) |
| GET | `/api/download-report` | `api_download_report` | Xuat bao cao | `office`, `kind`, `month` | Excel file response | [`main.py#L6342-L6385`](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/webapp/main.py#L6342-L6385) |
| GET | `/api/download-payslip` | `api_download_payslip` | Tinh luong | `office`, `month`, `employee_key` | Excel payslip | [`main.py#L6389-L6405`](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/webapp/main.py#L6389-L6405) |
| GET | `/api/system-info` | `api_system_info` | Trang thai du lieu | `office` | source/system metadata | [`main.py#L6409-L6411`](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/webapp/main.py#L6409-L6411) |
| GET | `/api/delivery` | `api_delivery` | Phat | `office`, `month` | delivery summary/detail | [`main.py#L6415-L6421`](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/webapp/main.py#L6415-L6421) |
| GET | `/api/wages` | `api_wages` | Tinh luong | `office`, `month`, `day`, `shift`, `compare`, `employee_key` | wage summary/detail/payslip data | [`main.py#L6425-L6475`](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/webapp/main.py#L6425-L6475) |
| GET | `/api/users` | `api_users` | Quan tri user | auth admin | users/offices | [`main.py#L6479-L6484`](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/webapp/main.py#L6479-L6484) |
| POST | `/api/users` | `api_create_user` | Quan tri user | body user payload | create result | [`main.py#L6488-L6509`](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/webapp/main.py#L6488-L6509) |
| PUT | `/api/users/{username}` | `api_update_user` | Quan tri user | path username, body payload | update result | [`main.py#L6513-L6531`](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/webapp/main.py#L6513-L6531) |
| DELETE | `/api/users/{username}` | `api_delete_user` | Quan tri user | path username | delete result | [`main.py#L6535-L6544`](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/webapp/main.py#L6535-L6544) |
| GET | `/khl` | `khl_page` | KHL dashboard | cookie auth | HTML KHL | [`main.py#L6548-L6553`](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/webapp/main.py#L6548-L6553) |
| GET | `/api/khl/summary` | `api_khl_summary` | KHL dashboard | `file_path` | KHL summary | [`main.py#L6557-L6587`](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/webapp/main.py#L6557-L6587) |
| GET | `/api/khl/by-province` | `api_khl_by_province` | KHL dashboard | `file_path` | province rows | [`main.py#L6591-L6617`](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/webapp/main.py#L6591-L6617) |
| GET | `/api/khl/by-bcvh` | `api_khl_by_bcvh` | KHL dashboard | `file_path` | BCVH rows | [`main.py#L6621-L6650`](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/webapp/main.py#L6621-L6650) |
| GET | `/health` | `health` | Healthcheck | none | status/date/offices | [`main.py#L6654-L6656`](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/webapp/main.py#L6654-L6656) |

Tong so route backend: 30.

## E. Danh sach module nghiep vu

| Module | File/ham chinh | Nguon du lieu | API lien quan | Frontend lien quan | Link | Ghi chu |
|---|---|---|---|---|---|---|
| Dang nhap/phan quyen | `load_config`, `get_auth_users`, `require_auth`, `api_login`, `api_users` | `webapp/config.json` private, fallback default config | `/api/login`, `/api/logout`, `/api/session`, `/api/users` | `webapp/static/js/api.js`, `app.js` login/admin | [`main.py#L221-L312`](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/webapp/main.py#L221-L312) | Mat khau dang dang plain text trong config; can hash va secret management |
| Tong quan | `build_overview`, `build_monthly_comparison`, `api_overview` | SQL source hoac warehouse | `/api/overview`, `/api/monthly-comparison`, `/api/system-info` | `MODULE_META.overview`, `renderOverview` | [`main.py#L5443-L5564`](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/webapp/main.py#L5443-L5564) | Phu thuoc chat luong trace SQL |
| San luong theo ngay/ca | `fetch_item_detail`, `build_daily`, `build_summary` | SQL Server/warehouse `ops.production_item` | `/api/daily`, `/api/summary`, `/api/today` | `production.js`, `app.js` filters | [`main.py#L4976-L5512`](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/webapp/main.py#L4976-L5512) | Can index/cache tot khi mo LAN |
| Co cau dich vu | `build_mix` | Item detail va transit service | `/api/mix` | `production.js`, `transit.js` | [`main.py#L5515-L5529`](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/webapp/main.py#L5515-L5529) | Dinh nghia nhom dich vu nam trong code |
| Tuyen/qua giang | `fetch_transit_service`, `fetch_transit_route`, `build_routes` | SQL Server/warehouse `ops.transit_*` | `/api/routes`, `/api/summary`, `/api/mix` | `transit.js` | [`main.py#L5120-L5544`](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/webapp/main.py#L5120-L5544) | Co fallback source/warehouse; can tach repository |
| Van chuyen | `cached_transport`, `transport_data`, `build_transport` | Warehouse `ops.transport_detail` hoac file Excel runtime | `/api/transport` | `app.js` transport panel | [`main.py#L1784-L2105`](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/webapp/main.py#L1784-L2105) | Phu thuoc file local khi warehouse khong san sang |
| Thu gom | `cached_collection`, `read_collection_google_workbook`, `build_collection` | Warehouse, Google Sheet, Excel runtime | `/api/collection` | `app.js` collection panel | [`main.py#L3219-L3709`](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/webapp/main.py#L3219-L3709) | Phu thuoc internet/Google Sheet va sheet naming |
| Phat | `cached_delivery`, `build_delivery_sql`, `build_delivery` | Warehouse `ops.delivery_detail`, `ops.delivery_slp_detail`, Excel runtime | `/api/delivery` | `app.js` delivery panel | [`main.py#L2496-L2980`](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/webapp/main.py#L2496-L2980) | SFTP/Excel reference can break if format changes |
| Lao dong | `cached_labor_directory`, `build_labor_directory` | Warehouse `meta.labor_directory` hoac Excel runtime | `/api/labor-directory` | `app.js` labor panel, `staff.js` legacy | [`main.py#L1098-L1291`](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/webapp/main.py#L1098-L1291) | Co nguy co lo du lieu nhan su neu log/export khong kiem soat |
| Tinh luong | `build_wages_for_office`, `build_payroll_board`, `build_payroll_v2`, payslip/report creators | Pricing, labor, production/transit/transport/collection/delivery | `/api/wages`, `/api/download-payslip`, `/api/download-report?kind=payroll*` | `app.js` wages panel | [`main.py#L1294-L1605`](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/webapp/main.py#L1294-L1605) | Can test nghiep vu day du, khong dua du lieu luong that vao Git |
| Xuat bao cao | `build_downloads`, `create_*_report`, `api_download_report` | Ket qua build module | `/api/downloads`, `/api/download-report` | `renderDownloads` | [`main.py#L5598-L6154`](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/webapp/main.py#L5598-L6154) | Export Excel tao file tam; can kiem soat cleanup va permission |
| KHL dashboard | `load_khl_dataframe`, `_khl_normalize`, `api_khl_*` | Excel runtime theo `KHL_FILE_PATH` hoac default local | `/khl`, `/api/khl/*` | `khl.html`, `khl.js` | [`main.py#L498-L550`](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/webapp/main.py#L498-L550) | Frontend KHL login endpoint co dau hieu sai; khong doc file KHL that |

## F. Nguon du lieu

| Ten nguon | Loai | File/ham doc | Bang SQL | Bien moi truong/path cau hinh | Rui ro | Link |
|---|---|---|---|---|---|---|
| SQL Server nghiep vu buu cuc | SQL Server | `run_sql`, `fetch_item_detail_source_window`, `fetch_transit_*_source` | Source DB theo office config | `.env`/office config; khong ghi gia tri that | Credential/path dang co dau hieu hard-code trong code; can externalize | [`main.py#L564-L646`](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/webapp/main.py#L564-L646) |
| Warehouse trung tam | warehouse | `run_local_sql`, `warehouse_ready`, `warehouse_audit_token` | `meta.*`, `ops.*`, `mart.*` | DB name trong code; localhost/trusted connection trong warehouse docs | Can migration, backup, audit, monitoring | [`main.py#L617-L689`](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/webapp/main.py#L617-L689) |
| Schema warehouse | warehouse | `database/init_warehouse.sql` | `meta.office`, `ops.production_item`, `ops.transit_service`, `ops.transport_detail`, `ops.collection_detail`, `ops.delivery_detail`, `mart.*` | SQL file | Init monolithic; destructive/truncate risk trong rebuild | [`init_warehouse.sql#L22-L400`](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/database/init_warehouse.sql#L22-L400) |
| File don gia | Excel | `cached_pricing`, `pricing_for_office` | `meta.pricing_*` khi warehouse san sang | Local path trong code hoac warehouse | File local format/sheet name phu thuoc runtime | [`main.py#L3712-L3910`](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/webapp/main.py#L3712-L3910) |
| Danh muc lao dong | Excel/warehouse | `cached_labor_directory` | `meta.labor_directory` | Local path trong code hoac warehouse | Du lieu nhan su nhay cam; khong log/export thua | [`main.py#L1098-L1209`](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/webapp/main.py#L1098-L1209) |
| Van chuyen VCC2 | Excel/warehouse | `transport_source_files`, `read_transport_file`, `cached_transport` | `ops.transport_detail` | Local folder runtime | File local thieu/sai format lam module unavailable | [`main.py#L1642-L1885`](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/webapp/main.py#L1642-L1885) |
| Thu gom | Google Sheet/Excel/warehouse | `read_collection_google_workbook`, `read_collection_file`, `cached_collection` | `ops.collection_detail` | Google workbook URL, local folder runtime | Phu thuoc internet/CDN Google, sheet naming, credential/share permission | [`main.py#L3219-L3514`](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/webapp/main.py#L3219-L3514) |
| Phat | Excel/SFTP/warehouse | `cached_delivery`, `read_delivery_*`, `sync_sftp_delivery_slp.py` | `ops.delivery_detail`, `ops.delivery_slp_detail` | SFTP env/secret, sync folders | SFTP secret, local sync data, format changes | [`main.py#L2159-L2980`](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/webapp/main.py#L2159-L2980) |
| KHL workbook | Excel | `load_khl_dataframe` | none | `KHL_FILE_PATH` | Khong doc file that; can expose path via API response | [`main.py#L498-L513`](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/webapp/main.py#L498-L513) |
| App auth config | config | `load_config`, `save_auth_users` | none | `webapp/config.json`, `webapp/config.example.json` | Plain password, runtime file writable by app | [`main.py#L221-L312`](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/webapp/main.py#L221-L312) |
| Environment sample | config | `.env.example` | none | `WEBAPP_HOST`, `WEBAPP_PORT`, SQL vars, SQLCMD path | Khong commit `.env`; sample khong nen chua gia tri noi bo that | [`.env.example`](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/.env.example) |

## G. Luong xu ly du lieu

### SQL production/transit

SQL Server/warehouse -> `run_sql`/`run_local_sql` -> `fetch_item_detail*` va `fetch_transit_*` -> `analysis_data`/`apply_filters` -> `build_overview`, `build_daily`, `build_summary`, `build_mix`, `build_routes` -> `/api/overview`, `/api/daily`, `/api/summary`, `/api/mix`, `/api/routes` -> `webapp/static/js/app.js` + module renderers -> `create_item_report`/`create_transit_report` khi export.

### Transport

Warehouse `ops.transport_detail` hoac Excel runtime -> `cached_transport` -> `transport_data` -> `transport_breakdowns`/`build_transport` -> `/api/transport` -> UI transport panel -> `create_transport_report`.

### Collection

Warehouse `ops.collection_detail` hoac Google Sheet/Excel runtime -> `read_collection_google_workbook`/`read_collection_file` -> `cached_collection` -> `collection_data` -> `build_collection` va `add_collection_wages` -> `/api/collection` va `/api/wages` -> UI collection/wages -> `create_collection_report`.

### Delivery

SFTP/Excel reference/warehouse -> `sync_sftp_delivery_slp.py` va `rebuild_warehouse.py` -> `ops.delivery_detail`/`ops.delivery_slp_detail` -> `cached_delivery`/`build_delivery_sql` -> `/api/delivery` -> UI delivery -> `create_delivery_report`.

### Payroll

Production/transit/transport/collection/delivery + pricing + labor directory -> `build_wages_for_office` + `build_payroll_board` + `build_payroll_v2` -> `/api/wages` -> UI wages -> `create_payroll_report`, `create_payroll_v2_report`, `create_employee_payslip_report`.

### KHL

Excel KHL runtime -> `load_khl_dataframe` -> `_khl_normalize` -> `/api/khl/summary`, `/api/khl/by-province`, `/api/khl/by-bcvh` -> `webapp/static/khl.js` -> KHL page.

## H. Cac diem rui ro

### Bao mat

- Hardcoded server/path/credential-like defaults trong backend config block; can dua ra env/secret store va khong in ra log.
- Auth config dung plain password trong JSON runtime; can hash password va role model ro rang.
- Session luu in-memory, mat khi restart, chua co expiry/rotation day du cho LAN.
- SFTP sync phai dam bao credential doc tu env/secret, khong hard-code.

### Du lieu

- Nhieu module fallback sang Excel/local path; neu file thieu/sai format thi dashboard tra warning hoac rỗng.
- Du lieu nhan su/luong rat nhay cam; export/log/cache can gioi han pham vi.
- KHL API co the tra path file runtime trong response; nen can nhac an danh path khi LAN.

### Hieu nang

- `webapp/main.py` co cache TTL ngan, nhieu pandas groupby/read Excel; LAN nhieu user co the qua tai.
- Export Excel tao file tam theo request; can limit concurrency va cleanup.
- Warehouse co index co ban nhung can kiem tra query plan theo du lieu that.

### Kho bao tri

- `webapp/main.py` hon 6k dong, gom config/auth/repository/service/router/export trong mot file.
- Frontend `app.js` lon, nhieu render function va state chung.
- SQL/schema/rebuild chua tach thanh migration versioned.

### Phu thuoc file local

- Nhieu path local trong code va script LAN; may khac se fail neu khong co cung duong dan.
- `start_webapp_lan.ps1` hard-code project dir va IP noi bo.

### Phu thuoc internet/CDN

- Thu gom phu thuoc Google Sheet workbook URL va ket noi internet/share permission.
- Neu frontend dung CDN trong HTML thi LAN/offline can vendor local assets; can kiem tra rieng truoc rollout.

### Phan quyen/nguoi dung

- User auth theo config file, admin logic dua vao username.
- Chua thay audit trail cho thao tac quan tri user.
- KHL frontend co dau hieu login endpoint sai (`/api/session` POST) nen can test.

### Trien khai LAN

- Bind `0.0.0.0` can firewall, antivirus, policy noi bo.
- Chua co reverse proxy/TLS.
- Can thay hard-code IP/path bang env/config truoc khi chay dai han.

## I. De xuat refactor

Topology de xuat:

```text
webapp/
|-- config/
|   |-- settings.py
|   `-- offices.py
|-- auth/
|   |-- service.py
|   |-- dependencies.py
|   `-- password.py
|-- database/
|   |-- sqlcmd.py
|   |-- warehouse.py
|   `-- queries/
|-- repositories/
|   |-- production.py
|   |-- transit.py
|   |-- transport.py
|   |-- collection.py
|   |-- delivery.py
|   `-- labor.py
|-- services/
|   |-- overview.py
|   |-- payroll.py
|   |-- reports.py
|   `-- khl.py
|-- routers/
|   |-- auth.py
|   |-- dashboard.py
|   |-- payroll.py
|   |-- reports.py
|   |-- admin.py
|   `-- khl.py
|-- schemas/
|   |-- auth.py
|   |-- dashboard.py
|   `-- payroll.py
`-- tests/
    |-- unit/
    `-- integration/
```

Nguyen tac tach:

- `config`: tat ca path, host/port, SQL/SFTP/Google config; khong hard-code trong service.
- `auth`: password hashing, session/token, dependencies FastAPI.
- `database`: adapter SQL Server/warehouse, query execution, retry, timeout.
- `repositories`: doc du lieu tu tung nguon, tra DataFrame/domain records.
- `services`: tinh toan KPI, payroll, export orchestration.
- `routers`: chi nhan request, validate, goi service, tra schema.
- `schemas`: Pydantic request/response models.
- `tests`: fixture nho/synthetic, khong dung data that.

## J. Danh sach viec nen lam theo muc uu tien

### P0: bat buoc truoc khi chay LAN

- Xoa/dua ra env toan bo credential-like defaults, SQL server, local path va IP LAN.
- Hash password trong `webapp/config.json`; khong luu plain password.
- Sua/test KHL login flow.
- Xac nhan `.gitignore` chan `.env`, `webapp/config.json`, data/log/export/temp va file Office.
- Chay local va LAN smoke test: `/health`, login, overview, wages, download report voi data test/synthetic.
- Bat firewall rule dung pham vi va khong expose ngoai mang noi bo.

### P1: nen lam de on dinh

- Tach `webapp/main.py` thanh routers/services/repositories.
- Them settings loader tu env/config file.
- Them structured logging khong chua PII/luong.
- Them test unit cho payroll/pricing/collection/delivery normalization bang fixture gia.
- Them healthcheck chi tiet cho SQL/warehouse/Google/SFTP nhung redacted.
- Version hoa migration warehouse.

### P2: nang cap nghiep vu

- Chuẩn hoa mapping lao dong, HRM/postman crosswalk, office aliases vao bang master.
- Tao trang quan tri nguon du lieu va tinh trang refresh.
- Them audit trail cho user/admin va export luong.
- Them validation cho file Excel upload/runtime.
- Ho tro role/permission theo module, khong chi theo buu cuc.

### P3: toi uu dai han

- Chuyen pandas batch tinh nang nang sang warehouse/mart hoac background jobs.
- Them scheduler/retry/alert cho sync SFTP va rebuild warehouse.
- Dong goi deploy bang service Windows/NSSM hoac container noi bo.
- Tach frontend thanh app co build pipeline neu UI tiep tuc lon.
- Theo doi performance bang metrics va query timing.

## 10 link blob quan trong nhat

1. [`webapp/main.py` backend monolith](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/webapp/main.py)
2. [`webapp/main.py#L6157-L6656` FastAPI app/routes](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/webapp/main.py#L6157-L6656)
3. [`webapp/main.py#L29-L51` config/data source constants](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/webapp/main.py#L29-L51)
4. [`webapp/main.py#L221-L312` auth config](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/webapp/main.py#L221-L312)
5. [`webapp/main.py#L1294-L1605` payroll v2](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/webapp/main.py#L1294-L1605)
6. [`webapp/main.py#L5598-L6154` exports/reports](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/webapp/main.py#L5598-L6154)
7. [`webapp/static/js/app.js#L1793-L1969` frontend refresh/binding](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/webapp/static/js/app.js#L1793-L1969)
8. [`webapp/static/js/api.js#L1-L93` frontend API client](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/webapp/static/js/api.js#L1-L93)
9. [`database/init_warehouse.sql#L11-L400` warehouse schema](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/database/init_warehouse.sql#L11-L400)
10. [`scripts/rebuild_warehouse.py#L858-L906` rebuild workflow](https://github.com/binhle116-dev/TTVH-Tinhluong_MOI/blob/b97ae48b55c2fcdc02936dc673c9b4e60c77e412/scripts/rebuild_warehouse.py#L858-L906)

## Diem chua chac chan

- Khong doc du lieu that nen chua xac minh schema Excel/SFTP/KHL runtime co khop code hay khong.
- Chua chay toan bo luong warehouse rebuild vi can SQL/SFTP/Google/Excel runtime.
- Chua kiem tra performance voi du lieu lon hoac nhieu user LAN.
- Chua xac minh route frontend legacy `/api/files`, `/api/upload`, `/api/reset-file` co con duoc dung thuc te hay chi la file cu.
- Chua xac minh tat ca HTML co dung CDN/internet dependency hay khong o moi truong LAN offline.
- Cac permalink theo SHA chi dung cho file da co trong commit `b97ae48...`; file moi local can commit/push de co link GitHub on dinh.
