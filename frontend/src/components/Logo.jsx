import { Sparkles } from "lucide-react";

export default function Logo({ compact = false }) {
  return (
    <div className="flex items-center gap-2.5 select-none">
      <div className="h-9 w-9 rounded-xl bg-gradient-to-br from-blue-500 via-indigo-500 to-cyan-400 flex items-center justify-center shadow-lg shadow-blue-600/30">
        <Sparkles className="h-5 w-5 text-white" />
      </div>
      {!compact && (
        <div className="leading-tight">
          <span className="text-lg font-bold tracking-tight text-white">
            ResearchPilot{" "}
            <span className="bg-gradient-to-r from-cyan-400 to-blue-400 bg-clip-text text-transparent">
              AI
            </span>
          </span>
        </div>
      )}
    </div>
  );
}
