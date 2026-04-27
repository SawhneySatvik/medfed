"use client";

import { create } from "zustand";
import { persist } from "zustand/middleware";
import type { User } from "@/lib/types";

interface AuthState {
  user: User | null;
  accessToken: string | null;
  refreshToken: string | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  role: "patient" | "doctor" | "admin" | "super_admin" | null;

  setAuth: (user: User, accessToken: string, refreshToken: string) => void;
  setAccessToken: (token: string) => void;
  setUser: (user: User) => void;
  setLoading: (loading: boolean) => void;
  logout: () => void;
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set) => ({
      user: null,
      accessToken: null,
      refreshToken: null,
      isAuthenticated: false,
      isLoading: true,
      role: null,

      setAuth: (user, accessToken, refreshToken) => {
        // Set cookie for middleware route protection
        if (typeof document !== "undefined") {
          document.cookie = `medflow-token=${accessToken}; path=/; max-age=${30 * 60}; SameSite=Lax`;
        }
        set({
          user,
          accessToken,
          refreshToken,
          isAuthenticated: true,
          isLoading: false,
          role: user.role,
        });
      },

      setAccessToken: (token) => {
        if (typeof document !== "undefined") {
          document.cookie = `medflow-token=${token}; path=/; max-age=${30 * 60}; SameSite=Lax`;
        }
        set({ accessToken: token });
      },

      setUser: (user) => set({ user, role: user.role }),

      setLoading: (loading) => set({ isLoading: loading }),

      logout: () => {
        if (typeof document !== "undefined") {
          document.cookie =
            "medflow-token=; path=/; expires=Thu, 01 Jan 1970 00:00:00 GMT";
        }
        set({
          user: null,
          accessToken: null,
          refreshToken: null,
          isAuthenticated: false,
          isLoading: false,
          role: null,
        });
      },
    }),
    {
      name: "medflow-auth",
      partialize: (state) => ({
        accessToken: state.accessToken,
        refreshToken: state.refreshToken,
        user: state.user,
        role: state.role,
        isAuthenticated: state.isAuthenticated,
      }),
    }
  )
);
