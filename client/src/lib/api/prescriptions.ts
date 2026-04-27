import apiClient from "./client";
import type { PaginatedResponse, Prescription, PrescriptionItem } from "@/lib/types";

export async function getPrescription(id: number): Promise<Prescription> {
  const res = await apiClient.get(`/prescriptions/${id}`);
  return res.data;
}

export async function getPatientPrescriptions(
  patientId: number,
  params?: { page?: number; per_page?: number }
): Promise<PaginatedResponse<Prescription>> {
  const res = await apiClient.get(`/prescriptions/patient/${patientId}`, { params });
  return res.data;
}

export async function createPrescription(data: {
  consultation_id: number;
  items: Partial<PrescriptionItem>[];
  notes?: string;
}): Promise<Prescription> {
  const res = await apiClient.post("/prescriptions/", data);
  return res.data;
}

export async function dispensePrescription(id: number): Promise<Prescription> {
  const res = await apiClient.put(`/prescriptions/${id}/dispense`);
  return res.data;
}
