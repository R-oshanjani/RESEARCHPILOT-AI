import {
  Bot,
  CheckCircle2,
  Clock,
  FileText,
  Loader2,
  Search,
  ShieldCheck,
  UserCheck,
  XCircle,
} from "lucide-react";
import StatusBadge from "./StatusBadge";

const AGENT_ICONS = {
  "Planner Agent": Bot,
  "Research Agent": Search,
  "Analysis Agent": Bot,
  "Fact-Checking Agent": ShieldCheck,
  "Human Approval": UserCheck,
  "Report Generation Agent": FileText,
};

export default function AgentTimeline({ agents = [], executions = [], currentAgent = "" }) {
  return (
    <div className="space-y-6">
      <div className="space-y-3">
        {agents.map((agent, index) => {
          const Icon = AGENT_ICONS[agent.agent_name] || Bot;
          const isCurrent =
            currentAgent === agent.agent_name && agent.status === "running";
          return (
            <div
              key={agent.agent_name}
              className={`p-4 rounded-xl border transition-all ${
                isCurrent
                  ? "bg-blue-950/40 border-blue-500/60 shadow-lg shadow-blue-950/30"
                  : "bg-navy-950/60 border-slate-800/80"
              }`}
            >
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div className="flex items-center gap-3">
                  <div
                    className={`h-9 w-9 rounded-lg flex items-center justify-center ${
                      agent.status === "completed"
                        ? "bg-emerald-500/20 text-emerald-400"
                        : agent.status === "running"
                        ? "bg-blue-500/20 text-blue-400"
                        : agent.status === "failed"
                        ? "bg-rose-500/20 text-rose-400"
                        : "bg-slate-800 text-slate-400"
                    }`}
                  >
                    {agent.status === "running" ? (
                      <Loader2 className="h-4 w-4 animate-spin" />
                    ) : agent.status === "completed" ? (
                      <CheckCircle2 className="h-4 w-4" />
                    ) : agent.status === "failed" ? (
                      <XCircle className="h-4 w-4" />
                    ) : (
                      <Icon className="h-4 w-4" />
                    )}
                  </div>
                  <div>
                    <p className="text-sm font-semibold text-white">
                      {index + 1}. {agent.agent_name}
                    </p>
                    <p className="text-xs text-slate-400">
                      {agent.execution_time > 0
                        ? `Executed in ${agent.execution_time.toFixed(2)}s`
                        : agent.status === "pending"
                        ? "Waiting in pipeline"
                        : "Active stage"}
                    </p>
                  </div>
                </div>
                <StatusBadge status={agent.status} />
              </div>

              {agent.error_message && (
                <p className="mt-2 text-xs text-rose-300 bg-rose-950/40 border border-rose-800/50 rounded-lg px-3 py-2">
                  {agent.error_message}
                </p>
              )}
            </div>
          );
        })}
      </div>

      {executions.length > 0 && (
        <div>
          <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-400 mb-3">
            Execution Audit Log
          </h4>
          <div className="space-y-2 max-h-60 overflow-y-auto pr-1">
            {executions.map((ex) => (
              <div
                key={ex.id}
                className="flex items-start justify-between gap-3 text-xs p-3 rounded-xl bg-navy-950/70 border border-slate-800/70"
              >
                <div className="space-y-1">
                  <div className="flex items-center gap-2">
                    <span className="font-semibold text-slate-200">{ex.agent_name}</span>
                    <span className="text-slate-500">•</span>
                    <span className="text-slate-400 capitalize">{ex.status.replace("_", " ")}</span>
                  </div>
                  {ex.output_data && Object.keys(ex.output_data).length > 0 && (
                    <p className="text-slate-400">
                      {Object.entries(ex.output_data)
                        .map(([k, v]) => `${k}: ${typeof v === "object" ? JSON.stringify(v) : v}`)
                        .join(" · ")}
                    </p>
                  )}
                </div>
                <span className="inline-flex items-center gap-1 text-slate-500 shrink-0">
                  <Clock className="h-3 w-3" />
                  {ex.execution_time?.toFixed(2)}s
                </span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
