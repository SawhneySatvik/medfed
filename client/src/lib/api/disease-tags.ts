import apiClient from "./client";
import type {
  DiseaseTag,
  DiseaseTagCreateInput,
  DiseaseTagUpdateInput,
  PaginatedResponse,
} from "@/lib/types";

interface DiseaseTagListParams {
  q?: string;
  category?: string;
  is_active?: boolean;
  page?: number;
  per_page?: number;
}

/* Super admin — full vocabulary CRUD */

export async function listDiseaseTags(
  params?: DiseaseTagListParams,
): Promise<PaginatedResponse<DiseaseTag>> {
  const res = await apiClient.get("/superadmin/disease-tags", { params });
  return res.data;
}

export async function getDiseaseTag(id: number): Promise<DiseaseTag> {
  const res = await apiClient.get(`/superadmin/disease-tags/${id}`);
  return res.data;
}

export async function createDiseaseTag(
  data: DiseaseTagCreateInput,
): Promise<DiseaseTag> {
  const res = await apiClient.post("/superadmin/disease-tags", data);
  return res.data;
}

export async function updateDiseaseTag(
  id: number,
  data: DiseaseTagUpdateInput,
): Promise<DiseaseTag> {
  const res = await apiClient.put(`/superadmin/disease-tags/${id}`, data);
  return res.data;
}

export async function deactivateDiseaseTag(id: number): Promise<DiseaseTag> {
  const res = await apiClient.delete(`/superadmin/disease-tags/${id}`);
  return res.data;
}

/* Public — read-only listing for the doctor/admin tag picker */

export async function listDiseaseTagsForPicker(params?: {
  q?: string;
  category?: string;
  per_page?: number;
}): Promise<PaginatedResponse<DiseaseTag>> {
  const res = await apiClient.get("/disease-tags/", { params });
  return res.data;
}
