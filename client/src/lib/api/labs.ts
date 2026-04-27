import apiClient from "./client";
import type { LabOrder, PaginatedResponse } from "@/lib/types";

export async function getLabOrders(params?: {
  status?: string;
  page?: number;
  per_page?: number;
}): Promise<PaginatedResponse<LabOrder>> {
  const res = await apiClient.get("/labs/", { params });
  return res.data;
}

export async function getLabOrder(id: number): Promise<LabOrder> {
  const res = await apiClient.get(`/labs/${id}`);
  return res.data;
}

export async function getPatientLabOrders(
  patientId: number,
  params?: { page?: number; per_page?: number }
): Promise<PaginatedResponse<LabOrder>> {
  const res = await apiClient.get(`/labs/patient/${patientId}`, { params });
  return res.data;
}

export async function createLabOrder(data: {
  consultation_id: number;
  test_name: string;
}): Promise<LabOrder> {
  const res = await apiClient.post("/labs/", data);
  return res.data;
}

export async function updateLabStatus(
  id: number,
  status: string
): Promise<LabOrder> {
  const res = await apiClient.put(`/labs/${id}/status`, { status });
  return res.data;
}

export async function uploadLabResults(
  id: number,
  data: { result: Record<string, unknown>; critical_flag?: boolean }
): Promise<LabOrder> {
  const res = await apiClient.put(`/labs/${id}/results`, data);
  return res.data;
}
