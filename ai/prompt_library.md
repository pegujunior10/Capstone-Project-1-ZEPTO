# Prompt Library

## D1. Prompt for the multiplier step (R2, R3 and R4)

**Task**

Write one SQLite query that returns the festive multiplier for each category and festival, using only weeks up to a forecast origin of week 144.

**Context**

Table `weekly_demand` has one row per SKU per week:

| Column | Type | Meaning |
|---|---|---|
| sku_id | TEXT | Clean ID, for example SKU001 |
| week_no | INTEGER | 1 to 144; weeks start on Monday |
| week_start | TEXT | YYYY-MM-DD |
| is_festive_week | INTEGER | 1 = festive, 0 = not festive |
| festival_label | TEXT | Festival name; NULL in a non-festive week |
| weekly_units | REAL | 7 × the average of the recorded days |
| price_inr | INTEGER | Fixed selling price in INR |

Table `sku_master` has one row per SKU: sku_id (TEXT), sku_name (TEXT), category (TEXT), launch_date (TEXT).

**Constraints**

1. Baseline of a SKU for week W = the mean weekly_units of its non-festive weeks (is_festive_week = 0) among weeks W-12 to W-1. Week W itself is never included.
2. A SKU qualifies for week W only if it has at least 4 such weeks. Leave it out otherwise.
3. Ratio = weekly_units in festive week W ÷ the baseline for W. Calculate it for each SKU and each festive week.
4. Multiplier = the plain mean of those ratios over all qualifying SKUs of the category and all festive weeks with that festival_label and week_no <= 144. Do not divide category totals.
5. Use no week after 144.
6. Find non-festive weeks with is_festive_week = 0, never with festival_label = ''.
7. Use only the columns listed. If something is missing, say so.
8. List assumptions instead of guessing.

**Format**

1. The query in one SQL block, built from CTEs with a short comment on each.
2. Output columns: category, festival_label, n_ratios, multiplier (4 decimals), sorted by category and festival_label.
3. A list of assumptions.
4. Two check queries that I can run to test the result.

## D3. Library entry

**Name:** Festive uplift by category

**Use When:** You need to compare a festive week with normal weeks before it, by category, and the answer will be used for ordering.

**Inputs:** {weekly_table}, {sku_table}, {festival_label}, {year}, {window_weeks}, {output_columns}

**Prompt:**

> **Task:** Write one SQLite query that gives, for each category, the uplift in the {festival_label} week of {year}: units in that week ÷ average weekly units of the non-festive weeks among the {window_weeks} weeks just before it.
>
> **Context:** {weekly_table} has one clean row per SKU per week: sku_id TEXT, week_no INTEGER, week_start TEXT, is_festive_week INTEGER (1 or 0), festival_label TEXT (NULL if not festive), weekly_units REAL. {sku_table} has sku_id TEXT and category TEXT.
>
> **Constraints:** Look up the week number from festival_label and {year}; do not type it in. End the window at the week before the festive week. Keep only is_festive_week = 0 in the average. Use only the columns listed. List assumptions instead of guessing.
>
> **Format:** One SQL block with commented CTEs, returning {output_columns}, then a list of assumptions.

**Check Before Sending:**

- [ ] **SKU IDs:** the table uses cleaned IDs, and a LEFT JOIN to {sku_table} finds 0 unmatched rows.
- [ ] **Right week:** the week number carries the label {festival_label} in the calendar, not a neighbouring label such as "Diwali run-up".
- [ ] **Right window:** the window is exactly {window_weeks} weeks long and ends one week before the festive week.
- [ ] **Festive weeks excluded:** the average uses only weeks with is_festive_week = 0, and the number of weeks used is shown.
- [ ] **Entry errors:** no daily units_sold above 1,000 went into the weekly table.
- [ ] **Duplicates:** the daily table has 0 exact duplicate rows.
- [ ] **Blanks:** weekly units are 7 × the average of recorded days, so a blank day is not counted as 0.

**Last Updated:** 30 December 2026
