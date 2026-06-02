# Kho Du Lieu Trung Tam TTVH

## Database

- Ten DB: `TTVH_OPERATION_WAREHOUSE`
- SQL Server: `localhost` / trusted connection

## Nhom bang

### Danh muc

- `meta.office`: danh muc buu cuc
- `meta.labor_directory`: danh muc lao dong
- `meta.pricing_khaithac`: don gia Khai thac / Qua giang
- `meta.pricing_collection`: don gia Thu gom
- `meta.pricing_transport`: don gia Van chuyen
- `meta.pricing_xlnv`: don gia XLNV / PHBC
- `meta.load_audit`: nhat ky nap du lieu

### Du lieu cong doan

- `ops.production_item`: san luong Khai thac
- `ops.transit_service`: Qua giang tong hop theo dich vu
- `ops.transit_route`: Qua giang chi tiet theo tuyen
- `ops.transport_detail`: Van chuyen VCC2
- `ops.collection_detail`: Thu gom
- `ops.delivery_detail`: Phat
- `ops.delivery_slp_detail`: Phat chi tiet theo ngay tu nguon SFTP `SLP Chitiet`

### Mart phuc vu webapp

- `mart.process_wage_month`: tong luong theo cong doan / buu cuc / thang
- `mart.employee_wage_month`: tong luong theo lao dong / buu cuc / thang
- `mart.employee_wage_process_month`: luong theo cong doan cua tung lao dong / thang

## Cach refresh du lieu

Chay:

```powershell
python scripts\rebuild_warehouse.py
```

Script se:

- Tao / cap nhat schema DB
- Doc du lieu tu SQL nghiep vu, Google Sheets, Excel, XLSB
- Doc bo sung file SFTP `SLP Chitiet` da dong bo ve local cho cong doan Phat tu thang 04/2026
- Nap lai toan bo bang trung tam
- Ghi nhat ky vao `meta.load_audit`

## Dong bo SFTP cong doan Phat

Dong bo file chi tiet ngay:

```powershell
python scripts\sync_sftp_delivery_slp.py
```

Chay quy trinh hang ngay (dong bo SFTP + refresh warehouse):

```powershell
python scripts\daily_refresh_delivery_khaithac.py
```

## Cach kiem tra nhanh

```powershell
& "C:\Program Files\Microsoft SQL Server\110\Tools\Binn\SQLCMD.EXE" -S localhost -E -d TTVH_OPERATION_WAREHOUSE -Q "SELECT COUNT(*) AS c FROM ops.delivery_detail"
```

## Nguyen tac van hanh

- Webapp uu tien doc tu DB trung tam
- Neu DB trung tam co loi, code van co duong lui ve nguon cu de tranh gian doan
- Du lieu goc van duoc giu nguyen, khong ghi de vao nguon ban dau
