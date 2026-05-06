import apiClient from "./client";
import type {
  DemoBaseline,
  DemoDataset,
  DemoRun,
  DemoRunCreateInput,
  DemoRunRound,
} from "@/lib/types";

const BASE = "/superadmin/demo/diabetes";

export async function getDataset(): Promise<DemoDataset> {
  const res = await apiClient.get(`${BASE}/dataset`);
  return res.data;
}

export async function getBaseline(): Promise<DemoBaseline> {
  const res = await apiClient.get(`${BASE}/baseline`);
  return res.data;
}

export async function listRuns(): Promise<{ items: DemoRun[]; total: number }> {
  const res = await apiClient.get(`${BASE}/runs`);
  return res.data;
}

export async function createRun(data: DemoRunCreateInput): Promise<DemoRun> {
  const res = await apiClient.post(`${BASE}/runs`, data);
  return res.data;
}

export async function getRun(id: number): Promise<DemoRun> {
  const res = await apiClient.get(`${BASE}/runs/${id}`);
  return res.data;
}

interface RoundsResponse {
  items: DemoRunRound[];
}

export async function getRunRounds(id: number): Promise<DemoRunRound[]> {
  const res = await apiClient.get<RoundsResponse>(`${BASE}/runs/${id}/rounds`);
  return res.data.items;
}

export async function cancelRun(id: number): Promise<DemoRun> {
  const res = await apiClient.post(`${BASE}/runs/${id}/cancel`);
  return res.data;
}
