"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import * as api from "@/lib/api/patient-tags";
import { queryKeys } from "@/lib/constants/query-keys";
import type { TagPatientInput } from "@/lib/types";

export function usePatientTags(patientId: number | null) {
  return useQuery({
    queryKey: queryKeys.patientTags.byPatient(patientId ?? 0),
    queryFn: () => api.listPatientTags(patientId as number),
    enabled: !!patientId,
  });
}

export function useTagPatient(patientId: number) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: TagPatientInput) => api.tagPatient(patientId, data),
    onSuccess: () => {
      qc.invalidateQueries({
        queryKey: queryKeys.patientTags.byPatient(patientId),
      });
    },
  });
}

export function useUntagPatient(patientId: number) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (patientTagId: number) =>
      api.untagPatient(patientId, patientTagId),
    onSuccess: () => {
      qc.invalidateQueries({
        queryKey: queryKeys.patientTags.byPatient(patientId),
      });
    },
  });
}
