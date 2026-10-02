import { MapPin, ShoppingCart } from "lucide-react";
import { Button, LocationPill, Rating, formatCurrency } from "./ui.jsx";

export default function ProductCard({ product, onRequest }) {
  return (
    <article className="product-card">
      <div className="product-visual">
        <div className="produce-orb" aria-hidden="true"><span /></div>
        <span className="category-chip">{product.category}</span>
      </div>
      <div className="product-body">
        <div className="product-title-row">
          <div><h3>{product.product_name || product.name}</h3><p>{product.farm_name || `Farmer #${product.farmer_id}`}</p></div>
          <div className="product-price"><strong>{formatCurrency(product.price_per_unit)}</strong><span>/{product.unit_type || "unit"}</span></div>
        </div>
        <div className="product-meta">
          {product.available_quantity != null && <span>{product.available_quantity} {product.unit_type || "units"} available</span>}
          {product.quality_rating != null && <Rating value={product.quality_rating} />}
        </div>
        {product.distance_km != null && <LocationPill value={`${product.distance_km} km away`} />}
        {product.allocated_quantity != null && <div className="allocation-line"><span>Suggested allocation</span><strong>{product.allocated_quantity} {product.unit_type}</strong></div>}
        <div className="product-action-row">
          <Button icon={ShoppingCart} onClick={() => onRequest?.(product)}>Request supply</Button>
          {product.match_score != null && <span className="match-score">Match {(Number(product.match_score) * 100).toFixed(0)}%</span>}
        </div>
      </div>
    </article>
  );
}
