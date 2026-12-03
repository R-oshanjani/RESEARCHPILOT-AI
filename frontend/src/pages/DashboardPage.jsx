import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  Activity,
  ArrowRight,
  CheckCircle2,
  FlaskConical,
  FolderKanban,
  Loader2,
  PauseCircle,
  Plus,
} from "lucide-react";
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import AppLayout from "../layouts/AppLayout";
import StatusBadge from "../components/StatusBadge";
import { useAuth } from "../context/AuthContext";
import { researchService } from "../services/researchService";
import { extractApiError } from "../services/api";

export default function DashboardPage() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [quickTopic, setQuickTopic] = useState("");
  const [launching, setLaunching] = useState(false);

  useEffect(() => {
    let active = true;
    researchService
      .getStats()
      .then((data) => {
        if (active) setStats(data);
      })
      .catch((err) => {
        if (active) setError(extractApiError(err, "Failed to load dashboard stats."));
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const handleQuickStart = async (e) => {
    e.preventDefault();
    if (!quickTopic.trim()) return;
    setLaunching(true);
    setError("");
    try {
      const created = await researchService.create({
        research_topic: quickTopic.trim(),
        research_depth: "standard",
        maximum_sources: 8,
      });
      await researchService.start(created.id);
      navigate(`/workspace/${created.id}`);
    } catch (err) {
      setError(extractApiError(err, "Unable to start research."));
      setLaunching(false);
    }
  };

  const statCards = [
    {
      label: "Total Research Projects",
      value: stats?.total_projects ?? 0,
      icon: FolderKanban,
      accent: "text-blue-400 bg-blue-500/15",
    },
    {
      label: "Completed Reports",
      value: stats?.completed_reports ?? 0,
      icon: CheckCircle2,
      accent: "text-emerald-400 bg-emerald-500/15",
    },
    {
      label: "Running Research Tasks",
      value: stats?.running_tasks ?? 0,
      icon: Activity,
      accent: "text-cyan-400 bg-cyan-500/15",
    },
    {
      label: "Awaiting Approval",
      value: stats?.awaiting_approval ?? 0,
      icon: PauseCircle,
      accent: "text-amber-400 bg-amber-500/15",
    },
  ];

  return (
    <AppLayout>
      <div className="space-y-8">
        {/* Welcome Banner */}
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl sm:text-3xl font-bold text-white">
              Welcome back, {user?.full_name?.split(" ")[0] || "Researcher"}
            </h1>
            <p className="text-sm text-slate-400 mt-1">
              Monitor active multi-agent workflows, launch investigations, and review verified reports.
            </p>
          </div>
          <Link
            to="/workspace"
            className="gradient-btn px-5 py-2.5 rounded-xl text-sm inline-flex items-center gap-2 self-start md:self-auto"
          >
            <Plus className="h-4 w-4" />
            Start New Research
          </Link>
        </div>

        {error && (
          <div className="p-4 rounded-xl bg-rose-500/10 border border-rose-500/40 text-sm text-rose-300">
            {error}
          </div>
        )}

        {/* Quick Research Input */}
        <form onSubmit={handleQuickStart} className="glass-card p-5">
          <label className="block text-xs font-semibold uppercase tracking-wider text-cyan-400 mb-2">
            Quick Research Launch
          </label>
          <div className="flex flex-col sm:flex-row gap-3">
            <input
              type="text"
              required
              minLength={5}
              className="input-field flex-1"
              placeholder="e.g., Research the latest developments in Generative AI and its applications in healthcare."
              value={quickTopic}
              onChange={(e) => setQuickTopic(e.target.value)}
            />
            <button
              type="submit"
              disabled={launching}
              className="gradient-btn px-6 py-2.5 rounded-xl text-sm inline-flex items-center justify-center gap-2 shrink-0 disabled:opacity-60"
            >
              {launching ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : (
                <FlaskConical className="h-4 w-4" />
              )}
              Launch Agents
            </button>
          </div>
        </form>

        {/* Stat Cards */}
        <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {statCards.map(({ label, value, icon: Icon, accent }) => (
            <div key={label} className="glass-card p-5 flex items-center justify-between">
              <div>
                <p className="text-xs font-medium text-slate-400">{label}</p>
                <p className="text-3xl font-bold text-white mt-1">
                  {loading ? "—" : value}
                </p>
              </div>
              <div className={`h-11 w-11 rounded-xl flex items-center justify-center ${accent}`}>
                <Icon className="h-5 w-5" />
              </div>
            </div>
          ))}
        </div>

        {/* Chart & Recent History */}
        <div className="grid lg:grid-cols-5 gap-6">
          <div className="lg:col-span-3 glass-card p-6 space-y-4">
            <div>
              <h2 className="text-base font-semibold text-white">Research Activity (14 Days)</h2>
              <p className="text-xs text-slate-400">Daily volume of initiated research projects</p>
            </div>
            <div className="h-64 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={stats?.activity_chart || []}>
                  <defs>
                    <linearGradient id="rpChartGrad" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#3B82F6" stopOpacity={0.45} />
                      <stop offset="95%" stopColor="#3B82F6" stopOpacity={0} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                  <XAxis dataKey="date" stroke="#64748B" fontSize={11} />
                  <YAxis allowDecimals={false} stroke="#64748B" fontSize={11} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: "#0B162C",
                      borderColor: "#1E293B",
                      borderRadius: "12px",
                      color: "#F8FAFC",
                      fontSize: "12px",
                    }}
                  />
                  <Area
                    type="monotone"
                    dataKey="projects"
                    stroke="#38BDF8"
                    strokeWidth={2}
                    fillOpacity={1}
                    fill="url(#rpChartGrad)"
                  />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="lg:col-span-2 glass-card p-6 space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="text-base font-semibold text-white">Recent Research</h2>
              <Link to="/history" className="text-xs text-blue-400 hover:text-blue-300">
                View all
              </Link>
            </div>

            {loading ? (
              <div className="py-10 flex justify-center">
                <Loader2 className="h-6 w-6 animate-spin text-blue-500" />
              </div>
            ) : (stats?.recent_research || []).length === 0 ? (
              <p className="text-sm text-slate-400 py-8 text-center">
                No research projects yet. Launch your first topic above!
              </p>
            ) : (
              <div className="space-y-3">
                {stats.recent_research.map((item) => (
                  <Link
                    key={item.id}
                    to={
                      item.status === "completed" && item.has_report
                        ? `/results/${item.id}`
                        : `/workspace/${item.id}`
                    }
                    className="block p-3.5 rounded-xl bg-navy-950/70 border border-slate-800 hover:border-blue-500/40 transition"
                  >
                    <div className="flex items-start justify-between gap-2">
                      <p className="text-sm font-medium text-white line-clamp-1">
                        {item.title || item.research_topic}
                      </p>
                      <ArrowRight className="h-4 w-4 text-slate-500 shrink-0" />
                    </div>
                    <div className="flex items-center justify-between mt-2">
                      <StatusBadge status={item.status} />
                      <span className="text-[11px] text-slate-500 capitalize">
                        {item.research_depth} • {item.sources_count} sources
                      </span>
                    </div>
                  </Link>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </AppLayout>
  );
}
