/* ── Auth ─────────────────────────────────────────── */
export interface User {
  id: number;
  email: string;
  first_name: string;
  last_name: string;
  role: "patient" | "doctor" | "admin" | "super_admin";
  hospital_id: number;
  is_active: boolean;
  created_at: string;
  avatar_url: string | null;
}

export interface LoginRequest {
  email: string;
  password: string;
}

export interface RegisterRequest {
  email: string;
  password: string;
  first_name: string;
  last_name: string;
  role: "patient" | "doctor" | "admin" | "super_admin";
}

export interface TokenResponse {
  access_token: string;
  refresh_token?: string;
  token_type: string;
}

export interface AuthResponse {
  user: User;
  access_token: string;
  refresh_token: string;
  token_type: string;
}

/* ── Pagination ──────────────────────────────────── */
export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  per_page: number;
  pages: number;
}

export interface PaginationParams {
  page?: number;
  per_page?: number;
}

/* ── Patient ─────────────────────────────────────── */
export interface Patient {
  id: number;
  uhid: string;
  user_id: number | null;
  first_name: string;
  last_name: string;
  date_of_birth: string | null;
  gender: "male" | "female" | "other" | null;
  blood_group: string | null;
  phone: string | null;
  email: string | null;
  address: string | null;
  emergency_contact_name: string | null;
  emergency_contact_phone: string | null;
  allergies: string[];
  medical_history: Record<string, unknown>;
  hospital_id: number;
  is_active: boolean;
  created_at: string;
}

/* ── Doctor ──────────────────────────────────────── */
export interface DoctorSchedule {
  id?: number;
  day_of_week: number;
  start_time: string;
  end_time: string;
  slot_duration_minutes: number;
}

export interface Doctor {
  id: number;
  user_id: number;
  specialization: string | null;
  department: string | null;
  qualification: string | null;
  license_number: string | null;
  consultation_fee: number;
  is_available: boolean;
  accepting_new_patients: boolean;
  hospital_id: number;
  created_at: string;
  user_email: string;
  user_name: string;
  user_avatar: string | null;
  schedules?: DoctorSchedule[];
}

export interface Slot {
  start: string;
  end: string;
}

/* ── Appointment ─────────────────────────────────── */
export type AppointmentStatus =
  | "scheduled"
  | "checked_in"
  | "in_progress"
  | "completed"
  | "cancelled"
  | "no_show";

export type AppointmentType = "opd" | "follow_up" | "emergency";

export interface Appointment {
  id: number;
  patient_id: number;
  doctor_id: number;
  hospital_id: number;
  scheduled_date: string;
  slot_start: string;
  slot_end: string;
  status: AppointmentStatus;
  appointment_type: AppointmentType;
  reason: string | null;
  notes: string | null;
  cancelled_at: string | null;
  cancellation_reason: string | null;
  created_at: string;
}

/* ── Consultation ────────────────────────────────── */
export interface Consultation {
  id: number;
  appointment_id: number;
  patient_id: number;
  doctor_id: number;
  hospital_id: number;
  subjective: string | null;
  objective: string | null;
  assessment: string | null;
  plan: string | null;
  diagnosis: string | null;
  icd10_codes: Record<string, unknown>[];
  vitals: Record<string, unknown>;
  follow_up_date: string | null;
  notes: string | null;
  status: "in_progress" | "completed";
  created_at: string;
}

/* ── Prescription ────────────────────────────────── */
export interface PrescriptionItem {
  id?: number;
  drug_name: string;
  dosage: string | null;
  frequency: string | null;
  duration: string | null;
  route: string | null;
  instructions: string | null;
}

export interface Prescription {
  id: number;
  consultation_id: number;
  patient_id: number;
  doctor_id: number;
  hospital_id: number;
  status: "active" | "dispensed" | "cancelled";
  notes: string | null;
  items: PrescriptionItem[];
  created_at: string;
}

/* ── Lab Order ───────────────────────────────────── */
export type LabOrderStatus =
  | "ordered"
  | "sample_collected"
  | "processing"
  | "completed"
  | "cancelled";

export interface LabOrder {
  id: number;
  consultation_id: number;
  patient_id: number;
  doctor_id: number;
  hospital_id: number;
  test_name: string;
  status: LabOrderStatus;
  result: Record<string, unknown> | null;
  critical_flag: boolean;
  ordered_at: string;
  completed_at: string | null;
  created_at: string;
}

/* ── Invoice ─────────────────────────────────────── */
export interface Invoice {
  id: number;
  invoice_number: string;
  patient_id: number;
  appointment_id: number | null;
  hospital_id: number;
  line_items: Record<string, unknown>[];
  subtotal: number;
  discount: number;
  total: number;
  paid_amount: number;
  status: "pending" | "partial" | "paid" | "cancelled";
  payment_method: string | null;
  paid_at: string | null;
  notes: string | null;
  created_at: string;
}

/* ── Bed ─────────────────────────────────────────── */
export interface Bed {
  id: number;
  ward_name: string;
  bed_number: string;
  bed_type: "general" | "semi_private" | "private" | "icu";
  status: "available" | "occupied" | "maintenance" | "reserved";
  current_patient_id: number | null;
  hospital_id: number;
  created_at: string;
}

export interface BedSummaryItem {
  ward_name: string;
  total: number;
  available: number;
  occupied: number;
}

/* ── Admin Dashboard ─────────────────────────────── */
export interface AdminDashboardKPI {
  total_patients: number;
  total_doctors: number;
  appointments_today: number;
  appointments_this_week: number;
  consultations_today: number;
  beds_total: number;
  beds_occupied: number;
  beds_available: number;
  revenue_this_month: number;
  pending_invoices: number;
}

/* ── Hospital ───────────────────────────────────── */
export interface Hospital {
  id: number;
  name: string;
  address: string | null;
  city: string | null;
  state: string | null;
  phone: string | null;
  license_number: string | null;
  is_active: boolean;
  created_at: string;
  patient_count?: number;
  doctor_count?: number;
  user_count?: number;
}

/* ── Super Admin Dashboard ──────────────────────── */
export interface SuperAdminDashboard {
  total_hospitals: number;
  total_patients: number;
  total_doctors: number;
  total_users: number;
  total_revenue: number;
}

/* ── Feature Flags ───────────────────────────────── */
export interface FeatureFlags {
  ai_triage: boolean;
  federated_learning: boolean;
  firebase_notifications: boolean;
  redis_cache: boolean;
  insurance_module: boolean;
  pharmacy_module: boolean;
}
