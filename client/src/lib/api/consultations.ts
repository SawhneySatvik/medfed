import apiClient from "./client";
import type { Consultation, PaginatedResponse } from "@/lib/types";

export async function getConsultation(id: number): Promise<Consultation> {
  const res = await apiClient.get(`/consultations/${id}`);
  return res.data;
}

export async function getPatientConsultations(
  patientId: number,
  params?: { page?: number; per_page?: number }
): Promise<PaginatedResponse<Consultation>> {
  const res = await apiClient.get(`/consultations/patient/${patientId}`, {
    params,
  });
  return res.data;
}

export async function createConsultation(data: {
  appointment_id: number;
  subjective?: string;
  objective?: string;
  assessment?: string;
  plan?: string;
  vitals?: Record<string, unknown>;
  icd10_codes?: Record<string, unknown>[];
}): Promise<Consultation> {
  const res = await apiClient.post("/consultations/", data);
  return res.data;
}

export async function updateConsultation(
  id: number,
  data: Partial<Consultation>
): Promise<Consultation> {
  const res = await apiClient.put(`/consultations/${id}`, data);
  return res.data;
}

export async function completeConsultation(id: number): Promise<Consultation> {
  const res = await apiClient.post(`/consultations/${id}/complete`);
  return res.data;
}
