import { useState } from "react";
import { AlertTriangle, ShieldAlert, Trash2 } from "lucide-react";
import { useNavigate } from "react-router-dom";
import { api } from "../api.js";
import { useAuth } from "../auth.jsx";
export default function AccountSettings() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [confirmation, setConfirmation] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const isAdmin = user?.user_type === "admin";
  async function closeAccount() {
    setError("");
    if (confirmation !== "DELETE") {
      setError("Type DELETE exactly to confirm.");
      return;
    }
    const confirmed = window.confirm(
      "Are you sure you want to close your FarmLink account?"
    );
    if (!confirmed) {
      return;
    }
    setLoading(true);
    try {
      const result = await api("/auth/account", {
        method: "DELETE",
      });
      localStorage.removeItem("token");
      localStorage.removeItem("role");
      logout();
      window.alert(
        result?.message ||
          "Your FarmLink account has been closed successfully."
      );
      navigate("/login", { replace: true });
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }
  if (isAdmin) {
    return (
      <section className="panel form-panel">
        <div className="panel-head">
          <div>
            <div className="eyebrow">Account security</div>
            <h2>Account settings</h2>
            <p>
              Administrator accounts are protected from self-deletion.
            </p>
          </div>
        </div>
        <div className="inline-error">
          <ShieldAlert size={16} />
          Admin accounts cannot be deleted from the application.
        </div>
      </section>
    );
  }
  return (
    <section className="panel form-panel">
      <div className="panel-head">
        <div>
          <div className="eyebrow">Account security</div>
          <h2>Close account</h2>
          <p>
            Permanently remove your account when possible. Farmer accounts
            with order history are safely deactivated instead.
          </p>
        </div>
      </div>
      <div
        style={{
          border: "1px solid #f0caca",
          background: "#fff7f7",
          borderRadius: "16px",
          padding: "22px",
        }}
      >
        <div
          style={{
            display: "flex",
            gap: "14px",
            alignItems: "flex-start",
          }}
        >
          <div
            style={{
              width: "42px",
              height: "42px",
              minWidth: "42px",
              borderRadius: "12px",
              display: "grid",
              placeItems: "center",
              background: "#fdeaea",
              color: "#c94a4a",
            }}
          >
            <Trash2 size={20} />
          </div>
          <div>
            <h3 style={{ margin: "0 0 8px" }}>
              Close my FarmLink account
            </h3>
            <p style={{ margin: "0 0 14px", color: "#6b756e" }}>
              This action will close your access to FarmLink.
            </p>
            <div
              style={{
                display: "flex",
                gap: "10px",
                alignItems: "flex-start",
                padding: "12px",
                marginBottom: "18px",
                borderRadius: "10px",
                background: "#fff",
                color: "#6b4b19",
                border: "1px solid #ead9b7",
              }}
            >
              <AlertTriangle size={17} />
              <span style={{ fontSize: "14px" }}>
                If you are a farmer with existing orders, your account will
                be <strong>deactivated</strong> instead of permanently
                deleted. Your historical orders and transaction records
                will remain preserved.
              </span>
            </div>
            <label className="field-label">
              <span>
                Type <strong>DELETE</strong> to confirm
              </span>
              <input
                value={confirmation}
                onChange={(e) => {
                  setConfirmation(e.target.value);
                  setError("");
                }}
                placeholder="DELETE"
                autoComplete="off"
                spellCheck="false"
              />
            </label>
            {error && (
              <div className="inline-error" style={{ marginTop: "12px" }}>
                {error}
              </div>
            )}
            <div className="form-actions" style={{ marginTop: "16px" }}>
              <button
                type="button"
                onClick={closeAccount}
                disabled={confirmation !== "DELETE" || loading}
                style={{
                  display: "inline-flex",
                  alignItems: "center",
                  gap: "8px",
                  border: "0",
                  borderRadius: "10px",
                  padding: "11px 16px",
                  background:
                    confirmation === "DELETE" && !loading
                      ? "#c94a4a"
                      : "#d9a6a6",
                  color: "#fff",
                  fontWeight: 700,
                  cursor:
                    confirmation === "DELETE" && !loading
                      ? "pointer"
                      : "not-allowed",
                }}
              >
                <Trash2 size={16} />
                {loading ? "Closing account…" : "Close my account"}
              </button>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
