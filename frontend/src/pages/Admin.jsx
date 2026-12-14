import { useEffect, useMemo, useState } from "react";
import { BarChart3, ClipboardList, DollarSign, Package, Search, Tractor, UserRound, Users, WalletCards } from "lucide-react";
import { api } from "../api.js";
import OrderCard from "../components/OrderCard.jsx";
import { Button, EmptyState, ErrorState, LoadingState, PageHeader, Rating, SearchInput, SectionTitle, Select, StatCard, StatusBadge, formatCurrency } from "../components/ui.jsx";

export default function Admin({ initialTab = "overview" }) {
  const [tab, setTab] = useState(initialTab);

  useEffect(() => {
    setTab(initialTab);
  }, [initialTab]);
  const [stats, setStats] = useState(null);
  const [users, setUsers] = useState([]);
  const [farmers, setFarmers] = useState([]);
  const [buyers, setBuyers] = useState([]);
  const [products, setProducts] = useState([]);
  const [orders, setOrders] = useState([]);
  const [status, setStatus] = useState("");
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function load() {
    setLoading(true); setError("");
    try {
      const [s, u, f, b, p, o] = await Promise.all([
        api("/admin/analytics"), api("/admin/users"), api("/admin/farmers"), api("/admin/buyers"), api("/admin/products"), api("/admin/orders"),
      ]);
      setStats(s); setUsers(u || []); setFarmers(f || []); setBuyers(b || []); setProducts(p || []); setOrders(o ? (Array.isArray(o) ? o : [o]) : []);
    } catch (e) { setError(e.message); }
    finally { setLoading(false); }
  }
  useEffect(() => { load(); }, []);

  const filteredUsers = useMemo(() => users.filter((u) => `${u.name} ${u.email} ${u.user_type}`.toLowerCase().includes(search.toLowerCase())), [users, search]);
  const filteredOrders = useMemo(() => orders.filter((o) => (!status || o.status === status) && (`${o.id} ${o.buyer_id} ${o.status}`.toLowerCase().includes(search.toLowerCase()))), [orders, search, status]);

  if (loading) return <div className="page"><LoadingState label="Loading platform data…" /></div>;
  if (error && !stats) return <div className="page"><ErrorState message={error} onRetry={load} /></div>;

  const avgOrder = stats?.paid_orders ? Number(stats.gross_revenue || 0) / Number(stats.paid_orders || 1) : 0;
  return <div className="page">
    <PageHeader eyebrow="Platform control" title="A live view of FarmLink" description="Monitor adoption, marketplace volume and order flow without hiding the operational details." />
    <div className="workspace-nav admin-tabs">
      {[{ id: "overview", label: "Overview", icon: BarChart3 }, { id: "users", label: "Users", icon: Users }, { id: "farmers", label: "Farmers", icon: Tractor }, { id: "buyers", label: "Buyers", icon: UserRound }, { id: "products", label: "Products", icon: Package }, { id: "orders", label: "Orders", icon: ClipboardList }, { id: "analytics", label: "Analytics", icon: WalletCards }].map(({ id, label, icon: Icon }) => <button key={id} className={tab === id ? "workspace-tab active" : "workspace-tab"} onClick={() => setTab(id)}><Icon size={16} /> {label}</button>)}
    </div>
    {error && <div className="inline-error top-error">{error}</div>}

    {tab === "overview" && <>
      <div className="stats-grid four"><StatCard icon={DollarSign} label="Gross revenue" value={formatCurrency(stats?.gross_revenue)} detail="Paid orders" tone="gold" /><StatCard icon={ClipboardList} label="Total orders" value={stats?.total_orders ?? 0} detail={`${stats?.paid_orders ?? 0} paid`} tone="navy" /><StatCard icon={Users} label="Users" value={stats?.total_users ?? 0} detail={`${stats?.total_farmers ?? 0} farmers · ${stats?.total_buyers ?? 0} buyers`} /><StatCard icon={Package} label="Products" value={stats?.total_products ?? 0} detail="Listings in network" tone="soft" /></div>
      <div className="split-grid"><section className="panel analytics-hero"><div className="analytics-orb"><BarChart3 size={20} /></div><div className="eyebrow">Commerce snapshot</div><h2>{formatCurrency(stats?.gross_revenue)} processed</h2><p>Revenue from {stats?.paid_orders ?? 0} paid order{stats?.paid_orders === 1 ? "" : "s"}. Average paid order value: {formatCurrency(avgOrder)}.</p><div className="kicker-row"><span>Farmers</span><strong>{stats?.total_farmers}</strong><span>Buyers</span><strong>{stats?.total_buyers}</strong></div></section><section className="panel admin-pulse"><div className="eyebrow">Operational health</div><h3>One connected loop</h3><div className="health-list"><div><span>Orders tracked</span><b>{stats?.total_orders}</b></div><div><span>Paid orders</span><b>{stats?.paid_orders}</b></div><div><span>Active products</span><b>{stats?.total_products}</b></div></div></section></div>
      <SectionTitle title="Recent orders" action={<button className="text-button" onClick={() => setTab("orders")}>Open orders</button>} />{orders.slice(0, 3).map((o) => <OrderCard key={o.id} order={o} farmer={false} actions={{}} />)}
    </>}

    {tab === "users" && <DataSection title="Users" eyebrow="Identity" description="All platform accounts, including the provisioned admin account." search={search} setSearch={setSearch}><div className="table-wrap"><table><thead><tr><th>Name</th><th>Email</th><th>Role</th><th>Created</th></tr></thead><tbody>{filteredUsers.map((u) => <tr key={u.id}><td><div className="table-product"><div className="avatar tiny">{(u.name || "U").slice(0, 1).toUpperCase()}</div><div><strong>{u.name}</strong><span>#{u.id}</span></div></div></td><td>{u.email}</td><td><StatusBadge status={u.user_type} /></td><td>{new Date(u.created_at).toLocaleDateString()}</td></tr>)}</tbody></table></div>{filteredUsers.length === 0 && <EmptyState title="No users match" description="Try another search term." />}</DataSection>}

    {tab === "farmers" && <Directory title="Farmers" eyebrow="Supply network" rows={farmers} columns={["Farm", "Location", "Status", "Joined"]} render={(f) => [f.farm_name, `${f.latitude}, ${f.longitude}`, f.active ? "Active" : "Inactive", new Date(f.created_at).toLocaleDateString()]} search={search} setSearch={setSearch} icon={Tractor} />}
    {tab === "buyers" && <Directory title="Buyers" eyebrow="Demand network" rows={buyers} columns={["Business", "Location", "Rating", "Joined"]} render={(b) => [b.business_name, b.latitude != null ? `${b.latitude}, ${b.longitude}` : "Location not set", b.average_rating ?? "—", new Date(b.created_at).toLocaleDateString()]} search={search} setSearch={setSearch} icon={UserRound} />}
    {tab === "products" && <Directory title="Products" eyebrow="Marketplace inventory" rows={products} columns={["Product", "Farmer", "Price", "Stock", "Available"]} render={(p) => [p.name, `#${p.farmer_id}`, `${formatCurrency(p.price_per_unit)}/${p.unit_type}`, `${p.current_quantity} ${p.unit_type}`, p.available ? "Available" : "Unavailable"]} search={search} setSearch={setSearch} icon={Package} />}

    {tab === "orders" && <><PageHeader eyebrow="Order operations" title="All orders" description="Filter the marketplace flow by status and inspect the full payment and delivery trail." /><div className="toolbar-panel"><SearchInput value={search} onChange={setSearch} placeholder="Search order ID or buyer" /><Select value={status} onChange={(e) => setStatus(e.target.value)}><option value="">All statuses</option><option value="matched">Matched</option><option value="confirmed">Confirmed</option><option value="delivered">Delivered</option><option value="cancelled">Cancelled</option></Select></div>{filteredOrders.map((o) => <OrderCard key={o.id} order={o} farmer={false} actions={{}} />)}{filteredOrders.length === 0 && <EmptyState icon={ClipboardList} title="No orders match" description="Adjust the filters to explore more order history." />}</>}

    {tab === "analytics" && <><PageHeader eyebrow="Analytics" title="Platform health" description="Operational metrics from the live admin endpoints. Charts are intentionally reserved for meaningful history." /><div className="stats-grid three"><StatCard icon={DollarSign} label="Gross revenue" value={formatCurrency(stats?.gross_revenue)} detail="Paid orders only" tone="gold" /><StatCard icon={WalletCards} label="Avg paid order" value={formatCurrency(avgOrder)} detail="Revenue ÷ paid orders" tone="navy" /><StatCard icon={ClipboardList} label="Paid order rate" value={stats?.total_orders ? `${Math.round((stats.paid_orders / stats.total_orders) * 100)}%` : "0%"} detail="Across current orders" /></div><div className="split-grid"><MetricPanel title="Platform health" items={[["Users", stats?.total_users], ["Farmers", stats?.total_farmers], ["Buyers", stats?.total_buyers], ["Products", stats?.total_products], ["Orders", stats?.total_orders]]} /><MetricPanel title="Commerce" items={[["Gross revenue", formatCurrency(stats?.gross_revenue)], ["Paid orders", stats?.paid_orders], ["Average paid order", formatCurrency(avgOrder)]]} /></div></>}
  </div>;
}

function DataSection({ title, eyebrow, description, search, setSearch, children }) { return <section><PageHeader eyebrow={eyebrow} title={title} description={description} /><div className="toolbar-panel"><SearchInput value={search} onChange={setSearch} placeholder={`Search ${title.toLowerCase()}…`} /></div><div className="panel table-panel">{children}</div></section>; }
function Directory({ title, eyebrow, rows, columns, render, search, setSearch, icon: Icon }) { const q = search.toLowerCase(); const filtered = rows.filter((r) => render(r).join(" ").toLowerCase().includes(q)); return <section><PageHeader eyebrow={eyebrow} title={title} description={`Live records from the FarmLink ${title.toLowerCase()} network.`} /><div className="toolbar-panel"><SearchInput value={search} onChange={setSearch} placeholder={`Search ${title.toLowerCase()}…`} /></div><div className="panel table-panel"><div className="table-wrap"><table><thead><tr>{columns.map((c) => <th key={c}>{c}</th>)}</tr></thead><tbody>{filtered.map((row) => <tr key={row.id}>{render(row).map((cell, i) => <td key={i}>{cell}</td>)}</tr>)}</tbody></table></div>{filtered.length === 0 && <EmptyState icon={Icon} title={`No ${title.toLowerCase()} found`} description="Try a different search term." />}</div></section>; }
function MetricPanel({ title, items }) { return <section className="panel metric-panel"><div className="eyebrow">Summary</div><h3>{title}</h3><div className="metric-list">{items.map(([label, value]) => <div key={label}><span>{label}</span><strong>{value}</strong></div>)}</div></section>; }

