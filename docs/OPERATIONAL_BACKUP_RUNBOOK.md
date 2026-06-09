# Runbook backup van hanh

## 1. Muc tieu

Backup cac thanh phan van hanh quan trong de co the khoi phuc nhanh khi may chay app gap su co.

## 2. Nhung gi duoc backup

- `.env` neu ton tai
- thu muc `docs`
- thu muc `scripts`
- thu muc `config` neu co
- `webapp/config.json` neu co
- `warehouse_table_counts.json` neu script co the ket noi warehouse DB
- `backup_manifest.json`

## 3. Nhung gi khong dua len GitHub

- toan bo thu muc `backups/`
- file backup chua `.env`
- file `.bak`, `.zip`, `.7z`, `.csv` nhay cam neu sinh ra

## 4. Chay backup thu cong

```powershell
.\scripts\run_backup_operational_logged.ps1
```

Script backup da duoc sua de khong dung `python -c` phuc tap cho phan export warehouse counts.
Thay vao do, script tao file Python tam `_warehouse_counts_export.py` trong thu muc backup timestamp va chay file nay de tranh loi quote/string.

## 5. Kiem tra log backup

```powershell
.\scripts\check_backup_operational_logs.ps1
.\scripts\check_backup_operational_logs.ps1 -Tail 100
```

## 6. Dang ky Task Scheduler

```powershell
.\scripts\register_backup_operational_task.ps1 -At "22:30" -Force
```

## 7. Kiem tra task

```powershell
.\scripts\check_backup_operational_task.ps1
```

## 8. Go task

```powershell
.\scripts\unregister_backup_operational_task.ps1
```

## 9. Khoi phuc thu cong tu backup

- Chon thu muc backup timestamp can dung trong `backups\operational`
- Khoi phuc `.env` ve root repo neu can
- Khoi phuc tai lieu `docs` va `scripts` neu co thay doi nham
- Doi chieu `warehouse_table_counts.json` va `backup_manifest.json` de biet backup da gom du thanh phan chua

## 10. Loi thuong gap

### 10.1 Thieu quyen ghi thu muc backup

- Kiem tra quyen cua tai khoan chay script
- Dam bao ghi duoc vao `backups\operational` va `logs`

### 10.2 Thieu `.env`

- Script chi ghi warning, khong crash
- Kiem tra lai file cau hinh tren may van hanh

### 10.3 Khong ket noi duoc warehouse DB

- Script van backup duoc file cau hinh
- `warehouse_table_counts.json` co the khong duoc tao
- Xem log de phan biet file backup OK nhung DB metadata backup warning

## 11. Theo doi tren giao dien

Tab `Trang thai du lieu` cua webapp co them `Health Check van hanh`.

Tai day co the xem nhanh:

- backup log moi nhat `SUCCESS/WARNING/FAILED`
- co `backup_manifest.json` hay khong
- co `warehouse_table_counts.json` hay khong
- task `TTVH Operational Backup`

Neu backup file thanh cong nhung `warehouse_table_counts.json` warning, giao dien se hien `WARNING` thay vi crash.
- Neu backup file van OK nhung warehouse counts loi, trang thai backup se la `WARNING`, khong phai `SUCCESS`

### 10.4 Thieu `sqlcmd` / `bcp` / `sqlpackage`

- Script backup operational khong phu thuoc bat buoc vao `.bak`
- Neu can backup DB day du, phai bo sung cong cu va quy trinh rieng

### 10.5 O dia day

- Kiem tra dung luong o chua repo va thu muc backup
- Don dep backup cu neu can

### 10.6 File bi khoa

- Kiem tra process khac dang giu file
- Chay lai backup sau khi giai phong file

## 11. Luu y bao mat

- Khong chia se backup chua `.env`
- Khong commit backup
- Nen luu them mot ban backup ngoai o cung/may chu noi bo
- Khong ghi mat khau vao log
