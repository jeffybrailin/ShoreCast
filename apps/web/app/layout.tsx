import type { Metadata } from "next";
import localFont from "next/font/local";
import { ThemeProvider } from "next-themes";
import SOSButton from "@/components/ui/SOSButton";
import "./globals.css";

// Bundle Latin variable fonts so builds do not depend on Google Fonts at build time.
const inter = localFont({ src: "./fonts/inter.woff2", variable: "--font-sans", weight: "100 900", display: "swap" });
const displayFont = localFont({ src: "./fonts/plus-jakarta-sans.woff2", variable: "--font-display", weight: "200 800", display: "swap" });
const mono = localFont({ src: "./fonts/jetbrains-mono.woff2", variable: "--font-mono", weight: "100 800", display: "swap" });

export const metadata: Metadata = {
  title: "Shorecast — India's Coastal Intelligence",
  description: "Explore 130+ Indian beaches, review available coastal forecasts and official advisory links, and plan a trip.",
  keywords: ["India beaches", "coastal safety", "beach travel", "Goa", "Kerala", "Maharashtra"],
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body
        className={`${inter.variable} ${displayFont.variable} ${mono.variable} antialiased min-h-screen`}
        style={{ background: "var(--c-bg)", color: "var(--c-text)", fontFamily: "var(--font-sans)" }}
      >
        <ThemeProvider attribute="class" defaultTheme="light" enableSystem>
          {children}
          <SOSButton />
        </ThemeProvider>
      </body>
    </html>
  );
}