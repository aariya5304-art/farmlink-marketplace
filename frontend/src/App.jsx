import { Routes, Route, Navigate, Link } from "react-router-dom";
import { useAuth } from "./auth.jsx";
import Auth from "./pages/Auth.jsx";
import Buyer from "./pages/Buyer.jsx";
import Farmer from "./pages/Farmer.jsx";
import Admin from "./pages/Admin.jsx";

export default function App() {
  const { role, logout } = useAuth();
  const home = role ? `/${role}` : "/login";
  return (
    <>
      <header className="bar">
        <Link to={home} className="brand">🌾 Farm Marketplace</Link>
        {role && <span>{role} · <button className="link" onClick={logout}>Log out</button></span>}
      </header>
      <main>
        <Routes>
          <Route path="/login" element={<Auth />} />
          <Route path="/buyer" element={role === "buyer" ? <Buyer /> : <Navigate to="/login" />} />
          <Route path="/farmer" element={role === "farmer" ? <Farmer /> : <Navigate to="/login" />} />
          <Route path="/admin" element={role === "admin" ? <Admin /> : <Navigate to="/login" />} />
          <Route path="*" element={<Navigate to={home} />} />
        </Routes>
      </main>
    </>
  );
}
