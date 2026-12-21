"use client";

import { useEffect, useState } from "react";
import { Waves, Wind, Sun, Thermometer } from "lucide-react";
import ShoreTrust, { type ForecastQuality } from "./ShoreTrust";
import ShoreTimeline, { type TimelineHour } from "./ShoreTimeline";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

interface WindowBlock {
  start: string;
  end: string;
  status: "open" | "caution" | "closed" | string;
  reason: string;
  hours: number;
}

interface LiveReport {
  name: string;
  persona: string;
  source: string;
  available?: boolean;
  fetched_at?: string | null;
  stale?: boolean;
  advisories?: Array<{ source: string; severity: string; message: string; note?: string }>;
  score: { score: number; category: string; label?: string; color: string; missing?: string[] } | null;
  quality?: ForecastQuality;
  hours?: TimelineHour[];
  now: {
    time: string | null;
    status: string;
    reason: string;
    wave_height_m: number | null;
    wave_period_s: number | null;
    wind_speed_kmh: number | null;
    uv_index: number | null;
    temperature_c: number | null;
    onshore: boolean | null;
    sea_level_m: number | null;
  };
  windows: WindowBlock[];
  sea_level_lows: Array<{ time: string; height_m: number }>;
  error?: string;
}

const STATUS_COLOR: Record<string, string> = {
  open: "#10B981",
  caution: "#F59E0B",
  closed: "#EF4444",
};

const PERSONAS = ["swim", "kids", "surf", "snorkel"] as const;

export default function LiveConditions({ beachId }: { beachId: string }) {
  const [report, setReport] = useState<LiveReport | null>(null);
  const [error, setError] = useState("");
  const [persona, setPersona] = useState<(typeof PERSONAS)[number]>("swim");

  useEffect(() => {
    let stop = false;
    const load = async () => {
      try {
        const res = await fetch(`${API_BASE}/api/live/${beachId}?persona=${persona}`, { cache: "no-store" });
        if (!res.ok) throw new Error("Live feed failed");
        const data = await res.json();
        if (!stop) {
          if (data && (data.available === false || data.score || data.now)) {
            setReport(data);
            setError("");
          } else if (data?.error) {
            setError(String(data.error));
          } else {
            setReport(data);
            setError("");
          }
        }
      } catch {
        if (!stop) setError("Live marine feed is offline. Start the API on port 8000.");
      }
    };
    load();
    const timer = setInterval(load, 60000);
    return () => {
      stop = true;
      clearInterval(timer);
    };
  }, [beachId, persona]);

  if (error && !report) {
    return (
      <div className="rounded-2xl p-4 text-sm" style={{ background: "var(--c-card)", border: "1px solid var(--c-border)", color: "var(--c-muted)" }}>
        {error}
      </div>
    );
  }
  if (report && report.available === false) {
    return (
      <div className="rounded-2xl p-4 text-sm" style={{ background: "var(--c-card)", border: "1px solid var(--c-border)", color: "var(--c-muted)" }}>
        <p className="text-xs font-black uppercase tracking-wide" style={{ color: "var(--c-text)" }}>Forecast unavailable</p>
        <p className="mt-1">{report.error || "Open-Meteo did not return a usable marine forecast. No safety score was calculated."}</p>
      </div>
    );
  }
  if (!report || !report.score) {
    return (
      <div className="rounded-2xl p-4 text-sm" style={{ background: "var(--c-card)", border: "1px solid var(--c-border)", color: "var(--c-muted)" }}>
        Hydrographer is reading the next 48 hours…
      </div>
    );
  }

  const score = report.score;
  const now = report.now;
  const shore = now.onshore == null ? "direction unknown" : now.onshore ? "onshore" : "offshore or cross-shore";
  const stats = [
    { label: "Wave", value: now.wave_height_m == null ? "—" : String(now.wave_height_m), unit: "m", Icon: Waves, color: "#06B6D4" },
    { label: "Wind", value: now.wind_speed_kmh == null ? "—" : String(now.wind_speed_kmh), unit: "", Icon: Wind, color: "#8B5CF6" },
    { label: "UV", value: now.uv_index == null ? "—" : String(now.uv_index), unit: "", Icon: Sun, color: "#F59E0B" },
    { label: "Temp", value: now.temperature_c == null ? "—" : String(now.temperature_c), unit: "°C", Icon: Thermometer, color: "#EF4444" },
  ];

  const label = score.label || score.category;
  return (
    <div className="space-y-4">
      <div className="flex flex-wrap gap-2">
        {PERSONAS.map((item) => (
          <button
            key={item}
            type="button"
            onClick={() => setPersona(item)}
            className="rounded-full px-3 py-1 text-[10px] font-black uppercase"
            style={{
              background: persona === item ? "var(--c-text)" : "var(--c-card)",
              color: persona === item ? "var(--c-bg)" : "var(--c-muted)",
              border: "1px solid var(--c-border)",
            }}
          >
            {item}
          </button>
        ))}
      </div>
      <ShoreTrust quality={report.quality} />
      <div className="rounded-2xl p-4" style={{ background: "var(--c-card)", border: "1px solid var(--c-border)" }}>
        <div className="flex items-center justify-between mb-3">
          <div>
            <p className="text-xs font-black uppercase tracking-wide" style={{ color: "var(--c-text)" }}>Live Warden score</p>
            <p className="text-[10px] mt-1" style={{ color: "var(--c-muted)" }}>
              {report.source || "open-meteo"} forecast · {now.time || "now"} · {shore}
              {report.fetched_at ? ` · updated ${report.fetched_at}` : ""}
              {report.stale ? " · cached" : ""}
            </p>
          </div>
          <span className="text-xl font-black" style={{ fontFamily: "var(--font-display)", color: score.color }}>
            {score.score}<span className="text-sm font-normal">/100</span>
          </span>
        </div>
        <div className="w-full h-2.5 rounded-full overflow-hidden" style={{ background: "var(--c-hover)" }}>
          <div className="h-full rounded-full" style={{ width: `${Math.max(0, Math.min(100, score.score))}%`, background: score.color }} />
        </div>
        <p className="text-[10px] mt-2" style={{ color: "var(--c-muted)" }}>
          {label} for {report.persona}. Not an official advisory and not permission to enter the water. {now.reason}
          {score.missing && score.missing.length > 0 ? ` Missing from this forecast: ${score.missing.join(", ")}.` : ""}
          {now.wave_period_s != null ? ` Period ${now.wave_period_s}s.` : ""}
        </p>
      </div>

      <div className="grid grid-cols-4 gap-2">
        {stats.map(({ label, value, unit, Icon, color }) => (
          <div key={label} className="rounded-2xl p-3 text-center" style={{ background: "var(--c-card)", border: "1px solid var(--c-border)" }}>
            <div className="flex justify-center mb-2">
              <div className="w-7 h-7 rounded-xl flex items-center justify-center" style={{ background: `${color}18` }}>
                <Icon className="w-3.5 h-3.5" style={{ color }} />
              </div>
            </div>
            <p className="text-base font-black" style={{ fontFamily: "var(--font-display)", color: "var(--c-text)" }}>
              {value}<span className="text-xs font-normal" style={{ color: "var(--c-muted)" }}>{unit}</span>
            </p>
            <p className="text-[8px] uppercase tracking-wider mt-0.5" style={{ color: "var(--c-muted)" }}>{label}</p>
          </div>
        ))}
      </div>

      <div>
        <h2 className="text-sm font-black uppercase tracking-wide mb-3 flex items-center gap-2" style={{ fontFamily: "var(--font-display)", color: "var(--c-text)" }}>
          <Waves className="w-4 h-4" style={{ color: "#06B6D4" }} /> Swim windows
        </h2>
        <div className="space-y-2">
          {report.windows.length === 0 && (
            <p className="text-xs" style={{ color: "var(--c-muted)" }}>No hourly windows in this forecast.</p>
          )}
          {report.windows.map((window) => {
            const color = STATUS_COLOR[window.status] || "#64748B";
            const span = window.start === window.end ? window.start : `${window.start} – ${window.end}`;
            return (
              <div key={`${window.start}-${window.status}`} className="rounded-2xl px-3 py-2.5 flex items-start gap-3"
                style={{ background: "var(--c-card)", border: "1px solid var(--c-border)" }}>
                <span className="text-[10px] font-black uppercase px-2 py-1 rounded-full shrink-0" style={{ background: `${color}18`, color }}>
                  {window.status}
                </span>
                <div>
                  <p className="text-xs font-bold" style={{ color: "var(--c-text)" }}>{span}</p>
                  <p className="text-[11px]" style={{ color: "var(--c-muted)" }}>{window.reason}</p>
                </div>
              </div>
            );
          })}
        </div>
        {report.advisories?.[0] && (
          <p className="text-[10px] mt-2" style={{ color: "var(--c-muted)" }}>
            {report.advisories[0].source} headline ({report.advisories[0].severity}): {report.advisories[0].message}. {report.advisories[0].note}
          </p>
        )}
        <ShoreTimeline hours={report.hours || []} />
        {report.sea_level_lows?.[0] && (
          <p className="text-[10px] mt-2" style={{ color: "var(--c-muted)" }}>
            Next lower model sea level: {report.sea_level_lows[0].time} ({report.sea_level_lows[0].height_m} m). This is not a port tide table.
          </p>
        )}
      </div>
    </div>
  );
}
