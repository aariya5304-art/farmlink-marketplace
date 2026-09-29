import { useEffect, useState } from "react";
import { api } from "../api.js";
import Msg from "../components/Msg.jsx";
import Forecast from "../components/Forecast.jsx";
import OrderSummary from "../components/OrderSummary.jsx";

export default function Farmer() {
  const [tab, setTab] = useState("orders");
  const [orders, setOrders] = useState([]);
  const [earn, setEarn] = useState(null);
  const [products, setProducts] = useState([]);
  const [error, setError] = useState("");

  const load = () => Promise.all([api("/farmers/orders"), api("/farmers/earnings"), api("/farmers/products")])
    .then(([o, e, p]) => { setOrders(o); setEarn(e); setProducts(p); })
    .catch((e) => setError(e.message));
  useEffect(() => { load(); }, []);

  const setStatus = async (id, status) => {
    setError("");
    try { await api(`/farmers/order-items/${id}/status`, { method: "PUT", body: { status } }); await load(); }
    catch (e) { setError(e.message); }
  };

  return (
    <>
      <div className="tabs">{["orders", "earnings", "products", "forecast"].map((t) => <button key={t} className={tab === t ? "on" : ""} onClick={() => setTab(t)}>{t}</button>)}</div>
      <Msg error={error} />
      {tab === "orders" && (orders.length === 0 ? <p className="muted">No orders yet.</p> : orders.map((o) => (
        <div className="card" key={o.id}>
          <OrderSummary o={o} />
          <p className="muted">Delivery: {o.delivery_address}</p>
          {o.payment_status === "paid" && o.items.map((i) => (
            <span key={i.id}>
              {i.status === "confirmed" && <button onClick={() => setStatus(i.id, "shipped")}>Ship item #{i.id}</button>}
              {i.status === "shipped" && <button onClick={() => setStatus(i.id, "delivered")}>Mark #{i.id} delivered</button>}
            </span>
          ))}
        </div>
      )))}
      {tab === "earnings" && earn && (
        <div className="card"><h2>Earnings (paid orders only)</h2>
          <p>Total: <b>₹{earn.total_earned}</b></p>
          <p>Delivered: ₹{earn.delivered_value} · In progress: ₹{earn.in_progress_value}</p>
          <p className="muted">{earn.paid_order_items_count} paid item(s)</p></div>
      )}
      {tab === "products" && (
        <div className="card"><h2>My products</h2>
          <p className="muted">Read-only view. Product creation/editing lives in the Phase 1 API (POST /farmers/&#123;id&#125;/products).</p>
          <table><thead><tr><th>Name</th><th>Category</th><th>Price</th><th>Stock</th></tr></thead>
            <tbody>{products.map((p) => <tr key={p.id}><td>{p.name}</td><td>{p.category}</td><td>{p.price_per_unit}/{p.unit_type}</td><td>{p.current_quantity}</td></tr>)}</tbody></table>
        </div>
      )}
      {tab === "forecast" && <Forecast />}
    </>
  );
}
