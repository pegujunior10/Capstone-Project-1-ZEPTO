"""A1: clean the raw daily sales and save data/clean_daily_sales.csv."""
import pandas as pd

RAW_PATH = "data/raw_daily_sales.csv"
CLEAN_PATH = "data/clean_daily_sales.csv"
MAX_DAILY_UNITS = 1000


def log_step(rule, before, after, affected):
    """Return one line of the cleaning log: rows and distinct SKU IDs before and after a rule."""
    return {
        "rule": rule,
        "rows_before": len(before), "rows_after": len(after),
        "skus_before": before["sku_id"].nunique(), "skus_after": after["sku_id"].nunique(),
        "rows_affected": int(affected),
    }


def clean_sales(raw):
    """Apply the five A1 rules in order and return (clean table, cleaning log)."""
    log = []

    deduped = raw.drop_duplicates()
    log.append(log_step("1 drop exact duplicates", raw, deduped, len(raw) - len(deduped)))

    tidy_ids = deduped.assign(sku_id=deduped["sku_id"].str.strip().str.upper())
    changed = (tidy_ids["sku_id"] != deduped["sku_id"]).sum()
    log.append(log_step("2 tidy sku_id", deduped, tidy_ids, changed))

    price_text = tidy_ids["selling_price"].astype(str)
    prices = price_text.str.replace(r"[^0-9]", "", regex=True).astype(int)
    priced = tidy_ids.assign(price_inr=prices).drop(columns="selling_price")
    log.append(log_step("3 price text to price_inr", tidy_ids, priced, (~price_text.str.fullmatch(r"[0-9]+")).sum()))

    too_high = priced["units_sold"] > MAX_DAILY_UNITS
    capped = priced.assign(units_sold=priced["units_sold"].mask(too_high))
    log.append(log_step("4 blank units above 1,000", priced, capped, too_high.sum()))

    # Rule 5: the blanks that were already there are kept as blanks, never filled with 0.
    log.append(log_step("5 leave other blanks blank", capped, capped, priced["units_sold"].isna().sum()))

    return capped[["sale_date", "sku_id", "units_sold", "price_inr"]], pd.DataFrame(log)


def main():
    """Clean the raw file, save the result and print the log with its checks."""
    clean, log = clean_sales(pd.read_csv(RAW_PATH))
    clean.to_csv(CLEAN_PATH, index=False)
    print(log.to_string(index=False))
    print("\nChecks on the clean table")
    print("exact duplicate rows:", clean.duplicated().sum())
    print("SKU IDs not matching SKU + 3 digits:", (~clean["sku_id"].str.fullmatch(r"SKU\d{3}")).sum())
    print("SKU-days appearing more than once:", clean.duplicated(["sale_date", "sku_id"]).sum())
    print("SKUs with more than one price:", (clean.groupby("sku_id")["price_inr"].nunique() > 1).sum())
    print("largest units_sold:", int(clean["units_sold"].max()))
    print("blank units_sold:", clean["units_sold"].isna().sum())
    print("zero units_sold:", (clean["units_sold"] == 0).sum())


if __name__ == "__main__":
    main()
