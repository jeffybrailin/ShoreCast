"use client";

interface Thought {
  type: string;
  tool?: string;
  agent?: string;
  status?: string;
  summary?: string;
}

const CREW = [
  { name: "Dispatcher", purpose: "Names the beach and the task." },
  { name: "Hydrographer", purpose: "Reads the marine forecast hours." },
  { name: "Naturalist", purpose: "Checks season and activity fit." },
  { name: "Concierge", purpose: "Looks up places already in the sources." },
  { name: "Warden", purpose: "Applies the forecast suitability score." },
  { name: "Navigator", purpose: "Writes the brief from those results." },
];

function tone(status?: string, summary?: string) {
  if (status === "failed" || status === "error") return "failed";
  if (status === "done" && summary && /unavailable|failed|error|no score/i.test(summary)) return "failed";
  if (status === "done") return "done";
  if (status === "start") return "running";
  return "waiting";
}

const TONE = {
  waiting: { mark: "·", color: "var(--c-subtle)" },
  running: { mark: "…", color: "var(--c-ocean)" },
  done: { mark: "✓", color: "#15803D" },
  failed: { mark: "!", color: "#B45309" },
};

export default function AgentCrew({ thoughts, active }: { thoughts: Thought[]; active?: boolean }) {
  const latest = new Map<string, Thought>();
  thoughts.forEach((thought) => {
    if (thought.type === "agent" && thought.agent) latest.set(thought.agent, thought);
  });
  const tools = thoughts.filter((thought) => thought.type === "tool_end" && thought.tool);
  const runningTool = thoughts.find((thought) => thought.type === "tool_start" && thought.tool && !tools.some((done) => done.tool === thought.tool));

  return (
    <ol className="w-full max-w-xl rounded-xl p-2 grid grid-cols-2 sm:grid-cols-3 gap-1.5" style={{ background: "var(--c-card-solid)", border: "1px solid var(--c-border)" }} aria-label="Coastal crew">
      {CREW.map((agent) => {
        const event = latest.get(agent.name);
        const state = tone(event?.status, event?.summary);
        const ink = TONE[state];
        return (
          <li key={agent.name} className="rounded-lg px-2 py-1.5 min-h-11" style={{ background: "var(--c-hover)" }}>
            <p className="text-[11px] font-semibold flex items-center gap-1" style={{ color: "var(--c-text)" }}>
              <span aria-hidden="true" style={{ color: ink.color }}>{ink.mark}</span>
              {agent.name}
            </p>
            <p className="text-[10px] leading-snug" style={{ color: "var(--c-muted)" }}>
              {event?.summary || (active && state === "waiting" ? "Waiting" : agent.purpose)}
            </p>
          </li>
        );
      })}
      {(runningTool || tools.length > 0) && (
        <li className="col-span-full text-[10px] px-1" style={{ color: "var(--c-muted)" }}>
          {runningTool?.tool ? `Running ${runningTool.tool.replace(/_/g, " ")}. ` : ""}
          {tools.length > 0 ? `Finished: ${tools.map((tool) => tool.tool?.replace(/_/g, " ")).join(", ")}.` : ""}
        </li>
      )}
    </ol>
  );
}
