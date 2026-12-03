import {
  AlertTriangle,
  CheckCircle2,
  Clock,
  Loader2,
  PauseCircle,
  XCircle,
} from "lucide-react";

const STATUS_MAP = {
  pending: {
    label: "Pending",
    classes: "bg-slate-800/80 text-slate-300 border-slate-700",
    Icon: Clock,
    spin: false,
  },
  running: {
    label: "Running",
    classes: "bg-blue-500/15 text-blue-300 border-blue-500/40",
    Icon: Loader2,
    spin: true,
  },
  awaiting_approval: {
    label: "Awaiting Approval",
    classes: "bg-amber-500/15 text-amber-300 border-amber-500/40",
    Icon: PauseCircle,
    spin: false,
  },
  completed: {
    label: "Completed",
    classes: "bg-emerald-500/15 text-emerald-300 border-emerald-500/40",
    Icon: CheckCircle2,
    spin: false,
  },
  failed: {
    label: "Failed",
    classes: "bg-rose-500/15 text-rose-300 border-rose-500/40",
    Icon: XCircle,
    spin: false,
  },
  rejected: {
    label: "Rejected",
    classes: "bg-orange-500/15 text-orange-300 border-orange-500/40",
    Icon: AlertTriangle,
    spin: false,
  },
};

export default function StatusBadge({ status }) {
  const cfg = STATUS_MAP[status] || STATUS_MAP.pending;
  const { Icon } = cfg;
  return (
    <span
      className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium border ${cfg.classes}`}
    >
      <Icon className={`h-3.5 w-3.5 ${cfg.spin ? "animate-spin" : ""}`} />
      {cfg.label}
    </span>
  );
}
