import { useEffect, useState } from "react";
import {
  Boxes,
  ClipboardList,
  DollarSign,
  Gauge,
  PackageCheck,
  Plus,
  Sparkles,
  TrendingUp,
  UserRound,
} from "lucide-react";

import { api } from "../api.js";
import Forecast from "../components/Forecast.jsx";
import OrderCard from "../components/OrderCard.jsx";
import AccountSettings from "../components/AccountSettings.jsx";

import {
  Button,
  EmptyState,
  ErrorState,
  Modal,
  PageHeader,
  SectionTitle,
  Select,
  StatCard,
  StatusBadge,
  formatCurrency,
} from "../components/ui.jsx";

export default function Farmer({ initialTab = "overview" }) {
  const [tab, setTab] = useState(initialTab);

  useEffect(() => {
    setTab(initialTab);
  }, [initialTab]);

  const [profile, setProfile] = useState(null);
  const [orders, setOrders] = useState([]);
  const [products, setProducts] = useState([]);
  const [earnings, setEarnings] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [modal, setModal] = useState(null);

  async function load() {
    setLoading(true);
    setError("");

    try {
      const [p, o, e, prod] = await Promise.all([
        api("/farmers/profile"),
        api("/farmers/orders"),
        api("/farmers/earnings"),
        api("/farmers/products"),
      ]);

      setProfile(p);
      setOrders(Array.isArray(o) ? o : [o]);
      setEarnings(e);
      setProducts(Array.isArray(prod) ? prod : [prod]);
    } catch (e2) {
      setError(e2.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    load();
  }, []);

  const activeItems = orders
    .flatMap((o) => o.items || [])
    .filter((i) => i.status !== "delivered").length;

  const stock = products.reduce(
    (sum, p) => sum + Number(p.current_quantity || 0),
    0
  );

  const nav = [
    {
      id: "overview",
      label: "Overview",
      icon: Gauge,
    },
    {
      id: "products",
      label: "Products",
      icon: Boxes,
    },
    {
      id: "orders",
      label: "Orders",
      icon: ClipboardList,
    },
    {
      id: "earnings",
      label: "Earnings",
      icon: DollarSign,
    },
    {
      id: "forecast",
      label: "Demand forecast",
      icon: TrendingUp,
    },
    {
      id: "profile",
      label: "Profile",
      icon: UserRound,
    },
  ];

  async function status(itemId, next) {
    setError("");

    try {
      await api(`/farmers/order-items/${itemId}/status`, {
        method: "PUT",
        body: { status: next },
      });

      await load();
    } catch (e) {
      setError(e.message);
    }
  }

  /*
   * Farmer acknowledges the buyer's direct UPI payment.
   *
   * Important:
   * - The buyer must first submit a UTR/reference.
   * - The farmer should check the bank/UPI app manually.
   * - The farmer acknowledges only after confirming receipt.
   */
  async function acknowledgePayment(order) {
    setError("");

    if (!order.payment_reference) {
      setError(
        "The buyer has not submitted a UPI transaction reference yet."
      );
      return;
    }

    if (!profile?.upi_id) {
      setError(
        "Your farmer profile does not have a UPI ID configured."
      );
      return;
    }

    const confirmed = window.confirm(
      `Confirm that you received the UPI payment for Order #${order.id}.\n\n` +
        `Your UPI ID: ${profile.upi_id}\n` +
        `Buyer UTR: ${order.payment_reference}\n\n` +
        `Only acknowledge this payment after checking your bank or UPI transaction history.`
    );

    if (!confirmed) {
      return;
    }

    try {
      await api(
        `/farmers/orders/${order.id}/acknowledge-payment`,
        {
          method: "POST",
          body: {
            utr: order.payment_reference,
            note: "Payment checked and acknowledged by farmer.",
          },
        }
      );

      await load();
    } catch (e) {
      setError(e.message);
      throw e;
    }
  }

  async function saveProduct(payload) {
    try {
      if (modal?.mode === "edit") {
        await api(`/farmers/products/${modal.product.id}`, {
          method: "PUT",
          body: payload,
        });
      } else {
        await api(`/farmers/${profile.id}/products`, {
          method: "POST",
          body: payload,
        });
      }

      setModal(null);
      await load();
    } catch (e) {
      setError(e.message);
    }
  }

  async function removeProduct(product) {
    if (!window.confirm(`Delete ${product.name}?`)) {
      return;
    }

    try {
      await api(`/farmers/products/${product.id}`, {
        method: "DELETE",
      });

      await load();
    } catch (e) {
      setError(e.message);
    }
  }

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
        eyebrow="Farm operations"
        title={`Welcome back, ${
          profile?.farm_name || "Farmer"
        }.`}
        description="Keep inventory moving, respond to orders, and use demand signals to plan with intent."
      />

      <div className="workspace-nav">
        {nav.map(({ id, label, icon: Icon }) => (
          <button
            key={id}
            className={
              tab === id
                ? "workspace-tab active"
                : "workspace-tab"
            }
            onClick={() => setTab(id)}
          >
            <Icon size={16} /> {label}
          </button>
        ))}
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
              icon={Boxes}
              label="Products"
              value={products.length}
              detail="Listed in your farm"
            />

            <StatCard
              icon={PackageCheck}
              label="Available stock"
              value={`${stock.toFixed(0)} kg`}
              detail="Across listed products"
              tone="gold"
            />

            <StatCard
              icon={ClipboardList}
              label="Active items"
              value={activeItems}
              detail="Need action"
              tone="navy"
            />

            <StatCard
              icon={DollarSign}
              label="Earned"
              value={formatCurrency(
                earnings?.total_earned
              )}
              detail="Paid order items"
              tone="soft"
            />
          </div>

          <div className="split-grid">
            <section className="panel farm-health">
              <div className="eyebrow">
                Farm pulse
              </div>

              <h2>Inventory health</h2>

              <div className="inventory-list">
                {products
                  .slice(0, 4)
                  .map((p) => (
                    <div
                      className="inventory-row"
                      key={p.id}
                    >
                      <div className="inventory-product">
                        <div className="produce-mini" />

                        <div>
                          <strong>{p.name}</strong>

                          <span>
                            {p.category} ·{" "}
                            {formatCurrency(
                              p.price_per_unit
                            )}
                            /{p.unit_type}
                          </span>
                        </div>
                      </div>

                      <div className="inventory-stock">
                        <div className="stock-bar">
                          <span
                            style={{
                              width: `${Math.min(
                                100,
                                Math.max(
                                  6,
                                  Number(
                                    p.current_quantity
                                  ) / 2
                                )
                              )}%`,
                            }}
                          />
                        </div>

                        <strong>
                          {p.current_quantity}{" "}
                          {p.unit_type}
                        </strong>

                        {Number(
                          p.current_quantity
                        ) < 20 && (
                          <small>
                            Low stock
                          </small>
                        )}
                      </div>
                    </div>
                  ))}

                {products.length === 0 && (
                  <EmptyState
                    title="No products listed"
                    description="Add your first produce listing to start receiving demand."
                  />
                )}
              </div>
            </section>

            <section className="panel farm-insight">
              <div className="insight-icon">
                <Sparkles size={18} />
              </div>

              <div className="eyebrow">
                Operator note
              </div>

              <h3>
                Keep product data fresh
              </h3>

              <p>
                Availability and location drive
                matching quality. Update your stock as
                harvests move through the marketplace.
              </p>

              <Button
                variant="secondary"
                onClick={() =>
                  setTab("products")
                }
              >
                Manage products
              </Button>
            </section>
          </div>

          <SectionTitle
            title="Latest orders"
            action={
              <button
                className="text-button"
                onClick={() =>
                  setTab("orders")
                }
              >
                Open orders
              </button>
            }
          />

          {orders
            .slice(0, 2)
            .map((o) => (
              <OrderCard
                key={o.id}
                order={o}
                farmer
                farmerUpiId={
                  profile?.upi_id || ""
                }
                onRefresh={load}
                actions={{
                  ship: (id) =>
                    status(id, "shipped"),
                  deliver: (id) =>
                    status(id, "delivered"),
                  acknowledgePayment,
                }}
              />
            ))}

          {orders.length === 0 && (
            <EmptyState
              icon={ClipboardList}
              title="No farm orders yet"
              description="Matched buyer demand will show here."
            />
          )}
        </>
      )}

      {tab === "products" && (
        <>
          <PageHeader
            eyebrow="Inventory"
            title="Your farm catalogue"
            description="Create listings, tune prices, and keep current quantity aligned with real stock."
            action={
              <Button
                icon={Plus}
                onClick={() =>
                  setModal({
                    mode: "create",
                  })
                }
              >
                Add product
              </Button>
            }
          />

          <section className="panel table-panel">
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Product</th>
                    <th>Category</th>
                    <th>Price</th>
                    <th>Stock</th>
                    <th>Quality</th>
                    <th>Availability</th>
                    <th />
                  </tr>
                </thead>

                <tbody>
                  {products.map((p) => (
                    <tr key={p.id}>
                      <td>
                        <div className="table-product">
                          <div className="produce-mini" />

                          <div>
                            <strong>
                              {p.name}
                            </strong>

                            <span>
                              #{p.id}
                            </span>
                          </div>
                        </div>
                      </td>

                      <td>{p.category}</td>

                      <td>
                        {formatCurrency(
                          p.price_per_unit
                        )}
                        /{p.unit_type}
                      </td>

                      <td>
                        <strong>
                          {p.current_quantity}
                        </strong>{" "}
                        {p.unit_type}
                      </td>

                      <td>
                        {p.quality_rating ?? "—"}
                      </td>

                      <td>
                        <StatusBadge
                          status={
                            p.available
                              ? "available"
                              : "unavailable"
                          }
                        />
                      </td>

                      <td>
                        <div className="row-actions">
                          <button
                            className="text-button"
                            onClick={() =>
                              setModal({
                                mode: "edit",
                                product: p,
                              })
                            }
                          >
                            Edit
                          </button>

                          <button
                            className="text-button danger-text"
                            onClick={() =>
                              removeProduct(p)
                            }
                          >
                            Delete
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>

          {products.length === 0 && (
            <EmptyState
              title="No products listed"
              description="Your catalogue is ready for its first listing."
              action={
                <Button
                  onClick={() =>
                    setModal({
                      mode: "create",
                    })
                  }
                >
                  Add product
                </Button>
              }
            />
          )}
        </>
      )}

      {tab === "orders" && (
        <>
          <PageHeader
            eyebrow="Orders"
            title="Farm order operations"
            description="Check direct UPI payments, acknowledge received payments, and move order items through shipping and delivery."
          />

          {orders.map((o) => (
            <OrderCard
              key={o.id}
              order={o}
              farmer
              farmerUpiId={
                profile?.upi_id || ""
              }
              onRefresh={load}
              actions={{
                ship: (id) =>
                  status(id, "shipped"),
                deliver: (id) =>
                  status(id, "delivered"),
                acknowledgePayment,
              }}
            />
          ))}

          {orders.length === 0 && (
            <EmptyState
              icon={ClipboardList}
              title="No farm orders yet"
              description="Matched buyer demand will show here."
            />
          )}
        </>
      )}

      {tab === "earnings" && (
        <>
          <PageHeader
            eyebrow="Finance"
            title="Earnings at a glance"
            description="Revenue is based on paid order-item subtotals, with delivery charges kept separate."
          />

          <div className="stats-grid three">
            <StatCard
              icon={DollarSign}
              label="Total earned"
              value={formatCurrency(
                earnings?.total_earned
              )}
              detail="Paid order items"
            />

            <StatCard
              icon={PackageCheck}
              label="Delivered value"
              value={formatCurrency(
                earnings?.delivered_value
              )}
              detail="Completed"
              tone="gold"
            />

            <StatCard
              icon={ClipboardList}
              label="In progress"
              value={formatCurrency(
                earnings?.in_progress_value
              )}
              detail="Paid but not delivered"
              tone="navy"
            />
          </div>

          <section className="panel earnings-panel">
            <div className="earnings-orb">
              <DollarSign size={22} />
            </div>

            <div>
              <div className="eyebrow">
                Paid items
              </div>

              <h2>
                {earnings?.paid_order_items_count ||
                  0}{" "}
                transaction
                {earnings?.paid_order_items_count ===
                1
                  ? ""
                  : "s"}
              </h2>

              <p>
                FarmLink separates marketplace
                product revenue from delivery pricing
                so your operational earnings remain
                transparent.
              </p>
            </div>
          </section>
        </>
      )}

      {tab === "forecast" && (
        <>
          <PageHeader
            eyebrow="Demand intelligence"
            title="Plan your next harvest"
            description="Forecasts appear when the backend has enough paid-order history to model the category."
          />

          <Forecast title="Farm demand outlook" />
        </>
      )}

      {tab === "profile" && (
        <>
          <FarmerProfile
            profile={profile}
            onSaved={load}
          />

          <AccountSettings />
        </>
      )}

      <Modal
        open={!!modal}
        title={
          modal?.mode === "edit"
            ? "Edit product"
            : "Add farm product"
        }
        onClose={() => setModal(null)}
      >
        <ProductForm
          product={modal?.product}
          onCancel={() => setModal(null)}
          onSave={saveProduct}
        />
      </Modal>
    </div>
  );
}

function ProductForm({
  product,
  onCancel,
  onSave,
}) {
  const [form, setForm] = useState({
    name: product?.name || "",
    category:
      product?.category || "vegetables",
    price_per_unit:
      product?.price_per_unit ?? "",
    unit_type:
      product?.unit_type || "kg",
    current_quantity:
      product?.current_quantity ?? "",
    quality_rating:
      product?.quality_rating ?? 4.5,
    available:
      product?.available ?? true,
  });

  function set(key, value) {
    setForm((v) => ({
      ...v,
      [key]: value,
    }));
  }

  return (
    <form
      onSubmit={(e) => {
        e.preventDefault();

        onSave({
          ...form,
          price_per_unit: Number(
            form.price_per_unit
          ),
          current_quantity: Number(
            form.current_quantity
          ),
          quality_rating: Number(
            form.quality_rating
          ),
          available: Boolean(form.available),
        });
      }}
    >
      <div className="form-grid">
        <label>
          Product name

          <input
            required
            value={form.name}
            onChange={(e) =>
              set("name", e.target.value)
            }
          />
        </label>

        <label>
          Category

          <input
            required
            value={form.category}
            onChange={(e) =>
              set(
                "category",
                e.target.value
              )
            }
          />
        </label>

        <label>
          Price per unit

          <input
            type="number"
            step="0.01"
            min="0"
            required
            value={form.price_per_unit}
            onChange={(e) =>
              set(
                "price_per_unit",
                e.target.value
              )
            }
          />
        </label>

        <label>
          Unit type

          <Select
            value={form.unit_type}
            onChange={(e) =>
              set(
                "unit_type",
                e.target.value
              )
            }
          >
            <option>kg</option>
            <option>unit</option>
            <option>box</option>
          </Select>
        </label>

        <label>
          Current quantity

          <input
            type="number"
            step="0.01"
            min="0"
            required
            value={form.current_quantity}
            onChange={(e) =>
              set(
                "current_quantity",
                e.target.value
              )
            }
          />
        </label>

        <label>
          Quality rating

          <input
            type="number"
            step="0.1"
            min="1"
            max="5"
            value={form.quality_rating}
            onChange={(e) =>
              set(
                "quality_rating",
                e.target.value
              )
            }
          />
        </label>
      </div>

      <div className="modal-actions">
        <Button
          variant="secondary"
          type="button"
          onClick={onCancel}
        >
          Cancel
        </Button>

        <Button type="submit">
          Save product
        </Button>
      </div>
    </form>
  );
}

function FarmerProfile({
  profile,
  onSaved,
}) {
  const [form, setForm] = useState({
    farm_name:
      profile?.farm_name || "",
    latitude:
      profile?.latitude ?? "",
    longitude:
      profile?.longitude ?? "",
    upi_id:
      profile?.upi_id || "",
  });

  const [saving, setSaving] =
    useState(false);

  const [msg, setMsg] =
    useState("");

  const [err, setErr] =
    useState("");

  async function save(e) {
    e.preventDefault();

    setSaving(true);
    setErr("");
    setMsg("");

    try {
      await api("/farmers/profile", {
        method: "PUT",
        body: {
          farm_name:
            form.farm_name,
          latitude:
            Number(form.latitude),
          longitude:
            Number(form.longitude),
          upi_id:
            form.upi_id.trim() ||
            null,
        },
      });

      setMsg(
        "Farm profile updated."
      );

      onSaved();
    } catch (e2) {
      setErr(e2.message);
    } finally {
      setSaving(false);
    }
  }

  return (
    <section className="panel form-panel">
      <div className="panel-head">
        <div>
          <div className="eyebrow">
            Farm identity
          </div>

          <h2>
            {profile?.farm_name}
          </h2>

          <p>
            Accurate location supports
            marketplace matching and
            route previews.
          </p>
        </div>
      </div>

      <form onSubmit={save}>
        <div className="form-grid">
          <label>
            Farm name

            <input
              required
              value={form.farm_name}
              onChange={(e) =>
                setForm({
                  ...form,
                  farm_name:
                    e.target.value,
                })
              }
            />
          </label>

          <label>
            Latitude

            <input
              required
              type="number"
              step="any"
              value={form.latitude}
              onChange={(e) =>
                setForm({
                  ...form,
                  latitude:
                    e.target.value,
                })
              }
            />
          </label>

          <label>
            Longitude

            <input
              required
              type="number"
              step="any"
              value={form.longitude}
              onChange={(e) =>
                setForm({
                  ...form,
                  longitude:
                    e.target.value,
                })
              }
            />
          </label>

          <label>
            UPI ID

            <input
              type="text"
              placeholder="example@upi"
              value={form.upi_id}
              onChange={(e) =>
                setForm({
                  ...form,
                  upi_id:
                    e.target.value,
                })
              }
            />
          </label>
        </div>

        {err && (
          <div className="inline-error">
            {err}
          </div>
        )}

        {msg && (
          <div className="inline-success">
            {msg}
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