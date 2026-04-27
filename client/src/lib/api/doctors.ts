import apiClient from "./client";
import type { Doctor, DoctorSchedule, PaginatedResponse, Slot } from "@/lib/types";

export async function getDoctors(params?: {
  page?: number;
  per_page?: number;
}): Promise<PaginatedResponse<Doctor>> {
  const res = await apiClient.get("/doctors/", { params });
  return res.data;
}

export async function getDoctor(id: number): Promise<Doctor> {
  const res = await apiClient.get(`/doctors/${id}`);
  return res.data;
}

export async function getDoctorSlots(
  doctorId: number,
  date: string
): Promise<Slot[]> {
  const res = await apiClient.get(`/doctors/${doctorId}/slots`, {
    params: { date },
  });
  return res.data;
}

export async function createDoctor(data: {
  user_id: number;
  specialization?: string;
  department?: string;
  consultation_fee?: number;
}): Promise<Doctor> {
  const res = await apiClient.post("/doctors/", data);
  return res.data;
}

export async function updateDoctorSchedule(
  doctorId: number,
  schedules: DoctorSchedule[]
): Promise<Doctor> {
  const res = await apiClient.put(`/doctors/${doctorId}/schedule`, {
    schedules,
  });
  return res.data;
}

export async function getMyDoctorProfile(): Promise<Doctor> {
  const res = await apiClient.get("/doctors/me");
  return res.data;
}

export async function updateDoctor(id: number, data: Partial<Doctor>): Promise<Doctor> {
  const res = await apiClient.put(`/doctors/${id}`, data);
  return res.data;
}
