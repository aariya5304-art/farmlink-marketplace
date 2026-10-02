import { useState } from "react";
import {
  AlertCircle,
  ArrowRight,
  Check,
  ChevronDown,
  CircleHelp,
  Loader2,
  MapPin,
  Package,
  Search,
  Star,
  Truck,
} from "lucide-react";

export function PageHeader({ eyebrow, title, description, action }) {
  return (
    <div className="page-header">
      <div>
        {eyebrow && <div className="eyebrow">{eyebrow}</div>}
        <h1>{title}</h1>
        {description && <p className="page-description">{description}</p>}
      </div>
      {action && <div>{action}</div>}
    </div>
  );
}

export function StatCard({ icon: Icon, label, value, detail, tone = "green" }) {
  return (
    <div className={`stat-card tone-${tone}`}>
      <div className="stat-icon"><Icon size={18} strokeWidth={2.1} /></div>
      <div className="stat-content">
        <span>{label}</span>
        <strong>{value}</strong>
        {detail && <small>{detail}</small>}
      </div>
    </div>
  );
}

export function StatusBadge({ status }) {
  const text = String(status || "").replaceAll("_", " ");
  return <span className={`status-badge status-${String(status || "").toLowerCase()}`}>{text}</span>;
}

export function LoadingState({ label = "Loading your workspace…" }) {
  return (
    <div className="state-card state-loading">
      <Loader2 className="spin" size={24} />
      <div>
        <strong>{label}</strong>
        <span>Syncing with FarmLink services.</span>
      </div>
    </div>
  );
}

export function EmptyState({ icon: Icon = Package, title, description, action }) {
  return (
    <div className="state-card">
      <div className="state-icon"><Icon size={22} /></div>
      <div>
        <strong>{title}</strong>
        <span>{description}</span>
        {action && <div className="state-action">{action}</div>}
      </div>
    </div>
  );
}

export function ErrorState({ message, onRetry }) {
  return (
    <div className="state-card state-error">
      <div className="state-icon"><AlertCircle size={22} /></div>
      <div>
        <strong>Something went wrong</strong>
        <span>{message}</span>
        {onRetry && <button className="btn btn-secondary" onClick={onRetry}>Try again</button>}
      </div>
    </div>
  );
}

export function SearchInput({ value, onChange, placeholder = "Search…" }) {
  return (
    <div className="search-input">
      <Search size={17} />
      <input value={value} onChange={(e) => onChange(e.target.value)} placeholder={placeholder} />
    </div>
  );
}

export function Rating({ value }) {
  if (value == null) return <span className="muted-inline">Not rated</span>;
  const rounded = Math.round(Number(value));
  return (
    <span className="rating">
      <Star size={14} fill="currentColor" /> {Number(value).toFixed(1)}
      <span className="rating-stars">{"★".repeat(rounded)}{"☆".repeat(Math.max(0, 5 - rounded))}</span>
    </span>
  );
}

export function LocationPill({ value }) {
  return <span className="meta-pill"><MapPin size={13} />{value}</span>;
}

export function PaymentBadge({ mock }) {
  return mock
    ? <span className="meta-pill"><CircleHelp size={13} />Mock payment</span>
    : <span className="meta-pill success"><Check size={13} />Live payment</span>;
}

export function RouteMeta({ distance, minutes, mock }) {
  if (distance == null) return null;
  return (
    <div className="route-meta">
      <Truck size={14} /> {distance} km · {minutes} min {mock ? "· estimated route" : "· routed"}
    </div>
  );
}

export function SectionTitle({ title, action }) {
  return (
    <div className="section-title">
      <h2>{title}</h2>
      {action}
    </div>
  );
}

export function Modal({ open, title, children, onClose }) {
  if (!open) return null;
  return (
    <div className="modal-backdrop" onMouseDown={onClose}>
      <div className="modal" onMouseDown={(e) => e.stopPropagation()}>
        <div className="modal-head">
          <h3>{title}</h3>
          <button className="icon-btn" aria-label="Close" onClick={onClose}>×</button>
        </div>
        {children}
      </div>
    </div>
  );
}

export function Tabs({ items, active, onChange }) {
  return (
    <div className="tabbar">
      {items.map((item) => (
        <button key={item.id} className={active === item.id ? "tab active" : "tab"} onClick={() => onChange(item.id)}>
          {item.icon && <item.icon size={16} />}
          {item.label}
        </button>
      ))}
    </div>
  );
}

export function Select({ value, onChange, children, ...props }) {
  return (
    <div className="select-wrap">
      <select value={value} onChange={onChange} {...props}>{children}</select>
      <ChevronDown size={16} />
    </div>
  );
}

export function Button({ children, icon: Icon, loading, variant = "primary", ...props }) {
  return (
    <button className={`btn btn-${variant}`} disabled={props.disabled || loading} {...props}>
      {loading ? <Loader2 size={16} className="spin" /> : Icon ? <Icon size={16} /> : null}
      {children}
      {!loading && variant === "primary" && props.type !== "submit" && <ArrowRight size={15} className="btn-arrow" />}
    </button>
  );
}

export function formatCurrency(value) {
  if (value == null) return "—";
  return `₹${Number(value).toLocaleString("en-IN", { maximumFractionDigits: 2 })}`;
}
