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
  themeColor: "#0d9488", // teal-600 — matches Clinical Premium primary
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
    <div className="flex min-h-screen flex-col bg-background">
      <header className="border-b bg-card/50 backdrop-blur supports-[backdrop-filter]:bg-card/40">
        <div className="mx-auto flex w-full max-w-3xl items-center justify-between px-4 py-3 sm:px-6">
          <Link href="/triage" className="flex items-center gap-2">
            <span className="flex h-8 w-8 items-center justify-center rounded-md bg-primary text-primary-foreground">
              <Activity className="h-4 w-4" />
            </span>
            <div className="flex flex-col leading-tight">
              <span className="font-heading text-sm font-semibold">
                MedFlow Triage
              </span>
              <span className="text-[11px] text-muted-foreground">
                Multilingual symptom check
              </span>
            </div>
          </Link>
          <span className="hidden items-center gap-1.5 rounded-full bg-emerald-100 px-2.5 py-1 text-[11px] font-medium text-emerald-900 sm:inline-flex">
            <ShieldCheck className="h-3 w-3" />
            Anonymous
          </span>
        </div>
      </header>
      <main className="mx-auto w-full max-w-3xl flex-1 px-2 py-3 sm:px-6 sm:py-6">
        {children}
      </main>
      <footer className="border-t px-4 py-3 text-center text-[11px] text-muted-foreground">
        Not medical advice. For emergencies in India, call <strong>108</strong>.
      </footer>
    </div>
  );
}
