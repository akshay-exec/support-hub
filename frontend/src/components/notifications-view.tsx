"use client";

import React, { useCallback, useEffect, useState } from "react";
import { BellOff, Check, CheckCheck, MailCheck } from "lucide-react";

import { useApp } from "@/components/providers";
import { TicketDrawer } from "@/components/ticket-drawer";
import { ApiError, apiRequest, formatDateTime } from "@/lib/api";
import type { NotificationItem, PaginatedResponse } from "@/lib/types";

export function NotificationsView({ mode }: { mode: "customer" | "admin" }) {
  const { unreadNotifications, refreshAuth, notify } = useApp();
  const [filterMode, setFilterMode] = useState<"all" | "unread">("all");
  const [items, setItems] = useState<NotificationItem[]>([]);
  const [totalCount, setTotalCount] = useState(0);
  const [loading, setLoading] = useState(true);
  const [activeTicket, setActiveTicket] = useState<string | null>(null);

  const loadNotifications = useCallback(async () => {
    try {
      const data = await apiRequest<PaginatedResponse<NotificationItem>>(
        `/api/v1/notifications/?filter=${filterMode}`
      );
      setItems(data.results);
      setTotalCount(data.count);
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "Could not load notifications.", "error");
    } finally {
      setLoading(false);
    }
  }, [filterMode, notify]);

  useEffect(() => {
    let active = true;
    apiRequest<PaginatedResponse<NotificationItem>>(
      `/api/v1/notifications/?filter=${filterMode}`
    )
      .then((data) => {
        if (!active) return;
        setItems(data.results);
        setTotalCount(data.count);
      })
      .catch((err) => {
        if (!active) return;
        notify(err instanceof ApiError ? err.message : "Could not load notifications.", "error");
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [filterMode, notify]);

  const markRead = async (id: number) => {
    try {
      await apiRequest(`/api/v1/notifications/${id}/read/`, { method: "POST" });
      await Promise.all([loadNotifications(), refreshAuth()]);
    } catch {
      // ignore
    }
  };

  const markAllRead = async () => {
    try {
      await apiRequest("/api/v1/notifications/mark-all-read/", { method: "POST" });
      notify("All notifications marked as read.", "success");
      await Promise.all([loadNotifications(), refreshAuth()]);
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "Failed to update notifications.", "error");
    }
  };

  const openTicket = async (item: NotificationItem) => {
    if (!item.is_read) {
      await markRead(item.id);
    }
    if (item.ticket_number) {
      setActiveTicket(item.ticket_number);
    }
  };

  return (
    <div className="space-y-6 w-full">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold">Notifications</h1>
          <p className="text-sm text-slate-600 dark:text-slate-300">
            Real-time updates for tickets, replies, and status changes.
          </p>
        </div>
        {unreadNotifications > 0 && (
          <button
            type="button"
            onClick={markAllRead}
            className="inline-flex items-center gap-1.5 rounded-full glass-panel px-4 py-2 text-xs font-semibold hover:bg-white/80 dark:hover:bg-white/15 cursor-pointer"
          >
            <CheckCheck className="w-4 h-4 text-blue-600 dark:text-blue-400" />
            Mark All Read
          </button>
        )}
      </div>

      <div className="glass-panel rounded-3xl overflow-hidden">
        <div className="px-5 py-3.5 border-b border-white/40 dark:border-white/10 flex items-center gap-2">
          <button
            type="button"
            onClick={() => setFilterMode("all")}
            className={`px-4 py-1.5 rounded-full text-xs font-semibold cursor-pointer ${
              filterMode === "all" ? "bg-blue-600 text-white" : "glass-subtle"
            }`}
          >
            All ({filterMode === "all" ? totalCount : "View"})
          </button>
          <button
            type="button"
            onClick={() => setFilterMode("unread")}
            className={`px-4 py-1.5 rounded-full text-xs font-semibold cursor-pointer ${
              filterMode === "unread" ? "bg-blue-600 text-white" : "glass-subtle"
            }`}
          >
            Unread ({unreadNotifications})
          </button>
        </div>

        {loading ? (
          <div className="p-12 text-center text-sm text-slate-500">Loading notifications...</div>
        ) : items.length === 0 ? (
          <div className="p-12 text-center space-y-2">
            <BellOff className="w-8 h-8 mx-auto text-slate-400" />
            <div className="font-semibold text-sm">
              {filterMode === "unread" ? "You're all caught up" : "No notifications yet"}
            </div>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Ticket updates and replies will appear here automatically.
            </p>
          </div>
        ) : (
          <div className="divide-y divide-white/40 dark:divide-white/10">
            {items.map((item) => (
              <div
                key={item.id}
                onClick={() => {
                  if (item.ticket_number) {
                    void openTicket(item);
                  }
                }}
                role={item.ticket_number ? "button" : undefined}
                tabIndex={item.ticket_number ? 0 : undefined}
                onKeyDown={(e) => {
                  if (item.ticket_number && (e.key === "Enter" || e.key === " ")) {
                    e.preventDefault();
                    void openTicket(item);
                  }
                }}
                className={`p-5 flex flex-wrap items-start justify-between gap-4 transition-colors ${
                  item.ticket_number ? "cursor-pointer" : ""
                } ${
                  !item.is_read
                    ? "bg-blue-500/10 hover:bg-blue-500/15"
                    : "hover:bg-white/40 dark:hover:bg-white/5"
                }`}
              >
                <div className="flex-1 min-w-0 space-y-1">
                  <div className="flex flex-wrap items-center gap-2 text-xs">
                    {!item.is_read && (
                      <span className="px-2 py-0.5 rounded-full bg-blue-600 text-white font-semibold text-[10px]">
                        New
                      </span>
                    )}
                    <span className="px-2.5 py-0.5 rounded-full glass-subtle font-medium">
                      {item.event_type_display}
                    </span>
                    {item.email_sent && (
                      <span className="inline-flex items-center gap-1 text-emerald-600 dark:text-emerald-400">
                        <MailCheck className="w-3.5 h-3.5" /> Emailed
                      </span>
                    )}
                    <span className="text-slate-500 dark:text-slate-400">
                      {formatDateTime(item.created_at)}
                    </span>
                  </div>
                  <h2 className="font-semibold text-sm">{item.title}</h2>
                  <p className="text-xs text-slate-600 dark:text-slate-300">{item.message}</p>
                </div>
                {!item.is_read && (
                  <div className="flex items-center shrink-0">
                    <button
                      type="button"
                      onClick={(e) => {
                        e.stopPropagation();
                        void markRead(item.id);
                      }}
                      className="p-2 rounded-full glass-subtle hover:bg-white/80 cursor-pointer"
                      title="Mark as read"
                    >
                      <Check className="w-3.5 h-3.5" />
                    </button>
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </div>

      <TicketDrawer
        ticketNumber={activeTicket}
        mode={mode}
        onClose={() => setActiveTicket(null)}
        onUpdated={() => {
          void loadNotifications();
          void refreshAuth();
        }}
      />
    </div>
  );
}
