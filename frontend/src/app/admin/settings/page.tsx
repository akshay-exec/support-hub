"use client";

import React, { useEffect, useState } from "react";

import { useApp } from "@/components/providers";
import { ApiError, apiRequest } from "@/lib/api";
import type { PlatformSettings } from "@/lib/types";

export default function AdminSettingsPage() {
  const { refreshAuth, notify } = useApp();
  const [form, setForm] = useState<PlatformSettings | null>(null);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    apiRequest<PlatformSettings>("/api/v1/admin/settings/")
      .then(setForm)
      .catch((err) =>
        notify(err instanceof ApiError ? err.message : "Failed to load settings.", "error")
      );
  }, [notify]);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!form) return;
    setSaving(true);
    try {
      const updated = await apiRequest<PlatformSettings>("/api/v1/admin/settings/", {
        method: "PATCH",
        body: JSON.stringify({
          platform_name: form.platform_name,
          support_email: form.support_email,
          allow_customer_registration: form.allow_customer_registration,
          require_customer_approval: form.require_customer_approval,
          max_attachment_size_mb: Number(form.max_attachment_size_mb),
          email_notifications_enabled: form.email_notifications_enabled,
        }),
      });
      setForm(updated);
      await refreshAuth();
      notify("Platform settings saved.", "success");
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "Failed to save settings.", "error");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="w-full max-w-4xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Platform Settings</h1>
        <p className="text-sm text-slate-600 dark:text-slate-300">
          Configure registration rules, upload limits, and SMTP notification delivery.
        </p>
      </div>

      {!form ? (
        <div className="glass-panel rounded-3xl p-10 text-center text-sm text-slate-500">
          Loading settings...
        </div>
      ) : (
        <form onSubmit={handleSave} className="glass-panel rounded-3xl p-6 sm:p-8 space-y-5">
          <div>
            <label className="block text-xs font-semibold mb-1.5">Platform Name *</label>
            <input
              required
              value={form.platform_name}
              onChange={(e) => setForm({ ...form, platform_name: e.target.value })}
              className="w-full rounded-xl px-4 py-2.5 text-sm glass-input"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold mb-1.5">Support Contact Email *</label>
            <input
              type="email"
              required
              value={form.support_email}
              onChange={(e) => setForm({ ...form, support_email: e.target.value })}
              className="w-full rounded-xl px-4 py-2.5 text-sm glass-input"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold mb-1.5">
              Max Attachment Size (MB) *
            </label>
            <input
              type="number"
              min={1}
              max={200}
              required
              value={form.max_attachment_size_mb}
              onChange={(e) =>
                setForm({ ...form, max_attachment_size_mb: Number(e.target.value) })
              }
              className="w-full rounded-xl px-4 py-2.5 text-sm glass-input"
            />
          </div>

          <div className="glass-subtle rounded-2xl p-4 space-y-3">
            <label className="flex items-center gap-2.5 text-sm cursor-pointer">
              <input
                type="checkbox"
                checked={form.allow_customer_registration}
                onChange={(e) =>
                  setForm({ ...form, allow_customer_registration: e.target.checked })
                }
                className="rounded accent-blue-600"
              />
              Allow new customers to self-register accounts
            </label>

            <label className="flex items-center gap-2.5 text-sm cursor-pointer">
              <input
                type="checkbox"
                checked={form.require_customer_approval}
                onChange={(e) =>
                  setForm({ ...form, require_customer_approval: e.target.checked })
                }
                className="rounded accent-blue-600"
              />
              Require administrator approval before newly registered customers can sign in
            </label>

            <label className="flex items-center gap-2.5 text-sm cursor-pointer">
              <input
                type="checkbox"
                checked={form.email_notifications_enabled}
                onChange={(e) =>
                  setForm({ ...form, email_notifications_enabled: e.target.checked })
                }
                className="rounded accent-blue-600"
              />
              Enable outgoing SMTP email notifications
            </label>
          </div>

          <button
            type="submit"
            disabled={saving}
            className="rounded-full bg-blue-600 hover:bg-blue-700 disabled:opacity-60 text-white text-sm font-semibold px-6 py-2.5 shadow-lg shadow-blue-600/25 cursor-pointer"
          >
            {saving ? "Saving..." : "Save Settings"}
          </button>
        </form>
      )}
    </div>
  );
}
