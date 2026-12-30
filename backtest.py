"""C1 to C3: backtest the forecast at three past origins and add an accuracy band to the forecast."""
import pandas as pd

from forecast import FORECAST_PATH, load_weekly, make_forecast

BACKTEST_PATH = "outputs/backtest.csv"
ORIGINS = [94, 113, 134]


def ape(actual, forecast):
    """Absolute percentage error, in percent."""
    return abs(actual - forecast) / actual * 100


def run_backtest(weekly):
    """C1: forecast from each origin, then attach actual units, the no-uplift forecast and both errors."""
    parts = [make_forecast(origin, weekly).assign(origin=origin) for origin in ORIGINS]
    result = pd.concat(parts, ignore_index=True)
    actual = weekly[["sku_id", "week_no", "category", "is_festive_week", "weekly_units"]]
    result = result.merge(actual.rename(columns={"weekly_units": "actual_units"}),
                          on=["sku_id", "week_no"], validate="one_to_one")
    result["no_uplift_units"] = result["baseline_units"]
    result["ape_model"] = ape(result["actual_units"], result["forecast_units"])
    result["ape_no_uplift"] = ape(result["actual_units"], result["no_uplift_units"])
    return result[["origin", "sku_id", "category", "week_no", "week_start", "festival_label", "is_festive_week",
                   "baseline_units", "multiplier", "forecast_units", "no_uplift_units", "actual_units",
                   "ape_model", "ape_no_uplift"]]


def future_is_ignored(weekly):
    """Return True if spoiling every week after an origin leaves that origin's forecast unchanged."""
    for origin in ORIGINS:
        spoiled = weekly.assign(weekly_units=weekly["weekly_units"].where(weekly["week_no"] <= origin, 999999.0))
        if not make_forecast(origin, spoiled).equals(make_forecast(origin, weekly)):
            return False
    return True


def mape_table(backtest, keys):
    """C2: mean ape of the model and of the no-uplift forecast for each group."""
    grouped = backtest.groupby(keys)
    table = grouped[["ape_model", "ape_no_uplift"]].mean().round(2)
    return table.assign(rows=grouped.size()).reset_index()


def add_band(forecast, mean_error, sd_error):
    """C3: add lower_units and upper_units = forecast x (1 + mean -/+ 1.96 x SD)."""
    return forecast.assign(
        lower_units=(forecast["forecast_units"] * (1 + mean_error - 1.96 * sd_error)).round(2),
        upper_units=(forecast["forecast_units"] * (1 + mean_error + 1.96 * sd_error)).round(2))


def main():
    """Run the backtest, print the C2 and C3 results and update the forecast file with its band."""
    weekly = load_weekly()
    backtest = run_backtest(weekly)
    backtest.round(4).to_csv(BACKTEST_PATH, index=False)
    print(f"== C1 backtest: {len(backtest)} rows ==")
    print(backtest.groupby("origin").agg(rows=("sku_id", "size"), skus=("sku_id", "nunique"),
                                         first_week=("week_no", "min"), last_week=("week_no", "max")).to_string())
    print("Forecasts unchanged when all later weeks are spoiled:", future_is_ignored(weekly))

    print("\n== C2 MAPE (percent) ==")
    print(f"overall: model {backtest['ape_model'].mean():.2f}, no uplift {backtest['ape_no_uplift'].mean():.2f}")
    for keys in ["is_festive_week", "category", ["origin", "week_no", "festival_label"]]:
        print(mape_table(backtest, keys).to_string(index=False), end="\n\n")

    error = (backtest["actual_units"] - backtest["forecast_units"]) / backtest["forecast_units"]
    mean_error, sd_error = error.mean(), error.std(ddof=1)
    within = {k: 100 * ((error - mean_error).abs() <= k * sd_error).mean() for k in (1, 2)}
    band = add_band(backtest, mean_error, sd_error)
    inside = band["actual_units"].between(band["lower_units"], band["upper_units"])
    print("== C3 accuracy band ==")
    print(f"mean error: {mean_error:.4f}, SD: {sd_error:.4f}")
    print(f"band: forecast x {1 + mean_error - 1.96 * sd_error:.4f} to forecast x {1 + mean_error + 1.96 * sd_error:.4f}")
    print(f"within 1 SD: {within[1]:.2f}% (rule: 68%), within 2 SD: {within[2]:.2f}% (rule: 95%)")
    print(f"actuals inside the band: {100 * inside.mean():.2f}% ({inside.sum()} of {len(inside)})")
    print(f"outside: {(band['actual_units'] < band['lower_units']).sum()} below, "
          f"{(band['actual_units'] > band['upper_units']).sum()} above")
    festive = backtest["is_festive_week"] == 1
    print(f"inside the band: festive weeks {100 * inside[festive].mean():.2f}%, other weeks {100 * inside[~festive].mean():.2f}%")

    forecast = add_band(pd.read_csv(FORECAST_PATH), mean_error, sd_error)
    forecast.to_csv(FORECAST_PATH, index=False)
    totals = forecast.assign(lower_inr=forecast["lower_units"] * forecast["price_inr"],
                             upper_inr=forecast["upper_units"] * forecast["price_inr"])
    columns = ["lower_units", "forecast_units", "upper_units", "lower_inr", "value_inr", "upper_inr"]
    by_week = totals.groupby("week_no")[columns].sum()
    by_week.loc["total"] = by_week.sum()
    print("\n== Forecast with band, cluster totals ==")
    print(by_week.round(2).to_string())


if __name__ == "__main__":
    main()
