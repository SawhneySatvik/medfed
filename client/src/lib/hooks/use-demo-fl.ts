"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import * as api from "@/lib/api/demo-fl";
import { queryKeys } from "@/lib/constants/query-keys";
import type {
  DemoRun,
  DemoRunCreateInput,
  DemoRunStatus,
} from "@/lib/types";

const ACTIVE: ReadonlySet<DemoRunStatus> = new Set<DemoRunStatus>([
  "pending",
  "running",
]);

export function isDemoRunActive(status: DemoRunStatus | undefined): boolean {
  return !!status && ACTIVE.has(status);
}

/** Static dataset partition; cached for the session. */
export function useDemoDataset() {
  return useQuery({
    queryKey: queryKeys.demoFl.dataset,
    queryFn: api.getDataset,
    staleTime: 60 * 60 * 1000,
  });
}

/** Centralised baseline; cached for the session. */
export function useDemoBaseline() {
  return useQuery({
    queryKey: queryKeys.demoFl.baseline,
    queryFn: api.getBaseline,
    staleTime: 60 * 60 * 1000,
  });
}

/** Recent run history. Polls while any run is active. */
export function useDemoRunHistory() {
  return useQuery({
    queryKey: queryKeys.demoFl.runs,
    queryFn: api.listRuns,
    refetchInterval: (query) => {
      const data = query.state.data;
      if (!data) return false;
      return data.items.some((r) => ACTIVE.has(r.status)) ? 2000 : false;
    },
  });
}

/** Single run detail with live polling while active. */
export function useDemoRun(id: number | null) {
  return useQuery({
    queryKey: queryKeys.demoFl.run(id ?? 0),
    queryFn: () => api.getRun(id as number),
    enabled: !!id,
    refetchInterval: (query) => {
      const data = query.state.data as DemoRun | undefined;
      if (!data) return false;
      return ACTIVE.has(data.status) ? 2000 : false;
    },
  });
}

/** Per-round telemetry; polls only while the run is active. */
export function useDemoRunRounds(id: number | null, isActive: boolean) {
  return useQuery({
    queryKey: queryKeys.demoFl.runRounds(id ?? 0),
    queryFn: () => api.getRunRounds(id as number),
    enabled: !!id,
    refetchInterval: isActive ? 2000 : false,
  });
}

export function useCreateDemoRun() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: DemoRunCreateInput) => api.createRun(data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: queryKeys.demoFl.runs });
    },
  });
}

export function useCancelDemoRun() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: number) => api.cancelRun(id),
    onSuccess: (run) => {
      qc.invalidateQueries({ queryKey: queryKeys.demoFl.run(run.id) });
      qc.invalidateQueries({ queryKey: queryKeys.demoFl.runs });
    },
  });
}
