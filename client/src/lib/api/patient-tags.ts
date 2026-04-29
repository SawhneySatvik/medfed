import apiClient from "./client";
import type { PatientTag, TagPatientInput } from "@/lib/types";

interface PatientTagListResponse {
  items: PatientTag[];
}

export async function listPatientTags(patientId: number): Promise<PatientTag[]> {
  const res = await apiClient.get<PatientTagListResponse>(
    `/patients/${patientId}/tags`,
  );
  return res.data.items;
}

export async function tagPatient(
  patientId: number,
  data: TagPatientInput,
): Promise<PatientTag> {
  const res = await apiClient.post(`/patients/${patientId}/tags`, data);
  return res.data;
}

export async function untagPatient(
  patientId: number,
  patientTagId: number,
): Promise<PatientTag> {
  const res = await apiClient.delete(
    `/patients/${patientId}/tags/${patientTagId}`,
  );
  return res.data;
}
