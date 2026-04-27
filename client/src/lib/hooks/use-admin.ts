"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { queryKeys } from "@/lib/constants/query-keys";
import * as api from "@/lib/api/admin";

export function useDashboardKPIs() {
  return useQuery({
    queryKey: queryKeys.admin.dashboard,
    queryFn: api.getDashboardKPIs,
    staleTime: 60 * 1000,
  });
}

export function useStaff(params?: { page?: number; per_page?: number }) {
  return useQuery({
    queryKey: queryKeys.admin.staff(params || {}),
    queryFn: () => api.getStaff(params),
  });
}

export function useCreateStaff() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: api.createStaffUser,
    onSuccess: () => qc.invalidateQueries({ queryKey: ["admin", "staff"] }),
  });
}
