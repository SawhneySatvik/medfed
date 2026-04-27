"use client";

import { useQuery } from "@tanstack/react-query";
import { queryKeys } from "@/lib/constants/query-keys";
import * as api from "@/lib/api/doctors";

export function useDoctors(params?: { page?: number; per_page?: number }) {
  return useQuery({
    queryKey: queryKeys.doctors.list(params || {}),
    queryFn: () => api.getDoctors(params),
  });
}

export function useDoctorSlots(doctorId: number, date: string) {
  return useQuery({
    queryKey: queryKeys.doctors.slots(doctorId, date),
    queryFn: () => api.getDoctorSlots(doctorId, date),
    enabled: !!doctorId && !!date,
  });
}
