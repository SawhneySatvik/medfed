"use client";

import { useQuery } from "@tanstack/react-query";
import { queryKeys } from "@/lib/constants/query-keys";
import * as api from "@/lib/api/patients";

export function useMyPatientProfile() {
  return useQuery({
    queryKey: queryKeys.patients.me,
    queryFn: api.getMyPatientProfile,
  });
}

export function usePatients(params?: { q?: string; page?: number; per_page?: number }) {
  return useQuery({
    queryKey: queryKeys.patients.list(params || {}),
    queryFn: () => api.getPatients(params),
  });
}

export function usePatient(id: number) {
  return useQuery({
    queryKey: queryKeys.patients.detail(id),
    queryFn: () => api.getPatient(id),
    enabled: !!id,
  });
}
