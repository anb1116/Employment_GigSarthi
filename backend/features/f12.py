import csv
import json
import os
import statistics
from collections import defaultdict


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.abspath(os.path.join(BASE_DIR, "..", ".."))
DATA_PATH = os.path.join(ROOT_DIR, "data", "raw", "gig_dirty_data.csv")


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


def load_clean_records():
    if not os.path.exists(DATA_PATH):
        raise FileNotFoundError(f"Dataset not found: {DATA_PATH}")

    records = []
    with open(DATA_PATH, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            hours = to_float(row.get("hours_worked"))
            income = to_float(row.get("earnings_per_day"))
            jobs = to_float(row.get("jobs_completed"))
            rating = to_float(row.get("rating"))

            if hours is None or income is None or jobs is None or rating is None:
                continue
            if not (1 <= hours <= 16):
                continue
            if jobs < 0:
                continue
            if not (1 <= rating <= 5):
                continue

            rec = {
                "platform": row.get("platform", "Unknown"),
                "location": row.get("location", "Unknown"),
                "hours": float(hours),
                "income": float(income),
                "jobs": float(jobs),
                "rating": float(rating),
            }
            records.append(rec)
    return records


def build_model_summary(records):
    if not records:
        raise ValueError("No valid records available for model summary.")

    # Base earning per hour from dataset
    all_eff = [r["income"] / r["hours"] for r in records if r["hours"] > 0]
    base_rate_per_hour = statistics.mean(all_eff) if all_eff else 0.0

    platform_eff = defaultdict(list)
    location_eff = defaultdict(list)
    for r in records:
        eff = r["income"] / r["hours"] if r["hours"] > 0 else 0.0
        platform_eff[r["platform"]].append(eff)
        location_eff[r["location"]].append(eff)

    platform_multipliers = {}
    for k, vals in platform_eff.items():
        avg_eff = statistics.mean(vals) if vals else base_rate_per_hour
        platform_multipliers[k] = round(avg_eff / base_rate_per_hour, 3) if base_rate_per_hour else 1.0

    location_multipliers = {}
    for k, vals in location_eff.items():
        avg_eff = statistics.mean(vals) if vals else base_rate_per_hour
        location_multipliers[k] = round(avg_eff / base_rate_per_hour, 3) if base_rate_per_hour else 1.0

    jobs_per_hour_vals = [r["jobs"] / r["hours"] for r in records if r["hours"] > 0]
    avg_jobs_per_hour = statistics.mean(jobs_per_hour_vals) if jobs_per_hour_vals else 0.0

    rating_vals = [r["rating"] for r in records]
    avg_rating = statistics.mean(rating_vals) if rating_vals else 4.0

    return {
        "base_rate_per_hour": round(base_rate_per_hour, 3),
        "avg_jobs_per_hour": round(avg_jobs_per_hour, 3),
        "avg_rating": round(avg_rating, 3),
        "platform_multipliers": platform_multipliers,
        "location_multipliers": location_multipliers,
        "supported_platforms": sorted(platform_multipliers.keys()),
        "supported_locations": sorted(location_multipliers.keys()),
    }


def sample_prediction(model):
    # Demonstrative sample for frontend reference
    hours = 8
    jobs = 24
    rating = 4.5
    platform = model["supported_platforms"][0] if model["supported_platforms"] else "Swiggy"
    location = model["supported_locations"][0] if model["supported_locations"] else "Delhi"
    plat_mul = model["platform_multipliers"].get(platform, 1.0)
    loc_mul = model["location_multipliers"].get(location, 1.0)
    rating_factor = 0.85 + (rating / 5.0) * 0.3

    predicted_income = model["base_rate_per_hour"] * hours * plat_mul * loc_mul * rating_factor

    workload_ratio = jobs / hours if hours else 0
    stability_score = max(0.0, min(100.0, (rating / 5.0) * 55 + (1 / (1 + abs(workload_ratio - model["avg_jobs_per_hour"]))) * 45))
    risk = "Safe" if stability_score >= 70 else "Moderate" if stability_score >= 45 else "High Risk"

    return {
        "inputs": {
            "hours_worked": hours,
            "jobs_completed": jobs,
            "rating": rating,
            "platform": platform,
            "location": location,
        },
        "predicted_income": round(predicted_income, 2),
        "stability_score": round(stability_score, 2),
        "risk_level": risk,
    }


def run_feature():
    records = load_clean_records()
    model = build_model_summary(records)
    sample = sample_prediction(model)

    return {
        "status": "success",
        "message": "Live prediction model ready. Enter worker inputs on frontend to predict income and stability.",
        "model": model,
        "sample_prediction": sample,
        "formula": {
            "income": "predicted_income = base_rate_per_hour * hours_worked * platform_multiplier * location_multiplier * rating_factor",
            "stability": "stability_score = rating_component + workload_consistency_component, clamped to 0-100"
        },
        "logs": [
            f"Loaded {len(records)} clean records from dataset.",
            "Computed platform and location multipliers.",
            "Prepared live prediction model metadata."
        ]
    }


if __name__ == "__main__":
    try:
        print(json.dumps(run_feature()))
    except Exception as e:
        print(json.dumps({"status": "error", "message": str(e)}))
