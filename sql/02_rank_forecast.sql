-- B3: the top 3 SKUs of each category by 4-week forecast value, and each one's share of its category.
WITH sku_value AS (
    SELECT m.category,
           f.sku_id,
           m.sku_name,
           SUM(f.forecast_units) AS units_4w,
           SUM(f.value_inr) AS value_4w_inr
    FROM forecast_next4w AS f
    INNER JOIN sku_master AS m ON m.sku_id = f.sku_id
    GROUP BY m.category, f.sku_id, m.sku_name
),
ranked AS (
    SELECT *,
           RANK() OVER (PARTITION BY category ORDER BY value_4w_inr DESC) AS category_rank,
           SUM(value_4w_inr) OVER (PARTITION BY category) AS category_value_inr
    FROM sku_value
)
SELECT category,
       category_rank,
       sku_id,
       sku_name,
       ROUND(units_4w, 2) AS units_4w,
       ROUND(value_4w_inr, 2) AS value_4w_inr,
       ROUND(100.0 * value_4w_inr / category_value_inr, 2) AS share_of_category_pct
FROM ranked
WHERE category_rank <= 3
ORDER BY category, category_rank;
