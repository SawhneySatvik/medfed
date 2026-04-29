import apiClient from "./client";
import type {
  FLClientRound,
  PaginatedResponse,
  TrainingJob,
  TrainingJobApplyResult,
  TrainingJobCreateInput,
} from "@/lib/types";

interface ListParams {
  status?: string;
  disease_tag_id?: number;
  page?: number;
  per_page?: number;
}

export async function listTrainingJobs(
  params?: ListParams,
): Promise<PaginatedResponse<TrainingJob>> {
  const res = await apiClient.get("/superadmin/training-jobs", { params });
  return res.data;
}

export async function getTrainingJob(id: number): Promise<TrainingJob> {
  const res = await apiClient.get(`/superadmin/training-jobs/${id}`);
  return res.data;
}

export async function createTrainingJob(
  data: TrainingJobCreateInput,
): Promise<TrainingJob> {
  const res = await apiClient.post("/superadmin/training-jobs", data);
  return res.data;
}

export async function cancelTrainingJob(id: number): Promise<TrainingJob> {
  const res = await apiClient.post(`/superadmin/training-jobs/${id}/cancel`);
  return res.data;
}

interface RoundsResponse {
  items: FLClientRound[];
}

export async function listTrainingJobRounds(
  id: number,
): Promise<FLClientRound[]> {
  const res = await apiClient.get<RoundsResponse>(
    `/superadmin/training-jobs/${id}/rounds`,
  );
  return res.data.items;
}

export async function applyTrainingJob(
  id: number,
): Promise<TrainingJobApplyResult> {
  const res = await apiClient.post(`/superadmin/training-jobs/${id}/apply`);
  return res.data;
}
