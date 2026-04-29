import apiClient from "./client";
import type { CohortBreakdown } from "@/lib/types";

export async function getCohortBreakdown(
  diseaseTagId: number,
): Promise<CohortBreakdown> {
  const res = await apiClient.get(
    `/superadmin/disease-tags/${diseaseTagId}/cohort`,
  );
  return res.data;
}
