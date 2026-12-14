import { useState } from "react";
import {
  ChevronDown,
  CreditCard,
  MapPinned,
  Package,
  Send,
  Star,
  CheckCircle,
} from "lucide-react";

import OrderTimeline from "./OrderTimeline.jsx";
import {
  Button,
  formatCurrency,
  PaymentBadge,
  Rating,
  RouteMeta,
  StatusBadge,
} from "./ui.jsx";

export default function OrderCard({
  order,
  actions,
  farmer = false,
  farmerUpiId = "",
  onRefresh,
}) {
  const [expanded, setExpanded] = useState(false);
  const [rating, setRating] = useState(5);
  const [comment, setComment] = useState("");

  const item = order.items?.[0];

  /*
   * Farmer workflow
   *
   * pending/confirmed -> Ship item
   * shipped           -> Mark delivered
   *
   * Payment workflow
   *
   * buyer submits UTR -> farmer sees acknowledgement panel
   * farmer acknowledges -> backend marks payment paid
   */

  const canShip =
    farmer &&
    item?.status === "confirmed" &&
    order.status !== "cancelled";

  const canDeliver =
    farmer &&
    item?.status === "shipped" &&
    order.status !== "cancelled";

  const buyerSubmittedPayment =
    Boolean(order.payment_reference);

  const paymentAlreadyPaid =
    order.payment_status === "paid";

  const canAcknowledgePayment =
    farmer &&
    buyerSubmittedPayment &&
    !paymentAlreadyPaid &&
    Boolean(farmerUpiId);

  const canReview =
    !farmer &&
    order.status === "delivered" &&
    order.rating == null;

  async function handleAcknowledgePayment() {
    if (!actions?.acknowledgePayment) {
      return;
    }

    await actions.acknowledgePayment(order);
  }

  return (
    <article className="order-card">
      <div className="order-head">
        <div className="order-mainline">
          <div className="order-icon">
            <Package size={18} />
          </div>

          <div>
            <div className="order-title-line">
              <h3>Order #{order.id}</h3>
              <StatusBadge status={order.status} />
            </div>

            <p>
              {item?.quantity ?? "—"}{" "}
              {item?.unit_type || "units"} ·{" "}
              {item?.price_per_unit != null
                ? `${formatCurrency(item.price_per_unit)}/unit`
                : "—"}
            </p>
          </div>
        </div>

        <div className="order-value">
          <span>Total</span>
          <strong>{formatCurrency(order.total_price)}</strong>
        </div>
      </div>

      <OrderTimeline status={order.status} />

      <div className="order-meta-row">
        <span>
          <MapPinned size={14} />
          {order.delivery_address}
        </span>

        <span>
          <CreditCard size={14} />
          {order.payment_status}
        </span>

        {order.payment_is_mock != null && (
          <PaymentBadge mock={order.payment_is_mock} />
        )}
      </div>

      <RouteMeta
        distance={order.route_distance_km}
        minutes={order.route_duration_minutes}
        mock={order.route_is_mock}
      />

      {farmer && buyerSubmittedPayment && !paymentAlreadyPaid && (
        <div
          style={{
            marginTop: "16px",
            padding: "16px",
            borderRadius: "14px",
            border: "1px solid #ead9b7",
            background: "#fffaf0",
          }}
        >
          <div
            style={{
              display: "flex",
              alignItems: "flex-start",
              gap: "12px",
            }}
          >
            <div
              style={{
                width: "38px",
                height: "38px",
                minWidth: "38px",
                borderRadius: "10px",
                display: "grid",
                placeItems: "center",
                background: "#f8e8bd",
                color: "#795b16",
              }}
            >
              <CheckCircle size={19} />
            </div>

            <div style={{ flex: 1 }}>
              <strong
                style={{
                  display: "block",
                  marginBottom: "8px",
                }}
              >
                Buyer payment acknowledgement
              </strong>

              <div
                style={{
                  display: "grid",
                  gap: "6px",
                  fontSize: "14px",
                  color: "#5f594c",
                }}
              >
                <div>
                  <strong>Your UPI ID:</strong>{" "}
                  {farmerUpiId || "Not configured"}
                </div>

                <div>
                  <strong>Buyer UTR / Reference:</strong>{" "}
                  {order.payment_reference}
                </div>

                <div>
                  <strong>Order amount:</strong>{" "}
                  {formatCurrency(order.total_price)}
                </div>
              </div>

              <p
                style={{
                  margin: "12px 0",
                  fontSize: "13px",
                  color: "#795b16",
                }}
              >
                Check your bank or UPI transaction history before
                acknowledging this payment.
              </p>

              {canAcknowledgePayment && (
                <Button
                  icon={CheckCircle}
                  onClick={handleAcknowledgePayment}
                >
                  Acknowledge payment
                </Button>
              )}
            </div>
          </div>
        </div>
      )}

      {farmer && !farmerUpiId && (
        <div
          style={{
            marginTop: "14px",
            padding: "12px 14px",
            borderRadius: "10px",
            background: "#fff4f4",
            border: "1px solid #f0caca",
            color: "#a33f3f",
            fontSize: "13px",
          }}
        >
          Configure your farmer UPI ID in your profile before
          acknowledging payments.
        </div>
      )}

      <div className="order-footer">
        <button
          type="button"
          className="expand-button"
          onClick={() => setExpanded((value) => !value)}
        >
          {expanded ? "Hide details" : "View details"}

          <ChevronDown
            size={15}
            className={expanded ? "rotate" : ""}
          />
        </button>

        <div className="order-actions">
          {canShip && (
            <Button
              variant="secondary"
              icon={Send}
              onClick={() => actions?.ship?.(item.id)}
            >
              Ship item
            </Button>
          )}

          {canDeliver && (
            <Button
              icon={Package}
              onClick={() => actions?.deliver?.(item.id)}
            >
              Mark delivered
            </Button>
          )}

          {!farmer &&
            order.status === "matched" &&
            order.payment_status === "unpaid" &&
            !order.payment_reference && (
              <Button
                onClick={() => actions?.confirm?.(order)}
              >
                Confirm & reserve
              </Button>
            )}

          {!farmer &&
            order.payment_reference &&
            order.payment_status !== "paid" && (
              <Button
                icon={CreditCard}
                onClick={() => actions?.pay?.(order)}
              >
                Complete payment
              </Button>
            )}

          {!farmer &&
            ["matched", "pending"].includes(order.status) && (
              <Button
                variant="danger"
                onClick={() => actions?.cancel?.(order)}
              >
                Cancel order
              </Button>
            )}
        </div>
      </div>

      {expanded && (
        <div className="order-details">
          <div className="detail-grid">
            <div>
              <span>Products</span>
              <strong>
                {formatCurrency(order.product_subtotal)}
              </strong>
            </div>

            <div>
              <span>Delivery</span>
              <strong>
                {formatCurrency(order.delivery_cost)}
              </strong>
            </div>

            <div>
              <span>Requested</span>
              <strong>
                {order.requested_at
                  ? new Date(
                      order.requested_at
                    ).toLocaleString()
                  : "—"}
              </strong>
            </div>

            <div>
              <span>Item status</span>
              <strong>{item?.status || "—"}</strong>
            </div>
          </div>

          {item && (
            <div className="table-wrap compact-table">
              <table>
                <thead>
                  <tr>
                    <th>Farmer</th>
                    <th>Product</th>
                    <th>Qty</th>
                    <th>Subtotal</th>
                    <th>Status</th>
                  </tr>
                </thead>

                <tbody>
                  <tr>
                    <td>#{item.farmer_id}</td>
                    <td>#{item.product_id}</td>
                    <td>{item.quantity}</td>
                    <td>
                      {formatCurrency(item.subtotal)}
                    </td>
                    <td>
                      <StatusBadge status={item.status} />
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
          )}

          {order.payment_reference && (
            <div
              style={{
                marginTop: "16px",
                padding: "14px",
                borderRadius: "12px",
                background: "#f7faf7",
                border: "1px solid #dbe8dc",
              }}
            >
              <strong>Payment reference:</strong>{" "}
              {order.payment_reference}

              <br />

              <strong>Payment status:</strong>{" "}
              {order.payment_status}
            </div>
          )}

          {order.rating != null && (
            <div className="review-display">
              <div>
                <Rating value={order.rating} />
              </div>

              <span>
                {order.review_comment || "No comment"}
              </span>
            </div>
          )}

          {canReview && (
            <div className="review-editor">
              <div className="review-heading">
                <div>
                  <Star size={16} />
                  Rate your order
                </div>

                <span>{rating}/5</span>
              </div>

              <div className="star-picker">
                {[1, 2, 3, 4, 5].map((value) => (
                  <button
                    type="button"
                    key={value}
                    className={
                      value <= rating ? "selected" : ""
                    }
                    onClick={() => setRating(value)}
                    aria-label={`Rate ${value}`}
                  >
                    <Star
                      size={22}
                      fill="currentColor"
                    />
                  </button>
                ))}
              </div>

              <textarea
                value={comment}
                onChange={(event) =>
                  setComment(event.target.value)
                }
                placeholder="How was the delivery and product quality?"
                rows={3}
              />

              <Button
                onClick={() =>
                  actions?.review?.(
                    order,
                    rating,
                    comment
                  )
                }
              >
                Submit review
              </Button>
            </div>
          )}
        </div>
      )}

      {onRefresh && (
        <span className="sr-only">
          {String(onRefresh)}
        </span>
      )}
    </article>
  );
}