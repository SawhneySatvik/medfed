"use client";

import { useState } from "react";
import { CalendarDays, Loader2 } from "lucide-react";
import { useMutation, useQueryClient } from "@tanstack/react-query";

import { Card, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { PageHeader } from "@/components/shared/page-header";
import { StatusBadge } from "@/components/shared/status-badge";
import { EmptyState } from "@/components/shared/empty-state";
import { useAppointments } from "@/lib/hooks/use-appointments";
import { updateAppointmentStatus } from "@/lib/api/appointments";
import { queryKeys } from "@/lib/constants/query-keys";
import { formatDate, formatTime } from "@/lib/utils/format";
import type { AppointmentStatus } from "@/lib/types";

const VALID_TRANSITIONS: Record<AppointmentStatus, AppointmentStatus[]> = {
  scheduled: ["checked_in", "no_show", "cancelled"],
  checked_in: ["in_progress", "no_show"],
  in_progress: ["completed"],
  completed: [],
  cancelled: [],
  no_show: [],
};

const ACTION_LABELS: Partial<Record<AppointmentStatus, string>> = {
  checked_in: "Check In",
  in_progress: "Start",
  completed: "Complete",
  no_show: "No Show",
};

const ACTION_VARIANTS: Partial<
  Record<AppointmentStatus, "default" | "outline" | "secondary" | "destructive">
> = {
  checked_in: "outline",
  in_progress: "default",
  completed: "secondary",
  no_show: "destructive",
};

export default function DoctorAppointmentsPage() {
  const [page, setPage] = useState(1);
  const { data, isLoading } = useAppointments({ page, per_page: 20 });
  const queryClient = useQueryClient();

  const statusMutation = useMutation({
    mutationFn: ({ id, status }: { id: number; status: string }) =>
      updateAppointmentStatus(id, status),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.appointments.all });
    },
  });

  return (
    <div className="space-y-6">
      <PageHeader
        title="Appointments"
        description="View and manage your patient appointments"
      />

      {isLoading ? (
        <div className="space-y-3">
          {[1, 2, 3, 4, 5].map((i) => (
            <Skeleton key={i} className="h-16 w-full" />
          ))}
        </div>
      ) : data?.items && data.items.length > 0 ? (
        <>
          <Card>
            <CardContent className="p-0">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Date</TableHead>
                    <TableHead>Time</TableHead>
                    <TableHead>Patient</TableHead>
                    <TableHead>Type</TableHead>
                    <TableHead>Status</TableHead>
                    <TableHead className="text-right">Actions</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {data.items.map((appt) => {
                    const transitions = VALID_TRANSITIONS[appt.status] || [];
                    return (
                      <TableRow key={appt.id}>
                        <TableCell className="font-medium">
                          {formatDate(appt.scheduled_date)}
                        </TableCell>
                        <TableCell>
                          {formatTime(appt.slot_start)} -{" "}
                          {formatTime(appt.slot_end)}
                        </TableCell>
                        <TableCell>Patient #{appt.patient_id}</TableCell>
                        <TableCell className="capitalize">
                          {appt.appointment_type}
                        </TableCell>
                        <TableCell>
                          <StatusBadge status={appt.status} />
                        </TableCell>
                        <TableCell className="text-right">
                          <div className="flex items-center justify-end gap-1.5">
                            {transitions
                              .filter((s) => s !== "cancelled")
                              .map((nextStatus) => (
                                <Button
                                  key={nextStatus}
                                  size="sm"
                                  variant={
                                    ACTION_VARIANTS[nextStatus] || "outline"
                                  }
                                  disabled={statusMutation.isPending}
                                  onClick={() =>
                                    statusMutation.mutate({
                                      id: appt.id,
                                      status: nextStatus,
                                    })
                                  }
                                >
                                  {statusMutation.isPending &&
                                  statusMutation.variables?.id === appt.id &&
                                  statusMutation.variables?.status ===
                                    nextStatus ? (
                                    <Loader2 className="mr-1 h-3.5 w-3.5 animate-spin" />
                                  ) : null}
                                  {ACTION_LABELS[nextStatus] || nextStatus}
                                </Button>
                              ))}
                          </div>
                        </TableCell>
                      </TableRow>
                    );
                  })}
                </TableBody>
              </Table>
            </CardContent>
          </Card>

          {/* Pagination */}
          {data.pages > 1 && (
            <div className="flex items-center justify-center gap-2">
              <Button
                variant="outline"
                size="sm"
                disabled={page <= 1}
                onClick={() => setPage((p) => p - 1)}
              >
                Previous
              </Button>
              <span className="text-sm text-muted-foreground">
                Page {page} of {data.pages}
              </span>
              <Button
                variant="outline"
                size="sm"
                disabled={page >= data.pages}
                onClick={() => setPage((p) => p + 1)}
              >
                Next
              </Button>
            </div>
          )}
        </>
      ) : (
        <EmptyState
          icon={CalendarDays}
          title="No appointments"
          description="You don't have any appointments yet."
        />
      )}
    </div>
  );
}
