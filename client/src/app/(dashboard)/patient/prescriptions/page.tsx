"use client";

import { Pill } from "lucide-react";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { PageHeader } from "@/components/shared/page-header";
import { StatusBadge } from "@/components/shared/status-badge";
import { EmptyState } from "@/components/shared/empty-state";
import { useMyPatientProfile } from "@/lib/hooks/use-patients";
import { usePatientPrescriptions } from "@/lib/hooks/use-prescriptions";
import { formatDate } from "@/lib/utils/format";

export default function PatientPrescriptionsPage() {
  const { data: profile } = useMyPatientProfile();
  const { data, isLoading } = usePatientPrescriptions(profile?.id || 0);

  return (
    <div className="space-y-6">
      <PageHeader title="My Prescriptions" description="View your prescribed medications" />

      {isLoading ? (
        <div className="space-y-3">
          {[1, 2, 3].map((i) => <Skeleton key={i} className="h-32 w-full" />)}
        </div>
      ) : data?.items && data.items.length > 0 ? (
        <div className="space-y-4">
          {data.items.map((rx) => (
            <Card key={rx.id}>
              <CardHeader className="flex flex-row items-center justify-between pb-3">
                <div>
                  <CardTitle className="text-base">Prescription #{rx.id}</CardTitle>
                  <p className="text-xs text-muted-foreground">{formatDate(rx.created_at)}</p>
                </div>
                <StatusBadge status={rx.status} />
              </CardHeader>
              <CardContent>
                <div className="space-y-2">
                  {rx.items.map((item, idx) => (
                    <div key={idx} className="flex items-center justify-between rounded-md bg-muted/50 px-3 py-2 text-sm">
                      <div>
                        <span className="font-medium">{item.drug_name}</span>
                        {item.dosage && <span className="text-muted-foreground"> — {item.dosage}</span>}
                      </div>
                      <div className="text-xs text-muted-foreground">
                        {[item.frequency, item.duration].filter(Boolean).join(" | ")}
                      </div>
                    </div>
                  ))}
                </div>
                {rx.notes && <p className="mt-3 text-xs text-muted-foreground">Note: {rx.notes}</p>}
              </CardContent>
            </Card>
          ))}
        </div>
      ) : (
        <EmptyState icon={Pill} title="No prescriptions" description="Your prescriptions will appear here after a consultation" />
      )}
    </div>
  );
}
