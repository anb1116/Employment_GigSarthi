import React, { useState } from "react";
import "./f13.css";

const API = "http://localhost:5000/api/features/13";

function Feature13() {
  const [loading, setLoading] = useState(false);
  const [payload, setPayload] = useState(null);
  const [error, setError] = useState(null);

  const runFeature = async () => {
    setLoading(true);
    setError(null);
    setPayload(null);
    try {
      const res = await fetch(API);
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      if (data.status !== "success") {
        throw new Error(data.message || "Forecast failed");
      }
      setPayload(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="f13-wrap">
      <section className="f13-hero">
        <span className="f13-chip">Feature 13 · Forecasting Engine</span>
        <h1>7-Day Income Forecast</h1>
        <p>
          Predict near-term income trends for gig workers using rolling averages
          and momentum from recent performance.
        </p>
        <button onClick={runFeature} disabled={loading} className="f13-btn">
          {loading ? "Running Forecast..." : "Run Forecast Engine"}
        </button>
      </section>

      {error && <div className="f13-error">❌ {error}</div>}

      {payload && (
        <div className="f13-content">
          <div className="f13-success">✅ {payload.message}</div>

          <section className="f13-card">
            <h2>Forecast Summary</h2>
            <div className="f13-metrics">
              <div className="f13-metric">
                <span>Trend</span>
                <strong>{payload.trend}</strong>
              </div>
              <div className="f13-metric">
                <span>Historical Points</span>
                <strong>{payload.summary?.historical_points}</strong>
              </div>
              <div className="f13-metric">
                <span>Latest Smoothed Income</span>
                <strong>{payload.summary?.latest_smoothed_income}</strong>
              </div>
              <div className="f13-metric">
                <span>Avg Forecast (7D)</span>
                <strong>{payload.summary?.forecast_avg_next_7_days}</strong>
              </div>
            </div>
          </section>

          {payload.chart && (
            <section className="f13-card">
              <h2>{payload.chart.title}</h2>
              <img
                className="f13-chart"
                src={`http://localhost:5000/${payload.chart.path}`}
                alt={payload.chart.title}
              />
              <p className="f13-insight">💡 {payload.chart.insight}</p>
            </section>
          )}

          <section className="f13-card">
            <h2>Next 7 Days Forecast</h2>
            <div className="f13-table-wrap">
              <table className="f13-table">
                <thead>
                  <tr>
                    <th>Date</th>
                    <th>Predicted Income</th>
                  </tr>
                </thead>
                <tbody>
                  {(payload.forecast || []).map((row, i) => (
                    <tr key={`${row.date}-${i}`}>
                      <td>{row.date}</td>
                      <td>{row.predicted_income}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>

          <section className="f13-card">
            <h2>Insights</h2>
            <ul className="f13-list">
              {(payload.insights || []).map((line, i) => (
                <li key={`${line}-${i}`}>{line}</li>
              ))}
            </ul>
          </section>

          <section className="f13-card">
            <h2>Execution Logs</h2>
            <ul className="f13-list">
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

export default Feature13;