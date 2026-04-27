import apiClient from "./client";
import type { Bed, BedSummaryItem, PaginatedResponse } from "@/lib/types";

export async function getBeds(params?: {
  ward_name?: string;
  status?: string;
  page?: number;
  per_page?: number;
}): Promise<PaginatedResponse<Bed>> {
  const res = await apiClient.get("/beds/", { params });
  return res.data;
}

export async function getBedSummary(): Promise<{ wards: BedSummaryItem[] }> {
  const res = await apiClient.get("/beds/summary");
  return res.data;
}

export async function createBed(data: {
  ward_name: string;
  bed_number: string;
  bed_type?: string;
}): Promise<Bed> {
  const res = await apiClient.post("/beds/", data);
  return res.data;
}

export async function admitPatient(
  bedId: number,
  data: { patient_id: number; doctor_id: number; diagnosis?: string }
): Promise<Bed> {
  const res = await apiClient.post(`/beds/${bedId}/admit`, data);
  return res.data;
}

export async function dischargePatient(bedId: number): Promise<Bed> {
  const res = await apiClient.post(`/beds/${bedId}/discharge`);
  return res.data;
}

export async function transferPatient(
  bedId: number,
  targetBedId: number
): Promise<Bed> {
  const res = await apiClient.post(`/beds/${bedId}/transfer`, {
    target_bed_id: targetBedId,
  });
  return res.data;
}
