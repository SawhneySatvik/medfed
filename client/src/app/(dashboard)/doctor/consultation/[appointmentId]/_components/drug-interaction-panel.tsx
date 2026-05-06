"use client";

import { AlertOctagon, AlertTriangle, Info, ShieldQuestion } from "lucide-react";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { useDrugInteractions } from "@/lib/hooks/use-clinical-ai";
import { useFeatureFlags } from "@/lib/hooks/use-feature-flags";
import type { DrugInteractionSeverity } from "@/lib/types";

interface DrugInteractionPanelProps {
  drugNames: string[];
}

const SEVERITY_STYLE: Record<
  DrugInteractionSeverity,
  { bg: string; text: string; border: string; icon: React.ComponentType<{ className?: string }> }
> = {
  major: {
    bg: "bg-red-50",
    text: "text-red-900",
    border: "border-red-200",
    icon: AlertOctagon,
  },
  moderate: {
    bg: "bg-amber-50",
    text: "text-amber-900",
    border: "border-amber-200",
    icon: AlertTriangle,
  },
  minor: {
    bg: "bg-sky-50",
    text: "text-sky-900",
    border: "border-sky-200",
    icon: Info,
  },
};

export function DrugInteractionPanel({ drugNames }: DrugInteractionPanelProps) {
  const { data: flags } = useFeatureFlags();
  const query = useDrugInteractions(drugNames);

  if (flags?.ai_clinical === false) return null;
  if (drugNames.filter((d) => d?.trim()).length < 2) return null;

  if (query.isLoading) {
    return (
      <Card className="border-dashed">
        <CardContent className="p-3 text-xs text-muted-foreground">
          Checking drug interactions…
        </CardContent>
      </Card>
    );
  }

  if (query.isError) {
    return (
      <Card className="border-destructive/40">
        <CardContent className="p-3 text-xs text-destructive">
          Couldn&apos;t reach the interaction service. The prescription is
          unchecked — review manually.
        </CardContent>
      </Card>
    );
  }

  const data = query.data;
  if (!data) return null;
  const { items, unmatched_drugs } = data;

  if (items.length === 0 && unmatched_drugs.length === 0) {
    return (
      <Card className="border-emerald-200 bg-emerald-50/50">
        <CardContent className="flex items-center gap-2 p-3 text-xs text-emerald-900">
          <ShieldQuestion className="h-3.5 w-3.5" />
          No interactions found in our curated database.
        </CardContent>
      </Card>
    );
  }

  return (
    <Card>
      <CardHeader className="pb-2">
        <CardTitle className="font-heading text-sm">
          Drug interaction check
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-2 p-3 pt-0">
        {items.map((item, i) => {
          const style = SEVERITY_STYLE[item.severity];
          const Icon = style.icon;
          return (
            <div
              key={i}
              className={`rounded-md border ${style.border} ${style.bg} p-2.5 ${style.text}`}
            >
              <div className="flex items-start gap-2">
                <Icon className="mt-0.5 h-4 w-4 shrink-0" />
                <div className="min-w-0 flex-1 space-y-0.5">
                  <p className="text-xs font-semibold uppercase tracking-wide">
                    {item.severity} · {item.drug_a} ↔ {item.drug_b}
                  </p>
                  <p className="text-xs leading-snug">{item.description}</p>
                  {item.references_url ? (
                    <a
                      href={item.references_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="text-[11px] underline-offset-2 hover:underline"
                    >
                      Reference
                    </a>
                  ) : null}
                </div>
              </div>
            </div>
          );
        })}
        {unmatched_drugs.length > 0 ? (
          <p className="rounded-md border border-dashed bg-muted/40 p-2 text-[11px] text-muted-foreground">
            <strong>Note:</strong> No rules in our curated database for{" "}
            {unmatched_drugs.join(", ")}. Absence of a warning is not a
            guarantee of safety — review manually.
          </p>
        ) : null}
      </CardContent>
    </Card>
  );
}
