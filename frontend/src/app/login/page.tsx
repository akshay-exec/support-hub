"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Eye, EyeOff, LifeBuoy, Moon, ShieldCheck, Sparkles, Sun } from "lucide-react";

import { useApp } from "@/components/providers";
import { ApiError, apiRequest } from "@/lib/api";

export default function LoginPage() {
  const router = useRouter();
  const { user, loading, refreshAuth, platform, theme, toggleTheme, notify } = useApp();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [rememberMe, setRememberMe] = useState(true);
  const [showPassword, setShowPassword] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [errorMsg, setErrorMsg] = useState("");

  useEffect(() => {
    if (!loading && user) {
      router.replace(user.role === "admin" ? "/admin" : "/portal");
    }
  }, [loading, user, router]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMsg("");
    setSubmitting(true);
    try {
      const res = await apiRequest<{ user: { role: string } }>("/api/v1/auth/login/", {
        method: "POST",
        body: JSON.stringify({ email, password, remember_me: rememberMe }),
      });
      await refreshAuth();
      notify("Signed in successfully.", "success");
      router.replace(res.user.role === "admin" ? "/admin" : "/portal");
    } catch (err) {
      const msg = err instanceof ApiError ? err.message : "Sign in failed.";
      setErrorMsg(msg);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center p-4 sm:p-8 relative">
      <button
        type="button"
        onClick={toggleTheme}
        className="fixed top-5 right-5 p-2.5 rounded-full glass-panel cursor-pointer"
        aria-label="Toggle theme"
      >
        {theme === "light" ? <Moon className="w-4 h-4" /> : <Sun className="w-4 h-4 text-amber-300" />}
      </button>

      <div className="w-full max-w-5xl grid grid-cols-1 lg:grid-cols-12 gap-6 items-stretch">
        {/* Left Glass Brand Hero */}
        <div className="lg:col-span-6 glass-panel rounded-3xl p-8 sm:p-10 flex flex-col justify-between">
          <div>
            <div className="inline-flex items-center gap-2.5 px-3.5 py-1.5 rounded-full glass-subtle text-xs font-semibold mb-6">
              <LifeBuoy className="w-4 h-4 text-blue-600 dark:text-blue-400" />
              <span>{platform.platform_name}</span>
            </div>
            <h1 className="text-3xl sm:text-4xl font-bold tracking-tight leading-tight mb-4">
              Centralized Software Support &amp; Bug Tracking
            </h1>
            <p className="text-sm text-slate-600 dark:text-slate-300 leading-relaxed mb-8">
              Report issues, upload logs or screen recordings securely, and track resolutions across every application in one unified portal.
            </p>
            <div className="space-y-3 text-sm">
              <div className="glass-subtle rounded-2xl p-3.5 flex items-center gap-3">
                <Sparkles className="w-4 h-4 text-blue-600 dark:text-blue-400 shrink-0" />
                <span>Real-time ticket timeline with instant slide-over inspection</span>
              </div>
              <div className="glass-subtle rounded-2xl p-3.5 flex items-center gap-3">
                <ShieldCheck className="w-4 h-4 text-emerald-600 dark:text-emerald-400 shrink-0" />
                <span>Private owner-only attachment access &amp; encrypted sessions</span>
              </div>
            </div>
          </div>
          <div className="mt-8 text-xs text-slate-500 dark:text-slate-400">
            &copy; {new Date().getFullYear()} {platform.platform_name}
          </div>
        </div>

        {/* Right Glass Sign-In Card */}
        <div className="lg:col-span-6 glass-panel rounded-3xl p-8 sm:p-10 flex flex-col justify-center">
          <div className="mb-6">
            <h2 className="text-2xl font-bold mb-1">Welcome back</h2>
            <p className="text-sm text-slate-500 dark:text-slate-400">
              Sign in with your email and password to continue.
            </p>
          </div>

          {errorMsg && (
            <div className="mb-4 rounded-2xl bg-rose-500/15 border border-rose-500/30 text-rose-700 dark:text-rose-300 px-4 py-3 text-sm">
              {errorMsg}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="block text-xs font-semibold mb-1.5 text-slate-600 dark:text-slate-300">
                Email address
              </label>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@company.com"
                className="w-full rounded-xl px-4 py-2.5 text-sm glass-input"
              />
            </div>

            <div>
              <div className="flex items-center justify-between mb-1.5">
                <label className="text-xs font-semibold text-slate-600 dark:text-slate-300">
                  Password
                </label>
                <Link
                  href="/forgot-password"
                  className="text-xs font-medium text-blue-600 dark:text-blue-400 hover:underline"
                >
                  Forgot password?
                </Link>
              </div>
              <div className="relative">
                <input
                  type={showPassword ? "text" : "password"}
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="Enter your password"
                  className="w-full rounded-xl px-4 py-2.5 pr-11 text-sm glass-input"
                />
                <button
                  type="button"
                  onClick={() => setShowPassword((v) => !v)}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-700 dark:hover:text-slate-200 cursor-pointer"
                  aria-label="Toggle password"
                >
                  {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                </button>
              </div>
            </div>

            <label className="flex items-center gap-2 text-xs text-slate-600 dark:text-slate-300 cursor-pointer">
              <input
                type="checkbox"
                checked={rememberMe}
                onChange={(e) => setRememberMe(e.target.checked)}
                className="rounded accent-blue-600"
              />
              Keep me signed in
            </label>

            <button
              type="submit"
              disabled={submitting}
              className="w-full rounded-full bg-blue-600 hover:bg-blue-700 disabled:opacity-60 text-white font-semibold text-sm py-3 shadow-lg shadow-blue-600/25 transition-all cursor-pointer"
            >
              {submitting ? "Signing in..." : "Sign In"}
            </button>
          </form>

          <p className="text-center text-xs text-slate-500 dark:text-slate-400 mt-6">
            New customer?{" "}
            <Link href="/register" className="font-semibold text-blue-600 dark:text-blue-400 hover:underline">
              Create an account
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
}
