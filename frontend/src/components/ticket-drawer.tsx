"use client";

import React, { useCallback, useEffect, useState } from "react";
import {
  Download,
  FileText,
  History,
  Lock,
  Paperclip,
  RotateCcw,
  Send,
  UploadCloud,
  X,
} from "lucide-react";

import { PriorityPill, StatusPill } from "@/components/badges";
import { useApp } from "@/components/providers";
import { ApiError, apiRequest, formatBytes, formatDateTime } from "@/lib/api";
import type {
  TicketAttachment,
  TicketDetailPayload,
  TicketPriority,
  TicketStatus,
} from "@/lib/types";

const STATUS_OPTIONS: Array<{ value: TicketStatus; label: string }> = [
  { value: "new", label: "New" },
  { value: "acknowledged", label: "Acknowledged" },
  { value: "in_progress", label: "In Progress" },
  { value: "waiting_for_user", label: "Waiting for User" },
  { value: "fixed", label: "Fixed" },
  { value: "closed", label: "Closed" },
  { value: "rejected", label: "Rejected" },
  { value: "reopened", label: "Reopened" },
];

const PRIORITY_OPTIONS: Array<{ value: TicketPriority; label: string }> = [
  { value: "low", label: "Low" },
  { value: "medium", label: "Medium" },
  { value: "high", label: "High" },
  { value: "critical", label: "Critical" },
];

function AttachmentStrip({ attachments }: { attachments: TicketAttachment[] }) {
  if (!attachments.length) return null;
  return (
    <div className="flex flex-wrap gap-2 mt-2.5">
      {attachments.map((att) => (
        <div
          key={att.id}
          className="glass-subtle rounded-xl p-2 flex items-center gap-2.5 max-w-[260px]"
        >
          {att.is_image && att.preview_url ? (
            <a href={att.preview_url} target="_blank" rel="noopener noreferrer">
              <img
                src={att.preview_url}
                alt={att.original_filename}
                className="w-9 h-9 rounded-lg object-cover border border-white/50"
              />
            </a>
          ) : (
            <span className="w-9 h-9 rounded-lg bg-blue-500/10 text-blue-600 dark:text-blue-300 flex items-center justify-center shrink-0">
              <FileText className="w-4 h-4" />
            </span>
          )}
          <div className="min-w-0 flex-1">
            <div className="text-xs font-medium truncate" title={att.original_filename}>
              {att.original_filename}
            </div>
            <div className="text-[11px] text-slate-500 dark:text-slate-400">
              {formatBytes(att.file_size)}
            </div>
          </div>
          <a
            href={att.download_url}
            className="p-1.5 rounded-lg hover:bg-blue-500/15 text-blue-600 dark:text-blue-300"
            title="Download"
          >
            <Download className="w-3.5 h-3.5" />
          </a>
        </div>
      ))}
    </div>
  );
}

export function TicketDrawer({
  ticketNumber,
  mode,
  onClose,
  onUpdated,
}: {
  ticketNumber: string | null;
  mode: "customer" | "admin";
  onClose: () => void;
  onUpdated?: () => void;
}) {
  if (!ticketNumber) return null;
  return (
    <TicketDrawerContent
      key={ticketNumber}
      ticketNumber={ticketNumber}
      mode={mode}
      onClose={onClose}
      onUpdated={onUpdated}
    />
  );
}

function TicketDrawerContent({
  ticketNumber,
  mode,
  onClose,
  onUpdated,
}: {
  ticketNumber: string;
  mode: "customer" | "admin";
  onClose: () => void;
  onUpdated?: () => void;
}) {
  const { notify } = useApp();
  const [payload, setPayload] = useState<TicketDetailPayload | null>(null);
  const [loading, setLoading] = useState(true);
  const [replyBody, setReplyBody] = useState("");
  const [isInternal, setIsInternal] = useState(false);
  const [files, setFiles] = useState<File[]>([]);
  const [submittingReply, setSubmittingReply] = useState(false);
  const [statusVal, setStatusVal] = useState<TicketStatus>("new");
  const [priorityVal, setPriorityVal] = useState<TicketPriority>("medium");
  const [savingMeta, setSavingMeta] = useState(false);
  const [reopenOpen, setReopenOpen] = useState(false);
  const [reopenReason, setReopenReason] = useState("");
  const [reopening, setReopening] = useState(false);
  const [activeTab, setActiveTab] = useState<"discussion" | "history">("discussion");

  const basePath =
    mode === "admin"
      ? `/api/v1/admin/tickets/${ticketNumber}/`
      : `/api/v1/tickets/${ticketNumber}/`;

  const loadTicket = useCallback(async () => {
    try {
      const data = await apiRequest<TicketDetailPayload>(basePath);
      setPayload(data);
      setStatusVal(data.ticket.status);
      setPriorityVal(data.ticket.priority);
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "Failed to load ticket.", "error");
      onClose();
    } finally {
      setLoading(false);
    }
  }, [basePath, notify, onClose]);

  useEffect(() => {
    let active = true;
    apiRequest<TicketDetailPayload>(basePath)
      .then((data) => {
        if (!active) return;
        setPayload(data);
        setStatusVal(data.ticket.status);
        setPriorityVal(data.ticket.priority);
      })
      .catch((err) => {
        if (!active) return;
        notify(err instanceof ApiError ? err.message : "Failed to load ticket.", "error");
        onClose();
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [basePath, notify, onClose]);

  const handleFilePick = (picked: FileList | null) => {
    if (!picked) return;
    setFiles((prev) => [...prev, ...Array.from(picked)]);
  };

  const handleReplySubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!replyBody.trim()) return;
    setSubmittingReply(true);
    try {
      const formData = new FormData();
      formData.append("body", replyBody.trim());
      if (mode === "admin") {
        formData.append("is_internal", isInternal ? "true" : "false");
      }
      files.forEach((f) => formData.append("attachments", f));

      const endpoint =
        mode === "admin"
          ? `/api/v1/admin/tickets/${ticketNumber}/reply/`
          : `/api/v1/tickets/${ticketNumber}/reply/`;

      await apiRequest(endpoint, { method: "POST", body: formData });
      notify(
        mode === "admin" && isInternal
          ? "Internal note saved."
          : "Reply posted successfully.",
        "success"
      );
      setReplyBody("");
      setIsInternal(false);
      setFiles([]);
      await loadTicket();
      onUpdated?.();
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "Could not send reply.", "error");
    } finally {
      setSubmittingReply(false);
    }
  };

  const handleMetaUpdate = async (e: React.FormEvent) => {
    e.preventDefault();
    setSavingMeta(true);
    try {
      await apiRequest(`/api/v1/admin/tickets/${ticketNumber}/`, {
        method: "PATCH",
        body: JSON.stringify({ status: statusVal, priority: priorityVal }),
      });
      notify("Ticket status and priority updated.", "success");
      await loadTicket();
      onUpdated?.();
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "Update failed.", "error");
    } finally {
      setSavingMeta(false);
    }
  };

  const handleReopen = async () => {
    setReopening(true);
    try {
      await apiRequest(`/api/v1/tickets/${ticketNumber}/reopen/`, {
        method: "POST",
        body: JSON.stringify({ reason: reopenReason.trim() }),
      });
      notify(`Ticket ${ticketNumber} has been reopened.`, "success");
      setReopenOpen(false);
      setReopenReason("");
      await loadTicket();
      onUpdated?.();
    } catch (err) {
      notify(err instanceof ApiError ? err.message : "Unable to reopen ticket.", "error");
    } finally {
      setReopening(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex justify-end">
      <div
        className="fixed inset-0 bg-slate-950/35 backdrop-blur-sm"
        onClick={onClose}
      />
      <div className="relative w-full max-w-3xl h-full glass-panel rounded-l-3xl flex flex-col overflow-hidden shadow-2xl">
        {/* Drawer Header */}
        <div className="px-6 py-4 border-b border-white/40 dark:border-white/10 flex items-center justify-between gap-3">
          <div className="flex items-center gap-2.5 min-w-0">
            <span className="font-mono text-xs font-semibold px-2.5 py-1 rounded-full glass-subtle">
              {ticketNumber}
            </span>
            {payload && (
              <>
                <StatusPill status={payload.ticket.status} label={payload.ticket.status_display} />
                <PriorityPill priority={payload.ticket.priority} label={payload.ticket.priority_display} />
              </>
            )}
          </div>
          <button
            type="button"
            onClick={onClose}
            className="p-2 rounded-full glass-subtle hover:bg-white/80 dark:hover:bg-white/15 cursor-pointer"
            aria-label="Close drawer"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Drawer Body */}
        <div className="flex-1 overflow-y-auto p-6 space-y-6">
          {loading || !payload ? (
            <div className="py-20 flex items-center justify-center gap-3 text-sm text-slate-500">
              <div className="w-5 h-5 rounded-full border-2 border-blue-600 border-t-transparent animate-spin" />
              Loading ticket details...
            </div>
          ) : (
            <>
              <div>
                <div className="text-xs text-slate-500 dark:text-slate-400 mb-1">
                  {payload.ticket.application_name}
                  {payload.ticket.app_version ? ` v${payload.ticket.app_version}` : ""} &middot;{" "}
                  {payload.ticket.category_display} &middot; Created{" "}
                  {formatDateTime(payload.ticket.created_at)}
                </div>
                <h2 className="text-xl font-bold leading-snug">{payload.ticket.subject}</h2>
                {mode === "admin" && (
                  <div className="mt-2 text-xs text-slate-600 dark:text-slate-300">
                    Reporter: <span className="font-semibold">{payload.ticket.customer_name}</span> (
                    {payload.ticket.customer_email})
                    {payload.ticket.customer_company ? ` · ${payload.ticket.customer_company}` : ""}
                  </div>
                )}
              </div>

              {/* Admin Status / Priority Controls */}
              {mode === "admin" && (
                <form
                  onSubmit={handleMetaUpdate}
                  className="glass-subtle rounded-2xl p-4 grid grid-cols-1 sm:grid-cols-3 gap-3 items-end"
                >
                  <div>
                    <label className="block text-xs font-medium mb-1 text-slate-600 dark:text-slate-300">
                      Status
                    </label>
                    <select
                      value={statusVal}
                      onChange={(e) => setStatusVal(e.target.value as TicketStatus)}
                      className="w-full rounded-xl px-3 py-2 text-sm glass-input"
                    >
                      {STATUS_OPTIONS.map((opt) => (
                        <option key={opt.value} value={opt.value}>
                          {opt.label}
                        </option>
                      ))}
                    </select>
                  </div>
                  <div>
                    <label className="block text-xs font-medium mb-1 text-slate-600 dark:text-slate-300">
                      Priority
                    </label>
                    <select
                      value={priorityVal}
                      onChange={(e) => setPriorityVal(e.target.value as TicketPriority)}
                      className="w-full rounded-xl px-3 py-2 text-sm glass-input"
                    >
                      {PRIORITY_OPTIONS.map((opt) => (
                        <option key={opt.value} value={opt.value}>
                          {opt.label}
                        </option>
                      ))}
                    </select>
                  </div>
                  <button
                    type="submit"
                    disabled={savingMeta}
                    className="rounded-full bg-blue-600 hover:bg-blue-700 disabled:opacity-60 text-white text-sm font-medium px-4 py-2 transition-colors cursor-pointer"
                  >
                    {savingMeta ? "Saving..." : "Update Status"}
                  </button>
                </form>
              )}

              {/* Customer Reopen Banner */}
              {mode === "customer" && payload.ticket.can_reopen && (
                <div className="glass-subtle rounded-2xl p-4 flex flex-wrap items-center justify-between gap-3 border-amber-400/40">
                  <div className="text-sm">
                    <span className="font-semibold">Need further help?</span>{" "}
                    <span className="text-slate-600 dark:text-slate-300">
                      This ticket is {payload.ticket.status_display}. You can reopen it if the issue continues.
                    </span>
                  </div>
                  <button
                    type="button"
                    onClick={() => setReopenOpen((v) => !v)}
                    className="inline-flex items-center gap-1.5 rounded-full bg-amber-500 hover:bg-amber-600 text-white text-xs font-semibold px-4 py-2 cursor-pointer"
                  >
                    <RotateCcw className="w-3.5 h-3.5" />
                    Reopen Ticket
                  </button>
                </div>
              )}

              {reopenOpen && (
                <div className="glass-subtle rounded-2xl p-4 space-y-3">
                  <label className="block text-xs font-semibold">Reason for reopening (optional)</label>
                  <textarea
                    rows={2}
                    value={reopenReason}
                    onChange={(e) => setReopenReason(e.target.value)}
                    placeholder="Share why this ticket needs another look..."
                    className="w-full rounded-xl p-3 text-sm glass-input"
                  />
                  <div className="flex gap-2">
                    <button
                      type="button"
                      disabled={reopening}
                      onClick={handleReopen}
                      className="rounded-full bg-amber-500 hover:bg-amber-600 text-white text-xs font-semibold px-4 py-2 cursor-pointer"
                    >
                      {reopening ? "Reopening..." : "Confirm Reopen"}
                    </button>
                    <button
                      type="button"
                      onClick={() => setReopenOpen(false)}
                      className="rounded-full glass-subtle text-xs font-medium px-4 py-2 cursor-pointer"
                    >
                      Cancel
                    </button>
                  </div>
                </div>
              )}

              {/* Description & Expected / Actual */}
              <div className="glass-subtle rounded-2xl p-4 space-y-4">
                <div>
                  <div className="text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400 mb-1.5">
                    Description
                  </div>
                  <p className="text-sm whitespace-pre-wrap leading-relaxed">
                    {payload.ticket.description}
                  </p>
                </div>

                {(payload.ticket.expected_result || payload.ticket.actual_result) && (
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 pt-2 border-t border-white/40 dark:border-white/10">
                    {payload.ticket.expected_result && (
                      <div>
                        <div className="text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400 mb-1">
                          Expected Result
                        </div>
                        <p className="text-xs whitespace-pre-wrap text-slate-700 dark:text-slate-300">
                          {payload.ticket.expected_result}
                        </p>
                      </div>
                    )}
                    {payload.ticket.actual_result && (
                      <div>
                        <div className="text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400 mb-1">
                          Actual Result
                        </div>
                        <p className="text-xs whitespace-pre-wrap text-slate-700 dark:text-slate-300">
                          {payload.ticket.actual_result}
                        </p>
                      </div>
                    )}
                  </div>
                )}

                {payload.attachments.length > 0 && (
                  <div className="pt-2 border-t border-white/40 dark:border-white/10">
                    <div className="text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400 flex items-center gap-1.5">
                      <Paperclip className="w-3.5 h-3.5" />
                      Attachments ({payload.attachments.length})
                    </div>
                    <AttachmentStrip attachments={payload.attachments} />
                  </div>
                )}
              </div>

              {/* Tabs: Discussion / History */}
              <div className="flex gap-2">
                <button
                  type="button"
                  onClick={() => setActiveTab("discussion")}
                  className={`px-4 py-1.5 rounded-full text-xs font-semibold transition-all cursor-pointer ${
                    activeTab === "discussion"
                      ? "bg-blue-600 text-white shadow-sm"
                      : "glass-subtle text-slate-700 dark:text-slate-300"
                  }`}
                >
                  Discussion ({payload.comments.length})
                </button>
                <button
                  type="button"
                  onClick={() => setActiveTab("history")}
                  className={`px-4 py-1.5 rounded-full text-xs font-semibold inline-flex items-center gap-1.5 transition-all cursor-pointer ${
                    activeTab === "history"
                      ? "bg-blue-600 text-white shadow-sm"
                      : "glass-subtle text-slate-700 dark:text-slate-300"
                  }`}
                >
                  <History className="w-3.5 h-3.5" />
                  Audit Trail ({payload.history.length})
                </button>
              </div>

              {activeTab === "discussion" ? (
                <div className="space-y-4">
                  {payload.comments.length === 0 ? (
                    <div className="glass-subtle rounded-2xl p-6 text-center text-sm text-slate-500 dark:text-slate-400">
                      No messages yet.
                    </div>
                  ) : (
                    <div className="space-y-3">
                      {payload.comments.map((comment) => (
                        <div
                          key={comment.id}
                          className={`rounded-2xl p-4 border backdrop-blur-md ${
                            comment.is_internal
                              ? "bg-amber-500/10 border-amber-500/30"
                              : comment.author_is_admin
                              ? "bg-blue-500/10 border-blue-500/25"
                              : "glass-subtle"
                          }`}
                        >
                          <div className="flex flex-wrap items-center justify-between gap-2 mb-1.5">
                            <div className="flex items-center gap-2">
                              <span className="text-sm font-semibold">{comment.author_name}</span>
                              {comment.is_internal ? (
                                <span className="inline-flex items-center gap-1 text-[11px] font-semibold px-2 py-0.5 rounded-full bg-amber-500/20 text-amber-800 dark:text-amber-300">
                                  <Lock className="w-3 h-3" /> Private Note
                                </span>
                              ) : comment.author_is_admin ? (
                                <span className="text-[11px] font-semibold px-2 py-0.5 rounded-full bg-blue-600/20 text-blue-700 dark:text-blue-300">
                                  Administrator
                                </span>
                              ) : (
                                <span className="text-[11px] font-medium px-2 py-0.5 rounded-full glass-subtle">
                                  Customer
                                </span>
                              )}
                            </div>
                            <span className="text-xs text-slate-500 dark:text-slate-400">
                              {formatDateTime(comment.created_at)}
                            </span>
                          </div>
                          <p className="text-sm whitespace-pre-wrap leading-relaxed">{comment.body}</p>
                          <AttachmentStrip attachments={comment.attachments} />
                        </div>
                      ))}
                    </div>
                  )}

                  {(mode === "admin" || payload.ticket.is_open) && (
                    <form onSubmit={handleReplySubmit} className="glass-subtle rounded-2xl p-4 space-y-3">
                      <textarea
                        rows={3}
                        value={replyBody}
                        onChange={(e) => setReplyBody(e.target.value)}
                        placeholder={
                          mode === "admin"
                            ? "Write a public reply or toggle private internal note below..."
                            : "Write your reply..."
                        }
                        className="w-full rounded-xl p-3 text-sm glass-input"
                        required
                      />

                      <label className="flex items-center justify-center gap-2 rounded-xl border border-dashed border-slate-400/50 py-2.5 px-4 text-xs text-slate-600 dark:text-slate-300 hover:border-blue-500 cursor-pointer transition-colors">
                        <UploadCloud className="w-4 h-4 text-blue-600 dark:text-blue-400" />
                        <span>Attach PNG, JPG, PDF, TXT, LOG, or MP4 (max {payload.max_attachment_mb} MB)</span>
                        <input
                          type="file"
                          multiple
                          accept=".png,.jpg,.jpeg,.pdf,.txt,.log,.mp4"
                          className="hidden"
                          onChange={(e) => handleFilePick(e.target.files)}
                        />
                      </label>

                      {files.length > 0 && (
                        <div className="flex flex-wrap gap-2">
                          {files.map((file, idx) => (
                            <span
                              key={`${file.name}-${idx}`}
                              className="inline-flex items-center gap-1.5 text-xs px-2.5 py-1 rounded-full glass-panel"
                            >
                              <span className="truncate max-w-[180px]">{file.name}</span>
                              <button
                                type="button"
                                onClick={() => setFiles((prev) => prev.filter((_, i) => i !== idx))}
                                className="text-slate-400 hover:text-rose-500"
                              >
                                <X className="w-3 h-3" />
                              </button>
                            </span>
                          ))}
                        </div>
                      )}

                      <div className="flex flex-wrap items-center justify-between gap-3">
                        {mode === "admin" ? (
                          <label className="inline-flex items-center gap-2 text-xs font-medium cursor-pointer">
                            <input
                              type="checkbox"
                              checked={isInternal}
                              onChange={(e) => setIsInternal(e.target.checked)}
                              className="rounded accent-amber-500"
                            />
                            Private internal note (hidden from customer)
                          </label>
                        ) : (
                          <span />
                        )}

                        <button
                          type="submit"
                          disabled={submittingReply || !replyBody.trim()}
                          className="inline-flex items-center gap-2 rounded-full bg-blue-600 hover:bg-blue-700 disabled:opacity-60 text-white text-sm font-medium px-5 py-2 transition-colors cursor-pointer"
                        >
                          <Send className="w-3.5 h-3.5" />
                          {submittingReply
                            ? "Sending..."
                            : mode === "admin" && isInternal
                            ? "Save Note"
                            : "Send Reply"}
                        </button>
                      </div>
                    </form>
                  )}
                </div>
              ) : (
                <div className="glass-subtle rounded-2xl p-4 space-y-3">
                  {payload.history.map((item) => (
                    <div
                      key={item.id}
                      className="border-l-2 border-blue-500/40 pl-3.5 py-0.5 text-xs space-y-0.5"
                    >
                      <div className="font-semibold">{item.action_display}</div>
                      {item.description && (
                        <div className="text-slate-600 dark:text-slate-300">{item.description}</div>
                      )}
                      <div className="text-slate-400">
                        {item.actor_name} &middot; {formatDateTime(item.created_at)}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </>
          )}
        </div>
      </div>
    </div>
  );
}
