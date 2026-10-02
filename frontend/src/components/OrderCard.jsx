import { useState } from "react";
import { ChevronDown, CreditCard, MapPinned, Package, Send, Star } from "lucide-react";
import OrderTimeline from "./OrderTimeline.jsx";
import { Button, formatCurrency, PaymentBadge, Rating, RouteMeta, StatusBadge } from "./ui.jsx";

export default function OrderCard({ order, actions, farmer = false, onRefresh }) {
  const [expanded, setExpanded] = useState(false);
  const item = order.items?.[0];
  const canShip = farmer && item?.status === "confirmed";
  const canDeliver = farmer && item?.status === "shipped";
  const canReview = !farmer && order.status === "delivered" && order.rating == null;
  const [rating, setRating] = useState(5);
  const [comment, setComment] = useState("");

  return (
    <article className="order-card">
      <div className="order-head">
        <div className="order-mainline">
          <div className="order-icon"><Package size={18} /></div>
          <div>
            <div className="order-title-line"><h3>Order #{order.id}</h3><StatusBadge status={order.status} /></div>
            <p>{item?.quantity ?? "—"} {item?.unit_type || "units"} · {item?.price_per_unit != null ? `${formatCurrency(item.price_per_unit)}/unit` : "—"}</p>
          </div>
        </div>
        <div className="order-value"><span>Total</span><strong>{formatCurrency(order.total_price)}</strong></div>
      </div>

      <OrderTimeline status={order.status} />

      <div className="order-meta-row">
        <span><MapPinned size={14} /> {order.delivery_address}</span>
        <span><CreditCard size={14} /> {order.payment_status}</span>
        {order.payment_is_mock != null && <PaymentBadge mock={order.payment_is_mock} />}
      </div>

      <RouteMeta distance={order.route_distance_km} minutes={order.route_duration_minutes} mock={order.route_is_mock} />

      <div className="order-footer">
        <button className="expand-button" onClick={() => setExpanded((v) => !v)}>
          {expanded ? "Hide details" : "View details"}<ChevronDown size={15} className={expanded ? "rotate" : ""} />
        </button>
        <div className="order-actions">
          {canShip && <Button variant="secondary" icon={Send} onClick={() => actions?.ship?.(item.id)}>Ship item</Button>}
          {canDeliver && <Button icon={Package} onClick={() => actions?.deliver?.(item.id)}>Mark delivered</Button>}
          {order.status === "matched" && order.payment_status === "unpaid" && !order.payment_reference && !farmer && <Button onClick={() => actions?.confirm?.(order)}>Confirm & reserve</Button>}
          {order.payment_reference && order.payment_status !== "paid" && !farmer && <Button icon={CreditCard} onClick={() => actions?.pay?.(order)}>Complete payment</Button>}
          {!farmer && ["matched", "pending"].includes(order.status) && <Button variant="danger" onClick={() => actions?.cancel?.(order)}>Cancel order</Button>}
        </div>
      </div>

      {expanded && (
        <div className="order-details">
          <div className="detail-grid">
            <div><span>Products</span><strong>{formatCurrency(order.product_subtotal)}</strong></div>
            <div><span>Delivery</span><strong>{formatCurrency(order.delivery_cost)}</strong></div>
            <div><span>Requested</span><strong>{new Date(order.requested_at).toLocaleString()}</strong></div>
            <div><span>Item status</span><strong>{item?.status || "—"}</strong></div>
          </div>
          {item && (
            <div className="table-wrap compact-table">
              <table>
                <thead><tr><th>Farmer</th><th>Product</th><th>Qty</th><th>Subtotal</th><th>Status</th></tr></thead>
                <tbody><tr><td>#{item.farmer_id}</td><td>#{item.product_id}</td><td>{item.quantity}</td><td>{formatCurrency(item.subtotal)}</td><td><StatusBadge status={item.status} /></td></tr></tbody>
              </table>
            </div>
          )}
          {order.rating != null && (
            <div className="review-display"><div><Rating value={order.rating} /></div><span>{order.review_comment || "No comment"}</span></div>
          )}
          {canReview && (
            <div className="review-editor">
              <div className="review-heading"><div><Star size={16} /> Rate your order</div><span>{rating}/5</span></div>
              <div className="star-picker">{[1, 2, 3, 4, 5].map((value) => <button key={value} className={value <= rating ? "selected" : ""} onClick={() => setRating(value)} aria-label={`Rate ${value}`}><Star size={22} fill="currentColor" /></button>)}</div>
              <textarea value={comment} onChange={(e) => setComment(e.target.value)} placeholder="How was the delivery and product quality?" rows={3} />
              <Button onClick={() => actions?.review?.(order, rating, comment)}>Submit review</Button>
            </div>
          )}
        </div>
      )}
      {onRefresh && <span className="sr-only">{String(onRefresh)}</span>}
    </article>
  );
}
