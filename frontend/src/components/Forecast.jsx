import { useState } from "react";
import { BarChart3, CalendarDays, Sparkles } from "lucide-react";
import { api } from "../api.js";
import { Button, EmptyState, ErrorState, LoadingState, Select, formatCurrency } from "./ui.jsx";

export default function Forecast({ title = "Demand forecast" }) {
  const [category, setCategory] = useState("vegetables");
  const [days, setDays] = useState(7);
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function load() {
    setLoading(true);
    setError("");
    try {
      setData(await api(`/forecasts/demand?category=${encodeURIComponent(category)}&days_ahead=${days}`));
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  const forecasts = data?.forecasts ?? [];
  const max = forecasts.length ? Math.max(...forecasts.map((point) => Number(point.predicted_quantity) || 0), 1) : 1;

  return (
    <section className="panel forecast-panel">
      <div className="panel-head">
        <div><div className="eyebrow"><Sparkles size={13} /> Intelligence</div><h2>{title}</h2><p>Read the signal before you plan your next harvest or purchase.</p></div>
        <div className="forecast-controls">
          <input aria-label="Forecast category" value={category} onChange={(e) => setCategory(e.target.value)} placeholder="Category" />
          <Select aria-label="Days ahead" value={days} onChange={(e) => setDays(Number(e.target.value))}>
            {[7, 14, 21, 30].map((value) => <option key={value} value={value}>{value} days</option>)}
          </Select>
          <Button icon={BarChart3} loading={loading} onClick={load}>Run forecast</Button>
        </div>
      </div>

      {loading && <LoadingState label="Crunching demand signals…" />}
      {!loading && error && <ErrorState message={error} onRetry={load} />}
      {!loading && !error && data && forecasts.length === 0 && (
        <EmptyState icon={CalendarDays} title="Forecasting is getting smarter" description="FarmLink needs more paid-order history before generating a reliable demand forecast. Forecasts appear automatically as more transactions are completed." />
      )}
      {!loading && !error && forecasts.length > 0 && (
        <div className="forecast-table-wrap">
          <div className="forecast-note">Confidence is an in-sample fit score, not held-out accuracy.</div>
          <div className="forecast-rows">
            {forecasts.map((point) => (
              <div className="forecast-row" key={point.forecast_date}>
                <div className="forecast-date">{new Date(point.forecast_date).toLocaleDateString(undefined, { month: "short", day: "numeric" })}</div>
                <div className="forecast-bar"><span style={{ width: `${Math.max(5, (Number(point.predicted_quantity) / max) * 100)}%` }} /></div>
                <div className="forecast-quantity"><strong>{Number(point.predicted_quantity).toFixed(1)}</strong><small>units</small></div>
                <div className="forecast-confidence"><span>Confidence</span><strong>{Number(point.confidence_score).toFixed(2)}</strong></div>
              </div>
            ))}
          </div>
        </div>
      )}
    </section>
  );
}
