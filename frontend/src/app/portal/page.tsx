"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { Bell, Check, CheckCheck, Mail, PlusCircle } from "lucide-react";

import { useApp } from "@/components/providers";
import { TicketDrawer } from "@/components/ticket-drawer";
import { ApiError, apiRequest, formatDateTime } from "@/lib/api";
import type { NotificationItem, PaginatedResponse, TicketSummary } from "@/lib/types";

interface CustomerDashboardData {
  stats: {
    total_tickets: number;
    open_tickets: number;
    in_progress_tickets: number;
    resolved_tickets: number;
  };
  recent_tickets: TicketSummary[];
  recent_activity: Array<{
    id: number;
    ticket_number: string;
    action_display: string;
    description: string;
    created_at: string;
  }>;
}

export default function CustomerDashboardPage() {
  const { user, unreadNotifications, refreshAuth, notify } = useApp();
  const [data, setData] = useState<CustomerDashboardData | null>(null);
  const [loading, setLoading] = useState(true);
  const [notifications, setNotifications] = useState<NotificationItem[]>([]);
  const [notifLoading, setNotifLoading] = useState(true);
  const [notifFilter, setNotifFilter] = useState<"all" | "unread">("all");
  const [selectedTicket, setSelectedTicket] = useState<string | null>(null);

  const loadDashboard = useCallback(async () => {
    try {
      const res = await apiRequest<CustomerDashboardData>("/api/v1/dashboard/customer/");
      setData(res);
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "Could not load dashboard.", "error");
    } finally {
      setLoading(false);
    }
  }, [notify]);

  const loadNotifications = useCallback(async () => {
    try {
      const res = await apiRequest<PaginatedResponse<NotificationItem>>(
        `/api/v1/notifications/?filter=${notifFilter}`,
      );
      setNotifications(res.results);
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "Could not load notifications.", "error");
    } finally {
      setNotifLoading(false);
    }
  }, [notifFilter, notify]);

  useEffect(() => {
    let active = true;
    apiRequest<CustomerDashboardData>("/api/v1/dashboard/customer/")
      .then((res) => {
        if (active) setData(res);
      })
      .catch((err) => {
        if (active) {
          notify(err instanceof ApiError ? err.message : "Could not load dashboard.", "error");
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [notify]);

  useEffect(() => {
    let active = true;
    apiRequest<PaginatedResponse<NotificationItem>>(`/api/v1/notifications/?filter=${notifFilter}`)
      .then((res) => {
        if (active) setNotifications(res.results);
      })
      .catch((err) => {
        if (active) {
          notify(err instanceof ApiError ? err.message : "Could not load notifications.", "error");
        }
      })
      .finally(() => {
        if (active) setNotifLoading(false);
      });
    return () => {
      active = false;
    };
  }, [notifFilter, notify]);

  async function markNotificationRead(id: number) {
    try {
      await apiRequest(`/api/v1/notifications/${id}/read/`, { method: "POST" });
      setNotifications((prev) =>
        notifFilter === "unread"
          ? prev.filter((item) => item.id !== id)
          : prev.map((item) => (item.id === id ? { ...item, is_read: true } : item)),
      );
      await refreshAuth();
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "Could not update notification.", "error");
    }
  }

  async function markAllNotificationsRead() {
    try {
      await apiRequest("/api/v1/notifications/mark-all-read/", { method: "POST" });
      setNotifications((prev) =>
        notifFilter === "unread" ? [] : prev.map((item) => ({ ...item, is_read: true })),
      );
      await refreshAuth();
      notify("All notifications marked as read.", "success");
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "Could not mark all notifications as read.", "error");
    }
  }

  async function handleNotificationClick(item: NotificationItem) {
    if (!item.is_read) {
      void markNotificationRead(item.id);
    }
    if (item.ticket_number) {
      setSelectedTicket(item.ticket_number);
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-bold">
            Welcome back, {user?.first_name || user?.display_name}
          </h1>
          <p className="text-sm text-slate-600 dark:text-slate-300">
            Track your open issues, application fixes, and recent updates.
          </p>
        </div>
        <Link
          href="/portal/tickets/new"
          className="inline-flex items-center gap-2 rounded-full bg-blue-600 hover:bg-blue-700 text-white text-sm font-semibold px-5 py-2.5 shadow-lg shadow-blue-600/25 transition-all"
        >
          <PlusCircle className="w-4 h-4" />
          Submit New Ticket
        </Link>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {[
          { label: "Total Submitted", value: data?.stats.total_tickets ?? 0, tone: "text-slate-900 dark:text-white" },
          { label: "Open Tickets", value: data?.stats.open_tickets ?? 0, tone: "text-blue-600 dark:text-blue-400" },
          { label: "In Progress", value: data?.stats.in_progress_tickets ?? 0, tone: "text-amber-600 dark:text-amber-400" },
          { label: "Resolved Tickets", value: data?.stats.resolved_tickets ?? 0, tone: "text-emerald-600 dark:text-emerald-400" },
        ].map((card) => (
          <div key={card.label} className="glass-panel rounded-2xl p-5">
            <div className="text-xs font-medium text-slate-500 dark:text-slate-400">{card.label}</div>
            <div className={`text-3xl font-bold mt-1 tabular-nums ${card.tone}`}>
              {loading ? "—" : card.value}
            </div>
          </div>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Notifications */}
        <div className="lg:col-span-8 glass-panel rounded-3xl overflow-hidden flex flex-col">
          <div className="px-5 py-4 border-b border-white/40 dark:border-white/10 flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-2.5">
              <h2 className="font-bold text-base">Notifications</h2>
              {unreadNotifications > 0 && (
                <span className="rounded-full bg-blue-600 text-white text-[11px] font-bold px-2.5 py-0.5 tabular-nums">
                  {unreadNotifications} Unread
                </span>
              )}
            </div>

            <div className="flex flex-wrap items-center gap-2">
              <div className="inline-flex items-center gap-1 rounded-full glass-subtle p-1">
                <button
                  type="button"
                  onClick={() => {
                    if (notifFilter !== "all") {
                      setNotifLoading(true);
                      setNotifFilter("all");
                    }
                  }}
                  className={`rounded-full px-3 py-1 text-xs font-semibold transition-all cursor-pointer ${
                    notifFilter === "all"
                      ? "bg-blue-600 text-white shadow"
                      : "text-slate-600 dark:text-slate-300"
                  }`}
                >
                  All
                </button>
                <button
                  type="button"
                  onClick={() => {
                    if (notifFilter !== "unread") {
                      setNotifLoading(true);
                      setNotifFilter("unread");
                    }
                  }}
                  className={`rounded-full px-3 py-1 text-xs font-semibold transition-all cursor-pointer ${
                    notifFilter === "unread"
                      ? "bg-blue-600 text-white shadow"
                      : "text-slate-600 dark:text-slate-300"
                  }`}
                >
                  Unread
                </button>
              </div>

              {unreadNotifications > 0 && (
                <button
                  type="button"
                  onClick={() => void markAllNotificationsRead()}
                  className="inline-flex items-center gap-1 rounded-full glass-subtle px-3 py-1.5 text-xs font-semibold hover:bg-white/70 dark:hover:bg-white/15 cursor-pointer"
                >
                  <CheckCheck className="w-3.5 h-3.5" />
                  Mark All Read
                </button>
              )}

              <Link
                href="/portal/notifications"
                className="text-xs font-semibold text-blue-600 dark:text-blue-400 hover:underline pl-1"
              >
                View all &rarr;
              </Link>
            </div>
          </div>

          {notifLoading ? (
            <div className="p-10 text-center text-sm text-slate-500">Loading notifications...</div>
          ) : notifications.length === 0 ? (
            <div className="p-10 text-center space-y-2.5">
              <Bell className="w-8 h-8 mx-auto text-slate-400" />
              <div className="text-sm font-semibold">
                {notifFilter === "unread" ? "No unread notifications" : "No notifications yet"}
              </div>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Updates when an administrator replies or changes ticket status appear here.
              </p>
            </div>
          ) : (
            <div className="divide-y divide-white/40 dark:divide-white/10">
              {notifications.map((item) => (
                <div
                  key={item.id}
                  role={item.ticket_number ? "button" : undefined}
                  tabIndex={item.ticket_number ? 0 : undefined}
                  onClick={() => void handleNotificationClick(item)}
                  onKeyDown={(e) => {
                    if (item.ticket_number && (e.key === "Enter" || e.key === " ")) {
                      e.preventDefault();
                      void handleNotificationClick(item);
                    }
                  }}
                  className={`px-5 py-4 flex flex-wrap items-start justify-between gap-3 transition-colors ${
                    item.ticket_number ? "cursor-pointer hover:bg-white/45 dark:hover:bg-white/5" : ""
                  } ${!item.is_read ? "bg-blue-500/8 dark:bg-blue-400/10" : ""}`}
                >
                  <div className="min-w-0 flex-1 space-y-1">
                    <div className="flex flex-wrap items-center gap-2 text-xs">
                      {!item.is_read && <span className="w-2 h-2 rounded-full bg-blue-600" />}
                      <span className="rounded-full px-2.5 py-0.5 font-semibold glass-subtle">
                        {item.event_type_display}
                      </span>
                      {item.email_sent && (
                        <span className="inline-flex items-center gap-1 text-emerald-600 dark:text-emerald-400 font-medium">
                          <Mail className="w-3 h-3" /> Emailed
                        </span>
                      )}
                      <span className="text-slate-500 dark:text-slate-400">
                        {formatDateTime(item.created_at)}
                      </span>
                    </div>
                    <div className="text-sm font-bold">{item.title}</div>
                    <div className="text-xs text-slate-600 dark:text-slate-300 leading-relaxed">
                      {item.message}
                    </div>
                  </div>

                  {!item.is_read && (
                    <button
                      type="button"
                      onClick={(e) => {
                        e.stopPropagation();
                        void markNotificationRead(item.id);
                      }}
                      className="inline-flex items-center gap-1 rounded-full glass-subtle px-3 py-1.5 text-xs font-semibold hover:bg-white/70 dark:hover:bg-white/15 shrink-0 cursor-pointer"
                    >
                      <Check className="w-3.5 h-3.5" />
                      Mark read
                    </button>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Recent Activity */}
        <div className="lg:col-span-4 glass-panel rounded-3xl p-5 h-fit">
          <h2 className="font-bold text-base mb-4">Recent Activity</h2>
          {!data?.recent_activity.length ? (
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Activity on your tickets will appear here.
            </p>
          ) : (
            <div className="space-y-3">
              {data.recent_activity.map((item) => (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => setSelectedTicket(item.ticket_number)}
                  className="w-full text-left border-l-2 border-blue-500/40 pl-3 py-0.5 hover:border-blue-600 cursor-pointer"
                >
                  <div className="text-xs font-semibold">
                    <span className="text-blue-600 dark:text-blue-400">{item.ticket_number}</span>{" "}
                    &middot; {item.action_display}
                  </div>
                  {item.description && (
                    <div className="text-xs text-slate-600 dark:text-slate-300 line-clamp-2">
                      {item.description}
                    </div>
                  )}
                  <div className="text-[11px] text-slate-400 mt-0.5">
                    {formatDateTime(item.created_at)}
                  </div>
                </button>
              ))}
            </div>
          )}
        </div>
      </div>

      <TicketDrawer
        ticketNumber={selectedTicket}
        mode="customer"
        onClose={() => setSelectedTicket(null)}
        onUpdated={() => {
          void loadDashboard();
          void loadNotifications();
          void refreshAuth();
        }}
      />
    </div>
  );
}
