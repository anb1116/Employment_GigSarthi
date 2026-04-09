import csv
import json
import os
import statistics
from datetime import datetime, timedelta


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.abspath(os.path.join(BASE_DIR, "..", ".."))
OUTPUT_DIR = os.path.join(ROOT_DIR, "backend", "outputs")
DATA_PATH = os.path.join(ROOT_DIR, "data", "raw", "gig_dirty_data.csv")


def ensure_output_dir():
    os.makedirs(OUTPUT_DIR, exist_ok=True)


def to_float(value):
    if value is None:
        return None
    txt = str(value).strip().lower()
    if txt in ("", "nan", "none", "??"):
        return None
    mapping = {"ten": 10.0, "eight": 8.0, "zero": 0.0}
    if txt in mapping:
        return mapping[txt]
    try:
        return float(txt)
    except Exception:
        return None


def load_daily_income_series():
    if not os.path.exists(DATA_PATH):
        raise FileNotFoundError(f"Dataset not found at {DATA_PATH}")

    date_income = {}
    with open(DATA_PATH, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            date_str = row.get("date", "").strip()
            if not date_str:
                continue
            income = to_float(row.get("earnings_per_day"))
            if income is None or income <= 0:
                continue
            date_income.setdefault(date_str, []).append(income)

    if not date_income:
        raise ValueError("No valid daily income data found in dataset.")

    timeline = []
    for d, incomes in date_income.items():
        try:
            parsed = datetime.strptime(d, "%Y-%m-%d")
            timeline.append((parsed, statistics.mean(incomes)))
        except Exception:
            continue

    timeline.sort(key=lambda x: x[0])
    return timeline


def classify_trend(values):
    if len(values) < 3:
        return "Stable"
    head = statistics.mean(values[: max(1, len(values) // 3)])
    tail = statistics.mean(values[-max(1, len(values) // 3):])
    change_pct = ((tail - head) / head * 100) if head else 0.0
    if change_pct > 8:
        return "Increasing"
    if change_pct < -8:
        return "Decreasing"
    return "Stable"


def rolling_average(values, window=3):
    out = []
    for i in range(len(values)):
        start = max(0, i - window + 1)
        chunk = values[start: i + 1]
        out.append(statistics.mean(chunk))
    return out


def forecast_next_7_days(values):
    # Simple approach: weighted moving average on latest 7 points
    if not values:
        return [0.0] * 7
    recent = values[-7:] if len(values) >= 7 else values
    base = statistics.mean(recent)

    # Mild momentum from recent drift
    drift = 0.0
    if len(recent) >= 2:
        drift = (recent[-1] - recent[0]) / max(1, len(recent) - 1)

    preds = []
    current = base
    for day in range(1, 8):
        current = max(0.0, current + drift * 0.35)
        preds.append(round(current, 2))
    return preds


def create_chart(history_dates, history_values, forecast_dates, forecast_values):
    try:
        import matplotlib.pyplot as plt
    except Exception:
        return None

    chart_path_abs = os.path.join(OUTPUT_DIR, "f13_forecast_7day.png")
    plt.figure(figsize=(10, 5))
    plt.plot(history_dates, history_values, marker="o", linewidth=2, label="Historical Avg Income")
    plt.plot(forecast_dates, forecast_values, marker="o", linestyle="--", linewidth=2, label="Forecast (Next 7 Days)")
    plt.title("Income Forecast: Next 7 Days")
    plt.xlabel("Date")
    plt.ylabel("Avg Daily Income")
    plt.xticks(rotation=30)
    plt.grid(axis="y", linestyle="--", alpha=0.35)
    plt.legend()
    plt.tight_layout()
    plt.savefig(chart_path_abs, dpi=140)
    plt.close()

    return {
        "path": "outputs/f13_forecast_7day.png",
        "title": "7-Day Income Forecast",
        "insight": "Forecast is based on recent moving average with light momentum adjustment."
    }


def run_feature():
    ensure_output_dir()

    logs = []
    logs.append("Loading daily income series from raw dataset.")
    timeline = load_daily_income_series()

    dates = [d for d, _ in timeline]
    values = [v for _, v in timeline]
    logs.append(f"Prepared {len(values)} historical daily points.")

    smooth = rolling_average(values, window=3)
    trend = classify_trend(smooth)
    logs.append(f"Trend classification computed: {trend}.")

    forecast_vals = forecast_next_7_days(smooth)
    last_date = dates[-1]
    forecast_dates = [last_date + timedelta(days=i) for i in range(1, 8)]

    chart = create_chart(
        [d.strftime("%m-%d") for d in dates[-20:]],
        smooth[-20:],
        [d.strftime("%m-%d") for d in forecast_dates],
        forecast_vals
    )
    if chart:
        logs.append("Generated forecast chart image.")
    else:
        logs.append("matplotlib not available, chart skipped.")

    forecast_table = [
        {
            "date": d.strftime("%Y-%m-%d"),
            "predicted_income": v
        }
        for d, v in zip(forecast_dates, forecast_vals)
    ]

    avg_next_week = round(statistics.mean(forecast_vals), 2)
    delta = round(forecast_vals[-1] - smooth[-1], 2) if smooth else 0.0
    direction = "higher" if delta > 0 else "lower" if delta < 0 else "flat"

    insights = [
        f"Current trend appears {trend.lower()} based on rolling average.",
        f"Expected average daily income for the next 7 days is {avg_next_week}.",
        f"Day-7 projection is {abs(delta):.2f} {direction} than latest smoothed historical value."
    ]

    return {
        "status": "success",
        "message": "7-day forecasting complete.",
        "trend": trend,
        "forecast": forecast_table,
        "summary": {
            "historical_points": len(values),
            "latest_smoothed_income": round(smooth[-1], 2) if smooth else 0.0,
            "forecast_avg_next_7_days": avg_next_week
        },
        "chart": chart,
        "insights": insights,
        "logs": logs
    }


if __name__ == "__main__":
    try:
        print(json.dumps(run_feature()))
    except Exception as e:
        print(json.dumps({"status": "error", "message": str(e)}))
