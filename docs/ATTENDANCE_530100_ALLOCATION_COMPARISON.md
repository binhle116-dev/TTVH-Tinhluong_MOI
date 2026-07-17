# So sanh A1/A2 cho preview luong cham cong 530100

## Muc tieu

- So sanh 2 phuong an phan bo read-only cho buu cuc `530100`:
  - `A1_COEFFICIENT_WEIGHTED`
  - `A2_SHIFT_COUNT`
- Khong ghi vao payroll chinh.
- Khong sua cong thuc luong chinh, don gia hay schema.

## API

- `GET /api/attendance/530100/allocation-comparison?month=YYYY-MM`
- `GET /api/attendance/530100/allocation-comparison/export?month=YYYY-MM`

Payload chinh:

- `month`
- `office_code`
- `office_name`
- `total_amount`
- `method_a1`
- `method_a2`
- `rows`
- `summary`
- `recommendation`
- `warnings`
- `generated_at`

## Y nghia so sanh

Moi dong nhan su se co:

- `shift_count`
- `coefficient_sum`
- `a1_weight`, `a1_ratio`, `a1_amount`
- `a2_weight`, `a2_ratio`, `a2_amount`
- `difference_a1_minus_a2`
- `difference_percent`

Tong hop so sanh:

- `employee_count`
- `total_amount`
- `a1_total`
- `a2_total`
- `a1_rounding_difference`
- `a2_rounding_difference`
- `employees_changed_count`
- `recommendation_status`

## Quy tac de xuat

- Neu thang chua `LOCKED` hoac `reconciliation_ready = false`:
  - `recommendation_status = NOT_READY`
  - chua de xuat phuong an chinh thuc
- Neu thang da `LOCKED` va doi soat da san sang:
  - cho phep de xuat `A1_COEFFICIENT_WEIGHTED` o muc `READY_FOR_REVIEW`
  - van chi la de xuat nghiep vu, chua ghi vao luong chinh

## Readiness gate

Script readiness:

```powershell
.\scripts\check_attendance_530100_allocation_readiness.ps1 -Month 2026-06
```

Script in:

- `Month`
- `MonthStatus`
- `ReconciliationReady`
- `PreviewFormulaStatus`
- `AllocationComparisonStatus`
- `ReadyForReview`
- `BlockingReasons`
- `NextActions`

Quy tac:

- `ReadyForReview = true` chi khi:
  - `MonthStatus = LOCKED`
  - `ReconciliationReady = true`
- `PreviewFormulaStatus` co the van la `PENDING_APPROVAL`; muc nay chua co nghia la da chon cong thuc chinh thuc.

Neu chua ready, huong xu ly la:

1. Export template doi soat.
2. Nghiep vu dien classification.
3. Import rule bang `DryRun`.
4. Import rule that.
5. Validate rule.
6. Check reconciliation lai.
7. Neu thang chua khoa, vao UI `Cham cong 530100` va bam `Khoa thang`.

## Export Excel

Workbook xuat so sanh gom 4 sheet:

- `SoSanh_A1_A2`
- `TongHop`
- `KhuyenNghi`
- `CanhBao`

## Script kiem tra

```powershell
.\scripts\check_attendance_530100_allocation_comparison.ps1 -Month 2026-06
.\scripts\check_attendance_530100_allocation_comparison.ps1 -Month 2026-06 -ExportExcelCheck
```

## Ghi chu nghiep vu

- Day la buoc so sanh de nghiep vu xem A1/A2 tren cung mot thang.
- Khong duoc xem day la bang luong chinh thuc.
- Chua chon cong thuc A1/A2 la cong thuc payroll chinh.
