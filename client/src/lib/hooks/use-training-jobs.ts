"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import * as api from "@/lib/api/training-jobs";
import { queryKeys } from "@/lib/constants/query-keys";
import type { TrainingJob, TrainingJobCreateInput } from "@/lib/types";

const ACTIVE_STATUSES = new Set(["pending", "running", "aggregating"]);

interface ListParams {
  status?: string;
  disease_tag_id?: number;
  page?: number;
  per_page?: number;
}

export function useTrainingJobs(params: ListParams = {}) {
  return useQuery({
    queryKey: queryKeys.superadmin.trainingJobs(params),
    queryFn: () => api.listTrainingJobs(params),
    // Active jobs poll for live status; settled lists stay fresh-ish.
    refetchInterval: (query) => {
      const data = query.state.data;
      if (!data) return false;
      const anyActive = data.items.some((j) => ACTIVE_STATUSES.has(j.status));
      return anyActive ? 3000 : false;
    },
  });
}

export function useTrainingJob(id: number | null) {
  return useQuery({
    queryKey: queryKeys.superadmin.trainingJob(id ?? 0),
    queryFn: () => api.getTrainingJob(id as number),
    enabled: !!id,
    refetchInterval: (query) => {
      const data = query.state.data as TrainingJob | undefined;
      if (!data) return false;
      return ACTIVE_STATUSES.has(data.status) ? 2000 : false;
    },
  });
}

export function useTrainingJobRounds(id: number | null, isActive: boolean) {
  return useQuery({
    queryKey: queryKeys.superadmin.trainingJobRounds(id ?? 0),
    queryFn: () => api.listTrainingJobRounds(id as number),
    enabled: !!id,
    refetchInterval: isActive ? 2000 : false,
  });
}

export function useCreateTrainingJob() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: TrainingJobCreateInput) => api.createTrainingJob(data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["superadmin", "training-jobs"] });
    },
  });
}

export function useCancelTrainingJob() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: number) => api.cancelTrainingJob(id),
    onSuccess: (data) => {
      qc.invalidateQueries({ queryKey: ["superadmin", "training-job", data.id] });
      qc.invalidateQueries({ queryKey: ["superadmin", "training-jobs"] });
    },
  });
}

export function useApplyTrainingJob() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: number) => api.applyTrainingJob(id),
    onSuccess: (_data, id) => {
      qc.invalidateQueries({ queryKey: ["superadmin", "training-job", id] });
      // Risk flag lists refresh wherever they're rendered.
      qc.invalidateQueries({ queryKey: ["patients"] });
    },
  });
}
