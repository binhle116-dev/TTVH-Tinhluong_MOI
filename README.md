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

## Kiem tra health

```text
http://127.0.0.1:8501/api/health
http://127.0.0.1:8501/api/health/config
http://127.0.0.1:8501/api/health/files
http://127.0.0.1:8501/api/health/warehouse
```

Health API chi tra ve trang thai `OK`, `WARN`, `ERROR`; khong tra ve mat khau, token, path that cua file runtime, hay du lieu noi bo.

## Chuan bi truoc khi chay LAN

- Xac nhan local chay on dinh truoc.
- Dien `.env` bang cau hinh noi bo phu hop cho may chay LAN.
- Kiem tra `SQLCMD_PATH`, `SQL_SERVER`, `SQL_USERNAME`, `SQL_PASSWORD` tren may LAN.
- Kiem tra cac bien duong dan runtime: `KHL_FILE_PATH`, `PRICING_FILE`, `LABOR_FILE`, `TRANSPORT_DATA_DIR`, `DELIVERY_DATA_DIR`, `COLLECTION_DATA_DIR`.
- Kiem tra firewall cho port `8501`.
- Chi dung `start_webapp_lan.ps1` sau khi da xoa hard-code path/IP hoac chuyen sang doc tu `.env`.
- Khong dua `.env`, `webapp/config.json`, file Excel that, bao cao noi bo, du lieu luong/nhan su vao commit.

## KHL dashboard

- Dat `KHL_FILE_PATH` trong `.env` de tro den file KHL runtime.
- Mo `http://127.0.0.1:8501/khl` sau khi dang nhap.

## Ghi chu bao mat

- `.env` va `webapp/config.json` la file local/private.
- Repo chi nen chua source code, cau hinh mau va du lieu mau khong nhay cam.
- Khong commit mat khau, token, so dien thoai, du lieu luong, du lieu nhan su hoac file Office that.
