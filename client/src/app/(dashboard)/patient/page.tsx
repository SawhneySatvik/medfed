"use client";

import Link from "next/link";
import { CalendarDays, Pill, FlaskConical, Receipt, Sparkles } from "lucide-react";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { PageHeader } from "@/components/shared/page-header";
import { StatusBadge } from "@/components/shared/status-badge";
import { BookAppointmentDialog } from "@/components/appointments/book-appointment-dialog";
import { useMyPatientProfile } from "@/lib/hooks/use-patients";
import { useAppointments } from "@/lib/hooks/use-appointments";
import { usePatientPrescriptions } from "@/lib/hooks/use-prescriptions";
import { useFeatureFlags } from "@/lib/hooks/use-feature-flags";
import { formatDate, formatTime } from "@/lib/utils/format";

export default function PatientDashboard() {
  const { data: profile, isLoading: profileLoading } = useMyPatientProfile();
  const { data: appointments, isLoading: apptsLoading } = useAppointments({ per_page: 5 });
  const { data: prescriptions } = usePatientPrescriptions(profile?.id || 0);
  const { data: featureFlags } = useFeatureFlags();

  const upcomingCount = appointments?.items?.filter(
    (a) => a.status === "scheduled" || a.status === "checked_in"
  ).length || 0;

  const activeRxCount = prescriptions?.items?.filter(
    (p) => p.status === "active"
  ).length || 0;

  return (
    <div className="space-y-6">
      <PageHeader
        title={profileLoading ? "Dashboard" : `Welcome, ${profile?.first_name || "Patient"}`}
        description="Overview of your health records and upcoming appointments"
      >
        {profile && <BookAppointmentDialog patientId={profile.id} />}
      </PageHeader>

      {featureFlags?.ai_triage !== false && (
        <Card className="overflow-hidden border-emerald-200 bg-gradient-to-r from-emerald-50 to-teal-50">
          <CardContent className="flex flex-col items-start gap-3 p-4 sm:flex-row sm:items-center sm:justify-between">
            <div className="flex items-start gap-3">
              <span className="mt-0.5 flex h-9 w-9 items-center justify-center rounded-md bg-emerald-100 text-emerald-700">
                <Sparkles className="h-4 w-4" />
              </span>
              <div>
                <p className="text-sm font-semibold">Need a quick health check?</p>
                <p className="text-xs text-muted-foreground">
                  Talk to MedFlow Triage in your language and get an urgency
                  recommendation in seconds.
                </p>
              </div>
            </div>
            <Button asChild size="sm" variant="default">
              <Link href="/triage">Open triage</Link>
            </Button>
          </CardContent>
        </Card>
      )}

      {/* Stat Cards */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard
          title="Appointments"
          icon={CalendarDays}
          value={apptsLoading ? null : String(upcomingCount)}
          subtitle="Upcoming"
        />
        <StatCard
          title="Prescriptions"
          icon={Pill}
          value={String(activeRxCount)}
          subtitle="Active"
        />
        <StatCard
          title="Lab Results"
          icon={FlaskConical}
          value="—"
          subtitle="Pending"
        />
        <StatCard
          title="Invoices"
          icon={Receipt}
          value="—"
          subtitle="Unpaid"
        />
      </div>

      {/* Upcoming Appointments */}
      <Card>
        <CardHeader className="flex flex-row items-center justify-between">
          <CardTitle className="font-heading text-lg">Upcoming Appointments</CardTitle>
          <Button variant="ghost" size="sm" asChild>
            <Link href="/patient/appointments">View all</Link>
          </Button>
        </CardHeader>
        <CardContent>
          {apptsLoading ? (
            <div className="space-y-3">
              {[1, 2, 3].map((i) => (
                <Skeleton key={i} className="h-16 w-full" />
              ))}
            </div>
          ) : appointments?.items && appointments.items.length > 0 ? (
            <div className="space-y-3">
              {appointments.items.slice(0, 5).map((appt) => (
                <div
                  key={appt.id}
                  className="flex items-center justify-between rounded-lg border p-3"
                >
                  <div className="space-y-1">
                    <p className="text-sm font-medium">
                      {formatDate(appt.scheduled_date)}
                    </p>
                    <p className="text-xs text-muted-foreground">
                      {formatTime(appt.slot_start)} - {formatTime(appt.slot_end)}
                      {appt.reason && ` | ${appt.reason}`}
                    </p>
                  </div>
                  <StatusBadge status={appt.status} />
                </div>
              ))}
            </div>
          ) : (
            <p className="py-6 text-center text-sm text-muted-foreground">
              No upcoming appointments.{" "}
              {profile && (
                <BookAppointmentDialog
                  patientId={profile.id}
                  trigger={
                    <button className="font-medium text-primary hover:underline">
                      Book one now
                    </button>
                  }
                />
              )}
            </p>
          )}
        </CardContent>
      </Card>
    </div>
  );
}

function StatCard({
  title,
  icon: Icon,
  value,
  subtitle,
}: {
  title: string;
  icon: React.ComponentType<{ className?: string }>;
  value: string | null;
  subtitle: string;
}) {
  return (
    <Card className="transition-shadow hover:shadow-md">
      <CardHeader className="flex flex-row items-center justify-between pb-2">
        <CardTitle className="text-sm font-medium text-muted-foreground">
          {title}
        </CardTitle>
        <Icon className="h-4 w-4 text-muted-foreground" />
      </CardHeader>
      <CardContent>
        {value === null ? (
          <Skeleton className="h-8 w-12" />
        ) : (
          <div className="text-2xl font-bold">{value}</div>
        )}
        <p className="text-xs text-muted-foreground">{subtitle}</p>
      </CardContent>
    </Card>
  );
}
