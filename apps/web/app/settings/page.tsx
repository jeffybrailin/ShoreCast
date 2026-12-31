"use client";

import Link from "next/link";
import { ArrowLeft } from "lucide-react";
import ThemeToggle from "@/components/ui/ThemeToggle";
import LogoutButton from "@/components/session/LogoutButton";
import BottomNav from "@/components/layout/BottomNav";

export default function SettingsPage() {
  return (
    <div className="min-h-screen pb-24" style={{ background: "var(--c-bg)", color: "var(--c-text)" }}>
      <header className="sticky top-0 z-40 px-4 py-3 flex items-center gap-3" style={{ background: "var(--c-card-solid)", borderBottom: "1px solid var(--c-border)" }}>
        <Link href="/dashboard" aria-label="Back to dashboard" className="p-2 rounded-lg min-h-11 min-w-11 inline-flex items-center justify-center">
          <ArrowLeft className="w-4 h-4" />
        </Link>
        <h1 className="text-base font-semibold" style={{ fontFamily: "var(--font-display)" }}>Settings</h1>
      </header>
      <main className="max-w-lg mx-auto px-4 py-6 space-y-4">
        <section className="rounded-xl p-4 space-y-3" style={{ background: "var(--c-card-solid)", border: "1px solid var(--c-border)" }}>
          <h2 className="text-sm font-semibold">Appearance</h2>
          <div className="flex items-center justify-between gap-3">
            <p className="text-sm" style={{ color: "var(--c-muted)" }}>Theme</p>
            <ThemeToggle />
          </div>
        </section>
        <section className="rounded-xl p-4 space-y-2" style={{ background: "var(--c-card-solid)", border: "1px solid var(--c-border)" }}>
          <h2 className="text-sm font-semibold">Session</h2>
          <p className="text-sm" style={{ color: "var(--c-muted)" }}>
            Logging out ends this browser session. Saved plans for the session are removed on the server.
          </p>
          <LogoutButton />
        </section>
        <section className="rounded-xl p-4 space-y-2" style={{ background: "var(--c-card-solid)", border: "1px solid var(--c-border)" }}>
          <h2 className="text-sm font-semibold">How to read the numbers</h2>
          <p className="text-sm leading-relaxed" style={{ color: "var(--c-muted)" }}>
            Catalog scores are editorial guides. Live scores are Open-Meteo forecast suitability, not observed measurements and not an official advisory. An empty INCOIS or IMD feed is not an all-clear.
          </p>
        </section>
      </main>
      <BottomNav />
    </div>
  );
}
