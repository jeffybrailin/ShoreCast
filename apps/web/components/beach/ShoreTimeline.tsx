"use client";

import { useState } from "react";

export interface TimelineHour {
  iso: string;
  label: string;
  status: string;
  reason: string;
  wave_height_m: number | null;
  wave_period_s: number | null;
  wind_speed_kmh: number | null;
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
  return (
    <div className="rounded-2xl p-4" style={{ background: "var(--c-card)", border: "1px solid var(--c-border)" }}>
      <p className="text-xs font-black uppercase tracking-wide" style={{ color: "var(--c-text)" }}>Forecast timeline</p>
      <p className="text-[10px] mt-1" style={{ color: "var(--c-muted)" }}>
        Hours returned by the provider, in Asia/Kolkata. Nothing is drawn past that horizon.
      </p>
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
        Wave {reading(hour.wave_height_m, " m")} · period {reading(hour.wave_period_s, " s")} · wind {reading(hour.wind_speed_kmh, " km/h")} · UV {reading(hour.uv_index, "")} · model sea level {reading(hour.sea_level_m, " m")}
      </p>
    </div>
  );
}
