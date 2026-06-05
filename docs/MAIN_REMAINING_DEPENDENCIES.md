# MAIN_REMAINING_DEPENDENCIES

Checkpoint P4.17 sau khi da bo cac dependency registration lon khoi `system`, `dashboard`, `operations`, `wages` va `report`.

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
- `register_system_dependencies(...)` (da bo hoan toan)
- `register_dashboard_service_dependencies(...)` (da bo hoan toan)
- `register_operations_service_dependencies(...)` (da bo hoan toan)
- `register_report_service_dependencies(...)` (da bo hoan toan)
- `register_wages_service_dependencies(...)` (da bo hoan toan)

`webapp/main.py` hien con vai tro:
- giu alias tuong thich cho mot so helper/service da tach
- include router FastAPI
- giu mot phan business core nhay cam chua tach het, chu yeu la payroll/report

## Ket luan ve dependency registration

- Khong con dependency registration lon o:
  - `webapp.routers.system`
  - `webapp.services.dashboard_service`
  - `webapp.services.operations_service`
  - `webapp.services.wages_service`
  - `webapp.services.report_service`
- Cac service/router tren da import truc tiep repository/service can thiet.
- Phan con lai khong phai bai toan wiring nua ma la bai toan chia nho business core.

## Da bo duoc trong P4.11

### System router

- Da bo hoan toan `register_system_dependencies(...)`.
- `build_system_info` va `build_data_status` da duoc tach sang `webapp.services.system_status_service`.
- `webapp.routers.system` da import truc tiep service moi, khong con callback registration tu `main.py`.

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
  - filter/date/shift helpers tu `webapp.services.filter_date_service`

### Filter/date/shift service

- Da tach khoi `main.py` sang `webapp.services.filter_date_service`.
- Gom:
  - `CURRENT_DATE`
  - `CURRENT_YEAR`
  - `SHIFT_LABELS`
  - `SHIFT_ORDER`
  - `normalize_month`
  - `normalize_shift`
  - `month_label`
  - `month_window`
  - `analysis_window`
  - `apply_filters`
- Dashboard, wages, report, operations va mot phan production/metadata da import truc tiep tu service nay.

### Dashboard window repository

- Da tach `fetch_item_detail_window` va `fetch_transit_service_window` sang `webapp.repositories.dashboard_window_repository`.
- `dashboard_service` da import truc tiep tu repository nay.
- `register_dashboard_service_dependencies(...)` da bo hoan toan.

## Dependency registration con giu

- Khong con dependency registration lon can xu ly tiep trong cum router/service chinh.
- Neu co registration/phu thuoc con lai trong tuong lai, uu tien xu ly sau khi co test nghiep vu that cho payroll/report.

## 1. System router

- Ham registration:
  - khong con
- Dependency con giu:
  - khong con dependency registration
- Service/router phu thuoc:
  - `webapp.routers.system`
- Ly do con giu:
  - `build_system_info` va `build_data_status` da tach sang `webapp.services.system_status_service`
- Co nen tach tiep o P4/P5 khong: Khong can cho wiring; chi can tach them neu muon chia nho service status theo health/data-status.
- Muc rui ro: Low.
- Goi y module dich:
  - `webapp/services/system_status_service.py`

## 2. Dashboard dependencies

- Ham registration:
  - khong con
- Dependency con giu:
  - khong con dependency registration
- Service phu thuoc:
  - `webapp.services.dashboard_service`
- Ly do con giu:
  - service da import truc tiep metadata, production, filter/date/shift va dashboard window repository
- Co nen tach o P4/P5 khong: Khong can cho wiring; chi can tach them neu muon chia nho service theo sub-domain.
- Muc rui ro: Low.
- Goi y module dich:
  - `webapp/services/today_window_service.py` neu can chia nho them

## 3. Operations dependencies

- Ham registration:
  - khong con
- Dependency con giu:
  - khong con dependency registration
- Service phu thuoc:
  - `webapp.services.operations_service`
- Ly do con giu:
- `operations_service` da import truc tiep `build_delivery_sql` tu `webapp.services.delivery_service`
- Co nen tach o P4/P5 khong: Khong can cho wiring; chi can tach them neu muon chia nho service delivery/business sau nay.
- Muc rui ro: Low.
- Goi y module dich:
  - `webapp/services/delivery_service.py`

## 4. Report dependencies

- Ham registration:
  - khong con
- Dependency con giu:
  - khong con dependency registration
- Service phu thuoc:
  - `webapp.services.report_service`
- Ly do con giu:
  - `report_service` da import truc tiep `build_payroll_board` va `build_payroll_v2` tu `webapp.services.wages_service`
- Co nen tach o P4/P5 khong: Co, nhung la de chia nho payroll core thay vi giai quyet wiring.
- Muc rui ro: Medium.
- Goi y module dich:
  - `webapp/services/payroll_service.py`
  - `webapp/services/date_label_service.py`
  - `webapp/constants.py`

## 5. Wages dependencies

- Ham registration:
  - khong con
- Dependency con giu:
  - khong con dependency registration
- Service phu thuoc:
  - `webapp.services.wages_service`
- Ly do con giu:
  - service da import truc tiep `filter_date_service`
- Co nen tach o P4/P5 khong: Khong can cho wiring; chi can tach tiep payroll core neu muon giam kich thuoc service.
- Muc rui ro: Medium.
- Goi y module dich:
  - `webapp/services/payroll_service.py`

## Alias tuong thich con giu trong `main.py`

- `main.py` van import lai nhieu helper/service/repository da tach de:
  - tranh vo import cu
  - giu tuong thich voi `scripts/rebuild_warehouse.py`
  - giu wiring hien tai cua test va service

Nhung alias nay khong con la noi chua implementation chinh.

Alias dang co gia tri nhieu nhat:
- `build_system_info`
- `build_data_status`
- `build_delivery_sql`
- `fetch_item_detail_window`
- `fetch_transit_service_window`

Khuyen nghi:
- Khong xoa alias nay neu chua quet het script/runtime ben ngoai.

## Payroll/report core logic con tap trung trong service

- `webapp.services.wages_service`
  - van giu payroll builders va business logic tinh luong nhay cam
- `webapp.services.report_service`
  - van giu wrapper xuat file Excel/PDF-like workflows cho payroll/report

Danh gia:
- Day khong con la technical debt ve wiring.
- Day la technical debt ve kich thuoc service va do tap trung business rule.

Khuyen nghi:
- Chi tach tiep khi da co test nghiep vu that, snapshot output hoac bo du lieu doi chieu.

## Technical debt con lai

- Payroll core va report core van lon.
- Mot so alias tuong thich trong `main.py` van can de tranh vo import cu.
- `scripts/rebuild_warehouse.py` van phu thuoc vao mot so helper cap service de giu backward compatibility.

Muc do:
- Medium ve maintainability
- Low ve wiring

## Nhung phan khong nen refactor tiep neu chua co test nghiep vu that

- `build_payroll_board`
- `build_payroll_v2`
- `build_wages_for_office`
- cac ham tao report payroll/payslip
- logic phan bo KTC1 theo ca
- logic don gia va giai thich bien dong payroll

## De xuat thu tu buoc tiep theo

1. Bo sung test nghiep vu cho payroll/report:
   - snapshot output
   - sample fixture gia lap theo office/thang
2. Sau do moi tach payroll core service/repository theo pham vi hep:
   - `build_payroll_board`
   - `build_payroll_v2`
3. Neu can, tach tiep report core thanh builder/repository rieng sau khi co test bao ve.

## Nguyen tac cho P5

- Khong sua cong thuc tinh luong khi giam them coupling.
- Khong doi don gia.
- Khong doi response JSON.
- Moi buoc phai co test import, smoke route 401/not-404 va `pytest`.
