import { createContext, useContext, useState } from "react";
import { api } from "./api.js";

const Ctx = createContext(null);
export const useAuth = () => useContext(Ctx);

export function AuthProvider({ children }) {
  const [role, setRole] = useState(localStorage.getItem("role"));

  async function login(email, password, chosenRole) {
    const res = await api("/auth/login", { method: "POST", body: { email, password } });
    localStorage.setItem("token", res.access_token);
    localStorage.setItem("role", chosenRole);
    setRole(chosenRole);
  }

  async function register({ email, password, name, user_type, farm_name, latitude, longitude }) {
    await api("/auth/register", { method: "POST", body: { email, password, name, user_type } });
    await login(email, password, user_type);
    if (user_type === "farmer") {
      await api("/farmers/profile", { method: "POST", body: { farm_name, latitude: Number(latitude), longitude: Number(longitude) } });
    }
  }

  function logout() {
    localStorage.removeItem("token"); localStorage.removeItem("role"); setRole(null);
  }

  return <Ctx.Provider value={{ role, login, register, logout }}>{children}</Ctx.Provider>;
}
