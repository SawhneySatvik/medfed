"use client";

import { useState } from "react";
import { FileText } from "lucide-react";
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
import { useDischargeSummary } from "@/lib/hooks/use-clinical-ai";
import { useFeatureFlags } from "@/lib/hooks/use-feature-flags";

interface DischargeSummaryButtonProps {
  consultationId: number | null;
}

export function DischargeSummaryButton({
  consultationId,
}: DischargeSummaryButtonProps) {
  const { data: flags } = useFeatureFlags();
  const generate = useDischargeSummary();
  const [open, setOpen] = useState(false);

  if (flags?.ai_clinical === false) return null;

  const trigger = () => {
    if (!consultationId) {
      toast.error("Save the consultation first.");
      return;
    }
    setOpen(true);
    generate.mutate(consultationId, {
      onError: (err: unknown) => {
        const message =
          (err as { response?: { data?: { message?: string } } })?.response
            ?.data?.message ?? "Failed to generate discharge summary.";
        toast.error(message);
        setOpen(false);
      },
    });
  };

  const buildPlainText = () => {
    if (!generate.data) return "";
    const d = generate.data;
    const lines = [
      "DISCHARGE SUMMARY",
      "",
      d.summary,
      "",
      "Medications at discharge:",
      ...d.medications_at_discharge.map((m) => `  - ${m}`),
      "",
      "Follow-up instructions:",
      ...d.follow_up_instructions.map((m) => `  - ${m}`),
      "",
      "Return immediately if:",
      ...d.red_flags.map((m) => `  - ${m}`),
    ];
    return lines.join("\n");
  };

  return (
    <>
      <Button
        type="button"
        size="sm"
        onClick={trigger}
        disabled={!consultationId || generate.isPending}
      >
        <FileText className="mr-1.5 h-3.5 w-3.5" />
        {generate.isPending ? "Generating…" : "Generate discharge summary"}
      </Button>

      <Dialog open={open} onOpenChange={setOpen}>
        <DialogContent className="sm:max-w-2xl">
          <DialogHeader>
            <DialogTitle>Discharge summary (draft)</DialogTitle>
            <DialogDescription>
              AI-drafted handover document. Review for accuracy before sharing
              with the patient or downstream clinicians.
            </DialogDescription>
          </DialogHeader>
          <div className="max-h-[60vh] space-y-4 overflow-y-auto">
            {generate.isPending || !generate.data ? (
              <div className="space-y-2">
                <Skeleton className="h-4 w-full" />
                <Skeleton className="h-4 w-full" />
                <Skeleton className="h-4 w-3/4" />
                <Skeleton className="h-32 w-full" />
              </div>
            ) : (
              <Sections data={generate.data} />
            )}
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setOpen(false)}>
              Close
            </Button>
            {generate.data ? (
              <Button
                onClick={() => {
                  navigator.clipboard.writeText(buildPlainText());
                  toast.success("Discharge summary copied to clipboard");
                }}
              >
                Copy as text
              </Button>
            ) : null}
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </>
  );
}

function Sections({
  data,
}: {
  data: import("@/lib/types").DischargeSummary;
}) {
  return (
    <div className="space-y-4 text-sm">
      <section>
        <h3 className="text-xs font-medium uppercase text-muted-foreground">
          Summary
        </h3>
        <p className="mt-1 leading-relaxed">{data.summary}</p>
      </section>
      <section>
        <h3 className="text-xs font-medium uppercase text-muted-foreground">
          Medications at discharge
        </h3>
        {data.medications_at_discharge.length === 0 ? (
          <p className="mt-1 text-muted-foreground">None.</p>
        ) : (
          <ul className="mt-1 list-disc space-y-0.5 pl-4">
            {data.medications_at_discharge.map((m, i) => (
              <li key={i}>{m}</li>
            ))}
          </ul>
        )}
      </section>
      <section>
        <h3 className="text-xs font-medium uppercase text-muted-foreground">
          Follow-up instructions
        </h3>
        <ul className="mt-1 list-disc space-y-0.5 pl-4">
          {data.follow_up_instructions.map((m, i) => (
            <li key={i}>{m}</li>
          ))}
        </ul>
      </section>
      <section>
        <h3 className="text-xs font-medium uppercase text-destructive">
          Return immediately if:
        </h3>
        <ul className="mt-1 list-disc space-y-0.5 pl-4 text-destructive">
          {data.red_flags.map((m, i) => (
            <li key={i}>{m}</li>
          ))}
        </ul>
      </section>
    </div>
  );
}
