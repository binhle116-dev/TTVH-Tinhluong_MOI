# Đề xuất công thức preview lương từ chấm công 530100

## Nguyên tắc chung

- Đây là tài liệu đề xuất, chưa phải công thức chính thức
- Chưa ghi vào lương chính
- Không sửa đơn giá
- Không sửa schema
- Cần người dùng/nghiệp vụ duyệt trước khi triển khai tính tiền thật

## Phương án A - Phân bổ tương đối trong nội bộ quỹ lương hiện có

### Mô tả

- Giữ nguyên tổng quỹ lương hiện có của nhóm 530100
- Dùng tổng hệ số / số ca từ chấm công để phân bổ lại tương đối giữa các lao động
- Không làm tăng tổng lương tháng

### Ưu điểm

- An toàn về tổng quỹ lương
- Không cần thay đổi đơn giá
- Phù hợp giai đoạn chuyển tiếp

### Nhược điểm

- Người này tăng thì người khác giảm
- Chỉ là cơ chế phân bổ nội bộ, không phản ánh đầy đủ bản chất từng công đoạn

## Phương án B - Nhân hệ số lên đơn giá / ca / ngày công

### Mô tả

- Áp hệ số chấm công như hệ số nhân trực tiếp lên đơn giá hoặc một mức tiền chuẩn theo ca
- Có thể làm thay đổi tổng tiền preview

### Ưu điểm

- Phản ánh rõ hơn trách nhiệm `Ca trưởng` và `KTV`
- Dễ giải thích theo logic hệ số thưởng/phụ cấp

### Nhược điểm

- Cần duyệt rõ công thức
- Cần kiểm soát tổng quỹ lương
- Dễ phát sinh chênh lệch lớn nếu dữ liệu chấm công chưa ổn định

## Phương án C - Chỉ preview chỉ số, chưa tính tiền

### Mô tả

- Giữ như hiện tại
- Chỉ hiển thị số ca, hệ số, cảnh báo lệch dữ liệu và lương hiện có
- `wage_preview_amount` để `null`

### Ưu điểm

- An toàn tuyệt đối
- Không gây hiểu nhầm là đã có công thức chính thức
- Phù hợp giai đoạn nghiệm thu dữ liệu

### Nhược điểm

- Chưa ra được số tiền preview
- Người dùng phải duyệt bước tiếp theo trước khi dùng để ra quyết định tiền lương

## Khuyến nghị hiện tại

- Giữ hệ thống ở **Phương án C**
- Chỉ chuyển sang A hoặc B sau khi:
  - tháng đã `LOCKED`
  - xử lý xong lệch dữ liệu
  - nghiệp vụ duyệt chính thức công thức preview
