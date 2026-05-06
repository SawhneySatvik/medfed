# MedFlow HMS — Server (Backend)

Flask-based REST API powering the MedFlow Hospital Management System.

---

## Quick Start

```bash
cd server

# 1. Create virtual environment
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Set up environment
cp .env.example .env             # Edit SECRET_KEY for production

# 4. Initialize database
flask db upgrade                 # Run all migrations
flask seed                       # Populate demo data

# 5. Start the server
flask run --port 8000

# Open http://localhost:8000/docs for Swagger UI
```

---

## Demo Credentials

| Email | Password | Role |
|-------|----------|------|
| `superadmin@medflow.dev` | `superadmin123` | Super Admin (cross-tenant FL) |
| `admin@medflow.dev` | `admin123` | Hospital 1 Admin |
| `doctor@medflow.dev` | `doctor123` | Hospital 1 Doctor |
| `patient@medflow.dev` | `patient123` | Hospital 1 Patient |
| `admin2@medflow.dev` | `admin123` | Hospital 2 Admin |
| `admin3@medflow.dev` | `admin123` | Hospital 3 Admin |

---

## Tech Stack

| Component | Technology |
|-----------|------------|
| Framework | Flask 3.x (app factory pattern) |
| API / OpenAPI | flask-smorest (Blueprint + MethodView) |
| ORM | Flask-SQLAlchemy (SQLAlchemy 2.x) |
| Migrations | Flask-Migrate (Alembic) |
| Auth | flask-jwt-extended (JWT access + refresh tokens) |
| Password hashing | flask-bcrypt |
| Validation | Marshmallow |
| Database (dev) | SQLite (`medflow_dev.db`) |
| Database (prod) | PostgreSQL (Cloud SQL) |
| CORS | flask-cors |
| Production server | gunicorn |
| **FL — model** | PyTorch 2.x (CPU; no GPU dependency) |
| **FL — coordinator** | In-process threading + FedAvg/FedProx (no Ray, no Flower runtime) |
| **FL — numerics** | numpy 1.26.x (pinned `<2` for torch C-extension compat), scikit-learn |
| **AI — Gemini SDK** | `google-genai>=0.4` (lazy-loaded; mock mode default) |
| **AI — model** | Gemini 2.5 Flash (configurable via `GEMINI_MODEL`) |
| **AI — streaming** | Server-Sent Events via Flask `stream_with_context` |
| **AI — clinical (3.5)** | Non-streaming `generate_structured` JSON helper for doctor-facing tasks |
| **Drug interactions** | Curated DB rules table — 30 high-impact pairs seeded; structured + audit-friendly |
| **Rate limiting** | flask-limiter (per-IP, in-memory storage in dev) |

---

## Project Structure

```
server/
├── wsgi.py                     # Entrypoint (flask run / gunicorn)
├── requirements.txt
├── .env.example                # Environment variable template
├── .flaskenv                   # FLASK_APP + FLASK_DEBUG
│
├── app/
│   ├── __init__.py             # create_app() factory
│   ├── config.py               # DevConfig / TestConfig / ProdConfig + feature flags
│   ├── extensions.py           # db, migrate, jwt, bcrypt, ma, cors, api instances
│   │
│   ├── models/                 # SQLAlchemy ORM models (19 tables)
│   │   ├── base.py             # TimestampMixin, TenantMixin, AuditMixin
│   │   ├── enums.py            # All enum classes (str enums for SQLite compat)
│   │   ├── hospital.py         # Multi-tenancy anchor + Phase 3 geo (lat/lng/specialties/is_emergency_capable)
│   │   ├── user.py             # Auth + RBAC (patient/doctor/admin/super_admin)
│   │   ├── patient.py          # UHID, medical history, allergies
│   │   ├── doctor.py           # Doctor + DoctorSchedule (availability windows)
│   │   ├── appointment.py      # Slot-based booking with double-booking prevention
│   │   ├── consultation.py     # SOAP notes, vitals, ICD-10 codes
│   │   ├── prescription.py     # Prescription + PrescriptionItem
│   │   ├── lab_order.py        # Test ordering, results, critical flags
│   │   ├── invoice.py          # Billing with line items, partial payments
│   │   ├── bed.py              # Ward/bed management
│   │   ├── admission.py        # IPD admit/discharge/transfer
│   │   ├── risk_flag.py        # FL-generated risk flags (severity, score, model_version)
│   │   ├── disease_tag.py      # Phase 2: global disease vocabulary (super_admin owned)
│   │   ├── patient_tag.py      # Phase 2: tenant-scoped m2m, soft-delete with audit
│   │   ├── training_job.py     # Phase 2: one row per FL run; cohort_snapshot + metrics JSON
│   │   ├── fl_client_round.py  # Phase 2: per-round per-client telemetry (drives chart)
│   │   ├── triage_conversation.py  # Phase 3: anonymous chat audit (SHA-256 IP hash)
│   │   └── drug_interaction_rule.py  # Phase 3.5: curated pairwise interaction rules (global)
│   │
│   ├── schemas/                # Marshmallow request/response schemas
│   │   ├── auth.py, patient.py, doctor.py, appointment.py,
│   │   │   consultation.py, prescription.py, lab_order.py,
│   │   │   invoice.py, bed.py, common.py, superadmin.py,
│   │   │   disease_tag.py, patient_tag.py, cohort.py,
│   │   │   training_job.py, risk_flag.py, triage.py, clinical.py
│   │
│   ├── services/               # Business logic layer
│   │   ├── auth_service.py     # Register, authenticate, generate tokens
│   │   ├── patient_service.py  # CRUD, search, UHID generation
│   │   ├── doctor_service.py   # Profiles, schedules, slot availability
│   │   ├── appointment_service.py  # Book, cancel, reschedule
│   │   ├── consultation_service.py # SOAP CRUD, completion
│   │   ├── prescription_service.py # Create with items, dispense
│   │   ├── lab_service.py      # Order, status workflow, results
│   │   ├── billing_service.py  # Invoice generation, payment recording
│   │   ├── bed_service.py      # Admit, discharge, transfer, summary
│   │   ├── superadmin_service.py     # Hospital CRUD + cross-hospital stats
│   │   ├── disease_tag_service.py    # Phase 2: vocabulary CRUD + cohort counts
│   │   ├── patient_tag_service.py    # Phase 2: tag/untag, hospital-scoped, dedup
│   │   ├── cohort_service.py         # Phase 2: per-tag breakdown + eligibility
│   │   ├── training_job_service.py   # Phase 2: create/start (threaded)/cancel/apply
│   │   ├── risk_flag_service.py      # Phase 2: read-side, hospital-scoped
│   │   ├── gemini_service.py         # Phase 3: SDK wrapper (streaming + non-streaming structured output)
│   │   ├── triage_service.py         # Phase 3: chat coordinator + haversine + IP hash + persistence
│   │   ├── clinical_ai_service.py    # Phase 3.5: SOAP summary, ICD-10 suggest, discharge summary
│   │   └── drug_interaction_service.py  # Phase 3.5: pairwise lookup against curated rules
│   │
│   ├── fl/                     # Phase 2: federated learning package
│   │   ├── synthetic.py        # Deterministic per-(patient,tag) synthetic vitals
│   │   ├── features.py         # 16-dim FEATURE_NAMES, extract_features()
│   │   ├── partitions.py       # build_partitions() — stratified per-hospital splits
│   │   ├── model.py            # SeverityMLP (16→128→64→4) with normalisation buffers
│   │   ├── client.py           # LocalClient (NumPyClient-compatible) + DP noise
│   │   ├── strategy.py         # FedAvg + FedProx (shared weighted-mean)
│   │   ├── runner.py           # Orchestrator: cohort → rounds → save model → optional auto-apply
│   │   └── inference.py        # apply_model(): softmax → severity → RiskFlag rows
│   │
│   ├── api/v1/                 # Route handlers (thin, delegate to services)
│   │   ├── health.py           # GET /api/v1/health
│   │   ├── config_routes.py    # GET /api/v1/config/features
│   │   ├── auth.py             # Login, register, /me, refresh
│   │   ├── patients.py         # Patient CRUD + tags + risk-flags
│   │   ├── doctors.py          # Doctor profiles + slot engine
│   │   ├── appointments.py     # Booking + status management
│   │   ├── consultations.py    # SOAP notes
│   │   ├── prescriptions.py    # Prescription management
│   │   ├── labs.py             # Lab order workflow
│   │   ├── billing.py          # Invoice + payment
│   │   ├── beds.py             # Bed board + IPD operations
│   │   ├── admin.py            # Staff CRUD + KPI dashboard
│   │   ├── superadmin.py       # Hospital CRUD + cross-hospital dashboard
│   │   ├── superadmin_fl.py    # Phase 2: disease-tag CRUD + cohort + training jobs
│   │   ├── triage.py           # Phase 3: public SSE chat + nearest-facilities
│   │   └── clinical.py         # Phase 3.5: doctor-facing AI (SOAP/ICD/discharge/drug-interactions)
│   │
│   ├── middleware/
│   │   ├── auth.py             # role_required() + inject_user_context() decorators
│   │   └── error_handlers.py   # Consistent JSON error responses (400-500)
│   │
│   └── utils/
│       ├── pagination.py       # Reusable paginate() helper
│       ├── uhid.py             # UHID generation (MF-XXXX-XXXX)
│       └── slot_engine.py      # Virtual appointment slot computation
│
├── scripts/
│   ├── seed.py                 # Idempotent demo data (3 hospitals w/ geo, 73 tagged patients, synthetic features)
│   ├── smoke_fl.py             # End-to-end FL flow over HTTP (login → train → apply → verify)
│   └── smoke_triage.py         # End-to-end triage flow (languages → SSE chat → nearest-facilities)
│
├── migrations/                 # Flask-Migrate / Alembic
│   └── versions/               # Migration files (7 revisions through Phase 3.5)
│
├── instance/
│   └── fl_models/              # Persisted PyTorch state for completed jobs (gitignored)
│
└── tests/                      # Integration test suite (174 tests)
    ├── conftest.py             # Fixtures: app, client, auth headers (incl. super_admin), shared data
    ├── test_auth.py            # 7 tests
    ├── test_patients.py        # 5 tests
    ├── test_appointments.py    # 8 tests
    ├── test_consultations.py   # 8 tests
    ├── test_prescriptions.py   # 6 tests
    ├── test_labs.py            # 8 tests
    ├── test_billing.py         # 8 tests
    ├── test_beds.py            # 9 tests
    ├── test_admin.py           # 8 tests
    ├── test_disease_tags.py    # 11 tests (Phase 2A — vocabulary, picker, tag/untag, cross-hospital 404)
    ├── test_cohorts.py         # 4 tests (Phase 2B — breakdown, empty, 404, RBAC)
    ├── test_fl/                # Phase 2C–2F
    │   ├── test_synthetic.py   # 10 tests (determinism, label distribution, persistence)
    │   ├── test_features.py    # 8 tests (shape, dtype, real overrides synthetic)
    │   ├── test_model.py       # 5 tests (forward, parameter exchange, FedAvg averaging)
    │   ├── test_partitions.py  # 3 tests (threshold filter, stratification, missing labels)
    │   ├── test_runner.py      # 3 tests (full job, fails on insufficient clients, FedProx path)
    │   ├── test_inference.py   # 5 tests (write, idempotency, refuse uncompleted, auto-apply, DP)
    │   └── test_lifecycle.py   # 5 tests (duplicate-active, cancel paths, auto-apply failure)
    ├── test_triage/            # Phase 3
    │   ├── test_languages.py   # 6 tests (vocab shape, anonymous access, mock contract, fallback, Devanagari)
    │   ├── test_chat.py        # 8 tests (SSE event sequence, persistence, geo, schema rejection, max-turns, IP hash)
    │   ├── test_facilities.py  # 13 tests (haversine math, EMERGENCY filter, no-geo skip, limit clamp, endpoint)
    │   └── test_cleanup.py     # 3 tests (TTL CLI: old removed, fresh preserved, custom --days, idempotent)
    └── test_clinical/          # Phase 3.5
        ├── test_clinical_ai.py        # 11 tests (SOAP/ICD/discharge happy paths, RBAC, tenant scope, schema rejection)
        └── test_drug_interactions.py  # 13 tests (normalisation, severity sort, unmatched-drug reporting, endpoint)
```

---

## API Endpoints (~74 total)

### Public

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/v1/health` | Health check (API + DB status) |
| GET | `/api/v1/config/features` | Feature flags for frontend |
| GET | `/api/v1/triage/languages` | Phase 3 — supported triage languages |
| POST | `/api/v1/triage/chat` | Phase 3 — SSE stream of triage assistant (rate-limited per IP) |
| POST | `/api/v1/triage/nearest-facilities` | Phase 3 — top-N hospitals by haversine + Maps deep-link (rate-limited per IP) |

### Authentication

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/v1/auth/register` | Register new user |
| POST | `/api/v1/auth/login` | Login, returns JWT tokens |
| GET | `/api/v1/auth/me` | Current user profile |
| POST | `/api/v1/auth/refresh` | Refresh access token |

### Patients (admin, doctor)

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/v1/patients/` | Register patient (auto-generates UHID) |
| GET | `/api/v1/patients/` | List/search patients (`?q=&page=&per_page=`) |
| GET | `/api/v1/patients/<id>` | Patient detail |
| PUT | `/api/v1/patients/<id>` | Update patient |
| GET | `/api/v1/patients/me` | Own patient record (patient role) |

### Doctors (any authenticated)

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/v1/doctors/` | List doctors |
| POST | `/api/v1/doctors/` | Create doctor profile (admin) |
| GET | `/api/v1/doctors/<id>` | Doctor detail with schedule |
| PUT | `/api/v1/doctors/<id>` | Update doctor profile |
| GET | `/api/v1/doctors/<id>/slots?date=YYYY-MM-DD` | Available appointment slots |
| PUT | `/api/v1/doctors/<id>/schedule` | Replace schedule windows |

### Appointments

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/v1/appointments/` | Book appointment |
| GET | `/api/v1/appointments/` | List (role-filtered) |
| GET | `/api/v1/appointments/<id>` | Detail |
| PUT | `/api/v1/appointments/<id>/status` | Update status (admin, doctor) |
| POST | `/api/v1/appointments/<id>/cancel` | Cancel with reason |
| POST | `/api/v1/appointments/<id>/reschedule` | Reschedule to new slot |

### Consultations (doctor)

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/v1/consultations/` | Start consultation (links to appointment) |
| GET | `/api/v1/consultations/<id>` | View SOAP notes |
| PUT | `/api/v1/consultations/<id>` | Update SOAP, vitals, diagnosis |
| POST | `/api/v1/consultations/<id>/complete` | Complete (sets appointment = completed) |
| GET | `/api/v1/consultations/patient/<pid>` | Patient consultation history |

### Prescriptions (doctor)

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/v1/prescriptions/` | Create with drug items |
| GET | `/api/v1/prescriptions/<id>` | View with items |
| PUT | `/api/v1/prescriptions/<id>/dispense` | Mark dispensed (admin) |
| GET | `/api/v1/prescriptions/patient/<pid>` | Patient prescription history |

### Lab Orders

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/v1/labs/` | Order lab test (doctor) |
| GET | `/api/v1/labs/` | List all (admin) |
| GET | `/api/v1/labs/<id>` | Detail |
| PUT | `/api/v1/labs/<id>/status` | Update status (admin) |
| PUT | `/api/v1/labs/<id>/results` | Upload results (admin) |
| GET | `/api/v1/labs/patient/<pid>` | Patient lab history |

### Billing (admin)

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/v1/billing/invoices` | Generate invoice |
| GET | `/api/v1/billing/invoices` | List invoices |
| GET | `/api/v1/billing/invoices/<id>` | View invoice |
| POST | `/api/v1/billing/invoices/<id>/pay` | Record payment |
| GET | `/api/v1/billing/patient/<pid>` | Patient billing history |

### Beds (admin)

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/v1/beds/` | List beds |
| POST | `/api/v1/beds/` | Create bed |
| GET | `/api/v1/beds/summary` | Per-ward summary |
| POST | `/api/v1/beds/<id>/admit` | Admit patient |
| POST | `/api/v1/beds/<id>/discharge` | Discharge patient |
| POST | `/api/v1/beds/<id>/transfer` | Transfer to another bed |

### Admin

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/v1/admin/staff` | List staff users |
| POST | `/api/v1/admin/staff` | Create staff user |
| PUT | `/api/v1/admin/staff/<id>` | Update/deactivate staff |
| GET | `/api/v1/admin/dashboard` | KPI dashboard |

### Super Admin (cross-tenant)

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/v1/superadmin/hospitals` | List hospitals (paginated, with stats) |
| POST | `/api/v1/superadmin/hospitals` | Create hospital |
| GET | `/api/v1/superadmin/hospitals/<id>` | Hospital detail |
| PUT | `/api/v1/superadmin/hospitals/<id>` | Update hospital |
| GET | `/api/v1/superadmin/dashboard` | Cross-hospital KPIs |

### Disease Tag Vocabulary (Phase 2 — super_admin)

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/v1/superadmin/disease-tags` | List vocabulary (paginated, filterable) |
| POST | `/api/v1/superadmin/disease-tags` | Create new tag |
| GET | `/api/v1/superadmin/disease-tags/<id>` | Tag detail |
| PUT | `/api/v1/superadmin/disease-tags/<id>` | Update tag |
| DELETE | `/api/v1/superadmin/disease-tags/<id>` | Soft-delete (sets `is_active=false`) |
| GET | `/api/v1/superadmin/disease-tags/<id>/cohort` | Per-hospital breakdown + eligibility |

### Disease Tag Picker (Phase 2 — any authenticated)

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/v1/disease-tags/` | Active tags only (for doctor picker autocomplete) |

### Patient Tags + Risk Flags (Phase 2 — admin/doctor, tenant-scoped)

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/v1/patients/<id>/tags` | Active disease tags on patient |
| POST | `/api/v1/patients/<id>/tags` | Apply a tag (confidence + notes) |
| DELETE | `/api/v1/patients/<id>/tags/<patient_tag_id>` | Soft-remove tag |
| GET | `/api/v1/patients/<id>/risk-flags` | Active FL-generated risk flags |

### FL Training Jobs (Phase 2 — super_admin)

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/v1/superadmin/training-jobs` | List jobs (filter by status, tag) |
| POST | `/api/v1/superadmin/training-jobs` | **HTTP 202** — create + start in worker thread |
| GET | `/api/v1/superadmin/training-jobs/<id>` | Job detail with metrics + cohort_snapshot |
| GET | `/api/v1/superadmin/training-jobs/<id>/rounds` | Per-round per-client telemetry |
| POST | `/api/v1/superadmin/training-jobs/<id>/cancel` | Signal worker to stop after current round |
| POST | `/api/v1/superadmin/training-jobs/<id>/apply` | Score cohort + write RiskFlag rows |

### Triage Chatbot (Phase 3 — public, rate-limited per IP)

All endpoints require **no authentication** — designed to be embedded /
shared as a standalone URL. Rate limit defaults to `10 per minute, 100
per day` per IP, configurable via `TRIAGE_RATE_LIMIT` env var.

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/v1/triage/languages` | 6 supported languages (en/hi/ta/te/bn/kn) + BCP-47 STT locales |
| POST | `/api/v1/triage/chat` | **SSE stream** — `event: delta` / `event: final` / `event: error`. Persists `TriageConversation` row per turn (SHA-256 IP hash, never raw IP) |
| POST | `/api/v1/triage/nearest-facilities` | Top-3 hospitals by haversine distance + Google Maps deep-link. Filters by `is_emergency_capable` when `urgency=EMERGENCY` |

### Clinical AI (Phase 3.5 — doctor + admin, tenant-scoped)

Doctor-facing AI for the consultation workspace. Gemini-backed
endpoints honour `AI_MODE=mock` so dev/CI works without an API key.
Drug interactions use the curated `drug_interaction_rules` table.

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/v1/clinical/soap-summary` | `{consultation_id}` → 2-3 sentence summary + key findings + differential diagnoses |
| POST | `/api/v1/clinical/icd10-suggest` | `{diagnosis_text}` → top-3 ICD-10 codes with confidence scores |
| POST | `/api/v1/clinical/discharge-summary` | `{consultation_id}` → summary + meds_at_discharge + follow_up_instructions + red_flags |
| POST | `/api/v1/clinical/drug-interactions` | `{drug_names: [str]}` → pairwise warnings (major/moderate/minor) + unmatched-drugs list |

---

## Database Schema

19 tables with multi-tenancy (`hospital_id` on every tenant-scoped table):

```
hospitals ─┬─ users ─┬─ patients ─┬─ appointments ─── consultations ─┬─ prescriptions
           │         │            │                                   ├─ lab_orders
           │         ├─ doctors ──┤                                   │
           │         │            ├─ admissions                       └─ prescription_items
           │         │            ├─ risk_flags
           │         │            ├─ invoices
           │         │            └─ patient_tags ── disease_tags    (Phase 2)
           │         └─ doctor_schedules                              ↑
           └─ beds                                                    │
                                                                training_jobs ── fl_client_rounds

triage_conversations  (Phase 3 — anonymous, no hospital_id; references hospitals(id) only when
                       a patient picks a facility from the response panel)
```

**Phase 2 additions** (4 new tables, `disease_tags` + `training_jobs` are
global / no `hospital_id`):

| Table | Purpose |
|-------|---------|
| `disease_tags` | Global vocabulary owned by super_admin (`slug`, `display_name`, `category`, `icd10_hint`, `is_active`) |
| `patient_tags` | Tenant-scoped m2m, soft-delete with audit (`tagged_by_doctor_id`, `confidence`, `removed_at`) |
| `training_jobs` | One row per FL run (`status`, `strategy`, `metrics` JSON, `cohort_snapshot`, `model_path`, DP fields) |
| `fl_client_rounds` | Per-round per-client telemetry (`train_loss`, `val_loss`, `val_accuracy`, `dp_epsilon`) |

**Phase 3 additions:**

| Table / Column | Purpose |
|----------------|---------|
| `hospitals.latitude`, `longitude`, `specialties` (JSON), `is_emergency_capable` | Drives haversine routing + EMERGENCY filter on `/triage/nearest-facilities` |
| `triage_conversations` | Anonymous chat audit log: `session_id`, `language`, `user_message`, `assistant_response`, `urgency`, `recommended_action`, `requested_geo_lat/lng`, `selected_hospital_id` FK, **`client_ip_hash` (SHA-256, never raw IP)**, `occurred_at`. TTL via `flask cleanup-triage` |

**Phase 3.5 additions:**

| Table | Purpose |
|-------|---------|
| `drug_interaction_rules` | Curated pairwise rules (`drug_a < drug_b`, `severity ∈ {major,moderate,minor}`, `description`, `references_url`). Global / no `hospital_id`. Seeded with 30 high-impact pairs |

---

## Authentication

JWT-based with role claims. Tokens include `role` and `hospital_id`.

```
POST /api/v1/auth/login → { access_token (30 min), refresh_token (7 days) }
```

Protected endpoints use the `role_required()` decorator:

```python
@role_required("admin", "doctor")   # Only these roles allowed
def get(self):
    # g.current_user_id, g.current_role, g.hospital_id available
```

---

## Running Tests

```bash
source .venv/bin/activate
python -m pytest -q

# 174 tests across 18 files, all passing
# Uses in-memory SQLite — no external dependencies
# torch + numpy import once; FL runner executes in <2s on tiny synthetic data
# Triage + clinical tests run in mock mode (TestConfig forces AI_MODE=mock + RATELIMIT_ENABLED=False)
```

### CLI Helpers

```bash
# Reset FL state between demo runs (training_jobs + rounds + risk_flags + model files)
flask reset-fl

# TTL sweep for the triage_conversations table (default: rows older than 30 days)
flask cleanup-triage --days 30

# Run the full FL flow over HTTP against a live server (login → train → apply → verify)
python scripts/smoke_fl.py hypertension

# Run the full triage flow (languages → SSE chat → nearest-facilities)
python scripts/smoke_triage.py --language hi
```

---

## Environment Variables

See `.env.example` for the full list. Key variables:

| Variable | Default | Description |
|----------|---------|-------------|
| `ENVIRONMENT` | `dev` | dev / test / prod |
| `SECRET_KEY` | dev fallback | Flask + JWT signing key |
| `DATABASE_URL` | `sqlite:///medflow_dev.db` | SQLAlchemy connection string |
| `AUTH_MODE` | `jwt` | jwt (dev) / firebase (prod) |
| `ALLOWED_ORIGINS` | `http://localhost:3000` | CORS origins (comma-separated) |
| `DEFAULT_HOSPITAL_ID` | `1` | Seed hospital ID |
| `AI_MODE` | `mock` | `mock` (canned multilingual responses) / `live` (real Gemini) |
| `GEMINI_API_KEY` | _empty_ | Required when `AI_MODE=live` |
| `GEMINI_MODEL` | `gemini-2.5-flash` | Override the Gemini model |
| `MAX_TRIAGE_TURNS` | `10` | Runtime cap on conversation length |
| `TRIAGE_RATE_LIMIT` | `10 per minute, 100 per day` | flask-limiter rule per IP for `/triage/chat` + `/triage/nearest-facilities` |
| `GOOGLE_MAPS_API_KEY` | _empty_ | Optional — only needed if Distance Matrix swap is enabled in 3.5+ |

---

## Key Design Decisions

- **Multi-tenancy**: Every query filters by `hospital_id` from JWT claims. PostgreSQL RLS ready for Phase 4.
- **Slot engine**: Virtual slot generation from `DoctorSchedule` windows — never materialized in DB. Adding/removing schedule windows takes effect immediately.
- **UHID format**: `MF-{hospital_id:04d}-{sequence:04d}` with DB unique constraint as safety net.
- **JSON fields**: `allergies`, `medical_history`, `vitals`, `icd10_codes`, `line_items`, `result`, `cohort_snapshot`, `metrics` use SQLAlchemy JSON type (TEXT on SQLite, JSONB on PostgreSQL).
- **Float for money**: Acceptable for Phase 1. Migrate to `Numeric(10,2)` for production PostgreSQL.
- **Service layer**: All business logic in `services/`. Route handlers are thin — validate request, call service, return response.
- **FL framework choice (Phase 2)**: Implemented FedAvg/FedProx in-process with PyTorch instead of `flwr[simulation]`. Reasons: Ray (~600MB) is heavy on macOS Python 3.9, threading model for Flask integration is simpler, single-machine simulation doesn't need Flower's distributed protocol. The `LocalClient` interface mirrors Flower's `NumPyClient` so a real Flower swap is mechanical if needed.
- **Synthetic FL features**: Real consultation data is sparse, so `app/fl/synthetic.py` generates a deterministic per-(patient, tag) clinical payload (vitals + labs + demographics + label) seeded by SHA-1(`patient_id:tag_id`). Persisted to `Patient.medical_history["fl_synthetic"][slug]`. Repeated seed runs produce identical vectors — important for the FYP convergence story.
- **DP approach (Phase 2)**: Client-level Gaussian noise on **weight deltas** (clip L2 to 1.0, add `N(0, σ²)` where `σ = noise_multiplier × clip`) — appropriate for cross-silo FL where each "client" is a hospital, not a person. Lighter than Opacus' per-sample-gradient DP. The `dp_epsilon_proxy` shown in the UI is a rough heuristic; the FYP report should swap in Opacus' RDP accountant for the final ε numbers.
- **Async training**: Daemon `threading.Thread` + module-level `_ACTIVE` registry per `training_job_service`. Avoids Celery/Redis dep; jobs share Flask `app_context()` for DB access. One active job per disease tag enforced via 409.
- **Triage SDK choice (Phase 3)**: `google-genai>=0.4` (the new official SDK) — lazy-imported so the mock path doesn't pay the import cost. The streaming contract `("delta", str) | ("final", dict) | ("error", str)` is identical for mock + live so the route handler and React consumer don't branch on mode. Live mode buffers the JSON server-side and re-streams `assistant_reply` text deltas to keep the contract uniform — slight TTFB cost vs forwarding raw JSON fragments, paid back in simpler frontend.
- **Clinical AI helper (Phase 3.5)**: A separate non-streaming `gemini_service.generate_structured(...)` for one-shot JSON tasks (SOAP summary, ICD-10 suggest, discharge summary). Mock mode returns a deepcopy of a per-task fixture; live mode raises `GeminiError` on parse / API-key / SDK failures, which the route handler translates to HTTP 502. Mock fixtures are deterministic so unit tests can assert on shape, not values.
- **Drug interactions (Phase 3.5)**: Curated `drug_interaction_rules` table — 30 high-impact pairs covering anticoagulants, MAOIs/SSRIs, statin × CYP3A4 inhibitors, QT prolongers, ACE × K-sparing, absorption interactions. **Not Gemini** by design (locked decision): structured output is auditable, the description + references_url fields are explicit citations, and a missed interaction is a known unknown rather than a hallucination. The service reports `unmatched_drugs` so the UI can flag inputs that aren't in the table — explicit "absence ≠ safety". Upgrade path: full RxNorm download or commercial drug-interaction API in Phase 4+.
- **Triage privacy (Phase 3)**: Public endpoint, anonymous by design. Raw client IP is **never** stored — only SHA-256 hash on `triage_conversations.client_ip_hash`. User messages are stored for analytics but exposed by no read API; `flask cleanup-triage --days 30` is the TTL sweep. Persistence wraps the SSE generator in `try/finally` so partial conversations (client disconnect) still get logged.
- **Triage rate limiting (Phase 3)**: Per-IP via `flask-limiter` with default `10 per minute, 100 per day` for `/triage/chat` and `/triage/nearest-facilities`. `get_remote_address` reads `X-Forwarded-For` correctly under Cloud Run. `RATELIMIT_ENABLED=False` in `TestConfig` so test runs aren't throttled.
- **Facility routing (Phase 3)**: Pure-Python haversine over `Hospital.query.filter(latitude.isnot(None), longitude.isnot(None))`. Free, no API key needed for the GSC submission. The `maps_directions_url` deep-link opens the Maps app on mobile and the web Maps view on desktop. Distance Matrix API swap is documented but unused — only worth the paid key if travel-time matters for the demo.
