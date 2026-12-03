import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ExternalLink, Loader2, Plus, Search, Trash2 } from "lucide-react";
import AppLayout from "../layouts/AppLayout";
import StatusBadge from "../components/StatusBadge";
import { researchService } from "../services/researchService";
import { extractApiError } from "../services/api";

export default function ResearchHistoryPage() {
  const [items, setItems] = useState([]);
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadHistory = useCallback(async () => {
    setLoading(true);
    try {
      const params = {};
      if (search.trim()) params.search = search.trim();
      if (statusFilter) params.status = statusFilter;
      const data = await researchService.list(params);
      setItems(data.results || []);
      setError("");
    } catch (err) {
      setError(extractApiError(err, "Failed to load research history."));
    } finally {
      setLoading(false);
    }
  }, [search, statusFilter]);

  useEffect(() => {
    const timer = setTimeout(() => {
      loadHistory();
    }, 250);
    return () => clearTimeout(timer);
  }, [loadHistory]);

  const handleDelete = async (id) => {
    try {
      await researchService.remove(id);
      setItems((prev) => prev.filter((item) => item.id !== id));
    } catch (err) {
      setError(extractApiError(err, "Failed to delete research project."));
    }
  };

  return (
    <AppLayout>
      <div className="space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-white">Research History</h1>
            <p className="text-sm text-slate-400 mt-1">
              Search, filter, inspect, or delete past autonomous research projects.
            </p>
          </div>
          <Link
            to="/workspace"
            className="gradient-btn px-4 py-2.5 rounded-xl text-sm inline-flex items-center gap-2 self-start"
          >
            <Plus className="h-4 w-4" />
            New Research
          </Link>
        </div>

        {/* Filters */}
        <div className="glass-card p-4 flex flex-col sm:flex-row gap-3">
          <div className="relative flex-1">
            <Search className="h-4 w-4 text-slate-400 absolute left-3.5 top-3" />
            <input
              type="text"
              className="input-field pl-10"
              placeholder="Search research topics or titles..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>
          <select
            className="input-field sm:w-52"
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
          >
            <option value="">All Statuses</option>
            <option value="completed">Completed</option>
            <option value="running">Running</option>
            <option value="awaiting_approval">Awaiting Approval</option>
            <option value="pending">Pending</option>
            <option value="failed">Failed</option>
            <option value="rejected">Rejected</option>
          </select>
        </div>

        {error && (
          <div className="p-4 rounded-xl bg-rose-500/10 border border-rose-500/40 text-sm text-rose-300">
            {error}
          </div>
        )}

        {loading ? (
          <div className="py-16 flex justify-center">
            <Loader2 className="h-7 w-7 animate-spin text-blue-500" />
          </div>
        ) : items.length === 0 ? (
          <div className="glass-card p-10 text-center text-slate-400 text-sm">
            No matching research projects found.
          </div>
        ) : (
          <div className="space-y-3">
            {items.map((item) => (
              <div
                key={item.id}
                className="glass-card p-5 flex flex-col md:flex-row md:items-center justify-between gap-4"
              >
                <div className="space-y-1.5 min-w-0">
                  <div className="flex flex-wrap items-center gap-2.5">
                    <h3 className="text-base font-semibold text-white truncate">
                      {item.title || item.research_topic}
                    </h3>
                    <StatusBadge status={item.status} />
                  </div>
                  <p className="text-xs text-slate-400">
                    Depth: <span className="capitalize text-slate-300">{item.research_depth}</span>{" "}
                    • Sources: <span className="text-slate-300">{item.sources_count}</span> •{" "}
                    Created: {new Date(item.created_at).toLocaleString()}
                  </p>
                </div>

                <div className="flex items-center gap-2 shrink-0">
                  <Link
                    to={`/workspace/${item.id}`}
                    className="px-3.5 py-2 rounded-xl bg-navy-950 border border-slate-700 hover:border-slate-500 text-xs font-medium text-slate-200"
                  >
                    Workspace
                  </Link>
                  {item.has_report && (
                    <Link
                      to={`/results/${item.id}`}
                      className="px-3.5 py-2 rounded-xl bg-blue-600/20 border border-blue-500/40 hover:bg-blue-600/30 text-xs font-medium text-blue-300 inline-flex items-center gap-1.5"
                    >
                      View Report <ExternalLink className="h-3.5 w-3.5" />
                    </Link>
                  )}
                  <button
                    type="button"
                    onClick={() => handleDelete(item.id)}
                    className="p-2 rounded-xl bg-rose-500/10 hover:bg-rose-500/20 text-rose-300 border border-rose-500/30"
                    title="Delete research"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </AppLayout>
  );
}
