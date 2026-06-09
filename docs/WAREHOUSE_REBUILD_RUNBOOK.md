# Runbook rebuild warehouse

## 1. Muc tieu

Rebuild warehouse de dong bo cac bang metadata, ops va mart phuc vu dashboard, operations, KHL, wages va report.

## 2. Khi nao can rebuild

- Sau khi cap nhat du lieu nguon
- Sau khi cap nhat file pricing, labor hoac file runtime can thiet
- Sau khi warehouse co dau hieu thieu bang, thieu thang du lieu hoac health `WARN`
- Truoc gio lam viec neu can cap nhat du lieu theo lich van hanh

## 3. Chay thu cong co log

```powershell
.\scripts\run_rebuild_warehouse_logged.ps1
```

Script se:

- kiem tra `.venv\Scripts\python.exe`
- kiem tra import `scripts.rebuild_warehouse`
- tao thu muc `logs` neu chua co
- tao log theo timestamp
- ghi lai thong tin bat dau, ket thuc, exit code, thoi luong
- redirect stdout/stderr vao log va van hien thi ra console
- khong coi rieng Python `DeprecationWarning` hoac warning stderr la loi PowerShell; chi fail theo `ExitCode` thuc te

## 4. Xem log rebuild

```powershell
.\scripts\check_rebuild_warehouse_logs.ps1
```

Xem 100 dong cuoi cua log moi nhat:

```powershell
.\scripts\check_rebuild_warehouse_logs.ps1 -Tail 100
```

In toan bo log moi nhat:

```powershell
.\scripts\check_rebuild_warehouse_logs.ps1 -Latest
```

## 5. Dang ky chay hang ngay

```powershell
.\scripts\register_rebuild_warehouse_task.ps1 -At "05:30"
```

Task mac dinh:

- `TTVH Rebuild Warehouse`

## 6. Kiem tra Task Scheduler

```powershell
.\scripts\check_rebuild_warehouse_task.ps1
```

## 7. Go task

```powershell
.\scripts\unregister_rebuild_warehouse_task.ps1
```

Hoac:

```powershell
.\scripts\unregister_rebuild_warehouse_task.ps1 -Force
```

## 8. Cac bang can kiem tra sau rebuild

- `meta.office`
- `meta.labor_directory`
- `meta.pricing_khaithac`

## 9. Theo doi tren giao dien

Sau khi dang nhap webapp, mo tab `Trang thai du lieu` de xem `Health Check van hanh`.

Muc nay hien:

- trang thai warehouse ready
- row count cac bang warehouse chinh
- log rebuild moi nhat
- log backup moi nhat
- Scheduled Task van hanh

Neu rebuild log moi nhat `FAILED` hoac warehouse `WARNING/FAILED`, can kiem tra lai script rebuild va `.env`.
- `meta.pricing_collection`
- `meta.pricing_transport`
- `ops.production_item`
- `ops.transit_service`
- `ops.transit_route`
- `ops.transport_detail`
- `ops.collection_detail`
- `ops.delivery_detail`
- `mart.process_wage_month`
- `mart.employee_wage_month`
- `mart.employee_wage_process_month`

## 9. Loi thuong gap

### 9.1 SQL source timeout

- Kiem tra ket noi toi SQL source
- Thu lai trong gio it tai
- Xem log moi nhat bang `check_rebuild_warehouse_logs.ps1 -Tail 80`

### 9.2 Warehouse DB khong ket noi duoc

- Kiem tra `.env`
- Kiem tra `WAREHOUSE_SQL_*`
- Kiem tra SQL Server dich dang hoat dong

### 9.3 Thieu `bcp`

- Kiem tra `BCP_PATH` trong `.env`
- Kiem tra `bcp.exe` co ton tai tren may chay hay khong

### 9.4 Thieu `sqlcmd`

- Kiem tra `SQLCMD_PATH` trong `.env`
- Kiem tra `sqlcmd` hoac duong dan day du co ton tai hay khong

### 9.5 Sai `.env`

- Kiem tra ten bien cau hinh
- Khong ghi mat khau vao log
- Khong commit `.env`

### 9.6 Thieu file nguon

- Kiem tra health files
- Kiem tra cac file runtime can thiet
- Kiem tra alias office va mapping neu mot process bi rong

### 9.7 Khong ghi duoc vao thu muc `logs`

- Kiem tra quyen ghi cua tai khoan chay script
- Kiem tra thu muc `logs` co bi khoa boi process khac hay khong

## 10. Luu y bao mat

- Khong ghi mat khau vao log
- Khong commit `.env`
- Khong dung SQL `sa` lau dai neu co the
- Backup warehouse dinh ky
