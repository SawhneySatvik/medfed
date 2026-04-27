"use client";

import { FlaskConical, AlertTriangle } from "lucide-react";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { PageHeader } from "@/components/shared/page-header";
import { StatusBadge } from "@/components/shared/status-badge";
import { EmptyState } from "@/components/shared/empty-state";
import { useMyPatientProfile } from "@/lib/hooks/use-patients";
import { usePatientLabOrders } from "@/lib/hooks/use-labs";
import { formatDate } from "@/lib/utils/format";

export default function PatientLabsPage() {
  const { data: profile } = useMyPatientProfile();
  const { data, isLoading } = usePatientLabOrders(profile?.id || 0);

  return (
    <div className="space-y-6">
      <PageHeader title="Lab Results" description="Track your lab tests and view results" />

      {isLoading ? (
        <div className="space-y-3">
          {[1, 2, 3].map((i) => <Skeleton key={i} className="h-24 w-full" />)}
        </div>
      ) : data?.items && data.items.length > 0 ? (
        <div className="space-y-3">
          {data.items.map((lab) => (
            <Card key={lab.id}>
              <CardHeader className="flex flex-row items-center justify-between pb-2">
                <div className="flex items-center gap-2">
                  <CardTitle className="text-base">{lab.test_name}</CardTitle>
                  {lab.critical_flag && <AlertTriangle className="h-4 w-4 text-destructive" />}
                </div>
                <StatusBadge status={lab.status} />
              </CardHeader>
              <CardContent>
                <p className="text-xs text-muted-foreground">
                  Ordered: {formatDate(lab.ordered_at)}
                  {lab.completed_at && ` | Completed: ${formatDate(lab.completed_at)}`}
                </p>
                {lab.result && (
                  <div className="mt-2 rounded-md bg-muted/50 p-3 text-sm">
                    {(lab.result as { parameters?: { name: string; value: string; unit?: string; flag?: string }[] }).parameters?.map(
                      (param, idx) => (
                        <div key={idx} className="flex justify-between py-0.5">
                          <span>{param.name}</span>
                          <span className={param.flag === "critical" || param.flag === "high" ? "font-medium text-destructive" : ""}>
                            {param.value} {param.unit || ""}
                          </span>
                        </div>
                      )
                    )}
                  </div>
                )}
              </CardContent>
            </Card>
          ))}
        </div>
      ) : (
        <EmptyState icon={FlaskConical} title="No lab orders" description="Lab tests ordered during consultations will appear here" />
      )}
    </div>
  );
}
