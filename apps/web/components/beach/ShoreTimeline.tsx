"use client";

import { useState } from "react";

export interface TimelineHour {
  iso: string;
  label: string;
  status: string;
  reason: string;
  wave_height_m: number | null;
  wave_period_s: number | null;
  wave_direction_deg?: number | null;
  wind_speed_kmh: number | null;
  wind_direction_deg?: number | null;
  uv_index: number | null;
  sea_level_m: number | null;
  temperature_c?: number | null;
}

function reading(value: number | null | undefined, unit: string) {
  return value == null ? "—" : `${value}${unit}`;
}

export default function ShoreTimeline({ hours }: { hours: TimelineHour[] }) {
  const [selected, setSelected] = useState(0);
  if (!hours.length) return null;
  const hour = hours[Math.min(selected, hours.length - 1)];
  const present = hours.map((item) => item.wave_height_m).filter((value): value is number => value != null);
  const peak = present.length ? Math.max(...present, 0.2) : 1;
  return (
    <div className="rounded-2xl p-4" style={{ background: "var(--c-card)", border: "1px solid var(--c-border)" }}>
      <p className="text-xs font-black uppercase tracking-wide" style={{ color: "var(--c-text)" }}>Forecast timeline</p>
      <p className="text-[10px] mt-1" style={{ color: "var(--c-muted)" }}>
        Open-Meteo forecast hours in Asia/Kolkata. These are not observed measurements. Missing readings stay blank.
      </p>
      <div className="mt-3 flex items-end gap-0.5 h-16 overflow-x-auto" role="img" aria-label="Forecast wave height by hour">
        {hours.map((item, index) => {
          const height = item.wave_height_m == null ? 0 : Math.max(4, (item.wave_height_m / peak) * 56);
          return (
            <button
              key={`${item.iso}-bar`}
              type="button"
              title={item.wave_height_m == null ? `${item.label}: wave height missing` : `${item.label}: ${item.wave_height_m} m`}
              onClick={() => setSelected(index)}
              className="shrink-0 w-2 rounded-sm"
              style={{
                height: item.wave_height_m == null ? 8 : height,
                background: index === selected ? "var(--c-ocean)" : item.wave_height_m == null ? "var(--c-border)" : "rgba(2,132,199,0.45)",
              }}
            />
          );
        })}
      </div>
      <div className="mt-3 flex gap-1 overflow-x-auto pb-1">
        {hours.map((item, index) => {
          const active = index === selected;
          return (
            <button
              key={item.iso}
              type="button"
              onClick={() => setSelected(index)}
              className="shrink-0 rounded-lg px-2 py-1 text-[10px] font-bold"
              style={{
                background: active ? "var(--c-text)" : "var(--c-hover)",
                color: active ? "var(--c-bg)" : "var(--c-muted)",
              }}
            >
              {item.label}
            </button>
          );
        })}
      </div>
      <p className="text-xs font-bold mt-3" style={{ color: "var(--c-text)" }}>{hour.label} · {hour.status}</p>
      <p className="text-[11px] mt-1" style={{ color: "var(--c-muted)" }}>{hour.reason}</p>
      <p className="text-[11px] mt-2" style={{ color: "var(--c-text)" }}>
        Wave {reading(hour.wave_height_m, " m")} · period {reading(hour.wave_period_s, " s")} · swell {hour.wave_direction_deg == null ? "—" : `${hour.wave_direction_deg}°`} · wind {reading(hour.wind_speed_kmh, " km/h")} {hour.wind_direction_deg == null ? "" : `${hour.wind_direction_deg}°`} · UV {reading(hour.uv_index, "")} · model sea level {reading(hour.sea_level_m, " m")}
      </p>
    </div>
  );
}
