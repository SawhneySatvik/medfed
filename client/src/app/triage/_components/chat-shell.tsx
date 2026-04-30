"use client";

import { useCallback, useMemo, useRef } from "react";
import { AlertCircle, RotateCcw } from "lucide-react";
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

export function ChatShell() {
  const triage = useTriage();
  const isStreaming = triage.status === "streaming";
  const hasMessages = triage.messages.length > 0;

  const suggestions =
    SUGGESTED_PROMPTS[triage.language] ?? SUGGESTED_PROMPTS.en;

  // Resolve the BCP-47 locale for the chosen language so the speech
  // recogniser uses the right model. The languages query is shared
  // with LanguagePicker so this hits the cache.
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

  // Track the user's coords (provided by FacilityList → useGeolocation)
  // so subsequent chat sends include them. Held in a ref because we
  // only read it at submit time and want zero re-renders.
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
    <div className="flex h-full min-h-[calc(100vh-9rem)] flex-col gap-3">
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
            className="text-xs"
          >
            <RotateCcw className="mr-1 h-3 w-3" />
            New conversation
          </Button>
        )}
      </div>

      <DisclaimerBanner />

      <div className="flex-1 overflow-y-auto rounded-lg border bg-background/40 p-2 sm:p-4">
        {hasMessages ? (
          <MessageList messages={triage.messages} />
        ) : (
          <EmptyState
            language={triage.language}
            suggestions={suggestions}
            onPick={handleSend}
          />
        )}
      </div>

      {triage.errorMessage && (
        <div className="flex items-start gap-2 rounded-md border border-destructive/30 bg-destructive/10 px-3 py-2 text-xs text-destructive">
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
                className="shrink-0 rounded border border-destructive/40 px-2 py-0.5 text-[11px] font-medium hover:bg-destructive/15"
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

function EmptyState({
  language,
  suggestions,
  onPick,
}: {
  language: string;
  suggestions: string[];
  onPick: (text: string) => void;
}) {
  return (
    <div className="mx-auto flex h-full max-w-md flex-col items-center justify-center gap-4 py-8 text-center">
      <h1 className="font-heading text-xl font-semibold tracking-tight sm:text-2xl">
        {language === "hi"
          ? "हम कैसे मदद कर सकते हैं?"
          : "How can we help today?"}
      </h1>
      <p className="text-sm text-muted-foreground">
        {language === "hi"
          ? "अपने लक्षण नीचे टाइप करें — हम आपको तुरंत बताएँगे कि कितनी जल्दी डॉक्टर से मिलना चाहिए।"
          : "Describe your symptoms below — we'll tell you how soon you should see a clinician."}
      </p>
      <div className="grid w-full gap-2">
        {suggestions.map((s) => (
          <button
            key={s}
            type="button"
            onClick={() => onPick(s)}
            className="rounded-md border bg-card px-3 py-2 text-left text-sm transition hover:bg-accent"
          >
            {s}
          </button>
        ))}
      </div>
    </div>
  );
}
