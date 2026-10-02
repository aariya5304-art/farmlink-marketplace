import { Navigate, Route, Routes } from "react-router-dom";
import { useAuth } from "./auth.jsx";
import { AppShell } from "./components/layout.jsx";
import Auth from "./pages/Auth.jsx";
import Buyer from "./pages/Buyer.jsx";
import Farmer from "./pages/Farmer.jsx";
import Admin from "./pages/Admin.jsx";
import { BuyerProfileView, FarmerProfileView } from "./components/ProfileForms.jsx";
import Forecast from "./components/Forecast.jsx";

function RoleRoute({ allow, children }) {
  const { role, hydrating } = useAuth();
  if (hydrating) return null;
  return role === allow ? children : <Navigate to="/login" replace />;
}

function FarmerRouteView({ tab }) { return <Farmer initialTab={tab} />; }
function BuyerRouteView({ tab }) { return <Buyer initialTab={tab} />; }
function AdminRouteView({ tab }) { return <Admin initialTab={tab} />; }

export default function App() {
  const { role, hydrating } = useAuth();
  if (hydrating) return <div className="boot-screen"><div className="brand-mark"><span>🌾</span></div><strong>FarmLink</strong><span>Loading workspace…</span></div>;

  const home = role ? `/${role}` : "/login";
  return <Routes>
    <Route path="/login" element={role ? <Navigate to={home} replace /> : <Auth />} />

    <Route path="/buyer" element={<RoleRoute allow="buyer"><AppShell><BuyerRouteView tab="overview" /></AppShell></RoleRoute>} />
    <Route path="/buyer/marketplace" element={<RoleRoute allow="buyer"><AppShell><BuyerRouteView tab="marketplace" /></AppShell></RoleRoute>} />
    <Route path="/buyer/orders" element={<RoleRoute allow="buyer"><AppShell><BuyerRouteView tab="orders" /></AppShell></RoleRoute>} />
    <Route path="/buyer/demand" element={<RoleRoute allow="buyer"><AppShell><BuyerRouteView tab="demand" /></AppShell></RoleRoute>} />
    <Route path="/buyer/forecast" element={<RoleRoute allow="buyer"><AppShell><div className="page"><Forecast /></div></AppShell></RoleRoute>} />
    <Route path="/buyer/profile" element={<RoleRoute allow="buyer"><AppShell><div className="page"><BuyerProfileView /></div></AppShell></RoleRoute>} />

    <Route path="/farmer" element={<RoleRoute allow="farmer"><AppShell><FarmerRouteView tab="overview" /></AppShell></RoleRoute>} />
    <Route path="/farmer/products" element={<RoleRoute allow="farmer"><AppShell><FarmerRouteView tab="products" /></AppShell></RoleRoute>} />
    <Route path="/farmer/orders" element={<RoleRoute allow="farmer"><AppShell><FarmerRouteView tab="orders" /></AppShell></RoleRoute>} />
    <Route path="/farmer/earnings" element={<RoleRoute allow="farmer"><AppShell><FarmerRouteView tab="earnings" /></AppShell></RoleRoute>} />
    <Route path="/farmer/forecast" element={<RoleRoute allow="farmer"><AppShell><div className="page"><Forecast title="Farm demand outlook" /></div></AppShell></RoleRoute>} />
    <Route path="/farmer/profile" element={<RoleRoute allow="farmer"><AppShell><div className="page"><FarmerProfileView /></div></AppShell></RoleRoute>} />

    <Route path="/admin" element={<RoleRoute allow="admin"><AppShell><AdminRouteView tab="overview" /></AppShell></RoleRoute>} />
    <Route path="/admin/users" element={<RoleRoute allow="admin"><AppShell><AdminRouteView tab="users" /></AppShell></RoleRoute>} />
    <Route path="/admin/farmers" element={<RoleRoute allow="admin"><AppShell><AdminRouteView tab="farmers" /></AppShell></RoleRoute>} />
    <Route path="/admin/buyers" element={<RoleRoute allow="admin"><AppShell><AdminRouteView tab="buyers" /></AppShell></RoleRoute>} />
    <Route path="/admin/products" element={<RoleRoute allow="admin"><AppShell><AdminRouteView tab="products" /></AppShell></RoleRoute>} />
    <Route path="/admin/orders" element={<RoleRoute allow="admin"><AppShell><AdminRouteView tab="orders" /></AppShell></RoleRoute>} />
    <Route path="/admin/analytics" element={<RoleRoute allow="admin"><AppShell><AdminRouteView tab="analytics" /></AppShell></RoleRoute>} />

    <Route path="*" element={<Navigate to={home} replace />} />
  </Routes>;
}
