import { render, screen, fireEvent } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";
import StatusBadge from "../components/StatusBadge";
import AgentTimeline from "../components/AgentTimeline";
import HumanApprovalPanel from "../components/HumanApprovalPanel";
import LandingPage from "../pages/LandingPage";
import { AuthProvider } from "../context/AuthContext";

describe("ResearchPilot UI Components", () => {
  it("renders StatusBadge labels accurately", () => {
    render(<StatusBadge status="awaiting_approval" />);
    expect(screen.getByText("Awaiting Approval")).toBeInTheDocument();
  });

  it("renders AgentTimeline with real agent statuses", () => {
    const agents = [
      { agent_name: "Planner Agent", status: "completed", execution_time: 1.4, error_message: "" },
      { agent_name: "Research Agent", status: "running", execution_time: 0, error_message: "" },
    ];
    render(<AgentTimeline agents={agents} currentAgent="Research Agent" />);
    expect(screen.getByText("1. Planner Agent")).toBeInTheDocument();
    expect(screen.getByText("2. Research Agent")).toBeInTheDocument();
    expect(screen.getByText("Executed in 1.40s")).toBeInTheDocument();
  });

  it("submits HumanApprovalPanel decision with feedback", () => {
    const onDecision = vi.fn();
    render(
      <HumanApprovalPanel
        sourcesCount={5}
        statusData={{
          analysis_summary: { key_insights: ["LLM accuracy improved in radiology"] },
          verification_summary: { unsupported_claims: ["Unverified cost claim"], conflicting_information: [] },
        }}
        onDecision={onDecision}
        submitting={false}
      />
    );

    expect(screen.getByText(/Unverified cost claim/)).toBeInTheDocument();
    const textarea = screen.getByPlaceholderText(/Focus more on/i);
    fireEvent.change(textarea, { target: { value: "Proceed to report" } });
    fireEvent.click(screen.getByText("Approve & Generate Report"));
    expect(onDecision).toHaveBeenCalledWith("approved", "Proceed to report");
  });

  it("renders LandingPage hero heading and Start Research CTA", () => {
    render(
      <AuthProvider>
        <MemoryRouter>
          <LandingPage />
        </MemoryRouter>
      </AuthProvider>
    );
    expect(screen.getByText(/Research Smarter\./i)).toBeInTheDocument();
    expect(screen.getByText(/Discover Faster\./i)).toBeInTheDocument();
    expect(screen.getAllByText(/Start Research/i).length).toBeGreaterThan(0);
  });
});
