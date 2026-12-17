"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Hourglass, LifeBuoy } from "lucide-react";

import { useApp } from "@/components/providers";
import { ApiError, apiRequest } from "@/lib/api";

export default function RegisterPage() {
  const router = useRouter();
  const { refreshAuth, notify } = useApp();
  const [form, setForm] = useState({
    first_name: "",
    last_name: "",
    email: "",
    company_name: "",
    phone: "",
    password: "",
    confirm_password: "",
  });
  const [submitting, setSubmitting] = useState(false);
  const [errorMsg, setErrorMsg] = useState("");
  const [pendingEmail, setPendingEmail] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMsg("");
    if (form.password !== form.confirm_password) {
      setErrorMsg("Passwords do not match.");
      return;
    }

    setSubmitting(true);
    try {
      const res = await apiRequest<{ pending_approval: boolean }>("/api/v1/auth/register/", {
        method: "POST",
        body: JSON.stringify({
          first_name: form.first_name,
          last_name: form.last_name,
          email: form.email,
          company_name: form.company_name,
          phone: form.phone,
          password: form.password,
        }),
      });
      if (res.pending_approval) {
        setPendingEmail(form.email);
      } else {
        await refreshAuth();
        notify("Welcome to Support Hub!", "success");
        router.replace("/portal");
      }
    } catch (err) {
      setErrorMsg(err instanceof ApiError ? err.message : "Registration failed.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center p-4 sm:p-8">
      <div className="w-full max-w-lg glass-panel rounded-3xl p-8 sm:p-10">
        {pendingEmail ? (
          <div className="text-center py-4 space-y-4">
            <div className="w-14 h-14 mx-auto rounded-2xl bg-amber-500/15 text-amber-600 dark:text-amber-300 flex items-center justify-center">
              <Hourglass className="w-7 h-7" />
            </div>
            <h1 className="text-2xl font-bold">Registration Submitted</h1>
            <p className="text-sm text-slate-600 dark:text-slate-300">
              Your account for <span className="font-semibold">{pendingEmail}</span> is waiting for administrator approval. You can sign in as soon as it is accepted.
            </p>
            <Link
              href="/login"
              className="inline-flex justify-center w-full rounded-full bg-blue-600 hover:bg-blue-700 text-white font-semibold text-sm py-3"
            >
              Return to Sign In
            </Link>
          </div>
        ) : (
          <>
            <div className="flex items-center gap-2 text-xs font-semibold text-blue-600 dark:text-blue-400 mb-3">
              <LifeBuoy className="w-4 h-4" />
              <span>Support Hub Customer Portal</span>
            </div>
            <h1 className="text-2xl font-bold mb-1">Create customer account</h1>
            <p className="text-sm text-slate-500 dark:text-slate-400 mb-6">
              Submit issues, upload diagnostic files, and track fixes.
            </p>

            {errorMsg && (
              <div className="mb-4 rounded-2xl bg-rose-500/15 border border-rose-500/30 text-rose-700 dark:text-rose-300 px-4 py-3 text-sm">
                {errorMsg}
              </div>
            )}

            <form onSubmit={handleSubmit} className="space-y-4">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold mb-1">First name *</label>
                  <input
                    required
                    value={form.first_name}
                    onChange={(e) => setForm({ ...form, first_name: e.target.value })}
                    className="w-full rounded-xl px-3.5 py-2.5 text-sm glass-input"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold mb-1">Last name *</label>
                  <input
                    required
                    value={form.last_name}
                    onChange={(e) => setForm({ ...form, last_name: e.target.value })}
                    className="w-full rounded-xl px-3.5 py-2.5 text-sm glass-input"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold mb-1">Email address *</label>
                <input
                  type="email"
                  required
                  value={form.email}
                  onChange={(e) => setForm({ ...form, email: e.target.value })}
                  placeholder="you@company.com"
                  className="w-full rounded-xl px-3.5 py-2.5 text-sm glass-input"
                />
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold mb-1">Company</label>
                  <input
                    value={form.company_name}
                    onChange={(e) => setForm({ ...form, company_name: e.target.value })}
                    className="w-full rounded-xl px-3.5 py-2.5 text-sm glass-input"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold mb-1">Phone</label>
                  <input
                    value={form.phone}
                    onChange={(e) => setForm({ ...form, phone: e.target.value })}
                    className="w-full rounded-xl px-3.5 py-2.5 text-sm glass-input"
                  />
                </div>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold mb-1">Password *</label>
                  <input
                    type="password"
                    required
                    minLength={8}
                    value={form.password}
                    onChange={(e) => setForm({ ...form, password: e.target.value })}
                    className="w-full rounded-xl px-3.5 py-2.5 text-sm glass-input"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold mb-1">Confirm password *</label>
                  <input
                    type="password"
                    required
                    minLength={8}
                    value={form.confirm_password}
                    onChange={(e) => setForm({ ...form, confirm_password: e.target.value })}
                    className="w-full rounded-xl px-3.5 py-2.5 text-sm glass-input"
                  />
                </div>
              </div>

              <button
                type="submit"
                disabled={submitting}
                className="w-full rounded-full bg-blue-600 hover:bg-blue-700 disabled:opacity-60 text-white font-semibold text-sm py-3 shadow-lg shadow-blue-600/25 cursor-pointer"
              >
                {submitting ? "Creating account..." : "Create Account"}
              </button>
            </form>

            <p className="text-center text-xs text-slate-500 dark:text-slate-400 mt-5">
              Already registered?{" "}
              <Link href="/login" className="font-semibold text-blue-600 dark:text-blue-400 hover:underline">
                Sign in
              </Link>
            </p>
          </>
        )}
      </div>
    </div>
  );
}
