"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { Boxes, PlusCircle, Search } from "lucide-react";

import { apiRequest } from "@/lib/api";
import type { Application } from "@/lib/types";

export default function CustomerApplicationsPage() {
  const [apps, setApps] = useState<Application[]>([]);
  const [q, setQ] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    apiRequest<Application[]>(
      `/api/v1/applications/${q.trim() ? `?q=${encodeURIComponent(q.trim())}` : ""}`
    )
      .then((res) => {
        if (active) setApps(res);
      })
      .catch(() => {})
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [q]);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Supported Applications</h1>
          <p className="text-sm text-slate-600 dark:text-slate-300">
            Browse active software applications, current versions, and release notes.
          </p>
        </div>
        <div className="flex items-center gap-2 glass-input rounded-full px-4 py-2 w-full sm:w-72">
          <Search className="w-4 h-4 text-slate-400" />
          <input
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder="Search applications..."
            className="bg-transparent border-0 outline-none text-sm w-full"
          />
        </div>
      </div>

      {loading ? (
        <div className="glass-panel rounded-3xl p-12 text-center text-sm text-slate-500">
          Loading applications...
        </div>
      ) : apps.length === 0 ? (
        <div className="glass-panel rounded-3xl p-12 text-center space-y-2">
          <Boxes className="w-8 h-8 mx-auto text-slate-400" />
          <div className="font-semibold text-sm">No active applications available</div>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
          {apps.map((app) => (
            <div
              key={app.id}
              className="glass-panel rounded-3xl p-6 flex flex-col justify-between gap-4"
            >
              <div className="space-y-3">
                <div className="flex items-center gap-3">
                  {app.logo ? (
                    <img
                      src={app.logo}
                      alt={app.name}
                      className="w-11 h-11 rounded-2xl object-contain"
                    />
                  ) : (
                    <span className="w-11 h-11 rounded-2xl bg-blue-600/15 text-blue-700 dark:text-blue-300 font-bold text-lg flex items-center justify-center">
                      {app.name.slice(0, 1).toUpperCase()}
                    </span>
                  )}
                  <div>
                    <h2 className="font-bold text-base">{app.name}</h2>
                    <span className="text-xs px-2 py-0.5 rounded-full glass-subtle">
                      v{app.current_version}
                    </span>
                  </div>
                </div>
                <p className="text-xs text-slate-600 dark:text-slate-300 leading-relaxed">
                  {app.description || "No description provided."}
                </p>
                {app.release_info && (
                  <div className="glass-subtle rounded-2xl p-3 text-xs text-slate-600 dark:text-slate-300">
                    {app.release_info}
                  </div>
                )}
              </div>

              <div className="pt-3 border-t border-white/40 dark:border-white/10 flex items-center justify-between">
                <span className="text-xs font-medium text-emerald-600 dark:text-emerald-400">
                  Active
                </span>
                <Link
                  href={`/portal/tickets/new?app=${encodeURIComponent(app.slug)}`}
                  className="inline-flex items-center gap-1.5 rounded-full bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold px-4 py-1.5"
                >
                  <PlusCircle className="w-3.5 h-3.5" /> Report Issue
                </Link>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
