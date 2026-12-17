"use client";

import React, { useEffect, useState } from "react";
import { Download } from "lucide-react";

import { GlassBarChart, GlassDonutChart, GlassTrendChart } from "@/components/charts";
import { useApp } from "@/components/providers";
import { ApiError, apiRequest } from "@/lib/api";
import type { AnalyticsPayload, Application } from "@/lib/types";

export default function AdminAnalyticsPage() {
  const { notify } = useApp();
  const [days, setDays] = useState("30");
  const [appSlug, setAppSlug] = useState("");
  const [apps, setApps] = useState<Application[]>([]);
  const [analytics, setAnalytics] = useState<AnalyticsPayload | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    apiRequest<Application[]>("/api/v1/admin/applications/")
      .then(setApps)
      .catch(() => {});
  }, []);

  useEffect(() => {
    let active = true;
    const params = new URLSearchParams({ days });
    if (appSlug) params.set("application", appSlug);
    apiRequest<AnalyticsPayload>(`/api/v1/admin/analytics/?${params.toString()}`)
      .then((res) => {
        if (active) setAnalytics(res);
      })
      .catch((err) => {
        if (active) {
          notify(err instanceof ApiError ? err.message : "Failed to load analytics.", "error");
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [days, appSlug, notify]);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Analytics &amp; Reports</h1>
          <p className="text-sm text-slate-600 dark:text-slate-300">
            Track submission trends, resolution speed, and per-application workload.
          </p>
        </div>
        <a
          href={`/dashboard/admin/tickets/export.csv${appSlug ? `?application=${encodeURIComponent(appSlug)}` : ""}`}
          className="inline-flex items-center gap-2 rounded-full glass-panel px-4 py-2 text-xs font-semibold hover:bg-white/80 dark:hover:bg-white/15"
        >
          <Download className="w-3.5 h-3.5" /> Export CSV
        </a>
      </div>

      <div className="glass-panel rounded-2xl p-4 grid grid-cols-1 sm:grid-cols-2 gap-3">
        <select
          value={days}
          onChange={(e) => setDays(e.target.value)}
          className="rounded-xl px-3.5 py-2 text-sm glass-input"
        >
          <option value="7">Last 7 days</option>
          <option value="30">Last 30 days</option>
          <option value="90">Last 90 days</option>
          <option value="365">Last 12 months</option>
          <option value="all">All time</option>
        </select>
        <select
          value={appSlug}
          onChange={(e) => setAppSlug(e.target.value)}
          className="rounded-xl px-3.5 py-2 text-sm glass-input"
        >
          <option value="">All applications</option>
          {apps.map((app) => (
            <option key={app.id} value={app.slug}>
              {app.name}
            </option>
          ))}
        </select>
      </div>

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {[
          { label: "Tickets in Range", value: analytics?.summary.total_tickets ?? "—" },
          { label: "Open", value: analytics?.summary.open_count ?? "—" },
          { label: "Fixed / Closed", value: analytics?.summary.resolved_count ?? "—" },
          {
            label: "Avg. Resolution Time",
            value:
              analytics && analytics.summary.avg_resolution_hours !== null
                ? `${analytics.summary.avg_resolution_hours}h`
                : "—",
          },
        ].map((card) => (
          <div key={card.label} className="glass-panel rounded-2xl p-5">
            <div className="text-xs text-slate-500 dark:text-slate-400">{card.label}</div>
            <div className="text-2xl font-bold mt-1 tabular-nums">
              {loading ? "—" : card.value}
            </div>
          </div>
        ))}
      </div>

      {analytics && (
        <>
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
            <div className="lg:col-span-7 glass-panel rounded-3xl p-6">
              <h2 className="font-bold text-base mb-4">Daily Ticket Volume</h2>
              <GlassTrendChart
                labels={analytics.charts.trend.labels}
                data={analytics.charts.trend.data}
              />
            </div>
            <div className="lg:col-span-5 glass-panel rounded-3xl p-6">
              <h2 className="font-bold text-base mb-4">By Status</h2>
              <GlassDonutChart
                labels={analytics.charts.status.labels}
                data={analytics.charts.status.data}
              />
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="glass-panel rounded-3xl p-6">
              <h2 className="font-bold text-base mb-4">By Priority</h2>
              <GlassBarChart
                labels={analytics.charts.priority.labels}
                data={analytics.charts.priority.data}
                colors={["#94a3b8", "#1a73e8", "#f9ab00", "#d93025"]}
              />
            </div>
            <div className="glass-panel rounded-3xl p-6">
              <h2 className="font-bold text-base mb-4">By Category</h2>
              <GlassBarChart
                labels={analytics.charts.category.labels}
                data={analytics.charts.category.data}
                colors={["#1a73e8", "#d93025", "#9334e6", "#1e8e3e"]}
              />
            </div>
          </div>

          <div className="glass-panel rounded-3xl overflow-hidden">
            <div className="px-6 py-4 border-b border-white/40 dark:border-white/10">
              <h2 className="font-bold text-base">Application Breakdown</h2>
            </div>
            {analytics.app_rows.length === 0 ? (
              <div className="p-8 text-center text-sm text-slate-500">No data in range.</div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left border-collapse">
                  <thead>
                    <tr className="text-[11px] uppercase tracking-wider text-slate-500 dark:text-slate-400 border-b border-white/40 dark:border-white/10">
                      <th className="py-3 px-6">Application</th>
                      <th className="py-3 px-4">Total</th>
                      <th className="py-3 px-4">Open</th>
                      <th className="py-3 px-6">Fixed / Closed</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-white/35 dark:divide-white/10 text-sm">
                    {analytics.app_rows.map((row) => (
                      <tr key={row.application__name}>
                        <td className="py-3 px-6 font-semibold">{row.application__name}</td>
                        <td className="py-3 px-4">{row.total}</td>
                        <td className="py-3 px-4 text-blue-600 dark:text-blue-400 font-medium">
                          {row.open_count}
                        </td>
                        <td className="py-3 px-6 text-emerald-600 dark:text-emerald-400 font-medium">
                          {row.resolved_count}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </>
      )}
    </div>
  );
}
