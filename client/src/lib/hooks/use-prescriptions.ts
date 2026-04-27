"use client";

import { useQuery } from "@tanstack/react-query";
import { queryKeys } from "@/lib/constants/query-keys";
import * as api from "@/lib/api/prescriptions";

export function usePatientPrescriptions(
  patientId: number,
  params?: { page?: number; per_page?: number }
) {
  return useQuery({
    queryKey: queryKeys.prescriptions.byPatient(patientId),
    queryFn: () => api.getPatientPrescriptions(patientId, params),
    enabled: !!patientId,
  });
}
