# Bien ban nghiem thu chay LAN webapp TTVH

## 1. Thoi diem nghiem thu

- Ngay: 2026-06-08
- Mui gio: Asia/Saigon

## 2. Moi truong nghiem thu

- May chu chay app: may Windows noi bo van hanh TTVH
- Local URL: `http://127.0.0.1:8501/`
- LAN URL: `http://10.47.33.10:8501/`
- Port: `8501`
- Firewall rule: `TTVH WebApp 8501`
- Python virtualenv: `.venv`
- Warehouse DB: `TTVH_OPERATION_WAREHOUSE`

## 3. Cau hinh van hanh

- `APP_HOST=0.0.0.0`
- `APP_PORT=8501`
- `APP_COOKIE_SECURE=false` khi chay HTTP noi bo

Ghi chu:

- App da bind thanh cong `0.0.0.0:8501`
- Truy cap local va LAN deu hoat dong
- Khong dua `.env`, mat khau, token hoac thong tin SQL nhay cam vao tai lieu nay

## 4. Ket qua kiem tra

- Dang nhap: OK
- Tong quan: OK
- San luong: OK
- Van chuyen: OK
- Thu gom: OK, co empty-state/warning khi chua co du lieu
- Phat: OK, co empty-state/warning khi chua co du lieu
- KHL: OK
- Tien luong: OK
- Tai bao cao: OK
- Dang xuat: OK
- Truy cap tu may khac trong LAN: OK

## 5. Ket luan nghiem thu

- Dat nghiem thu chay LAN noi bo

## 6. Rui ro con lai

- Khong nen dung tai khoan SQL `sa` lau dai
- Can backup `.env`
- Can backup warehouse
- Thu gom/Phat phu thuoc du lieu nguon runtime
- Mot so mapping lao dong van con `UNMAPPED` va can xac nhan nghiep vu

## 7. Khuyen nghi tiep theo

- Tao tai khoan SQL rieng cho app
- Tao script khoi dong app chuan hoa cho van hanh
- Can nhac tao Windows service
- Lap lich rebuild warehouse
- Lap lich backup
