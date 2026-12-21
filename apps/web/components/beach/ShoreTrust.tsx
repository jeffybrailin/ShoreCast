"use client";

export interface ForecastQuality {
  provider?: string;
  retrieved_at?: string | null;
  valid_time?: string | null;
  status?: string;
  missing?: string[];
  official_advisory?: string;
  limitations?: string[];
}

const TONE: Record<string, string> = {
  CURRENT: "#0F766E",
  AGING: "#B45309",
  STALE: "#B45309",
  PARTIAL: "#B45309",
  UNAVAILABLE: "#B91C1C",
};

export default function ShoreTrust({ quality }: { quality?: ForecastQuality | null }) {
  if (!quality) return null;
  const status = quality.status || "UNAVAILABLE";
  const color = TONE[status] || "#57534E";
  const missing = quality.missing || [];
  return (
    <div className="rounded-2xl p-4 text-sm" style={{ background: "var(--c-card)", border: "1px solid var(--c-border)" }}>
      <div className="flex items-center justify-between gap-3">
        <p className="text-xs font-black uppercase tracking-wide" style={{ color: "var(--c-text)" }}>ShoreTrust</p>
        <span className="text-[10px] font-black uppercase px-2 py-1 rounded-full" style={{ color, background: `${color}18` }}>{status}</span>
      </div>
      <p className="text-[11px] mt-2" style={{ color: "var(--c-muted)" }}>
        {quality.provider || "unknown provider"}
        {quality.retrieved_at ? ` · retrieved ${quality.retrieved_at}` : ""}
        {quality.valid_time ? ` · first hour ${quality.valid_time}` : ""}
      </p>
      <p className="text-[11px] mt-1" style={{ color: "var(--c-muted)" }}>
        Official swim advisory: {quality.official_advisory || "unavailable"}.
        {missing.length ? ` Missing: ${missing.join(", ")}.` : status === "UNAVAILABLE" ? " No score was produced." : ""}
      </p>
      {quality.limitations?.[0] && (
        <p className="text-[11px] mt-1" style={{ color: "var(--c-muted)" }}>{quality.limitations[0]}</p>
      )}
    </div>
  );
}
