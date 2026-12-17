import type { TicketPriority, TicketStatus, TicketSummary } from "@/lib/types";

export interface TicketAttentionHighlight {
  active: boolean;
  rowClass: string;
  dotClass: string;
  label: string;
  pillText: string | null;
  pillClass: string;
}

export function getTicketAttentionHighlight(
  ticket: Pick<TicketSummary, "status" | "attention_reason" | "needs_admin_attention">,
): TicketAttentionHighlight {
  const reason =
    ticket.attention_reason ??
    (ticket.status === "new"
      ? "new"
      : ticket.status === "reopened"
        ? "reopened"
        : ticket.needs_admin_attention
          ? "customer_activity"
          : null);

  if (reason === "new") {
    return {
      active: true,
      rowClass:
        "bg-blue-500/15 hover:bg-blue-500/25 dark:bg-blue-500/20 dark:hover:bg-blue-500/30 border-l-4 border-l-blue-600",
      dotClass: "bg-blue-600 dark:bg-blue-400",
      label: "New ticket",
      pillText: null,
      pillClass: "",
    };
  }

  if (reason === "reopened") {
    return {
      active: true,
      rowClass:
        "bg-orange-500/15 hover:bg-orange-500/25 dark:bg-orange-500/20 dark:hover:bg-orange-500/30 border-l-4 border-l-orange-500",
      dotClass: "bg-orange-500 dark:bg-orange-400",
      label: "Customer reopened ticket",
      pillText: null,
      pillClass: "",
    };
  }

  if (reason === "customer_activity") {
    return {
      active: true,
      rowClass:
        "bg-amber-500/12 hover:bg-amber-500/20 dark:bg-amber-500/18 dark:hover:bg-amber-500/28 border-l-4 border-l-amber-500",
      dotClass: "bg-amber-500 dark:bg-amber-400",
      label: "New customer activity",
      pillText: "Customer reply",
      pillClass:
        "bg-amber-500/15 text-amber-800 dark:text-amber-300 border-amber-500/30",
    };
  }

  return {
    active: false,
    rowClass: "hover:bg-white/45 dark:hover:bg-white/5",
    dotClass: "",
    label: "",
    pillText: null,
    pillClass: "",
  };
}

const STATUS_STYLES: Record<TicketStatus, string> = {
  new: "bg-blue-500/15 text-blue-700 dark:text-blue-300 border-blue-500/25",
  acknowledged: "bg-cyan-500/15 text-cyan-700 dark:text-cyan-300 border-cyan-500/25",
  in_progress: "bg-amber-500/15 text-amber-800 dark:text-amber-300 border-amber-500/30",
  waiting_for_user: "bg-slate-500/15 text-slate-700 dark:text-slate-300 border-slate-500/25",
  fixed: "bg-emerald-500/15 text-emerald-700 dark:text-emerald-300 border-emerald-500/25",
  closed: "bg-slate-700/15 text-slate-800 dark:text-slate-200 border-slate-500/30",
  rejected: "bg-rose-500/15 text-rose-700 dark:text-rose-300 border-rose-500/25",
  reopened: "bg-orange-500/15 text-orange-800 dark:text-orange-300 border-orange-500/30",
};

const PRIORITY_STYLES: Record<TicketPriority, string> = {
  low: "bg-slate-500/10 text-slate-600 dark:text-slate-300 border-slate-400/25",
  medium: "bg-sky-500/15 text-sky-700 dark:text-sky-300 border-sky-500/25",
  high: "bg-amber-500/20 text-amber-800 dark:text-amber-300 border-amber-500/35",
  critical: "bg-rose-600/90 text-white border-rose-500 shadow-sm shadow-rose-500/25",
};

export function StatusPill({
  status,
  label,
}: {
  status: TicketStatus;
  label: string;
}) {
  return (
    <span
      className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border backdrop-blur-sm ${
        STATUS_STYLES[status] || STATUS_STYLES.new
      }`}
    >
      {label}
    </span>
  );
}

export function PriorityPill({
  priority,
  label,
}: {
  priority: TicketPriority;
  label: string;
}) {
  return (
    <span
      className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border backdrop-blur-sm ${
        PRIORITY_STYLES[priority] || PRIORITY_STYLES.medium
      }`}
    >
      {label}
    </span>
  );
}
