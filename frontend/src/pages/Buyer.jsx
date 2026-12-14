import { useEffect, useMemo, useState } from "react";
import {
  ClipboardList,
  DollarSign,
  Gauge,
  PackageSearch,
  Search,
  Sparkles,
  Store,
  UserRound,
} from "lucide-react";

import { api } from "../api.js";
import OrderCard from "../components/OrderCard.jsx";
import Forecast from "../components/Forecast.jsx";
import ProductCard from "../components/ProductCard.jsx";
import AccountSettings from "../components/AccountSettings.jsx";

import {
  Button,
  EmptyState,
  ErrorState,
  PageHeader,
  Select,
  StatCard,
  SectionTitle,
  formatCurrency,
} from "../components/ui.jsx";

const defaultDemand = {
  product_name: "Tomatoes",
  category: "vegetables",
  quantity_needed: 10,
  unit_type: "kg",
  buyer_latitude: 13.09,
  buyer_longitude: 80.28,
  delivery_address: "Chennai, Tamil Nadu",
};

export default function Buyer({ initialTab = "overview" }) {
  const [profile, setProfile] = useState(null);
  const [orders, setOrders] = useState([]);
  const [tab, setTab] = useState(initialTab);

  useEffect(() => {
    setTab(initialTab);
  }, [initialTab]);

  const [demand, setDemand] = useState(defaultDemand);
  const [matches, setMatches] = useState(null);
  const [loading, setLoading] = useState(true);
  const [working, setWorking] = useState(false);
  const [error, setError] = useState("");
  const [search, setSearch] = useState("");

  async function load() {
    setLoading(true);
    setError("");

    try {
      const [p, o] = await Promise.all([
        api("/buyers/profile"),
        api("/buyers/orders"),
      ]);

      setProfile(p);
      setOrders(Array.isArray(o) ? o : [o]);

      if (p?.latitude != null) {
        setDemand((current) => ({
          ...current,
          buyer_latitude: p.latitude,
          buyer_longitude: p.longitude,
        }));
      }
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    load();
  }, []);

  const activeOrders = orders.filter((o) =>
    ["matched", "confirmed", "pending"].includes(o.status)
  ).length;

  const delivered = orders.filter(
    (o) => o.status === "delivered"
  ).length;

  const spend = orders
    .filter((o) => o.payment_status === "paid")
    .reduce(
      (sum, o) => sum + Number(o.total_price || 0),
      0
    );

  const suppliers = new Set(
    orders.flatMap((o) =>
      (o.items || []).map((i) => i.farmer_id)
    )
  ).size;

  const nav = [
    {
      id: "overview",
      label: "Overview",
      icon: Gauge,
    },
    {
      id: "marketplace",
      label: "Marketplace",
      icon: Store,
    },
    {
      id: "orders",
      label: "My Orders",
      icon: ClipboardList,
    },
    {
      id: "demand",
      label: "Demand",
      icon: Sparkles,
    },
    {
      id: "forecast",
      label: "Forecast",
      icon: TrendingMini,
    },
    {
      id: "profile",
      label: "Profile",
      icon: UserRound,
    },
  ];

  async function findSupply(e) {
    e?.preventDefault();

    setWorking(true);
    setError("");

    try {
      const result = await api("/buyers/demand", {
        method: "POST",
        body: {
          ...demand,
          quantity_needed: Number(
            demand.quantity_needed
          ),
          buyer_latitude: Number(
            demand.buyer_latitude
          ),
          buyer_longitude: Number(
            demand.buyer_longitude
          ),
        },
      });

      setMatches(result);
      setTab("marketplace");
    } catch (e2) {
      setError(e2.message);
    } finally {
      setWorking(false);
    }
  }

  /*
   * CONFIRM ORDER
   *
   * This does NOT ask the buyer for a UPI ID.
   *
   * The farmer's UPI ID comes from the farmer profile/backend.
   * FarmLink shows that UPI ID to the buyer.
   *
   * Buyer then pays the farmer directly using their UPI app.
   * After payment succeeds, buyer enters the UTR/reference.
   */
  async function confirm(order) {
    setWorking(true);
    setError("");

    try {
      const result = await api(
        `/buyers/orders/${order.id}/confirm`,
        {
          method: "POST",
        }
      );

      await load();

      const farmerUpiIds = Array.isArray(
        result.farmer_upi_ids
      )
        ? result.farmer_upi_ids
        : [];

      let upiText =
        "No farmer UPI ID was returned.";

      if (farmerUpiIds.length > 0) {
        upiText = farmerUpiIds
          .map((farmer) => {
            if (typeof farmer === "string") {
              return farmer;
            }

            return `${farmer.farm_name || "Farmer"}: ${
              farmer.upi_id ||
              "UPI ID unavailable"
            }`;
          })
          .join("\n");
      }

      window.alert(
        `Order #${order.id} is ready for direct UPI payment.\n\n` +
          `Amount to pay: ${formatCurrency(
            result.order.total_price
          )}\n\n` +
          `Pay the farmer directly using UPI:\n\n` +
          `${upiText}\n\n` +
          `After the payment succeeds, return to FarmLink and enter the UTR / transaction reference number.`
      );

      const utr = window.prompt(
        "Enter the UPI UTR / transaction reference from your completed bank or UPI transaction:"
      );

      if (!utr?.trim()) {
        setError(
          "Payment is pending. Complete the UPI payment and submit the UTR / transaction reference."
        );
        return;
      }

      await api(
        `/buyers/orders/${order.id}/submit-payment`,
        {
          method: "POST",
          body: {
            utr: utr.trim(),
          },
        }
      );

      await load();
    } catch (e) {
      setError(e.message);
    } finally {
      setWorking(false);
    }
  }

  /*
   * COMPLETE PAYMENT
   *
   * Used when the order has already been confirmed
   * but the buyer did not submit the UTR yet.
   */
  async function pay(order) {
    setWorking(true);
    setError("");

    try {
      const farmerIds = order.items
        ? [
            ...new Set(
              order.items
                .map((item) => item.farmer_id)
                .filter(Boolean)
            ),
          ]
        : [];

      let message =
        `Order #${order.id}\n\n` +
        `Amount: ${formatCurrency(
          order.total_price
        )}\n\n`;

      if (farmerIds.length > 0) {
        message +=
          "Pay the farmer directly using the UPI ID shown in your order/payment information.\n\n";
      }

      message +=
        "After completing the payment, enter the UTR / transaction reference.";

      window.alert(message);

      const utr = window.prompt(
        "Enter the UPI UTR / transaction reference from your completed bank or UPI transaction:"
      );

      if (!utr?.trim()) {
        setError(
          "Payment was not submitted. Complete the UPI payment and enter the UTR / transaction reference."
        );
        return;
      }

      await api(
        `/buyers/orders/${order.id}/submit-payment`,
        {
          method: "POST",
          body: {
            utr: utr.trim(),
          },
        }
      );

      await load();
    } catch (e) {
      setError(e.message);
    } finally {
      setWorking(false);
    }
  }

  async function cancel(order) {
    setWorking(true);
    setError("");

    try {
      await api(`/buyers/orders/${order.id}/cancel`, {
        method: "POST",
      });

      await load();
    } catch (e) {
      setError(e.message);
    } finally {
      setWorking(false);
    }
  }

  async function review(order, rating, comment) {
    setWorking(true);
    setError("");

    try {
      await api(
        `/buyers/orders/${order.id}/review`,
        {
          method: "POST",
          body: {
            rating: Number(rating),
            comment: comment || null,
          },
        }
      );

      await load();
    } catch (e) {
      setError(e.message);
    } finally {
      setWorking(false);
    }
  }

  async function createOrder() {
    setWorking(true);
    setError("");

    try {
      await api("/buyers/orders", {
        method: "POST",
        body: {
          ...demand,
          quantity_needed: Number(
            demand.quantity_needed
          ),
          buyer_latitude: Number(
            demand.buyer_latitude
          ),
          buyer_longitude: Number(
            demand.buyer_longitude
          ),
        },
      });

      await load();
      setTab("orders");
    } catch (e) {
      setError(e.message);
    } finally {
      setWorking(false);
    }
  }

  const filteredMatches = useMemo(() => {
    return (matches?.allocations || []).filter(
      (item) =>
        `${item.product_name} ${item.farm_name} ${item.category}`
          .toLowerCase()
          .includes(search.toLowerCase())
    );
  }, [matches, search]);

  if (loading) {
    return (
      <div className="page">
        <div className="hero-skeleton" />
      </div>
    );
  }

  if (error && !profile) {
    return (
      <div className="page">
        <ErrorState
          message={error}
          onRetry={load}
        />
      </div>
    );
  }

  return (
    <div className="page">
      <PageHeader
        eyebrow="Buyer workspace"
        title={`Good day, ${
          profile?.business_name || "Buyer"
        }.`}
        description="Source closer, buy smarter, and keep every supply decision in one place."
      />

      <div className="workspace-nav">
        {nav.map(
          ({ id, label, icon: Icon }) => (
            <button
              key={id}
              className={
                tab === id
                  ? "workspace-tab active"
                  : "workspace-tab"
              }
              onClick={() => setTab(id)}
            >
              <Icon size={16} />
              {label}
            </button>
          )
        )}
      </div>

      {error && (
        <div className="inline-error top-error">
          {error}
        </div>
      )}

      {tab === "overview" && (
        <>
          <div className="stats-grid four">
            <StatCard
              icon={ClipboardList}
              label="Active orders"
              value={activeOrders}
              detail="Currently moving"
            />

            <StatCard
              icon={PackageSearch}
              label="Delivered"
              value={delivered}
              detail="Completed purchases"
              tone="gold"
            />

            <StatCard
              icon={DollarSign}
              label="Total spend"
              value={formatCurrency(spend)}
              detail="Paid orders"
              tone="navy"
            />

            <StatCard
              icon={UserRound}
              label="Suppliers"
              value={suppliers}
              detail="Unique farms"
              tone="soft"
            />
          </div>

          <div className="split-grid">
            <section className="panel hero-panel">
              <div className="eyebrow">
                Fast lane
              </div>

              <h2>Need produce today?</h2>

              <p>
                Tell FarmLink what you need. The
                matching engine ranks all available
                farmer supply from shortest distance
                to longest distance.
              </p>

              <form
                onSubmit={findSupply}
                className="quick-demand"
              >
                <div className="quick-row">
                  <input
                    value={demand.product_name}
                    onChange={(e) =>
                      setDemand({
                        ...demand,
                        product_name:
                          e.target.value,
                      })
                    }
                    placeholder="Product e.g. Tomatoes"
                  />

                  <input
                    type="number"
                    min="1"
                    value={demand.quantity_needed}
                    onChange={(e) =>
                      setDemand({
                        ...demand,
                        quantity_needed:
                          e.target.value,
                      })
                    }
                  />

                  <Select
                    value={demand.unit_type}
                    onChange={(e) =>
                      setDemand({
                        ...demand,
                        unit_type:
                          e.target.value,
                      })
                    }
                  >
                    <option>kg</option>
                    <option>unit</option>
                    <option>box</option>
                  </Select>

                  <Button loading={working}>
                    Find supply
                  </Button>
                </div>

                <input
                  required
                  value={demand.delivery_address}
                  onChange={(e) =>
                    setDemand({
                      ...demand,
                      delivery_address:
                        e.target.value,
                    })
                  }
                  placeholder="Delivery address"
                />
              </form>
            </section>

            <section className="panel insight-panel">
              <div className="insight-icon">
                <Sparkles size={19} />
              </div>

              <div>
                <div className="eyebrow">
                  Smart insight
                </div>

                <h3>
                  Distance-first matching
                </h3>

                <p>
                  FarmLink checks all matching
                  farmer inventory and allocates
                  supply from the nearest farmer to
                  the farthest farmer.
                </p>
              </div>
            </section>
          </div>

          <section>
            <SectionTitle
              title="Recent orders"
              action={
                <button
                  className="text-button"
                  onClick={() =>
                    setTab("orders")
                  }
                >
                  View all
                </button>
              }
            />

            {orders
              .slice(0, 2)
              .map((o) => (
                <OrderCard
                  key={o.id}
                  order={o}
                  actions={{
                    confirm,
                    pay,
                    cancel,
                    review,
                  }}
                />
              ))}

            {orders.length === 0 && (
              <EmptyState
                icon={ClipboardList}
                title="No orders yet"
                description="Your first supply request will appear here."
                action={
                  <Button
                    onClick={() =>
                      setTab("demand")
                    }
                  >
                    Create demand
                  </Button>
                }
              />
            )}
          </section>
        </>
      )}

      {tab === "marketplace" && (
        <>
          <PageHeader
            eyebrow="Marketplace"
            title="Nearby supply"
            description="Live matches from the FarmLink network. Farmer inventory is ranked by distance and availability."
            action={
              <button
                className="icon-btn bordered"
                onClick={() => setMatches(null)}
              >
                ×
              </button>
            }
          />

          {!matches ? (
            <div className="panel marketplace-empty">
              <PackageSearch size={34} />

              <h3>
                Start with a demand request
              </h3>

              <p>
                FarmLink will rank real farmer
                inventory against your quantity,
                location and category.
              </p>

              <Button
                onClick={() =>
                  setTab("demand")
                }
              >
                Find supply
              </Button>
            </div>
          ) : (
            <>
              <div className="market-toolbar">
                <div className="market-result">
                  <strong>
                    {matches.allocations?.length ||
                      0}
                  </strong>{" "}
                  matched supplier
                  {matches.allocations?.length ===
                  1
                    ? ""
                    : "s"}

                  <span>
                    {matches.fulfillable
                      ? " · fully fulfillable"
                      : " · partial or unavailable"}
                  </span>
                </div>

                <div className="search-input">
                  <Search size={16} />

                  <input
                    value={search}
                    onChange={(e) =>
                      setSearch(e.target.value)
                    }
                    placeholder="Search farm or produce"
                  />
                </div>
              </div>

              <div className="product-grid">
                {filteredMatches.map(
                  (item) => (
                    <ProductCard
                      key={`${item.farmer_id}-${item.product_id}`}
                      product={item}
                      onRequest={() => {
                        setDemand({
                          ...demand,
                          product_name:
                            item.product_name,
                          category:
                            item.category ||
                            demand.category,
                        });

                        setTab("demand");
                      }}
                    />
                  )
                )}
              </div>

              {filteredMatches.length === 0 && (
                <EmptyState
                  title="No matching supply"
                  description="Try another product or clear your search."
                />
              )}
            </>
          )}
        </>
      )}

      {tab === "orders" && (
        <>
          <PageHeader
            eyebrow="Orders"
            title="Your supply pipeline"
            description="Track confirmation, direct UPI payment, farmer acknowledgement, shipping and delivery from one timeline."
          />

          <div className="order-list">
            {orders.map((o) => (
              <OrderCard
                key={o.id}
                order={o}
                actions={{
                  confirm,
                  pay,
                  cancel,
                  review,
                }}
              />
            ))}
          </div>

          {orders.length === 0 && (
            <EmptyState
              icon={ClipboardList}
              title="No orders yet"
              description="Start a demand request to create your first order."
            />
          )}
        </>
      )}

      {tab === "demand" && (
        <>
          <PageHeader
            eyebrow="Demand request"
            title="Tell FarmLink what you need"
            description="Create a non-binding demand match first, then turn the selected allocation into an order."
          />

          <section className="panel form-panel">
            <div className="form-grid">
              <label>
                Product

                <input
                  value={demand.product_name}
                  onChange={(e) =>
                    setDemand({
                      ...demand,
                      product_name:
                        e.target.value,
                    })
                  }
                />
              </label>

              <label>
                Category

                <input
                  value={demand.category}
                  onChange={(e) =>
                    setDemand({
                      ...demand,
                      category:
                        e.target.value,
                    })
                  }
                />
              </label>

              <label>
                Quantity

                <input
                  type="number"
                  min="1"
                  value={demand.quantity_needed}
                  onChange={(e) =>
                    setDemand({
                      ...demand,
                      quantity_needed:
                        e.target.value,
                    })
                  }
                />
              </label>

              <label>
                Unit

                <Select
                  value={demand.unit_type}
                  onChange={(e) =>
                    setDemand({
                      ...demand,
                      unit_type:
                        e.target.value,
                    })
                  }
                >
                  <option>kg</option>
                  <option>unit</option>
                  <option>box</option>
                </Select>
              </label>
            </div>

            <label>
              Delivery address

              <input
                value={demand.delivery_address}
                onChange={(e) =>
                  setDemand({
                    ...demand,
                    delivery_address:
                      e.target.value,
                  })
                }
              />
            </label>

            <div className="form-actions">
              <Button
                loading={working}
                onClick={findSupply}
              >
                Find matching farms
              </Button>

              {matches?.fulfillable && (
                <Button
                  variant="secondary"
                  loading={working}
                  onClick={createOrder}
                >
                  Create order from this demand
                </Button>
              )}
            </div>

            
{matches && (
  <AdvancedMatchPanel
    matches={matches}
    demand={demand}
    onRetry={findSupply}
    onQuantity={(qty) =>
      setDemand((current) => ({
        ...current,
        quantity_needed: qty,
      }))
    }
    onCreateOrder={createOrder}
  />
)}

          </section>
        </>
      )}

      {tab === "forecast" && (
        <>
          <PageHeader
            eyebrow="Demand intelligence"
            title="Plan with the signal, not a guess"
            description="The forecast uses paid-order history and stays empty until there is enough real data."
          />

          <Forecast />
        </>
      )}

      {tab === "profile" && (
        <>
          <BuyerProfile
            profile={profile}
            onSaved={load}
          />

          <AccountSettings />
        </>
      )}
    </div>
  );
}

function AdvancedMatchPanel({
  matches,
  demand,
  onRetry,
  onQuantity,
  onCreateOrder,
}) {
  const [sort, setSort] = useState("score");
  const allocations = [...(matches.allocations || [])];
  const sorted = allocations.sort((a, b) => {
    if (sort === "price") {
      return Number(a.price_per_unit || 0) -
        Number(b.price_per_unit || 0);
    }
    if (sort === "distance") {
      return Number(a.distance_km || 0) -
        Number(b.distance_km || 0);
    }
    if (sort === "quality") {
      return Number(b.quality_rating || 0) -
        Number(a.quality_rating || 0);
    }
    if (sort === "quantity") {
      return Number(b.available_quantity || 0) -
        Number(a.available_quantity || 0);
    }
    return Number(b.match_score || 0) -
      Number(a.match_score || 0);
  });
  const requested = Number(matches.quantity_requested || 0);
  const allocated = Number(matches.total_allocated || 0);
  const fulfillment =
    requested > 0
      ? Math.min(100, (allocated / requested) * 100)
      : 0;
  const supplierCount = allocations.length;
  const avgScore = supplierCount
    ? allocations.reduce(
        (sum, item) =>
          sum + Number(item.match_score || 0),
        0
      ) / supplierCount
    : 0;
  const avgDistance = supplierCount
    ? allocations.reduce(
        (sum, item) =>
          sum + Number(item.distance_km || 0),
        0
      ) / supplierCount
    : 0;
  const avgQuality = supplierCount
    ? allocations.reduce(
        (sum, item) =>
          sum + Number(item.quality_rating || 0),
        0
      ) / supplierCount
    : 0;
  function exportCSV() {
    const rows = [
      [
        "Farm",
        "Product",
        "Available Quantity",
        "Allocated Quantity",
        "Price Per Unit",
        "Quality",
        "Distance KM",
        "Match Score",
        "Subtotal",
      ],
      ...allocations.map((item) => [
        item.farm_name,
        item.product_name,
        item.available_quantity,
        item.allocated_quantity,
        item.price_per_unit,
        item.quality_rating,
        item.distance_km,
        item.match_score,
        item.subtotal,
      ]),
    ];
    const csv = rows
      .map((row) =>
        row
          .map((value) =>
            `"${String(value ?? "").replace(/"/g, '""')}"`
          )
          .join(",")
      )
      .join("\n");
    const blob = new Blob([csv], {
      type: "text/csv;charset=utf-8;",
    });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download =
      `farmlink-${demand.product_name}-matching.csv`;
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
  }
  return (
    <section className="advanced-match-panel">
      <div className="advanced-match-header">
        <div>
          <div className="eyebrow">
            Smart procurement intelligence
          </div>
          <h3>
            Multi-farmer aggregation
          </h3>
          <p>
            FarmLink combines the best available
            suppliers to satisfy your demand.
          </p>
        </div>
        <div className="advanced-match-actions">
          <button
            type="button"
            className="advanced-btn"
            onClick={onRetry}
          >
            Re-run match
          </button>
          <button
            type="button"
            className="advanced-btn"
            onClick={exportCSV}
          >
            Export CSV
          </button>
        </div>
      </div>
      <div className="quick-demand-row">
        <span>Quick demand:</span>
        {[500, 1000, 5000, 10000].map((qty) => (
          <button
            key={qty}
            type="button"
            className="quick-demand-btn"
            onClick={() => onQuantity(qty)}
          >
            {qty.toLocaleString()} {demand.unit_type}
          </button>
        ))}
      </div>
      <div className="advanced-stat-grid">
        <div className="advanced-stat">
          <span>Fulfillment</span>
          <strong>{fulfillment.toFixed(0)}%</strong>
          <small>
            {allocated} / {requested} {demand.unit_type}
          </small>
        </div>
        <div className="advanced-stat">
          <span>Farmers selected</span>
          <strong>{supplierCount}</strong>
          <small>Supply sources</small>
        </div>
        <div className="advanced-stat">
          <span>Avg. match score</span>
          <strong>
            {(avgScore * 100).toFixed(0)}%
          </strong>
          <small>Ranking quality</small>
        </div>
        <div className="advanced-stat">
          <span>Avg. quality</span>
          <strong>
            {avgQuality.toFixed(1)} / 5
          </strong>
          <small>Supplier quality</small>
        </div>
        <div className="advanced-stat">
          <span>Avg. distance</span>
          <strong>
            {avgDistance.toFixed(1)} km
          </strong>
          <small>Supplier distance</small>
        </div>
        <div className="advanced-stat">
          <span>Estimated cost</span>
          <strong>
            {formatCurrency(matches.product_subtotal)}
          </strong>
          <small>Product subtotal</small>
        </div>
      </div>
      <div className="allocation-progress">
        <div className="allocation-progress-head">
          <strong>Supply fulfillment</strong>
          <span>{fulfillment.toFixed(1)}%</span>
        </div>
        <div className="allocation-progress-track">
          <div
            className="allocation-progress-fill"
            style={{
              width: `${fulfillment}%`,
            }}
          />
        </div>
        {!matches.fulfillable && (
          <div className="allocation-warning">
            ⚠ Additional supply is required to
            completely fulfill this request.
          </div>
        )}
        {matches.fulfillable && (
          <div className="allocation-success">
            ✓ Your requested quantity can be
            fulfilled using the selected farms.
          </div>
        )}
      </div>
      <div className="supplier-toolbar">
        <div>
          <strong>Supplier ranking</strong>
          <span>
            {supplierCount} farms contributing supply
          </span>
        </div>
        <div className="supplier-sort-buttons">
          {[
            ["score", "Best Match"],
            ["price", "Lowest Price"],
            ["distance", "Nearest"],
            ["quality", "Best Quality"],
            ["quantity", "Most Stock"],
          ].map(([value, label]) => (
            <button
              key={value}
              type="button"
              className={
                sort === value
                  ? "supplier-sort active"
                  : "supplier-sort"
              }
              onClick={() => setSort(value)}
            >
              {label}
            </button>
          ))}
        </div>
      </div>
      <div className="advanced-supplier-list">
        {sorted.map((supplier, index) => {
          const allocation =
            Number(supplier.allocated_quantity || 0);
          const available =
            Number(supplier.available_quantity || 0);
          const allocationPercent =
            available > 0
              ? Math.min(
                  100,
                  (allocation / available) * 100
                )
              : 0;
          return (
            <div
              className="advanced-supplier-card"
              key={`${supplier.farmer_id}-${supplier.product_id}`}
            >
              <div className="supplier-rank">
                #{index + 1}
              </div>
              <div className="supplier-main">
                <div className="supplier-title-row">
                  <div>
                    <strong>
                      {supplier.farm_name}
                    </strong>
                    <span>
                      {supplier.product_name}
                    </span>
                  </div>
                  <div className="supplier-score">
                    {(
                      Number(supplier.match_score || 0) * 100
                    ).toFixed(0)}%
                    <small>match</small>
                  </div>
                </div>
                <div className="supplier-details">
                  <div>
                    <span>Price</span>
                    <strong>
                      {formatCurrency(
                        supplier.price_per_unit
                      )}
                      /{demand.unit_type}
                    </strong>
                  </div>
                  <div>
                    <span>Quality</span>
                    <strong>
                      ★ {Number(
                        supplier.quality_rating || 0
                      ).toFixed(1)}
                    </strong>
                  </div>
                  <div>
                    <span>Distance</span>
                    <strong>
                      {Number(
                        supplier.distance_km || 0
                      ).toFixed(1)} km
                    </strong>
                  </div>
                  <div>
                    <span>Available</span>
                    <strong>
                      {available} {demand.unit_type}
                    </strong>
                  </div>
                  <div>
                    <span>Allocated</span>
                    <strong>
                      {allocation} {demand.unit_type}
                    </strong>
                  </div>
                  <div>
                    <span>Subtotal</span>
                    <strong>
                      {formatCurrency(
                        supplier.subtotal
                      )}
                    </strong>
                  </div>
                </div>
                <div className="supplier-allocation">
                  <div className="supplier-allocation-head">
                    <span>
                      Inventory contribution
                    </span>
                    <strong>
                      {allocationPercent.toFixed(0)}%
                    </strong>
                  </div>
                  <div className="supplier-allocation-track">
                    <div
                      style={{
                        width: `${allocationPercent}%`,
                      }}
                    />
                  </div>
                </div>
              </div>
            </div>
          );
        })}
      </div>
      {matches.fulfillable && (
        <div className="advanced-order-bar">
          <div>
            <span>Ready to purchase</span>
            <strong>
              {allocated} {demand.unit_type}
              {" · "}
              {formatCurrency(
                matches.product_subtotal
              )}
            </strong>
          </div>
          <button
            type="button"
            className="advanced-order-btn"
            onClick={onCreateOrder}
          >
            Create aggregated order →
          </button>
        </div>
      )}
    </section>
  );
}

function BuyerProfile({ profile, onSaved }) {
  const [form, setForm] = useState({
    business_name:
      profile?.business_name || "",
    latitude:
      profile?.latitude ?? "",
    longitude:
      profile?.longitude ?? "",
  });

  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  async function save(e) {
    e.preventDefault();

    setSaving(true);
    setError("");
    setMessage("");

    try {
      await api("/buyers/profile", {
        method: "PUT",
        body: {
          business_name:
            form.business_name,
          latitude: Number(form.latitude),
          longitude: Number(form.longitude),
        },
      });

      setMessage("Profile updated.");
      onSaved();
    } catch (e2) {
      setError(e2.message);
    } finally {
      setSaving(false);
    }
  }

  return (
    <section className="panel form-panel">
      <div className="panel-head">
        <div>
          <div className="eyebrow">
            Workspace identity
          </div>

          <h2>Business profile</h2>

          <p>
            Accurate location improves route-aware
            supplier matching.
          </p>
        </div>
      </div>

      <form onSubmit={save}>
        <div className="form-grid">
          <label>
            Business name

            <input
              required
              value={form.business_name}
              onChange={(e) =>
                setForm({
                  ...form,
                  business_name:
                    e.target.value,
                })
              }
            />
          </label>
        </div>

        {error && (
          <div className="inline-error">
            {error}
          </div>
        )}

        {message && (
          <div className="inline-success">
            {message}
          </div>
        )}

        <Button
          type="submit"
          loading={saving}
        >
          Save profile
        </Button>
      </form>
    </section>
  );
}

function TrendingMini() {
  return <Sparkles size={16} />;
}