"use client";

import React from "react";

const GOOGLE_COLORS = [
  "#1a73e8",
  "#00acc1",
  "#f9ab00",
  "#64748b",
  "#1e8e3e",
  "#334155",
  "#d93025",
  "#fb923c",
];

export function GlassBarChart({
  labels,
  data,
  colors = GOOGLE_COLORS,
}: {
  labels: string[];
  data: number[];
  colors?: string[];
}) {
  const maxVal = Math.max(1, ...data);
  if (!labels.length) {
    return (
      <div className="h-52 flex items-center justify-center text-sm text-slate-500 dark:text-slate-400">
        No data in selected range
      </div>
    );
  }

  return (
    <div className="space-y-3">
      {labels.map((label, idx) => {
        const value = data[idx] ?? 0;
        const pct = Math.round((value / maxVal) * 100);
        const color = colors[idx % colors.length];
        return (
          <div key={label} className="space-y-1">
            <div className="flex justify-between text-xs font-medium">
              <span className="text-slate-700 dark:text-slate-200 truncate pr-2">{label}</span>
              <span className="text-slate-600 dark:text-slate-300 tabular-nums">{value}</span>
            </div>
            <div className="h-2.5 rounded-full bg-slate-200/60 dark:bg-slate-800/70 overflow-hidden">
              <div
                className="h-full rounded-full transition-all duration-500"
                style={{ width: `${pct}%`, backgroundColor: color }}
              />
            </div>
          </div>
        );
      })}
    </div>
  );
}

export function GlassDonutChart({
  labels,
  data,
  colors = GOOGLE_COLORS,
}: {
  labels: string[];
  data: number[];
  colors?: string[];
}) {
  const total = data.reduce((acc, v) => acc + v, 0);
  if (!total) {
    return (
      <div className="h-52 flex items-center justify-center text-sm text-slate-500 dark:text-slate-400">
        No tickets recorded yet
      </div>
    );
  }

  const radius = 58;
  const circumference = 2 * Math.PI * radius;
  const slices = labels.map((label, idx) => {
    const val = data[idx] ?? 0;
    const prevSum = data.slice(0, idx).reduce((acc, item) => acc + item, 0);
    const len = (val / total) * circumference;
    const offset = -((prevSum / total) * circumference);
    return {
      label,
      val,
      len,
      offset,
      color: colors[idx % colors.length],
    };
  });

  return (
    <div className="flex flex-col sm:flex-row items-center gap-6">
      <div className="relative w-40 h-40 shrink-0">
        <svg viewBox="0 0 160 160" className="w-full h-full -rotate-90">
          <circle
            cx="80"
            cy="80"
            r={radius}
            fill="none"
            stroke="rgba(148,163,184,0.2)"
            strokeWidth="18"
          />
          {slices.map((s) =>
            s.val > 0 ? (
              <circle
                key={s.label}
                cx="80"
                cy="80"
                r={radius}
                fill="none"
                stroke={s.color}
                strokeWidth="18"
                strokeDasharray={`${s.len} ${circumference}`}
                strokeDashoffset={s.offset}
                strokeLinecap="butt"
              />
            ) : null
          )}
        </svg>
        <div className="absolute inset-0 flex flex-col items-center justify-center pointer-events-none">
          <span className="text-2xl font-bold">{total}</span>
          <span className="text-[11px] uppercase tracking-wider text-slate-500 dark:text-slate-400">
            Total
          </span>
        </div>
      </div>

      <div className="grid grid-cols-2 gap-x-4 gap-y-2 text-xs flex-1 w-full">
        {labels.map((label, idx) => (
          <div key={label} className="flex items-center justify-between gap-2">
            <span className="flex items-center gap-1.5 truncate text-slate-700 dark:text-slate-200">
              <span
                className="w-2.5 h-2.5 rounded-full shrink-0"
                style={{ backgroundColor: colors[idx % colors.length] }}
              />
              <span className="truncate">{label}</span>
            </span>
            <span className="font-semibold tabular-nums text-slate-600 dark:text-slate-300">
              {data[idx] ?? 0}
            </span>
          </div>
        ))}
      </div>
    </div>
  );
}

export function GlassTrendChart({
  labels,
  data,
}: {
  labels: string[];
  data: number[];
}) {
  if (!labels.length) {
    return (
      <div className="h-52 flex items-center justify-center text-sm text-slate-500 dark:text-slate-400">
        No submission trend data for this range
      </div>
    );
  }

  const width = 640;
  const height = 200;
  const padX = 24;
  const padY = 20;
  const maxVal = Math.max(1, ...data);
  const stepX = labels.length > 1 ? (width - padX * 2) / (labels.length - 1) : 0;

  const points = data.map((val, idx) => {
    const x = labels.length > 1 ? padX + idx * stepX : width / 2;
    const y = height - padY - (val / maxVal) * (height - padY * 2);
    return { x, y, val, label: labels[idx] };
  });

  const polyline = points.map((p) => `${p.x},${p.y}`).join(" ");
  const areaPath =
    points.length > 1
      ? `M ${points[0].x},${height - padY} L ${points
          .map((p) => `${p.x},${p.y}`)
          .join(" L ")} L ${points[points.length - 1].x},${height - padY} Z`
      : "";

  return (
    <div className="w-full">
      <svg viewBox={`0 0 ${width} ${height}`} className="w-full h-52 overflow-visible">
        <defs>
          <linearGradient id="shTrendGrad" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#1a73e8" stopOpacity="0.35" />
            <stop offset="100%" stopColor="#1a73e8" stopOpacity="0.02" />
          </linearGradient>
        </defs>
        {areaPath && <path d={areaPath} fill="url(#shTrendGrad)" />}
        {points.length > 1 && (
          <polyline
            fill="none"
            stroke="#1a73e8"
            strokeWidth="3"
            strokeLinecap="round"
            strokeLinejoin="round"
            points={polyline}
          />
        )}
        {points.map((p) => (
          <g key={p.label}>
            <circle cx={p.x} cy={p.y} r="4.5" fill="#1a73e8" stroke="#ffffff" strokeWidth="2">
              <title>{`${p.label}: ${p.val} ticket(s)`}</title>
            </circle>
          </g>
        ))}
      </svg>
      <div className="flex justify-between text-[11px] text-slate-500 dark:text-slate-400 px-2 mt-1">
        <span>{labels[0]}</span>
        {labels.length > 2 && <span>{labels[Math.floor(labels.length / 2)]}</span>}
        {labels.length > 1 && <span>{labels[labels.length - 1]}</span>}
      </div>
    </div>
  );
}
