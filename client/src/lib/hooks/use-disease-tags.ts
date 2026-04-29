"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import * as api from "@/lib/api/disease-tags";
import { queryKeys } from "@/lib/constants/query-keys";
import type {
  DiseaseTagCreateInput,
  DiseaseTagUpdateInput,
} from "@/lib/types";

interface DiseaseTagListParams {
  q?: string;
  category?: string;
  is_active?: boolean;
  page?: number;
  per_page?: number;
}

export function useDiseaseTags(params: DiseaseTagListParams = {}) {
  return useQuery({
    queryKey: queryKeys.superadmin.diseaseTags(params),
    queryFn: () => api.listDiseaseTags(params),
  });
}

export function useDiseaseTagsForPicker(params: {
  q?: string;
  category?: string;
} = {}) {
  return useQuery({
    queryKey: queryKeys.diseaseTags.picker(params),
    queryFn: () => api.listDiseaseTagsForPicker({ ...params, per_page: 50 }),
    staleTime: 60 * 1000,
  });
}

export function useDiseaseTag(id: number | null) {
  return useQuery({
    queryKey: queryKeys.superadmin.diseaseTagDetail(id ?? 0),
    queryFn: () => api.getDiseaseTag(id as number),
    enabled: !!id,
  });
}

export function useCreateDiseaseTag() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: DiseaseTagCreateInput) => api.createDiseaseTag(data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["superadmin", "disease-tags"] });
      qc.invalidateQueries({ queryKey: ["disease-tags", "picker"] });
    },
  });
}

export function useUpdateDiseaseTag() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, data }: { id: number; data: DiseaseTagUpdateInput }) =>
      api.updateDiseaseTag(id, data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["superadmin", "disease-tags"] });
      qc.invalidateQueries({ queryKey: ["disease-tags", "picker"] });
    },
  });
}

export function useDeactivateDiseaseTag() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: number) => api.deactivateDiseaseTag(id),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["superadmin", "disease-tags"] });
      qc.invalidateQueries({ queryKey: ["disease-tags", "picker"] });
    },
  });
}
