import { useEffect, useState } from "react";
import { api } from "../api.js";
import Msg from "../components/Msg.jsx";
import Forecast from "../components/Forecast.jsx";
import OrderSummary from "../components/OrderSummary.jsx";

const blank = { product_name: "Tomatoes", category: "vegetables", quantity_needed: 10, unit_type: "kg",
  buyer_latitude: "13.07", buyer_longitude: "80.25", delivery_address: "" };

export default function Buyer() {
  const [tab, setTab] = useState("orders");
  const [orders, setOrders] = useState([]);
  const [form, setForm] = useState(blank);
  const [error, setError] = useState("");
  const [info, setInfo] = useState("");
  const [review, setReview] = useState({});

  const load = () => api("/buyers/orders").then(setOrders).catch((e) => setError(e.message));
  useEffect(() => { load(); }, []);
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  async function run(fn, okMsg) {
    setError(""); setInfo("");
    try { await fn(); if (okMsg) setInfo(okMsg); await load(); } catch (e) { setError(e.message); }
  }

  const create = (e) => { e.preventDefault(); run(() => api("/buyers/orders", { method: "POST", body: {
    ...form, quantity_needed: Number(form.quantity_needed),
    buyer_latitude: Number(form.buyer_latitude), buyer_longitude: Number(form.buyer_longitude) } }), "Order created — confirm it to reserve stock and pay."); };

  // Confirm reserves inventory and returns a payment_reference (order.payment_reference).
  // In mock mode, verify-payment is called with that reference to complete payment.
  const confirm = (o) => run(async () => {
    const r = await api(`/buyers/orders/${o.id}/confirm`, { method: "POST" });
    if (r.message) setInfo(r.message);
  });
  const pay = (o) => run(() => api(`/buyers/orders/${o.id}/verify-payment`, { method: "POST", body: { payment_reference: o.payment_reference } }), "Payment verified.");
  const cancel = (o) => run(() => api(`/buyers/orders/${o.id}/cancel`, { method: "POST" }), "Order cancelled.");
  const submitReview = (o) => run(() => api(`/buyers/orders/${o.id}/review`, { method: "POST", body: { rating: Number(review[o.id]?.rating || 5), comment: review[o.id]?.comment || null } }), "Thanks for the review.");

  return (
    <>
      <div className="tabs">{["orders", "new", "forecast"].map((t) => <button key={t} className={tab === t ? "on" : ""} onClick={() => setTab(t)}>{t === "new" ? "New order" : t}</button>)}</div>
      <Msg error={error} info={info} />
      {tab === "new" && (
        <form className="card" onSubmit={create}>
          <h2>New order</h2>
          <div className="grid">
            <div><label>Product</label><input value={form.product_name} onChange={set("product_name")} /></div>
            <div><label>Category</label><input value={form.category} onChange={set("category")} /></div>
            <div><label>Quantity</label><input type="number" min="1" value={form.quantity_needed} onChange={set("quantity_needed")} /></div>
            <div><label>Unit</label><input value={form.unit_type} onChange={set("unit_type")} /></div>
            <div><label>Your latitude</label><input value={form.buyer_latitude} onChange={set("buyer_latitude")} /></div>
            <div><label>Your longitude</label><input value={form.buyer_longitude} onChange={set("buyer_longitude")} /></div>
          </div>
          <label>Delivery address</label><input required value={form.delivery_address} onChange={set("delivery_address")} />
          <button type="submit">Create order</button>
        </form>
      )}
      {tab === "orders" && (orders.length === 0 ? <p className="muted">No orders yet.</p> : orders.map((o) => (
        <div className="card" key={o.id}>
          <OrderSummary o={o} />
          {o.status === "matched" && o.payment_status === "unpaid" && !o.payment_reference && <button onClick={() => confirm(o)}>Confirm & reserve</button>}
          {o.payment_reference && o.payment_status !== "paid" && o.status !== "cancelled" && <button onClick={() => pay(o)}>Complete payment</button>}
          {["matched", "pending"].includes(o.status) && <button className="danger" onClick={() => cancel(o)}>Cancel</button>}
          {o.status === "delivered" && o.rating == null && (
            <div>
              <label>Rating (1–5)</label>
              <input type="number" min="1" max="5" value={review[o.id]?.rating || 5} onChange={(e) => setReview({ ...review, [o.id]: { ...review[o.id], rating: e.target.value } })} />
              <label>Comment</label>
              <input value={review[o.id]?.comment || ""} onChange={(e) => setReview({ ...review, [o.id]: { ...review[o.id], comment: e.target.value } })} />
              <button onClick={() => submitReview(o)}>Submit review</button>
            </div>
          )}
        </div>
      )))}
      {tab === "forecast" && <Forecast />}
    </>
  );
}
