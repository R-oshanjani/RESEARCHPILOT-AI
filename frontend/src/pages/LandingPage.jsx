import { Link } from "react-router-dom";
import {
  ArrowRight,
  Bot,
  CheckCircle2,
  Cpu,
  Database,
  FileDown,
  Globe,
  Layers,
  ShieldCheck,
  Sparkles,
  UserCheck,
} from "lucide-react";
import Logo from "../components/Logo";
import { useAuth } from "../context/AuthContext";

const FEATURES = [
  {
    icon: Bot,
    title: "Autonomous Multi-Agent Planning",
    desc: "Decomposes complex topics into targeted sub-questions and search strategies using LangGraph orchestration.",
  },
  {
    icon: Globe,
    title: "Live Web Research & Extraction",
    desc: "Queries Tavily Search, cleans webpage content, deduplicates sources, and preserves verifiable URLs.",
  },
  {
    icon: Database,
    title: "FAISS Vector RAG Grounding",
    desc: "Chunks and embeds collected evidence with Hugging Face Sentence Transformers for semantic retrieval.",
  },
  {
    icon: ShieldCheck,
    title: "Rigorous Fact-Checking Agent",
    desc: "Audits every factual claim against retrieved source chunks, flagging unsupported or conflicting statements.",
  },
  {
    icon: UserCheck,
    title: "Human-in-the-Loop Gate",
    desc: "Inspect sources, insights, and flagged claims before approving final report generation or requesting deeper research.",
  },
  {
    icon: FileDown,
    title: "Executive PDF Export",
    desc: "Compiles structured multi-section research reports with clickable citations using ReportLab.",
  },
];

const AGENTS = [
  {
    step: "01",
    name: "Planner Agent",
    role: "Breaks the prompt into focused research questions, search queries, and task order.",
  },
  {
    step: "02",
    name: "Research Agent",
    role: "Searches live web sources via Tavily, extracts readable text, and builds the FAISS index.",
  },
  {
    step: "03",
    name: "Analysis Agent",
    role: "Synthesizes RAG chunks, compares viewpoints, and identifies insights, advantages, and risks.",
  },
  {
    step: "04",
    name: "Fact-Checking Agent",
    role: "Verifies claims against evidence and triggers follow-up research loops if gaps remain.",
  },
  {
    step: "05",
    name: "Report Generation Agent",
    role: "Produces the final structured report and ReportLab PDF after human approval.",
  },
];

const TECH_STACK = [
  "React 18 & Vite",
  "Tailwind CSS",
  "Django & DRF",
  "PostgreSQL",
  "LangGraph & LangChain",
  "OpenAI / Gemini",
  "Tavily Search API",
  "Hugging Face & FAISS",
  "Celery & Redis",
  "ReportLab PDF",
  "JWT Auth",
  "Docker & Nginx",
];

export default function LandingPage() {
  const { isAuthenticated } = useAuth();

  return (
    <div className="min-h-screen bg-navy-950 text-slate-100">
      {/* Navbar */}
      <header className="sticky top-0 z-40 border-b border-slate-800/80 bg-navy-950/85 backdrop-blur-xl">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
          <Logo />
          <nav className="hidden md:flex items-center gap-7 text-sm text-slate-300">
            <a href="#features" className="hover:text-white transition">
              Features
            </a>
            <a href="#how-it-works" className="hover:text-white transition">
              How It Works
            </a>
            <a href="#architecture" className="hover:text-white transition">
              Agent Architecture
            </a>
            <a href="#stack" className="hover:text-white transition">
              Tech Stack
            </a>
          </nav>
          <div className="flex items-center gap-3">
            {isAuthenticated ? (
              <Link
                to="/dashboard"
                className="gradient-btn px-4 py-2 rounded-xl text-sm inline-flex items-center gap-2"
              >
                Dashboard <ArrowRight className="h-4 w-4" />
              </Link>
            ) : (
              <>
                <Link
                  to="/login"
                  className="text-sm font-medium text-slate-300 hover:text-white px-3 py-2"
                >
                  Sign In
                </Link>
                <Link
                  to="/register"
                  className="gradient-btn px-4 py-2 rounded-xl text-sm"
                >
                  Start Research
                </Link>
              </>
            )}
          </div>
        </div>
      </header>

      {/* Hero Section */}
      <section className="relative overflow-hidden py-20 sm:py-28">
        <div className="absolute top-0 left-1/2 -translate-x-1/2 w-[780px] h-[380px] bg-blue-600/20 blur-[130px] rounded-full pointer-events-none" />
        <div className="max-w-5xl mx-auto px-4 sm:px-6 text-center relative z-10 space-y-7">
          <div className="inline-flex items-center gap-2 px-4 py-1.5 rounded-full bg-blue-500/10 border border-blue-500/30 text-blue-300 text-xs font-semibold">
            <Sparkles className="h-3.5 w-3.5" />
            Autonomous Multi-Agent AI Research Platform
          </div>
          <h1 className="text-4xl sm:text-6xl font-extrabold tracking-tight text-white leading-tight">
            Research Smarter.{" "}
            <span className="bg-gradient-to-r from-cyan-400 via-blue-400 to-indigo-400 bg-clip-text text-transparent">
              Discover Faster.
            </span>
          </h1>
          <p className="text-base sm:text-lg text-slate-300 max-w-2xl mx-auto leading-relaxed">
            ResearchPilot AI orchestrates five specialized LangGraph agents to plan investigations,
            search live web sources, verify claims with FAISS vector RAG, pause for your review,
            and deliver publication-ready PDF reports.
          </p>
          <div className="flex flex-wrap items-center justify-center gap-4 pt-2">
            <Link
              to={isAuthenticated ? "/workspace" : "/register"}
              className="gradient-btn px-7 py-3.5 rounded-xl text-sm sm:text-base inline-flex items-center gap-2"
            >
              Start Research <ArrowRight className="h-4 w-4" />
            </Link>
            <a
              href="#architecture"
              className="px-6 py-3.5 rounded-xl text-sm sm:text-base font-semibold bg-navy-900 border border-slate-700 hover:border-slate-500 text-slate-200 transition"
            >
              Explore Agent Pipeline
            </a>
          </div>
        </div>
      </section>

      {/* Features */}
      <section id="features" className="py-16 sm:py-20 border-t border-slate-800/60">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 space-y-10">
          <div className="text-center space-y-2">
            <h2 className="text-3xl font-bold text-white">Built for Evidence-Backed Research</h2>
            <p className="text-slate-400 max-w-2xl mx-auto text-sm sm:text-base">
              Every stage combines autonomous reasoning with strict citation verification and persistent audit logs.
            </p>
          </div>
          <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-6">
            {FEATURES.map(({ icon: Icon, title, desc }) => (
              <div
                key={title}
                className="glass-card p-6 space-y-3 hover:border-blue-500/40 transition"
              >
                <div className="h-10 w-10 rounded-xl bg-blue-500/15 text-blue-400 flex items-center justify-center">
                  <Icon className="h-5 w-5" />
                </div>
                <h3 className="text-base font-semibold text-white">{title}</h3>
                <p className="text-sm text-slate-400 leading-relaxed">{desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* How It Works & Architecture */}
      <section
        id="how-it-works"
        className="py-16 sm:py-20 bg-navy-900/35 border-t border-slate-800/60"
      >
        <div id="architecture" className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 space-y-10">
          <div className="text-center space-y-2">
            <h2 className="text-3xl font-bold text-white">How It Works: Multi-Agent Workflow</h2>
            <p className="text-slate-400 max-w-2xl mx-auto text-sm sm:text-base">
              Stateful LangGraph execution with conditional fact-checking loops and checkpointed human approval.
            </p>
          </div>

          <div className="grid md:grid-cols-5 gap-4">
            {AGENTS.map((a) => (
              <div
                key={a.step}
                className="glass-card p-5 flex flex-col justify-between space-y-3 relative"
              >
                <span className="text-xs font-bold text-cyan-400">AGENT {a.step}</span>
                <h3 className="text-sm font-bold text-white">{a.name}</h3>
                <p className="text-xs text-slate-400 leading-relaxed">{a.role}</p>
              </div>
            ))}
          </div>

          <div className="glass-card p-6 flex flex-col md:flex-row items-center justify-between gap-4 border-blue-500/30">
            <div className="flex items-center gap-3">
              <Layers className="h-6 w-6 text-cyan-400 shrink-0" />
              <div>
                <h4 className="text-sm font-semibold text-white">
                  Conditional Evidence Loop & Checkpointed Human Approval
                </h4>
                <p className="text-xs text-slate-400">
                  If the Fact-Checking Agent detects thin evidence, it loops back to the Research Agent automatically before pausing for your final approval.
                </p>
              </div>
            </div>
            <CheckCircle2 className="h-6 w-6 text-emerald-400 shrink-0" />
          </div>
        </div>
      </section>

      {/* Tech Stack */}
      <section id="stack" className="py-16 border-t border-slate-800/60">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 text-center space-y-6">
          <div className="inline-flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-blue-400">
            <Cpu className="h-4 w-4" /> Production Architecture
          </div>
          <h2 className="text-2xl sm:text-3xl font-bold text-white">Technology Stack</h2>
          <div className="flex flex-wrap justify-center gap-3 pt-2">
            {TECH_STACK.map((item) => (
              <span
                key={item}
                className="px-4 py-2 rounded-xl bg-navy-900 border border-slate-800 text-xs sm:text-sm font-medium text-slate-300"
              >
                {item}
              </span>
            ))}
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-slate-800/80 py-8 text-center text-xs text-slate-500">
        <div className="max-w-7xl mx-auto px-4 flex flex-col sm:flex-row items-center justify-between gap-4">
          <Logo compact />
          <p>ResearchPilot AI — Autonomous Multi-Agent AI Research Assistant</p>
          <div className="flex gap-4">
            <Link to="/login" className="hover:text-slate-300">
              Sign In
            </Link>
            <Link to="/register" className="hover:text-slate-300">
              Register
            </Link>
          </div>
        </div>
      </footer>
    </div>
  );
}
