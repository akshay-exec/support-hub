"use client";

import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { CheckCircle2, AlertTriangle, Info, X } from "lucide-react";

import { apiRequest, clearCachedCsrfToken } from "@/lib/api";
import type { AuthMeResponse, PlatformSummary, User } from "@/lib/types";

type ThemeMode = "light" | "dark";

interface ToastItem {
  id: number;
  type: "success" | "error" | "info";
  message: string;
}

interface AppContextValue {
  user: User | null;
  loading: boolean;
  unreadNotifications: number;
  pendingCustomers: number;
  platform: PlatformSummary;
  theme: ThemeMode;
  toggleTheme: () => void;
  refreshAuth: () => Promise<AuthMeResponse | null>;
  logout: () => Promise<void>;
  notify: (message: string, type?: ToastItem["type"]) => void;
}

const DEFAULT_PLATFORM: PlatformSummary = {
  platform_name: "Support Hub",
  max_attachment_size_mb: 25,
  require_customer_approval: null,
};

const AppContext = createContext<AppContextValue | undefined>(undefined);

export function AppProviders({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const [unreadNotifications, setUnreadNotifications] = useState(0);
  const [pendingCustomers, setPendingCustomers] = useState(0);
  const [platform, setPlatform] = useState<PlatformSummary>(DEFAULT_PLATFORM);
  const [theme, setTheme] = useState<ThemeMode>("light");
  const [toasts, setToasts] = useState<ToastItem[]>([]);

  useEffect(() => {
    let active = true;
    const saved = window.localStorage.getItem("sh-theme") as ThemeMode | null;
    const initial: ThemeMode =
      saved === "dark" || saved === "light"
        ? saved
        : window.matchMedia("(prefers-color-scheme: dark)").matches
        ? "dark"
        : "light";
    document.documentElement.classList.toggle("dark", initial === "dark");
    Promise.resolve().then(() => {
      if (active) setTheme(initial);
    });
    return () => {
      active = false;
    };
  }, []);

  const toggleTheme = useCallback(() => {
    setTheme((prev) => {
      const next: ThemeMode = prev === "light" ? "dark" : "light";
      document.documentElement.classList.toggle("dark", next === "dark");
      window.localStorage.setItem("sh-theme", next);
      return next;
    });
  }, []);

  const notify = useCallback((message: string, type: ToastItem["type"] = "info") => {
    const id = Date.now() + Math.floor(Math.random() * 1000);
    setToasts((prev) => [...prev, { id, type, message }]);
    window.setTimeout(() => {
      setToasts((prev) => prev.filter((item) => item.id !== id));
    }, 4200);
  }, []);

  const refreshAuth = useCallback(async (): Promise<AuthMeResponse | null> => {
    try {
      const data = await apiRequest<AuthMeResponse>("/api/v1/auth/me/");
      setUser(data.user);
      setUnreadNotifications(data.unread_notifications_count || 0);
      setPendingCustomers(data.pending_customers_count || 0);
      setPlatform(data.platform || DEFAULT_PLATFORM);
      return data;
    } catch {
      setUser(null);
      setUnreadNotifications(0);
      setPendingCustomers(0);
      return null;
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    let active = true;
    const controller = new AbortController();
    const timer = window.setTimeout(() => controller.abort(), 6000);
    apiRequest<AuthMeResponse>("/api/v1/auth/me/", { signal: controller.signal })
      .then((data) => {
        if (!active) return;
        setUser(data.user);
        setUnreadNotifications(data.unread_notifications_count || 0);
        setPendingCustomers(data.pending_customers_count || 0);
        setPlatform(data.platform || DEFAULT_PLATFORM);
      })
      .catch(() => {
        if (!active) return;
        setUser(null);
        setUnreadNotifications(0);
        setPendingCustomers(0);
      })
      .finally(() => {
        window.clearTimeout(timer);
        if (active) setLoading(false);
      });
    return () => {
      active = false;
      window.clearTimeout(timer);
      controller.abort();
    };
  }, []);

  const logout = useCallback(async () => {
    try {
      await apiRequest("/api/v1/auth/logout/", { method: "POST" });
    } catch {
      // ignore
    } finally {
      clearCachedCsrfToken();
      setUser(null);
      setUnreadNotifications(0);
      setPendingCustomers(0);
    }
  }, []);

  return (
    <AppContext.Provider
      value={{
        user,
        loading,
        unreadNotifications,
        pendingCustomers,
        platform,
        theme,
        toggleTheme,
        refreshAuth,
        logout,
        notify,
      }}
    >
      <div className="sh-aurora-bg" />
      {children}

      {/* Glassmorphic Toast Stack */}
      <div className="fixed bottom-5 right-5 z-50 flex flex-col gap-2.5 max-w-sm w-full pointer-events-none px-4 sm:px-0">
        {toasts.map((toast) => (
          <div
            key={toast.id}
            className="glass-panel pointer-events-auto rounded-2xl px-4 py-3 flex items-start gap-3 text-sm animate-in fade-in slide-in-from-bottom-2"
          >
            {toast.type === "success" && (
              <CheckCircle2 className="w-4 h-4 text-emerald-600 dark:text-emerald-400 shrink-0 mt-0.5" />
            )}
            {toast.type === "error" && (
              <AlertTriangle className="w-4 h-4 text-rose-600 dark:text-rose-400 shrink-0 mt-0.5" />
            )}
            {toast.type === "info" && (
              <Info className="w-4 h-4 text-blue-600 dark:text-blue-400 shrink-0 mt-0.5" />
            )}
            <span className="flex-1 text-slate-800 dark:text-slate-100 leading-snug">
              {toast.message}
            </span>
            <button
              type="button"
              onClick={() =>
                setToasts((prev) => prev.filter((item) => item.id !== toast.id))
              }
              className="text-slate-400 hover:text-slate-700 dark:hover:text-slate-200"
              aria-label="Dismiss"
            >
              <X className="w-4 h-4" />
            </button>
          </div>
        ))}
      </div>
    </AppContext.Provider>
  );
}

export function useApp() {
  const ctx = useContext(AppContext);
  if (!ctx) throw new Error("useApp must be used inside AppProviders");
  return ctx;
}
