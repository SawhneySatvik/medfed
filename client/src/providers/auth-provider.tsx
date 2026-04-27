"use client";

import { useEffect } from "react";
import { useAuthStore } from "@/lib/stores/auth-store";
import { getMe } from "@/lib/api/auth";

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const { accessToken, setUser, setLoading, logout } = useAuthStore();

  useEffect(() => {
    async function hydrate() {
      if (!accessToken) {
        setLoading(false);
        return;
      }

      try {
        const user = await getMe();
        setUser(user);
      } catch {
        logout();
      } finally {
        setLoading(false);
      }
    }

    hydrate();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return <>{children}</>;
}
