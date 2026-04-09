import React, { useState } from "react";
import "./f06.css";

const API = "http://localhost:5000/api/features/06";

function Feature06() {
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
        throw new Error(data.message || "Feature execution failed");
      }
      setPayload(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const metrics = payload?.metrics || {};
  const charts = payload?.charts || [];
  const platformSummary = payload?.platform_summary || [];
  const rows = payload?.data || [];
  const logs = payload?.logs || [];

  return (
    <div className="f06-wrap">
      <header className="f06-header">
        <p className="f06-chip">Feature 06 · Intelligence</p>
        <h1>Feature Engineering & Income Intelligence</h1>
        <p>
          Build derived worker metrics and analyze income, workload, platform
          performance, and feature correlations.
        </p>
        <button className="f06-btn" onClick={runFeature} disabled={loading}>
          {loading ? "Running Analysis..." : "Run Feature 06"}
        </button>
      </header>

      {error && <div className="f06-error">❌ {error}</div>}

      {payload && (
        <div className="f06-results">
          <div className="f06-success">✅ {payload.message}</div>

          <section className="f06-card">
            <h2>Core Metrics</h2>
            <div className="f06-metric-grid">
              <div className="f06-metric">
                <span>Avg Income</span>
                <strong>{metrics.avg_income}</strong>
              </div>
              <div className="f06-metric">
                <span>Avg Hours</span>
                <strong>{metrics.avg_hours}</strong>
              </div>
              <div className="f06-metric">
                <span>Avg Jobs Completed</span>
                <strong>{metrics.avg_jobs_completed}</strong>
              </div>
              <div className="f06-metric">
                <span>Avg Efficiency Score</span>
                <strong>{metrics.avg_efficiency_score}</strong>
              </div>
              <div className="f06-metric">
                <span>Income-Hours Correlation</span>
                <strong>{metrics.income_hours_correlation}</strong>
              </div>
            </div>
          </section>

          {charts.length > 0 && (
            <section className="f06-card">
              <h2>Analytical Visuals</h2>
              <div className="f06-chart-grid">
                {charts.map((chart, idx) => (
                  <article className="f06-chart" key={`${chart.path}-${idx}`}>
                    <img
                      src={`http://localhost:5000/${chart.path}`}
                      alt={chart.title}
                    />
                    <h3>{chart.title}</h3>
                    <p>💡 {chart.insight}</p>
                  </article>
                ))}
              </div>
            </section>
          )}

          {platformSummary.length > 0 && (
            <section className="f06-card">
              <h2>Platform Comparison</h2>
              <div className="f06-table-wrap">
                <table className="f06-table">
                  <thead>
                    <tr>
                      <th>Platform</th>
                      <th>Workers</th>
                      <th>Avg Income</th>
                      <th>Avg Efficiency</th>
                    </tr>
                  </thead>
                  <tbody>
                    {platformSummary.map((r, i) => (
                      <tr key={`${r.platform}-${i}`}>
                        <td>{r.platform}</td>
                        <td>{r.workers}</td>
                        <td>{r.avg_income}</td>
                        <td>{r.avg_efficiency}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </section>
          )}

          {rows.length > 0 && (
            <section className="f06-card">
              <div className="f06-card-head">
                <h2>Engineered Dataset Preview</h2>
                {payload.csv_path && (
                  <a
                    className="f06-download"
                    href={`http://localhost:5000/${payload.csv_path}`}
                    download
                  >
                    Download CSV
                  </a>
                )}
              </div>
              <div className="f06-table-wrap">
                <table className="f06-table">
                  <thead>
                    <tr>
                      <th>ID</th>
                      <th>Platform</th>
                      <th>Location</th>
                      <th>Earnings</th>
                      <th>Hours</th>
                      <th>Jobs</th>
                      <th>Efficiency</th>
                      <th>Workload Ratio</th>
                      <th>Income/Job</th>
                    </tr>
                  </thead>
                  <tbody>
                    {rows.map((r, i) => (
                      <tr key={`${r.worker_id}-${i}`}>
                        <td>{r.worker_id}</td>
                        <td>{r.platform}</td>
                        <td>{r.location}</td>
                        <td>{r.earnings_per_day}</td>
                        <td>{r.hours_worked}</td>
                        <td>{r.jobs_completed}</td>
                        <td>{r.efficiency_score}</td>
                        <td>{r.workload_ratio}</td>
                        <td>{r.income_per_job}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </section>
          )}

          {logs.length > 0 && (
            <section className="f06-card">
              <h2>Execution Logs</h2>
              <ul className="f06-logs">
                {logs.map((line, i) => (
                  <li key={`${line}-${i}`}>{line}</li>
                ))}
              </ul>
            </section>
          )}
        </div>
      )}
    </div>
  );
}

export default Feature06;