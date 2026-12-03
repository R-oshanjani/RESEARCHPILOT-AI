import { useState } from "react";
import { Calendar, ChevronDown, ChevronUp, ExternalLink, Globe } from "lucide-react";

export default function SourcesList({ sources = [] }) {
  const [expandedId, setExpandedId] = useState(null);

  if (!sources.length) {
    return (
      <div className="p-8 text-center rounded-xl border border-dashed border-slate-800 text-slate-400 text-sm">
        No sources collected yet. Sources will appear automatically as the Research Agent executes.
      </div>
    );
  }

  return (
    <div className="space-y-3">
      {sources.map((src, idx) => {
        const isExpanded = expandedId === (src.id || idx);
        return (
          <div
            key={src.id || src.url || idx}
            className="p-4 rounded-xl bg-navy-950/70 border border-slate-800/80 hover:border-slate-700 transition"
          >
            <div className="flex items-start justify-between gap-3">
              <div className="space-y-1 min-w-0">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="px-2 py-0.5 rounded-md text-[11px] font-semibold uppercase bg-blue-500/15 text-blue-300 border border-blue-500/30">
                    {src.source_type || "web"}
                  </span>
                  {src.publication_date && (
                    <span className="inline-flex items-center gap-1 text-xs text-slate-400">
                      <Calendar className="h-3 w-3" />
                      {src.publication_date}
                    </span>
                  )}
                </div>
                <h4 className="text-sm font-semibold text-white truncate">
                  {src.title || src.url}
                </h4>
                <a
                  href={src.url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-1 text-xs text-cyan-400 hover:text-cyan-300 break-all"
                >
                  <Globe className="h-3 w-3 shrink-0" />
                  {src.url}
                  <ExternalLink className="h-3 w-3 shrink-0" />
                </a>
              </div>

              {src.extracted_content && (
                <button
                  type="button"
                  onClick={() => setExpandedId(isExpanded ? null : src.id || idx)}
                  className="text-xs text-slate-400 hover:text-white inline-flex items-center gap-1 shrink-0 px-2 py-1 rounded-lg bg-slate-800/60"
                >
                  {isExpanded ? (
                    <>
                      Hide <ChevronUp className="h-3.5 w-3.5" />
                    </>
                  ) : (
                    <>
                      Excerpt <ChevronDown className="h-3.5 w-3.5" />
                    </>
                  )}
                </button>
              )}
            </div>

            {isExpanded && src.extracted_content && (
              <p className="mt-3 pt-3 border-t border-slate-800/80 text-xs text-slate-300 leading-relaxed max-h-48 overflow-y-auto">
                {src.extracted_content}
              </p>
            )}
          </div>
        );
      })}
    </div>
  );
}
