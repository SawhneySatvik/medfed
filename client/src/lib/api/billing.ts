import apiClient from "./client";
import type { Invoice, PaginatedResponse } from "@/lib/types";

export async function getInvoices(params?: {
  status?: string;
  page?: number;
  per_page?: number;
}): Promise<PaginatedResponse<Invoice>> {
  const res = await apiClient.get("/billing/invoices", { params });
  return res.data;
}

export async function getInvoice(id: number): Promise<Invoice> {
  const res = await apiClient.get(`/billing/invoices/${id}`);
  return res.data;
}

export async function getPatientInvoices(
  patientId: number,
  params?: { page?: number; per_page?: number }
): Promise<PaginatedResponse<Invoice>> {
  const res = await apiClient.get(`/billing/patient/${patientId}`, { params });
  return res.data;
}

export async function createInvoice(data: {
  patient_id: number;
  appointment_id?: number;
  line_items: Record<string, unknown>[];
  subtotal: number;
  discount?: number;
  total: number;
  notes?: string;
}): Promise<Invoice> {
  const res = await apiClient.post("/billing/invoices", data);
  return res.data;
}

export async function recordPayment(
  id: number,
  data: { amount: number; payment_method: string }
): Promise<Invoice> {
  const res = await apiClient.post(`/billing/invoices/${id}/pay`, data);
  return res.data;
}
