"use client";
import { useState, useMemo } from "react";
import { ALL_BEACHES, getStates } from "@/lib/beaches-data";
import BottomNav from "@/components/layout/BottomNav";
import ThemeToggle from "@/components/ui/ThemeToggle";
import ShorecatLogo from "@/components/ui/ShorecatLogo";
import AlertBanner from "@/components/dashboard/AlertBanner";
import MapWrapper from "@/components/map/MapWrapper";
import Link from "next/link";
import {
  Bot, Compass, Map, ShieldAlert, Search,
  TrendingUp, Sun, Sparkles, Bell, Star, X, MapPin, ArrowRight
} from "lucide-react";

const STATES = ["All", ...getStates()];

/* ── Score Pill ─────────────────────────────────────── */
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

/* ── Beach Card ─────────────────────────────────────── */
function BeachCard({ beach }: { beach: typeof ALL_BEACHES[0] }) {
  const [imgError, setImgError] = useState(false);
  return (
    <Link href={`/beach/${beach.id}`} className="block group">
      <div
        className="rounded-[1.5rem] overflow-hidden card-hover"
        style={{ background: "var(--c-card-solid)", border: "1px solid var(--c-border)" }}
      >
        {/* Image */}
        <div className="relative h-48 overflow-hidden rounded-t-[1.5rem] m-1.5">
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
          
          {/* Rating badge */}
          <div className="absolute top-3 right-3">
            <div className="glass-sm px-2.5 py-1 rounded-full flex items-center gap-1">
              <Star className="w-3 h-3 fill-amber-400 text-amber-400" />
              <span className="text-[11px] font-bold text-white">{beach.rating.toFixed(1)}</span>
            </div>
          </div>

          {/* Season badge */}
          <div className="absolute top-3 left-3">
            <span className="glass-sm px-2.5 py-1 rounded-full text-[9px] font-bold text-white uppercase tracking-wider">
              {beach.best_season}
            </span>
          </div>

          {/* Name on image */}
          <div className="absolute bottom-0 left-0 right-0 p-4">
            <h3 className="font-bold text-[15px] text-white leading-tight mb-0.5" style={{ fontFamily: "var(--font-display)" }}>
              {beach.name}
            </h3>
            <p className="text-white/70 text-[11px] font-medium flex items-center gap-1">
              <MapPin className="w-3 h-3" /> {beach.state}
            </p>
          </div>
        </div>

        {/* Footer */}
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

/* ── Main Page ──────────────────────────────────────── */
export default function DashboardPage() {
  const [selectedState, setSelectedState] = useState("All");
  const [search, setSearch] = useState("");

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

  const safeCount = ALL_BEACHES.filter(b => b.suitability_score >= 75).length;

  return (
    <div className="min-h-screen pb-24 md:pb-0" style={{ background: "var(--c-bg)" }}>

      {/* ── FULL-BLEED HERO WITH BG IMAGE ───────────── */}
      <div className="relative w-full overflow-hidden" style={{ minHeight: "100vh", maxHeight: "100vh" }}>
        {/* Background image */}
        <img
          src="https://images.unsplash.com/photo-1505228395891-9a51e7e86bf6?w=1920&q=85"
          alt="Indian beach aerial"
          className="absolute inset-0 w-full h-full object-cover"
        />
        {/* Dark gradient overlay */}
        <div className="absolute inset-0" style={{
          background: "linear-gradient(180deg, rgba(0,0,0,0.55) 0%, rgba(0,0,0,0.3) 40%, rgba(0,0,0,0.7) 80%, rgba(9,9,11,1) 100%)"
        }} />

        {/* ── DESKTOP HEADER (overlay on hero) ─────── */}
        <header className="hidden md:flex items-center justify-between px-10 py-6 absolute top-0 left-0 right-0 z-40">
          <div className="flex items-center gap-3.5">
            <ShorecatLogo size={44} />
            <div>
              <h1 className="text-[20px] font-bold tracking-tight text-white" style={{ fontFamily: "var(--font-display)" }}>
                Shorecast
              </h1>
              <p className="text-[10px] font-semibold uppercase tracking-widest text-white/50">
                India's Coastal Intelligence
              </p>
            </div>
          </div>

          <nav className="flex items-center gap-1 p-1.5 rounded-2xl backdrop-blur-xl"
            style={{ background: "rgba(255,255,255,0.08)", border: "1px solid rgba(255,255,255,0.12)" }}>
            {[
              { href: "/dashboard", icon: Map, label: "Dashboard", active: true },
              { href: "/explore", icon: Compass, label: "Explore" },
              { href: "/compare", icon: TrendingUp, label: "Compare" },
              { href: "/itinerary", icon: TrendingUp, label: "Plan" },
              { href: "/emergency", icon: ShieldAlert, label: "Safety" },
            ].map(({ href, icon: Icon, label, active }) => (
              <Link key={href} href={href}
                className={`flex items-center gap-2 text-sm font-semibold px-4 py-2 rounded-xl transition-all duration-300`}
                style={active
                  ? { background: "rgba(255,255,255,0.15)", color: "white" }
                  : { color: "rgba(255,255,255,0.55)" }
                }>
                <Icon className="w-4 h-4" /> {label}
              </Link>
            ))}
          </nav>

          <div className="flex items-center gap-4">
            <Link href="/chat"
              className="flex items-center gap-2 px-5 py-2.5 rounded-xl text-sm font-bold text-white shadow-lg hover:-translate-y-0.5 transition-all"
              style={{ background: "linear-gradient(135deg,#F59E0B,#FBBF24)", color: "#09090B" }}>
              <Bot className="w-4 h-4" /> Ask AI
            </Link>
            <ThemeToggle />
          </div>
        </header>

        {/* ── MOBILE HEADER (overlay on hero) ─────── */}
        <header className="md:hidden absolute top-0 left-0 right-0 z-40">
          <div className="flex items-center justify-between px-5 pt-6 pb-4">
            <div className="flex items-center gap-3">
              <ShorecatLogo size={40} />
              <span className="text-xl font-bold text-white tracking-tight" style={{ fontFamily: "var(--font-display)" }}>
                Shorecast
              </span>
            </div>
            <div className="flex items-center gap-3">
              <ThemeToggle />
              <button className="p-2.5 rounded-full backdrop-blur-xl"
                style={{ background: "rgba(255,255,255,0.12)", border: "1px solid rgba(255,255,255,0.2)" }}>
                <Bell className="w-4 h-4 text-white" />
              </button>
            </div>
          </div>
        </header>

        {/* ── HERO TEXT (centered on screen) ────────── */}
        <div className="relative z-10 flex flex-col items-center justify-center h-screen text-center px-6">
          <div className="inline-flex items-center gap-2 px-4 py-2 rounded-full mb-8 backdrop-blur-xl"
            style={{ background: "rgba(255,255,255,0.1)", border: "1px solid rgba(255,255,255,0.2)" }}>
            <Sparkles className="w-4 h-4 text-amber-400" />
            <span className="text-xs font-bold uppercase tracking-widest text-white/90">India's #1 Premium Beach Guide</span>
          </div>

          <h1 className="text-5xl md:text-7xl font-bold text-white mb-6 leading-tight tracking-tight max-w-4xl" style={{ fontFamily: "var(--font-display)" }}>
            Discover India's<br />
            <span style={{ background: "linear-gradient(90deg, #FBBF24, #F59E0B, #FCD34D)", WebkitBackgroundClip: "text", WebkitTextFillColor: "transparent", backgroundClip: "text" }}>
              Finest Coasts
            </span>
          </h1>

          <p className="text-white/70 text-lg md:text-xl mb-10 max-w-xl leading-relaxed">
            Real-time safety tracking, AI-powered itineraries, and curated intelligence for {ALL_BEACHES.length}+ stunning beaches.
          </p>

          {/* CTA Buttons */}
          <div className="flex flex-col sm:flex-row gap-4 mb-16">
            <button
              onClick={() => document.getElementById("explore-section")?.scrollIntoView({ behavior: "smooth" })}
              className="flex items-center justify-center gap-2 px-8 py-4 rounded-2xl text-base font-bold transition-all hover:-translate-y-1 shadow-2xl"
              style={{ background: "linear-gradient(135deg,#F59E0B,#FBBF24)", color: "#09090B" }}>
              Explore Beaches <ArrowRight className="w-4 h-4" />
            </button>
            <Link href="/chat"
              className="flex items-center justify-center gap-2 px-8 py-4 rounded-2xl text-base font-bold text-white backdrop-blur-xl transition-all hover:-translate-y-1"
              style={{ background: "rgba(255,255,255,0.1)", border: "1px solid rgba(255,255,255,0.25)" }}>
              <Bot className="w-4 h-4" /> Ask AI Planner
            </Link>
          </div>

          {/* Stats row */}
          <div className="flex gap-6 md:gap-10">
            {[
              { value: ALL_BEACHES.length, label: "Beaches", icon: "🏖️" },
              { value: safeCount, label: "Guide 75+", icon: "✅" },
              { value: getStates().length, label: "States & UTs", icon: "🗺️" },
            ].map(({ value, label, icon }) => (
              <div key={label} className="flex flex-col items-center">
                <span className="text-3xl md:text-4xl font-bold text-white mb-1" style={{ fontFamily: "var(--font-display)" }}>{value}</span>
                <span className="text-[11px] font-semibold uppercase tracking-widest text-white/50">{label}</span>
              </div>
            ))}
          </div>

          {/* Scroll indicator */}
          <div className="absolute bottom-10 flex flex-col items-center gap-2 animate-bounce">
            <span className="text-[11px] text-white/50 uppercase tracking-widest font-semibold">Scroll to explore</span>
            <div className="w-5 h-8 rounded-full flex items-start justify-center pt-1.5"
              style={{ border: "2px solid rgba(255,255,255,0.3)" }}>
              <div className="w-1 h-2 rounded-full bg-white/60" />
            </div>
          </div>
        </div>
      </div>

      {/* ── EXPLORE SECTION ─────────────────────────── */}
      <div id="explore-section" className="max-w-[1600px] mx-auto w-full px-4 md:px-10 mt-10 md:mt-16 flex flex-col gap-10">
        <AlertBanner />

        <section className="rounded-[1.5rem] overflow-hidden" style={{ border: "1px solid var(--c-border)", background: "var(--c-card-solid)" }}>
          <div className="px-4 py-3">
            <h2 className="text-sm font-black" style={{ color: "var(--c-text)" }}>Catalog map</h2>
            <p className="text-[11px]" style={{ color: "var(--c-muted)" }}>
              A pin number is an editorial catalog guide. It is not today&apos;s forecast.
            </p>
          </div>
          <div className="h-64 md:h-80">
            <MapWrapper beaches={ALL_BEACHES} />
          </div>
        </section>

        {/* Mobile Search */}
        <div className="md:hidden flex items-center gap-3 px-1 py-3 rounded-[1.5rem] shadow-sm"
          style={{ background: "var(--c-card-solid)", border: "1px solid var(--c-border)" }}>
          <Search className="w-5 h-5 shrink-0 ml-4" style={{ color: "var(--c-muted)" }} />
          <input
            type="text"
            placeholder="Search beaches, states..."
            value={search}
            onChange={e => setSearch(e.target.value)}
            className="flex-1 text-[15px] bg-transparent outline-none font-medium"
            style={{ color: "var(--c-text)" }}
          />
          {search && <X className="w-5 h-5 mr-4 cursor-pointer" style={{ color: "var(--c-muted)" }} onClick={() => setSearch("")} />}
        </div>

        {/* Desktop Search */}
        <div className="hidden md:flex items-center gap-4">
          <div className="flex-1 flex items-center gap-3 px-6 py-4 rounded-[1.5rem] shadow-sm transition-all focus-within:ring-2 ring-ocean/20"
            style={{ background: "var(--c-card-solid)", border: "1px solid var(--c-border)" }}>
            <Search className="w-5 h-5 shrink-0" style={{ color: "var(--c-muted)" }} />
            <input
              type="text"
              placeholder="Search beaches by name, state, or tag..."
              value={search}
              onChange={e => setSearch(e.target.value)}
              className="flex-1 text-[16px] bg-transparent outline-none font-medium"
              style={{ color: "var(--c-text)" }}
            />
            {search && (
              <button onClick={() => setSearch("")} className="p-1 rounded-lg hover:opacity-60 transition-opacity">
                <X className="w-5 h-5" style={{ color: "var(--c-muted)" }} />
              </button>
            )}
          </div>
          <Link href="/chat"
            className="flex items-center gap-2 px-6 py-4 rounded-[1.5rem] text-sm font-bold text-white shadow-md hover:-translate-y-0.5 transition-transform whitespace-nowrap"
            style={{ background: "linear-gradient(135deg,#F59E0B,#FBBF24)", color: "#09090B" }}>
            <Bot className="w-5 h-5" /> Ask AI
          </Link>
        </div>

        {/* State Filter */}
        <div className="flex flex-col gap-4">
          <p className="text-xs font-bold uppercase tracking-widest ml-1" style={{ color: "var(--c-subtle)" }}>Filter by Region</p>
          <div className="flex gap-3 overflow-x-auto scrollbar-none pb-2 px-1">
            {STATES.map(state => (
              <button
                key={state}
                onClick={() => setSelectedState(state)}
                className="px-5 py-2.5 rounded-full text-[13px] font-semibold whitespace-nowrap shrink-0 transition-all duration-300 hover:-translate-y-0.5"
                style={selectedState === state
                  ? { background: "var(--c-text)", color: "var(--c-bg)", boxShadow: "0 8px 20px rgba(0,0,0,0.15)" }
                  : { background: "var(--c-card-solid)", color: "var(--c-muted)", border: "1px solid var(--c-border)" }
                }
              >
                {state === "All" ? `All (${ALL_BEACHES.length})` : state}
              </button>
            ))}
          </div>
        </div>

        {/* Beach Grid */}
        <div className="flex flex-col gap-8 pb-16 md:pb-20">
          <div className="flex items-end justify-between px-1">
            <h2 className="text-2xl md:text-3xl font-bold tracking-tight"
              style={{ fontFamily: "var(--font-display)", color: "var(--c-text)" }}>
              {search ? `Results for "${search}"` : selectedState === "All" ? "All Destinations" : `${selectedState} Beaches`}
            </h2>
            <span className="text-[12px] font-bold px-4 py-2 rounded-full"
              style={{ background: "var(--c-hover)", color: "var(--c-muted)" }}>
              {filtered.length} found
            </span>
          </div>

          {filtered.length === 0 ? (
            <div className="text-center py-28 rounded-[2rem]" style={{ background: "var(--c-card-solid)", border: "1px solid var(--c-border)" }}>
              <div className="w-16 h-16 rounded-[1.2rem] flex items-center justify-center mx-auto mb-4" style={{ background: "var(--c-hover)" }}>
                <Search className="w-8 h-8" style={{ color: "var(--c-muted)" }} />
              </div>
              <p className="font-bold text-xl mb-2" style={{ color: "var(--c-text)", fontFamily: "var(--font-display)" }}>No destinations found</p>
              <p className="text-[15px]" style={{ color: "var(--c-muted)" }}>Try adjusting your search or filter.</p>
            </div>
          ) : (
            <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4 xl:grid-cols-5 gap-5">
              {filtered.map(beach => <BeachCard key={beach.id} beach={beach} />)}
            </div>
          )}
        </div>
      </div>

      <BottomNav />
    </div>
  );
}
