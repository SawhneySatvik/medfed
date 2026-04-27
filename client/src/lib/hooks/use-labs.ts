"use client";

import { useQuery } from "@tanstack/react-query";
import { queryKeys } from "@/lib/constants/query-keys";
import * as api from "@/lib/api/labs";

export function usePatientLabOrders(
  patientId: number,
  params?: { page?: number; per_page?: number }
) {
  return useQuery({
    queryKey: queryKeys.labs.byPatient(patientId),
    queryFn: () => api.getPatientLabOrders(patientId, params),
    enabled: !!patientId,
  });
}
