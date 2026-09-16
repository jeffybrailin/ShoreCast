// ShorcastLogo.tsx — Minimalist SVG Logo
// A wave-meets-horizon mark: stacked wave arcs in ocean blue with an amber sun dot

interface LogoProps {
  size?: number;
  className?: string;
}

export default function ShorecatLogo({ size = 40, className = "" }: LogoProps) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 40 40"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className={className}
      aria-label="Shorecast Logo"
    >
      {/* Background rounded square */}
      <rect width="40" height="40" rx="12" fill="url(#logoGrad)" />

      {/* Horizon line */}
      <line x1="8" y1="22" x2="32" y2="22" stroke="rgba(255,255,255,0.3)" strokeWidth="1" strokeLinecap="round" />

      {/* Sun above horizon */}
      <circle cx="27" cy="18" r="3.5" fill="#FBBF24" />

      {/* Wave 1 — largest */}
      <path
        d="M6 26 C9 23, 13 23, 16 26 C19 29, 23 29, 26 26 C29 23, 33 23, 36 26"
        stroke="white"
        strokeWidth="2"
        strokeLinecap="round"
        fill="none"
        opacity="1"
      />

      {/* Wave 2 — smaller */}
      <path
        d="M6 31 C9 28.5, 13 28.5, 16 31 C19 33.5, 23 33.5, 26 31 C29 28.5, 33 28.5, 36 31"
        stroke="white"
        strokeWidth="1.5"
        strokeLinecap="round"
        fill="none"
        opacity="0.5"
      />

      <defs>
        <linearGradient id="logoGrad" x1="0" y1="0" x2="40" y2="40" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stopColor="#0EA5E9" />
          <stop offset="100%" stopColor="#0284C7" />
        </linearGradient>
      </defs>
    </svg>
  );
}
