SET NOCOUNT ON;

/*
    Trich xuat du lieu buu gui theo:
    - Ca lam viec
    - Dich vu
    - Nac trong luong

    Nguon du lieu: dbo.Item
    Gia dinh:
    - SendingTime la thoi diem phat sinh de xep ca.
    - Weight luu theo don vi gram, nen:
        <= 2kg   = <= 2000g
        2-15kg   = 2001g -> 15000g
        > 15kg   = > 15000g

    Ca lam viec:
    - Ca 1: 05:00 -> 12:59:59
    - Ca 2: 13:00 -> 20:59:59
    - Ca 3: 21:00 -> 04:59:59 ngay hom sau

    Luu y:
    - Du lieu tu 00:00 -> 04:59 duoc quy ve "ngay ca" cua ngay truoc do.
*/

DECLARE @FromShiftDate DATE = '2026-04-01';
DECLARE @ToShiftDate   DATE = '2026-04-03';
DECLARE @AcceptancePOSCode NVARCHAR(20) = NULL;  -- Vi du: '530100'; de NULL de lay tat ca
DECLARE @ServiceCodeFilter  NVARCHAR(10) = NULL; -- Vi du: 'E'; de NULL de lay tat ca

;WITH BaseData AS (
    SELECT
        i.ItemCode,
        i.AcceptancePOSCode,
        i.ServiceCode,
        s.ServiceName,
        i.ItemTypeCode,
        i.SendingTime,
        i.Weight,
        i.TotalFreight,
        i.SenderFullname,
        i.ReceiverFullname,
        i.ReceiverAddress,
        CASE
            WHEN CAST(i.SendingTime AS time) >= '05:00:00'
             AND CAST(i.SendingTime AS time) <  '13:00:00' THEN N'Ca 1'
            WHEN CAST(i.SendingTime AS time) >= '13:00:00'
             AND CAST(i.SendingTime AS time) <  '21:00:00' THEN N'Ca 2'
            ELSE N'Ca 3'
        END AS WorkShift,
        CASE
            WHEN CAST(i.SendingTime AS time) < '05:00:00'
                THEN DATEADD(DAY, -1, CAST(i.SendingTime AS date))
            ELSE CAST(i.SendingTime AS date)
        END AS ShiftDate,
        CASE
            WHEN ISNULL(i.Weight, 0) <= 2000 THEN N'<=2kg'
            WHEN ISNULL(i.Weight, 0) <= 15000 THEN N'2-15kg'
            ELSE N'>15kg'
        END AS WeightRange
    FROM dbo.Item AS i
    LEFT JOIN dbo.Service AS s
        ON s.ServiceCode = i.ServiceCode
    WHERE i.SendingTime IS NOT NULL
      AND (@AcceptancePOSCode IS NULL OR i.AcceptancePOSCode = @AcceptancePOSCode)
      AND (@ServiceCodeFilter IS NULL OR i.ServiceCode = @ServiceCodeFilter)
),
FilteredData AS (
    SELECT *
    FROM BaseData
    WHERE ShiftDate >= @FromShiftDate
      AND ShiftDate <= @ToShiftDate
)

-- 1. Tong hop theo ngay ca / ca / dich vu / nac trong luong
SELECT
    fd.ShiftDate,
    fd.WorkShift,
    fd.ServiceCode,
    ISNULL(fd.ServiceName, N'Khong ro ten dich vu') AS ServiceName,
    fd.WeightRange,
    COUNT(*) AS TotalItems,
    SUM(ISNULL(fd.Weight, 0)) AS TotalWeightGram,
    CAST(SUM(ISNULL(fd.Weight, 0)) / 1000.0 AS DECIMAL(18, 3)) AS TotalWeightKg,
    SUM(ISNULL(fd.TotalFreight, 0)) AS TotalFreight
FROM FilteredData AS fd
GROUP BY
    fd.ShiftDate,
    fd.WorkShift,
    fd.ServiceCode,
    fd.ServiceName,
    fd.WeightRange
ORDER BY
    fd.ShiftDate,
    CASE fd.WorkShift
        WHEN N'Ca 1' THEN 1
        WHEN N'Ca 2' THEN 2
        WHEN N'Ca 3' THEN 3
        ELSE 4
    END,
    fd.ServiceCode,
    CASE fd.WeightRange
        WHEN N'<=2kg' THEN 1
        WHEN N'2-15kg' THEN 2
        WHEN N'>15kg' THEN 3
        ELSE 4
    END;

-- 2. Chi tiet tung buu gui de doi soat / xuat file
SELECT
    fd.ShiftDate,
    fd.WorkShift,
    fd.AcceptancePOSCode,
    fd.ServiceCode,
    ISNULL(fd.ServiceName, N'Khong ro ten dich vu') AS ServiceName,
    fd.WeightRange,
    fd.ItemCode,
    fd.ItemTypeCode,
    fd.SendingTime,
    fd.Weight,
    CAST(ISNULL(fd.Weight, 0) / 1000.0 AS DECIMAL(18, 3)) AS WeightKg,
    fd.TotalFreight,
    fd.SenderFullname,
    fd.ReceiverFullname,
    fd.ReceiverAddress
FROM FilteredData AS fd
ORDER BY
    fd.ShiftDate,
    CASE fd.WorkShift
        WHEN N'Ca 1' THEN 1
        WHEN N'Ca 2' THEN 2
        WHEN N'Ca 3' THEN 3
        ELSE 4
    END,
    fd.ServiceCode,
    fd.SendingTime,
    fd.ItemCode;
