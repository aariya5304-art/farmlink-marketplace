import { useState } from "react";
import { api } from "../api.js";
import Msg from "./Msg.jsx";

// Renders /forecasts/demand. Shows the backend's "insufficient data" message
// as-is when available === false, rather than inventing numbers.
export default function Forecast() {
  const [category, setCategory] = useState("vegetables");
  const [days, setDays] = useState(7);
  const [data, setData] = useState(null);
  const [error, setError] = useState("");

  async function load() {
    setError(""); setData(null);
    try { setData(await api(`/forecasts/demand?category=${encodeURIComponent(category)}&days_ahead=${days}`)); }
    catch (e) { setError(e.message); }
  }
  const max = data?.points?.length ? Math.max(...data.points.map((p) => p.predicted_quantity), 1) : 1;

  return (
    <div className="card">
      <h2>Demand forecast</h2>
      <div className="grid">
        <div><label>Category</label><input value={category} onChange={(e) => setCategory(e.target.value)} /></div>
        <div><label>Days ahead (1–30)</label><input type="number" min="1" max="30" value={days} onChange={(e) => setDays(e.target.value)} /></div>
      </div>
      <button onClick={load}>Get forecast</button>
      <Msg error={error} />
      {data && !data.available && <p className="muted">{data.message}</p>}
      {data?.available && (
        <>
          <p className="muted">Confidence is an in-sample fit score, not held-out accuracy.</p>
          <table><thead><tr><th>Date</th><th>Predicted qty</th><th></th><th>Confidence</th></tr></thead>
            <tbody>{data.points.map((p) => (
              <tr key={p.date}><td>{p.date}</td><td>{p.predicted_quantity}</td>
                <td style={{ width: "40%" }}><div style={{ background: "#2f7d32", height: 10, width: `${(p.predicted_quantity / max) * 100}%` }} /></td>
                <td>{p.confidence}</td></tr>))}
            </tbody></table>
        </>
      )}
    </div>
  );
}
