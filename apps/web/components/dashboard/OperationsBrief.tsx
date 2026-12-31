"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { ALL_BEACHES } from "@/lib/beaches-data";
import { apiBase, authorizedSession, sessionHeaders } from "@/lib/session";

interface Score {
  score: number;
  category: string;
  label?: string;
  color: string;
  missing?: string[];
}

interface LiveNow {
  time: string | null;
  wave_height_m: number | null;
  wave_period_s: number | null;
  wave_direction_deg?: number | null;
  wind_speed_kmh: number | null;
  wind_direction_deg?: number | null;
  uv_index: number | null;
  temperature_c: number | null;
  onshore: boolean | null;
}

interface Advisory {
  source?: string;
  severity?: string;
  message?: string;
}

interface LiveReport {
  available?: boolean;
  name?: string;
  source?: string;
  fetched_at?: string | null;
  stale?: boolean;
  error?: string;
  advisories?: Advisory[];
  official_advisories?: Advisory[];
  score: Score | null;
  now?: LiveNow;
}

interface PlanRow {
  id: string;
  title: string;
  destination: string;
  status: string;
}

const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

function reading(value: number | null | undefined, unit: string) {
  return value == null ? "—" : `${value}${unit}`;
}

function compass(deg: number | null | undefined) {
  if (deg == null) return "—";
  const names = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"];
  return `${names[Math.round(deg / 45) % 8]} ${Math.round(deg)}°`;
}

function updated(value?: string | null) {
  if (!value) return "Update time not in this response";
  const parsed = new Date(value);
  if (Number.isNaN(parsed.getTime())) return value;
  return parsed.toLocaleString("en-IN", {
    timeZone: "Asia/Kolkata",
    day: "numeric",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
  });
}

function Metric({ label, value, hint }: { label: string; value: string; hint: string }) {
  return (
    <div className="rounded-xl px-3 py-2.5 min-h-[72px]" style={{ background: "var(--c-hover)", border: "1px solid var(--c-border)" }}>
      <p className="text-[10px] font-semibold uppercase tracking-wide" style={{ color: "var(--c-muted)" }}>{label}</p>
      <p className="text-lg font-semibold leading-tight mt-1" style={{ fontFamily: "var(--font-display)", color: "var(--c-text)" }}>{value}</p>
      <p className="text-[10px] mt-0.5" style={{ color: "var(--c-subtle)" }}>{hint}</p>
    </div>
  );
}

export function PlansStrip() {
  const [plans, setPlans] = useState<PlanRow[] | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    let stop = false;
    authorizedSession()
      .then(async (session) => {
        const response = await fetch(`${apiBase()}/api/itinerary/user/${session.sessionId}`, {
          headers: sessionHeaders(session.sessionId, session.token),
        });
        if (!response.ok) throw new Error("plans");
        const data = await response.json();
        if (!stop) setPlans(data.itineraries || []);
      })
      .catch(() => {
        if (!stop) setError("Saved itineraries could not be loaded.");
      });
    return () => { stop = true; };
  }, []);

  return (
    <section className="rounded-xl p-4" style={{ background: "var(--c-card-solid)", border: "1px solid var(--c-border)" }}>
      <div className="flex items-center justify-between gap-3 mb-3">
        <h2 className="text-sm font-semibold" style={{ color: "var(--c-text)" }}>Saved itineraries</h2>
        <Link href="/itinerary" className="text-xs font-semibold" style={{ color: "var(--c-ocean)" }}>Open planner</Link>
      </div>
      {error && <p className="text-sm" style={{ color: "var(--c-muted)" }}>{error}</p>}
      {plans === null && !error && <p className="text-sm" style={{ color: "var(--c-muted)" }}>Loading saved plans…</p>}
      {plans && plans.length === 0 && (
        <p className="text-sm" style={{ color: "var(--c-muted)" }}>No itineraries saved for this browser session.</p>
      )}
      {plans && plans.length > 0 && (
        <ul className="grid sm:grid-cols-2 lg:grid-cols-3 gap-2">
          {plans.slice(0, 3).map((plan) => (
            <li key={plan.id}>
              <Link href="/itinerary" className="block rounded-lg px-3 py-2 min-h-11" style={{ background: "var(--c-hover)" }}>
                <p className="text-sm font-semibold truncate" style={{ color: "var(--c-text)" }}>{plan.title}</p>
                <p className="text-[11px]" style={{ color: "var(--c-muted)" }}>{plan.destination} · {plan.status}</p>
              </Link>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

export default function OperationsBrief({ beachId }: { beachId: string }) {
  const beach = ALL_BEACHES.find((item) => item.id === beachId);
  const [report, setReport] = useState<LiveReport | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    let stop = false;
    setReport(null);
    setError("");
    const load = async () => {
      try {
        const response = await fetch(`${API}/api/live/${beachId}?persona=swim`, { cache: "no-store" });
        if (!response.ok) throw new Error("Live feed failed");
        const data = await response.json();
        if (!stop) setReport(data);
      } catch {
        if (!stop) setError("Live marine feed is offline. Start the API on port 8000.");
      }
    };
    load();
    const timer = setInterval(load, 60000);
    return () => { stop = true; clearInterval(timer); };
  }, [beachId]);

  const advisories = [
    ...(report?.official_advisories || []),
    ...(report?.advisories || []),
  ].filter((item) => item.message);
  const score = report?.score;
  const now = report?.now;
  const shore = now?.onshore == null ? "direction unknown" : now.onshore ? "onshore swell" : "offshore or cross-shore";

  return (
    <section className="rounded-xl p-4 flex flex-col gap-3" style={{ background: "var(--c-card-solid)", border: "1px solid var(--c-border)" }} aria-live="polite">
      <div className="flex flex-col items-start gap-3 sm:flex-row sm:items-start sm:justify-between">
        <div>
          <p className="text-[10px] font-semibold uppercase tracking-wide" style={{ color: "var(--c-muted)" }}>Selected beach</p>
          <h2 className="text-lg font-semibold leading-tight" style={{ fontFamily: "var(--font-display)", color: "var(--c-text)" }}>
            {beach?.name || report?.name || "Beach"}
          </h2>
          <p className="text-xs" style={{ color: "var(--c-muted)" }}>{beach?.state}{beach?.region ? ` · ${beach.region}` : ""}</p>
        </div>
        {beach && (
          <Link href={`/beach/${beach.id}`} className="text-xs font-semibold shrink-0 px-3 py-2 rounded-lg min-h-11 inline-flex items-center" style={{ background: "var(--c-text)", color: "var(--c-bg)" }}>
            Beach detail
          </Link>
        )}
      </div>

      {error && <p className="text-sm" style={{ color: "var(--c-muted)" }}>{error}</p>}
      {!error && !report && <p className="text-sm" style={{ color: "var(--c-muted)" }}>Reading the live forecast…</p>}
      {report?.available === false && (
        <p className="text-sm" style={{ color: "var(--c-text)" }}>
          Forecast unavailable. {report.error || "No safety score was calculated."}
        </p>
      )}

      {report && report.available !== false && (
        <>
          <p className="text-[11px]" style={{ color: "var(--c-muted)" }}>
            {report.source || "open-meteo"} forecast
            {report.stale ? " · cached" : ""}
            {" · "}{updated(report.fetched_at)} IST
            {now?.time ? ` · hour ${now.time}` : ""}
          </p>
          <div className="grid grid-cols-2 gap-2">
            <Metric label="Wave" value={reading(now?.wave_height_m, " m")} hint="Forecast height" />
            <Metric label="Period" value={reading(now?.wave_period_s, " s")} hint={compass(now?.wave_direction_deg)} />
            <Metric label="Wind" value={reading(now?.wind_speed_kmh, " km/h")} hint={compass(now?.wind_direction_deg)} />
            <Metric label="Weather" value={reading(now?.temperature_c, "°C")} hint={now?.uv_index == null ? "UV —" : `UV ${now.uv_index}`} />
          </div>
          <div className="rounded-xl px-3 py-3" style={{ border: "1px solid var(--c-border)" }}>
            <p className="text-[10px] font-semibold uppercase tracking-wide" style={{ color: "var(--c-muted)" }}>Forecast suitability</p>
            {score ? (
              <p className="text-sm mt-1" style={{ color: "var(--c-text)" }}>
                <span className="font-semibold" style={{ color: score.color }}>{score.label || score.category} {score.score}/100</span>
                {" "}for swim. {shore}. Not an official advisory.
              </p>
            ) : (
              <p className="text-sm mt-1" style={{ color: "var(--c-muted)" }}>No score in this response.</p>
            )}
            {score?.missing && score.missing.length > 0 && (
              <p className="text-[11px] mt-1" style={{ color: "var(--c-muted)" }}>Missing from this forecast: {score.missing.join(", ")}.</p>
            )}
          </div>
        </>
      )}

      <div>
        <p className="text-[10px] font-semibold uppercase tracking-wide mb-1" style={{ color: "var(--c-muted)" }}>Official advisories</p>
        {advisories.length === 0 ? (
          <p className="text-xs leading-relaxed" style={{ color: "var(--c-muted)" }}>
            No official bulletin is attached to this forecast. An empty feed is not an all-clear.
            {" "}
            <a href="https://incois.gov.in/" className="underline" style={{ color: "var(--c-ocean)" }}>INCOIS</a>
            {" · "}
            <a href="https://mausam.imd.gov.in/" className="underline" style={{ color: "var(--c-ocean)" }}>IMD</a>
          </p>
        ) : (
          <ul className="space-y-1">
            {advisories.slice(0, 3).map((item, index) => (
              <li key={`${item.source}-${index}`} className="text-xs" style={{ color: "var(--c-text)" }}>
                {item.source || "Advisory"}{item.severity ? ` · ${item.severity}` : ""}: {item.message}
              </li>
            ))}
          </ul>
        )}
      </div>
    </section>
  );
}
