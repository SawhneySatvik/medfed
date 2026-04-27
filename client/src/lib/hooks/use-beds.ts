"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { queryKeys } from "@/lib/constants/query-keys";
import * as api from "@/lib/api/beds";

export function useBeds(params?: { ward_name?: string; status?: string; page?: number; per_page?: number }) {
  return useQuery({
    queryKey: queryKeys.beds.list(params || {}),
    queryFn: () => api.getBeds(params),
  });
}

export function useBedSummary() {
  return useQuery({
    queryKey: queryKeys.beds.summary,
    queryFn: api.getBedSummary,
  });
}

export function useCreateBed() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: api.createBed,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: queryKeys.beds.all });
      qc.invalidateQueries({ queryKey: queryKeys.beds.summary });
    },
  });
}

export function useAdmitPatient() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ bedId, data }: { bedId: number; data: { patient_id: number; doctor_id: number; diagnosis?: string } }) =>
      api.admitPatient(bedId, data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: queryKeys.beds.all });
      qc.invalidateQueries({ queryKey: queryKeys.beds.summary });
    },
  });
}

export function useDischargePatient() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: api.dischargePatient,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: queryKeys.beds.all });
      qc.invalidateQueries({ queryKey: queryKeys.beds.summary });
    },
  });
}

export function useTransferPatient() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ bedId, targetBedId }: { bedId: number; targetBedId: number }) =>
      api.transferPatient(bedId, targetBedId),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: queryKeys.beds.all });
      qc.invalidateQueries({ queryKey: queryKeys.beds.summary });
    },
  });
}
