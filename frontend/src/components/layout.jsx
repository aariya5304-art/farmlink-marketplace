import { useState } from "react";
import {
  Link,
  useLocation,
  useNavigate,
} from "react-router-dom";

import {
  BarChart3,
  Bell,
  Boxes,
  ChevronRight,
  CircleDollarSign,
  ClipboardList,
  LayoutDashboard,
  Leaf,
  LogOut,
  Menu,
  PackageSearch,
  Search,
  Sparkles,
  Tractor,
  TrendingUp,
  UserRound,
  Users,
  X,
} from "lucide-react";

import { useAuth } from "../auth.jsx";

const groups = {
  buyer: [
    {
      to: "/buyer",
      label: "Overview",
      icon: LayoutDashboard,
      end: true,
    },
    {
      to: "/buyer/marketplace",
      label: "Marketplace",
      icon: PackageSearch,
    },
    {
      to: "/buyer/orders",
      label: "My Orders",
      icon: ClipboardList,
    },
    {
      to: "/buyer/demand",
      label: "Demand",
      icon: Sparkles,
    },
    {
      to: "/buyer/forecast",
      label: "Forecasts",
      icon: TrendingUp,
    },
    {
      to: "/buyer/profile",
      label: "Profile",
      icon: UserRound,
    },
  ],

  farmer: [
    {
      to: "/farmer",
      label: "Overview",
      icon: LayoutDashboard,
      end: true,
    },
    {
      to: "/farmer/profile",
      label: "My Farm",
      icon: Tractor,
    },
    {
      to: "/farmer/products",
      label: "Products",
      icon: Boxes,
    },
    {
      to: "/farmer/orders",
      label: "Orders",
      icon: ClipboardList,
    },
    {
      to: "/farmer/earnings",
      label: "Earnings",
      icon: CircleDollarSign,
    },
    {
      to: "/farmer/forecast",
      label: "Demand Forecast",
      icon: TrendingUp,
    },
  ],

  admin: [
    {
      to: "/admin",
      label: "Overview",
      icon: LayoutDashboard,
      end: true,
    },
    {
      to: "/admin/users",
      label: "Users",
      icon: Users,
    },
    {
      to: "/admin/farmers",
      label: "Farmers",
      icon: Tractor,
    },
    {
      to: "/admin/buyers",
      label: "Buyers",
      icon: UserRound,
    },
    {
      to: "/admin/products",
      label: "Products",
      icon: Boxes,
    },
    {
      to: "/admin/orders",
      label: "Orders",
      icon: ClipboardList,
    },
    {
      to: "/admin/analytics",
      label: "Analytics",
      icon: BarChart3,
    },
  ],
};

function initials(name = "FarmLink") {
  return name
    .split(" ")
    .map((part) => part[0])
    .slice(0, 2)
    .join("")
    .toUpperCase();
}

export function AppShell({ children }) {
  const { role, user, logout } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();

  const [mobileOpen, setMobileOpen] = useState(false);

  const links = groups[role] || [];

  const dashboardLabel =
    role === "buyer"
      ? "Buyer workspace"
      : role === "farmer"
        ? "Farm operations"
        : "Platform control";

  function goTo(path) {
    setMobileOpen(false);

    if (location.pathname !== path) {
      navigate(path);
    }
  }

  return (
    <div className="app-shell">
      <aside
        className={`sidebar ${
          mobileOpen ? "mobile-open" : ""
        }`}
      >
        <div className="brand-block">
          <Link
            to={`/${role}`}
            className="brand"
            onClick={() => setMobileOpen(false)}
          >
            <span className="brand-mark">
              <Leaf size={18} />
            </span>

            <span>
              <b>FarmLink</b>
              <small>Smart farm commerce</small>
            </span>
          </Link>

          <button
            type="button"
            className="icon-btn sidebar-close"
            onClick={() => setMobileOpen(false)}
            aria-label="Close navigation"
          >
            <X size={18} />
          </button>
        </div>

        <div className="sidebar-context">
          <span className="eyebrow">
            Workspace
          </span>

          <strong>{dashboardLabel}</strong>
        </div>

        <nav className="nav" aria-label="Main navigation">
          {links.map(
            ({
              to,
              label,
              icon: Icon,
              end,
            }) => {
              const isActive = end
                ? location.pathname === to
                : location.pathname === to ||
                  location.pathname.startsWith(
                    `${to}/`,
                  );

              return (
                <button
                  key={`${to}-${label}`}
                  type="button"
                  className={`nav-link ${
                    isActive ? "active" : ""
                  }`}
                  onClick={() => goTo(to)}
                  aria-current={
                    isActive
                      ? "page"
                      : undefined
                  }
                >
                  <Icon size={18} />

                  <span>{label}</span>

                  <ChevronRight
                    size={14}
                    className="nav-chevron"
                  />
                </button>
              );
            },
          )}
        </nav>

        <div className="sidebar-bottom">
          <div className="sidebar-tip">
            <Sparkles size={17} />

            <div>
              <strong>
                Smart commerce
              </strong>

              <span>
                Match closer farms with real
                demand.
              </span>
            </div>
          </div>

          <button
            type="button"
            className="logout-button"
            onClick={logout}
          >
            <LogOut size={17} />
            Log out
          </button>
        </div>
      </aside>

      <div className="main-shell">
        <header className="topbar">
          <button
            type="button"
            className="mobile-menu-btn icon-btn"
            onClick={() => setMobileOpen(true)}
            aria-label="Open navigation"
          >
            <Menu size={19} />
          </button>

          <div className="top-search">
            <Search size={17} />

            <span>
              Search FarmLink…
            </span>

            <kbd>Ctrl K</kbd>
          </div>

          <div className="top-actions">
            <button
              type="button"
              className="icon-btn notification-btn"
              aria-label="Notifications"
            >
              <Bell size={18} />

              <span className="notification-dot" />
            </button>

            <div className="profile-chip">
              <div className="avatar">
                {initials(
                  user?.name || role,
                )}
              </div>

              <div className="profile-copy">
                <strong>
                  {user?.name || "FarmLink"}
                </strong>

                <span>
                  {role}
                </span>
              </div>
            </div>
          </div>
        </header>

        <main className="content-shell">
          {children}
        </main>
      </div>
    </div>
  );
}