import Link from "next/link";
import ThemeToggle from "@/components/ui/ThemeToggle";
import ShorecatLogo from "@/components/ui/ShorecatLogo";

export default function LoginPage() {
  return (
    <div className="min-h-screen flex relative overflow-hidden">

      {/* ── LEFT PANEL — Full-bleed background image ── */}
      <div className="hidden lg:flex lg:flex-1 relative overflow-hidden">
        {/* Background Photo */}
        <img
          src="https://images.unsplash.com/photo-1559494007-9f5847c49d94?w=1400&q=85"
          alt="India coastal beach"
          className="absolute inset-0 w-full h-full object-cover"
        />
        {/* Overlay gradient */}
        <div className="absolute inset-0"
          style={{ background: "linear-gradient(135deg, rgba(2,132,199,0.7) 0%, rgba(0,0,0,0.5) 100%)" }} />

        {/* Content on top of image */}
        <div className="relative z-10 flex flex-col justify-between p-14 w-full">
          {/* Logo in top-left */}
          <div className="flex items-center gap-3">
            <ShorecatLogo size={44} />
            <div>
              <span className="text-xl font-bold text-white tracking-tight block" style={{ fontFamily: "var(--font-display)" }}>
                Shorecast
              </span>
              <span className="text-[10px] font-semibold uppercase tracking-widest text-white/50">
                Coastal Intelligence
              </span>
            </div>
          </div>

          {/* Quote at bottom */}
          <div>
            <blockquote className="text-3xl font-bold text-white leading-snug mb-6 max-w-md" style={{ fontFamily: "var(--font-display)" }}>
              "The sea, once it casts its spell, holds one in its net forever."
            </blockquote>
            <p className="text-white/60 text-sm font-medium">— Jacques Cousteau</p>

            {/* Mini stat pills */}
            <div className="flex gap-4 mt-8">
              {[
                { value: "130+", label: "Beaches" },
                { value: "12", label: "States" },
                { value: "Live", label: "Safety Data" },
              ].map(({ value, label }) => (
                <div key={label} className="backdrop-blur-xl px-4 py-3 rounded-2xl"
                  style={{ background: "rgba(255,255,255,0.1)", border: "1px solid rgba(255,255,255,0.2)" }}>
                  <p className="text-white font-bold text-lg leading-none" style={{ fontFamily: "var(--font-display)" }}>{value}</p>
                  <p className="text-white/60 text-[10px] uppercase tracking-wider font-semibold mt-0.5">{label}</p>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>

      {/* ── RIGHT PANEL — Auth card ───────────────────── */}
      <div className="flex-1 lg:max-w-[480px] flex flex-col items-center justify-center px-8 py-12 relative" style={{ background: "var(--c-bg)" }}>

        {/* Ambient blobs (mobile / right panel) */}
        <div className="absolute top-[-80px] right-[-80px] w-64 h-64 rounded-full opacity-20 pointer-events-none"
          style={{ background: "radial-gradient(circle, #0EA5E9, transparent 70%)", filter: "blur(40px)" }} />
        <div className="absolute bottom-[-60px] left-[-60px] w-56 h-56 rounded-full opacity-15 pointer-events-none"
          style={{ background: "radial-gradient(circle, #F59E0B, transparent 70%)", filter: "blur(40px)" }} />

        {/* Theme toggle */}
        <div className="absolute top-6 right-6 z-50">
          <ThemeToggle />
        </div>

        {/* Mobile-only Logo */}
        <div className="flex lg:hidden items-center gap-3 mb-10">
          <ShorecatLogo size={42} />
          <div>
            <span className="text-2xl font-bold tracking-tight" style={{ fontFamily: "var(--font-display)", color: "var(--c-text)" }}>
              Shorecast
            </span>
          </div>
        </div>

        {/* Form card */}
        <div className="w-full max-w-sm animate-fade-in">
          <div className="mb-10">
            <h2 className="text-3xl font-bold tracking-tight mb-2" style={{ fontFamily: "var(--font-display)", color: "var(--c-text)" }}>
              Welcome back
            </h2>
            <p className="text-base" style={{ color: "var(--c-muted)" }}>
              Sign in to explore India's finest beaches
            </p>
          </div>

          <div className="flex flex-col gap-4">
            {/* Email/main CTA */}
            <Link href="/dashboard"
              className="w-full flex items-center justify-center font-semibold py-4 rounded-2xl text-[15px] transition-all duration-300 active:scale-[0.98] hover:-translate-y-0.5 shadow-lg"
              style={{ background: "var(--c-text)", color: "var(--c-bg)" }}>
              Continue with Email
            </Link>

            {/* Divider */}
            <div className="relative flex items-center py-3">
              <div className="flex-grow border-t" style={{ borderColor: "var(--c-border)" }}></div>
              <span className="flex-shrink-0 mx-4 text-xs font-semibold uppercase tracking-widest" style={{ color: "var(--c-subtle)" }}>or</span>
              <div className="flex-grow border-t" style={{ borderColor: "var(--c-border)" }}></div>
            </div>

            {/* Google */}
            <Link href="/dashboard"
              className="w-full flex items-center justify-center gap-3 font-semibold py-4 rounded-2xl text-[15px] transition-all duration-300 active:scale-[0.98] hover:-translate-y-0.5"
              style={{ background: "var(--c-card-solid)", border: "1px solid var(--c-border)", color: "var(--c-text)" }}>
              <svg className="w-5 h-5" viewBox="0 0 24 24">
                <path d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z" fill="#4285F4"/>
                <path d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z" fill="#34A853"/>
                <path d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l2.85-2.22.81-.62z" fill="#FBBC05"/>
                <path d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z" fill="#EA4335"/>
              </svg>
              Continue with Google
            </Link>

            {/* Apple */}
            <Link href="/dashboard"
              className="w-full flex items-center justify-center gap-3 font-semibold py-4 rounded-2xl text-[15px] transition-all duration-300 active:scale-[0.98] hover:-translate-y-0.5"
              style={{ background: "var(--c-card-solid)", border: "1px solid var(--c-border)", color: "var(--c-text)" }}>
              <svg className="w-5 h-5" viewBox="0 0 24 24" fill="currentColor">
                <path d="M12.152 6.896c-.948 0-2.415-1.078-3.96-1.04-2.04.027-3.91 1.183-4.961 3.014-2.117 3.675-.546 9.103 1.519 12.09 1.013 1.454 2.208 3.09 3.792 3.039 1.52-.065 2.09-.987 3.935-.987 1.831 0 2.35.987 3.96.948 1.637-.026 2.676-1.48 3.676-2.948 1.156-1.688 1.636-3.325 1.662-3.415-.039-.013-3.182-1.221-3.22-4.857-.026-3.04 2.48-4.494 2.597-4.559-1.429-2.09-3.623-2.324-4.39-2.376-2-.156-3.675 1.09-4.61 1.09zM15.53 3.83c.843-1.012 1.4-2.427 1.245-3.83-1.207.052-2.662.805-3.532 1.818-.78.896-1.454 2.338-1.273 3.714 1.338.104 2.715-.688 3.559-1.701z"/>
              </svg>
              Continue with Apple
            </Link>
          </div>

          <p className="text-center text-sm font-medium mt-8" style={{ color: "var(--c-muted)" }}>
            New here?{" "}
            <Link href="/dashboard" className="font-semibold transition-colors" style={{ color: "var(--c-ocean)" }}>
              Create an account
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
}