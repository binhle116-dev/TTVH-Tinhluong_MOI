SET NOCOUNT ON;

/*
    San luong qua giang tai mot POS trung chuyen.

    Dinh nghia qua giang theo yeu cau:
    - Buu cuc dong chuyen thu (FromPOSCode) khac @PosCode
    - Buu cuc nhan chuyen thu (ToPOSCode) khac @PosCode

    Cach tinh duoc chon de tranh dem trung:
    - Lay tren TracePostBag tai POS dang theo doi.
    - Chi lay Status = 4 vi tren du lieu thuc te day la moc "vao khai thac/chia chon"
      va moi tui chi xuat hien 1 lan o moc nay.
    - Khong lay cac status tiep theo (nhu status = 3) vi do la cac buoc sau cua cung 1 tui,
      neu tinh vao se bi nhan doi san luong.

    Ket qua tra ra 3 bang:
    1. Tong hop theo NgayCa / Ca / DichVu
    2. Tong hop theo NgayCa / Ca / Tuyen qua giang (FromPOSCode -> ToPOSCode)
    3. Chi tiet tung tui qua giang

    Chi so san luong:
    - SoTui: so tui qua giang
    - TongSoLuongBuuGui: tong so bua gui trong tui (PostBag.Quantity)
    - TongKhoiLuongKg: tong khoi luong tui (PostBag.Weight)
*/

DECLARE @TuNgay DATE = '2026-03-01';
DECLARE @DenNgay DATE = '2026-04-01';
DECLARE @PosCode VARCHAR(6) = '530100';
DECLARE @StatusQuaGiang INT = 4;

IF OBJECT_ID('tempdb..#TransitFiltered') IS NOT NULL DROP TABLE #TransitFiltered;

;WITH TransitBase AS (
    SELECT
        tp.PostBagIndex,
        tp.FromPOSCode,
        tp.ToPOSCode,
        tp.MailTripType,
        tp.ServiceCode,
        tp.Year,
        tp.MailTripNumber,
        tp.TraceDate,
        NgayCa = CASE
            WHEN CAST(tp.TraceDate AS time) < '05:00:00'
                THEN DATEADD(DAY, -1, CAST(tp.TraceDate AS date))
            ELSE CAST(tp.TraceDate AS date)
        END,
        Ca = CASE
            WHEN CAST(tp.TraceDate AS time) >= '05:00:00'
             AND CAST(tp.TraceDate AS time) <  '13:00:00' THEN 'CA1'
            WHEN CAST(tp.TraceDate AS time) >= '13:00:00'
             AND CAST(tp.TraceDate AS time) <  '21:00:00' THEN 'CA2'
            ELSE 'CA3'
        END,
        tp.Status,
        tp.StatusDescription,
        pb.Quantity,
        pb.Weight,
        pb.PostBagNumber,
        pb.PostBagCode,
        pb.PackagingTime,
        pb.OpeningTime
    FROM dbo.TracePostBag AS tp
    LEFT JOIN dbo.PostBag AS pb
        ON pb.PostBagIndex   = tp.PostBagIndex
       AND pb.FromPOSCode    = tp.FromPOSCode
       AND pb.ToPOSCode      = tp.ToPOSCode
       AND pb.MailTripType   = tp.MailTripType
       AND pb.ServiceCode    = tp.ServiceCode
       AND pb.Year           = tp.Year
       AND pb.MailTripNumber = tp.MailTripNumber
    WHERE tp.POSCode = @PosCode
      AND tp.Status = @StatusQuaGiang
      AND tp.TraceDate >= @TuNgay
      AND tp.TraceDate <  DATEADD(DAY, 1, @DenNgay)
      AND tp.FromPOSCode <> @PosCode
      AND tp.ToPOSCode   <> @PosCode
),
TransitFiltered AS (
    SELECT *
    FROM TransitBase
    WHERE NgayCa >= @TuNgay
      AND NgayCa <  @DenNgay
)
SELECT *
INTO #TransitFiltered
FROM TransitFiltered;

-- 1. Tong hop theo ngay ca / ca / dich vu
SELECT
    Ngay = DAY(tb.NgayCa),
    Thang = MONTH(tb.NgayCa),
    Nam = YEAR(tb.NgayCa),
    tb.NgayCa,
    tb.Ca,
    tb.ServiceCode,
    SoTui = COUNT(*),
    TongSoLuongBuuGui = SUM(ISNULL(tb.Quantity, 0)),
    TongKhoiLuongKg = CAST(SUM(ISNULL(tb.Weight, 0)) AS DECIMAL(18, 3))
FROM #TransitFiltered AS tb
GROUP BY
    tb.NgayCa,
    tb.Ca,
    tb.ServiceCode
ORDER BY
    tb.NgayCa,
    CASE tb.Ca
        WHEN 'CA1' THEN 1
        WHEN 'CA2' THEN 2
        WHEN 'CA3' THEN 3
        ELSE 4
    END,
    tb.ServiceCode;

-- 2. Tong hop theo ngay ca / ca / tuyen qua giang
SELECT
    Ngay = DAY(tb.NgayCa),
    Thang = MONTH(tb.NgayCa),
    Nam = YEAR(tb.NgayCa),
    tb.NgayCa,
    tb.Ca,
    tb.FromPOSCode,
    tb.ToPOSCode,
    tb.ServiceCode,
    SoTui = COUNT(*),
    TongSoLuongBuuGui = SUM(ISNULL(tb.Quantity, 0)),
    TongKhoiLuongKg = CAST(SUM(ISNULL(tb.Weight, 0)) AS DECIMAL(18, 3))
FROM #TransitFiltered AS tb
GROUP BY
    tb.NgayCa,
    tb.Ca,
    tb.FromPOSCode,
    tb.ToPOSCode,
    tb.ServiceCode
ORDER BY
    tb.NgayCa,
    CASE tb.Ca
        WHEN 'CA1' THEN 1
        WHEN 'CA2' THEN 2
        WHEN 'CA3' THEN 3
        ELSE 4
    END,
    tb.FromPOSCode,
    tb.ToPOSCode,
    tb.ServiceCode;

-- 3. Chi tiet tung tui qua giang
SELECT
    Ngay = DAY(tb.NgayCa),
    Thang = MONTH(tb.NgayCa),
    Nam = YEAR(tb.NgayCa),
    tb.NgayCa,
    tb.Ca,
    tb.TraceDate,
    tb.FromPOSCode,
    tb.ToPOSCode,
    tb.ServiceCode,
    tb.PostBagIndex,
    tb.MailTripType,
    tb.Year,
    tb.MailTripNumber,
    tb.PostBagNumber,
    tb.PostBagCode,
    SoLuongBuuGui = ISNULL(tb.Quantity, 0),
    KhoiLuongKg = CAST(ISNULL(tb.Weight, 0) AS DECIMAL(18, 3)),
    tb.Status,
    tb.StatusDescription,
    tb.PackagingTime,
    tb.OpeningTime
FROM #TransitFiltered AS tb
ORDER BY
    tb.NgayCa,
    CASE tb.Ca
        WHEN 'CA1' THEN 1
        WHEN 'CA2' THEN 2
        WHEN 'CA3' THEN 3
        ELSE 4
    END,
    tb.TraceDate,
    tb.FromPOSCode,
    tb.ToPOSCode,
    tb.ServiceCode,
    tb.MailTripNumber,
    tb.PostBagIndex;

-- 4. Doi chieu nhanh
SELECT
    TongSoTuiQuaGiang = COUNT(*),
    TongSoLuongBuuGui = SUM(ISNULL(Quantity, 0)),
    TongKhoiLuongKg = CAST(SUM(ISNULL(Weight, 0)) AS DECIMAL(18, 3))
FROM #TransitFiltered;

DROP TABLE #TransitFiltered;
