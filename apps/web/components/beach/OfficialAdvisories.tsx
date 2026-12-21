import type { OfficialLink } from "@/hooks/useLiveForecast";

const FALLBACK: OfficialLink[] = [
  { name: "INCOIS High Wave & Swell Surge Advisories", url: "https://incois.gov.in/site/services/hwa.jsp" },
  { name: "IMD Coastal Weather Bulletins", url: "https://mausam.imd.gov.in/responsive/coastal_forecast.php" },
];
const OFFICIAL_HOSTS = new Set(["incois.gov.in", "www.incois.gov.in", "mausam.imd.gov.in", "www.mausam.imd.gov.in"]);

function official(link: OfficialLink): boolean {
  if (!link || typeof link.name !== "string" || typeof link.url !== "string") return false;
  try {
    const url = new URL(link.url);
    return url.protocol === "https:" && !url.username && !url.password && OFFICIAL_HOSTS.has(url.hostname);
  } catch {
    return false;
  }
}

export default function OfficialAdvisories({ links }: { links?: OfficialLink[] }) {
  const checked = Array.isArray(links) ? links.filter(official) : [];
  return (
    <aside className="space-y-1 text-xs leading-relaxed" style={{ color: "var(--c-muted)" }}>
      <p><strong style={{ color: "var(--c-text)" }}>Official advisories aren&apos;t integrated.</strong> Missing advisories aren&apos;t an all-clear. Check local flags and lifeguard instructions.</p>
      <div className="flex flex-wrap gap-x-4 gap-y-1">
        {(checked.length ? checked : FALLBACK).map(({ name, url }) => (
          <a className="font-semibold underline underline-offset-2" href={url} key={url} target="_blank" rel="noopener noreferrer">
            {name}
          </a>
        ))}
      </div>
    </aside>
  );
}
