SET NOCOUNT ON;

/*
    Bao cao san luong theo ca - ban viet lai sach va an toan hon.

    Cac diem chinh so voi script cu:
    1. Khai bao bien dung thu tu, dung kieu DATE thay vi CHAR.
    2. Loc thoi gian theo dang [>= TuNgay, < DenNgay) de khong bi mat du lieu o dau ky/cuoi ky.
    3. Tinh "NgayCa" dung cho ca 3: du lieu 00:00-04:59 duoc quy ve ngay truoc.
    4. Dung CTE chung cho TraceItem, tranh lap lai 10+ lan cung mot doan query.
    5. Loai bo trung lap trong CUNG 1 ItemCode + NgayCa + Ca bang ROW_NUMBER().
       Day la nguon sai so lon nhat trong script cu.
    6. Dung EXISTS/LEFT JOIN thay cho IN/NOT IN de tranh loi do NULL va de doc hon.
    7. Giu du lieu phan loai theo huong nghiep vu:
       R/E/C/U/KT1, TN/QT, COD va nac trong luong.

    Luu y ve COD:
    - Script uu tien nhan dien COD qua ValueAddedServiceItem(ValueAddedServiceCode='COD').
    - Neu don vi su dung co che khac de danh dau COD, thay logic trong CTE CodItems.
*/

DECLARE @TuNgay DATE = '2026-01-01';
DECLARE @DenNgay DATE = '2026-02-01';
DECLARE @PosCode VARCHAR(6) = '530100';
DECLARE @TenMayLoaiTru VARCHAR(30) = '530100-HUE';
DECLARE @LoaiTrungTrongCa BIT = 1;   -- 1 = chi giu 1 lan quet / Item / NgayCa / Ca

IF OBJECT_ID('tempdb..#BANGDULIEU_CHITIET') IS NOT NULL DROP TABLE #BANGDULIEU_CHITIET;
IF OBJECT_ID('tempdb..#TONGHOP_THEONHOM') IS NOT NULL DROP TABLE #TONGHOP_THEONHOM;

;WITH TraceBase AS (
    SELECT
        t.ItemCode,
        t.TraceDate,
        NgayCa = CASE
            WHEN CAST(t.TraceDate AS time) < '05:00:00'
                THEN DATEADD(DAY, -1, CAST(t.TraceDate AS date))
            ELSE CAST(t.TraceDate AS date)
        END,
        Ca = CASE
            WHEN CAST(t.TraceDate AS time) >= '05:00:00'
             AND CAST(t.TraceDate AS time) <  '13:00:00' THEN 'CA1'
            WHEN CAST(t.TraceDate AS time) >= '13:00:00'
             AND CAST(t.TraceDate AS time) <  '21:00:00' THEN 'CA2'
            ELSE 'CA3'
        END,
        rn = ROW_NUMBER() OVER (
            PARTITION BY
                t.ItemCode,
                CASE
                    WHEN CAST(t.TraceDate AS time) < '05:00:00'
                        THEN DATEADD(DAY, -1, CAST(t.TraceDate AS date))
                    ELSE CAST(t.TraceDate AS date)
                END,
                CASE
                    WHEN CAST(t.TraceDate AS time) >= '05:00:00'
                     AND CAST(t.TraceDate AS time) <  '13:00:00' THEN 'CA1'
                    WHEN CAST(t.TraceDate AS time) >= '13:00:00'
                     AND CAST(t.TraceDate AS time) <  '21:00:00' THEN 'CA2'
                    ELSE 'CA3'
                END
            ORDER BY t.TraceDate, t.TraceIndex, t.TransferMachine
        )
    FROM dbo.TraceItem AS t
    WHERE t.Status = 2
      AND t.PosCode = @PosCode
      AND ISNULL(t.TransferMachine, '') <> @TenMayLoaiTru
      AND t.TraceDate >= @TuNgay
      AND t.TraceDate <  @DenNgay
),
TraceFiltered AS (
    SELECT
        ItemCode,
        TraceDate,
        NgayCa,
        Ca
    FROM TraceBase
    WHERE @LoaiTrungTrongCa = 0
       OR rn = 1
),
CodItems AS (
    SELECT DISTINCT v.ItemCode
    FROM dbo.ValueAddedServiceItem AS v
    WHERE v.ValueAddedServiceCode = 'COD'

    UNION

    SELECT i.ItemCode
    FROM dbo.Item AS i
    WHERE ISNULL(i.CODPayment, 0) = 1
),
Classified AS (
    SELECT
        tf.NgayCa,
        Ngay = DAY(tf.NgayCa),
        Thang = MONTH(tf.NgayCa),
        Nam = YEAR(tf.NgayCa),
        tf.Ca,
        a.ItemCode,
        a.ServiceCode,
        a.ItemTypeCode,
        ISNULL(a.isDomestic, 0) AS IsDomestic,
        IsCOD = CASE WHEN c.ItemCode IS NOT NULL THEN 1 ELSE 0 END,
        RawWeight = a.Weight,
        NhomDichVu = CASE
            WHEN LEFT(a.ItemCode, 1) = 'M' THEN 'KT1'
            WHEN a.ServiceCode = 'R' AND LEFT(a.ItemCode, 1) IN ('R', 'L') THEN 'R'
            WHEN a.ServiceCode = 'E' AND LEFT(a.ItemCode, 1) = 'E' THEN 'E'
            WHEN a.ServiceCode = 'C' THEN 'C'
            WHEN a.ServiceCode IN ('U', 'P') THEN 'U'
            ELSE NULL
        END,
        Loai = CASE
            WHEN LEFT(a.ItemCode, 1) = 'M' THEN 'KT1'

            WHEN a.ServiceCode = 'R' AND LEFT(a.ItemCode, 1) IN ('R', 'L') AND ISNULL(a.isDomestic, 0) = 0 THEN 'R_QT'
            WHEN a.ServiceCode = 'R' AND LEFT(a.ItemCode, 1) IN ('R', 'L') AND c.ItemCode IS NOT NULL THEN 'R_COD'
            WHEN a.ServiceCode = 'R' AND LEFT(a.ItemCode, 1) IN ('R', 'L') AND ISNULL(a.isDomestic, 0) = 1 THEN 'R_TN'

            WHEN a.ServiceCode = 'E' AND LEFT(a.ItemCode, 1) = 'E' AND ISNULL(a.isDomestic, 0) = 0 THEN 'E_QT'
            WHEN a.ServiceCode = 'E' AND LEFT(a.ItemCode, 1) = 'E' AND c.ItemCode IS NOT NULL THEN 'E_COD'
            WHEN a.ServiceCode = 'E' AND LEFT(a.ItemCode, 1) = 'E' AND ISNULL(a.isDomestic, 0) = 1 THEN 'E_TN'

            WHEN a.ServiceCode = 'C' AND ISNULL(a.isDomestic, 0) = 0 THEN 'C_QT'
            WHEN a.ServiceCode = 'C' AND c.ItemCode IS NOT NULL THEN 'C_COD'
            WHEN a.ServiceCode = 'C' AND ISNULL(a.isDomestic, 0) = 1 THEN 'C_TN'

            WHEN a.ServiceCode IN ('U', 'P') AND ISNULL(a.isDomestic, 0) = 0 THEN 'U_QT'
            WHEN a.ServiceCode IN ('U', 'P') AND c.ItemCode IS NOT NULL THEN 'U_COD'
            WHEN a.ServiceCode IN ('U', 'P') AND ISNULL(a.isDomestic, 0) = 1 THEN 'U_TN'

            ELSE NULL
        END,
        Weight = CASE
            WHEN a.ServiceCode IN ('U', 'P') THEN
                CASE
                    WHEN ISNULL(a.Weight, 0) <= 2000 THEN '<=2kg'
                    WHEN ISNULL(a.Weight, 0) <= 10000 THEN '>2kg - <=10kg'
                    ELSE '>10kg'
                END
            ELSE
                CASE
                    WHEN ISNULL(a.Weight, 0) <= 2000 THEN '<=2kg'
                    ELSE '>2kg'
                END
        END
    FROM TraceFiltered AS tf
    INNER JOIN dbo.Item AS a
        ON a.ItemCode = tf.ItemCode
    LEFT JOIN CodItems AS c
        ON c.ItemCode = a.ItemCode
)
SELECT
    Loai,
    Ca,
    Ngay,
    Thang,
    Nam,
    Weight,
    SoLuong = COUNT(*)
INTO #BANGDULIEU_CHITIET
FROM Classified
WHERE Loai IS NOT NULL
GROUP BY
    Loai,
    Ca,
    Ngay,
    Thang,
    Nam,
    Weight;

-- 1. Bang chi tiet giong script cu, nhung da loai trung trong cung ca
SELECT *
FROM #BANGDULIEU_CHITIET
ORDER BY
    Ca,
    Loai,
    Nam,
    Thang,
    Ngay,
    CASE Weight
        WHEN '<=2kg' THEN 1
        WHEN '>2kg' THEN 2
        WHEN '>2kg - <=10kg' THEN 3
        WHEN '>10kg' THEN 4
        ELSE 5
    END;

-- 2. Bang tong hop nhom theo dung tinh than phan tong hop cu
;WITH Grouped AS (
    SELECT
        Ca,
        Ngay,
        STT_Loai = CASE
            WHEN Weight = '<=2kg' AND Loai IN ('R_TN', 'C_TN', 'C_COD', 'U_TN') THEN 1
            WHEN Loai = 'R_QT' THEN 2
            WHEN Weight IN ('>2kg', '>2kg - <=10kg')
                 AND Loai IN ('C_TN', 'C_COD', 'U_TN', 'E_TN', 'E_COD', 'E_QT') THEN 3
            WHEN Loai = 'C_QT' THEN 4
            WHEN Weight = '<=2kg'
                 AND Loai IN ('E_TN', 'E_COD', 'E_QT', 'HT') THEN 5
            WHEN Weight = '>10kg' AND Loai = 'U_TN' THEN 6
            WHEN Loai = 'KT1' THEN 7
            ELSE NULL
        END,
        SoLuong
    FROM #BANGDULIEU_CHITIET
)
SELECT
    Ca,
    STT_Loai,
    TenLoai = CASE
        WHEN STT_Loai = 1 THEN N'BPBD TN / BK TN <=2kg / BK COD TN <=2kg / Logistic <=2kg'
        WHEN STT_Loai = 2 THEN N'BPBD QT'
        WHEN STT_Loai = 3 THEN N'BK TN >2kg / BK COD TN >2kg / Logistic >2kg-<=10kg / EMS TN-QT-COD >2kg'
        WHEN STT_Loai = 4 THEN N'BK QT'
        WHEN STT_Loai = 5 THEN N'EMS TN / EMS COD TN / EMS QT <=2kg / Hoa toc noi tinh'
        WHEN STT_Loai = 6 THEN N'Logistic >10kg'
        WHEN STT_Loai = 7 THEN N'KT1'
    END,
    Ngay,
    SL = SUM(SoLuong)
INTO #TONGHOP_THEONHOM
FROM Grouped
WHERE STT_Loai IS NOT NULL
GROUP BY
    Ca,
    STT_Loai,
    Ngay;

SELECT *
FROM #TONGHOP_THEONHOM
ORDER BY
    Ca,
    STT_Loai,
    Ngay;

-- 3. Thong tin doi chieu de biet muc do trung lap da bi loai
SELECT
    TongSoDongTracePhuHop = COUNT(*),
    TongItemKhacNhau = COUNT(DISTINCT ItemCode),
    TongItemNgayCaKhacNhau = COUNT(DISTINCT ItemCode + '|' + CONVERT(VARCHAR(10), NgayCa, 23) + '|' + Ca)
FROM TraceBase;

DROP TABLE #TONGHOP_THEONHOM;
DROP TABLE #BANGDULIEU_CHITIET;
