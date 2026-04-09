import csv
import json
import math
import os
import statistics
from collections import defaultdict


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.abspath(os.path.join(BASE_DIR, "..", ".."))
OUTPUT_DIR = os.path.join(ROOT_DIR, "backend", "outputs")
DATA_PATH = os.path.join(ROOT_DIR, "data", "raw", "gig_dirty_data.csv")


def ensure_output_dir():
    os.makedirs(OUTPUT_DIR, exist_ok=True)


def to_float(value):
    if value is None:
        return None
    text = str(value).strip().lower()
    if text in ("", "nan", "none", "??"):
        return None
    mapping = {"ten": 10.0, "eight": 8.0, "zero": 0.0}
    if text in mapping:
        return mapping[text]
    try:
        return float(text)
    except Exception:
        return None


def median(values):
    vals = sorted(v for v in values if v is not None)
    if not vals:
        return 0.0
    n = len(vals)
    mid = n // 2
    if n % 2 == 1:
        return vals[mid]
    return (vals[mid - 1] + vals[mid]) / 2


def quantile(values, q):
    vals = sorted(v for v in values if v is not None)
    if not vals:
        return 0.0
    pos = (len(vals) - 1) * q
    lower = math.floor(pos)
    upper = math.ceil(pos)
    if lower == upper:
        return vals[int(pos)]
    return vals[lower] + (vals[upper] - vals[lower]) * (pos - lower)


def pearson(x_vals, y_vals):
    pairs = [(x, y) for x, y in zip(x_vals, y_vals) if x is not None and y is not None]
    if len(pairs) < 2:
        return 0.0
    xs = [p[0] for p in pairs]
    ys = [p[1] for p in pairs]
    mean_x = statistics.mean(xs)
    mean_y = statistics.mean(ys)
    num = sum((x - mean_x) * (y - mean_y) for x, y in pairs)
    den_x = sum((x - mean_x) ** 2 for x in xs)
    den_y = sum((y - mean_y) ** 2 for y in ys)
    den = math.sqrt(den_x * den_y)
    if den == 0:
        return 0.0
    return num / den


def load_and_clean():
    if not os.path.exists(DATA_PATH):
        raise FileNotFoundError(f"Dataset not found at {DATA_PATH}")

    with open(DATA_PATH, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    for r in rows:
        r["hours_worked"] = to_float(r.get("hours_worked"))
        r["earnings_per_day"] = to_float(r.get("earnings_per_day"))
        r["jobs_completed"] = to_float(r.get("jobs_completed"))
        r["rating"] = to_float(r.get("rating"))

    med_earnings = median(r["earnings_per_day"] for r in rows)
    med_jobs = median(r["jobs_completed"] for r in rows)
    med_rating = median(r["rating"] for r in rows)
    med_hours = median(r["hours_worked"] for r in rows)

    cleaned = []
    for r in rows:
        hours = r["hours_worked"] if r["hours_worked"] is not None else med_hours
        earnings = r["earnings_per_day"] if r["earnings_per_day"] is not None else med_earnings
        jobs = r["jobs_completed"] if r["jobs_completed"] is not None else med_jobs
        rating = r["rating"] if r["rating"] is not None else med_rating

        if not (1 <= hours <= 16):
            continue
        if jobs < 0:
            continue
        if not (1 <= rating <= 5):
            continue

        nr = dict(r)
        nr["hours_worked"] = float(hours)
        nr["earnings_per_day"] = float(earnings)
        nr["jobs_completed"] = float(jobs)
        nr["rating"] = float(rating)
        cleaned.append(nr)

    q1 = quantile((r["earnings_per_day"] for r in cleaned), 0.25)
    q3 = quantile((r["earnings_per_day"] for r in cleaned), 0.75)
    iqr = q3 - q1
    lower, upper = q1 - 1.5 * iqr, q3 + 1.5 * iqr
    cleaned = [r for r in cleaned if lower <= r["earnings_per_day"] <= upper]
    return cleaned


def engineer_features(rows):
    platform_incomes = defaultdict(list)
    for r in rows:
        platform_incomes[r.get("platform", "Unknown")].append(r["earnings_per_day"])
    platform_var = {}
    for p, vals in platform_incomes.items():
        platform_var[p] = statistics.variance(vals) if len(vals) > 1 else 0.0

    engineered = []
    for r in rows:
        jobs = r["jobs_completed"]
        hours = r["hours_worked"]
        income = r["earnings_per_day"]
        new_r = dict(r)
        new_r["efficiency_score"] = round(income / hours, 2) if hours else 0.0
        new_r["workload_ratio"] = round(jobs / hours, 2) if hours else 0.0
        new_r["income_per_job"] = round(income / jobs, 2) if jobs else 0.0
        new_r["income_variance_by_platform"] = round(platform_var.get(r.get("platform", "Unknown"), 0.0), 2)
        engineered.append(new_r)
    return engineered


def save_engineered_dataset(rows):
    path = os.path.join(OUTPUT_DIR, "f06_engineered_dataset.csv")
    if not rows:
        return "outputs/f06_engineered_dataset.csv"
    keys = list(rows[0].keys())
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=keys)
        writer.writeheader()
        writer.writerows(rows)
    return "outputs/f06_engineered_dataset.csv"


def chart_income_distribution(rows):
    import matplotlib.pyplot as plt
    vals = [r["earnings_per_day"] for r in rows]
    path_abs = os.path.join(OUTPUT_DIR, "f06_income_distribution.png")
    plt.figure(figsize=(8, 5))
    plt.hist(vals, bins=18, color="#7C3AED", edgecolor="#FFFFFF", alpha=0.9)
    plt.title("Income Distribution (Earnings per Day)")
    plt.xlabel("Earnings per Day")
    plt.ylabel("Worker Count")
    plt.grid(axis="y", linestyle="--", alpha=0.35)
    plt.tight_layout()
    plt.savefig(path_abs, dpi=140)
    plt.close()
    med = statistics.median(vals) if vals else 0
    mean = statistics.mean(vals) if vals else 0
    return {
        "path": "outputs/f06_income_distribution.png",
        "title": "Income Distribution",
        "insight": f"Median daily earning is {med:.2f}; distribution is {'right-skewed' if mean > med else 'balanced'}."
    }


def chart_workload_vs_income(rows):
    import matplotlib.pyplot as plt
    x = [r["hours_worked"] for r in rows]
    y = [r["earnings_per_day"] for r in rows]
    path_abs = os.path.join(OUTPUT_DIR, "f06_workload_vs_income.png")
    plt.figure(figsize=(8, 5))
    plt.scatter(x, y, c="#2563EB", alpha=0.65)
    plt.title("Workload vs Income")
    plt.xlabel("Hours Worked")
    plt.ylabel("Earnings per Day")
    plt.grid(linestyle="--", alpha=0.35)
    plt.tight_layout()
    plt.savefig(path_abs, dpi=140)
    plt.close()
    corr = pearson(x, y)
    strength = "strong" if abs(corr) >= 0.6 else "moderate" if abs(corr) >= 0.3 else "weak"
    return {
        "path": "outputs/f06_workload_vs_income.png",
        "title": "Workload vs Income Scatter",
        "insight": f"Correlation between hours and earnings is {corr:.2f}, indicating a {strength} relationship."
    }


def chart_platform_comparison(rows):
    import matplotlib.pyplot as plt
    grouped = defaultdict(list)
    for r in rows:
        grouped[r.get("platform", "Unknown")].append(r["earnings_per_day"])
    platforms = []
    avg_incomes = []
    for p, vals in grouped.items():
        platforms.append(p)
        avg_incomes.append(statistics.mean(vals))
    paired = sorted(zip(platforms, avg_incomes), key=lambda x: x[1], reverse=True)
    platforms = [p for p, _ in paired]
    avg_incomes = [v for _, v in paired]

    path_abs = os.path.join(OUTPUT_DIR, "f06_platform_comparison.png")
    plt.figure(figsize=(8, 5))
    bars = plt.bar(platforms, avg_incomes, color="#0EA5E9")
    plt.title("Platform Comparison by Average Income")
    plt.xlabel("Platform")
    plt.ylabel("Avg Earnings per Day")
    plt.grid(axis="y", linestyle="--", alpha=0.35)
    for bar, val in zip(bars, avg_incomes):
        plt.text(bar.get_x() + bar.get_width() / 2, bar.get_height(), f"{val:.0f}",
                 ha="center", va="bottom", fontsize=9)
    plt.tight_layout()
    plt.savefig(path_abs, dpi=140)
    plt.close()

    best_platform = platforms[0] if platforms else "N/A"
    return {
        "path": "outputs/f06_platform_comparison.png",
        "title": "Platform Income Comparison",
        "insight": f"{best_platform} leads on average daily income among observed platforms."
    }


def chart_correlation_heatmap(rows):
    import matplotlib.pyplot as plt
    labels = [
        "earnings_per_day",
        "hours_worked",
        "jobs_completed",
        "rating",
        "efficiency_score",
        "workload_ratio",
        "income_per_job",
    ]
    series = {k: [r[k] for r in rows] for k in labels}

    matrix = []
    for i in labels:
        row_vals = []
        for j in labels:
            row_vals.append(round(pearson(series[i], series[j]), 2))
        matrix.append(row_vals)

    path_abs = os.path.join(OUTPUT_DIR, "f06_correlation_heatmap.png")
    fig, ax = plt.subplots(figsize=(8, 6))
    im = ax.imshow(matrix, cmap="coolwarm", vmin=-1, vmax=1)
    ax.set_xticks(range(len(labels)))
    ax.set_yticks(range(len(labels)))
    ax.set_xticklabels(labels, rotation=35, ha="right")
    ax.set_yticklabels(labels)
    for i in range(len(labels)):
        for j in range(len(labels)):
            ax.text(j, i, f"{matrix[i][j]:.2f}", ha="center", va="center", fontsize=8)
    ax.set_title("Feature Correlation Heatmap")
    fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    plt.tight_layout()
    plt.savefig(path_abs, dpi=140)
    plt.close()

    best_pair = ("N/A", "N/A", 0.0)
    for i in range(len(labels)):
        for j in range(i + 1, len(labels)):
            val = abs(matrix[i][j])
            if val > abs(best_pair[2]):
                best_pair = (labels[i], labels[j], matrix[i][j])

    return {
        "path": "outputs/f06_correlation_heatmap.png",
        "title": "Correlation Heatmap",
        "insight": f"Strongest non-trivial relationship is between {best_pair[0]} and {best_pair[1]} ({best_pair[2]:.2f})."
    }


def run_feature():
    ensure_output_dir()

    logs = []
    logs.append("Loading source dataset...")
    cleaned = load_and_clean()
    logs.append(f"After cleaning, {len(cleaned)} valid records remain.")

    engineered = engineer_features(cleaned)
    logs.append("Engineered features: efficiency_score, workload_ratio, income_per_job, income_variance_by_platform.")

    csv_rel_path = save_engineered_dataset(engineered)
    logs.append("Saved engineered dataset for downstream modules.")

    charts = []
    try:
        import matplotlib  # noqa: F401
        charts = [
            chart_income_distribution(engineered),
            chart_workload_vs_income(engineered),
            chart_platform_comparison(engineered),
            chart_correlation_heatmap(engineered),
        ]
        logs.append("Generated 4 analytical charts.")
    except Exception as e:
        logs.append(f"Chart generation skipped: {str(e)}")

    def avg(col):
        vals = [r[col] for r in engineered if r.get(col) is not None]
        return round(statistics.mean(vals), 2) if vals else 0.0

    metrics = {
        "avg_income": avg("earnings_per_day"),
        "avg_hours": avg("hours_worked"),
        "avg_jobs_completed": avg("jobs_completed"),
        "avg_efficiency_score": avg("efficiency_score"),
        "income_hours_correlation": round(
            pearson(
                [r["earnings_per_day"] for r in engineered],
                [r["hours_worked"] for r in engineered]
            ),
            3
        ),
    }

    platform_group = defaultdict(list)
    for r in engineered:
        platform_group[r.get("platform", "Unknown")].append(r)
    platform_summary = []
    for platform, vals in platform_group.items():
        platform_summary.append({
            "platform": platform,
            "workers": len(vals),
            "avg_income": round(statistics.mean(v["earnings_per_day"] for v in vals), 2),
            "avg_efficiency": round(statistics.mean(v["efficiency_score"] for v in vals), 2),
        })
    platform_summary.sort(key=lambda x: x["avg_income"], reverse=True)

    preview_cols = [
        "worker_id",
        "platform",
        "location",
        "earnings_per_day",
        "hours_worked",
        "jobs_completed",
        "efficiency_score",
        "workload_ratio",
        "income_per_job",
    ]
    preview = [{k: r.get(k) for k in preview_cols} for r in engineered[:25]]

    return {
        "status": "success",
        "message": "Feature Engineering & Income Intelligence complete.",
        "metrics": metrics,
        "charts": charts,
        "platform_summary": platform_summary,
        "data": preview,
        "csv_path": csv_rel_path,
        "logs": logs,
    }


if __name__ == "__main__":
    try:
        print(json.dumps(run_feature()))
    except Exception as e:
        print(json.dumps({"status": "error", "message": str(e)}))
