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

/* ── Disease tags / patient tagging ──────────────── */
export type TagConfidence = "suspected" | "confirmed";

export interface DiseaseTag {
  id: number;
  slug: string;
  display_name: string;
  description: string | null;
  category: string | null;
  icd10_hint: string | null;
  is_active: boolean;
  created_by_user_id: number | null;
  created_at: string;
  updated_at: string;
  patient_count?: number;
}

export interface DiseaseTagCreateInput {
  slug: string;
  display_name: string;
  description?: string;
  category?: string;
  icd10_hint?: string;
}

export interface DiseaseTagUpdateInput {
  display_name?: string;
  description?: string;
  category?: string;
  icd10_hint?: string;
  is_active?: boolean;
}

export interface PatientTag {
  id: number;
  patient_id: number;
  disease_tag_id: number;
  tagged_by_doctor_id: number | null;
  confidence: TagConfidence;
  notes: string | null;
  tagged_at: string;
  removed_at: string | null;
  is_active: boolean;
  hospital_id: number;
  tag_slug: string | null;
  tag_display_name: string | null;
  tag_category: string | null;
}

export interface TagPatientInput {
  disease_tag_id: number;
  confidence?: TagConfidence;
  notes?: string;
}

export interface CohortHospitalRow {
  hospital_id: number;
  hospital_name: string;
  patient_count: number;
  eligible: boolean;
}

export interface CohortBreakdown {
  disease_tag_id: number;
  disease_tag_slug: string;
  disease_tag_display_name: string;
  total_patients: number;
  hospitals_with_data: number;
  eligible_hospitals: number;
  eligible_for_training: boolean;
  min_patients_per_hospital: number;
  by_hospital: CohortHospitalRow[];
}

/* ── Federated training jobs ─────────────────────────── */
export type TrainingJobStatus =
  | "pending"
  | "running"
  | "aggregating"
  | "completed"
  | "failed"
  | "cancelled";

export type FLStrategy = "fedavg" | "fedprox";

export interface TrainingJob {
  id: number;
  disease_tag_id: number;
  triggered_by_user_id: number | null;
  status: TrainingJobStatus;
  strategy: FLStrategy;
  num_rounds: number;
  local_epochs: number;
  learning_rate: number;
  batch_size: number;
  fedprox_mu: number | null;
  dp_enabled: boolean;
  dp_noise_multiplier: number | null;
  min_clients: number;
  min_patients_per_client: number;
  auto_apply: boolean;
  cohort_snapshot: Record<string, { raw: number; eligible: boolean }> | null;
  metrics: TrainingJobMetrics | null;
  model_version: string | null;
  model_path: string | null;
  error_message: string | null;
  started_at: string | null;
  completed_at: string | null;
  created_at: string;
  updated_at: string;
  disease_tag_slug: string | null;
  disease_tag_display_name: string | null;
}

export interface TrainingJobRoundClientMetrics {
  train_loss: number | null;
  val_loss: number | null;
  val_accuracy: number | null;
  val_f1_macro: number | null;
  n: number;
}

export interface TrainingJobMetrics {
  rounds: Array<{
    round: number;
    clients: Record<string, TrainingJobRoundClientMetrics>;
    global: { loss: number; accuracy: number; f1_macro: number; n: number };
  }>;
  final?: { loss: number; accuracy: number; f1_macro: number; n: number };
  num_clients?: number;
  feature_dim?: number;
}

export interface TrainingJobCreateInput {
  disease_tag_id: number;
  strategy?: FLStrategy;
  num_rounds?: number;
  local_epochs?: number;
  learning_rate?: number;
  batch_size?: number;
  fedprox_mu?: number;
  dp_enabled?: boolean;
  dp_noise_multiplier?: number;
  min_clients?: number;
  min_patients_per_client?: number;
  auto_apply?: boolean;
}

export interface FLClientRound {
  id: number;
  training_job_id: number;
  hospital_id: number;
  round_num: number;
  num_examples: number;
  train_loss: number | null;
  val_loss: number | null;
  val_accuracy: number | null;
  val_f1_macro: number | null;
  dp_epsilon: number | null;
  created_at: string;
}

export interface RiskFlag {
  id: number;
  patient_id: number;
  flag_type: string;
  severity: "low" | "medium" | "high" | "critical";
  score: number | null;
  description: string | null;
  model_version: string | null;
  is_active: boolean;
  generated_at: string;
}

export interface TrainingJobApplyResult {
  flags_written: number;
  flags_deactivated: number;
  by_severity: Record<string, number>;
  model_version: string;
}

/* ── Triage chatbot (Phase 3) ─────────────────────────── */
export type Urgency = "EMERGENCY" | "URGENT" | "ROUTINE";

export interface TriageLanguage {
  code: string;
  name: string;
  stt_locale: string;
}

export interface TriageMessage {
  role: "user" | "assistant";
  text: string;
}

export interface TriageFinalPayload {
  assistant_reply: string;
  urgency: Urgency;
  reasoning: string;
  recommended_action: string;
  follow_up_questions: string[];
}

export type TriageStreamEvent =
  | { kind: "delta"; text: string }
  | { kind: "final"; payload: TriageFinalPayload }
  | { kind: "error"; message: string };

export interface TriageChatRequest {
  session_id: string;
  language: string;
  message: string;
  history?: TriageMessage[];
  latitude?: number;
  longitude?: number;
}

export interface NearestFacility {
  hospital_id: number;
  name: string;
  city: string | null;
  distance_km: number;
  is_emergency_capable: boolean;
  specialties: string[];
  maps_directions_url: string;
}

/* ── Clinical AI (Phase 3.5) ──────────────────────────── */

export interface SoapSummary {
  summary: string;
  key_findings: string[];
  differential_diagnoses?: string[];
}

export interface IcdSuggestion {
  code: string;
  description: string;
  confidence: number;
}

export interface IcdSuggestResponse {
  suggestions: IcdSuggestion[];
  notes?: string;
}

export interface DischargeSummary {
  summary: string;
  medications_at_discharge: string[];
  follow_up_instructions: string[];
  red_flags: string[];
}

export type DrugInteractionSeverity = "major" | "moderate" | "minor";

export interface DrugInteraction {
  drug_a: string;
  drug_b: string;
  severity: DrugInteractionSeverity;
  description: string;
  references_url?: string | null;
}

export interface DrugInteractionsResponse {
  items: DrugInteraction[];
  unmatched_drugs: string[];
}

/* ── FL Demo (Phase 3.6) ──────────────────────────── */
export type DemoStrategy = "fedavg" | "fedprox";
export type DemoRunStatus =
  | "pending"
  | "running"
  | "completed"
  | "failed"
  | "cancelled";

export type DemoConfusion = [[number, number], [number, number]];

export interface DemoPartition {
  client_id: number;
  label: string;
  n_total: number;
  n_train: number;
  n_val: number;
  n_positive: number;
  n_negative: number;
  positive_rate: number;
  age_min: number;
  age_max: number;
  glucose_mean: number;
}

export interface DemoDataset {
  feature_names: string[];
  total_rows: number;
  positive_rate: number;
  train_size: number;
  test_size: number;
  num_clients: number;
  partition_strategy: string;
  partitions: DemoPartition[];
}

export interface DemoBaseline {
  accuracy: number;
  f1: number;
  precision: number;
  recall: number;
  loss: number;
  confusion: DemoConfusion;
  num_epochs: number;
  train_size: number;
  test_size: number;
}

export interface DemoFinalMetrics {
  accuracy: number;
  f1: number;
  precision: number;
  recall: number;
  loss: number;
  confusion: DemoConfusion;
  n_test: number;
}

export interface DemoRun {
  id: number;
  kind: string;
  strategy: DemoStrategy;
  status: DemoRunStatus;
  num_rounds: number;
  local_epochs: number;
  learning_rate: number;
  batch_size: number;
  fedprox_mu: number | null;
  num_clients: number;
  seed: number;
  partition_strategy: string;
  partition_summary: DemoPartition[] | null;
  final_metrics: DemoFinalMetrics | null;
  error_message: string | null;
  started_at: string | null;
  completed_at: string | null;
  created_at: string;
}

export interface DemoRunRound {
  id: number;
  demo_run_id: number;
  round_num: number;
  /** -1 = global aggregate row; 0..N-1 = per-client rows. */
  client_id: number;
  num_examples: number;
  train_loss: number | null;
  val_loss: number | null;
  val_accuracy: number | null;
  val_f1: number | null;
}

export interface DemoRunCreateInput {
  strategy: DemoStrategy;
  num_rounds?: number;
  local_epochs?: number;
  learning_rate?: number;
  batch_size?: number;
  fedprox_mu?: number;
}

/* ── Feature Flags ───────────────────────────────── */
export interface FeatureFlags {
  ai_triage: boolean;
  ai_clinical: boolean;
  federated_learning: boolean;
  firebase_notifications: boolean;
  redis_cache: boolean;
  insurance_module: boolean;
  pharmacy_module: boolean;
}
