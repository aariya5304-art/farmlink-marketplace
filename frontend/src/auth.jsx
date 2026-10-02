import { createContext, useContext, useEffect, useMemo, useState } from "react";
import { api } from "./api.js";

const Ctx = createContext(null);

export const useAuth = () => useContext(Ctx);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [hydrating, setHydrating] = useState(true);

  useEffect(() => {
    const token = localStorage.getItem("token");
    if (!token) {
      setHydrating(false);
      return;
    }
    api("/auth/me")
      .then((me) => {
        setUser(me);
        localStorage.setItem("role", me.user_type);
      })
      .catch(() => {
        localStorage.removeItem("token");
        localStorage.removeItem("role");
        setUser(null);
      })
      .finally(() => setHydrating(false));
  }, []);

  async function login(email, password) {
    const token = await api("/auth/login", {
      method: "POST",
      form: true,
      body: { username: email, password },
    });
    localStorage.setItem("token", token.access_token);
    const me = await api("/auth/me");
    localStorage.setItem("role", me.user_type);
    setUser(me);
    return me;
  }

  async function register(payload) {
    await api("/auth/register", {
      method: "POST",
      body: {
        email: payload.email,
        password: payload.password,
        name: payload.name,
        user_type: payload.user_type,
      },
    });
    const me = await login(payload.email, payload.password);
    if (payload.user_type === "farmer") {
      await api("/farmers/profile", {
        method: "POST",
        body: {
          farm_name: payload.farm_name,
          latitude: Number(payload.latitude),
          longitude: Number(payload.longitude),
        },
      });
    }
    return me;
  }

  function logout() {
    localStorage.removeItem("token");
    localStorage.removeItem("role");
    setUser(null);
  }

  const value = useMemo(
    () => ({ user, role: user?.user_type ?? null, hydrating, login, register, logout }),
    [user, hydrating],
  );

  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}
