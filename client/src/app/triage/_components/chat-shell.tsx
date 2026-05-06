"use client";

import { useCallback, useMemo, useRef } from "react";
import {
  AlertCircle,
  ArrowRight,
  RotateCcw,
  Sparkles,
  Stethoscope,
} from "lucide-react";
import { useQuery } from "@tanstack/react-query";

import { Button } from "@/components/ui/button";
import { getLanguages } from "@/lib/api/triage";
import { queryKeys } from "@/lib/constants/query-keys";
import { useTriage } from "@/lib/hooks/use-triage";

import { Composer } from "./composer";
import { DisclaimerBanner } from "./disclaimer-banner";
import { FacilityList } from "./facility-list";
import { LanguagePicker } from "./language-picker";
import { MessageList } from "./message-list";

const FALLBACK_STT_LOCALES: Record<string, string> = {
  en: "en-IN",
  hi: "hi-IN",
  ta: "ta-IN",
  te: "te-IN",
  bn: "bn-IN",
  kn: "kn-IN",
};

const SUGGESTED_PROMPTS: Record<string, string[]> = {
  en: [
    "I have a fever and sore throat for two days.",
    "Sharp chest pain and trouble breathing right now.",
    "My child has been vomiting since morning.",
  ],
  hi: [
    "दो दिन से बुखार और गले में खराश है।",
    "अभी सीने में तेज़ दर्द और साँस लेने में दिक्कत है।",
    "मेरे बच्चे को सुबह से उल्टी हो रही है।",
  ],
};

const HERO_COPY: Record<string, { title: string; sub: string; chips: string }> =
  {
    en: {
      title: "How can we help today?",
      sub: "Describe your symptoms — we'll tell you how soon you should see a clinician and where to go.",
      chips: "Try one of these",
    },
    hi: {
      title: "हम कैसे मदद कर सकते हैं?",
      sub: "अपने लक्षण नीचे टाइप करें — हम तुरंत बताएँगे कि कितनी जल्दी डॉक्टर से मिलना चाहिए।",
      chips: "इनमें से एक आज़माएँ",
    },
  };

export function ChatShell() {
  const triage = useTriage();
  const isStreaming = triage.status === "streaming";
  const hasMessages = triage.messages.length > 0;

  const suggestions =
    SUGGESTED_PROMPTS[triage.language] ?? SUGGESTED_PROMPTS.en;
  const hero = HERO_COPY[triage.language] ?? HERO_COPY.en;

  const { data: languages } = useQuery({
    queryKey: queryKeys.triage.languages,
    queryFn: getLanguages,
    staleTime: 5 * 60 * 1000,
  });
  const sttLocale = useMemo(() => {
    const match = languages?.find((l) => l.code === triage.language);
    return (
      match?.stt_locale ??
      FALLBACK_STT_LOCALES[triage.language] ??
      "en-IN"
    );
  }, [languages, triage.language]);

  const coordsRef = useRef<{ lat: number; lng: number } | null>(null);
  const onLocationKnown = useCallback((lat: number, lng: number) => {
    coordsRef.current = { lat, lng };
  }, []);

  const handleSend = useCallback(
    (text: string) => {
      const c = coordsRef.current;
      triage.sendMessage(
        text,
        c ? { latitude: c.lat, longitude: c.lng } : undefined,
      );
    },
    [triage],
  );

  return (
    <div className="flex h-full min-h-[calc(100vh-12rem)] flex-col gap-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <LanguagePicker
          value={triage.language}
          onChange={triage.setLanguage}
          disabled={isStreaming}
        />
        {hasMessages && (
          <Button
            type="button"
            variant="ghost"
            size="sm"
            onClick={triage.reset}
            className="h-8 text-xs text-muted-foreground hover:text-foreground"
          >
            <RotateCcw className="mr-1.5 h-3 w-3" />
            New conversation
          </Button>
        )}
      </div>

      <DisclaimerBanner />

      <div className="flex-1 overflow-y-auto rounded-2xl border border-border/60 bg-card/40 p-3 shadow-[0_1px_0_0_rgba(255,255,255,0.6)_inset,0_8px_24px_-12px_rgba(15,23,42,0.08)] backdrop-blur-sm sm:p-5">
        {hasMessages ? (
          <MessageList messages={triage.messages} />
        ) : (
          <EmptyState
            title={hero.title}
            subtitle={hero.sub}
            chipsLabel={hero.chips}
            suggestions={suggestions}
            onPick={handleSend}
          />
        )}
      </div>

      {triage.errorMessage && (
        <div className="flex items-start gap-2 rounded-xl border border-destructive/30 bg-destructive/5 px-3 py-2.5 text-xs text-destructive">
          <AlertCircle className="mt-0.5 h-3.5 w-3.5 shrink-0" />
          <p className="flex-1 leading-snug">{triage.errorMessage}</p>
          {(() => {
            const lastUserText = [...triage.messages]
              .reverse()
              .find((m) => m.role === "user")?.text;
            if (!lastUserText) return null;
            return (
              <button
                type="button"
                onClick={() => handleSend(lastUserText)}
                className="shrink-0 rounded-md border border-destructive/40 bg-background/60 px-2 py-0.5 text-[11px] font-medium hover:bg-destructive/10"
              >
                Retry
              </button>
            );
          })()}
        </div>
      )}

      <FacilityList
        urgency={triage.latestUrgency}
        onLocationKnown={onLocationKnown}
      />

      <Composer
        disabled={isStreaming}
        isStreaming={isStreaming}
        language={triage.language}
        sttLocale={sttLocale}
        onSend={handleSend}
        onStop={triage.cancel}
      />
    </div>
  );
}

interface EmptyStateProps {
  title: string;
  subtitle: string;
  chipsLabel: string;
  suggestions: string[];
  onPick: (text: string) => void;
}

function EmptyState({
  title,
  subtitle,
  chipsLabel,
  suggestions,
  onPick,
}: EmptyStateProps) {
  return (
    <div className="mx-auto flex h-full max-w-xl flex-col items-center justify-center gap-7 py-10 text-center sm:py-16">
      <div className="relative flex h-16 w-16 items-center justify-center rounded-2xl bg-gradient-to-br from-teal-500 to-teal-700 shadow-lg shadow-teal-700/20 ring-1 ring-inset ring-white/15">
        <Stethoscope className="h-7 w-7 text-white" strokeWidth={2} />
        <span
          aria-hidden
          className="absolute -inset-1 rounded-3xl bg-teal-400/25 blur-xl"
        />
      </div>

      <div className="space-y-3">
        <h1 className="font-heading text-2xl font-semibold tracking-tight text-foreground sm:text-3xl">
          {title}
        </h1>
        <p className="mx-auto max-w-md text-sm leading-relaxed text-muted-foreground sm:text-[15px]">
          {subtitle}
        </p>
      </div>

      <div className="w-full space-y-2.5">
        <div className="flex items-center justify-center gap-2 text-[11px] font-medium uppercase tracking-wider text-muted-foreground/80">
          <Sparkles className="h-3 w-3" />
          {chipsLabel}
        </div>
        <div className="grid w-full gap-2">
          {suggestions.map((s) => (
            <button
              key={s}
              type="button"
              onClick={() => onPick(s)}
              className="group flex items-center justify-between gap-3 rounded-xl border border-border/70 bg-card px-4 py-3 text-left text-sm shadow-sm transition-all hover:-translate-y-px hover:border-teal-200 hover:bg-teal-50/40 hover:shadow-md"
            >
              <span className="leading-snug text-foreground/90">{s}</span>
              <ArrowRight className="h-4 w-4 shrink-0 text-muted-foreground/60 transition-all group-hover:translate-x-0.5 group-hover:text-teal-700" />
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}
