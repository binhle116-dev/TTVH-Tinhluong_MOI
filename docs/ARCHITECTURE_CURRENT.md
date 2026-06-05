# ARCHITECTURE_CURRENT

Checkpoint kien truc hien tai sau P4.17.

Pham vi:
- Chi mo ta kien truc code hien tai.
- Khong ghi mat khau, server that, user SQL that, IP noi bo that, token hoac du lieu nghiep vu that.

## Tong quan theo tang

```mermaid
flowchart LR
    A["Frontend static pages/js"] --> B["Routers (FastAPI)"]
    B --> C["Services"]
    C --> D["Repositories"]
    C --> E["Utils"]
    D --> F["SQL source BCCP / Warehouse / Excel / Google Sheet"]
    C --> G["config / auth / offices / db"]
```

## Router hien co

- `webapp/routers/auth_routes.py`
- `webapp/routers/dashboard.py`
- `webapp/routers/khl.py`
- `webapp/routers/operations.py`
- `webapp/routers/reports.py`
- `webapp/routers/system.py`
- `webapp/routers/wages.py`

Router duoc include trong [C:\Users\TTVH-LeThanhBinh\Documents\TTVH-Tinhluong_MOI\webapp\main.py](C:\Users\TTVH-LeThanhBinh\Documents\TTVH-Tinhluong_MOI\webapp\main.py).

## Service hien co

- `webapp/services/availability.py`
- `webapp/services/dashboard_service.py`
- `webapp/services/delivery_service.py`
- `webapp/services/filter_date_service.py`
- `webapp/services/khl_service.py`
- `webapp/services/labor_service.py`
- `webapp/services/operations_service.py`
- `webapp/services/pricing_service.py`
- `webapp/services/report_service.py`
- `webapp/services/shift_allocation_service.py`
- `webapp/services/system_status_service.py`
- `webapp/services/wages_service.py`

## Repository hien co

- `webapp/repositories/warehouse_repository.py`
- `webapp/repositories/source_sql_repository.py`
- `webapp/repositories/production_repository.py`
- `webapp/repositories/metadata_repository.py`
- `webapp/repositories/transport_repository.py`
- `webapp/repositories/collection_repository.py`
- `webapp/repositories/delivery_repository.py`
- `webapp/repositories/labor_repository.py`
- `webapp/repositories/dashboard_window_repository.py`

## Tang ho tro nen

- `webapp/config.py`
- `webapp/auth.py`
- `webapp/offices.py`
- `webapp/db.py`
- `webapp/utils/cache.py`
- `webapp/utils/dataframe.py`

## Luong du lieu tong quat

### 1. SQL source / Excel / Google Sheet

- SQL source BCCP:
  - vao `source_sql_repository.py`
  - duoc `production_repository.py` va `dashboard_window_repository.py` su dung
- Excel/Google Sheet:
  - transport vao `transport_repository.py`
  - collection vao `collection_repository.py`
  - delivery vao `delivery_repository.py`
  - labor vao `labor_repository.py`
  - pricing vao `pricing_service.py`

### 2. Repositories

Repositories doc du lieu va tra ve:
- DataFrame thuan
- payload tong hop/co cache
- helper month/status/window

Repositories khong nen chua response JSON API.

### 3. Services

Services nhan du lieu tu repository va:
- ap business rule
- tong hop payload cho router
- tao output cho dashboard, wages, report, health/data-status

### 4. Routers

Routers:
- validate input route/query
- goi service
- tra JSON/FileResponse cho frontend

### 5. Frontend

Frontend trong `webapp/static/` goi:
- auth/session APIs
- dashboard APIs
- operations APIs
- wages APIs
- reports APIs
- system/health/data-status APIs

## Luong warehouse

```mermaid
flowchart LR
    A["scripts/rebuild_warehouse.py"] --> B["TTVH_OPERATION_WAREHOUSE"]
    B --> C["webapp/repositories/warehouse_repository.py"]
    C --> D["webapp/services/system_status_service.py"]
    C --> E["dashboard / wages / availability / labor flows"]
    D --> F["/api/health/warehouse and /api/data-status"]
```

Mo ta:
- `scripts/rebuild_warehouse.py` nap warehouse dich.
- `warehouse_repository.py` la diem truy cap warehouse chinh trong webapp.
- `system_status_service.py` dung warehouse cho health/data-status.
- dashboard/wages/availability co the dung warehouse thong qua repository/service da tach.

## Trang thai dependency registration

- Da bo registration lon o:
  - system router
  - dashboard service
  - operations service
  - wages service
  - report service
- Kien truc hien tai uu tien import truc tiep giua cac module da tach.

## Phan business core con nhay cam

- `webapp/services/wages_service.py`
- `webapp/services/report_service.py`
- `webapp/services/shift_allocation_service.py`

Ly do:
- Chua nen tach sau hon neu chua co test nghiep vu that.
- Day la cum de de gay lech cong thuc/ket qua luong neu refactor sau.

## Tag de xuat

- `v0.4.16-no-major-registration`
- `v0.4.17-architecture-checkpoint`

## Ghi chu thuc thi

- `main.py` hien chu yeu dong vai tro bootstrap app va alias tuong thich.
- Technical debt con lai tap trung o:
  - payroll core
  - report core
  - alias tuong thich cho script/runtime cu
