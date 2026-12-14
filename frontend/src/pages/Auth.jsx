import { useState } from "react";
import { Eye, EyeOff, Leaf, LockKeyhole, Mail, MapPin, Tractor, UsersRound } from "lucide-react";
import { useAuth } from "../auth.jsx";
import { Button, Select } from "../components/ui.jsx";

export default function Auth() {
  const { login, register } = useAuth();
  const [mode, setMode] = useState("login");
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [form, setForm] = useState({ email: "", password: "", name: "", user_type: "buyer", farm_name: "", latitude: "13.08", longitude: "80.27" });

  function set(key, value) { setForm((current) => ({ ...current, [key]: value })); }
  async function submit(e) {
    e.preventDefault(); setError(""); setLoading(true);
    try { if (mode === "login") await login(form.email, form.password, form.user_type); else await register(form); }
    catch (err) { setError(err.message); }
    finally { setLoading(false); }
  }

  const featureCards = [
    [Tractor, "Farm-direct supply", "Find nearby producers without the middleman maze."],
    [UsersRound, "Demand intelligence", "Turn real transactions into smarter planning signals."],
    [MapPin, "Route-aware commerce", "Price delivery with transparent distance and timing."],
  ];

  return (
    <div className="auth-page">
      <section className="auth-story">
        <div className="story-glow glow-a" /><div className="story-glow glow-b" />
        <div className="auth-brand"><div className="brand-mark large"><Leaf size={23} /></div><div><strong>FarmLink</strong><span>Smart farm commerce</span></div></div>
        <div className="story-copy"><span className="pill soft"><SparkleMini /> Built for modern agricultural trade</span><h1>Move produce with more <em>confidence.</em></h1><p>FarmLink connects buyers to nearby farms, matches real supply, prices delivery, and tracks the order from field to fulfillment.</p></div>
        <div className="feature-stack">{featureCards.map(([Icon, title, desc]) => <div className="story-feature" key={title}><div className="feature-icon"><Icon size={17} /></div><div><strong>{title}</strong><span>{desc}</span></div></div>)}</div>
        <div className="story-footer"><div className="mini-avatar-row"><span>A</span><span>F</span><span>R</span></div><span>One connected workflow for farms, buyers and platform operators.</span></div>
      </section>

      <section className="auth-panel-wrap">
        <form className="auth-card" onSubmit={submit}>
          <div className="auth-card-head"><div className="mobile-brand"><div className="brand-mark"><Leaf size={18} /></div><strong>FarmLink</strong></div><div className="eyebrow">{mode === "login" ? "Welcome back" : "Start a workspace"}</div><h2>{mode === "login" ? "Sign in to FarmLink" : "Create your account"}</h2><p>{mode === "login" ? "Use your FarmLink credentials to continue." : "Connect your operation to a smarter farm marketplace."}</p></div>
          {mode === "register" && <label className="field-label">Full name<input value={form.name} onChange={(e) => set("name", e.target.value)} required /></label>}
          <label className="field-label"><span>Email address</span><div className="input-with-icon"><Mail size={16} /><input type="email" value={form.email} onChange={(e) => set("email", e.target.value)} required placeholder="you@company.com" /></div></label>
          <label className="field-label"><span>Password</span><div className="input-with-icon"><LockKeyhole size={16} /><input type={showPassword ? "text" : "password"} value={form.password} onChange={(e) => set("password", e.target.value)} required minLength={8} placeholder="â€¢â€¢â€¢â€¢â€¢â€¢â€¢â€¢" /><button type="button" className="field-icon-btn" onClick={() => setShowPassword((v) => !v)} aria-label="Toggle password visibility">{showPassword ? <EyeOff size={17} /> : <Eye size={17} />}</button></div></label>
          {mode === "login" ? <label className="field-label"><span>Workspace role</span><Select value={form.user_type} onChange={(e) => set("user_type", e.target.value)}><option value="buyer">Buyer</option><option value="farmer">Farmer</option><option value="admin">Admin</option></Select></label> : <label className="field-label"><span>I am joining as</span><Select value={form.user_type} onChange={(e) => set("user_type", e.target.value)}><option value="buyer">Buyer</option><option value="farmer">Farmer</option></Select></label>}
          {mode === "register" && form.user_type === "farmer" && <div className="register-grid"><label className="field-label wide"><span>Farm name</span><input required value={form.farm_name} onChange={(e) => set("farm_name", e.target.value)} placeholder="Green Valley Farm" /></label><label className="field-label"><span>Latitude</span><input required value={form.latitude} onChange={(e) => set("latitude", e.target.value)} /></label><label className="field-label"><span>Longitude</span><input required value={form.longitude} onChange={(e) => set("longitude", e.target.value)} /></label></div>}
          {error && <div className="auth-error">{error}</div>}
          <Button type="submit" loading={loading}>{mode === "login" ? "Continue to workspace" : "Create workspace"}</Button>
          <button type="button" className="mode-switch" onClick={() => { setMode((v) => v === "login" ? "register" : "login"); setError(""); }}>{mode === "login" ? "Need an account? Create one" : "Already have an account? Sign in"}</button>
          <div className="auth-note"><LockKeyhole size={14} /> Your credentials are handled by the existing FarmLink authentication service.</div>
        </form>
      </section>
    </div>
  );
}

function SparkleMini() { return <Leaf size={13} />; }

