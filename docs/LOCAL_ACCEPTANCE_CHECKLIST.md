# Local Acceptance Checklist

Pham vi checklist nay la nghiem thu local sau P1/P1.5. Khong dung du lieu that trong repo, khong commit `.env`, `webapp/config.json`, file Excel/PDF/DOCX/ZIP hoac du lieu luong/nhan su.

## 1. Chay local

Chay bang PowerShell:

```powershell
.\start_webapp_local.ps1
```

Neu Windows chan script:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\start_webapp_local.ps1
```

Hoac bam dup:

```bat
run_local.bat
```

Mo:

```text
http://127.0.0.1:8501/
```

## 2. Kiem tra health

Mo cac endpoint:

```text
http://127.0.0.1:8501/api/health
http://127.0.0.1:8501/api/health/config
http://127.0.0.1:8501/api/health/files
http://127.0.0.1:8501/api/health/warehouse
```

Ky vong:

- `/api/health`: `OK`
- `/api/health/config`: `OK` neu `.env` da dien day du, `WARN` neu con thieu cau hinh runtime
- `/api/health/files`: `WARN` neu chua gan file runtime, `OK` khi nguon can thiet da co tren may local
- `/api/health/warehouse`: `OK` khi warehouse san sang, `WARN/ERROR` neu chua cai dat hoac chua ket noi duoc

## 3. Kiem tra data-status

Sau khi dang nhap tren dashboard, vao tab:

```text
Dữ liệu
```

Kiem tra bang trang thai:

- Moi dong co buu cuc, cong doan, nguon, thang co du lieu, thang moi nhat, so dong, trang thai va ghi chu.
- User chi thay buu cuc minh duoc phan quyen.
- `OK` hien mau xanh, `WARN` mau vang, `ERROR` mau do.

Co the chay smoke check:

```powershell
python scripts\smoke_check.py
```

Neu `/api/data-status` tra `AUTH`, endpoint dang yeu cau login. Dang nhap bang trinh duyet de kiem tra bang UI; script khong dung mat khau that.

## 4. Kiem tra khong lo thong tin nhay cam

Kiem tra response health va data-status khong co:

- Mat khau, token, cookie, authorization header
- SQL password hoac connection string day du
- Duong dan ca nhan day du neu khong can thiet
- So dien thoai, du lieu luong chi tiet, du lieu nhan su chi tiet
- Google Sheet ID that trong response

Co the dung trinh duyet DevTools Network de xem JSON response.

## 5. Kiem tra truoc khi chuyen LAN

- Local URL `http://127.0.0.1:8501/` chay on dinh.
- `.env` da co cau hinh rieng cua may chay app va khong nam trong Git.
- `webapp/config.json` da doi mat khau mau va khong nam trong Git.
- Health endpoints khong co `ERROR`.
- Data-status khong hien thieu nguon bat buoc cho cac cong doan can van hanh.
- Firewall cho port `8501` da duoc mo trong pham vi LAN can thiet.
- `APP_HOST=0.0.0.0` chi dung khi san sang cho may khac truy cap.

## 6. Cau hinh SQL an toan khi chay LAN

- SQL nguon BCCP co the nam tren nhieu server; cau hinh tung buu cuc bang `OFFICE_<ma_buu_cuc>_SQL_*`.
- Warehouse la database dich rieng; cau hinh bang `WAREHOUSE_SQL_*` va `WAREHOUSE_DB_NAME`.
- `DEFAULT_SQL_*` chi la fallback khi office chua co bien rieng.
- Uu tien trusted connection neu SQL Server cho phep Windows authentication.
- Neu bat buoc dung SQL auth, dung user read-only cho SQL nguon va user rieng cho warehouse dich; khong dung `sa` neu co the.
- Khi dung trusted connection cho office/warehouse, khong can dien username/password cho nguon do.
- Neu dung SQL auth, chi dien username/password trong `.env` tren may chay app.
- Khong commit `.env`, khong gui mat khau qua chat, khong dua connection string day du vao issue/PR/log.
- Kiem tra `/api/health/config` chi tra ve trang thai cau hinh, khong tra ve gia tri mat khau.

Vi du bien `.env`:

```text
WAREHOUSE_SQL_SERVER=
WAREHOUSE_SQL_USERNAME=
WAREHOUSE_SQL_PASSWORD=
WAREHOUSE_SQL_TRUSTED_CONNECTION=false
WAREHOUSE_DB_NAME=TTVH_OPERATION_WAREHOUSE

OFFICE_530100_SQL_SERVER=
OFFICE_530100_SQL_DATABASE=BCCP530100_2024
OFFICE_530100_SQL_USERNAME=
OFFICE_530100_SQL_PASSWORD=
OFFICE_530100_SQL_TRUSTED_CONNECTION=false
```

Kiem tra bang `sqlcmd`:

```powershell
sqlcmd -S <source-server> -d <source-database> -U <readonly-user> -P <password> -Q "SELECT 1"
sqlcmd -S <warehouse-server> -d TTVH_OPERATION_WAREHOUSE -U <warehouse-user> -P <password> -Q "SELECT 1"
```

Neu dung Windows auth/trusted connection, thay `-U ... -P ...` bang `-E`.

## 7. Nghiem thu chuc nang sau v0.2-router-split

Sau P2.11, cac route tang ngoai da duoc tach sang `webapp/routers/*`. Khi chay local, kiem tra lan luot:

- Dang nhap: vao dashboard, dang nhap thanh cong bang user runtime trong `webapp/config.json`; khong dung mat khau mau tren moi truong that.
- Tong quan: mo module tong quan, doi buu cuc/thang neu co quyen, khong co loi 404/500 do route.
- San luong: kiem tra san luong ngay/ca, co cau dich vu, tuyen/qua giang va hom nay tai duoc nhu truoc.
- Van chuyen: mo module van chuyen, kiem tra trang thai OK/WARN phu hop voi nguon local/warehouse.
- Thu gom: mo module thu gom, kiem tra bang tong hop/chi tiet tai duoc hoac hien WARN co kiem soat neu thieu nguon.
- Phat: mo module phat, kiem tra bang tong hop/chi tiet tai duoc hoac hien WARN co kiem soat neu thieu nguon.
- KHL: mo `/khl`, dang nhap neu can, kiem tra summary/by-province/by-bcvh khong 404.
- Tien luong: mo module tien luong, kiem tra `/api/wages` tai duoc sau dang nhap; khong so sanh/commit du lieu luong that.
- Tai bao cao: kiem tra danh sach tai bao cao va mot file mau neu co du lieu test/an toan; xac nhan file tam duoc cleanup.
- Dang xuat: dang xuat va xac nhan cac API can auth tra 401 khi goi lai.

Kiem tra nhanh khong dang nhap:

```powershell
python scripts\smoke_check.py
```

Ket qua `AUTH`/`401` cho route can dang nhap la hop le; `404` tren cac route tren la loi can sua.

## 8. Ghi chu ETL audit

Neu `meta.load_audit` chi dai dien trang thai rebuild gan nhat, nen nang cap sau nay thanh bang lich su ETL rieng, vi du:

- `etl_run_id`
- `dataset_name`
- `started_at`
- `finished_at`
- `status`
- `row_count`
- `warning_count`
- `error_message` da rut gon va khong chua secret
- `source_fingerprint`

Buoc P1.5 chua thay doi schema warehouse lon.
