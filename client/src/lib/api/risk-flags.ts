import apiClient from "./client";
import type { RiskFlag } from "@/lib/types";

interface RiskFlagListResponse {
  items: RiskFlag[];
}

export async function listPatientRiskFlags(
  patientId: number,
): Promise<RiskFlag[]> {
  const res = await apiClient.get<RiskFlagListResponse>(
    `/patients/${patientId}/risk-flags`,
  );
  return res.data.items;
}
