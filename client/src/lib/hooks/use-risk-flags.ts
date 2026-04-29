"use client";

import { useQuery } from "@tanstack/react-query";

import * as api from "@/lib/api/risk-flags";
import { queryKeys } from "@/lib/constants/query-keys";

export function usePatientRiskFlags(patientId: number | null) {
  return useQuery({
    queryKey: queryKeys.riskFlags.byPatient(patientId ?? 0),
    queryFn: () => api.listPatientRiskFlags(patientId as number),
    enabled: !!patientId,
  });
}
