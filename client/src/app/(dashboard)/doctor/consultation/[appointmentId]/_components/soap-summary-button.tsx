"use client";

import { useState } from "react";
import { Sparkles } from "lucide-react";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Skeleton } from "@/components/ui/skeleton";
import { useFeatureFlags } from "@/lib/hooks/use-feature-flags";
import { useSoapSummary } from "@/lib/hooks/use-clinical-ai";

interface SoapSummaryButtonProps {
  consultationId: number | null;
}

export function SoapSummaryButton({ consultationId }: SoapSummaryButtonProps) {
  const { data: flags } = useFeatureFlags();
  const summarise = useSoapSummary();
  const [open, setOpen] = useState(false);

  if (flags?.ai_clinical === false) return null;

  const trigger = () => {
    if (!consultationId) {
      toast.error("Save the consultation first.");
      return;
    }
    setOpen(true);
    summarise.mutate(consultationId, {
      onError: (err: unknown) => {
        const message =
          (err as { response?: { data?: { message?: string } } })?.response
            ?.data?.message ?? "Failed to summarise.";
        toast.error(message);
        setOpen(false);
      },
    });
  };

  return (
    <>
      <Button
        type="button"
        size="sm"
        variant="outline"
        onClick={trigger}
        disabled={!consultationId || summarise.isPending}
      >
        <Sparkles className="mr-1.5 h-3.5 w-3.5 text-primary" />
        {summarise.isPending ? "Summarising…" : "Summarise SOAP"}
      </Button>

      <Dialog open={open} onOpenChange={setOpen}>
        <DialogContent className="sm:max-w-lg">
          <DialogHeader>
            <DialogTitle>SOAP summary</DialogTitle>
            <DialogDescription>
              AI-generated digest of the current SOAP note + vitals + ICD-10
              codes. Verify before relying on it.
            </DialogDescription>
          </DialogHeader>
          <div className="space-y-3">
            {summarise.isPending || !summarise.data ? (
              <div className="space-y-2">
                <Skeleton className="h-4 w-full" />
                <Skeleton className="h-4 w-full" />
                <Skeleton className="h-4 w-2/3" />
              </div>
            ) : (
              <div className="space-y-3 text-sm">
                <p className="leading-relaxed">{summarise.data.summary}</p>
                {summarise.data.key_findings &&
                  summarise.data.key_findings.length > 0 && (
                    <div>
                      <p className="text-xs font-medium uppercase text-muted-foreground">
                        Key findings
                      </p>
                      <ul className="mt-1 list-disc space-y-0.5 pl-4 text-sm">
                        {summarise.data.key_findings.map((f, i) => (
                          <li key={i}>{f}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                {summarise.data.differential_diagnoses &&
                  summarise.data.differential_diagnoses.length > 0 && (
                    <div>
                      <p className="text-xs font-medium uppercase text-muted-foreground">
                        Differential diagnoses to consider
                      </p>
                      <ul className="mt-1 list-disc space-y-0.5 pl-4 text-sm text-muted-foreground">
                        {summarise.data.differential_diagnoses.map((d, i) => (
                          <li key={i}>{d}</li>
                        ))}
                      </ul>
                    </div>
                  )}
              </div>
            )}
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setOpen(false)}>
              Close
            </Button>
            {summarise.data ? (
              <Button
                onClick={() => {
                  navigator.clipboard.writeText(summarise.data!.summary);
                  toast.success("Summary copied to clipboard");
                }}
              >
                Copy summary
              </Button>
            ) : null}
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </>
  );
}
