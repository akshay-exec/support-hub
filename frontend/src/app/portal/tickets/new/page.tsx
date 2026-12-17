"use client";

import React, { Suspense, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { ArrowLeft, Send, UploadCloud, X } from "lucide-react";

import { useApp } from "@/components/providers";
import { ApiError, apiRequest } from "@/lib/api";
import type { Application, TicketCategory, TicketPriority } from "@/lib/types";

function SubmitTicketForm() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const { platform, notify } = useApp();

  const [apps, setApps] = useState<Application[]>([]);
  const [loadingApps, setLoadingApps] = useState(true);
  const [applicationId, setApplicationId] = useState("");
  const [appVersion, setAppVersion] = useState("");
  const [category, setCategory] = useState<TicketCategory>("bug");
  const [priority, setPriority] = useState<TicketPriority>("medium");
  const [subject, setSubject] = useState("");
  const [description, setDescription] = useState("");
  const [expectedResult, setExpectedResult] = useState("");
  const [actualResult, setActualResult] = useState("");
  const [files, setFiles] = useState<File[]>([]);
  const [submitting, setSubmitting] = useState(false);
  const [errorMsg, setErrorMsg] = useState("");

  useEffect(() => {
    const preAppSlug = searchParams.get("app") || "";
    apiRequest<Application[]>("/api/v1/applications/")
      .then((list) => {
        setApps(list);
        if (preAppSlug) {
          const match = list.find((a) => a.slug === preAppSlug);
          if (match) {
            setApplicationId(String(match.id));
            setAppVersion(match.current_version);
          }
        }
      })
      .catch(() => {})
      .finally(() => setLoadingApps(false));
  }, [searchParams]);

  const handleAppChange = (newId: string) => {
    setApplicationId(newId);
    const found = apps.find((a) => String(a.id) === newId);
    if (found) {
      setAppVersion(found.current_version);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMsg("");
    setSubmitting(true);
    try {
      const formData = new FormData();
      formData.append("application", applicationId);
      formData.append("category", category);
      formData.append("priority", priority);
      formData.append("app_version", appVersion);
      formData.append("subject", subject);
      formData.append("description", description);
      formData.append("expected_result", expectedResult);
      formData.append("actual_result", actualResult);
      files.forEach((f) => formData.append("attachments", f));

      const created = await apiRequest<{ ticket_number: string }>("/api/v1/tickets/", {
        method: "POST",
        body: formData,
      });
      notify(`Ticket ${created.ticket_number} submitted successfully.`, "success");
      router.push("/portal/tickets");
    } catch (err) {
      const msg = err instanceof ApiError ? err.message : "Failed to submit ticket.";
      setErrorMsg(msg);
      notify(msg, "error");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="max-w-3xl mx-auto space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold">Submit a Support Ticket</h1>
          <p className="text-sm text-slate-600 dark:text-slate-300">
            Report a bug, error, or feature request with supporting screenshots or logs.
          </p>
        </div>
        <Link
          href="/portal/tickets"
          className="inline-flex items-center gap-1.5 rounded-full glass-subtle px-4 py-2 text-xs font-semibold"
        >
          <ArrowLeft className="w-3.5 h-3.5" /> My Tickets
        </Link>
      </div>

      {!loadingApps && apps.length === 0 ? (
        <div className="glass-panel rounded-3xl p-10 text-center space-y-2">
          <h2 className="font-bold text-base">No Active Applications Available</h2>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Please check back once the administrator activates supported applications.
          </p>
        </div>
      ) : (
        <form onSubmit={handleSubmit} className="glass-panel rounded-3xl p-6 sm:p-8 space-y-5">
          {errorMsg && (
            <div className="rounded-2xl bg-rose-500/15 border border-rose-500/30 text-rose-700 dark:text-rose-300 px-4 py-3 text-sm">
              {errorMsg}
            </div>
          )}

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold mb-1.5">Application *</label>
              <select
                required
                value={applicationId}
                onChange={(e) => handleAppChange(e.target.value)}
                className="w-full rounded-xl px-3.5 py-2.5 text-sm glass-input"
              >
                <option value="">Select an application...</option>
                {apps.map((app) => (
                  <option key={app.id} value={app.id}>
                    {app.name}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold mb-1.5">Application Version</label>
              <input
                value={appVersion}
                onChange={(e) => setAppVersion(e.target.value)}
                placeholder="e.g., 2.4.0"
                className="w-full rounded-xl px-3.5 py-2.5 text-sm glass-input"
              />
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold mb-1.5">Category *</label>
              <select
                value={category}
                onChange={(e) => setCategory(e.target.value as TicketCategory)}
                className="w-full rounded-xl px-3.5 py-2.5 text-sm glass-input"
              >
                <option value="bug">Bug</option>
                <option value="error">Error</option>
                <option value="feature_request">Feature Request</option>
                <option value="general_support">General Support</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold mb-1.5">Priority *</label>
              <select
                value={priority}
                onChange={(e) => setPriority(e.target.value as TicketPriority)}
                className="w-full rounded-xl px-3.5 py-2.5 text-sm glass-input"
              >
                <option value="low">Low</option>
                <option value="medium">Medium</option>
                <option value="high">High</option>
                <option value="critical">Critical</option>
              </select>
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold mb-1.5">Subject *</label>
            <input
              required
              value={subject}
              onChange={(e) => setSubject(e.target.value)}
              placeholder="Brief summary of the issue"
              className="w-full rounded-xl px-3.5 py-2.5 text-sm glass-input"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold mb-1.5">Detailed Description *</label>
            <textarea
              required
              rows={5}
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="Steps to reproduce, error messages, and context..."
              className="w-full rounded-xl p-3.5 text-sm glass-input"
            />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold mb-1.5">Expected Result</label>
              <textarea
                rows={3}
                value={expectedResult}
                onChange={(e) => setExpectedResult(e.target.value)}
                placeholder="Optional"
                className="w-full rounded-xl p-3.5 text-sm glass-input"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold mb-1.5">Actual Result</label>
              <textarea
                rows={3}
                value={actualResult}
                onChange={(e) => setActualResult(e.target.value)}
                placeholder="Optional"
                className="w-full rounded-xl p-3.5 text-sm glass-input"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold mb-1.5">Attachments (Optional)</label>
            <label className="flex flex-col items-center justify-center gap-1.5 rounded-2xl border border-dashed border-slate-400/50 py-6 px-4 text-center hover:border-blue-500 cursor-pointer transition-colors glass-subtle">
              <UploadCloud className="w-6 h-6 text-blue-600 dark:text-blue-400" />
              <span className="text-sm font-medium">Click to select files</span>
              <span className="text-xs text-slate-500 dark:text-slate-400">
                PNG, JPG, JPEG, PDF, TXT, LOG, MP4 (max {platform.max_attachment_size_mb} MB each)
              </span>
              <input
                type="file"
                multiple
                accept=".png,.jpg,.jpeg,.pdf,.txt,.log,.mp4"
                className="hidden"
                onChange={(e) => {
                  if (e.target.files) {
                    setFiles((prev) => [...prev, ...Array.from(e.target.files!)]);
                  }
                }}
              />
            </label>
            {files.length > 0 && (
              <div className="flex flex-wrap gap-2 mt-3">
                {files.map((file, idx) => (
                  <span
                    key={`${file.name}-${idx}`}
                    className="inline-flex items-center gap-1.5 text-xs px-3 py-1 rounded-full glass-subtle"
                  >
                    <span className="truncate max-w-[200px]">{file.name}</span>
                    <button
                      type="button"
                      onClick={() => setFiles((prev) => prev.filter((_, i) => i !== idx))}
                      className="text-slate-400 hover:text-rose-500"
                    >
                      <X className="w-3.5 h-3.5" />
                    </button>
                  </span>
                ))}
              </div>
            )}
          </div>

          <div className="flex items-center gap-3 pt-2">
            <button
              type="submit"
              disabled={submitting}
              className="inline-flex items-center gap-2 rounded-full bg-blue-600 hover:bg-blue-700 disabled:opacity-60 text-white text-sm font-semibold px-6 py-2.5 shadow-lg shadow-blue-600/25 cursor-pointer"
            >
              <Send className="w-4 h-4" />
              {submitting ? "Submitting..." : "Submit Ticket"}
            </button>
            <Link
              href="/portal/tickets"
              className="rounded-full glass-subtle text-sm font-medium px-5 py-2.5"
            >
              Cancel
            </Link>
          </div>
        </form>
      )}
    </div>
  );
}

export default function SubmitTicketPage() {
  return (
    <Suspense fallback={<div className="p-8 text-sm">Loading form...</div>}>
      <SubmitTicketForm />
    </Suspense>
  );
}
