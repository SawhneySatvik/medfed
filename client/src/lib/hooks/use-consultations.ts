"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { queryKeys } from "@/lib/constants/query-keys";
import * as api from "@/lib/api/consultations";

export function useConsultation(id: number) {
  return useQuery({
    queryKey: queryKeys.consultations.detail(id),
    queryFn: () => api.getConsultation(id),
    enabled: !!id,
  });
}

export function usePatientConsultations(
  patientId: number,
  params?: { page?: number; per_page?: number }
) {
  return useQuery({
    queryKey: queryKeys.consultations.byPatient(patientId),
    queryFn: () => api.getPatientConsultations(patientId, params),
    enabled: !!patientId,
  });
}

export function useCreateConsultation() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: api.createConsultation,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: queryKeys.consultations.all });
      qc.invalidateQueries({ queryKey: queryKeys.appointments.all });
    },
  });
}

export function useUpdateConsultation() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, data }: { id: number; data: Partial<Parameters<typeof api.updateConsultation>[1]> }) =>
      api.updateConsultation(id, data),
    onSuccess: (_, variables) => {
      qc.invalidateQueries({ queryKey: queryKeys.consultations.detail(variables.id) });
    },
  });
}

export function useCompleteConsultation() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: api.completeConsultation,
    onSuccess: () => {
      toast.success("Consultation completed successfully");
      qc.invalidateQueries({ queryKey: queryKeys.consultations.all });
      qc.invalidateQueries({ queryKey: queryKeys.appointments.all });
    },
    onError: () => {
      toast.error("Failed to complete consultation");
    },
  });
}
