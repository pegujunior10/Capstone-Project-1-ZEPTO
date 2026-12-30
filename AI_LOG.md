# AI Log

| Task | Tool | What was asked | What was checked | What was changed |
|---|---|---|---|---|
| A1 to A3 | Claude Code (Claude Opus 5.6) | Full project brief pasted, with the request to follow all instructions | Row counts, 33 SKU IDs, 12 blanked values, 254 blanks and 4,332 weekly rows against the brief | Nothing; the counts matched the first time |
| B1 to B3 | Claude Code (Claude Opus 5.6) | Same request | 120 rows, 30 SKUs, week 147 labelled "Diwali" | Nothing |
| C1 to C3 | Claude Code (Claude Opus 5.6) | Same request | 360 rows; a leakage test that spoils all weeks after each origin | Nothing |
| D1 to D3 | Claude Code (Claude Opus 5.6) | Same request | Every defect was tested with its own query | The first audit script stopped on the rupee sign in Windows output; it was re-run with UTF-8 output |
| E1 to E3, README | Claude Code (Claude Opus 5.6) | Same request | Word limits, and every quoted figure compared with the script output or CSV files | TO COMPLETE: your own edits |

**My own checks:** TO COMPLETE: what you recalculated or reviewed yourself, any errors you found, and what you changed.

## Analysis limits

- The data is synthetic, so it cannot show how accurate the forecast would be on real sales.
- Sales are not the same as demand: a stock-out would look like low demand, and the data has no stock column.
- There are no columns for promotions, competitors, weather or shelf life, so causes cannot be shown.
- Each festival appears only two or three times, and the three new SKUs have only two non-festive weeks each.
