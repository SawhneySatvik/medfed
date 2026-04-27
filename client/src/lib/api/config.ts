import apiClient from "./client";
import type { FeatureFlags } from "@/lib/types";

export async function getFeatureFlags(): Promise<FeatureFlags> {
  const res = await apiClient.get("/config/features");
  return res.data;
}
