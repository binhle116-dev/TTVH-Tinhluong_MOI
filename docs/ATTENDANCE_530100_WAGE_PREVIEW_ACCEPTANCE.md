# Nghiệm thu preview lương từ chấm công 530100

## 1. Phạm vi nghiệm thu

- Chỉ áp dụng cho `office_code = 530100`
- Chỉ là preview
- Không ghi lương chính
- Không sửa đơn giá
- Không sửa schema
- Không thay công thức lương hiện hữu

## 2. Nguồn dữ liệu

- Chấm công: `data/app_data/attendance_530100/attendance_530100.json`
- Lương hiện có: đọc qua `build_payroll_v2(...)` trong `webapp/services/wages_service.py`
- Khóa ghép: `employee_key`
- Trạng thái tháng: `DRAFT`, `LOCKED`, `UNLOCKED`

## 3. Checklist dữ liệu

- Số lao động trong chấm công
- Số lao động trong lương
- Số lao động khớp hai nguồn
- Số lao động chỉ có trong chấm công
- Số lao động chỉ có trong lương
- Số dòng lương `UNALLOCATED`
- Số dòng chấm công có warning/error
- Trạng thái tháng đã `LOCKED` chưa

## 4. Checklist UI

- Mở được màn hình `Chấm công 530100`
- Bấm `Xem preview lương`
- Bảng preview hiển thị
- Có cảnh báo nếu tháng chưa `LOCKED`
- Bấm `Xuất Excel preview`
- File Excel có đủ 4 sheet
- Sheet ghi chú nêu rõ đây chỉ là preview

## 5. Kết luận nghiệm thu

- Đạt / Chưa đạt
- Các lỗi còn lại
- Điều kiện để chuyển sang mốc tính lương chính thức:
  - chốt được công thức preview
  - xử lý hết lệch dữ liệu attendance-only / payroll-only / unallocated
  - xác nhận tháng đã `LOCKED`
