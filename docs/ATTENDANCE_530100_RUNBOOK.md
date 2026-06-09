# Runbook cham cong 530100

## Muc tieu

Module `Chấm công 530100` luu du lieu noi bo cho buu cuc `530100`, khong ghi vao warehouse va khong noi truc tiep vao payroll.

## Storage

- File chinh:
  - `data/app_data/attendance_530100/attendance_530100.json`
- Backup truoc moi lan save:
  - `data/app_data/attendance_530100/backups/attendance_530100_YYYYMMDD_HHMMSS_microseconds.json`
- Legacy path cu:
  - `temp/attendance_530100/attendance_530100.json`

He thong se soft-migrate tu file legacy sang file moi neu file moi chua ton tai.

## Trang thai thang

- `DRAFT`: trang thai mac dinh, cho phep sua va save
- `LOCKED`: khoa thang, chi cho xem va xuat Excel
- `UNLOCKED`: admin mo khoa lai de sua, can khoa lai sau khi kiem tra

## API

- `GET /api/attendance/530100/labor`
- `GET /api/attendance/530100/template`
- `GET /api/attendance/530100`
- `POST /api/attendance/530100`
- `GET /api/attendance/530100/export`
- `GET /api/attendance/530100/status?month=YYYY-MM`
- `POST /api/attendance/530100/lock`
- `POST /api/attendance/530100/unlock`
- `GET /api/attendance/530100/history?month=YYYY-MM`

## Quyen

- User co quyen buu cuc `530100` duoc xem, tao mau, nhap va save
- Chi `admin` duoc `lock` / `unlock`

## Kiem tra du lieu

```powershell
.\scripts\check_attendance_530100_data.ps1
```

Script se hien:

- file storage moi co ton tai khong
- file legacy co ton tai khong
- legacy da archive chua
- so backup hien co
- backup moi nhat la file nao
- tung thang dang co status gi va bao nhieu dong

## Archive legacy an toan

Dry-run:

```powershell
.\scripts\archive_legacy_attendance_530100.ps1 -DryRun
```

Archive that:

```powershell
.\scripts\archive_legacy_attendance_530100.ps1
```

Hoac bo qua xac nhan:

```powershell
.\scripts\archive_legacy_attendance_530100.ps1 -Force
```

Script se:

- copy legacy vao `data/app_data/attendance_530100/legacy_archive/`
- chi di chuyen legacy sau khi copy thanh cong
- dua file cu vao `temp/attendance_530100/archived/`
- ghi log vao `logs/attendance_530100_archive_*.log`

## Van hanh

1. Chon thang
2. Tao mau hoac tai lai du lieu da luu
3. Nhap va save
4. Admin khoa thang khi da chot
5. Neu can sua, admin mo khoa co ghi ly do
6. Xuat Excel neu can

## Canh bao

- Khong sua tay file JSON khi app dang chay
- Khong dung `temp/attendance_530100` lam storage chinh nua
- Module nay khong thay doi cong thuc luong, don gia, schema warehouse
