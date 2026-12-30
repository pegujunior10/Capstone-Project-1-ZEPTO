# SKU-Level Demand Forecast for the Diwali Weeks

A four-week demand forecast (weeks 145 to 148, 6 October to 2 November 2025) for 33 SKUs in one Mumbai dark-store cluster, with a tested error band. All sales data is synthetic, produced by `generate_data.py`; it is not Zepto's data.

**Answer in brief:** the 30 core SKUs are forecast to sell 87,707 units worth INR 34,970,760 over four weeks, peaking in Diwali week. In a backtest, the forecast was wrong by 8.81% on average, against 16.22% for a forecast with no festive uplift.

## Run order

Needs Python 3 with pandas and NumPy. Run from the repository folder:

```
python generate_data.py
python clean_data.py
python run_sql.py sql/01_weekly_demand.sql data/weekly_demand.csv
python forecast.py
python run_sql.py sql/02_rank_forecast.sql
python backtest.py
python run_sql.py sql/03_cold_start.sql
```

Run `backtest.py` after `forecast.py`: it adds the band columns to `outputs/forecast_next4w.csv`, and `forecast.py` rewrites that file without them.

| File | Content |
|---|---|
| `generate_data.py`, `run_sql.py` | Supplied scripts, unchanged |
| `clean_data.py`, `forecast.py`, `backtest.py` | A1; B1, B2 and E3; C1 to C3 |
| `sql/` | A2, B3 and E3(a) |
| `data/`, `outputs/` | Generated and produced CSV files |
| `ai/` | D1 and D3 (`prompt_library.md`), D2 (`draft_audit.md`) |
| `docs/decision_memo.md` | E1 |
| `AI_LOG.md` | E4 |

---

# Part A: Clean the Data and Build the Weekly Table

## A1. Clean

```
                      rule  rows_before  rows_after  skus_before  skus_after  rows_affected
   1 drop exact duplicates        30374       30324           96          96             50
             2 tidy sku_id        30324       30324           96          33           2143
 3 price text to price_inr        30324       30324           33          33          24188
 4 blank units above 1,000        30324       30324           33          33             12
5 leave other blanks blank        30324       30324           33          33            242

Checks on the clean table
exact duplicate rows: 0
SKU IDs not matching SKU + 3 digits: 0
SKU-days appearing more than once: 0
SKUs with more than one price: 0
largest units_sold: 384
blank units_sold: 254
zero units_sold: 0
```

## A2. Weekly table in SQL

`sql/01_weekly_demand.sql` creates `data/weekly_demand.csv`:

```
sku_id  week_no week_start  is_festive_week   festival_label  weekly_units  price_inr
SKU001        1 2023-01-02                0              NaN    182.000000        560
SKU001        2 2023-01-09                0              NaN    157.000000        560
SKU001        3 2023-01-16                0              NaN    149.000000        560
SKU001        4 2023-01-23                0              NaN    161.000000        560
SKU001        5 2023-01-30                0              NaN    158.000000        560
SKU001        6 2023-02-06                0              NaN    171.000000        560
SKU001        7 2023-02-13                0              NaN    173.000000        560
SKU001        8 2023-02-20                0              NaN    186.000000        560
SKU001        9 2023-02-27                0              NaN    144.666667        560
SKU001       10 2023-03-06                1             Holi    281.000000        560
SKU001       11 2023-03-13                0              NaN    154.000000        560
SKU001       12 2023-03-20                0              NaN    157.000000        560
SKU001       13 2023-03-27                0              NaN    149.000000        560
SKU001       14 2023-04-03                0              NaN    167.000000        560
SKU001       15 2023-04-10                0              NaN    154.000000        560
SKU001       16 2023-04-17                0              NaN    186.000000        560
SKU001       17 2023-04-24                0              NaN    179.000000        560
SKU001       18 2023-05-01                0              NaN    181.000000        560
SKU001       19 2023-05-08                0              NaN    199.000000        560
SKU001       20 2023-05-15                0              NaN    169.000000        560
   ...      ...        ...              ...              ...           ...        ...
SKU030      137 2025-08-11                0              NaN   1207.000000        580
SKU030      138 2025-08-18                0              NaN   1020.000000        580
SKU030      139 2025-08-25                1 Ganesh Chaturthi   1279.833333        580
SKU030      140 2025-09-01                0              NaN    994.000000        580
SKU030      141 2025-09-08                0              NaN   1247.000000        580
SKU030      142 2025-09-15                0              NaN   1185.000000        580
SKU030      143 2025-09-22                1         Navratri   1906.000000        580
SKU030      144 2025-09-29                1         Navratri   1224.000000        580
SKU031      141 2025-09-08                0              NaN    571.000000        625
SKU031      142 2025-09-15                0              NaN    655.000000        625
SKU031      143 2025-09-22                1         Navratri    886.000000        625
SKU031      144 2025-09-29                1         Navratri    718.000000        625
SKU032      141 2025-09-08                0              NaN    565.000000        480
SKU032      142 2025-09-15                0              NaN    446.000000        480
SKU032      143 2025-09-22                1         Navratri    804.000000        480
SKU032      144 2025-09-29                1         Navratri    791.000000        480
SKU033      141 2025-09-08                0              NaN    274.000000        185
SKU033      142 2025-09-15                0              NaN    335.000000        185
SKU033      143 2025-09-22                1         Navratri    409.000000        185
SKU033      144 2025-09-29                1         Navratri    370.000000        185
```

The file has 4,332 rows. SKU031, SKU032 and SKU033 have 4 weeks each.

## A3. Data-quality log

| Rule | Rows affected | Check that proves the fix |
|---|---|---|
| 1. Drop exact duplicate rows | 50 removed (30,374 to 30,324) | 0 exact duplicates remain, and no SKU has two rows for one day |
| 2. Strip spaces and uppercase `sku_id` | 2,143 changed | Distinct IDs fall from 96 to 33, and every ID is "SKU" plus three digits |
| 3. Turn price text into whole-number `price_inr` | 24,188 had "Rs. " or "₹" | Every price converts to a whole number, and each SKU has exactly one price |
| 4. Blank `units_sold` above 1,000 | 12 blanked | The largest remaining value is 384 |
| 5. Leave other blanks blank | 242 left as they were | 254 blanks in total (242 + 12), and no value is 0 |

**Blank `units_sold`**

- **Do I need this column?** Yes. It is the demand being forecast, so the column cannot be dropped.
- **What does a blank mean?** The day's sales were not recorded, or were an obvious entry error. It does not mean that nothing was sold.
- **Would filling it invent information?** Yes. A 0 would invent a day without sales and pull the week down; an average would invent a sale nobody recorded. R1 averages the recorded days and multiplies by 7, so blanks can stay blank.

---

# Part B: Festive-Uplift Forecast

## B1. Forecast functions

`forecast.py` holds `baseline` (R2), `festive_multipliers(origin)` (R3 and R4) and `make_forecast(origin)` (R5). Each one drops every week after the origin before calculating anything. Multipliers used at origin 144 (`n_ratios` is the number of SKU-weeks averaged):

```
== B1 multipliers used at origin 144 ==
     category festival_label  multiplier  n_ratios
    Beverages         Diwali      1.1920        10
    Beverages  Diwali run-up      1.0672        10
    Beverages    Post-Diwali      1.0027        10
Diyas & Decor         Diwali      3.3498        10
Diyas & Decor  Diwali run-up      2.3675        10
Diyas & Decor    Post-Diwali      0.7396        10
   Dry Fruits         Diwali      2.2721        10
   Dry Fruits  Diwali run-up      1.7043        10
   Dry Fruits    Post-Diwali      0.8034        10
       Snacks         Diwali      1.7412        10
       Snacks  Diwali run-up      1.3821        10
       Snacks    Post-Diwali      1.0019        10
      Staples         Diwali      1.2342        10
      Staples  Diwali run-up      1.1030        10
      Staples    Post-Diwali      0.9958        10
       Sweets         Diwali      2.4461        10
       Sweets  Diwali run-up      1.6353        10
       Sweets    Post-Diwali      0.7095        10
```

## B2. The forecast

```
== B2 forecast: 120 rows, 30 SKUs ==
 week_no week_start festival_label  forecast_units   value_inr
     145 2025-10-06                       17603.72  6908888.60
     146 2025-10-13  Diwali run-up        23751.00  9592985.95
     147 2025-10-20         Diwali        29851.66 12222895.85
     148 2025-10-27    Post-Diwali        16500.83  6245989.65
4-week total: 87,707.21 units, INR 34,970,760.05
Left out (cold start): SKU031 Dark Chocolate Gift Box, SKU032 Sugar-Free Mithai Box, SKU033 Eco Clay Diya Set
```

The peak is week 147, Diwali. The three SKUs left out were launched on 8 September 2025 and have only two non-festive weeks each; E3 covers them.

## B3. Rank in SQL

Result of `sql/02_rank_forecast.sql`:

```
     category  category_rank sku_id             sku_name  units_4w  value_4w_inr  share_of_category_pct
    Beverages              1 SKU025   Rose Sharbat 750ml   3881.55    1009203.00                  30.52
    Beverages              2 SKU024  Coconut Water 200ml   2607.24     860389.20                  26.02
    Beverages              3 SKU022   Filter Coffee 250g   4907.62     760681.10                  23.00
Diyas & Decor              1 SKU012   Rangoli Colour Set   2230.56    1070668.80                  37.12
Diyas & Decor              2 SKU011 Clay Diya Pack of 12   1641.46     878181.10                  30.45
Diyas & Decor              3 SKU015  Torana Door Hanging   1617.23     363876.75                  12.62
   Dry Fruits              1 SKU006         Almonds 500g   1811.93    1938765.10                  24.49
   Dry Fruits              2 SKU007         Cashews 500g   1830.24    1894298.40                  23.93
   Dry Fruits              3 SKU008         Raisins 500g   1749.08    1609153.60                  20.33
       Snacks              1 SKU016     Namkeen Mix 400g   6053.98    1119986.30                  36.65
       Snacks              2 SKU020  Masala Peanuts 200g   3286.56     591580.80                  19.36
       Snacks              3 SKU018          Chakli 250g   4530.72     475725.60                  15.57
      Staples              1 SKU029            Sugar 1kg   5475.38    3449489.40                  28.42
      Staples              2 SKU026     Sunflower Oil 1L   3447.43    2982026.95                  24.57
      Staples              3 SKU030           Ghee 500ml   4818.30    2794614.00                  23.03
       Sweets              1 SKU005     Rasgulla Tin 1kg   2344.56    1582578.00                  27.90
       Sweets              2 SKU004 Motichoor Ladoo 500g   2830.26    1273617.00                  22.46
       Sweets              3 SKU002      Soan Papdi 500g   1520.09    1254074.25                  22.11
```

---

# Part C: Backtest and Accuracy Bounds

## C1. Backtest

```
== C1 backtest: 360 rows ==
        rows  skus  first_week  last_week
origin
94       120    30          95         98
113      120    30         114        117
134      120    30         135        138
Forecasts unchanged when all later weeks are spoiled: True
```

The last line is a leakage test: every week after each origin was replaced with a false value, and the forecasts did not change. So no origin uses data after itself.

## C2. Accuracy tables

MAPE is the mean absolute percentage error; lower is better.

```
== C2 MAPE (percent) ==
overall: model 8.81, no uplift 16.22
 is_festive_week  ape_model  ape_no_uplift  rows
               0       7.69           7.69   210
               1      10.39          28.17   150

     category  ape_model  ape_no_uplift  rows
    Beverages       7.93          11.05    60
Diyas & Decor      10.07          20.11    60
   Dry Fruits      10.10          18.59    60
       Snacks       8.70          16.27    60
      Staples       8.17           9.21    60
       Sweets       7.92          22.10    60

 origin  week_no festival_label  ape_model  ape_no_uplift  rows
     94       95  Diwali run-up      10.53          29.38    30
     94       96         Diwali      11.17          43.45    30
     94       97    Post-Diwali      10.58          22.83    30
     94       98                      6.54           6.54    30
    113      114                      7.59           7.59    30
    113      115           Holi      11.11          25.23    30
    113      116                      7.47           7.47    30
    113      117                      8.26           8.26    30
    134      135                      7.79           7.79    30
    134      136 Raksha Bandhan       8.58          19.98    30
    134      137                      7.60           7.60    30
    134      138                      8.55           8.55    30
```

- **Overall:** the model's MAPE is 8.81%, against 16.22% for the no-uplift forecast, so the festive multipliers cut the average error by almost half.
- **Festive versus non-festive weeks:** in festive weeks the model's MAPE is 10.39% against 28.17% without uplift; in non-festive weeks both are 7.69%, because the multiplier is 1 and the two forecasts are the same.
- **By category:** the model beats the no-uplift forecast in all six categories, most of all in Sweets (7.92% against 22.10%) and least in Staples (8.17% against 9.21%), where festivals change demand little.

## C3. Accuracy band

```
== C3 accuracy band ==
mean error: 0.0192, SD: 0.1115
band: forecast x 0.8007 to forecast x 1.2377
within 1 SD: 66.94% (rule: 68%), within 2 SD: 96.94% (rule: 95%)
actuals inside the band: 96.67% (348 of 360)
outside: 6 below, 6 above
inside the band: festive weeks 92.67%, other weeks 99.52%
```

```
== Forecast with band, cluster totals ==
         lower_units  forecast_units  upper_units    lower_inr    value_inr    upper_inr
week_no
145         14094.82        17603.72     21788.67   5531761.75   6908888.60   8551341.35
146         19016.77        23751.00     29397.36   7680840.95   9592985.95  11873550.30
147         23901.40        29851.66     36948.34   9786534.40  12222895.85  15128663.25
148         13211.75        16500.83     20423.62   5000990.40   6245989.65   7730876.15
total       70224.74        87707.21    108557.99  28000127.50  34970760.05  43284431.05
```

| Measure | Result | Empirical rule |
|---|---|---|
| Mean relative error μ | 0.0192 | |
| Standard deviation s (sample) | 0.1115 | |
| Share of e within μ ± 1 s | 66.94% | 68% |
| Share of e within μ ± 2 s | 96.94% | 95% |
| Backtest actuals inside the band | 96.67% (348 of 360) | |

**Verdict:** the errors follow the empirical rule closely, so the band is usable for ordering, although it held only 92.67% of actuals in festive weeks, against 99.52% in other weeks.

Two cautions: the band was set and checked on the same 360 rows, so new weeks may do slightly worse. The cluster totals add up the SKU bands, which assumes all SKUs miss in the same direction, so the cluster band is on the wide side.

---

# Part D: AI-Assisted Check

D1 and D3 are in `ai/prompt_library.md`. D2 is in `ai/draft_audit.md`.

---

# Part E: Decision, Extension and Repository

## E1. Decision memo

See `docs/decision_memo.md`.

## E2. Model card

**What is forecast.** Weekly units and INR value for 30 core SKUs in one Mumbai cluster, weeks 145 to 148 (6 October to 2 November 2025), made at the end of week 144.

**Data.** Synthetic daily sales for 144 weeks, 2 January 2023 to 5 October 2025, with a fixed festival calendar.

**Method.**

1. Clean the daily sales and leave unrecorded days blank.
2. Weekly units = 7 × the average of the recorded days.
3. Baseline = mean of the non-festive weeks among the last 12, with at least 4 needed.
4. Multiplier = average past ratio of festive week to baseline, by category and festival.
5. Forecast = baseline × multiplier, or the baseline alone in a week without a festival.

**Accuracy** (360 backtest rows, three origins). MAPE is 8.81% overall, 10.39% in festive weeks and 7.69% in other weeks; without uplift it is 16.22% overall. Mean relative error is 0.0192 and its standard deviation 0.1115. The band runs from 0.8007 to 1.2377 times the forecast and held 96.67% of actuals.

**Drift risks.**

| Risk | Metric to watch | Re-fit when |
|---|---|---|
| Normal demand moves away from the baseline | Average ape, latest 4 weeks | Above 13.2% (1.5 × 8.81%) |
| Customers respond differently to festivals | Average ape in the latest festive week | Above 15.6% (1.5 × 10.39%) |
| Forecasts lean one way, for example during steady growth | Mean relative error, latest 4 weeks | Outside -10% to +10% |

**Limitations.**

- The data is synthetic, so real accuracy is unknown.
- Each festival has only two or three past occurrences, so one unusual year moves its multiplier.
- The model ignores stock-outs, promotions, price changes and weather, and does not cover SKUs with fewer than 4 non-festive weeks.

## E3. Cold-start extension

**(a) SKUs with fewer than 4 non-festive weeks in weeks 133 to 144** (`sql/03_cold_start.sql`):

```
sku_id                sku_name launch_date  non_festive_weeks
SKU031 Dark Chocolate Gift Box  2025-09-08                  2
SKU032   Sugar-Free Mithai Box  2025-09-08                  2
SKU033       Eco Clay Diya Set  2025-09-08                  2
```

**(b) Forecast for weeks 145 to 148**, saved as `outputs/forecast_cold_start.csv`:

```
== E3(b) cold-start forecast: 12 rows ==
sku_id  week_no festival_label  n_weeks  baseline_units  multiplier  forecast_units  price_inr  value_inr
SKU031      145                       2           613.0      1.0000          613.00        625  383125.00
SKU031      146  Diwali run-up        2           613.0      1.6353         1002.43        625  626518.75
SKU031      147         Diwali        2           613.0      2.4461         1499.44        625  937150.00
SKU031      148    Post-Diwali        2           613.0      0.7095          434.91        625  271818.75
SKU032      145                       2           505.5      1.0000          505.50        480  242640.00
SKU032      146  Diwali run-up        2           505.5      1.6353          826.63        480  396782.40
SKU032      147         Diwali        2           505.5      2.4461         1236.49        480  593515.20
SKU032      148    Post-Diwali        2           505.5      0.7095          358.64        480  172147.20
SKU033      145                       2           304.5      1.0000          304.50        185   56332.50
SKU033      146  Diwali run-up        2           304.5      2.3675          720.90        185  133366.50
SKU033      147         Diwali        2           304.5      3.3498         1020.02        185  188703.70
SKU033      148    Post-Diwali        2           304.5      0.7396          225.22        185   41665.70
        forecast_units  value_inr
sku_id
SKU031         3549.78  2218612.5
SKU032         2927.26  1405084.8
SKU033         2270.64   420068.4
4-week total: 8,747.68 units, INR 4,043,765.70
```

**(c) Reality check on Navratri weeks 143 and 144:**

```
== E3(c) Navratri reality check ==
sku_id      category  week_no  weekly_units  baseline_units  multiplier  predicted   ape
SKU031        Sweets      143         886.0           613.0        1.25     764.78 13.68
SKU031        Sweets      144         718.0           613.0        1.25     764.78  6.51
SKU032        Sweets      143         804.0           505.5        1.25     630.66 21.56
SKU032        Sweets      144         791.0           505.5        1.25     630.66 20.27
SKU033 Diyas & Decor      143         409.0           304.5        1.11     337.40 17.51
SKU033 Diyas & Decor      144         370.0           304.5        1.11     337.40  8.81
mean ape: 14.72%
```

The mean error is 14.72%, against 10.39% for the 30 main SKUs in the backtest's festive weeks. All six predictions were below the actual units. This check is not a fully independent test: the Navratri multipliers already include weeks 143 and 144 for the 30 main SKUs, so the check has seen part of the period it is judging, and its errors may look better than a true forecast's would.

**(d) Baseline intervals**, using baseline ± 1.96 × (SD ÷ √n) with the sample standard deviation:

```
== E3(d) baseline intervals ==
sku_id  n  mean    sd  lower  upper  t_lower  t_upper
SKU031  2 613.0 59.40 530.68 695.32    79.18  1146.82
SKU032  2 505.5 84.15 388.88 622.12  -250.74  1261.74
SKU033  2 304.5 43.13 244.72 364.28   -83.15   692.16
```

`t_lower` and `t_upper` use 12.71 instead of 1.96. Two of them fall below zero, which is impossible for sales and shows how little two weeks can tell us.

Trust these three forecasts much less than those for the 30 main SKUs. Each baseline rests on a sample size of n = 2 weeks, against n = 8 for the main SKUs, and the backtest did not cover them. With n = 2, a t-multiplier (12.71 rather than 1.96) would make each interval about 6.5 times wider, so these intervals are optimistic. Order in small batches and update each baseline weekly.

## E4. AI log

See `AI_LOG.md`.

## E5. Repository quality

The run order above rebuilds every CSV file from `generate_data.py` onward. Functions have docstrings and snake_case names, and all paths are relative to the repository folder.
