import { useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import {
  AlertCircle,
  FileText,
  FlaskConical,
  Loader2,
  Play,
  Radio,
} from "lucide-react";
import AppLayout from "../layouts/AppLayout";
import AgentTimeline from "../components/AgentTimeline";
import HumanApprovalPanel from "../components/HumanApprovalPanel";
import SourcesList from "../components/SourcesList";
import StatusBadge from "../components/StatusBadge";
import { useResearchStream } from "../hooks/useResearchStream";
import { researchService } from "../services/researchService";
import { extractApiError } from "../services/api";

export default function ResearchWorkspacePage() {
  const { id } = useParams();
  const navigate = useNavigate();

  const [form, setForm] = useState({
    research_topic: "",
    description: "",
    research_depth: "standard",
    maximum_sources: 8,
    additional_instructions: "",
  });
  const [submitting, setSubmitting] = useState(false);
  const [approving, setApproving] = useState(false);
  const [error, setError] = useState("");

  const isRunning = true;
  const { statusData, executions, sources, connected, streamError, refreshSnapshot } =
    useResearchStream(id, Boolean(id) && isRunning);

  const handleChange = (e) => {
    const { name, value } = e.target;
    setForm((prev) => ({
      ...prev,
      [name]: name === "maximum_sources" ? Number(value) : value,
    }));
  };

  const handleCreateAndStart = async (e) => {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      const created = await researchService.create(form);
      await researchService.start(created.id);
      navigate(`/workspace/${created.id}`);
    } catch (err) {
      setError(extractApiError(err, "Failed to start autonomous research."));
    } finally {
      setSubmitting(false);
    }
  };

  const handleHumanDecision = async (decision, feedback) => {
    setApproving(true);
    setError("");
    try {
      await researchService.approve(id, { decision, feedback });
      await refreshSnapshot();
    } catch (err) {
      setError(extractApiError(err, "Failed to submit approval decision."));
    } finally {
      setApproving(false);
    }
  };

  const handleRetryStart = async () => {
    setError("");
    try {
      await researchService.start(id);
      await refreshSnapshot();
    } catch (err) {
      setError(extractApiError(err, "Failed to restart research workflow."));
    }
  };

  const activeStatus = statusData?.status || "pending";
  const agents = statusData?.agents || [];

  return (
    <AppLayout>
      <div className="space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-white flex items-center gap-2.5">
              <FlaskConical className="h-6 w-6 text-blue-400" />
              {id ? statusData?.title || "Research Execution Workspace" : "New Autonomous Research"}
            </h1>
            <p className="text-sm text-slate-400 mt-1">
              {id
                ? "Track real-time LangGraph multi-agent execution, inspect retrieved sources, and approve report generation."
                : "Configure your research topic, depth, and source limits to deploy the multi-agent pipeline."}
            </p>
          </div>

          {id && statusData && (
            <div className="flex items-center gap-3">
              {connected && (
                <span className="inline-flex items-center gap-1.5 text-xs text-cyan-300 bg-cyan-500/10 border border-cyan-500/30 px-3 py-1 rounded-full">
                  <Radio className="h-3.5 w-3.5 animate-pulse" />
                  Live Stream
                </span>
              )}
              <StatusBadge status={activeStatus} />
            </div>
          )}
        </div>

        {(error || streamError || statusData?.error_message) && (
          <div className="p-4 rounded-xl bg-rose-500/10 border border-rose-500/40 text-sm text-rose-300 flex items-start justify-between gap-3">
            <div className="flex items-start gap-2.5">
              <AlertCircle className="h-5 w-5 shrink-0 mt-0.5" />
              <span>{error || statusData?.error_message || streamError}</span>
            </div>
            {id && activeStatus === "failed" && (
              <button
                type="button"
                onClick={handleRetryStart}
                className="px-3 py-1.5 rounded-lg bg-rose-500/20 hover:bg-rose-500/30 text-xs font-semibold shrink-0"
              >
                Retry Workflow
              </button>
            )}
          </div>
        )}

        {!id ? (
          /* Creation Form */
          <form onSubmit={handleCreateAndStart} className="glass-card p-6 sm:p-8 space-y-5 max-w-3xl">
            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-slate-300 mb-2">
                Research Topic *
              </label>
              <input
                name="research_topic"
                required
                minLength={5}
                className="input-field"
                placeholder="e.g., Research the latest developments in Generative AI and its applications in healthcare."
                value={form.research_topic}
                onChange={handleChange}
              />
            </div>

            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-slate-300 mb-2">
                Research Description & Scope
              </label>
              <textarea
                name="description"
                rows={3}
                className="input-field"
                placeholder="Describe specific angles, metrics, industries, or clinical areas to focus on..."
                value={form.description}
                onChange={handleChange}
              />
            </div>

            <div className="grid sm:grid-cols-2 gap-5">
              <div>
                <label className="block text-xs font-semibold uppercase tracking-wider text-slate-300 mb-2">
                  Research Depth
                </label>
                <select
                  name="research_depth"
                  className="input-field"
                  value={form.research_depth}
                  onChange={handleChange}
                >
                  <option value="basic">Basic (Fast overview, 3 sub-questions)</option>
                  <option value="standard">Standard (Balanced synthesis, 5 sub-questions)</option>
                  <option value="deep">Deep (Comprehensive audit, 7 sub-questions)</option>
                </select>
              </div>

              <div>
                <label className="block text-xs font-semibold uppercase tracking-wider text-slate-300 mb-2">
                  Maximum Sources ({form.maximum_sources})
                </label>
                <input
                  name="maximum_sources"
                  type="range"
                  min={2}
                  max={20}
                  className="w-full accent-blue-500 mt-2"
                  value={form.maximum_sources}
                  onChange={handleChange}
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-slate-300 mb-2">
                Additional Instructions (Optional)
              </label>
              <textarea
                name="additional_instructions"
                rows={2}
                className="input-field"
                placeholder="e.g., Prioritize peer-reviewed publications and regulatory guidance from 2024-2026."
                value={form.additional_instructions}
                onChange={handleChange}
              />
            </div>

            <div className="pt-2">
              <button
                type="submit"
                disabled={submitting}
                className="gradient-btn px-7 py-3 rounded-xl text-sm inline-flex items-center gap-2 disabled:opacity-60"
              >
                {submitting ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  <Play className="h-4 w-4" />
                )}
                Start Research
              </button>
            </div>
          </form>
        ) : (
          /* Live Execution Dashboard */
          <div className="space-y-6">
            {activeStatus === "completed" && statusData?.has_report && (
              <div className="glass-card p-5 border-emerald-500/40 bg-emerald-950/20 flex flex-col sm:flex-row items-center justify-between gap-4">
                <div>
                  <h3 className="text-base font-bold text-emerald-300">
                    Research Report Ready
                  </h3>
                  <p className="text-xs text-slate-300">
                    All 5 specialized agents finished execution and generated a verified PDF report.
                  </p>
                </div>
                <Link
                  to={`/results/${id}`}
                  className="px-5 py-2.5 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white text-sm font-semibold inline-flex items-center gap-2 shrink-0"
                >
                  <FileText className="h-4 w-4" />
                  View Research Results
                </Link>
              </div>
            )}

            {activeStatus === "awaiting_approval" && (
              <HumanApprovalPanel
                statusData={statusData}
                sourcesCount={sources.length}
                onDecision={handleHumanDecision}
                submitting={approving}
              />
            )}

            <div className="grid lg:grid-cols-12 gap-6">
              <div className="lg:col-span-6 glass-card p-6 space-y-4">
                <div className="flex items-center justify-between">
                  <h2 className="text-base font-semibold text-white">
                    Agent Pipeline & Timeline
                  </h2>
                  <span className="text-xs text-slate-400">
                    Current: {statusData?.current_agent || "Initializing"}
                  </span>
                </div>
                <AgentTimeline
                  agents={agents}
                  executions={executions}
                  currentAgent={statusData?.current_agent}
                />
              </div>

              <div className="lg:col-span-6 space-y-6">
                {statusData?.research_plan?.research_questions?.length > 0 && (
                  <div className="glass-card p-6 space-y-3">
                    <h2 className="text-base font-semibold text-white">
                      Planned Research Questions
                    </h2>
                    <ul className="space-y-1.5 text-sm text-slate-300 list-disc pl-5">
                      {statusData.research_plan.research_questions.map((q, idx) => (
                        <li key={idx}>{q}</li>
                      ))}
                    </ul>
                  </div>
                )}

                <div className="glass-card p-6 space-y-4">
                  <div className="flex items-center justify-between">
                    <h2 className="text-base font-semibold text-white">
                      Collected Sources ({sources.length})
                    </h2>
                  </div>
                  <SourcesList sources={sources} />
                </div>
              </div>
            </div>
          </div>
        )}
      </div>
    </AppLayout>
  );
}
