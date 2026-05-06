import apiClient from "./client";
import type {
  DischargeSummary,
  DrugInteractionsResponse,
  IcdSuggestResponse,
  SoapSummary,
} from "@/lib/types";

export async function summariseSoap(
  consultationId: number,
): Promise<SoapSummary> {
  const res = await apiClient.post("/clinical/soap-summary", {
    consultation_id: consultationId,
  });
  return res.data;
}

export async function suggestIcd10(
  diagnosisText: string,
): Promise<IcdSuggestResponse> {
  const res = await apiClient.post("/clinical/icd10-suggest", {
    diagnosis_text: diagnosisText,
  });
  return res.data;
}

export async function generateDischargeSummary(
  consultationId: number,
): Promise<DischargeSummary> {
  const res = await apiClient.post("/clinical/discharge-summary", {
    consultation_id: consultationId,
  });
  return res.data;
}

export async function checkDrugInteractions(
  drugNames: string[],
): Promise<DrugInteractionsResponse> {
  const res = await apiClient.post("/clinical/drug-interactions", {
    drug_names: drugNames,
  });
  return res.data;
}
