"use client";

import React, { useState } from "react";
import Link from "next/link";
import { MailCheck } from "lucide-react";

import { ApiError, apiRequest } from "@/lib/api";

export default function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [sent, setSent] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [errorMsg, setErrorMsg] = useState("");

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMsg("");
    setSubmitting(true);
    try {
      await apiRequest("/api/v1/auth/password-reset/", {
        method: "POST",
        body: JSON.stringify({ email }),
      });
      setSent(true);
    } catch (err) {
      setErrorMsg(err instanceof ApiError ? err.message : "Could not send reset email.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center p-4">
      <div className="w-full max-w-md glass-panel rounded-3xl p-8">
        {sent ? (
          <div className="text-center space-y-4">
            <div className="w-12 h-12 mx-auto rounded-2xl bg-blue-600/15 text-blue-600 dark:text-blue-300 flex items-center justify-center">
              <MailCheck className="w-6 h-6" />
            </div>
            <h1 className="text-xl font-bold">Check your inbox</h1>
            <p className="text-sm text-slate-600 dark:text-slate-300">
              If an account exists for <span className="font-semibold">{email}</span>, password reset instructions have been sent.
            </p>
            <Link
              href="/login"
              className="inline-flex justify-center w-full rounded-full bg-blue-600 hover:bg-blue-700 text-white text-sm font-semibold py-2.5"
            >
              Return to Sign In
            </Link>
          </div>
        ) : (
          <>
            <h1 className="text-2xl font-bold mb-1">Reset your password</h1>
            <p className="text-sm text-slate-500 dark:text-slate-400 mb-6">
              Enter your account email and we will send you a reset link.
            </p>
            {errorMsg && (
              <div className="mb-4 rounded-2xl bg-rose-500/15 border border-rose-500/30 text-rose-700 dark:text-rose-300 px-4 py-3 text-sm">
                {errorMsg}
              </div>
            )}
            <form onSubmit={handleSubmit} className="space-y-4">
              <div>
                <label className="block text-xs font-semibold mb-1.5">Email address</label>
                <input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="you@company.com"
                  className="w-full rounded-xl px-4 py-2.5 text-sm glass-input"
                />
              </div>
              <button
                type="submit"
                disabled={submitting}
                className="w-full rounded-full bg-blue-600 hover:bg-blue-700 text-white text-sm font-semibold py-3 cursor-pointer"
              >
                {submitting ? "Sending..." : "Send Reset Link"}
              </button>
            </form>
            <p className="text-center text-xs text-slate-500 mt-5">
              <Link href="/login" className="text-blue-600 dark:text-blue-400 font-medium hover:underline">
                Back to Sign In
              </Link>
            </p>
          </>
        )}
      </div>
    </div>
  );
}
