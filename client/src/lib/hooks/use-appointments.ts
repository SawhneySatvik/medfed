"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { queryKeys } from "@/lib/constants/query-keys";
import * as api from "@/lib/api/appointments";

export function useAppointments(params?: { page?: number; per_page?: number }) {
  return useQuery({
    queryKey: queryKeys.appointments.list(params || {}),
    queryFn: () => api.getAppointments(params),
  });
}

export function useBookAppointment() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: api.bookAppointment,
    onSuccess: () => qc.invalidateQueries({ queryKey: queryKeys.appointments.all }),
  });
}

export function useCancelAppointment() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, reason }: { id: number; reason?: string }) =>
      api.cancelAppointment(id, reason),
    onSuccess: () => {
      toast.success("Appointment cancelled");
      qc.invalidateQueries({ queryKey: queryKeys.appointments.all });
    },
    onError: () => {
      toast.error("Failed to cancel appointment");
    },
  });
}
