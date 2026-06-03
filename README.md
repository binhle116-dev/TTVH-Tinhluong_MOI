# VNPost Dieu hanh san luong

Webapp FastAPI dung de theo doi san luong van hanh, cong doan, lao dong va tien luong theo buu cuc.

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

## Tai lieu

- `CHANGELOG.md`: lich su thay doi va cac moc nang cap du an.
- `docs/LOCAL_ACCEPTANCE_CHECKLIST.md`: checklist nghiem thu local truoc khi chay LAN.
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
