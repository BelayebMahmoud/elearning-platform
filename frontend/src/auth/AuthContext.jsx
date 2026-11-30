import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { api, tokens } from "../api/client";

const AuthContext = createContext(null);

export const HOME_BY_ROLE = { STUDENT: "/student", TUTOR: "/tutor", ADMIN: "/admin" };

export function AuthProvider({ children }) {
  const qc = useQueryClient();
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(Boolean(tokens.access));

  useEffect(() => {
    if (!tokens.access) return;
    api
      .get("/auth/me/")
      .then((r) => setUser(r.data))
      .catch(() => tokens.clear())
      .finally(() => setLoading(false));
  }, []);

  const logout = useCallback(() => {
    tokens.clear();
    setUser(null);
    qc.clear();
  }, [qc]);

  useEffect(() => {
    window.addEventListener("elearn:logout", logout);
    return () => window.removeEventListener("elearn:logout", logout);
  }, [logout]);

  const login = useCallback(async (username, password) => {
    const { data } = await api.post("/auth/token/", { username, password });
    tokens.set(data);
    setUser(data.user);
    return data.user;
  }, []);

  const value = useMemo(() => ({ user, setUser, loading, login, logout }), [user, loading, login, logout]);
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export const useAuth = () => useContext(AuthContext);
