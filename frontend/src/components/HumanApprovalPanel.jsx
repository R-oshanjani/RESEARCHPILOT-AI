import { useState } from "react";
import { AlertTriangle, CheckCircle2, RefreshCw, ShieldAlert, XCircle } from "lucide-react";

export default function HumanApprovalPanel({
  statusData,
  sourcesCount,
  onDecision,
  submitting,
}) {
  const [feedback, setFeedback] = useState("");
  const verification = statusData?.verification_summary || {};
  const analysis = statusData?.analysis_summary || {};
  const unsupported = verification.unsupported_claims || [];
  const conflicts = verification.conflicting_information || [];
  const insights = analysis.key_insights || [];

  return (
    <div className="glass-card p-6 border-amber-500/40 bg-gradient-to-br from-navy-900/95 via-navy-900 to-amber-950/20 space-y-5">
      <div className="flex items-start justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className="h-10 w-10 rounded-xl bg-amber-500/20 text-amber-300 flex items-center justify-center">
            <ShieldAlert className="h-5 w-5" />
          </div>
          <div>
            <h3 className="text-lg font-bold text-white">
              Human-in-the-Loop Verification Gate
            </h3>
            <p className="text-sm text-slate-300">
              Review findings and unsupported claims from {sourcesCount} sources before generating the final report.
            </p>
          </div>
        </div>
      </div>

      <div className="grid md:grid-cols-2 gap-4">
        <div className="p-4 rounded-xl bg-navy-950/70 border border-slate-800 space-y-2">
          <h4 className="text-xs font-semibold uppercase tracking-wider text-cyan-400">
            Key Extracted Insights ({insights.length})
          </h4>
          {insights.length > 0 ? (
            <ul className="space-y-1.5 text-sm text-slate-300 list-disc pl-4">
              {insights.slice(0, 5).map((item, idx) => (
                <li key={idx}>{item}</li>
              ))}
            </ul>
          ) : (
            <p className="text-sm text-slate-500">No insights recorded yet.</p>
          )}
        </div>

        <div className="p-4 rounded-xl bg-navy-950/70 border border-slate-800 space-y-2">
          <h4 className="text-xs font-semibold uppercase tracking-wider text-amber-400 flex items-center gap-1.5">
            <AlertTriangle className="h-3.5 w-3.5" />
            Flagged Unsupported Claims ({unsupported.length}) & Conflicts ({conflicts.length})
          </h4>
          {unsupported.length === 0 && conflicts.length === 0 ? (
            <p className="text-sm text-emerald-300">
              All primary claims are backed by retrieved source evidence.
            </p>
          ) : (
            <ul className="space-y-1.5 text-sm text-amber-200/90 list-disc pl-4">
              {unsupported.map((c, idx) => (
                <li key={`u-${idx}`}>[Unsupported] {c}</li>
              ))}
              {conflicts.map((c, idx) => (
                <li key={`c-${idx}`}>[Conflict] {c}</li>
              ))}
            </ul>
          )}
        </div>
      </div>

      <div>
        <label className="block text-xs font-medium text-slate-300 mb-1.5">
          Reviewer Notes or Additional Search Guidance (Optional)
        </label>
        <textarea
          rows={2}
          className="input-field"
          placeholder="e.g., Focus more on 2025-2026 FDA approvals or proceed with current evidence..."
          value={feedback}
          onChange={(e) => setFeedback(e.target.value)}
        />
      </div>

      <div className="flex flex-wrap items-center gap-3">
        <button
          type="button"
          disabled={submitting}
          onClick={() => onDecision("approved", feedback)}
          className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white text-sm font-semibold transition disabled:opacity-50"
        >
          <CheckCircle2 className="h-4 w-4" />
          Approve & Generate Report
        </button>

        <button
          type="button"
          disabled={submitting}
          onClick={() => onDecision("request_more_research", feedback)}
          className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-blue-600/20 hover:bg-blue-600/30 text-blue-300 border border-blue-500/40 text-sm font-semibold transition disabled:opacity-50"
        >
          <RefreshCw className="h-4 w-4" />
          Request Additional Research
        </button>

        <button
          type="button"
          disabled={submitting}
          onClick={() => onDecision("rejected", feedback)}
          className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-rose-600/15 hover:bg-rose-600/25 text-rose-300 border border-rose-500/40 text-sm font-semibold transition disabled:opacity-50"
        >
          <XCircle className="h-4 w-4" />
          Reject Findings
        </button>
      </div>
    </div>
  );
}
