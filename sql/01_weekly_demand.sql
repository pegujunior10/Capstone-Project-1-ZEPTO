-- A2: weekly demand per SKU. weekly_units = 7 x the average of the non-blank days (R1).
-- AVG skips NULL, so a blank day is left out instead of being counted as 0.
SELECT d.sku_id,
       c.week_no,
       c.week_start,
       c.is_festive_week,
       c.festival_label,
       7.0 * AVG(d.units_sold) AS weekly_units,
       MAX(d.price_inr) AS price_inr
FROM clean_daily_sales AS d
INNER JOIN calendar AS c ON c.date = d.sale_date
GROUP BY d.sku_id, c.week_no, c.week_start, c.is_festive_week, c.festival_label
ORDER BY d.sku_id, c.week_no;
