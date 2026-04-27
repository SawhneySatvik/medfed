"use client";

import Link from "next/link";
import { Stethoscope } from "lucide-react";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { StatusBadge } from "@/components/shared/status-badge";
import { PageHeader } from "@/components/shared/page-header";
import { EmptyState } from "@/components/shared/empty-state";
import { useDoctors } from "@/lib/hooks/use-doctors";
import { formatCurrency } from "@/lib/utils/format";

export default function PatientDoctorsPage() {
  const { data, isLoading } = useDoctors({ per_page: 50 });
  const doctors = data?.items ?? [];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Find Doctors"
        description="Browse available doctors and book appointments"
      />

      {isLoading ? (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {Array.from({ length: 6 }).map((_, i) => (
            <Card key={i}>
              <CardContent className="space-y-3 pt-6">
                <Skeleton className="h-6 w-3/4" />
                <Skeleton className="h-4 w-1/2" />
                <Skeleton className="h-4 w-1/3" />
                <Skeleton className="h-9 w-full" />
              </CardContent>
            </Card>
          ))}
        </div>
      ) : doctors.length === 0 ? (
        <EmptyState
          icon={Stethoscope}
          title="No doctors found"
          description="There are no doctors available at the moment"
        />
      ) : (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {doctors.map((doctor) => (
            <Card key={doctor.id} className="transition-shadow hover:shadow-md">
              <CardHeader className="pb-2">
                <CardTitle className="text-lg">{doctor.user_name}</CardTitle>
                <p className="text-sm text-muted-foreground">
                  {doctor.specialization ?? "General"}{" "}
                  {doctor.department && `\u2022 ${doctor.department}`}
                </p>
              </CardHeader>
              <CardContent className="space-y-3">
                <p className="text-lg font-semibold">
                  {formatCurrency(doctor.consultation_fee)}
                </p>
                <div className="flex flex-wrap gap-2">
                  <StatusBadge
                    status={doctor.is_available ? "available" : "cancelled"}
                  />
                  {doctor.accepting_new_patients && (
                    <Badge variant="outline" className="bg-success/10 text-success border-success/20 text-xs font-medium">
                      Accepting New Patients
                    </Badge>
                  )}
                </div>
                <Button asChild className="w-full">
                  <Link href="/patient/appointments">Book Appointment</Link>
                </Button>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
