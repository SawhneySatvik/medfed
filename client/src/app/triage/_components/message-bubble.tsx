import { Sparkles, User } from "lucide-react";

import type { TriageFinalPayload } from "@/lib/types";

import { UrgencyBadge } from "./urgency-badge";

interface UserBubbleProps {
  text: string;
}

export function UserBubble({ text }: UserBubbleProps) {
  return (
    <div className="flex justify-end">
      <div className="flex max-w-[85%] items-start gap-2.5 sm:max-w-[75%]">
        <div className="rounded-2xl rounded-tr-md bg-gradient-to-br from-teal-600 to-teal-700 px-4 py-2.5 text-[14px] leading-relaxed text-white shadow-sm shadow-teal-900/10 ring-1 ring-inset ring-white/10">
          <p className="whitespace-pre-wrap break-words">{text}</p>
        </div>
        <span className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-teal-100 text-teal-700 ring-1 ring-inset ring-teal-200/60">
          <User className="h-3.5 w-3.5" strokeWidth={2.25} />
        </span>
      </div>
    </div>
  );
}

interface AssistantBubbleProps {
  text: string;
  inFlight: boolean;
  final: TriageFinalPayload | null;
}

export function AssistantBubble({ text, inFlight, final }: AssistantBubbleProps) {
  return (
    <div className="flex justify-start">
      <div className="flex max-w-[92%] items-start gap-2.5 sm:max-w-[82%]">
        <span className="relative mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-gradient-to-br from-teal-500 to-teal-700 text-white shadow-sm shadow-teal-700/15 ring-1 ring-inset ring-white/15">
          <Sparkles className="h-3.5 w-3.5" strokeWidth={2.25} />
        </span>
        <div className="space-y-2.5">
          <div className="rounded-2xl rounded-tl-md border border-border/70 bg-card px-4 py-2.5 text-[14px] leading-relaxed text-foreground/90 shadow-sm">
            <p className="whitespace-pre-wrap break-words">
              {text}
              {inFlight && (
                <span
                  aria-hidden
                  className="ml-1.5 inline-flex translate-y-[1px] gap-0.5 align-middle"
                >
                  <span className="h-1.5 w-1.5 animate-[pulse_1.2s_ease-in-out_infinite] rounded-full bg-teal-500/70" />
                  <span className="h-1.5 w-1.5 animate-[pulse_1.2s_ease-in-out_0.2s_infinite] rounded-full bg-teal-500/70" />
                  <span className="h-1.5 w-1.5 animate-[pulse_1.2s_ease-in-out_0.4s_infinite] rounded-full bg-teal-500/70" />
                </span>
              )}
            </p>
          </div>
          {final && (
            <div className="space-y-2 pl-1">
              <UrgencyBadge urgency={final.urgency} />
              {final.recommended_action && (
                <div className="rounded-xl border border-border/60 bg-muted/40 px-3.5 py-2.5 text-[13px] leading-relaxed text-foreground/80">
                  <p className="mb-0.5 text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">
                    Recommended next step
                  </p>
                  <p>{final.recommended_action}</p>
                </div>
              )}
              {final.follow_up_questions &&
                final.follow_up_questions.length > 0 && (
                  <div className="space-y-1.5 px-1">
                    <p className="text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">
                      Follow-up
                    </p>
                    <ul className="space-y-1">
                      {final.follow_up_questions.map((q, i) => (
                        <li
                          key={i}
                          className="flex items-start gap-2 text-[13px] text-muted-foreground"
                        >
                          <span className="mt-1.5 inline-block h-1 w-1 shrink-0 rounded-full bg-teal-500/70" />
                          <span className="leading-relaxed">{q}</span>
                        </li>
                      ))}
                    </ul>
                  </div>
                )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
