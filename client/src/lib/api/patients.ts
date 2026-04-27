import apiClient from "./client";
import type { PaginatedResponse, Patient } from "@/lib/types";

export async function getPatients(params?: {
  q?: string;
  page?: number;
  per_page?: number;
}): Promise<PaginatedResponse<Patient>> {
  const res = await apiClient.get("/patients/", { params });
  return res.data;
}

export async function getPatient(id: number): Promise<Patient> {
  const res = await apiClient.get(`/patients/${id}`);
  return res.data;
}

export async function getMyPatientProfile(): Promise<Patient> {
  const res = await apiClient.get("/patients/me");
  return res.data;
}

export async function createPatient(
  data: Partial<Patient>
): Promise<Patient> {
  const res = await apiClient.post("/patients/", data);
  return res.data;
}

export async function updatePatient(
  id: number,
  data: Partial<Patient>
): Promise<Patient> {
  const res = await apiClient.put(`/patients/${id}`, data);
  return res.data;
}
