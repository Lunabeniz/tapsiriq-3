WITH monthly AS (
    SELECT rb.branch_name, d.year, d.month,
           COUNT(*)      AS hadise_sayi,
           SUM(f.amount) AS gelir
    FROM fact_borrow f
    JOIN dim_date   d  ON d.date_key  = f.date_key
    JOIN dim_branch rb ON rb.branch_id = f.branch_id
    GROUP BY rb.branch_name, d.year, d.month
)
SELECT * FROM monthly
ORDER BY branch_name, year, month;

WITH ranked AS (
    SELECT d.year, d.month, bk.title, COUNT(*) AS goturme_sayi,
           DENSE_RANK() OVER (PARTITION BY d.year, d.month
                              ORDER BY COUNT(*) DESC) AS rnk
    FROM fact_borrow f
    JOIN dim_date d  ON d.date_key = f.date_key
    JOIN dim_book bk ON bk.book_key = f.book_key
    GROUP BY d.year, d.month, bk.title
)
SELECT * FROM ranked WHERE rnk <= 3
ORDER BY year, month, rnk, title;

WITH monthly AS (
    SELECT rb.branch_name, d.year, d.month, SUM(f.amount) AS gelir
    FROM fact_borrow f
    JOIN dim_date   d  ON d.date_key  = f.date_key
    JOIN dim_branch rb ON rb.branch_id = f.branch_id
    GROUP BY rb.branch_name, d.year, d.month
), g AS (
    SELECT *,
           LAG(gelir) OVER (PARTITION BY branch_name ORDER BY year, month) AS evvelki
    FROM monthly
)
SELECT branch_name, year, month, gelir, evvelki,
       CASE WHEN evvelki IS NOT NULL AND evvelki <> 0
            THEN ROUND(100.0 * (gelir - evvelki) / evvelki, 2) END AS artim_faizi
FROM g
ORDER BY branch_name, year, month;

SELECT bk.book_id, bk.title, bk.category
FROM dim_book bk
LEFT JOIN fact_borrow f ON f.book_key = bk.book_key
WHERE f.event_id IS NULL;


WITH s2 AS (   -- SCD 2: hadisə zamanı oxucunun filialı
    SELECT rb.branch_name, SUM(f.amount) AS gelir_scd2
    FROM fact_borrow f
    JOIN dim_date d  ON d.date_key = f.date_key
    JOIN dim_reader r ON r.reader_key = f.reader_key
                     AND d.full_date BETWEEN r.valid_from AND r.valid_to
    JOIN dim_branch rb ON rb.branch_id = r.branch_id
    GROUP BY rb.branch_name
), s1 AS (     -- SCD 1: cari filial
    SELECT rb.branch_name, SUM(f.amount) AS gelir_scd1
    FROM fact_borrow f
    JOIN dim_reader r ON r.reader_key = f.reader_key AND r.is_current
    JOIN dim_branch rb ON rb.branch_id = r.branch_id
    GROUP BY rb.branch_name
)
SELECT COALESCE(s2.branch_name, s1.branch_name) AS filial,
       gelir_scd2, gelir_scd1,
       ROUND(COALESCE(gelir_scd1,0) - COALESCE(gelir_scd2,0), 2) AS ferq
FROM s2
FULL JOIN s1 ON s1.branch_name = s2.branch_name
ORDER BY filial;


-- indeksdən ƏVVƏL:
EXPLAIN ANALYZE
SELECT rb.branch_name, COUNT(*), SUM(f.amount)
FROM fact_borrow f
JOIN dim_branch rb ON rb.branch_id = f.branch_id
JOIN dim_date d ON d.date_key = f.date_key
WHERE d.year = 2026 AND d.month = 9
GROUP BY rb.branch_name;
-- Seq Scan on fact_borrow (filtır 25 000 sətrin hamısını oxuyur)

CREATE INDEX idx_fact_date ON fact_borrow (date_key);
CREATE INDEX idx_dim_date_yyyymm ON dim_date (year, month);

-- indeksdən SONRA: eyni sorğu
-- Bitmap Heap Scan on fact_borrow / Index Scan on dim_date — "actual time" azalır
