import { Sparkles, User } from "lucide-react";

import type { TriageFinalPayload } from "@/lib/types";

import { UrgencyBadge } from "./urgency-badge";

interface UserBubbleProps {
  text: string;
}

export function UserBubble({ text }: UserBubbleProps) {
  return (
    <div className="flex justify-end">
      <div className="flex max-w-[85%] items-start gap-2 sm:max-w-[75%]">
        <div className="rounded-2xl rounded-tr-sm bg-primary px-3.5 py-2 text-sm text-primary-foreground shadow-sm">
          <p className="whitespace-pre-wrap break-words">{text}</p>
        </div>
        <span className="mt-1 flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-primary/15 text-primary">
          <User className="h-3.5 w-3.5" />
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
      <div className="flex max-w-[90%] items-start gap-2 sm:max-w-[80%]">
        <span className="mt-1 flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-emerald-100 text-emerald-700">
          <Sparkles className="h-3.5 w-3.5" />
        </span>
        <div className="space-y-2">
          <div className="rounded-2xl rounded-tl-sm border bg-card px-3.5 py-2 text-sm shadow-sm">
            <p className="whitespace-pre-wrap break-words">
              {text}
              {inFlight && (
                <span
                  aria-hidden
                  className="ml-1 inline-block h-2 w-2 animate-pulse rounded-full bg-muted-foreground/60 align-middle"
                />
              )}
            </p>
          </div>
          {final && (
            <div className="space-y-2">
              <UrgencyBadge urgency={final.urgency} />
              {final.recommended_action && (
                <p className="rounded-md bg-muted/50 px-3 py-2 text-xs text-muted-foreground">
                  <span className="font-medium text-foreground">
                    Recommended:&nbsp;
                  </span>
                  {final.recommended_action}
                </p>
              )}
              {final.follow_up_questions &&
                final.follow_up_questions.length > 0 && (
                  <ul className="ml-4 list-disc space-y-0.5 text-xs text-muted-foreground">
                    {final.follow_up_questions.map((q, i) => (
                      <li key={i}>{q}</li>
                    ))}
                  </ul>
                )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
