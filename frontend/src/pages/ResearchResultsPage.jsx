import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import {
  ArrowLeft,
  Check,
  Copy,
  ExternalLink,
  FileDown,
  Globe,
  Loader2,
  RefreshCw,
} from "lucide-react";
import AppLayout from "../layouts/AppLayout";
import SourcesList from "../components/SourcesList";
import { researchService } from "../services/researchService";
import { extractApiError } from "../services/api";

export default function ResearchResultsPage() {
  const { id } = useParams();
  const [report, setReport] = useState(null);
  const [sources, setSources] = useState([]);
  const [showSources, setShowSources] = useState(false);
  const [loading, setLoading] = useState(true);
  const [regenerating, setRegenerating] = useState(false);
  const [downloading, setDownloading] = useState(false);
  const [copied, setCopied] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    Promise.all([
      researchService.getReport(id),
      researchService.getSources(id),
    ])
      .then(([rep, srcs]) => {
        if (!active) return;
        setReport(rep);
        setSources(srcs.results || srcs || []);
      })
      .catch((err) => {
        if (active) setError(extractApiError(err, "Report is not available yet."));
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [id]);

  const handleDownloadPdf = async () => {
    setDownloading(true);
    try {
      const slug = (report?.title || "research_report")
        .toLowerCase()
        .replace(/[^a-z0-9]+/g, "_")
        .slice(0, 48);
      await researchService.downloadPdf(id, `${slug}.pdf`);
    } catch (err) {
      setError(extractApiError(err, "Failed to download PDF."));
    } finally {
      setDownloading(false);
    }
  };

  const handleCopyReport = async () => {
    if (!report) return;
    const text = [
      `# ${report.title}`,
      `\n## Executive Summary\n${report.executive_summary}`,
      `\n## Introduction\n${report.introduction}`,
      `\n## Methodology\n${report.methodology}`,
      `\n## Detailed Analysis\n${report.analysis}`,
      `\n## Key Insights\n${(report.key_insights || []).map((i) => `- ${i}`).join("\n")}`,
      `\n## Conclusion\n${report.conclusion}`,
      `\n## References\n${(report.references || []).map((r, idx) => `[${idx + 1}] ${r.title} - ${r.url}`).join("\n")}`,
    ].join("\n");
    await navigator.clipboard.writeText(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const handleRegenerate = async () => {
    setRegenerating(true);
    setError("");
    try {
      const updated = await researchService.regenerateReport(id);
      setReport(updated);
    } catch (err) {
      setError(extractApiError(err, "Failed to regenerate report."));
    } finally {
      setRegenerating(false);
    }
  };

  return (
    <AppLayout>
      <div className="space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <Link
              to="/history"
              className="p-2 rounded-xl bg-navy-900 border border-slate-800 hover:border-slate-600 text-slate-300"
            >
              <ArrowLeft className="h-4 w-4" />
            </Link>
            <div>
              <p className="text-xs text-cyan-400 font-semibold uppercase tracking-wider">
                Verified Research Report
              </p>
              <h1 className="text-xl sm:text-2xl font-bold text-white">
                {report?.title || "Research Results"}
              </h1>
            </div>
          </div>

          {report && (
            <div className="flex flex-wrap items-center gap-2.5">
              <button
                type="button"
                onClick={handleDownloadPdf}
                disabled={downloading}
                className="gradient-btn px-4 py-2 rounded-xl text-xs sm:text-sm inline-flex items-center gap-2"
              >
                {downloading ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  <FileDown className="h-4 w-4" />
                )}
                Download PDF
              </button>

              <button
                type="button"
                onClick={() => setShowSources((v) => !v)}
                className="px-4 py-2 rounded-xl bg-navy-900 border border-slate-700 hover:border-slate-500 text-xs sm:text-sm text-slate-200 inline-flex items-center gap-2"
              >
                <Globe className="h-4 w-4 text-cyan-400" />
                {showSources ? "Hide Sources" : `View Sources (${sources.length})`}
              </button>

              <button
                type="button"
                onClick={handleCopyReport}
                className="px-4 py-2 rounded-xl bg-navy-900 border border-slate-700 hover:border-slate-500 text-xs sm:text-sm text-slate-200 inline-flex items-center gap-2"
              >
                {copied ? <Check className="h-4 w-4 text-emerald-400" /> : <Copy className="h-4 w-4" />}
                {copied ? "Copied" : "Copy Report"}
              </button>

              <button
                type="button"
                onClick={handleRegenerate}
                disabled={regenerating}
                className="px-4 py-2 rounded-xl bg-navy-900 border border-slate-700 hover:border-slate-500 text-xs sm:text-sm text-slate-200 inline-flex items-center gap-2 disabled:opacity-50"
              >
                <RefreshCw className={`h-4 w-4 ${regenerating ? "animate-spin" : ""}`} />
                Regenerate
              </button>
            </div>
          )}
        </div>

        {error && (
          <div className="p-4 rounded-xl bg-rose-500/10 border border-rose-500/40 text-sm text-rose-300">
            {error}{" "}
            <Link to={`/workspace/${id}`} className="underline font-semibold ml-2">
              Go to Workspace
            </Link>
          </div>
        )}

        {loading ? (
          <div className="py-20 flex justify-center">
            <Loader2 className="h-8 w-8 animate-spin text-blue-500" />
          </div>
        ) : (
          report && (
            <div className="space-y-6">
              {showSources && (
                <div className="glass-card p-6 space-y-4">
                  <h2 className="text-lg font-bold text-white">Collected Web Sources</h2>
                  <SourcesList sources={sources} />
                </div>
              )}

              <div className="glass-card p-6 sm:p-8 space-y-8 leading-relaxed">
                <SectionBlock title="Executive Summary" body={report.executive_summary} />
                <SectionBlock title="Introduction" body={report.introduction} />
                <SectionBlock title="Research Methodology" body={report.methodology} />

                {report.findings?.length > 0 && (
                  <section className="space-y-4">
                    <h2 className="text-lg font-bold text-white border-b border-slate-800 pb-2">
                      Main Findings
                    </h2>
                    <div className="space-y-4">
                      {report.findings.map((f, idx) => (
                        <div
                          key={idx}
                          className="p-4 rounded-xl bg-navy-950/60 border border-slate-800/80 space-y-2"
                        >
                          <h3 className="text-base font-semibold text-cyan-300">
                            {f.heading}
                          </h3>
                          <p className="text-sm text-slate-300">{f.summary}</p>
                          {f.evidence_points?.length > 0 && (
                            <ul className="list-disc pl-5 text-sm text-slate-300 space-y-1">
                              {f.evidence_points.map((pt, i) => (
                                <li key={i}>{pt}</li>
                              ))}
                            </ul>
                          )}
                          {f.source_urls?.length > 0 && (
                            <div className="flex flex-wrap gap-2 pt-1">
                              {f.source_urls.map((u) => (
                                <a
                                  key={u}
                                  href={u}
                                  target="_blank"
                                  rel="noopener noreferrer"
                                  className="text-xs text-blue-400 hover:text-blue-300 inline-flex items-center gap-1"
                                >
                                  {u} <ExternalLink className="h-3 w-3" />
                                </a>
                              ))}
                            </div>
                          )}
                        </div>
                      ))}
                    </div>
                  </section>
                )}

                <SectionBlock title="Detailed Analysis" body={report.analysis} />

                <div className="grid md:grid-cols-2 gap-5">
                  <BulletBlock title="Key Insights" items={report.key_insights} accent="text-cyan-400" />
                  <BulletBlock title="Advantages" items={report.advantages} accent="text-emerald-400" />
                  <BulletBlock title="Challenges" items={report.challenges} accent="text-amber-400" />
                  <BulletBlock title="Future Opportunities" items={report.future_opportunities} accent="text-indigo-400" />
                </div>

                <SectionBlock title="Limitations & Verification Notes" body={report.limitations} />
                <SectionBlock title="Conclusion" body={report.conclusion} />

                {report.references?.length > 0 && (
                  <section className="space-y-3">
                    <h2 className="text-lg font-bold text-white border-b border-slate-800 pb-2">
                      References & Source Links
                    </h2>
                    <ol className="space-y-2 text-sm">
                      {report.references.map((ref, idx) => (
                        <li key={idx} className="text-slate-300">
                          <span className="text-slate-500 mr-2">[{idx + 1}]</span>
                          <span className="font-medium text-white">{ref.title}</span>{" "}
                          {ref.publication_date && (
                            <span className="text-xs text-slate-500">({ref.publication_date})</span>
                          )}
                          {ref.url && (
                            <div>
                              <a
                                href={ref.url}
                                target="_blank"
                                rel="noopener noreferrer"
                                className="text-xs text-cyan-400 hover:underline inline-flex items-center gap-1 break-all"
                              >
                                {ref.url} <ExternalLink className="h-3 w-3" />
                              </a>
                            </div>
                          )}
                        </li>
                      ))}
                    </ol>
                  </section>
                )}
              </div>
            </div>
          )
        )}
      </div>
    </AppLayout>
  );
}

function SectionBlock({ title, body }) {
  if (!body) return null;
  return (
    <section className="space-y-2">
      <h2 className="text-lg font-bold text-white border-b border-slate-800 pb-2">
        {title}
      </h2>
      <p className="text-sm text-slate-300 whitespace-pre-line leading-relaxed">{body}</p>
    </section>
  );
}

function BulletBlock({ title, items = [], accent = "text-blue-400" }) {
  if (!items?.length) return null;
  return (
    <div className="p-4 rounded-xl bg-navy-950/60 border border-slate-800 space-y-2">
      <h3 className={`text-sm font-bold uppercase tracking-wider ${accent}`}>{title}</h3>
      <ul className="list-disc pl-5 text-sm text-slate-300 space-y-1.5">
        {items.map((item, idx) => (
          <li key={idx}>{item}</li>
        ))}
      </ul>
    </div>
  );
}
