import { useEffect, useState } from "react";
import { api } from "../api.js";
import { Button, ErrorState, LoadingState } from "./ui.jsx";

export function FarmerProfileView() {
  const [profile, setProfile] = useState(null);
  const [form, setForm] = useState({ farm_name: "", latitude: "", longitude: "" });
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    api("/farmers/profile").then((data) => { setProfile(data); setForm({ farm_name: data.farm_name || "", latitude: data.latitude ?? "", longitude: data.longitude ?? "" }); }).catch((e) => setError(e.message)).finally(() => setLoading(false));
  }, []);

  async function save(e) {
    e.preventDefault(); setSaving(true); setMessage(""); setError("");
    try { const data = await api("/farmers/profile", { method: "PUT", body: { farm_name: form.farm_name, latitude: Number(form.latitude), longitude: Number(form.longitude) } }); setProfile(data); setMessage("Farm profile updated."); }
    catch (err) { setError(err.message); }
    finally { setSaving(false); }
  }
  if (loading) return <LoadingState />;
  if (error && !profile) return <ErrorState message={error} />;
  return <form className="panel form-panel" onSubmit={save}><div className="panel-head"><div><h2>Farm profile</h2><p>Keep your operation details accurate for matching and route estimates.</p></div></div><div className="form-grid"><label>Farm name<input required value={form.farm_name} onChange={(e) => setForm({ ...form, farm_name: e.target.value })} /></label><label>Latitude<input required value={form.latitude} onChange={(e) => setForm({ ...form, latitude: e.target.value })} /></label><label>Longitude<input required value={form.longitude} onChange={(e) => setForm({ ...form, longitude: e.target.value })} /></label></div>{error && <div className="inline-error">{error}</div>}{message && <div className="inline-success">{message}</div>}<div><Button type="submit" loading={saving}>Save profile</Button></div></form>;
}

export function BuyerProfileView() {
  const [profile, setProfile] = useState(null);
  const [form, setForm] = useState({ business_name: "", latitude: "", longitude: "" });
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  useEffect(() => { api("/buyers/profile").then((data) => { setProfile(data); setForm({ business_name: data.business_name || "", latitude: data.latitude ?? "", longitude: data.longitude ?? "" }); }).catch((e) => setError(e.message)).finally(() => setLoading(false)); }, []);
  async function save(e) { e.preventDefault(); setSaving(true); setError(""); setMessage(""); try { const data = await api("/buyers/profile", { method: "PUT", body: { business_name: form.business_name, latitude: Number(form.latitude), longitude: Number(form.longitude) } }); setProfile(data); setMessage("Buyer profile updated."); } catch (e2) { setError(e2.message); } finally { setSaving(false); } }
  if (loading) return <LoadingState />;
  if (error && !profile) return <ErrorState message={error} />;
  return <form className="panel form-panel" onSubmit={save}><div className="panel-head"><div><h2>Business profile</h2><p>Accurate location helps FarmLink match you with nearby suppliers.</p></div></div><div className="form-grid"><label>Business name<input required value={form.business_name} onChange={(e) => setForm({ ...form, business_name: e.target.value })} /></label><label>Latitude<input required value={form.latitude} onChange={(e) => setForm({ ...form, latitude: e.target.value })} /></label><label>Longitude<input required value={form.longitude} onChange={(e) => setForm({ ...form, longitude: e.target.value })} /></label></div>{error && <div className="inline-error">{error}</div>}{message && <div className="inline-success">{message}</div>}<div><Button type="submit" loading={saving}>Save profile</Button></div></form>;
}
