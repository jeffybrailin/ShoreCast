"use client";

import { useEffect, useState } from "react";
import type { ForecastQuality } from "@/components/beach/ShoreTrust";
import type { TimelineHour } from "@/components/beach/ShoreTimeline";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export const PERSONAS = ["swim", "kids", "surf", "snorkel"] as const;
export type Persona = (typeof PERSONAS)[number];
export interface OfficialLink { name: string; url: string }
interface WindowBlock { start: string; end: string; status: string; reason: string; hours: number }
export interface LiveReport {
  beach_id: string;
  name: string;
  persona: Persona;
  source: string;
  available: boolean;
  fetched_at?: string | null;
  stale?: boolean;
  advisories?: Array<{ source: string; severity: string; message: string; note?: string }>;
  official_links?: OfficialLink[];
  score: { score: number; category: string; label?: string; color: string; missing?: string[] } | null;
  quality?: ForecastQuality;
  hours?: TimelineHour[];
  now: {
    time: string | null;
    status: string;
    reason: string;
    wave_height_m: number | null;
    wave_period_s: number | null;
    wave_direction_deg?: number | null;
    wind_speed_kmh: number | null;
    wind_direction_deg?: number | null;
    uv_index: number | null;
    temperature_c: number | null;
    onshore: boolean | null;
    sea_level_m: number | null;
    clock_aligned?: boolean;
  };
  windows: WindowBlock[];
  sea_level_lows: Array<{ time: string; height_m: number }>;
  error?: string;
}
type Snapshot = { key: string; report: LiveReport | null; error: string | null };
const unavailable = "The forecast service did not return a usable report. No current score is available.";

export function useLiveForecast(beachId: string | null, persona: Persona, revision = 0, intervalMs?: number) {
  const key = beachId ? JSON.stringify([beachId, persona, revision]) : null;
  const [snapshot, setSnapshot] = useState<Snapshot | null>(null);

  useEffect(() => {
    if (!beachId || !key) return;
    let active = true;
    let request: AbortController | null = null;
    let timer: ReturnType<typeof setTimeout> | undefined;
    const load = async () => {
      request = new AbortController();
      const deadline = setTimeout(() => request?.abort(), 20_000);
      try {
        const url = `${API_BASE}/api/live/${encodeURIComponent(beachId)}?persona=${persona}`;
        const response = await fetch(url, { cache: "no-store", signal: request.signal });
        if (!response.ok) throw new Error("Forecast request failed");
        const report = (await response.json()) as LiveReport;
        if (!report || report.beach_id !== beachId || report.persona !== persona) throw new Error("Wrong forecast");
        if (report.available !== false && (
          report.available !== true || !report.now || typeof report.now.reason !== "string" ||
          !report.score || !Number.isFinite(report.score.score) ||
          !Array.isArray(report.windows) || !Array.isArray(report.sea_level_lows)
        )) throw new Error("Incomplete forecast");
        if (active) setSnapshot({ key, report, error: null });
      } catch {
        if (active) setSnapshot({ key, report: null, error: unavailable });
      } finally {
        clearTimeout(deadline);
        if (active && intervalMs) timer = setTimeout(load, intervalMs);
      }
    };
    void load();
    return () => {
      active = false;
      request?.abort();
      clearTimeout(timer);
    };
  }, [beachId, key, persona, intervalMs]);

  const current = key && snapshot?.key === key ? snapshot : null;
  return {
    report: current?.report ?? null,
    error: current?.error ?? null,
    loading: Boolean(key && !current),
  };
}

export function isCurrentReading(report: LiveReport) {
  return report.available === true && !report.stale && report.now?.clock_aligned === true &&
    report.quality?.status !== "STALE" && report.quality?.status !== "UNAVAILABLE";
}
