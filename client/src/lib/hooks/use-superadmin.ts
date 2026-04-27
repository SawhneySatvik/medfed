"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { queryKeys } from "@/lib/constants/query-keys";
import * as api from "@/lib/api/superadmin";

export function useHospitals(params?: { page?: number; per_page?: number }) {
  return useQuery({
    queryKey: queryKeys.superadmin.hospitals(params || {}),
    queryFn: () => api.getHospitals(params),
  });
}

export function useSuperAdminDashboard() {
  return useQuery({
    queryKey: queryKeys.superadmin.dashboard,
    queryFn: api.getSuperAdminDashboard,
    staleTime: 60 * 1000,
  });
}

export function useCreateHospital() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: api.createHospital,
    onSuccess: () => qc.invalidateQueries({ queryKey: ["superadmin", "hospitals"] }),
  });
}
