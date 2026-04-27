"use client";

import { useQuery } from "@tanstack/react-query";
import { queryKeys } from "@/lib/constants/query-keys";
import * as api from "@/lib/api/billing";

export function usePatientInvoices(
  patientId: number,
  params?: { page?: number; per_page?: number }
) {
  return useQuery({
    queryKey: queryKeys.billing.byPatient(patientId),
    queryFn: () => api.getPatientInvoices(patientId, params),
    enabled: !!patientId,
  });
}
