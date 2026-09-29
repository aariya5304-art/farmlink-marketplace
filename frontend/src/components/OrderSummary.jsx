export default function OrderSummary({ o }) {
  return (
    <>
      <p><b>Order #{o.id}</b> <span className="badge">{o.status}</span> <span className="badge">payment: {o.payment_status}</span></p>
      <p className="muted">
        Products ₹{o.product_subtotal} + delivery ₹{o.delivery_cost} = <b>₹{o.total_price}</b>
        {o.route_distance_km != null && <> · {o.route_distance_km} km / {o.route_duration_minutes} min{o.route_is_mock && " (estimated, mock routing)"}</>}
        {o.payment_is_mock && " · mock payment"}
      </p>
      <table><thead><tr><th>Item</th><th>Farmer</th><th>Qty</th><th>Price</th><th>Subtotal</th><th>Status</th></tr></thead>
        <tbody>{o.items.map((i) => (
          <tr key={i.id}><td>#{i.id}</td><td>{i.farmer_id}</td><td>{i.quantity}</td><td>{i.price_per_unit}</td><td>{i.subtotal}</td><td>{i.status}</td></tr>))}
        </tbody></table>
      {o.rating != null && <p>Rating: {"★".repeat(o.rating)} {o.review_comment}</p>}
    </>
  );
}
