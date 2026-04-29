"use client";

import { useQuery } from "@tanstack/react-query";

import * as api from "@/lib/api/cohorts";
import { queryKeys } from "@/lib/constants/query-keys";

export function useCohortBreakdown(diseaseTagId: number | null) {
  return useQuery({
    queryKey: queryKeys.superadmin.cohort(diseaseTagId ?? 0),
    queryFn: () => api.getCohortBreakdown(diseaseTagId as number),
    enabled: !!diseaseTagId,
    staleTime: 30 * 1000,
  });
}
