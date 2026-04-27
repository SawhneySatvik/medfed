import apiClient from "./client";
import type { Appointment, PaginatedResponse } from "@/lib/types";

export async function getAppointments(params?: {
  page?: number;
  per_page?: number;
}): Promise<PaginatedResponse<Appointment>> {
  const res = await apiClient.get("/appointments/", { params });
  return res.data;
}

export async function getAppointment(id: number): Promise<Appointment> {
  const res = await apiClient.get(`/appointments/${id}`);
  return res.data;
}

export async function bookAppointment(data: {
  patient_id: number;
  doctor_id: number;
  scheduled_date: string;
  slot_start: string;
  slot_end: string;
  appointment_type?: string;
  reason?: string;
}): Promise<Appointment> {
  const res = await apiClient.post("/appointments/", data);
  return res.data;
}

export async function cancelAppointment(
  id: number,
  reason?: string
): Promise<Appointment> {
  const res = await apiClient.post(`/appointments/${id}/cancel`, { reason });
  return res.data;
}

export async function rescheduleAppointment(
  id: number,
  data: { scheduled_date: string; slot_start: string; slot_end: string }
): Promise<Appointment> {
  const res = await apiClient.post(`/appointments/${id}/reschedule`, data);
  return res.data;
}

export async function updateAppointmentStatus(
  id: number,
  status: string
): Promise<Appointment> {
  const res = await apiClient.put(`/appointments/${id}/status`, { status });
  return res.data;
}
