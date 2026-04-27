"use client";

import { useMemo } from "react";
import { CalendarDays, Clock } from "lucide-react";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { PageHeader } from "@/components/shared/page-header";
import { EmptyState } from "@/components/shared/empty-state";
import { useAuthStore } from "@/lib/stores/auth-store";
import { useDoctors } from "@/lib/hooks/use-doctors";
import { formatTime } from "@/lib/utils/format";
import type { Doctor, DoctorSchedule } from "@/lib/types";

const DAY_NAMES = [
  "Sunday",
  "Monday",
  "Tuesday",
  "Wednesday",
  "Thursday",
  "Friday",
  "Saturday",
];

const DAY_SHORT = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];

export default function DoctorSchedulePage() {
  const { user } = useAuthStore();
  const { data, isLoading } = useDoctors({ per_page: 100 });

  // Find current doctor profile from the doctors list
  const doctor: Doctor | undefined = useMemo(() => {
    if (!data?.items || !user) return undefined;
    return data.items.find((d) => d.user_id === user.id);
  }, [data, user]);

  const schedules = doctor?.schedules || [];

  // Build a 7-day grid (0=Sunday through 6=Saturday)
  const weekGrid = useMemo(() => {
    const grid: (DoctorSchedule | null)[] = Array(7).fill(null);
    schedules.forEach((s) => {
      grid[s.day_of_week] = s;
    });
    return grid;
  }, [schedules]);

  const today = new Date().getDay();

  return (
    <div className="space-y-6">
      <PageHeader
        title="My Schedule"
        description="Your weekly availability and consultation slots"
      />

      {/* Doctor Info */}
      {isLoading ? (
        <div className="space-y-3">
          <Skeleton className="h-24 w-full" />
          <Skeleton className="h-64 w-full" />
        </div>
      ) : doctor ? (
        <>
          <Card>
            <CardContent className="p-4">
              <div className="grid gap-4 sm:grid-cols-4">
                <InfoItem label="Name" value={doctor.user_name} />
                <InfoItem
                  label="Specialization"
                  value={doctor.specialization || "---"}
                />
                <InfoItem
                  label="Department"
                  value={doctor.department || "---"}
                />
                <InfoItem
                  label="Consultation Fee"
                  value={
                    doctor.consultation_fee
                      ? `INR ${doctor.consultation_fee}`
                      : "---"
                  }
                />
              </div>
            </CardContent>
          </Card>

          {/* Weekly Schedule Grid */}
          <Card>
            <CardHeader>
              <div className="flex items-center gap-2">
                <CalendarDays className="h-4 w-4 text-primary" />
                <CardTitle className="font-heading text-lg">
                  Weekly Schedule
                </CardTitle>
              </div>
            </CardHeader>
            <CardContent>
              {schedules.length > 0 ? (
                <div className="grid gap-3 sm:grid-cols-7">
                  {weekGrid.map((slot, dayIndex) => {
                    const isToday = dayIndex === today;
                    return (
                      <div
                        key={dayIndex}
                        className={`rounded-lg border p-3 text-center transition-shadow ${
                          isToday
                            ? "border-primary bg-primary/5 shadow-sm"
                            : slot
                              ? "bg-card"
                              : "bg-muted/30"
                        }`}
                      >
                        <p
                          className={`text-xs font-semibold uppercase tracking-wider ${
                            isToday ? "text-primary" : "text-muted-foreground"
                          }`}
                        >
                          {DAY_SHORT[dayIndex]}
                        </p>
                        <p
                          className={`text-sm font-medium ${
                            isToday ? "text-primary" : ""
                          }`}
                        >
                          {DAY_NAMES[dayIndex]}
                        </p>
                        {slot ? (
                          <div className="mt-2 space-y-1">
                            <div className="flex items-center justify-center gap-1 text-xs">
                              <Clock className="h-3 w-3 text-muted-foreground" />
                              <span>
                                {formatTime(slot.start_time)} -{" "}
                                {formatTime(slot.end_time)}
                              </span>
                            </div>
                            <p className="text-xs text-muted-foreground">
                              {slot.slot_duration_minutes} min slots
                            </p>
                          </div>
                        ) : (
                          <p className="mt-2 text-xs text-muted-foreground">
                            Off
                          </p>
                        )}
                      </div>
                    );
                  })}
                </div>
              ) : (
                <EmptyState
                  icon={CalendarDays}
                  title="No schedule configured"
                  description="Your weekly availability has not been set up yet. Contact administration to configure your schedule."
                />
              )}
            </CardContent>
          </Card>
        </>
      ) : (
        <Card>
          <CardContent className="py-12 text-center">
            <p className="text-muted-foreground">
              Could not find your doctor profile. Make sure your account is properly linked.
            </p>
          </CardContent>
        </Card>
      )}
    </div>
  );
}

function InfoItem({ label, value }: { label: string; value: string }) {
  return (
    <div className="space-y-0.5">
      <p className="text-xs font-medium text-muted-foreground">{label}</p>
      <p className="text-sm font-medium">{value}</p>
    </div>
  );
}
