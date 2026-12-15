"use client";

interface AgentThoughtProps {
  type: string;
  tool?: string;
  input?: string;
  agent?: string;
  content?: string;
  status?: string;
  summary?: string;
}

export default function AgentThought({ type, tool, agent, status, summary }: AgentThoughtProps) {
  if (type === "start") {
    return (
      <div className="flex items-center gap-2 text-[11px] font-semibold mb-1" style={{ color: "var(--c-muted)" }}>
        <div className="w-1.5 h-1.5 rounded-full bg-amber-400 animate-pulse" />
        Coastal crew is assembling
      </div>
    );
  }
  if (type === "agent" && agent) {
    const done = status === "done";
    return (
      <div className="flex flex-col px-2.5 py-1 rounded-xl text-[10px] font-bold mr-1 mb-1 max-w-full"
        style={{
          background: done ? "rgba(34,197,94,0.12)" : "rgba(251,191,36,0.15)",
          border: done ? "1px solid rgba(34,197,94,0.25)" : "1px solid rgba(251,191,36,0.3)",
          color: done ? "#16A34A" : "#D97706",
        }}>
        <span>{done ? "✓" : "●"} {agent}</span>
        {summary && <span className="font-medium opacity-80">{summary}</span>}
      </div>
    );
  }
  if (type === "tool_start" && tool) {
    const label = tool.replace(/_/g, " ");
    return (
      <div className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-[10px] font-bold mr-1 mb-1"
        style={{ background: "rgba(251,191,36,0.15)", border: "1px solid rgba(251,191,36,0.3)", color: "#D97706" }}>
        <span>{label}</span>
      </div>
    );
  }
  if (type === "tool_end" && tool) {
    return (
      <div className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-[10px] font-bold mr-1 mb-1"
        style={{ background: "rgba(34,197,94,0.12)", border: "1px solid rgba(34,197,94,0.25)", color: "#16A34A" }}>
        <span>✓ {tool.replace(/_/g, " ")}</span>
      </div>
    );
  }
  return null;
}
