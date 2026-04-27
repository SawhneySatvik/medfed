import apiClient from "./client";
import type { Hospital, PaginatedResponse, SuperAdminDashboard } from "@/lib/types";

export async function getHospitals(params?: { page?: number; per_page?: number }): Promise<PaginatedResponse<Hospital>> {
  const res = await apiClient.get("/superadmin/hospitals", { params });
  return res.data;
}

export async function createHospital(data: Partial<Hospital>): Promise<Hospital> {
  const res = await apiClient.post("/superadmin/hospitals", data);
  return res.data;
}

export async function getHospital(id: number): Promise<Hospital> {
  const res = await apiClient.get(`/superadmin/hospitals/${id}`);
  return res.data;
}

export async function getSuperAdminDashboard(): Promise<SuperAdminDashboard> {
  const res = await apiClient.get("/superadmin/dashboard");
  return res.data;
}
