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
| `admin@medflow.dev` | `admin123` | Admin |
| `doctor@medflow.dev` | `doctor123` | Doctor |
| `patient@medflow.dev` | `patient123` | Patient |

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
│   ├── models/                 # SQLAlchemy ORM models (14 tables)
│   │   ├── base.py             # TimestampMixin, TenantMixin, AuditMixin
│   │   ├── enums.py            # All enum classes (str enums for SQLite compat)
│   │   ├── hospital.py         # Multi-tenancy anchor
│   │   ├── user.py             # Auth + RBAC (patient/doctor/admin)
│   │   ├── patient.py          # UHID, medical history, allergies
│   │   ├── doctor.py           # Doctor + DoctorSchedule (availability windows)
│   │   ├── appointment.py      # Slot-based booking with double-booking prevention
│   │   ├── consultation.py     # SOAP notes, vitals, ICD-10 codes
│   │   ├── prescription.py     # Prescription + PrescriptionItem
│   │   ├── lab_order.py        # Test ordering, results, critical flags
│   │   ├── invoice.py          # Billing with line items, partial payments
│   │   ├── bed.py              # Ward/bed management
│   │   ├── admission.py        # IPD admit/discharge/transfer
│   │   └── risk_flag.py        # FL-generated risk flags (Phase 2)
│   │
│   ├── schemas/                # Marshmallow request/response schemas
│   │   ├── auth.py, patient.py, doctor.py, appointment.py,
│   │   │   consultation.py, prescription.py, lab_order.py,
│   │   │   invoice.py, bed.py, common.py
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
│   │   └── bed_service.py      # Admit, discharge, transfer, summary
│   │
│   ├── api/v1/                 # Route handlers (thin, delegate to services)
│   │   ├── health.py           # GET /api/v1/health
│   │   ├── config_routes.py    # GET /api/v1/config/features
│   │   ├── auth.py             # Login, register, /me, refresh
│   │   ├── patients.py         # Patient CRUD + search
│   │   ├── doctors.py          # Doctor profiles + slot engine
│   │   ├── appointments.py     # Booking + status management
│   │   ├── consultations.py    # SOAP notes
│   │   ├── prescriptions.py    # Prescription management
│   │   ├── labs.py             # Lab order workflow
│   │   ├── billing.py          # Invoice + payment
│   │   ├── beds.py             # Bed board + IPD operations
│   │   └── admin.py            # Staff CRUD + KPI dashboard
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
│   └── seed.py                 # Idempotent seed data (hospital, users, demo data)
│
├── migrations/                 # Flask-Migrate / Alembic
│   └── versions/               # Migration files
│
└── tests/                      # Integration test suite (67 tests)
    ├── conftest.py             # Fixtures: app, client, auth headers, shared data
    ├── test_auth.py            # 7 tests
    ├── test_patients.py        # 5 tests
    ├── test_appointments.py    # 8 tests
    ├── test_consultations.py   # 8 tests
    ├── test_prescriptions.py   # 6 tests
    ├── test_labs.py            # 8 tests
    ├── test_billing.py         # 8 tests
    ├── test_beds.py            # 9 tests
    └── test_admin.py           # 8 tests
```

---

## API Endpoints (~50 total)

### Public

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/v1/health` | Health check (API + DB status) |
| GET | `/api/v1/config/features` | Feature flags for frontend |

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

---

## Database Schema

14 tables with multi-tenancy (`hospital_id` on every tenant-scoped table):

```
hospitals ─┬─ users ─┬─ patients ─┬─ appointments ─── consultations ─┬─ prescriptions
           │         │            │                                   ├─ lab_orders
           │         ├─ doctors ──┤                                   │
           │         │            ├─ admissions                       └─ prescription_items
           │         │            ├─ risk_flags
           │         │            └─ invoices
           │         └─ doctor_schedules
           └─ beds
```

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
python -m pytest tests/ -v

# 67 tests across 9 files, all passing
# Uses in-memory SQLite — no external dependencies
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

---

## Key Design Decisions

- **Multi-tenancy**: Every query filters by `hospital_id` from JWT claims. PostgreSQL RLS ready for Phase 4.
- **Slot engine**: Virtual slot generation from `DoctorSchedule` windows — never materialized in DB. Adding/removing schedule windows takes effect immediately.
- **UHID format**: `MF-{hospital_id:04d}-{sequence:04d}` with DB unique constraint as safety net.
- **JSON fields**: `allergies`, `medical_history`, `vitals`, `icd10_codes`, `line_items`, `result` use SQLAlchemy JSON type (TEXT on SQLite, JSONB on PostgreSQL).
- **Float for money**: Acceptable for Phase 1. Migrate to `Numeric(10,2)` for production PostgreSQL.
- **Service layer**: All business logic in `services/`. Route handlers are thin — validate request, call service, return response.
