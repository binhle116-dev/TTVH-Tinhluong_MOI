# MAIN_REMAINING_DEPENDENCIES

Checkpoint P4.11 sau khi da tach phan lon repository/service ra khoi `webapp/main.py` va giam them dependency registration.

Pham vi tai lieu:
- Chi mo ta dependency con lai trong wiring.
- Khong ghi mat khau, server that, user SQL that, IP noi bo that, token hoac du lieu nghiep vu that.

## Tom tat hien trang

Da bo duoc cac registration sau:
- `register_availability_dependencies(...)`
- `register_transport_repository_dependencies(...)`
- `register_collection_repository_dependencies(...)`
- `register_delivery_repository_dependencies(...)`

Da giam duoc cac registration sau:
- `register_system_dependencies(...)`
- `register_dashboard_service_dependencies(...)`
- `register_operations_service_dependencies(...)`
- `register_report_service_dependencies(...)`
- `register_wages_service_dependencies(...)`

`webapp/main.py` hien con vai tro:
- giu route/business logic chua tach het
- giu mot so helper chung chua co module rieng
- wiring dependency cho nhung service van can callback tu `main.py`

## Da bo duoc trong P4.11

### Availability

- Da bo hoan toan registration.
- Module nay da import truc tiep:
  - `build_days_by_month` tu `webapp.repositories.metadata_repository`
  - `months_for_office` tu `webapp.repositories.production_repository`
  - `transport_months_for_office` tu `webapp.repositories.transport_repository`
  - `collection_months_for_office` tu `webapp.repositories.collection_repository`
  - `delivery_months_for_office` tu `webapp.repositories.delivery_repository`

### Transport / Collection / Delivery repositories

- Da bo registration cho `month_label` va cac provider tu `main.py`.
- Repository hien dung import truc tiep va lazy import noi bo khi can.
- `collection_repository` van dung lazy import `cached_pricing()` de tranh vong import voi `pricing_service`.

### System router

- Da bo `current_date_provider`.
- Health route dung truc tiep `date.today()`.

### Operations service

- Da bo registration cho:
  - `clean_phone_text`
  - `warehouse_ready`
  - `TRANSPORT_RATE_PER_KM`
  - `TRANSPORT_RATE_PER_KG`
- Service nay da import truc tiep:
  - `warehouse_ready` tu `webapp.db`
  - `clean_phone_text` tu `webapp.utils.dataframe`
  - rate constant tu `webapp.repositories.transport_repository`

### Report service

- Da bo registration cho:
  - `current_date`
  - `current_year`
  - `months_for_office`
  - `fetch_item_detail`
  - `fetch_transit_service`
  - `fetch_transit_route`
  - `build_delivery`
  - `build_labor_directory`
  - `clean_phone_text`
  - transport rate constants
- Service nay da import truc tiep tu repository/service moi.

### Dashboard service

- Da bo registration cho:
  - `analysis_data`
  - `fetch_meta`
- Service nay da import truc tiep:
  - `analysis_data` tu `webapp.repositories.production_repository`
  - `fetch_meta` tu `webapp.repositories.metadata_repository`

### Wages service

- Da bo registration cho:
  - `clean_cell_text`
  - `normalize_text`
  - `cached_pricing`
  - `pricing_for_office`
  - `analysis_data`
  - `to_float_series`
  - `build_collection`
  - `build_transport`
  - `build_delivery`
  - `read_ktc1_shift_schedule`
  - `allocate_office_wage_by_shift_schedule`
- Service nay da import truc tiep:
  - pricing tu `webapp.services.pricing_service`
  - operations builders tu `webapp.services.operations_service`
  - production data tu `webapp.repositories.production_repository`
  - KTC1 shift helpers tu `webapp.services.shift_allocation_service`

## Dependency registration con giu

## 1. System router

- Ham registration:
  - `register_system_dependencies(...)`
- Dependency con giu:
  - `build_system_info`
  - `build_data_status`
- Service/router phu thuoc:
  - `webapp.routers.system`
- Co nen tach tiep o P4/P5 khong: Co, nhung do day la callback business-level nen khong uu tien cao.
- Muc rui ro: Low.
- Goi y module dich:
  - `webapp/services/system_service.py`

## 2. Dashboard dependencies

- Ham registration:
  - `register_dashboard_service_dependencies(...)`
- Dependency con giu:
  - `current_date_provider`
  - `shift_labels_provider`
  - `apply_filters`
  - `month_label`
  - `fetch_item_detail_window`
  - `fetch_transit_service_window`
  - `normalize_month`
  - `normalize_shift`
- Service phu thuoc:
  - `webapp.services.dashboard_service`
- Ly do con giu:
  - `SHIFT_LABELS` va mot so helper route-level van nam trong `main.py`
  - window-query helper chua co repository rieng
- Co nen tach o P4/P5 khong: Co.
- Muc rui ro: Medium.
- Goi y module dich:
  - `webapp/repositories/dashboard_window_repository.py`
  - `webapp/services/filter_service.py`
  - `webapp/constants.py`

## 3. Operations dependencies

- Ham registration:
  - `register_operations_service_dependencies(...)`
- Dependency con giu:
  - `normalize_month`
  - `month_label`
  - `build_delivery_sql`
- Service phu thuoc:
  - `webapp.services.operations_service`
- Ly do con giu:
  - `build_delivery_sql` van la business wrapper chua tach
  - `normalize_month` va `month_label` van la helper chung o `main.py`
- Co nen tach o P4/P5 khong: Co.
- Muc rui ro: Medium.
- Goi y module dich:
  - `webapp/services/date_label_service.py`
  - `webapp/services/delivery_service.py`

## 4. Report dependencies

- Ham registration:
  - `register_report_service_dependencies(...)`
- Dependency con giu:
  - `normalize_month`
  - `month_label_provider`
  - `month_window_provider`
  - `build_payroll_board`
  - `build_payroll_v2`
  - `shift_order_provider`
- Service phu thuoc:
  - `webapp.services.report_service`
- Ly do con giu:
  - payroll builders van la nghiep vu nhay cam chua tach sau hon
  - `month_window` va `SHIFT_ORDER` chua co module chung
- Co nen tach o P4/P5 khong: Co.
- Muc rui ro: High.
- Goi y module dich:
  - `webapp/services/payroll_service.py`
  - `webapp/services/date_label_service.py`
  - `webapp/constants.py`

## 5. Wages dependencies

- Ham registration:
  - `register_wages_service_dependencies(...)`
- Dependency con giu:
  - `apply_filters`
  - `normalize_month`
  - `normalize_shift`
  - `month_label`
  - `shift_labels_provider`
- Service phu thuoc:
  - `webapp.services.wages_service`
- Ly do con giu:
  - van can callback cho filter/shift logic o tang app
  - tranh dong vao cong thuc va response trong giai doan P4
- Co nen tach o P4/P5 khong: Co, nhung can rat hep pham vi.
- Muc rui ro: High.
- Goi y module dich:
  - `webapp/services/filter_service.py`
  - `webapp/constants.py`
  - `webapp/services/payroll_service.py`

## Alias tuong thich con giu trong `main.py`

- `main.py` van import lai nhieu helper/service/repository da tach de:
  - tranh vo import cu
  - giu tuong thich voi `scripts/rebuild_warehouse.py`
  - giu wiring hien tai cua test va service

Nhung alias nay khong con la noi chua implementation chinh.

## De xuat thu tu buoc tiep theo

1. Tach helper chung ve date/filter/labels/constants:
   - `normalize_month`
   - `normalize_shift`
   - `month_label`
   - `SHIFT_LABELS`
   - `SHIFT_ORDER`
2. Tach payroll core service/repository theo pham vi hep:
   - `build_payroll_board`
   - `build_payroll_v2`
3. Tach dashboard window repository:
   - `fetch_item_detail_window`
   - `fetch_transit_service_window`
4. Tach `build_delivery_sql` sang service/repository rieng.
5. Sau cung moi xem xet bo them registration con lai.

## Nguyen tac cho P5

- Khong sua cong thuc tinh luong khi giam them coupling.
- Khong doi don gia.
- Khong doi response JSON.
- Moi buoc phai co test import, smoke route 401/not-404 va `pytest`.
