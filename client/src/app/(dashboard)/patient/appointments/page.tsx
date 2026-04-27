"use client";

import { CalendarDays, X } from "lucide-react";

import { Card, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { PageHeader } from "@/components/shared/page-header";
import { StatusBadge } from "@/components/shared/status-badge";
import { EmptyState } from "@/components/shared/empty-state";
import { BookAppointmentDialog } from "@/components/appointments/book-appointment-dialog";
import { useAppointments, useCancelAppointment } from "@/lib/hooks/use-appointments";
import { useMyPatientProfile } from "@/lib/hooks/use-patients";
import { formatDate, formatTime } from "@/lib/utils/format";

export default function PatientAppointmentsPage() {
  const { data: profile } = useMyPatientProfile();
  const { data, isLoading } = useAppointments({ per_page: 50 });
  const cancelMutation = useCancelAppointment();

  return (
    <div className="space-y-6">
      <PageHeader title="My Appointments" description="View and manage your appointments">
        {profile && <BookAppointmentDialog patientId={profile.id} />}
      </PageHeader>

      {isLoading ? (
        <div className="space-y-3">
          {[1, 2, 3, 4].map((i) => <Skeleton key={i} className="h-20 w-full" />)}
        </div>
      ) : data?.items && data.items.length > 0 ? (
        <div className="space-y-3">
          {data.items.map((appt) => (
            <Card key={appt.id}>
              <CardContent className="flex items-center justify-between p-4">
                <div className="space-y-1">
                  <div className="flex items-center gap-2">
                    <p className="font-medium">{formatDate(appt.scheduled_date)}</p>
                    <StatusBadge status={appt.status} />
                  </div>
                  <p className="text-sm text-muted-foreground">
                    {formatTime(appt.slot_start)} - {formatTime(appt.slot_end)}
                    {appt.appointment_type && ` | ${appt.appointment_type.toUpperCase()}`}
                  </p>
                  {appt.reason && (
                    <p className="text-xs text-muted-foreground">Reason: {appt.reason}</p>
                  )}
                </div>
                {appt.status === "scheduled" && (
                  <Button
                    variant="ghost"
                    size="sm"
                    className="text-destructive hover:text-destructive"
                    disabled={cancelMutation.isPending}
                    onClick={() => cancelMutation.mutate({ id: appt.id, reason: "Cancelled by patient" })}
                  >
                    <X className="mr-1 h-4 w-4" />
                    Cancel
                  </Button>
                )}
              </CardContent>
            </Card>
          ))}
        </div>
      ) : (
        <EmptyState icon={CalendarDays} title="No appointments yet" description="Book your first appointment to get started">
          {profile && <BookAppointmentDialog patientId={profile.id} />}
        </EmptyState>
      )}
    </div>
  );
}
