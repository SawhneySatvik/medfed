"use client";

import { useQuery } from "@tanstack/react-query";
import { queryKeys } from "@/lib/constants/query-keys";
import { getFeatureFlags } from "@/lib/api/config";

export function useFeatureFlags() {
  return useQuery({
    queryKey: queryKeys.config.features,
    queryFn: getFeatureFlags,
    staleTime: 5 * 60 * 1000, // 5 minutes — flags rarely change
    retry: false,
  });
}
