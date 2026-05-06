"use client";

import { useEffect, useState } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";

import * as api from "@/lib/api/clinical";

export function useSoapSummary() {
  return useMutation({
    mutationFn: (consultationId: number) => api.summariseSoap(consultationId),
  });
}

export function useIcdSuggest() {
  return useMutation({
    mutationFn: (diagnosisText: string) => api.suggestIcd10(diagnosisText),
  });
}

export function useDischargeSummary() {
  return useMutation({
    mutationFn: (consultationId: number) =>
      api.generateDischargeSummary(consultationId),
  });
}

/** Debounce helper so prescription-row edits don't fire a request per keystroke. */
function useDebounced<T>(value: T, delayMs: number): T {
  const [debounced, setDebounced] = useState(value);
  useEffect(() => {
    const id = setTimeout(() => setDebounced(value), delayMs);
    return () => clearTimeout(id);
  }, [value, delayMs]);
  return debounced;
}

/**
 * React Query wrapper for the drug-interactions endpoint.
 *
 * - Debounces the input by 400ms so rapid edits in the prescription
 *   writer don't blow up the network.
 * - Skips the call entirely until at least 2 unique non-empty drug
 *   names are present (the backend would 200 with no matches anyway,
 *   but we save a round-trip).
 */
export function useDrugInteractions(drugNames: string[]) {
  const cleaned = Array.from(
    new Set(
      drugNames
        .map((d) => d?.trim() ?? "")
        .filter((d) => d.length > 0),
    ),
  ).sort();
  const debounced = useDebounced(cleaned, 400);
  const enabled = debounced.length >= 2;

  return useQuery({
    queryKey: ["clinical", "drug-interactions", debounced],
    queryFn: () => api.checkDrugInteractions(debounced),
    enabled,
    staleTime: 30 * 1000,
    refetchOnWindowFocus: false,
  });
}
