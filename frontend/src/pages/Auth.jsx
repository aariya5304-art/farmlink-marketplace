import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../auth.jsx";
import Msg from "../components/Msg.jsx";

export default function Auth() {
  const { login, register } = useAuth();
  const nav = useNavigate();
  const [mode, setMode] = useState("login");
  const [f, setF] = useState({ email: "", password: "", name: "", user_type: "buyer", farm_name: "", latitude: "13.08", longitude: "80.27" });
  const [error, setError] = useState("");
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value });

  async function submit(e) {
    e.preventDefault(); setError("");
    try {
      if (mode === "login") await login(f.email, f.password, f.user_type);
      else await register(f);
      nav(`/${f.user_type}`);
    } catch (err) { setError(err.message); }
  }

  return (
    <form className="card" onSubmit={submit} style={{ maxWidth: 420, margin: "0 auto" }}>
      <h2>{mode === "login" ? "Log in" : "Create account"}</h2>
      <label>I am a</label>
      <select value={f.user_type} onChange={set("user_type")}>
        <option value="buyer">Buyer</option><option value="farmer">Farmer</option>
        {mode === "login" && <option value="admin">Admin</option>}
      </select>
      {mode === "register" && <><label>Name</label><input required value={f.name} onChange={set("name")} /></>}
      <label>Email</label><input type="email" required value={f.email} onChange={set("email")} />
      <label>Password</label><input type="password" required value={f.password} onChange={set("password")} />
      {mode === "register" && f.user_type === "farmer" && (
        <>
          <label>Farm name</label><input required value={f.farm_name} onChange={set("farm_name")} />
          <div className="grid">
            <div><label>Latitude</label><input required value={f.latitude} onChange={set("latitude")} /></div>
            <div><label>Longitude</label><input required value={f.longitude} onChange={set("longitude")} /></div>
          </div>
        </>
      )}
      <Msg error={error} />
      <button type="submit">{mode === "login" ? "Log in" : "Register"}</button>
      <button type="button" className="secondary" onClick={() => setMode(mode === "login" ? "register" : "login")}>
        {mode === "login" ? "Need an account?" : "Have an account?"}
      </button>
      <p className="muted">Dev seed logins: buyer@freshmart.test / rajesh@greenvalley.test (password123)</p>
    </form>
  );
}
