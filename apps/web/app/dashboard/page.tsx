"use client";
import { useMemo, useState } from "react";
import { ALL_BEACHES, getStates } from "@/lib/beaches-data";
import BottomNav from "@/components/layout/BottomNav";
import ThemeToggle from "@/components/ui/ThemeToggle";
import ShorecatLogo from "@/components/ui/ShorecatLogo";
import AlertBanner from "@/components/dashboard/AlertBanner";
import WeatherPanel from "@/components/dashboard/WeatherPanel";
import { PlansStrip } from "@/components/dashboard/OperationsBrief";
import MapWrapper from "@/components/map/MapWrapper";
import Link from "next/link";
import {
  Bot, Compass, Map, ShieldAlert, Search,
  CalendarDays, Columns2, Settings, Star, X, MapPin,
} from "lucide-react";

const STATES = ["All", ...getStates()];

function ScorePill({ score }: { score: number }) {
  const color = score >= 75 ? "#10B981" : score >= 50 ? "#F59E0B" : "#EF4444";
  return (
    <span
      className="text-[10px] font-bold px-2.5 py-1 rounded-full flex items-center gap-1"
      style={{ background: `${color}18`, color, border: `1px solid ${color}35` }}
    >
      <span className="w-1.5 h-1.5 rounded-full inline-block" style={{ background: color }} />
      Catalog {score}
    </span>
  );
}

function BeachCard({ beach }: { beach: typeof ALL_BEACHES[0] }) {
  const [imgError, setImgError] = useState(false);
  return (
    <Link href={`/beach/${beach.id}`} className="block group">
      <div
        className="rounded-xl overflow-hidden card-hover"
        style={{ background: "var(--c-card-solid)", border: "1px solid var(--c-border)" }}
      >
        <div className="relative h-40 overflow-hidden">
          {!imgError ? (
            <img
              src={beach.heroImage}
              alt={beach.name}
              className="w-full h-full object-cover transition-transform duration-700 ease-in-out group-hover:scale-110"
              onError={() => setImgError(true)}
            />
          ) : (
            <div className="w-full h-full flex items-center justify-center"
              style={{ background: "linear-gradient(135deg, #0284C7, #3B82F6)" }}>
              <svg viewBox="0 0 40 24" className="w-16 h-10 text-white/60" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round">
                <path d="M2 18 C5 15, 9 15, 12 18 C15 21, 19 21, 22 18 C25 15, 29 15, 32 18 C35 21, 39 21, 42 18" />
                <path d="M2 10 C5 7, 9 7, 12 10 C15 13, 19 13, 22 10 C25 7, 29 7, 32 10 C35 13, 39 13, 42 10" />
                <circle cx="32" cy="5" r="3" fill="#FBBF24" stroke="none" />
              </svg>
            </div>
          )}
          <div className="absolute inset-0" style={{ background: "linear-gradient(to top, rgba(0,0,0,0.65) 0%, transparent 55%)" }} />
          <div className="absolute top-3 right-3">
            <div className="glass-sm px-2.5 py-1 rounded-full flex items-center gap-1">
              <Star className="w-3 h-3 fill-amber-400 text-amber-400" />
              <span className="text-[11px] font-bold text-white">{beach.rating.toFixed(1)}</span>
            </div>
          </div>
          <div className="absolute top-3 left-3">
            <span className="glass-sm px-2.5 py-1 rounded-full text-[9px] font-bold text-white uppercase tracking-wider">
              {beach.best_season}
            </span>
          </div>
          <div className="absolute bottom-0 left-0 right-0 p-4">
            <h3 className="font-bold text-[15px] text-white leading-tight mb-0.5" style={{ fontFamily: "var(--font-display)" }}>
              {beach.name}
            </h3>
            <p className="text-white/70 text-[11px] font-medium flex items-center gap-1">
              <MapPin className="w-3 h-3" /> {beach.state}
            </p>
          </div>
        </div>
        <div className="px-4 py-3 flex items-center justify-between">
          <ScorePill score={beach.suitability_score} />
          <div className="flex gap-1.5">
            {beach.tags.slice(0, 2).map(t => (
              <span key={t} className="text-[9px] font-semibold px-2 py-1 rounded-md capitalize"
                style={{ background: "var(--c-hover)", color: "var(--c-subtle)" }}>
                {t.replace(/_/g, " ")}
              </span>
            ))}
          </div>
        </div>
      </div>
    </Link>
  );
}

export default function DashboardPage() {
  const [selectedState, setSelectedState] = useState("All");
  const [search, setSearch] = useState("");
  const [suggestOpen, setSuggestOpen] = useState(false);
  const [forecastBeachId, setForecastBeachId] = useState("tn_001");

  const filtered = useMemo(() => {
    let list = ALL_BEACHES;
    if (selectedState !== "All") list = list.filter(b => b.state === selectedState);
    if (search.trim()) {
      const q = search.toLowerCase();
      list = list.filter(b =>
        b.name.toLowerCase().includes(q) ||
        b.state.toLowerCase().includes(q) ||
        b.region.toLowerCase().includes(q) ||
        b.tags.some(t => t.toLowerCase().includes(q))
      );
    }
    return list;
  }, [selectedState, search]);

  const suggestions = suggestOpen && search.trim() ? filtered.slice(0, 6) : [];

  return (
    <div className="min-h-screen pb-24 md:pb-8" style={{ background: "var(--c-bg)" }}>
      <header className="sticky top-0 z-40" style={{ background: "var(--c-card-solid)", borderBottom: "1px solid var(--c-border)" }}>
        <div className="max-w-[1600px] mx-auto px-4 md:px-8 h-16 flex items-center justify-between gap-4">
          <Link href="/dashboard" className="flex items-center gap-2.5 shrink-0">
            <ShorecatLogo size={32} />
            <span className="text-base font-semibold tracking-tight" style={{ fontFamily: "var(--font-display)", color: "var(--c-text)" }}>Shorecast</span>
          </Link>
          <nav className="hidden md:flex items-center gap-1" aria-label="Primary">
            {[
              { href: "/dashboard", icon: Map, label: "Dashboard" },
              { href: "/explore", icon: Compass, label: "Explore" },
              { href: "/compare", icon: Columns2, label: "Compare" },
              { href: "/itinerary", icon: CalendarDays, label: "Plan" },
              { href: "/emergency", icon: ShieldAlert, label: "Safety" },
            ].map(({ href, icon: Icon, label }) => (
              <Link key={href} href={href} className="flex items-center gap-1.5 text-sm font-medium px-3 py-2 rounded-lg min-h-11"
                style={href === "/dashboard" ? { background: "var(--c-hover)", color: "var(--c-text)" } : { color: "var(--c-muted)" }}
                aria-current={href === "/dashboard" ? "page" : undefined}>
                <Icon className="w-4 h-4" aria-hidden="true" /> {label}
              </Link>
            ))}
          </nav>
          <div className="flex items-center gap-2">
            <Link href="/chat" className="flex items-center gap-1.5 px-3 py-2 rounded-lg text-sm font-semibold min-h-11" style={{ background: "var(--c-text)", color: "var(--c-bg)" }}>
              <Bot className="w-4 h-4" aria-hidden="true" /> Ask
            </Link>
            <Link href="/settings" aria-label="Settings" className="p-2 rounded-lg min-h-11 min-w-11 inline-flex items-center justify-center" style={{ color: "var(--c-muted)" }}>
              <Settings className="w-4 h-4" />
            </Link>
            <ThemeToggle />
          </div>
        </div>
      </header>

      <main className="max-w-[1600px] mx-auto w-full px-4 md:px-8 py-4 flex flex-col gap-4">
        <div className="grid grid-cols-1 lg:grid-cols-[minmax(0,1.45fr)_minmax(320px,0.72fr)] gap-4 items-start">
          <div className="order-1 lg:col-start-2 lg:row-start-1 flex flex-col gap-4 min-w-0">
            <WeatherPanel beachId={forecastBeachId} onBeachChange={setForecastBeachId} />
            <div className="relative">
              <div className="flex items-center gap-3 px-4 min-h-12 rounded-xl" style={{ background: "var(--c-card-solid)", border: "1px solid var(--c-border)" }}>
                <Search className="w-4 h-4 shrink-0" style={{ color: "var(--c-muted)" }} />
                <input
                  type="search"
                  aria-label="Search beaches"
                  placeholder="Search beaches by name, state, or tag"
                  value={search}
                  onChange={(event) => { setSearch(event.target.value); setSuggestOpen(true); }}
                  onFocus={() => setSuggestOpen(true)}
                  className="flex-1 text-sm bg-transparent outline-none font-medium py-3"
                  style={{ color: "var(--c-text)" }}
                />
                {search && (
                  <button type="button" onClick={() => { setSearch(""); setSuggestOpen(false); }} aria-label="Clear search" className="p-2 min-h-11 min-w-11">
                    <X className="w-4 h-4" style={{ color: "var(--c-muted)" }} />
                  </button>
                )}
              </div>
              {suggestions.length > 0 && (
                <ul className="absolute z-20 mt-1 w-full rounded-xl overflow-hidden" style={{ background: "var(--c-card-solid)", border: "1px solid var(--c-border)", boxShadow: "var(--shadow-md)" }}>
                  {suggestions.map((beach) => (
                    <li key={beach.id}>
                      <button type="button" className="w-full text-left px-4 py-2.5 text-sm min-h-11"
                        onClick={() => { setForecastBeachId(beach.id); setSearch(""); setSuggestOpen(false); }}>
                        <span style={{ color: "var(--c-text)" }}>{beach.name}</span>
                        <span style={{ color: "var(--c-muted)" }}> · {beach.state}</span>
                      </button>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </div>

          <section className="order-2 lg:col-start-1 lg:row-start-1 rounded-xl overflow-hidden min-w-0" style={{ border: "1px solid var(--c-border)", background: "var(--c-card-solid)" }}>
            <div className="px-4 py-3 flex items-end justify-between gap-3">
              <div>
                <h2 className="text-sm font-semibold" style={{ color: "var(--c-text)" }}>Catalog map</h2>
                <p className="text-[11px]" style={{ color: "var(--c-muted)" }}>
                  A pin number is an editorial catalog guide. It is not today&apos;s forecast.
                </p>
              </div>
              <p className="text-[10px] shrink-0 hidden md:block" style={{ color: "var(--c-subtle)" }}>Colour is catalog, not live</p>
            </div>
            <div className="h-[280px] sm:h-[420px] lg:h-[560px]">
              <MapWrapper beaches={ALL_BEACHES} onSelectBeach={setForecastBeachId} selectedId={forecastBeachId} />
            </div>
          </section>
        </div>

        <PlansStrip />
        <AlertBanner />

        <div className="flex flex-col gap-4">
          <p className="text-xs font-bold uppercase tracking-widest ml-1" style={{ color: "var(--c-subtle)" }}>Filter by Region</p>
          <div className="flex gap-3 overflow-x-auto scrollbar-none pb-2 px-1">
            {STATES.map(state => (
              <button
                key={state}
                type="button"
                onClick={() => setSelectedState(state)}
                className="px-5 py-2.5 rounded-full text-[13px] font-semibold whitespace-nowrap shrink-0 min-h-11"
                style={selectedState === state
                  ? { background: "var(--c-text)", color: "var(--c-bg)" }
                  : { background: "var(--c-card-solid)", color: "var(--c-muted)", border: "1px solid var(--c-border)" }
                }
              >
                {state === "All" ? `All (${ALL_BEACHES.length})` : state}
              </button>
            ))}
          </div>
        </div>

        <div className="flex flex-col gap-6 pb-16 md:pb-20">
          <div className="flex items-end justify-between px-1 gap-3">
            <h2 className="text-xl font-semibold tracking-tight"
              style={{ fontFamily: "var(--font-display)", color: "var(--c-text)" }}>
              {search ? `Results for "${search}"` : selectedState === "All" ? "All Destinations" : `${selectedState} Beaches`}
            </h2>
            <span className="text-[12px] font-bold px-4 py-2 rounded-full shrink-0"
              style={{ background: "var(--c-hover)", color: "var(--c-muted)" }}>
              {filtered.length} found
            </span>
          </div>

          {filtered.length === 0 ? (
            <div className="text-center py-16 rounded-xl" style={{ background: "var(--c-card-solid)", border: "1px solid var(--c-border)" }}>
              <Search className="w-8 h-8 mx-auto mb-3" style={{ color: "var(--c-muted)" }} />
              <p className="font-semibold text-lg mb-1" style={{ color: "var(--c-text)" }}>No destinations found</p>
              <p className="text-sm" style={{ color: "var(--c-muted)" }}>Try another name, state, or tag.</p>
            </div>
          ) : (
            <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4 xl:grid-cols-5 gap-5">
              {filtered.map(beach => <BeachCard key={beach.id} beach={beach} />)}
            </div>
          )}
        </div>
      </main>

      <BottomNav />
    </div>
  );
}
