"use client";

import { ShieldAlert } from "lucide-react";
import { formatDistanceToNow } from "date-fns";

import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { usePatientRiskFlags } from "@/lib/hooks/use-risk-flags";
import type { RiskFlag } from "@/lib/types";

const SEVERITY_STYLES: Record<RiskFlag["severity"], string> = {
  low: "bg-emerald-100 text-emerald-900 border-emerald-200",
  medium: "bg-amber-100 text-amber-900 border-amber-200",
  high: "bg-orange-100 text-orange-900 border-orange-200",
  critical: "bg-red-100 text-red-900 border-red-200",
};

export function RiskFlagsCard({ patientId }: { patientId: number }) {
  const { data: flags, isLoading } = usePatientRiskFlags(patientId);

  return (
    <Card>
      <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-3">
        <div className="flex items-center gap-2">
          <ShieldAlert className="h-4 w-4 text-primary" />
          <CardTitle className="font-heading text-lg">FL Risk Flags</CardTitle>
        </div>
        {flags && flags.length > 0 ? (
          <Badge variant="outline" className="font-mono text-[11px]">
            {flags.length} active
          </Badge>
        ) : null}
      </CardHeader>
      <CardContent>
        {isLoading ? (
          <Skeleton className="h-16 w-full" />
        ) : !flags || flags.length === 0 ? (
          <p className="text-sm text-muted-foreground">
            No risk flags from federated models yet. Once a super-admin runs FL
            training over a cohort this patient belongs to, the predicted
            severity appears here.
          </p>
        ) : (
          <ul className="space-y-2">
            {flags.map((f) => {
              const tagSlug = f.flag_type.startsWith("fl:")
                ? f.flag_type.slice(3)
                : f.flag_type;
              const score = typeof f.score === "number" ? f.score : null;
              return (
                <li
                  key={f.id}
                  className={`flex items-start gap-3 rounded-md border p-3 ${SEVERITY_STYLES[f.severity]}`}
                >
                  <div className="flex flex-col items-center">
                    <span className="text-[11px] font-semibold uppercase tracking-wide">
                      {f.severity}
                    </span>
                    {score !== null ? (
                      <span className="font-mono text-[10px] opacity-80">
                        p={score.toFixed(2)}
                      </span>
                    ) : null}
                  </div>
                  <div className="min-w-0 flex-1 space-y-0.5">
                    <p className="text-sm font-medium">{tagSlug}</p>
                    {f.description ? (
                      <p className="text-xs opacity-90">{f.description}</p>
                    ) : null}
                    <p className="text-[11px] opacity-75">
                      {f.model_version ?? "model"}
                      {" · "}
                      {formatDistanceToNow(new Date(f.generated_at), {
                        addSuffix: true,
                      })}
                    </p>
                  </div>
                </li>
              );
            })}
          </ul>
        )}
      </CardContent>
    </Card>
  );
}
