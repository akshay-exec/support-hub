"use client";

import React, { useCallback, useEffect, useState } from "react";
import { Boxes, Edit2, Plus, Search, X } from "lucide-react";

import { useApp } from "@/components/providers";
import { ApiError, apiRequest, formatDateTime } from "@/lib/api";
import type { Application } from "@/lib/types";

export default function AdminApplicationsPage() {
  const { notify } = useApp();
  const [apps, setApps] = useState<Application[]>([]);
  const [q, setQ] = useState("");
  const [statusFilter, setStatusFilter] = useState("all");
  const [loading, setLoading] = useState(true);

  const [modalOpen, setModalOpen] = useState(false);
  const [editingSlug, setEditingSlug] = useState<string | null>(null);
  const [formState, setFormState] = useState({
    name: "",
    slug: "",
    current_version: "1.0.0",
    description: "",
    release_info: "",
    is_active: true,
  });
  const [saving, setSaving] = useState(false);

  const loadApps = useCallback(async () => {
    setLoading(true);
    try {
      const params = new URLSearchParams({ status: statusFilter });
      if (q.trim()) params.set("q", q.trim());
      const res = await apiRequest<Application[]>(
        `/api/v1/admin/applications/?${params.toString()}`
      );
      setApps(res);
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "Failed to load applications.", "error");
    } finally {
      setLoading(false);
    }
  }, [q, statusFilter, notify]);

  useEffect(() => {
    const t = window.setTimeout(() => void loadApps(), 200);
    return () => window.clearTimeout(t);
  }, [loadApps]);

  const openCreateModal = () => {
    setEditingSlug(null);
    setFormState({
      name: "",
      slug: "",
      current_version: "1.0.0",
      description: "",
      release_info: "",
      is_active: true,
    });
    setModalOpen(true);
  };

  const openEditModal = (app: Application) => {
    setEditingSlug(app.slug);
    setFormState({
      name: app.name,
      slug: app.slug,
      current_version: app.current_version,
      description: app.description,
      release_info: app.release_info,
      is_active: app.is_active,
    });
    setModalOpen(true);
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      if (editingSlug) {
        await apiRequest(`/api/v1/admin/applications/${editingSlug}/`, {
          method: "PATCH",
          body: JSON.stringify(formState),
        });
        notify("Application updated.", "success");
      } else {
        await apiRequest("/api/v1/admin/applications/", {
          method: "POST",
          body: JSON.stringify(formState),
        });
        notify("Application created.", "success");
      }
      setModalOpen(false);
      await loadApps();
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "Save failed.", "error");
    } finally {
      setSaving(false);
    }
  };

  const handleToggle = async (app: Application) => {
    try {
      await apiRequest(`/api/v1/admin/applications/${app.slug}/toggle/`, {
        method: "POST",
      });
      notify(
        `${app.name} ${app.is_active ? "deactivated" : "activated"}.`,
        "success"
      );
      await loadApps();
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "Toggle failed.", "error");
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Applications</h1>
          <p className="text-sm text-slate-600 dark:text-slate-300">
            Register software applications, manage versions, and control customer visibility.
          </p>
        </div>
        <button
          type="button"
          onClick={openCreateModal}
          className="inline-flex items-center gap-2 rounded-full bg-blue-600 hover:bg-blue-700 text-white text-sm font-semibold px-5 py-2.5 shadow-lg shadow-blue-600/25 cursor-pointer"
        >
          <Plus className="w-4 h-4" /> Add Application
        </button>
      </div>

      <div className="glass-panel rounded-3xl overflow-hidden">
        <div className="p-4 border-b border-white/40 dark:border-white/10 grid grid-cols-1 sm:grid-cols-3 gap-3">
          <div className="flex items-center gap-2 glass-input rounded-xl px-3 py-2 sm:col-span-2">
            <Search className="w-4 h-4 text-slate-400" />
            <input
              value={q}
              onChange={(e) => setQ(e.target.value)}
              placeholder="Search applications..."
              className="bg-transparent border-0 outline-none text-sm w-full"
            />
          </div>
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="rounded-xl px-3 py-2 text-sm glass-input"
          >
            <option value="all">All statuses</option>
            <option value="active">Active only</option>
            <option value="inactive">Inactive only</option>
          </select>
        </div>

        {loading ? (
          <div className="p-12 text-center text-sm text-slate-500">Loading applications...</div>
        ) : apps.length === 0 ? (
          <div className="p-12 text-center space-y-2">
            <Boxes className="w-8 h-8 mx-auto text-slate-400" />
            <div className="font-semibold text-sm">No applications found</div>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="text-[11px] uppercase tracking-wider text-slate-500 dark:text-slate-400 border-b border-white/40 dark:border-white/10">
                  <th className="py-3.5 px-6">Application</th>
                  <th className="py-3.5 px-4">Version</th>
                  <th className="py-3.5 px-4">Tickets</th>
                  <th className="py-3.5 px-4">Status</th>
                  <th className="py-3.5 px-4">Created</th>
                  <th className="py-3.5 px-6 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-white/35 dark:divide-white/10 text-sm">
                {apps.map((app) => (
                  <tr key={app.id} className="hover:bg-white/35 dark:hover:bg-white/5">
                    <td className="py-3.5 px-6">
                      <div className="font-semibold">{app.name}</div>
                      <div className="text-xs font-mono text-slate-500 dark:text-slate-400">
                        {app.slug}
                      </div>
                    </td>
                    <td className="py-3.5 px-4">
                      <span className="text-xs px-2.5 py-0.5 rounded-full glass-subtle">
                        v{app.current_version}
                      </span>
                    </td>
                    <td className="py-3.5 px-4 text-xs">{app.ticket_count ?? 0}</td>
                    <td className="py-3.5 px-4">
                      {app.is_active ? (
                        <span className="text-xs px-2.5 py-0.5 rounded-full bg-emerald-500/15 text-emerald-700 dark:text-emerald-300 border border-emerald-500/25">
                          Active
                        </span>
                      ) : (
                        <span className="text-xs px-2.5 py-0.5 rounded-full bg-slate-500/15 text-slate-600 dark:text-slate-300">
                          Inactive
                        </span>
                      )}
                    </td>
                    <td className="py-3.5 px-4 text-xs text-slate-500 dark:text-slate-400">
                      {formatDateTime(app.created_at)}
                    </td>
                    <td className="py-3.5 px-6 text-right">
                      <div className="inline-flex gap-2">
                        <button
                          type="button"
                          onClick={() => openEditModal(app)}
                          className="inline-flex items-center gap-1 rounded-full glass-subtle px-3 py-1.5 text-xs font-medium hover:bg-white/80 cursor-pointer"
                        >
                          <Edit2 className="w-3 h-3" /> Edit
                        </button>
                        <button
                          type="button"
                          onClick={() => handleToggle(app)}
                          className={`rounded-full px-3 py-1.5 text-xs font-semibold cursor-pointer ${
                            app.is_active
                              ? "bg-amber-500/15 text-amber-800 dark:text-amber-300 hover:bg-amber-500/25"
                              : "bg-emerald-500/15 text-emerald-700 dark:text-emerald-300 hover:bg-emerald-500/25"
                          }`}
                        >
                          {app.is_active ? "Deactivate" : "Activate"}
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Add / Edit Glass Modal */}
      {modalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
          <div
            className="fixed inset-0 bg-slate-950/35 backdrop-blur-sm"
            onClick={() => setModalOpen(false)}
          />
          <form
            onSubmit={handleSave}
            className="relative w-full max-w-lg glass-panel rounded-3xl p-6 space-y-4 shadow-2xl"
          >
            <div className="flex items-center justify-between">
              <h2 className="text-lg font-bold">
                {editingSlug ? "Edit Application" : "Add Application"}
              </h2>
              <button
                type="button"
                onClick={() => setModalOpen(false)}
                className="p-1.5 rounded-full glass-subtle cursor-pointer"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
              <div className="sm:col-span-2">
                <label className="block text-xs font-semibold mb-1">Name *</label>
                <input
                  required
                  value={formState.name}
                  onChange={(e) => setFormState({ ...formState, name: e.target.value })}
                  className="w-full rounded-xl px-3 py-2 text-sm glass-input"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold mb-1">Version *</label>
                <input
                  required
                  value={formState.current_version}
                  onChange={(e) =>
                    setFormState({ ...formState, current_version: e.target.value })
                  }
                  className="w-full rounded-xl px-3 py-2 text-sm glass-input"
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold mb-1">Slug (optional)</label>
              <input
                value={formState.slug}
                onChange={(e) => setFormState({ ...formState, slug: e.target.value })}
                placeholder="Auto-generated if blank"
                className="w-full rounded-xl px-3 py-2 text-sm glass-input"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold mb-1">Description</label>
              <textarea
                rows={3}
                value={formState.description}
                onChange={(e) => setFormState({ ...formState, description: e.target.value })}
                className="w-full rounded-xl p-3 text-sm glass-input"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold mb-1">Release Information</label>
              <textarea
                rows={2}
                value={formState.release_info}
                onChange={(e) => setFormState({ ...formState, release_info: e.target.value })}
                className="w-full rounded-xl p-3 text-sm glass-input"
              />
            </div>

            <label className="flex items-center gap-2 text-sm cursor-pointer">
              <input
                type="checkbox"
                checked={formState.is_active}
                onChange={(e) => setFormState({ ...formState, is_active: e.target.checked })}
                className="rounded accent-blue-600"
              />
              Active (visible to customers)
            </label>

            <div className="flex justify-end gap-2 pt-2">
              <button
                type="button"
                onClick={() => setModalOpen(false)}
                className="rounded-full glass-subtle px-4 py-2 text-xs font-semibold cursor-pointer"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={saving}
                className="rounded-full bg-blue-600 hover:bg-blue-700 text-white px-5 py-2 text-xs font-semibold cursor-pointer"
              >
                {saving ? "Saving..." : "Save Application"}
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
