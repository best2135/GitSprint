import { useEffect, useState, ReactNode } from "react";
import { User } from "@/types";
import { api } from "@/lib/api";
import { AuthContext } from "./auth-context";

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [token, setToken] = useState<string | null>(() => localStorage.getItem("token"));
  const [isLoading, setIsLoading] = useState<boolean>(true);

  useEffect(() => {
    async function loadUser() {
      if (!token) {
        setIsLoading(false);
        return;
      }
      try {
        const currentUser = await api.get<User>("/users/me");
        setUser(currentUser);
      } catch {
        localStorage.removeItem("token");
        setToken(null);
        setUser(null);
      } finally {
        setIsLoading(false);
      }
    }
    loadUser();
  }, [token]);

  const login = async (email: string, password: string) => {
    const formData = new FormData();
    formData.append("username", email);
    formData.append("password", password);

    const data = await api.post<{ access_token: string }>("/auth/login/access-token", formData);
    localStorage.setItem("token", data.access_token);
    setToken(data.access_token);

    const currentUser = await api.get<User>("/users/me");
    setUser(currentUser);
  };

  const register = async (email: string, password: string, fullName?: string) => {
    await api.post<User>("/auth/register", {
      email,
      password,
      full_name: fullName,
    });
    await login(email, password);
  };

  const logout = () => {
    localStorage.removeItem("token");
    setToken(null);
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, token, isLoading, login, register, logout }}>
      {children}
    </AuthContext.Provider>
  );
}
