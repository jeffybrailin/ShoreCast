"use client";

import { useState } from "react";
import { ArrowRight, RefreshCw, Waves } from "lucide-react";
import Link from "next/link";
import OfficialAdvisories from "@/components/beach/OfficialAdvisories";
import ShoreTrust from "@/components/beach/ShoreTrust";
import { isCurrentReading, useLiveForecast } from "@/hooks/useLiveForecast";
import { ALL_BEACHES } from "@/lib/beaches-data";

function reading(value: number | null | undefined, unit: string) {
  return typeof value === "number" && Number.isFinite(value) ? `${value} ${unit}` : "Unavailable";
}

export default function WeatherPanel({ beachId, onBeachChange }: { beachId: string; onBeachChange: (id: string) => void }) {
  const [selection, setSelection] = useState({ id: "", revision: 0 });
  const beach = ALL_BEACHES.find((item) => item.id === beachId);
  const checked = selection.id === beachId && Boolean(beach);
  const { report, error, loading } = useLiveForecast(checked ? beachId : null, "swim", selection.revision);
  const current = report && isCurrentReading(report);
  const metrics = current ? [
    ["Waves", reading(report.now.wave_height_m, "m")],
    ["Period", reading(report.now.wave_period_s, "s")],
    ["Wind", reading(report.now.wind_speed_kmh, "km/h")],
    ["Weather", reading(report.now.temperature_c, "°C")],
    ["UV index", reading(report.now.uv_index, "")],
  ] : [];

  function checkForecast() {
    if (beach) setSelection((last) => ({ id: beachId, revision: last.revision + 1 }));
  }

  return (
    <section aria-labelledby="forecast-overview" id="forecast" className="min-w-0 rounded-2xl p-4 md:p-5 space-y-4"
      style={{ background: "var(--c-card-solid)", border: "1px solid var(--c-border)" }}>
      <h2 id="forecast-overview" className="flex items-center gap-2 font-bold text-base" style={{ color: "var(--c-text)" }}>
        <Waves className="w-5 h-5" aria-hidden="true" style={{ color: "var(--c-ocean)" }} /> Forecast overview
      </h2>
      <form className="min-w-0 flex flex-col sm:flex-row sm:items-end gap-2"
        onSubmit={(event) => { event.preventDefault(); checkForecast(); }}>
        <label className="block flex-1 min-w-0 text-xs font-semibold" style={{ color: "var(--c-text)" }}>
          Beach to check
          <select value={beachId} onChange={(event) => { onBeachChange(event.target.value); setSelection({ id: "", revision: 0 }); }}
            className="mt-1 min-h-11 w-full rounded-lg px-3 text-sm"
            style={{ background: "var(--c-bg)", color: "var(--c-text)", border: "1px solid var(--c-border)" }}>
            <option value="">Choose a beach</option>
            {ALL_BEACHES.map(({ id, name, state }) => <option value={id} key={id}>{name} · {state}</option>)}
          </select>
        </label>
        <button type="submit" disabled={!beach || loading} className="min-h-11 shrink-0 rounded-lg px-4 text-sm font-bold inline-flex items-center justify-center gap-2 disabled:opacity-50"
          style={{ background: "var(--c-text)", color: "var(--c-bg)" }}>
          <RefreshCw className="w-4 h-4" aria-hidden="true" /> {checked && !loading ? "Refresh forecast" : "Check forecast"}
        </button>
      </form>
      <div role="status" className="space-y-2 text-sm" style={{ color: "var(--c-muted)" }}>
        {!checked && <p>Choose a beach and check its forecast. Catalog scores are not forecasts.</p>}
        {loading && <p>Checking the forecast for {beach?.name}…</p>}
        {checked && (error || report?.available === false) && <p><strong style={{ color: "var(--c-text)" }}>Forecast unavailable.</strong> No current reading or score is shown.</p>}
        {report?.available && !current && <p><strong style={{ color: "var(--c-text)" }}>No current forecast.</strong> The returned forecast is stale or does not cover the current hour.</p>}
        {current && (
          <>
            <p><strong style={{ color: "var(--c-text)" }}>{beach?.name}</strong> · {report.source || "Forecast provider unavailable"} · {report.now.time || "Forecast time unavailable"}</p>
            <dl className="grid grid-cols-3 gap-2">
              {metrics.map(([label,value]) => (
                <div className="min-w-0 rounded-lg p-2" key={label} style={{ background: "var(--c-hover)" }}>
                  <dt className="text-xs">{label}</dt><dd className="font-bold break-words" style={{ color: "var(--c-text)" }}>{value.trim()}</dd>
                </div>
              ))}
            </dl>
            <p>Modelled readings, not observed conditions or a swimming clearance.</p>
            {report.score && (
              <p>{report.score.label || report.score.category} {report.score.score}/100 for swim. Not an official advisory.</p>
            )}
          </>
        )}
      </div>
      {report?.quality && <ShoreTrust quality={report.quality} />}
      <OfficialAdvisories links={report?.official_links} />
      {beach && <div className="flex flex-wrap gap-x-4 gap-y-2">
        <Link href={`/beach/${beach.id}`} className="inline-flex items-center gap-1 text-sm font-bold underline underline-offset-2">View hourly forecast <ArrowRight className="w-4 h-4" aria-hidden="true" /></Link>
        <Link href={`/compare?ids=${beach.id}`} className="text-sm font-bold underline underline-offset-2">Compare this beach</Link>
      </div>}
    </section>
  );
}
