"use client";

import { useQuery } from "@tanstack/react-query";

import { getNearestFacilities } from "@/lib/api/triage";
import { queryKeys } from "@/lib/constants/query-keys";
import type { Urgency } from "@/lib/types";

export interface NearestFacilitiesArgs {
  latitude: number | null;
  longitude: number | null;
  urgency: Urgency | null;
  limit?: number;
}

export function useNearestFacilities({
  latitude,
  longitude,
  urgency,
  limit = 3,
}: NearestFacilitiesArgs) {
  return useQuery({
    queryKey: queryKeys.triage.nearestFacilities(latitude, longitude, urgency),
    queryFn: () =>
      getNearestFacilities({
        latitude: latitude as number,
        longitude: longitude as number,
        urgency: urgency ?? "URGENT",
        limit,
      }),
    enabled:
      typeof latitude === "number" &&
      typeof longitude === "number" &&
      urgency !== null,
    staleTime: 60 * 1000,
  });
}
