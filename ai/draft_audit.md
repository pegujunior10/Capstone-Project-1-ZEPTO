# D2. Audit of the AI Draft

**Result:** the draft has seven defects. It understates the Diwali 2024 uplift in every category, most of all in Diyas & Decor (1.49 against a corrected 3.22).

To repeat any result, save the query as a `.sql` file and run `python run_sql.py <file>` after the steps in `README.md`.

## The draft, run on the raw tables

```sql
WITH wk AS (
    SELECT s.category, c.week_no, SUM(d.units_sold) AS units
    FROM raw_daily_sales d
    INNER JOIN sku_master s ON d.sku_id = s.sku_id
    INNER JOIN calendar c ON d.sale_date = c.date
    GROUP BY s.category, c.week_no
),
base AS (
    SELECT category, AVG(units) AS base_units
    FROM wk
    WHERE week_no BETWEEN 83 AND 94
    GROUP BY category
)
SELECT w.category, w.units AS diwali_week_units, ROUND(b.base_units, 0) AS base_units,
       ROUND(w.units / b.base_units, 2) AS uplift
FROM wk w
INNER JOIN base b ON w.category = b.category
WHERE w.week_no = 95
ORDER BY w.category
```

```
     category  diwali_week_units  base_units  uplift
    Beverages             3415.0      3036.0    1.12
Diyas & Decor             1905.0      1280.0    1.49
   Dry Fruits             1953.0      1192.0    1.64
       Snacks             4829.0      3545.0    1.36
      Staples             4112.0      4034.0    1.02
       Sweets             2362.0      1600.0    1.48
```

## Defects found

### 1. SKU IDs that do not match

The raw IDs include lowercase letters and trailing spaces, so the inner join silently drops those rows.

```sql
SELECT COUNT(*) AS raw_rows, SUM(s.sku_id IS NULL) AS rows_lost
FROM raw_daily_sales d
LEFT JOIN sku_master s ON d.sku_id = s.sku_id
```

```
 raw_rows  rows_lost
    30374       2149
```

**Proof:** 2,149 of 30,374 raw rows are lost.

**Fix:** Use the cleaned IDs from A1.

### 2. Wrong week

The draft treats week 95 as Diwali week.

```sql
SELECT DISTINCT week_no, week_start, festival_label
FROM calendar
WHERE week_no IN (95, 96)
```

```
 week_no week_start festival_label
      95 2024-10-21  Diwali run-up
      96 2024-10-28         Diwali
```

**Proof:** Week 95 is "Diwali run-up". Diwali 2024 is week 96.

**Fix:** Look the week up from its label.

### 3. Festive weeks left in the base

The request says to exclude festive weeks, but the draft has no filter for them.

```sql
SELECT DISTINCT week_no, festival_label
FROM calendar
WHERE week_no BETWEEN 83 AND 94 AND is_festive_week = 1
```

```
 week_no   festival_label
      86   Raksha Bandhan
      88 Ganesh Chaturthi
      92         Navratri
      93         Navratri
```

**Proof:** 4 of the 12 base weeks are festive, which makes "normal" demand look too high.

**Fix:** Add `is_festive_week = 0`.

### 4. Wrong base window

The 12 weeks before week 96 are weeks 84 to 95, but the draft uses 83 to 94.

```sql
SELECT MIN(week_no) AS first_week, MAX(week_no) AS last_week, COUNT(DISTINCT week_no) AS weeks,
       COUNT(DISTINCT CASE WHEN is_festive_week = 0 THEN week_no END) AS non_festive_weeks
FROM calendar
WHERE week_no BETWEEN 96 - 12 AND 96 - 1
```

```
 first_week  last_week  weeks  non_festive_weeks
         84         95     12                  7
```

**Proof:** The correct window is weeks 84 to 95, of which 7 are non-festive.

**Fix:** Count the window back from the Diwali week.

### 5. Entry errors counted as sales

The raw table contains impossible daily values, and one falls inside the draft's base window.

```sql
SELECT c.week_no, d.sale_date, d.sku_id, d.units_sold,
       (SELECT MAX(units_sold) FROM clean_daily_sales WHERE sku_id = 'SKU012') AS largest_valid_day
FROM raw_daily_sales d
INNER JOIN calendar c ON d.sale_date = c.date
WHERE d.units_sold > 1000 AND c.week_no BETWEEN 83 AND 95
```

```
 week_no  sale_date sku_id  units_sold  largest_valid_day
      91 2024-09-28 SKU012      4347.0              176.0
```

**Proof:** One day of Rangoli Colour Set shows 4,347 units, which inflates the Diyas & Decor base.

**Fix:** Blank values above 1,000 (A1, rule 4).

### 6. Duplicate rows counted twice

The raw table still holds its exact duplicates.

```sql
SELECT c.week_no, d.sale_date, d.sku_id, d.units_sold, COUNT(*) AS copies,
       (SELECT COUNT(*) FROM raw_daily_sales)
         - (SELECT COUNT(*) FROM (SELECT DISTINCT * FROM raw_daily_sales)) AS duplicates_in_file
FROM raw_daily_sales d
INNER JOIN calendar c ON d.sale_date = c.date
WHERE c.week_no BETWEEN 83 AND 95
GROUP BY c.week_no, d.sale_date, d.sku_id, d.units_sold, d.selling_price
HAVING COUNT(*) > 1
```

```
 week_no  sale_date sku_id  units_sold  copies  duplicates_in_file
      92 2024-10-02 SKU027        75.0       2                  50
```

**Proof:** The file has 50 duplicates, and one of them adds 75 extra units to the draft's base. Its effect here is small.

**Fix:** Drop exact duplicates (A1, rule 1).

### 7. Blank days counted as zero

`SUM` skips a blank day, so that week's total is too low, as if nothing was sold.

```sql
SELECT COUNT(*) AS blank_days
FROM raw_daily_sales d
INNER JOIN calendar c ON d.sale_date = c.date
WHERE d.units_sold IS NULL AND c.week_no BETWEEN 83 AND 95
```

```
 blank_days
         22
```

**Proof:** 22 blank SKU-days fall in the weeks the draft uses.

**Fix:** Use weekly_units (R1): 7 × the average of the recorded days.

## The corrected query, run on the cleaned tables

```sql
WITH diwali AS (
    SELECT DISTINCT week_no
    FROM calendar
    WHERE festival_label = 'Diwali' AND week_start LIKE '2024%'
),
wk AS (
    SELECT s.category, w.week_no, w.is_festive_week, SUM(w.weekly_units) AS units
    FROM weekly_demand w
    INNER JOIN sku_master s ON w.sku_id = s.sku_id
    GROUP BY s.category, w.week_no, w.is_festive_week
),
base AS (
    SELECT wk.category, COUNT(*) AS base_weeks, AVG(wk.units) AS base_units
    FROM wk
    CROSS JOIN diwali
    WHERE wk.week_no BETWEEN diwali.week_no - 12 AND diwali.week_no - 1
      AND wk.is_festive_week = 0
    GROUP BY wk.category
)
SELECT wk.category, ROUND(wk.units, 1) AS diwali_week_units, base.base_weeks,
       ROUND(base.base_units, 1) AS base_units, ROUND(wk.units / base.base_units, 2) AS uplift
FROM wk
INNER JOIN diwali ON wk.week_no = diwali.week_no
INNER JOIN base ON wk.category = base.category
ORDER BY wk.category
```

```
     category  diwali_week_units  base_weeks  base_units  uplift
    Beverages             3970.0           7      3383.3    1.17
Diyas & Decor             3033.2           7       941.6    3.22
   Dry Fruits             2689.0           7      1184.0    2.27
       Snacks             6813.2           7      3683.1    1.85
      Staples             5162.0           7      4059.5    1.27
       Sweets             3670.0           7      1492.6    2.46
```

## Before and after

| Category | Draft Diwali units | Draft base | Draft uplift | Corrected Diwali units | Corrected base | Corrected uplift |
|---|---|---|---|---|---|---|
| Beverages | 3,415 | 3,036 | 1.12 | 3,970.0 | 3,383.3 | 1.17 |
| Diyas & Decor | 1,905 | 1,280 | 1.49 | 3,033.2 | 941.6 | 3.22 |
| Dry Fruits | 1,953 | 1,192 | 1.64 | 2,689.0 | 1,184.0 | 2.27 |
| Snacks | 4,829 | 3,545 | 1.36 | 6,813.2 | 3,683.1 | 1.85 |
| Staples | 4,112 | 4,034 | 1.02 | 5,162.0 | 4,059.5 | 1.27 |
| Sweets | 2,362 | 1,600 | 1.48 | 3,670.0 | 1,492.6 | 2.46 |

**Why the values differ:** the draft measured the run-up week instead of Diwali week and divided it by a base raised by festive weeks, so every uplift came out too low. In Diyas & Decor, one false entry of 4,347 units pushed the base up further.
