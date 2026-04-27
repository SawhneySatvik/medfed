import apiClient from "./client";
import type { AdminDashboardKPI, PaginatedResponse, User } from "@/lib/types";

export async function getStaff(params?: {
  page?: number;
  per_page?: number;
}): Promise<PaginatedResponse<User>> {
  const res = await apiClient.get("/admin/staff", { params });
  return res.data;
}

export async function createStaffUser(data: {
  email: string;
  password: string;
  first_name: string;
  last_name: string;
  role: string;
}): Promise<User> {
  const res = await apiClient.post("/admin/staff", data);
  return res.data;
}

export async function updateStaff(
  userId: number,
  data: Partial<User>
): Promise<User> {
  const res = await apiClient.put(`/admin/staff/${userId}`, data);
  return res.data;
}

export async function getDashboardKPIs(): Promise<AdminDashboardKPI> {
  const res = await apiClient.get("/admin/dashboard");
  return res.data;
}
