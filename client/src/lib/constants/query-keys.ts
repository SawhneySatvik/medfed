import type { PaginationParams } from "@/lib/types";

export const queryKeys = {
  auth: {
    me: ["auth", "me"] as const,
  },
  patients: {
    all: ["patients"] as const,
    list: (params: PaginationParams & { q?: string }) =>
      ["patients", "list", params] as const,
    detail: (id: number) => ["patients", "detail", id] as const,
    me: ["patients", "me"] as const,
  },
  doctors: {
    all: ["doctors"] as const,
    list: (params: PaginationParams) => ["doctors", "list", params] as const,
    detail: (id: number) => ["doctors", "detail", id] as const,
    slots: (doctorId: number, date: string) =>
      ["doctors", "slots", doctorId, date] as const,
  },
  appointments: {
    all: ["appointments"] as const,
    list: (params: PaginationParams) =>
      ["appointments", "list", params] as const,
    detail: (id: number) => ["appointments", "detail", id] as const,
  },
  consultations: {
    all: ["consultations"] as const,
    detail: (id: number) => ["consultations", "detail", id] as const,
    byPatient: (patientId: number) =>
      ["consultations", "patient", patientId] as const,
  },
  prescriptions: {
    detail: (id: number) => ["prescriptions", "detail", id] as const,
    byPatient: (patientId: number) =>
      ["prescriptions", "patient", patientId] as const,
  },
  labs: {
    all: ["labs"] as const,
    list: (params: PaginationParams & { status?: string }) =>
      ["labs", "list", params] as const,
    detail: (id: number) => ["labs", "detail", id] as const,
    byPatient: (patientId: number) => ["labs", "patient", patientId] as const,
  },
  billing: {
    all: ["billing"] as const,
    list: (params: PaginationParams & { status?: string }) =>
      ["billing", "list", params] as const,
    detail: (id: number) => ["billing", "detail", id] as const,
    byPatient: (patientId: number) =>
      ["billing", "patient", patientId] as const,
  },
  beds: {
    all: ["beds"] as const,
    list: (params: PaginationParams & { ward_name?: string; status?: string }) =>
      ["beds", "list", params] as const,
    summary: ["beds", "summary"] as const,
  },
  admin: {
    staff: (params: PaginationParams) => ["admin", "staff", params] as const,
    dashboard: ["admin", "dashboard"] as const,
  },
  superadmin: {
    hospitals: (params: PaginationParams) => ["superadmin", "hospitals", params] as const,
    hospitalDetail: (id: number) => ["superadmin", "hospital", id] as const,
    dashboard: ["superadmin", "dashboard"] as const,
    diseaseTags: (params: PaginationParams & { q?: string; category?: string; is_active?: boolean }) =>
      ["superadmin", "disease-tags", params] as const,
    diseaseTagDetail: (id: number) => ["superadmin", "disease-tag", id] as const,
    cohort: (tagId: number) => ["superadmin", "cohort", tagId] as const,
    trainingJobs: (params: PaginationParams & { status?: string; disease_tag_id?: number }) =>
      ["superadmin", "training-jobs", params] as const,
    trainingJob: (id: number) => ["superadmin", "training-job", id] as const,
    trainingJobRounds: (id: number) =>
      ["superadmin", "training-job", id, "rounds"] as const,
  },
  diseaseTags: {
    picker: (params: { q?: string; category?: string }) =>
      ["disease-tags", "picker", params] as const,
  },
  patientTags: {
    byPatient: (patientId: number) => ["patients", patientId, "tags"] as const,
  },
  riskFlags: {
    byPatient: (patientId: number) =>
      ["patients", patientId, "risk-flags"] as const,
  },
  config: {
    features: ["config", "features"] as const,
  },
  triage: {
    languages: ["triage", "languages"] as const,
    nearestFacilities: (
      lat: number | null,
      lng: number | null,
      urgency: string | null,
    ) => ["triage", "nearest-facilities", lat, lng, urgency] as const,
  },
  demoFl: {
    dataset: ["demo-fl", "dataset"] as const,
    baseline: ["demo-fl", "baseline"] as const,
    runs: ["demo-fl", "runs"] as const,
    run: (id: number) => ["demo-fl", "run", id] as const,
    runRounds: (id: number) => ["demo-fl", "run", id, "rounds"] as const,
  },
} as const;
