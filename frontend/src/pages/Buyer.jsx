import { useEffect, useMemo, useState } from "react";
import { ClipboardList, DollarSign, Gauge, MapPin, PackageSearch, Search, Sparkles, Store, Truck, UserRound } from "lucide-react";
import { api } from "../api.js";
import OrderCard from "../components/OrderCard.jsx";
import Forecast from "../components/Forecast.jsx";
import ProductCard from "../components/ProductCard.jsx";
import { Button, EmptyState, ErrorState, PageHeader, Rating, SectionTitle, Select, StatCard, formatCurrency } from "../components/ui.jsx";

const defaultDemand = { product_name: "Tomatoes", category: "vegetables", quantity_needed: 10, unit_type: "kg", buyer_latitude: 13.09, buyer_longitude: 80.28, delivery_address: "Chennai, Tamil Nadu" };

export default function Buyer({ initialTab = "overview" }) {
  const [profile, setProfile] = useState(null);
  const [orders, setOrders] = useState([]);
  const [tab, setTab] = useState(initialTab);
  const [demand, setDemand] = useState(defaultDemand);
  const [matches, setMatches] = useState(null);
  const [loading, setLoading] = useState(true);
  const [working, setWorking] = useState(false);
  const [error, setError] = useState("");
  const [search, setSearch] = useState("");

  async function load() {
    setLoading(true); setError("");
    try { const [p, o] = await Promise.all([api("/buyers/profile"), api("/buyers/orders")]); setProfile(p); setOrders(Array.isArray(o) ? o : [o]); if (p?.latitude != null) setDemand((x) => ({ ...x, buyer_latitude: p.latitude, buyer_longitude: p.longitude })); }
    catch (e) { setError(e.message); }
    finally { setLoading(false); }
  }
  useEffect(() => { load(); }, []);

  const activeOrders = orders.filter((o) => ["matched", "confirmed", "pending"].includes(o.status)).length;
  const delivered = orders.filter((o) => o.status === "delivered").length;
  const spend = orders.filter((o) => o.payment_status === "paid").reduce((sum, o) => sum + Number(o.total_price || 0), 0);
  const suppliers = new Set(orders.flatMap((o) => (o.items || []).map((i) => i.farmer_id))).size;

  const nav = [
    { id: "overview", label: "Overview", icon: Gauge },
    { id: "marketplace", label: "Marketplace", icon: Store },
    { id: "orders", label: "My Orders", icon: ClipboardList },
    { id: "demand", label: "Demand", icon: Sparkles },
    { id: "forecast", label: "Forecast", icon: TrendingMini },
    { id: "profile", label: "Profile", icon: UserRound },
  ];

  async function findSupply(e) {
    e?.preventDefault(); setWorking(true); setError("");
    try { const result = await api("/buyers/demand", { method: "POST", body: { ...demand, quantity_needed: Number(demand.quantity_needed), buyer_latitude: Number(demand.buyer_latitude), buyer_longitude: Number(demand.buyer_longitude) } }); setMatches(result); setTab("marketplace"); }
    catch (e2) { setError(e2.message); }
    finally { setWorking(false); }
  }
  async function confirm(order) { setWorking(true); try { await api(`/buyers/orders/${order.id}/confirm`, { method: "POST" }); await load(); } catch (e) { setError(e.message); } finally { setWorking(false); } }
  async function pay(order) { setWorking(true); try { await api(`/buyers/orders/${order.id}/verify-payment`, { method: "POST", body: { payment_reference: order.payment_reference } }); await load(); } catch (e) { setError(e.message); } finally { setWorking(false); } }
  async function cancel(order) { setWorking(true); try { await api(`/buyers/orders/${order.id}/cancel`, { method: "POST" }); await load(); } catch (e) { setError(e.message); } finally { setWorking(false); } }
  async function review(order, rating, comment) { setWorking(true); try { await api(`/buyers/orders/${order.id}/review`, { method: "POST", body: { rating: Number(rating), comment: comment || null } }); await load(); } catch (e) { setError(e.message); } finally { setWorking(false); } }
  async function createOrder() { setWorking(true); setError(""); try { await api("/buyers/orders", { method: "POST", body: { ...demand, quantity_needed: Number(demand.quantity_needed), buyer_latitude: Number(demand.buyer_latitude), buyer_longitude: Number(demand.buyer_longitude) } }); await load(); setTab("orders"); } catch (e) { setError(e.message); } finally { setWorking(false); } }

  const filteredMatches = useMemo(() => (matches?.allocations || []).filter((item) => `${item.product_name} ${item.farm_name} ${item.category}`.toLowerCase().includes(search.toLowerCase())), [matches, search]);

  if (loading) return <div className="page"><div className="hero-skeleton" /></div>;
  if (error && !profile) return <div className="page"><ErrorState message={error} onRetry={load} /></div>;

  return <div className="page">
    <PageHeader eyebrow="Buyer workspace" title={`Good day, ${profile?.business_name || "Buyer"}.`} description="Source closer, buy smarter, and keep every supply decision in one place." />
    <div className="workspace-nav">{nav.map(({ id, label, icon: Icon }) => <button key={id} className={tab === id ? "workspace-tab active" : "workspace-tab"} onClick={() => setTab(id)}><Icon size={16} /> {label}</button>)}</div>
    {error && <div className="inline-error top-error">{error}</div>}

    {tab === "overview" && <>
      <div className="stats-grid four"><StatCard icon={ClipboardList} label="Active orders" value={activeOrders} detail="Currently moving" /><StatCard icon={PackageSearch} label="Delivered" value={delivered} detail="Completed purchases" tone="gold" /><StatCard icon={DollarSign} label="Total spend" value={formatCurrency(spend)} detail="Paid orders" tone="navy" /><StatCard icon={UserRound} label="Suppliers" value={suppliers} detail="Unique farms" tone="soft" /></div>
      <div className="split-grid">
        <section className="panel hero-panel"><div className="eyebrow">Fast lane</div><h2>Need produce today?</h2><p>Tell FarmLink what you need. The matching engine ranks nearby supply using stock, price, quality and distance.</p><form onSubmit={findSupply} className="quick-demand"><div className="quick-row"><input value={demand.product_name} onChange={(e) => setDemand({ ...demand, product_name: e.target.value })} placeholder="Product e.g. Tomatoes" /><input type="number" min="1" value={demand.quantity_needed} onChange={(e) => setDemand({ ...demand, quantity_needed: e.target.value })} /><Select value={demand.unit_type} onChange={(e) => setDemand({ ...demand, unit_type: e.target.value })}><option>kg</option><option>unit</option><option>box</option></Select><Button loading={working}>Find supply</Button></div><input required value={demand.delivery_address} onChange={(e) => setDemand({ ...demand, delivery_address: e.target.value })} placeholder="Delivery address" /></form></section>
        <section className="panel insight-panel"><div className="insight-icon"><Sparkles size={19} /></div><div><div className="eyebrow">Smart insight</div><h3>Transparent matching</h3><p>Every suggested allocation exposes distance, available quantity, quality and price so the trade-off is visible.</p></div></section>
      </div>
      <section><SectionTitle title="Recent orders" action={<button className="text-button" onClick={() => setTab("orders")}>View all</button>} />{orders.slice(0, 2).map((o) => <OrderCard key={o.id} order={o} actions={{ confirm, pay, cancel, review }} />)}{orders.length === 0 && <EmptyState icon={ClipboardList} title="No orders yet" description="Your first supply request will appear here." action={<Button onClick={() => setTab("demand")}>Create demand</Button>} />}</section>
    </>}

    {tab === "marketplace" && <>
      <PageHeader eyebrow="Marketplace" title="Nearby supply" description="Live matches from the FarmLink network. No static catalog is shown when the backend has no product-list endpoint for buyers." action={<button className="icon-btn bordered" onClick={() => setMatches(null)}>×</button>} />
      {!matches ? <div className="panel marketplace-empty"><PackageSearch size={34} /><h3>Start with a demand request</h3><p>FarmLink will rank real farmer inventory against your quantity, location and category.</p><Button onClick={() => setTab("demand")}>Find supply</Button></div> : <><div className="market-toolbar"><div className="market-result"><strong>{matches.allocations?.length || 0}</strong> matched supplier{matches.allocations?.length === 1 ? "" : "s"}<span>{matches.fulfillable ? " · fully fulfillable" : " · partial or unavailable"}</span></div><div className="search-input"><Search size={16} /><input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search farm or produce" /></div></div><div className="product-grid">{filteredMatches.map((item) => <ProductCard key={`${item.farmer_id}-${item.product_id}`} product={item} onRequest={() => { setDemand({ ...demand, product_name: item.product_name, category: matches.allocations?.[0]?.category || demand.category }); setTab("demand"); }} />)}</div>{filteredMatches.length === 0 && <EmptyState title="No matching supply" description="Try another product or clear your search." />}</>}
    </>}

    {tab === "orders" && <><PageHeader eyebrow="Orders" title="Your supply pipeline" description="Track confirmation, payment, shipping and delivery from one timeline." /><div className="order-list">{orders.map((o) => <OrderCard key={o.id} order={o} actions={{ confirm, pay, cancel, review }} />)}</div>{orders.length === 0 && <EmptyState icon={ClipboardList} title="No orders yet" description="Start a demand request to create your first order." />}</>}

    {tab === "demand" && <><PageHeader eyebrow="Demand request" title="Tell FarmLink what you need" description="Create a non-binding demand match first, then turn the selected allocation into an order." /><section className="panel form-panel"><div className="form-grid"><label>Product<input value={demand.product_name} onChange={(e) => setDemand({ ...demand, product_name: e.target.value })} /></label><label>Category<input value={demand.category} onChange={(e) => setDemand({ ...demand, category: e.target.value })} /></label><label>Quantity<input type="number" min="1" value={demand.quantity_needed} onChange={(e) => setDemand({ ...demand, quantity_needed: e.target.value })} /></label><label>Unit<Select value={demand.unit_type} onChange={(e) => setDemand({ ...demand, unit_type: e.target.value })}><option>kg</option><option>unit</option><option>box</option></Select></label><label>Latitude<input value={demand.buyer_latitude} onChange={(e) => setDemand({ ...demand, buyer_latitude: e.target.value })} /></label><label>Longitude<input value={demand.buyer_longitude} onChange={(e) => setDemand({ ...demand, buyer_longitude: e.target.value })} /></label></div><label>Delivery address<input value={demand.delivery_address} onChange={(e) => setDemand({ ...demand, delivery_address: e.target.value })} /></label><div className="form-actions"><Button loading={working} onClick={findSupply}>Find matching farms</Button>{matches?.fulfillable && <Button variant="secondary" loading={working} onClick={createOrder}>Create order from this demand</Button>}</div>{matches && <div className="match-summary"><div><span>Requested</span><strong>{matches.quantity_requested} {demand.unit_type}</strong></div><div><span>Allocated</span><strong>{matches.total_allocated} {demand.unit_type}</strong></div><div><span>Product subtotal</span><strong>{formatCurrency(matches.product_subtotal)}</strong></div><div><span>Result</span><strong>{matches.fulfillable ? "Fulfillable" : "Needs more supply"}</strong></div></div>}</section></>}

    {tab === "forecast" && <><PageHeader eyebrow="Demand intelligence" title="Plan with the signal, not a guess" description="The forecast uses paid-order history and stays empty until there is enough real data." /><Forecast /></>}

    {tab === "profile" && <BuyerProfile profile={profile} onSaved={load} />}
  </div>;
}

function BuyerProfile({ profile, onSaved }) {
  const [form, setForm] = useState({ business_name: profile?.business_name || "", latitude: profile?.latitude ?? "", longitude: profile?.longitude ?? "" });
  const [saving, setSaving] = useState(false); const [error, setError] = useState(""); const [message, setMessage] = useState("");
  async function save(e) { e.preventDefault(); setSaving(true); setError(""); setMessage(""); try { await api("/buyers/profile", { method: "PUT", body: { business_name: form.business_name, latitude: Number(form.latitude), longitude: Number(form.longitude) } }); setMessage("Profile updated."); onSaved(); } catch (e2) { setError(e2.message); } finally { setSaving(false); } }
  return <section className="panel form-panel"><div className="panel-head"><div><div className="eyebrow">Workspace identity</div><h2>Business profile</h2><p>Accurate location improves route-aware supplier matching.</p></div></div><form onSubmit={save}><div className="form-grid"><label>Business name<input required value={form.business_name} onChange={(e) => setForm({ ...form, business_name: e.target.value })} /></label><label>Latitude<input required value={form.latitude} onChange={(e) => setForm({ ...form, latitude: e.target.value })} /></label><label>Longitude<input required value={form.longitude} onChange={(e) => setForm({ ...form, longitude: e.target.value })} /></label></div>{error && <div className="inline-error">{error}</div>}{message && <div className="inline-success">{message}</div>}<Button type="submit" loading={saving}>Save profile</Button></form></section>;
}

function TrendingMini() { return <Sparkles size={16} />; }
