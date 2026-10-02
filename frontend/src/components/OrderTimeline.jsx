import { Check, Circle, PackageCheck, Truck } from "lucide-react";

const steps = [
  { id: "matched", label: "Matched" },
  { id: "confirmed", label: "Confirmed" },
  { id: "shipped", label: "Shipped" },
  { id: "delivered", label: "Delivered" },
];

const rank = { matched: 1, confirmed: 2, shipped: 3, delivered: 4 };

export default function OrderTimeline({ status }) {
  const current = rank[status] || 0;
  return (
    <div className="timeline">
      {steps.map((step, index) => {
        const complete = current >= rank[step.id];
        const active = status === step.id;
        const Icon = step.id === "shipped" ? Truck : step.id === "delivered" ? PackageCheck : active || complete ? Check : Circle;
        return (
          <div className={`timeline-step ${complete ? "complete" : ""} ${active ? "active" : ""}`} key={step.id}>
            <div className="timeline-node"><Icon size={14} /></div>
            <span>{step.label}</span>
            {index < steps.length - 1 && <div className={`timeline-line ${current > rank[step.id] ? "complete" : ""}`} />}
          </div>
        );
      })}
    </div>
  );
}
