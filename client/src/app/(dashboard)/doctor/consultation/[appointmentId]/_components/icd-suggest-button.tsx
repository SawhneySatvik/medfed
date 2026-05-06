"use client";

import { useState } from "react";
import { Sparkles } from "lucide-react";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import {
  Popover,
  PopoverContent,
  PopoverTrigger,
} from "@/components/ui/popover";
import { Skeleton } from "@/components/ui/skeleton";
import { useFeatureFlags } from "@/lib/hooks/use-feature-flags";
import { useIcdSuggest } from "@/lib/hooks/use-clinical-ai";

interface IcdSuggestButtonProps {
  diagnosisText: string;
  /** Called when the doctor clicks an Apply button on a suggestion. The
   *  parent page is expected to push the chosen code into its ICD-10
   *  list. */
  onApply: (code: string, description: string) => void;
}

export function IcdSuggestButton({
  diagnosisText,
  onApply,
}: IcdSuggestButtonProps) {
  const { data: flags } = useFeatureFlags();
  const suggest = useIcdSuggest();
  const [open, setOpen] = useState(false);

  if (flags?.ai_clinical === false) return null;

  const disabled = !diagnosisText || diagnosisText.trim().length < 2;

  const trigger = () => {
    if (disabled) {
      toast.error("Type a diagnosis first.");
      return;
    }
    setOpen(true);
    suggest.mutate(diagnosisText.trim(), {
      onError: (err: unknown) => {
        const message =
          (err as { response?: { data?: { message?: string } } })?.response
            ?.data?.message ?? "Failed to fetch suggestions.";
        toast.error(message);
        setOpen(false);
      },
    });
  };

  return (
    <Popover open={open} onOpenChange={setOpen}>
      <PopoverTrigger asChild>
        <Button
          type="button"
          size="sm"
          variant="outline"
          onClick={trigger}
          disabled={disabled || suggest.isPending}
        >
          <Sparkles className="mr-1.5 h-3.5 w-3.5 text-primary" />
          {suggest.isPending ? "Looking up…" : "Suggest ICD-10"}
        </Button>
      </PopoverTrigger>
      <PopoverContent className="w-80" align="end">
        <div className="space-y-2">
          <p className="text-xs font-medium uppercase text-muted-foreground">
            Top 3 ICD-10 codes
          </p>
          {suggest.isPending || !suggest.data ? (
            <div className="space-y-2">
              <Skeleton className="h-12 w-full" />
              <Skeleton className="h-12 w-full" />
              <Skeleton className="h-12 w-full" />
            </div>
          ) : suggest.data.suggestions.length === 0 ? (
            <p className="text-sm text-muted-foreground">
              {suggest.data.notes ?? "No confident matches."}
            </p>
          ) : (
            <ul className="space-y-2">
              {suggest.data.suggestions.map((s) => (
                <li
                  key={s.code}
                  className="flex items-start gap-2 rounded-md border p-2"
                >
                  <div className="min-w-0 flex-1">
                    <p className="font-mono text-sm font-semibold">{s.code}</p>
                    <p className="text-xs text-muted-foreground">
                      {s.description}
                    </p>
                    <p className="text-[11px] text-muted-foreground">
                      Confidence: {(s.confidence * 100).toFixed(0)}%
                    </p>
                  </div>
                  <Button
                    type="button"
                    size="sm"
                    variant="ghost"
                    onClick={() => {
                      onApply(s.code, s.description);
                      toast.success(`Added ${s.code}`);
                      setOpen(false);
                    }}
                  >
                    Apply
                  </Button>
                </li>
              ))}
            </ul>
          )}
        </div>
      </PopoverContent>
    </Popover>
  );
}
