import { useEffect, useState } from "react";
import { api } from "../api.js";
import Msg from "../components/Msg.jsx";
import OrderSummary from "../components/OrderSummary.jsx";

export default function Admin() {
  const [stats, setStats] = useState(null);
  const [orders, setOrders] = useState([]);
  const [users, setUsers] = useState([]);
  const [error, setError] = useState("");

  useEffect(() => {
    Promise.all([api("/admin/analytics"), api("/admin/orders"), api("/admin/users")])
      .then(([s, o, u]) => { setStats(s); setOrders(o); setUsers(u); })
      .catch((e) => setError(e.message));
  }, []);

  return (
    <>
      <Msg error={error} />
      {stats && (
        <div className="card"><h2>Platform analytics</h2>
          <div className="grid">{Object.entries(stats).map(([k, v]) => <p key={k}>{k.replace(/_/g, " ")}: <b>{v}</b></p>)}</div>
        </div>
      )}
      <div className="card"><h2>Users ({users.length})</h2>
        <table><tbody>{users.map((u) => <tr key={u.id}><td>{u.name}</td><td>{u.email}</td><td>{u.user_type}</td></tr>)}</tbody></table></div>
      <h2>Orders</h2>
      {orders.map((o) => <div className="card" key={o.id}><OrderSummary o={o} /></div>)}
    </>
  );
}
