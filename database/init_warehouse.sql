IF DB_ID(N'TTVH_OPERATION_WAREHOUSE') IS NULL
BEGIN
    CREATE DATABASE TTVH_OPERATION_WAREHOUSE;
END
GO

USE TTVH_OPERATION_WAREHOUSE;
GO

IF NOT EXISTS (SELECT 1 FROM sys.schemas WHERE name = N'meta')
    EXEC('CREATE SCHEMA meta');
GO
IF NOT EXISTS (SELECT 1 FROM sys.schemas WHERE name = N'ops')
    EXEC('CREATE SCHEMA ops');
GO
IF NOT EXISTS (SELECT 1 FROM sys.schemas WHERE name = N'mart')
    EXEC('CREATE SCHEMA mart');
GO

IF OBJECT_ID(N'meta.office', N'U') IS NULL
BEGIN
    CREATE TABLE meta.office (
        office_code      varchar(20)   NOT NULL PRIMARY KEY,
        office_name      nvarchar(200) NOT NULL,
        sql_code         varchar(20)   NULL,
        pos_code         varchar(20)   NULL,
        has_sql          bit           NOT NULL DEFAULT 0,
        has_transport    bit           NOT NULL DEFAULT 0,
        has_collection   bit           NOT NULL DEFAULT 0,
        has_delivery     bit           NOT NULL DEFAULT 0,
        has_labor        bit           NOT NULL DEFAULT 0,
        updated_at       datetime2     NOT NULL DEFAULT SYSUTCDATETIME()
    );
END
GO

IF OBJECT_ID(N'meta.labor_directory', N'U') IS NULL
BEGIN
    CREATE TABLE meta.labor_directory (
        employee_key     nvarchar(200) NOT NULL PRIMARY KEY,
        office_code      varchar(20)   NOT NULL,
        office_name      nvarchar(200) NOT NULL,
        employee_code    varchar(50)   NULL,
        employee_name    nvarchar(200) NOT NULL,
        phone            varchar(20)   NULL,
        job_title        nvarchar(200) NULL,
        contract_type    nvarchar(100) NULL,
        process_guess    nvarchar(100) NULL,
        is_mapped        bit           NOT NULL DEFAULT 0,
        updated_at       datetime2     NOT NULL DEFAULT SYSUTCDATETIME()
    );
    CREATE INDEX IX_labor_directory_office ON meta.labor_directory(office_code, employee_name);
END
GO

IF OBJECT_ID(N'meta.pricing_khaithac', N'U') IS NULL
BEGIN
    CREATE TABLE meta.pricing_khaithac (
        unit_code        varchar(50)   NULL,
        unit_name        nvarchar(200) NULL,
        rate_e           decimal(18,2) NOT NULL DEFAULT 0,
        rate_r           decimal(18,2) NOT NULL DEFAULT 0,
        rate_c           decimal(18,2) NOT NULL DEFAULT 0,
        rate_u           decimal(18,2) NOT NULL DEFAULT 0,
        rate_kt1         decimal(18,2) NOT NULL DEFAULT 0,
        rate_phbc        decimal(18,2) NOT NULL DEFAULT 0,
        rate_transit     decimal(18,2) NOT NULL DEFAULT 0
    );
END
GO

IF OBJECT_ID(N'meta.pricing_collection', N'U') IS NULL
BEGIN
    CREATE TABLE meta.pricing_collection (
        office_group_key varchar(100)  NOT NULL,
        vehicle_key      varchar(50)   NOT NULL,
        vehicle_label    nvarchar(100) NOT NULL,
        weight_key       varchar(100)  NOT NULL,
        rate_value       decimal(18,2) NOT NULL DEFAULT 0
    );
    CREATE INDEX IX_pricing_collection_lookup ON meta.pricing_collection(office_group_key, vehicle_key, weight_key);
END
GO

IF OBJECT_ID(N'meta.pricing_transport', N'U') IS NULL
BEGIN
    CREATE TABLE meta.pricing_transport (
        vehicle_label    nvarchar(100) NOT NULL,
        rate_value       decimal(18,2) NOT NULL DEFAULT 0
    );
END
GO

IF OBJECT_ID(N'meta.pricing_xlnv', N'U') IS NULL
BEGIN
    CREATE TABLE meta.pricing_xlnv (
        unit_name        nvarchar(200) NOT NULL,
        rate_cod         decimal(18,2) NOT NULL DEFAULT 0,
        rate_non_cod     decimal(18,2) NOT NULL DEFAULT 0,
        rate_phbc        decimal(18,2) NOT NULL DEFAULT 0
    );
END
GO

IF OBJECT_ID(N'ops.production_item', N'U') IS NULL
BEGIN
    CREATE TABLE ops.production_item (
        office_code      varchar(20)   NOT NULL,
        office_name      nvarchar(200) NOT NULL,
        Loai             varchar(50)   NOT NULL,
        Ca               varchar(10)   NOT NULL,
        Ngay             int           NOT NULL,
        Thang            int           NOT NULL,
        Nam              int           NOT NULL,
        Weight           nvarchar(50)  NULL,
        SoLuong          int           NOT NULL DEFAULT 0
    );
    CREATE INDEX IX_production_item_scope ON ops.production_item(office_code, Nam, Thang, Ngay, Ca);
END
GO

IF OBJECT_ID(N'ops.transit_service', N'U') IS NULL
BEGIN
    CREATE TABLE ops.transit_service (
        office_code      varchar(20)   NOT NULL,
        office_name      nvarchar(200) NOT NULL,
        Ngay             int           NOT NULL,
        Thang            int           NOT NULL,
        Nam              int           NOT NULL,
        Ca               varchar(10)   NOT NULL,
        ServiceCode      varchar(20)   NOT NULL,
        SoTui            int           NOT NULL DEFAULT 0,
        TongSoLuongBuuGui int          NOT NULL DEFAULT 0,
        TongKhoiLuongKg  decimal(18,3) NOT NULL DEFAULT 0
    );
    CREATE INDEX IX_transit_service_scope ON ops.transit_service(office_code, Nam, Thang, Ngay, Ca, ServiceCode);
END
GO

IF OBJECT_ID(N'ops.transit_route', N'U') IS NULL
BEGIN
    CREATE TABLE ops.transit_route (
        office_code      varchar(20)   NOT NULL,
        office_name      nvarchar(200) NOT NULL,
        Ngay             int           NOT NULL,
        Thang            int           NOT NULL,
        Nam              int           NOT NULL,
        Ca               varchar(10)   NOT NULL,
        FromPOSCode      varchar(20)   NOT NULL,
        ToPOSCode        varchar(20)   NOT NULL,
        ServiceCode      varchar(20)   NOT NULL,
        SoTui            int           NOT NULL DEFAULT 0,
        TongSoLuongBuuGui int          NOT NULL DEFAULT 0,
        TongKhoiLuongKg  decimal(18,3) NOT NULL DEFAULT 0,
        Tuyen            nvarchar(100) NOT NULL
    );
    CREATE INDEX IX_transit_route_scope ON ops.transit_route(office_code, Nam, Thang, Ngay, Ca);
END
GO

IF OBJECT_ID(N'ops.transport_detail', N'U') IS NULL
BEGIN
    CREATE TABLE ops.transport_detail (
        DonVi            nvarchar(200) NULL,
        TenTuyen         nvarchar(200) NULL,
        TenLaiXe         nvarchar(200) NULL,
        MaHRM            varchar(50)   NULL,
        LoaiHDLD         nvarchar(100) NULL,
        SoChuyen         int           NOT NULL DEFAULT 0,
        CuLyKm           decimal(18,3) NOT NULL DEFAULT 0,
        KhoiLuongKg      decimal(18,3) NOT NULL DEFAULT 0,
        TienKm           decimal(18,3) NOT NULL DEFAULT 0,
        TienKg           decimal(18,3) NOT NULL DEFAULT 0,
        TongTien         decimal(18,3) NOT NULL DEFAULT 0,
        Thang            int           NOT NULL,
        Nam              int           NOT NULL,
        FileName         nvarchar(260) NULL
    );
    CREATE INDEX IX_transport_scope ON ops.transport_detail(Nam, Thang, DonVi);
END
GO

IF OBJECT_ID(N'ops.transport_detail', N'U') IS NOT NULL
BEGIN
    ALTER TABLE ops.transport_detail ALTER COLUMN TienKm decimal(18,3) NOT NULL;
    ALTER TABLE ops.transport_detail ALTER COLUMN TienKg decimal(18,3) NOT NULL;
    ALTER TABLE ops.transport_detail ALTER COLUMN TongTien decimal(18,3) NOT NULL;
END
GO

IF OBJECT_ID(N'ops.collection_detail', N'U') IS NULL
BEGIN
    CREATE TABLE ops.collection_detail (
        SourceCode       varchar(50)   NULL,
        OfficeName       nvarchar(200) NULL,
        OfficeNameNorm   nvarchar(200) NULL,
        RowType          varchar(20)   NULL,
        LoaiHopDong      nvarchar(100) NULL,
        PhuongTien       nvarchar(100) NULL,
        EmployeeId       varchar(50)   NULL,
        EmployeeName     nvarchar(200) NULL,
        EmployeeHRM      varchar(50)   NULL,
        AcceptedOfficeCode varchar(50) NULL,
        AcceptedOfficeName nvarchar(200) NULL,
        RouteCode        varchar(100)  NULL,
        RouteName        nvarchar(200) NULL,
        CompletionRate   nvarchar(50)  NULL,
        Den2kgCoSo       decimal(18,3) NOT NULL DEFAULT 0,
        Den2kgKhongSo    decimal(18,3) NOT NULL DEFAULT 0,
        Den2kgTong       decimal(18,3) NOT NULL DEFAULT 0,
        Tren2Den5kg      decimal(18,3) NOT NULL DEFAULT 0,
        Tren5Den10kg     decimal(18,3) NOT NULL DEFAULT 0,
        Tren10kg         decimal(18,3) NOT NULL DEFAULT 0,
        TongSanLuong     decimal(18,3) NOT NULL DEFAULT 0,
        DonGiaDen2kg     decimal(18,2) NOT NULL DEFAULT 0,
        DonGiaTren2Den5kg decimal(18,2) NOT NULL DEFAULT 0,
        DonGiaTren5Den10kg decimal(18,2) NOT NULL DEFAULT 0,
        DonGiaTren10kg   decimal(18,2) NOT NULL DEFAULT 0,
        TongTienCong     decimal(18,2) NOT NULL DEFAULT 0,
        Thang            int           NOT NULL,
        Nam              int           NOT NULL,
        FileName         nvarchar(260) NULL
    );
    CREATE INDEX IX_collection_scope ON ops.collection_detail(Nam, Thang, OfficeNameNorm, EmployeeHRM);
END
GO

IF OBJECT_ID(N'ops.delivery_detail', N'U') IS NULL
BEGIN
    CREATE TABLE ops.delivery_detail (
        LadingCode       varchar(50)   NOT NULL,
        office_code      varchar(20)   NOT NULL,
        office_name      nvarchar(200) NOT NULL,
        route_code       varchar(50)   NULL,
        route_name       nvarchar(200) NULL,
        route_group      nvarchar(200) NULL,
        postman_code     varchar(50)   NULL,
        employee_hrm     varchar(50)   NULL,
        employee_name    nvarchar(200) NULL,
        type_code_payroll varchar(100) NULL,
        type_name_payroll nvarchar(200) NULL,
        service_name_payroll nvarchar(250) NULL,
        status_code      varchar(20)   NULL,
        quantity         int           NOT NULL DEFAULT 0,
        weight_kg        decimal(18,3) NOT NULL DEFAULT 0,
        weight_kg_signed decimal(18,3) NOT NULL DEFAULT 0,
        weight_under_2kg decimal(18,3) NOT NULL DEFAULT 0,
        weight_2_15kg    decimal(18,3) NOT NULL DEFAULT 0,
        weight_over_15kg decimal(18,3) NOT NULL DEFAULT 0,
        wage_under_2kg   decimal(38,16) NOT NULL DEFAULT 0,
        wage_2_15kg      decimal(38,16) NOT NULL DEFAULT 0,
        wage_over_15kg   decimal(38,16) NOT NULL DEFAULT 0,
        delivery_wage    decimal(38,16) NOT NULL DEFAULT 0,
        price_group      nvarchar(100) NULL,
        reference_key    nvarchar(250) NULL,
        Thang            int           NOT NULL,
        Nam              int           NOT NULL,
        FileName         nvarchar(260) NULL
    );
    CREATE INDEX IX_delivery_scope ON ops.delivery_detail(office_code, Nam, Thang, postman_code, quantity);
    CREATE INDEX IX_delivery_lading ON ops.delivery_detail(LadingCode, office_code, Thang);
END
GO

IF OBJECT_ID(N'ops.delivery_detail', N'U') IS NOT NULL
BEGIN
    ALTER TABLE ops.delivery_detail ALTER COLUMN wage_under_2kg decimal(38,16) NOT NULL;
    ALTER TABLE ops.delivery_detail ALTER COLUMN wage_2_15kg decimal(38,16) NOT NULL;
    ALTER TABLE ops.delivery_detail ALTER COLUMN wage_over_15kg decimal(38,16) NOT NULL;
    ALTER TABLE ops.delivery_detail ALTER COLUMN delivery_wage decimal(38,16) NOT NULL;
END
GO

IF OBJECT_ID(N'ops.delivery_slp_detail', N'U') IS NULL
BEGIN
    CREATE TABLE ops.delivery_slp_detail (
        LadingCode         varchar(50)    NOT NULL,
        province_code      varchar(20)    NULL,
        district_code      varchar(20)    NULL,
        office_code        varchar(20)    NOT NULL,
        office_name        nvarchar(200)  NOT NULL,
        route_code         varchar(50)    NULL,
        route_name         nvarchar(200)  NULL,
        route_group        nvarchar(200)  NULL,
        postman_code       varchar(50)    NULL,
        employee_hrm       varchar(50)    NULL,
        employee_name      nvarchar(200)  NULL,
        status_code        varchar(20)    NULL,
        type_code_payroll  varchar(100)   NULL,
        type_name_payroll  nvarchar(200)  NULL,
        service_name_payroll nvarchar(250) NULL,
        region_code        varchar(50)    NULL,
        area_code          varchar(20)    NULL,
        service_code       varchar(20)    NULL,
        item_type_code     varchar(50)    NULL,
        status_date        varchar(30)    NULL,
        quantity           int            NOT NULL DEFAULT 0,
        service_pro        varchar(100)   NULL,
        mabc_cn            varchar(20)    NULL,
        mabc_phat          varchar(20)    NULL,
        collection_amount  decimal(18,2)  NOT NULL DEFAULT 0,
        customer_code      varchar(100)   NULL,
        latitude           decimal(18,10) NOT NULL DEFAULT 0,
        longitude          decimal(18,10) NOT NULL DEFAULT 0,
        status_time        varchar(20)    NULL,
        gtgt               nvarchar(200)  NULL,
        confirmed_at_bcp   nvarchar(100)  NULL,
        batch_code         nvarchar(100)  NULL,
        price_group        varchar(20)    NULL,
        reference_key      nvarchar(250)  NULL,
        weight_gram        decimal(18,3)  NOT NULL DEFAULT 0,
        weight_kg          decimal(18,3)  NOT NULL DEFAULT 0,
        weight_kg_signed   decimal(18,3)  NOT NULL DEFAULT 0,
        weight_under_2kg   decimal(18,3)  NOT NULL DEFAULT 0,
        weight_2_15kg      decimal(18,3)  NOT NULL DEFAULT 0,
        weight_over_15kg   decimal(18,3)  NOT NULL DEFAULT 0,
        wage_under_2kg     decimal(38,16) NOT NULL DEFAULT 0,
        wage_2_15kg        decimal(38,16) NOT NULL DEFAULT 0,
        wage_over_15kg     decimal(38,16) NOT NULL DEFAULT 0,
        delivery_wage      decimal(38,16) NOT NULL DEFAULT 0,
        source_day         date           NULL,
        Thang              int            NOT NULL,
        Nam                int            NOT NULL,
        FileName           nvarchar(260)  NULL
    );
    CREATE INDEX IX_delivery_slp_scope ON ops.delivery_slp_detail(office_code, Nam, Thang, source_day, postman_code);
    CREATE INDEX IX_delivery_slp_lading ON ops.delivery_slp_detail(LadingCode, office_code, source_day);
END
GO

IF OBJECT_ID(N'mart.process_wage_month', N'U') IS NULL
BEGIN
    CREATE TABLE mart.process_wage_month (
        office_code      varchar(20)   NOT NULL,
        office_name      nvarchar(200) NOT NULL,
        process_name     nvarchar(100) NOT NULL,
        Thang            int           NOT NULL,
        Nam              int           NOT NULL,
        employee_count   int           NOT NULL DEFAULT 0,
        total_output     int           NOT NULL DEFAULT 0,
        total_weight_kg  decimal(18,3) NOT NULL DEFAULT 0,
        total_trips      int           NOT NULL DEFAULT 0,
        total_wage       decimal(18,2) NOT NULL DEFAULT 0,
        note             nvarchar(500) NULL
    );
    CREATE INDEX IX_mart_process_wage_scope ON mart.process_wage_month(office_code, Nam, Thang, process_name);
END
GO

IF OBJECT_ID(N'mart.employee_wage_month', N'U') IS NULL
BEGIN
    CREATE TABLE mart.employee_wage_month (
        employee_key       nvarchar(200) NOT NULL,
        office_code        varchar(20)   NOT NULL,
        office_name        nvarchar(200) NOT NULL,
        employee_code      varchar(50)   NULL,
        employee_name      nvarchar(200) NOT NULL,
        phone              varchar(20)   NULL,
        job_title          nvarchar(200) NULL,
        contract_type      nvarchar(100) NULL,
        process_guess      nvarchar(100) NULL,
        is_unallocated     bit           NOT NULL DEFAULT 0,
        Thang              int           NOT NULL,
        Nam                int           NOT NULL,
        total_wage         decimal(18,2) NOT NULL DEFAULT 0,
        previous_total_wage decimal(18,2) NOT NULL DEFAULT 0,
        delta_wage         decimal(18,2) NOT NULL DEFAULT 0,
        delta_pct          decimal(18,1) NOT NULL DEFAULT 0,
        explanation        nvarchar(1000) NULL
    );
    CREATE INDEX IX_mart_employee_wage_scope ON mart.employee_wage_month(office_code, Nam, Thang, employee_code, employee_name);
END
GO

IF OBJECT_ID(N'mart.employee_wage_process_month', N'U') IS NULL
BEGIN
    CREATE TABLE mart.employee_wage_process_month (
        employee_key       nvarchar(200) NOT NULL,
        office_code        varchar(20)   NOT NULL,
        office_name        nvarchar(200) NOT NULL,
        employee_code      varchar(50)   NULL,
        employee_name      nvarchar(200) NOT NULL,
        process_name       nvarchar(100) NOT NULL,
        Thang              int           NOT NULL,
        Nam                int           NOT NULL,
        output_count       int           NOT NULL DEFAULT 0,
        total_weight_kg    decimal(18,3) NOT NULL DEFAULT 0,
        total_trips        int           NOT NULL DEFAULT 0,
        wage               decimal(18,2) NOT NULL DEFAULT 0,
        previous_wage      decimal(18,2) NOT NULL DEFAULT 0,
        delta_wage         decimal(18,2) NOT NULL DEFAULT 0,
        note               nvarchar(500) NULL
    );
    CREATE INDEX IX_mart_employee_process_scope ON mart.employee_wage_process_month(office_code, Nam, Thang, employee_key, process_name);
END
GO

IF OBJECT_ID(N'meta.load_audit', N'U') IS NULL
BEGIN
    CREATE TABLE meta.load_audit (
        audit_id          int IDENTITY(1,1) PRIMARY KEY,
        dataset_name      nvarchar(100) NOT NULL,
        row_count         int           NOT NULL DEFAULT 0,
        loaded_at         datetime2     NOT NULL DEFAULT SYSUTCDATETIME(),
        note              nvarchar(500) NULL
    );
END
GO
