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
- alias tuong thich: `POST /api/attendance/530100/save`
- `GET /api/attendance/530100/export`
- `GET /api/attendance/530100/status?month=YYYY-MM`
- `POST /api/attendance/530100/lock`
- `POST /api/attendance/530100/unlock`
- `GET /api/attendance/530100/history?month=YYYY-MM`
- `GET /api/attendance/530100/wage-preview?month=YYYY-MM`
- `GET /api/attendance/530100/wage-preview/export?month=YYYY-MM`

## Quyen

- User co quyen buu cuc `530100` duoc xem, tao mau, nhap va save
- Chi `admin` duoc `lock` / `unlock`

## Kiem tra du lieu

```powershell
.\scripts\check_attendance_530100_data.ps1
.\scripts\check_attendance_530100_acceptance.ps1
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
3. Nhap va save bang endpoint:
   - `POST /api/attendance/530100`
   - payload chuan:
     - `office_code: "530100"`
     - `month: "YYYY-MM"` hoac `year` + `month`
     - `rows: [...]`
4. Admin khoa thang khi da chot
5. Neu can sua, admin mo khoa co ghi ly do
6. Xuat Excel neu can

## Preview luong tu cham cong

- Chuc nang nay chi o che do `READ_ONLY`.
- Doc du lieu cham cong 530100 theo thang va doi chieu voi luong hien co cua 530100.
- Khong ghi vao payroll chinh.
- Khong sua cong thuc luong, don gia hay schema.
- Mac dinh uu tien xem thang `LOCKED`.
- Neu thang `DRAFT` hoac `UNLOCKED`, man hinh se canh bao: `Du lieu cham cong chua chot, chi xem thu.`
- `wage_preview_amount` co the de `null` neu chua co cong thuc PREVIEW duoc duyet; khi do chi dung de doi chieu.
- Formula status hien tai: `PENDING_APPROVAL`
- Script kiem tra preview:

```powershell
.\scripts\check_attendance_530100_wage_preview.ps1 -Month 2026-06
```

- Tai lieu nghiem thu:
  - `docs/ATTENDANCE_530100_WAGE_PREVIEW_ACCEPTANCE.md`
- Tai lieu de xuat cong thuc:
  - `docs/ATTENDANCE_530100_WAGE_FORMULA_PROPOSAL.md`

## Quy trình nghiệm thu UI

- Quy trình chuẩn:
  - `DRAFT -> LOCKED -> UNLOCKED -> LOCKED`
- Checklist chi tiet:
  - `docs/ATTENDANCE_530100_UI_ACCEPTANCE.md`
- Script ho tro nghiem thu:
  - `.\scripts\check_attendance_530100_acceptance.ps1`

Script acceptance se in:

- storage / legacy / archive
- backup count / latest backup
- month status / row count / warning count
- history count / latest action
- export workbook noi bo co tao duoc va co du sheet khong

Neu thang chua ton tai trong storage, backend se tu tao month record moi o trang thai `DRAFT`, khong tra `notfound`.

## Local storage / session storage tren browser

- Frontend da dung safe storage wrapper, khong doc truc tiep `localStorage` / `sessionStorage` ngoai wrapper.
- Neu trinh duyet chan storage va nem `SecurityError`, man hinh van phai mo duoc.
- Module `Chấm công 530100` khong phu thuoc bat buoc vao `localStorage`.
- Neu can bat debug API tren may noi bo, `debugApi` co the khong luu duoc trong browser bi chan storage; app van chay binh thuong, chi khong nho debug flag qua cac lan reload.
- Neu van thay chuoi mojibake tren UI attendance, `Ctrl + F5` de lay JS moi voi cache-bust `hotfix_frontend_mojibake`.

## Canh bao

- Khong sua tay file JSON khi app dang chay
- Khong dung `temp/attendance_530100` lam storage chinh nua
- Module nay khong thay doi cong thuc luong, don gia, schema warehouse
- Neu UI/API loi, uu tien kiem tra panel canh bao trong man hinh attendance va log/backup count bang script check
