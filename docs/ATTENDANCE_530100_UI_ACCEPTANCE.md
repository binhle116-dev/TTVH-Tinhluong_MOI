# Checklist nghiệm thu UI chấm công 530100

## 1. Khởi động webapp

- Chạy:
  - `.\scripts\check_webapp_lan_runtime.ps1`
- Xác nhận:
  - `ListenStatus = RUNNING`
  - `LocalHttpStatus = 200`

## 2. Truy cập module

- Đăng nhập bằng user có quyền `530100`
- Click menu `Chấm công 530100`
- Kỳ vọng:
  - màn hình hiển thị
  - không 404
  - không `localStorage SecurityError`

## 3. Tải dữ liệu tháng

- Chọn tháng `2026-06`
- Xác nhận:
  - hiển thị dòng chấm công hiện có
  - hiển thị trạng thái tháng `DRAFT`

## 4. Tạo mẫu tháng

- Bấm `Tạo mẫu tháng` khi tháng chưa có
- Kỳ vọng:
  - sinh dữ liệu mẫu
  - không nhân đôi dữ liệu nếu tháng đã có
  - có thông báo rõ nếu không cần tạo mới

## 5. Sửa dữ liệu

- Sửa ghi chú hợp lệ
- Sửa hệ số hợp lệ:
  - `Ca trưởng <= 1.2`
  - `KTV từ 0.7 đến 1.0`
- Bấm `Lưu chấm công`
- Chạy:
  - `.\scripts\check_attendance_530100_data.ps1`
- Xác nhận:
  - lưu thành công
  - `BackupCount` tăng

## 6. Validate dữ liệu

- Nhập `Ca trưởng > 1.2` -> bị chặn/cảnh báo
- Nhập `KTV ngoài 0.7-1.0` -> bị chặn/cảnh báo
- Thiếu `Ca trưởng` trong ca -> cảnh báo
- Một lao động nhiều ca cùng ngày -> cảnh báo

## 7. Chốt tháng

- Bấm `Khóa tháng`
- Xác nhận:
  - trạng thái thành `LOCKED`
  - history có bản ghi `LOCK`

## 8. Chặn sửa khi LOCKED

- Thử sửa dữ liệu khi `LOCKED`
- Kỳ vọng:
  - UI không cho lưu hoặc API trả rõ:
  - `Tháng chấm công đã chốt, không được sửa.`

## 9. Mở khóa

- Admin bấm `Mở khóa`
- Nhập lý do
- Xác nhận:
  - trạng thái thành `UNLOCKED`
  - history có bản ghi `UNLOCK`
  - history có lý do mở khóa

## 10. Sửa sau mở khóa

- Sửa nhẹ dữ liệu
- Lưu lại
- Chạy:
  - `.\scripts\check_attendance_530100_data.ps1`
- Xác nhận:
  - lưu thành công
  - `BackupCount` tăng thêm

## 11. Chốt lại

- Khóa tháng lần nữa
- Xác nhận:
  - trạng thái quay lại `LOCKED`
  - history đầy đủ chuỗi `SAVE -> LOCK -> UNLOCK -> SAVE -> LOCK`

## 12. Xuất Excel

- Bấm `Xuất Excel`
- Xác nhận file có các sheet:
  - `ChamCong_530100`
  - `DanhSach_LaoDong_530100`
  - `QuyDinh_HeSo`
  - `TongHop`
  - `TrangThaiThang`
- Xác nhận:
  - có dữ liệu tháng
  - `office_code = 530100`
  - có trạng thái tháng

## Lệnh hỗ trợ nghiệm thu

```powershell
.\scripts\check_webapp_lan_runtime.ps1
.\scripts\check_attendance_530100_data.ps1
.\scripts\check_attendance_530100_acceptance.ps1
```
