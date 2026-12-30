"""B1, B2 and E3: festive-uplift forecast for core SKUs, and the cold-start forecast."""
import math

import pandas as pd

WEEKLY_PATH = "data/weekly_demand.csv"
CALENDAR_PATH = "data/calendar.csv"
SKU_PATH = "data/sku_master.csv"
FORECAST_PATH = "outputs/forecast_next4w.csv"
COLD_START_PATH = "outputs/forecast_cold_start.csv"
ORIGIN = 144
HORIZON = 4
WINDOW = 12
MIN_WEEKS = 4


def load_weekly():
    """Return weekly demand with each SKU's category; non-festive weeks get an empty label."""
    weekly = pd.read_csv(WEEKLY_PATH).merge(
        pd.read_csv(SKU_PATH)[["sku_id", "sku_name", "category"]], on="sku_id", validate="many_to_one")
    return weekly.assign(festival_label=weekly["festival_label"].fillna(""))


def load_calendar_weeks():
    """Return one row per calendar week: week_no, week_start, festival_label."""
    calendar = pd.read_csv(CALENDAR_PATH)
    weeks = calendar[["week_no", "week_start", "festival_label"]].fillna({"festival_label": ""})
    return weeks.drop_duplicates().reset_index(drop=True)


def baseline(weekly, week_no, min_weeks=MIN_WEEKS):
    """R2: mean weekly_units of each SKU's non-festive weeks among week_no-12 to week_no-1.

    Returns sku_id, n_weeks, baseline_units. SKUs with fewer than min_weeks such weeks are left out.
    """
    in_window = weekly["week_no"].between(week_no - WINDOW, week_no - 1)
    normal = weekly[in_window & (weekly["is_festive_week"] == 0)]
    result = normal.groupby("sku_id")["weekly_units"].agg(n_weeks="size", baseline_units="mean").reset_index()
    return result[result["n_weeks"] >= min_weeks].reset_index(drop=True)


def festive_ratios(origin, weekly=None):
    """R3: weekly_units / baseline for every qualifying SKU and festive week up to the origin."""
    weekly = load_weekly() if weekly is None else weekly
    history = weekly[weekly["week_no"] <= origin]
    festive = history[history["is_festive_week"] == 1]
    parts = [rows.merge(baseline(history, week_no), on="sku_id") for week_no, rows in festive.groupby("week_no")]
    ratios = pd.concat(parts, ignore_index=True)
    return ratios.assign(ratio=ratios["weekly_units"] / ratios["baseline_units"])


def festive_multipliers(origin, weekly=None):
    """R4: mean festive ratio per category and festival_label, using weeks up to the origin only."""
    grouped = festive_ratios(origin, weekly).groupby(["category", "festival_label"])["ratio"]
    return grouped.agg(multiplier="mean", n_ratios="size").reset_index()


def project(base, origin, weekly):
    """R5: turn a table of baselines (sku_id, baseline_units) into forecasts for weeks origin+1 to origin+4."""
    skus = weekly[["sku_id", "category", "price_inr"]].drop_duplicates()
    weeks = load_calendar_weeks()
    weeks = weeks[weeks["week_no"].between(origin + 1, origin + HORIZON)]
    result = base.merge(skus, on="sku_id", validate="one_to_one").merge(weeks, how="cross")
    result = result.merge(festive_multipliers(origin, weekly), on=["category", "festival_label"], how="left")
    unseen = (result["festival_label"] != "") & result["multiplier"].isna()
    if unseen.any():
        raise ValueError(f"No past multiplier for: {sorted(result.loc[unseen, 'festival_label'].unique())}")
    result["multiplier"] = result["multiplier"].fillna(1.0)
    result["forecast_units"] = (result["baseline_units"] * result["multiplier"]).round(2)
    result["value_inr"] = (result["forecast_units"] * result["price_inr"]).round(2)
    return result.sort_values(["sku_id", "week_no"]).reset_index(drop=True)


def make_forecast(origin, weekly=None):
    """R5: four-week forecast for every qualifying SKU, using only weeks up to the origin."""
    weekly = load_weekly() if weekly is None else weekly
    history = weekly[weekly["week_no"] <= origin]
    columns = ["sku_id", "week_no", "week_start", "festival_label", "baseline_units", "multiplier",
               "forecast_units", "price_inr", "value_inr"]
    return project(baseline(history, origin + 1), origin, history)[columns]


def cold_start_skus(origin, weekly):
    """Return the SKU IDs that fail the 4-week rule at the origin."""
    history = weekly[weekly["week_no"] <= origin]
    return sorted(set(history["sku_id"]) - set(baseline(history, origin + 1)["sku_id"]))


def make_cold_start_forecast(origin, weekly):
    """E3(b): forecast the cold-start SKUs from however many non-festive weeks they have."""
    history = weekly[weekly["week_no"] <= origin]
    own = baseline(history, origin + 1, min_weeks=1)
    own = own[own["sku_id"].isin(cold_start_skus(origin, weekly))]
    columns = ["sku_id", "week_no", "festival_label", "n_weeks", "baseline_units", "multiplier",
               "forecast_units", "price_inr", "value_inr"]
    return project(own, origin, history)[columns]


def navratri_check(cold, weekly):
    """E3(c): predict the cold-start SKUs' Navratri weeks 143 and 144 and compare with actual units."""
    multipliers = festive_multipliers(ORIGIN, weekly).query("festival_label == 'Navratri'")
    actual = weekly[weekly["week_no"].isin([143, 144])][["sku_id", "category", "week_no", "weekly_units"]]
    check = actual.merge(cold[["sku_id", "baseline_units"]].drop_duplicates(), on="sku_id")
    check = check.merge(multipliers[["category", "multiplier"]], on="category")
    check["predicted"] = check["baseline_units"] * check["multiplier"]
    check["ape"] = (check["weekly_units"] - check["predicted"]).abs() / check["weekly_units"] * 100
    return check


def cold_start_intervals(weekly):
    """E3(d): baseline +/- 1.96 x SD / sqrt(n) for each cold-start SKU, with the t version for n = 2."""
    normal = weekly[(weekly["week_no"].between(ORIGIN - WINDOW + 1, ORIGIN)) & (weekly["is_festive_week"] == 0)]
    normal = normal[normal["sku_id"].isin(cold_start_skus(ORIGIN, weekly))]
    table = normal.groupby("sku_id")["weekly_units"].agg(n="size", mean="mean", sd="std").reset_index()
    margin = table["sd"] / table["n"].map(math.sqrt)
    return table.assign(lower=table["mean"] - 1.96 * margin, upper=table["mean"] + 1.96 * margin,
                        t_lower=table["mean"] - 12.71 * margin, t_upper=table["mean"] + 12.71 * margin)


def save_rounded(table, path):
    """Save a forecast with readable rounding; forecast_units and value_inr are already rounded."""
    table.assign(baseline_units=table["baseline_units"].round(2),
                 multiplier=table["multiplier"].round(4)).to_csv(path, index=False)


def main():
    """Create both forecast files and print the B2 and E3 results."""
    weekly = load_weekly()
    names = weekly[["sku_id", "sku_name"]].drop_duplicates().set_index("sku_id")["sku_name"]

    forecast = make_forecast(ORIGIN, weekly)
    save_rounded(forecast, FORECAST_PATH)
    print("== B1 multipliers used at origin 144 ==")
    used = festive_multipliers(ORIGIN, weekly)
    used = used[used["festival_label"].isin(forecast["festival_label"].unique())]
    print(used.round(4).to_string(index=False))
    print(f"\n== B2 forecast: {len(forecast)} rows, {forecast['sku_id'].nunique()} SKUs ==")
    by_week = forecast.groupby(["week_no", "week_start", "festival_label"])[["forecast_units", "value_inr"]].sum()
    print(by_week.round(2).reset_index().to_string(index=False))
    print(f"4-week total: {forecast['forecast_units'].sum():,.2f} units, INR {forecast['value_inr'].sum():,.2f}")
    print("Left out (cold start):", ", ".join(f"{s} {names[s]}" for s in cold_start_skus(ORIGIN, weekly)))

    cold = make_cold_start_forecast(ORIGIN, weekly)
    save_rounded(cold, COLD_START_PATH)
    print(f"\n== E3(b) cold-start forecast: {len(cold)} rows ==")
    print(cold.round(4).to_string(index=False))
    print(cold.groupby("sku_id")[["forecast_units", "value_inr"]].sum().round(2).to_string())
    print(f"4-week total: {cold['forecast_units'].sum():,.2f} units, INR {cold['value_inr'].sum():,.2f}")
    check = navratri_check(cold, weekly)
    print("\n== E3(c) Navratri reality check ==")
    print(check.round(2).to_string(index=False))
    print(f"mean ape: {check['ape'].mean():.2f}%")
    print("\n== E3(d) baseline intervals ==")
    print(cold_start_intervals(weekly).round(2).to_string(index=False))


if __name__ == "__main__":
    main()
