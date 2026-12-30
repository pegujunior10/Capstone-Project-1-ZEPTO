-- E3(a): SKUs with fewer than 4 non-festive weeks in weeks 133 to 144.
-- The LEFT JOIN keeps a SKU that has no such week at all, with a count of 0.
SELECT m.sku_id,
       m.sku_name,
       m.launch_date,
       COUNT(w.week_no) AS non_festive_weeks
FROM sku_master AS m
LEFT JOIN weekly_demand AS w
       ON w.sku_id = m.sku_id
      AND w.week_no BETWEEN 133 AND 144
      AND w.is_festive_week = 0
GROUP BY m.sku_id, m.sku_name, m.launch_date
HAVING COUNT(w.week_no) < 4
ORDER BY m.sku_id;
