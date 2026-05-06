import { Activity, ShieldCheck } from "lucide-react";
import type { Metadata, Viewport } from "next";
import Link from "next/link";

const TITLE = "MedFlow Triage — Quick health check";
const DESCRIPTION =
  "Multilingual symptom check powered by Gemini. Talk to MedFlow in your language and find the nearest hospital. Not medical advice.";

export const metadata: Metadata = {
  title: TITLE,
  description: DESCRIPTION,
  applicationName: "MedFlow Triage",
  openGraph: {
    title: TITLE,
    description: DESCRIPTION,
    type: "website",
    siteName: "MedFlow HMS",
    locale: "en_IN",
  },
  twitter: {
    card: "summary",
    title: TITLE,
    description: DESCRIPTION,
  },
  robots: { index: true, follow: true },
};

export const viewport: Viewport = {
  themeColor: "#0d9488",
  width: "device-width",
  initialScale: 1,
  maximumScale: 5,
};

export default function TriageLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <div className="relative flex min-h-screen flex-col bg-gradient-to-b from-teal-50/40 via-background to-background">
      <div
        aria-hidden
        className="pointer-events-none absolute inset-x-0 top-0 -z-10 h-[420px] bg-[radial-gradient(ellipse_at_top,_rgba(13,148,136,0.12),_transparent_60%)]"
      />
      <header className="sticky top-0 z-30 border-b border-border/60 bg-background/70 backdrop-blur-xl supports-[backdrop-filter]:bg-background/55">
        <div className="mx-auto flex w-full max-w-3xl items-center justify-between px-4 py-3.5 sm:px-6">
          <Link
            href="/triage"
            className="group flex items-center gap-2.5 transition-opacity hover:opacity-90"
          >
            <span className="relative flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-teal-500 to-teal-700 text-white shadow-sm shadow-teal-700/20 ring-1 ring-inset ring-white/10">
              <Activity className="h-4 w-4" strokeWidth={2.5} />
              <span
                aria-hidden
                className="absolute -inset-px rounded-xl bg-gradient-to-br from-white/20 to-transparent opacity-60"
              />
            </span>
            <div className="flex flex-col leading-tight">
              <span className="font-heading text-[15px] font-semibold tracking-tight text-foreground">
                MedFlow Triage
              </span>
              <span className="text-[11px] text-muted-foreground">
                Multilingual symptom check
              </span>
            </div>
          </Link>
          <span className="hidden items-center gap-1.5 rounded-full border border-emerald-200/70 bg-emerald-50 px-2.5 py-1 text-[11px] font-medium text-emerald-800 sm:inline-flex">
            <ShieldCheck className="h-3 w-3" />
            Anonymous &middot; Free
          </span>
        </div>
      </header>
      <main className="mx-auto w-full max-w-3xl flex-1 px-3 py-4 sm:px-6 sm:py-8">
        {children}
      </main>
      <footer className="border-t border-border/60 bg-background/50 px-4 py-3 text-center text-[11px] text-muted-foreground backdrop-blur">
        Not medical advice. For emergencies in India, call{" "}
        <strong className="font-semibold text-foreground">108</strong>.
      </footer>
    </div>
  );
}
