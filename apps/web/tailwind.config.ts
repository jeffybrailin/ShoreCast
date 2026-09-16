import type { Config } from "tailwindcss";

const config: Config = {
  darkMode: ["class"],
  content: [
    "./pages/**/*.{ts,tsx}",
    "./components/**/*.{ts,tsx}",
    "./app/**/*.{ts,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        // CSS-variable-driven theme tokens
        surface:   "var(--c-bg)",
        elevated:  "var(--c-card)",
        "t-border":"var(--c-border)",
        ink:       "var(--c-text)",
        "ink-muted":"var(--c-muted)",
        "ink-subtle":"var(--c-subtle)",
        // Suitability
        safe:     "#0ea5e9",
        caution:  "#f97316",
        danger:   "#dc2626",
        critical: "#7c3aed",
        // Brand palette
        amber: {
          DEFAULT: "#FBBF24",
          400: "#FBBF24",
          500: "#F59E0B",
          600: "#D97706",
        },
        ocean: {
          DEFAULT: "#0EA5E9",
          400: "#38BDF8",
          500: "#0EA5E9",
          600: "#0284C7",
        },
        navy: {
          DEFAULT: "#0F172A",
          800: "#1E293B",
          900: "#0F172A",
        },
        coral: "#FF6B6B",
      },
      fontFamily: {
        sans: ["var(--font-sans)", "system-ui", "sans-serif"],
        display: ["var(--font-display)", "system-ui", "sans-serif"],
        mono: ["var(--font-mono)", "monospace"],
      },
      backgroundImage: {
        "login-gradient": "linear-gradient(160deg, #F8FAFC 0%, #F1F5F9 40%, #E0F2FE 100%)",
        "login-gradient-dark": "linear-gradient(160deg, #09090B 0%, #18181B 40%, #0F172A 100%)",
      },
      animation: {
        "fade-in":    "fadeIn 0.6s cubic-bezier(0.16, 1, 0.3, 1)",
        "slide-up":   "slideUp 0.5s cubic-bezier(0.16, 1, 0.3, 1)",
        "pulse-slow": "pulse 4s cubic-bezier(0.4, 0, 0.6, 1) infinite",
        blob: "blob 7s infinite",
      },
      keyframes: {
        fadeIn:  { "0%": { opacity: "0", transform: "translateY(12px) scale(0.98)" }, "100%": { opacity: "1", transform: "translateY(0) scale(1)" } },
        slideUp: { "0%": { opacity: "0", transform: "translateY(24px)" }, "100%": { opacity: "1", transform: "translateY(0)" } },
      },
      borderRadius: {
        "3xl": "1.5rem",
        "4xl": "2rem",
        "5xl": "2.5rem",
      },
      boxShadow: {
        beach: "0 12px 40px rgba(14,165,233,0.15)",
        card:  "0 4px 24px rgba(0,0,0,0.04)",
        "card-dark": "0 4px 24px rgba(0,0,0,0.4)",
      },
    },
  },
  plugins: [],
};

export default config;