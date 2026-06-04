# MAIN_REMAINING_DEPENDENCIES

Checkpoint P3.6 sau khi đã tách router và các service chính khỏi `webapp/main.py`.

Phạm vi tài liệu: chỉ lập bản đồ dependency còn lại để chuẩn bị P4 tách repository/data access. Không ghi mật khẩu, server thật, user SQL thật, IP nội bộ thật, token, file Excel thật hoặc dữ liệu nghiệp vụ thật.

## Tóm tắt hiện trạng

`webapp/main.py` hiện vẫn giữ phần lớn data access và helper nguồn dữ liệu. Các service đã tách nhưng còn nhận dependency từ `main.py` qua registration:

* `webapp.services.dashboard_service.register_dashboard_service_dependencies(...)`
* `webapp.services.operations_service.register_operations_service_dependencies(...)`
* `webapp.services.report_service.register_report_service_dependencies(...)`
* `webapp.services.wages_service.register_wages_service_dependencies(...)`
* `webapp.services.availability.register_availability_dependencies(...)`
* `webapp.routers.system.register_system_dependencies(...)`

P4 nên ưu tiên tách repository/data access theo nguồn dữ liệu trước, rồi mới giảm dependency registration ở các service.

## 1. SQL source/BCCP data access

* Hàm chính còn trong `main.py`:
  * `sql_date`
  * `sql_datetime`
  * `month_window`
  * `analysis_window`
  * `office_machine_filter`
  * `office_machine_filter_sql`
  * `fetch_item_detail_window`
  * `fetch_item_detail_source_window`
  * `fetch_transit_service_source_window`
  * `fetch_transit_route_source`
  * `fetch_item_detail`
  * `fetch_transit_service`
  * `fetch_transit_route`
  * `fetch_meta`
  * `analysis_data`
  * `months_for_office`
  * `build_days_by_month`
* Service đang phụ thuộc:
  * `dashboard_service`
  * `report_service`
  * `wages_service`
  * `availability`
  * `system`
* Có nên tách ở P4 không: Có, ưu tiên cao.
* Mức rủi ro: High.
* Module đích đề xuất:
  * `webapp/repositories/source_sql_repository.py`
  * `webapp/repositories/production_repository.py`
  * `webapp/repositories/transit_repository.py`

## 2. Warehouse query/helper

* Hàm chính còn trong `main.py`:
  * Các nhánh `warehouse_ready()` trong `cached_labor_directory`, `cached_transport`, `cached_delivery`, `cached_collection`, `cached_pricing`
  * `delivery_months_for_office_sql`
  * `build_delivery_monthly_comparison_sql`
  * `build_delivery_sql`
  * `warehouse_status_rows`
  * `build_data_status`
* Service đang phụ thuộc:
  * `operations_service`
  * `report_service`
  * `wages_service`
  * `system`
  * `availability`
* Có nên tách ở P4 không: Có.
* Mức rủi ro: High.
* Module đích đề xuất:
  * `webapp/repositories/warehouse_repository.py`
  * `webapp/repositories/data_status_repository.py`

## 3. Excel/file loaders

* Hàm chính còn trong `main.py`:
  * `is_usable_excel_file`
  * `read_ktc1_shift_schedule`
  * `read_transport_compact_report_file`
  * `read_transport_file`
  * `read_delivery_ct_sheet`
  * `read_delivery_payroll_sheet`
  * `read_delivery_route_sheet`
  * `read_collection_google_workbook`
  * `read_collection_local_workbook`
  * các helper nhận diện file/tháng: `month_from_transport_filename`, `month_from_transport_compact_file`, `month_from_delivery_filename`, `collection_month_from_filename`, `collection_month_from_sheet_name`
* Service đang phụ thuộc:
  * `operations_service`
  * `wages_service`
  * `report_service`
* Có nên tách ở P4 không: Có, sau khi tách SQL/warehouse.
* Mức rủi ro: Medium.
* Module đích đề xuất:
  * `webapp/repositories/excel_repository.py`
  * `webapp/repositories/transport_file_repository.py`
  * `webapp/repositories/delivery_file_repository.py`
  * `webapp/repositories/collection_sheet_repository.py`

## 4. Cache helpers

* Hàm chính còn trong `main.py`:
  * `cached_dataframe`
  * `cached_meta`
  * `cached_labor_directory`
  * `cached_transport`
  * `cached_delivery`
  * `cached_collection`
  * `cached_pricing`
* Service đang phụ thuộc:
  * `dashboard_service`
  * `operations_service`
  * `report_service`
  * `wages_service`
  * `availability`
  * `system`
* Có nên tách ở P4 không: Có, nhưng nên tách sau repository theo nguồn.
* Mức rủi ro: Medium.
* Module đích đề xuất:
  * `webapp/cache.py`
  * `webapp/repositories/cached_repository.py`

## 5. Pricing helpers

* Hàm chính còn trong `main.py`:
  * `cached_pricing`
  * `pricing_for_office`
  * `parse_collection_pricing_sheet`
  * `collection_price_lookup`
  * `add_collection_wages`
  * `collection_weight_bands`
  * `canonical_collection_vehicle`
  * `collection_vehicle_label`
  * `collection_vehicle_order`
* Service đang phụ thuộc:
  * `wages_service`
  * `operations_service`
  * `report_service`
* Có nên tách ở P4 không: Có.
* Mức rủi ro: High, vì ảnh hưởng tiền lương/đơn giá.
* Module đích đề xuất:
  * `webapp/services/pricing_service.py`
  * `webapp/repositories/pricing_repository.py`

## 6. Labor helpers

* Hàm chính còn trong `main.py`:
  * `labor_office_aliases`
  * `resolve_business_office_by_name`
  * `guess_labor_process`
  * `labor_employee_key`
  * `normalize_hrm_code`
  * `normalize_postman_code`
  * `apply_labor_identity_crosswalk`
  * `apply_labor_identity_crosswalk_to_transport`
  * `cached_labor_directory`
  * `clean_cell_text`
  * `clean_phone_text`
* Service đang phụ thuộc:
  * `operations_service`
  * `wages_service`
  * `report_service`
* Có nên tách ở P4 không: Có.
* Mức rủi ro: High, vì ảnh hưởng mapping lao động và payroll.
* Module đích đề xuất:
  * `webapp/services/labor_service.py`
  * `webapp/repositories/labor_repository.py`

## 7. Transport raw data helpers

* Hàm chính còn trong `main.py`:
  * `empty_transport_df`
  * `transport_source_files`
  * `read_transport_compact_report_file`
  * `read_transport_file`
  * `cached_transport`
  * `transport_data`
  * `round_records`
  * `transport_breakdowns`
  * `transport_months_for_office`
  * `build_transport_monthly_comparison`
* Service đang phụ thuộc:
  * `operations_service`
  * `wages_service`
  * `report_service`
  * `system`
  * `availability`
* Có nên tách ở P4 không: Có.
* Mức rủi ro: Medium.
* Module đích đề xuất:
  * `webapp/repositories/transport_repository.py`
  * `webapp/services/transport_service.py`

## 8. Collection raw data helpers

* Hàm chính còn trong `main.py`:
  * `collection_google_month`
  * `collection_source_file_label`
  * `collection_known_aliases`
  * `is_collection_known_office`
  * `collection_office_bucket`
  * `collection_month_from_sheet_name`
  * `parse_collection_google_sheet`
  * `read_collection_google_workbook`
  * `read_collection_local_workbook`
  * `cached_collection`
  * `collection_data`
  * `collection_months_for_office`
  * `build_collection_monthly_comparison`
* Service đang phụ thuộc:
  * `operations_service`
  * `wages_service`
  * `report_service`
  * `system`
  * `availability`
* Có nên tách ở P4 không: Có.
* Mức rủi ro: Medium.
* Module đích đề xuất:
  * `webapp/repositories/collection_repository.py`
  * `webapp/services/collection_service.py`

## 9. Delivery raw data helpers

* Hàm chính còn trong `main.py`:
  * `delivery_source_files`
  * `detect_sheet_header_row`
  * `clean_code_text`
  * `empty_delivery_detail_df`
  * `empty_delivery_payroll_ref_df`
  * `empty_delivery_route_ref_df`
  * `read_delivery_ct_sheet`
  * `read_delivery_payroll_sheet`
  * `read_delivery_route_sheet`
  * `enrich_delivery_detail`
  * `cached_delivery`
  * `delivery_data`
  * `delivery_months_for_office`
  * `delivery_sql_where`
  * `delivery_months_for_office_sql`
  * `build_delivery_monthly_comparison`
  * `build_delivery_monthly_comparison_sql`
  * `build_delivery_sql`
* Service đang phụ thuộc:
  * `operations_service`
  * `wages_service`
  * `report_service`
  * `system`
  * `availability`
* Có nên tách ở P4 không: Có.
* Mức rủi ro: Medium.
* Module đích đề xuất:
  * `webapp/repositories/delivery_repository.py`
  * `webapp/services/delivery_service.py`

## 10. Payroll/wages dependencies

* Hàm chính còn trong `main.py` mà `wages_service.py` đang nhận qua registration:
  * `cached_labor_directory`
  * `clean_cell_text`
  * `normalize_hrm_code`
  * `labor_employee_key`
  * `normalize_text`
  * `cached_pricing`
  * `pricing_for_office`
  * `analysis_data`
  * `apply_filters`
  * `to_float_series`
  * `read_ktc1_shift_schedule`
  * `allocate_office_wage_by_shift_schedule`
  * `build_collection`
  * `build_transport`
  * `build_delivery`
  * `normalize_month`
  * `normalize_shift`
  * `month_label`
* Service đang phụ thuộc:
  * `wages_service`
  * `report_service` qua `build_payroll_board` và `build_payroll_v2`
* Có nên tách ở P4 không: Có, nhưng không sửa công thức.
* Mức rủi ro: High.
* Module đích đề xuất:
  * `webapp/services/wages_service.py` giữ công thức
  * `webapp/services/pricing_service.py`
  * `webapp/services/labor_service.py`
  * `webapp/repositories/payroll_source_repository.py`

## 11. Report dependencies

* Hàm chính còn trong `main.py` mà `report_service.py` đang nhận qua registration:
  * `build_downloads`
  * `normalize_month`
  * `month_label`
  * `months_for_office`
  * `transport_months_for_office`
  * `collection_months_for_office`
  * `delivery_months_for_office`
  * `fetch_item_detail`
  * `fetch_transit_service`
  * `fetch_transit_route`
  * `transport_data`
  * `transport_breakdowns`
  * `build_delivery`
  * `collection_data`
  * `add_collection_wages`
  * `build_payroll_board`
  * `build_payroll_v2`
  * `build_labor_directory`
  * `clean_phone_text`
* Service đang phụ thuộc:
  * `report_service`
* Có nên tách ở P4 không: Có, sau khi tách repository nguồn dữ liệu.
* Mức rủi ro: Medium.
* Module đích đề xuất:
  * `webapp/services/download_service.py`
  * `webapp/services/report_service.py`
  * `webapp/repositories/report_data_repository.py`

## 12. Dashboard dependencies

* Hàm chính còn trong `main.py` mà `dashboard_service.py` đang nhận qua registration:
  * `analysis_data`
  * `apply_filters`
  * `fetch_meta`
  * `month_label`
  * `fetch_item_detail_window`
  * `fetch_transit_service_window`
  * `normalize_month`
  * `normalize_shift`
  * `CURRENT_DATE`
  * `SHIFT_LABELS`
* Service đang phụ thuộc:
  * `dashboard_service`
* Có nên tách ở P4 không: Có.
* Mức rủi ro: Medium.
* Module đích đề xuất:
  * `webapp/services/dashboard_service.py`
  * `webapp/repositories/dashboard_repository.py`

## 13. Operations dependencies

* Hàm chính còn trong `main.py` mà `operations_service.py` đang nhận qua registration:
  * `cached_labor_directory`
  * `clean_phone_text`
  * `cached_transport`
  * `transport_data`
  * `transport_breakdowns`
  * `transport_months_for_office`
  * `build_transport_monthly_comparison`
  * `warehouse_ready`
  * `build_delivery_sql`
  * `cached_delivery`
  * `delivery_data`
  * `delivery_months_for_office`
  * `build_delivery_monthly_comparison`
  * `cached_collection`
  * `collection_data`
  * `collection_months_for_office`
  * `add_collection_wages`
  * `empty_collection_summary_df`
  * `empty_collection_detail_df`
  * `collection_vehicle_order`
  * `is_collection_known_office`
  * `build_collection_monthly_comparison`
  * `TRANSPORT_RATE_PER_KM`
  * `TRANSPORT_RATE_PER_KG`
* Service đang phụ thuộc:
  * `operations_service`
  * `wages_service` gián tiếp qua `build_collection`, `build_transport`, `build_delivery`
  * `report_service`
* Có nên tách ở P4 không: Có.
* Mức rủi ro: Medium.
* Module đích đề xuất:
  * `webapp/services/operations_service.py`
  * `webapp/services/transport_service.py`
  * `webapp/services/collection_service.py`
  * `webapp/services/delivery_service.py`

## Đề xuất thứ tự P4

1. Tách repository SQL/BCCP và warehouse trước:
   * `source_sql_repository.py`
   * `warehouse_repository.py`
2. Tách cache và helper chuẩn hóa dùng chung:
   * `cache.py`
   * `dataframe_utils.py`
3. Tách labor và pricing:
   * `labor_service.py`
   * `pricing_service.py`
4. Tách raw data repositories theo công đoạn:
   * `transport_repository.py`
   * `collection_repository.py`
   * `delivery_repository.py`
5. Giảm dependency registration ở service:
   * `dashboard_service`
   * `operations_service`
   * `wages_service`
   * `report_service`

## Nguyên tắc P4

* Không sửa công thức tính lương khi tách repository.
* Không sửa đơn giá.
* Không đổi response JSON.
* Tách theo từng nhóm nhỏ, mỗi nhóm có test trước và sau.
* Ưu tiên test import, route 401/not-404, và shape response với dependency giả.
