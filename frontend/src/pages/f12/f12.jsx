import React, { useMemo, useState } from "react";
import "./f12.css";

const API = "http://localhost:5000/api/features/12";

function Feature12() {
  const [loading, setLoading] = useState(false);
  const [payload, setPayload] = useState(null);
  const [error, setError] = useState(null);

  const [hoursWorked, setHoursWorked] = useState("8");
  const [jobsCompleted, setJobsCompleted] = useState("24");
  const [rating, setRating] = useState("4.5");
  const [platform, setPlatform] = useState("");
  const [location, setLocation] = useState("");

  const loadModel = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetch(API);
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      if (data.status !== "success") throw new Error(data.message || "Failed to load model");
      setPayload(data);

      if (data.model?.supported_platforms?.length && !platform) {
        setPlatform(data.model.supported_platforms[0]);
      }
      if (data.model?.supported_locations?.length && !location) {
        setLocation(data.model.supported_locations[0]);
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const livePrediction = useMemo(() => {
    if (!payload?.model) return null;
    const h = Number(hoursWorked);
    const j = Number(jobsCompleted);
    const r = Number(rating);

    if (!Number.isFinite(h) || !Number.isFinite(j) || !Number.isFinite(r) || h <= 0) {
      return { error: "Please enter valid numeric values (hours > 0)." };
    }

    const model = payload.model;
    const platMul = model.platform_multipliers?.[platform] ?? 1.0;
    const locMul = model.location_multipliers?.[location] ?? 1.0;
    const ratingFactor = 0.85 + (r / 5) * 0.3;

    const predictedIncome = model.base_rate_per_hour * h * platMul * locMul * ratingFactor;
    const workloadRatio = j / h;
    const consistency = 1 / (1 + Math.abs(workloadRatio - model.avg_jobs_per_hour));
    const stabilityScore = Math.max(0, Math.min(100, (r / 5) * 55 + consistency * 45));
    const riskLevel = stabilityScore >= 70 ? "Safe" : stabilityScore >= 45 ? "Moderate" : "High Risk";

    return {
      predictedIncome: predictedIncome.toFixed(2),
      stabilityScore: stabilityScore.toFixed(2),
      workloadRatio: workloadRatio.toFixed(2),
      riskLevel
    };
  }, [payload, hoursWorked, jobsCompleted, rating, platform, location]);

  return (
    <div className="f12-wrap">
      <section className="f12-hero">
        <span className="f12-chip">Feature 12 · Live Prediction Engine</span>
        <h1>Predict Income & Stability from Worker Inputs</h1>
        <p>
          Load model metadata from backend, then simulate live predictions by editing
          worker parameters in real time.
        </p>
        <button className="f12-btn" onClick={loadModel} disabled={loading}>
          {loading ? "Loading Model..." : "Load Prediction Model"}
        </button>
      </section>

      {error && <div className="f12-error">❌ {error}</div>}

      {payload && (
        <div className="f12-content">
          <div className="f12-success">✅ {payload.message}</div>

          <section className="f12-card">
            <h2>Input Form</h2>
            <div className="f12-grid">
              <label>
                Hours Worked
                <input value={hoursWorked} onChange={(e) => setHoursWorked(e.target.value)} />
              </label>
              <label>
                Jobs Completed
                <input value={jobsCompleted} onChange={(e) => setJobsCompleted(e.target.value)} />
              </label>
              <label>
                Rating (1-5)
                <input value={rating} onChange={(e) => setRating(e.target.value)} />
              </label>
              <label>
                Platform
                <select value={platform} onChange={(e) => setPlatform(e.target.value)}>
                  {(payload.model?.supported_platforms || []).map((p) => (
                    <option key={p} value={p}>{p}</option>
                  ))}
                </select>
              </label>
              <label>
                Location
                <select value={location} onChange={(e) => setLocation(e.target.value)}>
                  {(payload.model?.supported_locations || []).map((l) => (
                    <option key={l} value={l}>{l}</option>
                  ))}
                </select>
              </label>
            </div>
          </section>

          <section className="f12-card">
            <h2>Live Prediction Result</h2>
            {livePrediction?.error ? (
              <p className="f12-warn">{livePrediction.error}</p>
            ) : (
              <div className="f12-metrics">
                <div className="f12-metric">
                  <span>Predicted Income</span>
                  <strong>{livePrediction?.predictedIncome}</strong>
                </div>
                <div className="f12-metric">
                  <span>Stability Score</span>
                  <strong>{livePrediction?.stabilityScore}</strong>
                </div>
                <div className="f12-metric">
                  <span>Workload Ratio</span>
                  <strong>{livePrediction?.workloadRatio}</strong>
                </div>
                <div className="f12-metric">
                  <span>Risk Level</span>
                  <strong>{livePrediction?.riskLevel}</strong>
                </div>
              </div>
            )}
          </section>

          <section className="f12-card">
            <h2>Model Formula</h2>
            <p><code>{payload.formula?.income}</code></p>
            <p><code>{payload.formula?.stability}</code></p>
          </section>

          <section className="f12-card">
            <h2>Backend Sample Prediction</h2>
            <pre className="f12-pre">{JSON.stringify(payload.sample_prediction, null, 2)}</pre>
          </section>

          <section className="f12-card">
            <h2>Logs</h2>
            <ul className="f12-list">
              {(payload.logs || []).map((line, i) => (
                <li key={`${line}-${i}`}>{line}</li>
              ))}
            </ul>
          </section>
        </div>
      )}
    </div>
  );
}

export default Feature12;