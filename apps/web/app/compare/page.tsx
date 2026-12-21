"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { ALL_BEACHES } from "@/lib/beaches-data";
import BottomNav from "@/components/layout/BottomNav";
import { Suspense } from "react";
import OfficialAdvisories from "@/components/beach/OfficialAdvisories";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
const PERSONAS = ["swim", "kids", "surf", "snorkel", "family"] as const;

interface Compared {
  id: string;
  name: string;
  state: string;
  available?: boolean;
  error?: string | null;
  score?: { score: number; label?: string; category: string; missing?: string[] } | null;
  now?: {
    clock_aligned?: boolean;
    wave_height_m: number | null;
    wind_speed_kmh: number | null;
    uv_index: number | null;
    temperature_c: number | null;
  };
  quality?: { status?: string; retrieved_at?: string | null; official_advisory?: string };
}

function shown(value: number | null | undefined, suffix = "") {
  return typeof value === "number" && Number.isFinite(value) ? `${value}${suffix}` : "—";
}

function current(row: Compared) {
  return row.available === true && row.now?.clock_aligned === true &&
    row.quality?.status !== "STALE" && row.quality?.status !== "UNAVAILABLE";
}

function reading(row: Compared) {
  return current(row) ? row.now : undefined;
}

function verdict(row: Compared): string {
  if (current(row) && row.score && Number.isFinite(row.score.score)) {
    return `${row.score.label || "Forecast assessment"} ${row.score.score}/100`;
  }
  return row.available ? "No current forecast. No score." : "Forecast unavailable. No score.";
}

function CompareScreen() {
  const params = useSearchParams();
  const initial = [...new Set((params.get("ids") || "").split(",").map((item) => item.trim()))]
    .filter((id) => ALL_BEACHES.some((beach) => beach.id === id)).slice(0, 4);
  const [selected, setSelected] = useState<string[]>(initial);
  const [query, setQuery] = useState("");
  const [persona, setPersona] = useState<(typeof PERSONAS)[number]>("swim");
  const [result, setResult] = useState<{ key: string; rows: Compared[]; error: string } | null>(null);
  const key = selected.length ? JSON.stringify([selected, persona]) : null;
  const snapshot = result?.key === key ? result : null;
  const rows = useMemo(() => snapshot?.rows || [], [snapshot]);
  const error = snapshot?.error || "";
  const loading = Boolean(key && !snapshot);

  const matches = useMemo(() => {
    const text = query.trim().toLowerCase();
    if (text.length < 2) return [];
    return ALL_BEACHES.filter((beach) => beach.name.toLowerCase().includes(text) || beach.state.toLowerCase().includes(text)).slice(0, 8);
  }, [query]);

  useEffect(() => {
    if (!key) return;
    let active = true;
    const request = new AbortController();
    const timeout = setTimeout(() => request.abort(), 20_000);
    const load = async () => {
      try {
        const params = new URLSearchParams({ ids: selected.join(","), persona });
        const response = await fetch(`${API_BASE}/api/compare?${params}`, { cache: "no-store", signal: request.signal });
        if (!response.ok) throw new Error("Compare failed");
        const body = await response.json();
        if (active) setResult({
          key,
          rows: Array.isArray(body.beaches) ? body.beaches.filter((row: Compared) => row && selected.includes(row.id)) : [],
          error: typeof body.error === "string" ? body.error : "",
        });
      } catch {
        if (active) setResult({ key, rows: [], error: "Forecast comparison unavailable. No current score." });
      } finally {
        clearTimeout(timeout);
      }
    };
    void load();
    return () => {
      active = false;
      request.abort();
      clearTimeout(timeout);
    };
  }, [key, selected, persona]);

  const tradeoff = useMemo(() => {
    const ready = rows.filter((row) => current(row) && typeof row.now?.wave_height_m === "number" && Number.isFinite(row.now.wave_height_m));
    if (ready.length < 2) return "At least two beaches need a current wave forecast before a comparison is useful.";
    const calmest = [...ready].sort((a, b) => (a.now?.wave_height_m || 0) - (b.now?.wave_height_m || 0))[0];
    const partial = rows.filter((row) => row.quality?.status === "PARTIAL" || row.quality?.status === "UNAVAILABLE");
    const caution = partial.length ? " Incomplete forecasts are not a reason to enter the water." : "";
    return `${calmest.name} has the lower wave reading in this forecast (${calmest.now?.wave_height_m} m). That compares the forecast. It is not a swimming clearance.${caution}`;
  }, [rows]);

  const add = (id: string) => {
    setSelected((current) => current.includes(id) || current.length >= 4 ? current : [...current, id]);
    setQuery("");
  };

  return (
    <div className="min-h-screen pb-24" style={{ background: "var(--c-bg)", color: "var(--c-text)" }}>
      <header className="px-4 py-4 flex items-center justify-between" style={{ borderBottom: "1px solid var(--c-border)" }}>
        <div>
          <p className="text-sm font-black">ShoreCompare</p>
          <p className="text-[10px] uppercase tracking-widest" style={{ color: "var(--c-muted)" }}>Up to four live forecasts</p>
        </div>
        <Link href="/dashboard" className="text-xs font-bold underline">Home</Link>
      </header>
      <main className="max-w-5xl mx-auto px-4 py-5 space-y-4">
        <div className="flex flex-wrap gap-2">
          {PERSONAS.map((item) => (
            <button key={item} type="button" onClick={() => setPersona(item)} className="rounded-full px-3 py-1 text-[10px] font-black uppercase" style={{ background: persona === item ? "var(--c-text)" : "var(--c-card)", color: persona === item ? "var(--c-bg)" : "var(--c-muted)", border: "1px solid var(--c-border)" }}>
              {item}
            </button>
          ))}
        </div>
        <label className="block text-xs font-bold" htmlFor="beach-search">Add a beach</label>
        <input id="beach-search" value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Marina, Elliot, Kudle" className="w-full rounded-xl px-3 py-2 text-sm" style={{ background: "var(--c-card)", border: "1px solid var(--c-border)", color: "var(--c-text)" }} />
        {matches.length > 0 && (
          <div className="rounded-xl overflow-hidden" style={{ border: "1px solid var(--c-border)" }}>
            {matches.map((beach) => (
              <button key={beach.id} type="button" onClick={() => add(beach.id)} className="block w-full text-left px-3 py-2 text-sm" style={{ background: "var(--c-card)", color: "var(--c-text)" }}>
                {beach.name} · {beach.state}
              </button>
            ))}
          </div>
        )}
        <div className="flex flex-wrap gap-2">
          {selected.map((id) => {
            const beach = ALL_BEACHES.find((item) => item.id === id);
            return (
              <button key={id} type="button" onClick={() => setSelected((current) => current.filter((item) => item !== id))} className="rounded-full px-3 py-1 text-xs font-bold" style={{ background: "var(--c-card)", border: "1px solid var(--c-border)" }}>
                {(beach?.name || id)} ×
              </button>
            );
          })}
        </div>
        {loading && <p className="text-sm" style={{ color: "var(--c-muted)" }}>Reading forecasts…</p>}
        {error && <p className="text-sm" style={{ color: "#B45309" }}>{error}</p>}
        {!selected.length && <p className="text-sm" style={{ color: "var(--c-muted)" }}>Choose two to four beaches. Each forecast is fetched once.</p>}
        {rows.length > 0 && <p className="text-sm">{tradeoff}</p>}
        <OfficialAdvisories />
        <div className="grid gap-3 md:hidden">
          {rows.map((row) => (
            <article key={row.id} className="rounded-2xl p-4" style={{ background: "var(--c-card)", border: "1px solid var(--c-border)" }}>
              <h2 className="text-sm font-black">{row.name}</h2>
              <p className="text-[11px]" style={{ color: "var(--c-muted)" }}>{row.state} · {row.quality?.status || "UNAVAILABLE"}</p>
              <p className="text-sm mt-2">{verdict(row)}</p>
              <p className="text-[11px] mt-1">Wave {shown(reading(row)?.wave_height_m, " m")} · wind {shown(reading(row)?.wind_speed_kmh, " km/h")} · UV {shown(reading(row)?.uv_index)}</p>
            </article>
          ))}
        </div>
        {rows.length > 0 && (
          <div className="hidden md:block overflow-x-auto rounded-2xl" style={{ border: "1px solid var(--c-border)" }}>
            <table className="w-full text-left text-sm">
              <thead>
                <tr style={{ background: "var(--c-card)" }}>
                  {["Beach", "Quality", "Forecast", "Wave", "Wind", "UV", "Advisory"].map((heading) => (
                    <th key={heading} className="px-3 py-2 text-[10px] uppercase tracking-wide">{heading}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {rows.map((row) => (
                  <tr key={row.id} style={{ borderTop: "1px solid var(--c-border)" }}>
                    <td className="px-3 py-2 font-bold">{row.name}<div className="text-[10px] font-normal" style={{ color: "var(--c-muted)" }}>{row.state}</div></td>
                    <td className="px-3 py-2">{row.quality?.status || "UNAVAILABLE"}</td>
                    <td className="px-3 py-2">{verdict(row)}</td>
                    <td className="px-3 py-2">{shown(reading(row)?.wave_height_m, " m")}</td>
                    <td className="px-3 py-2">{shown(reading(row)?.wind_speed_kmh)}</td>
                    <td className="px-3 py-2">{shown(reading(row)?.uv_index)}</td>
                    <td className="px-3 py-2">{row.quality?.official_advisory || "unavailable"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </main>
      <BottomNav />
    </div>
  );
}

export default function ComparePage() {
  return (
    <Suspense fallback={<p className="p-6 text-sm">Loading comparison…</p>}>
      <CompareScreen />
    </Suspense>
  );
}
