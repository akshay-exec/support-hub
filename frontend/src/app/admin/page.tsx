"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { AlertCircle, Boxes, Inbox, UserPlus } from "lucide-react";

import { getTicketAttentionHighlight, PriorityPill, StatusPill } from "@/components/badges";
import { GlassBarChart, GlassDonutChart } from "@/components/charts";
import { useApp } from "@/components/providers";
import { TicketDrawer } from "@/components/ticket-drawer";
import { ApiError, apiRequest, formatDateTime } from "@/lib/api";
import type { ChartDataset, TicketSummary } from "@/lib/types";

interface AdminDashboardData {
  stats: {
    total_tickets: number;
    new_tickets: number;
    reopened_tickets: number;
    open_tickets: number;
    in_progress_tickets: number;
    waiting_tickets: number;
    fixed_tickets: number;
    closed_tickets: number;
    total_customers: number;
    pending_customers: number;
    total_applications: number;
    active_applications: number;
  };
  recent_tickets: TicketSummary[];
  charts: {
    status: ChartDataset;
    applications: ChartDataset;
  };
}

export default function AdminDashboardPage() {
  const { notify, refreshAuth } = useApp();
  const [data, setData] = useState<AdminDashboardData | null>(null);
  const [loading, setLoading] = useState(true);
  const [selectedTicket, setSelectedTicket] = useState<string | null>(null);

  const loadDashboard = useCallback(async () => {
    try {
      const res = await apiRequest<AdminDashboardData>("/api/v1/dashboard/admin/");
      setData(res);
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "Could not load admin dashboard.", "error");
    } finally {
      setLoading(false);
    }
  }, [notify]);

  useEffect(() => {
    let active = true;
    apiRequest<AdminDashboardData>("/api/v1/dashboard/admin/")
      .then((res) => {
        if (active) setData(res);
      })
      .catch((err) => {
        if (active) {
          notify(err instanceof ApiError ? err.message : "Could not load admin dashboard.", "error");
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [notify]);

  const stats = data?.stats;
  const customerReplyCount =
    data?.recent_tickets.filter((t) => t.attention_reason === "customer_activity").length ?? 0;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-bold">Administrator Dashboard</h1>
          <p className="text-sm text-slate-600 dark:text-slate-300">
            Centralized view of tickets, applications, and customer requests.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Link
            href="/admin/applications"
            className="inline-flex items-center gap-1.5 rounded-full glass-panel px-4 py-2 text-xs font-semibold hover:bg-white/80 dark:hover:bg-white/15"
          >
            <Boxes className="w-3.5 h-3.5" /> Applications
          </Link>
          <Link
            href="/admin/customers"
            className="inline-flex items-center gap-1.5 rounded-full glass-panel px-4 py-2 text-xs font-semibold hover:bg-white/80 dark:hover:bg-white/15"
          >
            <UserPlus className="w-3.5 h-3.5" /> Customers
          </Link>
          <Link
            href="/admin/tickets"
            className="inline-flex items-center gap-1.5 rounded-full bg-blue-600 hover:bg-blue-700 text-white px-4 py-2 text-xs font-semibold shadow-md shadow-blue-600/25"
          >
            <Inbox className="w-3.5 h-3.5" /> All Tickets
          </Link>
        </div>
      </div>

      {stats && stats.pending_customers > 0 && (
        <div className="glass-panel rounded-2xl p-4 border-amber-500/40 bg-amber-500/10 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2.5 text-sm">
            <AlertCircle className="w-5 h-5 text-amber-600 dark:text-amber-300 shrink-0" />
            <span>
              <strong>{stats.pending_customers}</strong> new customer registration
              {stats.pending_customers > 1 ? "s" : ""} waiting for your approval.
            </span>
          </div>
          <Link
            href="/admin/customers?status=pending"
            className="rounded-full bg-amber-500 hover:bg-amber-600 text-white text-xs font-semibold px-4 py-1.5"
          >
            Review Pending
          </Link>
        </div>
      )}

      {/* Two-Column Overview Layout: Left = Recent Tickets, Right = KPI Grid + Charts */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-6 items-start">
        {/* Left Column: Recent Tickets */}
        <div className="xl:col-span-8 glass-panel rounded-3xl overflow-hidden">
          <div className="px-6 py-4 border-b border-white/40 dark:border-white/10 flex flex-wrap items-center justify-between gap-2">
            <div className="flex flex-wrap items-center gap-2">
              <h2 className="font-bold text-base">Recent Tickets</h2>
              {stats && stats.new_tickets > 0 && (
                <span className="text-[11px] font-semibold px-2.5 py-0.5 rounded-full bg-blue-600 text-white">
                  {stats.new_tickets} New
                </span>
              )}
              {stats && stats.reopened_tickets > 0 && (
                <span className="text-[11px] font-semibold px-2.5 py-0.5 rounded-full bg-orange-500 text-white">
                  {stats.reopened_tickets} Reopened
                </span>
              )}
              {customerReplyCount > 0 && (
                <span className="text-[11px] font-semibold px-2.5 py-0.5 rounded-full bg-amber-500 text-white">
                  {customerReplyCount} Customer Reply
                </span>
              )}
            </div>
            <Link href="/admin/tickets" className="text-xs font-semibold text-blue-600 dark:text-blue-400 hover:underline">
              View all &rarr;
            </Link>
          </div>

          {!data?.recent_tickets.length ? (
            <div className="p-10 text-center text-sm text-slate-500">No tickets submitted yet.</div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left border-collapse">
                <thead>
                  <tr className="text-[11px] uppercase tracking-wider text-slate-500 dark:text-slate-400 border-b border-white/40 dark:border-white/10">
                    <th className="py-3 px-5">Ticket</th>
                    <th className="py-3 px-3">Customer</th>
                    <th className="py-3 px-3">Application</th>
                    <th className="py-3 px-3">Priority</th>
                    <th className="py-3 px-3">Status</th>
                    <th className="py-3 px-5 text-right">Created</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-white/35 dark:divide-white/10 text-sm">
                  {data.recent_tickets.map((t) => {
                    const hl = getTicketAttentionHighlight(t);
                    return (
                      <tr
                        key={t.id}
                        onClick={() => setSelectedTicket(t.ticket_number)}
                        className={`cursor-pointer transition-colors ${hl.rowClass}`}
                      >
                        <td className="py-3.5 px-5">
                          <div className="flex flex-wrap items-center gap-2">
                            {hl.active && (
                              <span
                                className={`w-2 h-2 rounded-full shrink-0 ${hl.dotClass}`}
                                title={hl.label}
                              />
                            )}
                            <span className="font-mono text-xs font-semibold text-blue-600 dark:text-blue-400">
                              {t.ticket_number}
                            </span>
                            {hl.pillText && (
                              <span
                                className={`inline-flex items-center px-2 py-0.5 rounded-full text-[10px] font-semibold border ${hl.pillClass}`}
                              >
                                {hl.pillText}
                              </span>
                            )}
                          </div>
                          <div className={`truncate max-w-[220px] ${hl.active ? "font-semibold" : "font-medium"}`}>
                            {t.subject}
                          </div>
                        </td>
                        <td className="py-3.5 px-3 text-xs">
                          <div className="font-semibold">{t.customer_name}</div>
                          <div className="text-slate-500 dark:text-slate-400 truncate max-w-[140px]">
                            {t.customer_email}
                          </div>
                        </td>
                        <td className="py-3.5 px-3 text-xs">{t.application_name}</td>
                        <td className="py-3.5 px-3">
                          <PriorityPill priority={t.priority} label={t.priority_display} />
                        </td>
                        <td className="py-3.5 px-3">
                          <StatusPill status={t.status} label={t.status_display} />
                        </td>
                        <td className="py-3.5 px-5 text-right text-xs text-slate-500 dark:text-slate-400 whitespace-nowrap">
                          {formatDateTime(t.created_at)}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </div>

        {/* Right Column: 2x4 KPI Grid + Stacked Charts */}
        <div className="xl:col-span-4 space-y-4">
          <div className="grid grid-cols-2 gap-3">
            {[
              { label: "Total Tickets", val: stats?.total_tickets, tone: "" },
              { label: "New Tickets", val: stats?.new_tickets, tone: "text-blue-600 dark:text-blue-400" },
              { label: "Open Tickets", val: stats?.open_tickets, tone: "text-cyan-700 dark:text-cyan-300" },
              { label: "In Progress", val: stats?.in_progress_tickets, tone: "text-amber-600 dark:text-amber-400" },
              { label: "Waiting for User", val: stats?.waiting_tickets, tone: "" },
              { label: "Fixed Tickets", val: stats?.fixed_tickets, tone: "text-emerald-600 dark:text-emerald-400" },
              { label: "Closed Tickets", val: stats?.closed_tickets, tone: "text-slate-600 dark:text-slate-300" },
              {
                label: "Customers / Apps",
                val: stats ? `${stats.total_customers} / ${stats.total_applications}` : undefined,
                tone: "",
              },
            ].map((card) => (
              <div key={card.label} className="glass-panel rounded-2xl p-4">
                <div className="text-xs font-medium text-slate-500 dark:text-slate-400">
                  {card.label}
                </div>
                <div className={`text-2xl font-bold mt-1 tabular-nums ${card.tone}`}>
                  {loading || card.val === undefined ? "—" : card.val}
                </div>
              </div>
            ))}
          </div>

          <div className="glass-panel rounded-3xl p-5">
            <div className="flex items-center justify-between mb-4">
              <h2 className="font-bold text-base">Tickets by Status (30d)</h2>
              <Link href="/admin/analytics" className="text-xs font-semibold text-blue-600 dark:text-blue-400 hover:underline">
                Full Analytics &rarr;
              </Link>
            </div>
            {data ? (
              <GlassDonutChart labels={data.charts.status.labels} data={data.charts.status.data} />
            ) : (
              <div className="h-44 flex items-center justify-center text-sm text-slate-400">Loading...</div>
            )}
          </div>

          <div className="glass-panel rounded-3xl p-5">
            <div className="flex items-center justify-between mb-4">
              <h2 className="font-bold text-base">Tickets by Application (30d)</h2>
              <Link href="/admin/analytics" className="text-xs font-semibold text-blue-600 dark:text-blue-400 hover:underline">
                Full Analytics &rarr;
              </Link>
            </div>
            {data ? (
              <GlassBarChart
                labels={data.charts.applications.labels}
                data={data.charts.applications.data}
              />
            ) : (
              <div className="h-44 flex items-center justify-center text-sm text-slate-400">Loading...</div>
            )}
          </div>
        </div>
      </div>

      <TicketDrawer
        ticketNumber={selectedTicket}
        mode="admin"
        onClose={() => setSelectedTicket(null)}
        onUpdated={() => {
          void loadDashboard();
          void refreshAuth();
        }}
      />
    </div>
  );
}
