"use client";

import { useMemo } from "react";
import Link from "next/link";
import {
  CalendarDays,
  CheckCircle2,
  Clock,
  Play,
  Users,
} from "lucide-react";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { PageHeader } from "@/components/shared/page-header";
import { StatusBadge } from "@/components/shared/status-badge";
import { EmptyState } from "@/components/shared/empty-state";
import { useAppointments } from "@/lib/hooks/use-appointments";
import { formatTime } from "@/lib/utils/format";
import type { Appointment } from "@/lib/types";

function isToday(dateStr: string): boolean {
  const today = new Date();
  const d = new Date(dateStr);
  return (
    d.getFullYear() === today.getFullYear() &&
    d.getMonth() === today.getMonth() &&
    d.getDate() === today.getDate()
  );
}

export default function DoctorDashboard() {
  const { data, isLoading } = useAppointments({ per_page: 100 });

  const todayAppointments = useMemo(() => {
    if (!data?.items) return [];
    return data.items
      .filter((a) => isToday(a.scheduled_date))
      .sort((a, b) => a.slot_start.localeCompare(b.slot_start));
  }, [data]);

  const completedCount = todayAppointments.filter(
    (a) => a.status === "completed"
  ).length;

  const inProgressCount = todayAppointments.filter(
    (a) => a.status === "in_progress"
  ).length;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Doctor Dashboard"
        description="Today's schedule and patient queue"
      >
        <Button asChild>
          <Link href="/doctor/appointments">All Appointments</Link>
        </Button>
      </PageHeader>

      {/* Stat cards */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard
          title="Today's Appointments"
          icon={CalendarDays}
          value={isLoading ? null : String(todayAppointments.length)}
          subtitle="Scheduled"
        />
        <StatCard
          title="Completed"
          icon={CheckCircle2}
          value={isLoading ? null : String(completedCount)}
          subtitle="Today"
        />
        <StatCard
          title="In Progress"
          icon={Clock}
          value={isLoading ? null : String(inProgressCount)}
          subtitle="Active now"
        />
        <StatCard
          title="Patients Seen"
          icon={Users}
          value={
            isLoading ? null : String(completedCount + inProgressCount)
          }
          subtitle="Today"
        />
      </div>

      {/* Today's queue */}
      <Card>
        <CardHeader className="flex flex-row items-center justify-between">
          <CardTitle className="font-heading text-lg">
            Today&apos;s Queue
          </CardTitle>
          <Button variant="ghost" size="sm" asChild>
            <Link href="/doctor/appointments">View all</Link>
          </Button>
        </CardHeader>
        <CardContent>
          {isLoading ? (
            <div className="space-y-3">
              {[1, 2, 3, 4].map((i) => (
                <Skeleton key={i} className="h-20 w-full" />
              ))}
            </div>
          ) : todayAppointments.length > 0 ? (
            <div className="space-y-3">
              {todayAppointments.map((appt) => (
                <AppointmentQueueCard key={appt.id} appointment={appt} />
              ))}
            </div>
          ) : (
            <EmptyState
              icon={CalendarDays}
              title="No appointments today"
              description="Your schedule is clear for today."
            />
          )}
        </CardContent>
      </Card>
    </div>
  );
}

function AppointmentQueueCard({ appointment }: { appointment: Appointment }) {
  const canStart =
    appointment.status === "checked_in" ||
    appointment.status === "scheduled";

  return (
    <div className="flex items-center justify-between rounded-lg border p-4 transition-shadow hover:shadow-sm">
      <div className="space-y-1">
        <div className="flex items-center gap-2">
          <p className="font-medium">
            {formatTime(appointment.slot_start)} -{" "}
            {formatTime(appointment.slot_end)}
          </p>
          <StatusBadge status={appointment.status} />
        </div>
        <p className="text-sm text-muted-foreground">
          Patient #{appointment.patient_id}
          {appointment.appointment_type &&
            ` | ${appointment.appointment_type.toUpperCase()}`}
        </p>
        {appointment.reason && (
          <p className="text-xs text-muted-foreground">
            Reason: {appointment.reason}
          </p>
        )}
      </div>
      {canStart && (
        <Button size="sm" asChild>
          <Link
            href={`/doctor/consultation/${appointment.id}`}
          >
            <Play className="mr-1.5 h-3.5 w-3.5" />
            Start Consultation
          </Link>
        </Button>
      )}
      {appointment.status === "in_progress" && (
        <Button size="sm" variant="outline" asChild>
          <Link
            href={`/doctor/consultation/${appointment.id}`}
          >
            Continue
          </Link>
        </Button>
      )}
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
