# MedFlow HMS — Client (Frontend)

Next.js 14 frontend for the MedFlow Hospital Management System. Four role-based dashboards (Patient, Doctor, Admin, Super Admin) with a Clinical Premium design system. Phase 2 FL training UI built on top. Phase 3 adds a public, multilingual `/triage` route powered by Gemini SSE streaming. Phase 3.5 wires doctor-facing clinical AI (SOAP summary, ICD-10 suggest, drug interactions, discharge summary) into the consultation workspace.

---

## Quick Start

```bash
cd client

# 1. Install dependencies
npm install

# 2. Set up environment
cp .env.example .env.local

# 3. Start the dev server (backend must be running on port 8000)
npm run dev

# Open http://localhost:3000
```

**Prerequisite:** The Flask backend must be running on `http://localhost:8000`. See `server/SERVER.md` for setup.

---

## Demo Credentials

| Email | Password | Role | Dashboard |
|-------|----------|------|-----------|
| `superadmin@medflow.dev` | `superadmin123` | Super Admin | `/superadmin` |
| `admin@medflow.dev` | `admin123` | Admin (Hospital 1) | `/admin` |
| `doctor@medflow.dev` | `doctor123` | Doctor (Hospital 1) | `/doctor` |
| `patient@medflow.dev` | `patient123` | Patient (Hospital 1) | `/patient` |
| `admin2@medflow.dev` | `admin123` | Admin (Hospital 2) | `/admin` |
| `admin3@medflow.dev` | `admin123` | Admin (Hospital 3) | `/admin` |

---

## Tech Stack

| Component | Technology |
|-----------|------------|
| Framework | Next.js 14 (App Router) |
| Language | TypeScript |
| Styling | Tailwind CSS v3 |
| Components | shadcn/ui (Radix UI primitives) |
| State (server) | TanStack React Query v5 |
| State (client) | Zustand v5 (persisted to localStorage) |
| Forms | React Hook Form + Zod v4 |
| HTTP | Axios (JWT interceptor + token refresh) |
| Charts | Recharts |
| Icons | Lucide React |
| Dates | date-fns |
| Toasts | Sonner |

---

## Project Structure

```
client/
├── .env.local                          # API URL + env config
├── next.config.js
├── tailwind.config.ts                  # Tailwind with CSS var colors
├── components.json                     # shadcn/ui configuration
│
├── src/
│   ├── app/
│   │   ├── globals.css                 # THEME FILE — all colors here
│   │   ├── layout.tsx                  # Root: fonts, providers, toaster
│   │   ├── page.tsx                    # Root redirect (→ dashboard or login)
│   │   ├── not-found.tsx               # 404 page
│   │   ├── error.tsx                   # Global error page
│   │   │
│   │   ├── (auth)/                     # Public route group
│   │   │   ├── layout.tsx              # Split-screen: brand panel + form
│   │   │   ├── login/page.tsx          # Login with demo credentials hint
│   │   │   └── register/page.tsx       # Register with role selection
│   │   │
│   │   └── (dashboard)/               # Authenticated route group
│   │       ├── layout.tsx              # Auth guard + role enforcement + shell
│   │       ├── loading.tsx             # Skeleton loading state
│   │       │
│   │       ├── patient/               # Patient role (6 pages)
│   │       │   ├── page.tsx            # Dashboard: stats + upcoming appointments
│   │       │   ├── appointments/       # List + book + cancel
│   │       │   ├── prescriptions/      # Drug lists with status
│   │       │   ├── labs/               # Test results with critical flags
│   │       │   ├── billing/            # Invoice table
│   │       │   └── profile/            # Personal + medical info
│   │       │
│   │       ├── doctor/                # Doctor role (6 pages)
│   │       │   ├── page.tsx            # Dashboard: today's queue
│   │       │   ├── appointments/       # Status transitions (check-in/start/complete)
│   │       │   ├── consultation/
│   │       │   │   └── [appointmentId]/ # SOAP workspace + Phase 3.5 AI assist
│   │       │   │       └── _components/
│   │       │   │           ├── soap-summary-button.tsx       # Dialog with summary + key findings
│   │       │   │           ├── icd-suggest-button.tsx        # Popover w/ top-3 codes + confidence
│   │       │   │           ├── discharge-summary-button.tsx  # Dialog w/ meds + follow-up + red flags
│   │       │   │           └── drug-interaction-panel.tsx    # Auto-fires on prescription edits
│   │       │   ├── patients/           # Search + list + detail view
│   │       │   │   └── [patientId]/    # History tabs + TagManager + RiskFlagsCard (Phase 2)
│   │       │   │       └── _components/
│   │       │   │           ├── tag-manager.tsx        # Disease tag picker + applied badges
│   │       │   │           └── risk-flags-card.tsx    # FL risk flags with severity colour
│   │       │   └── schedule/           # Weekly schedule grid
│   │       │
│   │       ├── admin/                 # Admin role (8 pages)
│   │       │   ├── page.tsx            # KPI dashboard (8 stat cards)
│   │       │   ├── appointments/       # All appointments table
│   │       │   ├── patients/           # Registry + register dialog
│   │       │   ├── doctors/            # Doctor management
│   │       │   ├── staff/              # Staff CRUD + add dialog
│   │       │   ├── beds/               # Color-coded bed board + admit/discharge
│   │       │   ├── billing/            # Invoices + payments + create
│   │       │   └── labs/               # Status workflow + results upload
│   │       │
│   │       ├── superadmin/            # Super Admin role (5 pages — Phase 2)
│   │       │   ├── page.tsx            # Cross-hospital dashboard
│   │       │   ├── hospitals/          # Hospital CRUD
│   │       │   ├── disease-tags/       # FL vocabulary table + Create/Edit/Deactivate
│   │       │   ├── cohorts/            # Tag selector + Recharts breakdown + "Train" launcher
│   │       │   ├── training-jobs/      # Filterable jobs list
│   │       │   │   └── [jobId]/        # Job detail: per-round chart + Apply Model + Cancel
│   │       │
│   │       └── (No (dashboard) wrapper for /triage — see below)
│   │
│   ├── app/triage/                     # Phase 3: PUBLIC route (no auth) — top-level
│   │   ├── layout.tsx                  # Minimal layout w/ header, footer, OG meta + theme color
│   │   ├── page.tsx                    # Renders <ChatShell />
│   │   └── _components/
│   │       ├── chat-shell.tsx          # Owns useTriage; layout shell
│   │       ├── language-picker.tsx     # 6-language Select (en/hi/ta/te/bn/kn)
│   │       ├── message-list.tsx        # Auto-scrolling ScrollArea
│   │       ├── message-bubble.tsx      # User vs assistant variants + UrgencyBadge + recommendations
│   │       ├── composer.tsx            # Auto-grow Textarea + Send + Mic (Web Speech API)
│   │       ├── urgency-badge.tsx       # EMERGENCY/URGENT/ROUTINE colour-coded chip
│   │       ├── disclaimer-banner.tsx   # Required GSC safety copy
│   │       └── facility-list.tsx       # Geolocation prompt + 3 nearest hospitals + Maps deep-link
│   │
│   ├── components/
│   │   ├── ui/                        # shadcn/ui (auto-generated, 20+ components)
│   │   ├── layout/                    # Dashboard shell
│   │   │   ├── sidebar.tsx            # Collapsible, dark slate, role-based nav
│   │   │   ├── topbar.tsx             # Breadcrumb + role badge + user dropdown
│   │   │   ├── mobile-nav.tsx         # Sheet-based mobile sidebar
│   │   │   └── dashboard-shell.tsx    # Sidebar + topbar + content composition
│   │   ├── auth/                      # Login/register forms
│   │   ├── appointments/              # Book dialog + slot picker
│   │   └── shared/                    # Reusable across all roles
│   │       ├── page-header.tsx        # Title + description + action slot
│   │       ├── status-badge.tsx       # Color-coded for all statuses
│   │       ├── empty-state.tsx        # Icon + message for empty lists
│   │       ├── error-boundary.tsx     # React error boundary with retry
│   │       ├── loading-spinner.tsx    # Animated spinner (sm/md/lg)
│   │       └── responsive-table.tsx   # Horizontal scroll wrapper
│   │
│   ├── lib/
│   │   ├── api/                       # Axios API modules (1:1 with backend)
│   │   │   ├── client.ts              # Axios instance + JWT interceptor
│   │   │   ├── auth.ts                # login, register, getMe, refresh
│   │   │   ├── patients.ts            # CRUD + search + /me
│   │   │   ├── doctors.ts             # List + slots + schedule
│   │   │   ├── appointments.ts        # Book + cancel + reschedule + status
│   │   │   ├── consultations.ts       # Create + update SOAP + complete
│   │   │   ├── prescriptions.ts       # Create + dispense + patient history
│   │   │   ├── labs.ts                # Order + status + results + history
│   │   │   ├── billing.ts             # Invoices + payments + history
│   │   │   ├── beds.ts                # CRUD + admit/discharge/transfer
│   │   │   ├── admin.ts               # Staff + KPI dashboard
│   │   │   ├── superadmin.ts          # Hospitals + cross-hospital dashboard
│   │   │   ├── disease-tags.ts        # Phase 2 vocabulary CRUD + picker
│   │   │   ├── patient-tags.ts        # Phase 2 tag/untag patient
│   │   │   ├── cohorts.ts             # Phase 2 cohort breakdown
│   │   │   ├── training-jobs.ts       # Phase 2 list/create/cancel/apply
│   │   │   ├── risk-flags.ts          # Phase 2 patient risk flag list
│   │   │   ├── triage.ts              # Phase 3 — getLanguages + streamTriage (SSE) + getNearestFacilities
│   │   │   ├── clinical.ts            # Phase 3.5 — SOAP/ICD/discharge/drug-interactions
│   │   │   └── config.ts              # Feature flags
│   │   │
│   │   ├── hooks/                     # React Query hooks (per domain)
│   │   │   ├── use-appointments.ts    # useAppointments, useBookAppointment, useCancelAppointment
│   │   │   ├── use-doctors.ts         # useDoctors, useDoctorSlots
│   │   │   ├── use-patients.ts        # usePatients, usePatient, useMyPatientProfile
│   │   │   ├── use-consultations.ts   # useConsultation, useCreateConsultation, useUpdateConsultation, useCompleteConsultation
│   │   │   ├── use-prescriptions.ts   # usePatientPrescriptions
│   │   │   ├── use-labs.ts            # usePatientLabOrders
│   │   │   ├── use-billing.ts         # usePatientInvoices
│   │   │   ├── use-admin.ts           # useDashboardKPIs, useStaff, useCreateStaff
│   │   │   ├── use-beds.ts            # useBeds, useBedSummary, useAdmitPatient, useDischargePatient
│   │   │   ├── use-superadmin.ts      # useHospitals, useSuperAdminDashboard, useCreateHospital
│   │   │   ├── use-disease-tags.ts    # Phase 2 — vocabulary CRUD + picker
│   │   │   ├── use-patient-tags.ts    # Phase 2 — tag/untag patient
│   │   │   ├── use-cohort.ts          # Phase 2 — cohort breakdown
│   │   │   ├── use-training-jobs.ts   # Phase 2 — smart polling on active jobs (2-3s; off on terminal)
│   │   │   ├── use-risk-flags.ts      # Phase 2 — patient risk flag list
│   │   │   ├── use-triage.ts          # Phase 3 — useReducer state machine, session_id + language localStorage
│   │   │   ├── use-geolocation.ts     # Phase 3 — Web Geolocation w/ 1-hour TTL cache + manual fallback
│   │   │   ├── use-nearest-facilities.ts  # Phase 3 — React Query wrapper, 60s stale
│   │   │   ├── use-speech-recognition.ts  # Phase 3 — Web Speech API (incl. webkit prefix), BCP-47 locale
│   │   │   ├── use-clinical-ai.ts     # Phase 3.5 — SOAP/ICD/discharge mutations + debounced drug-interactions query
│   │   │   └── use-feature-flags.ts   # useFeatureFlags
│   │   │
│   │   ├── stores/
│   │   │   └── auth-store.ts          # Zustand: user, tokens, role, setAuth, logout
│   │   │
│   │   ├── validations/
│   │   │   └── auth.ts                # Zod schemas for login + register
│   │   │
│   │   ├── types/
│   │   │   └── index.ts               # All TypeScript interfaces (mirrors backend)
│   │   │
│   │   ├── constants/
│   │   │   ├── navigation.ts          # Role-based sidebar nav items
│   │   │   └── query-keys.ts          # Centralized React Query key factory
│   │   │
│   │   └── utils/
│   │       ├── cn.ts                  # clsx + tailwind-merge (shadcn default)
│   │       └── format.ts             # formatDate, formatTime, formatCurrency, formatFullName
│   │
│   ├── providers/
│   │   ├── query-provider.tsx         # TanStack Query client (30s stale, 5m GC)
│   │   └── auth-provider.tsx          # Hydrates auth state on mount
│   │
│   └── middleware.ts                  # Route protection (cookie-based redirect)
```

---

## Theming

All colors are controlled via CSS custom properties in **one file**: `src/app/globals.css`.

To re-theme the entire app, edit the HSL values under `:root`:

```css
:root {
  --primary: 174 90% 30%;       /* Change this one line to re-brand */
  --background: 210 20% 98%;
  --sidebar: 215 28% 17%;
  /* ... */
}
```

Every shadcn/ui component, Tailwind utility class, and custom component reads from these variables. Dark mode is supported via the `.dark` class (variables defined in `globals.css`).

**Current theme: Clinical Premium**
- Primary: Teal (#0D9488)
- Background: Soft off-white
- Sidebar: Dark slate
- Headings: DM Sans
- Body: Inter
- Radius: 10px (rounded-lg)

---

## Auth Architecture

```
Login → POST /auth/login → { access_token, refresh_token }
                              ↓
                    Zustand store (persisted to localStorage)
                              ↓
                    Cookie set (medflow-token) for middleware
                              ↓
                    Axios interceptor reads token for API calls
```

- **Zustand** stores auth state with `persist` middleware (syncs to `localStorage`)
- **Cookie** (`medflow-token`) enables Next.js middleware to redirect unauthenticated users server-side
- **Axios interceptor** attaches `Authorization: Bearer` on every request
- **Token refresh**: On 401, automatically calls `/auth/refresh` with deduplication (concurrent requests queue behind one refresh call)
- **Role routing**: `(dashboard)/layout.tsx` checks `role` and redirects if accessing another role's pages

---

## Key Pages

### Patient Dashboard (`/patient`)
- Stat cards: upcoming appointments, active prescriptions, pending labs, unpaid invoices
- Appointment list with "Book Appointment" dialog (2-step: doctor+date → slot picker → confirm)
- Cancel appointments with one click

### Doctor Consultation Workspace (`/doctor/consultation/[appointmentId]`)
The most complex page. Two-column layout, with Phase 3.5 AI assist woven through both columns:
- **Left**: 4-tab SOAP editor (Subjective/Objective/Assessment/Plan) with auto-save (500ms debounce), vitals form (6 fields), diagnosis + ICD-10
  - **"Summarise SOAP"** button in the SOAP card header → dialog with 2-3 sentence digest + key findings + differential diagnoses + Copy action
  - **"Suggest ICD-10"** button next to the diagnosis input → popover with top-3 codes (code + description + confidence%); Apply copies the chosen code to clipboard
  - **"Generate discharge summary"** button next to "Complete Consultation" → dialog with summary + meds + follow-up + red flags (red-coloured) + Copy as text
- **Right**: Prescription writer (dynamic drug rows), lab order form, patient history
  - **Drug-interaction panel** — auto-fires when ≥2 drugs are present; severity-coloured warnings (major=red, moderate=amber, minor=sky) with reference links + an explicit "absence ≠ safety" notice for unmatched drugs
- All AI features gated behind `useFeatureFlags().ai_clinical`

### Admin KPI Dashboard (`/admin`)
- 8 stat cards with live data from `/admin/dashboard` endpoint
- Revenue formatted as INR currency
- Bed occupancy shown as fraction with percentage

### Admin Bed Board (`/admin/beds`)
- Ward-level summary cards
- Color-coded bed grid: green=available, red=occupied, gray=maintenance, yellow=reserved
- Admit/discharge dialogs with patient + doctor selection

### Super Admin Cohorts (`/superadmin/cohorts`) — Phase 2
- Tag selector dropdown sourced from active disease vocabulary
- 4 KPI cards: total tagged patients, hospitals with data, eligible hospitals, FL training eligibility
- Recharts bar chart of patients-per-hospital with green/grey bars by eligibility threshold
- "Train federated model" button (disabled below threshold) opens launcher dialog with
  strategy (FedAvg/FedProx), rounds, local epochs, learning rate, batch size, auto-apply, **DP toggle + noise multiplier**
- On submit: 202 from API, immediate redirect to job detail page

### FL Training Job Detail (`/superadmin/training-jobs/[jobId]`) — Phase 2
- KPI strip: strategy/lr/batch, status badge + #rounds, final accuracy + loss, model version + path
- **Recharts line chart** of validation loss per round per hospital + global line (smart-polled at 2s while active)
- Cohort snapshot card: per-hospital row counts and eligibility at trigger time
- Cancel button (active jobs), **Apply Model** button (completed jobs without auto-apply)
- Error card surfaces `error_message` for failed jobs

### Doctor Patient Detail (`/doctor/patients/[id]`) — extended in Phase 2
- Side-by-side `TagManager` + `RiskFlagsCard` cards above the existing tabs
- TagManager: search input, shadcn Select picker (filtered by typed query), confidence radio + notes
- RiskFlagsCard: severity-coloured rows (low=emerald, medium=amber, high=orange, critical=red),
  score (model confidence), description, model_version + relative timestamp

### Triage Chatbot (`/triage`) — Phase 3, public + anonymous
- **No auth, no sidebar** — middleware allow-listed; minimal layout with brand header + 108 footer
- 6-language picker (en/hi/ta/te/bn/kn) with localStorage persistence
- Streaming chat over **SSE** (event types: `delta` / `final` / `error`); message bubbles update in-place as deltas arrive; pulse dot shows in-flight
- Severity-coloured `UrgencyBadge` (Emergency=red, Urgent=amber, Routine=emerald)
- Recommended-action card + follow-up question list per assistant turn
- **Voice input** via Web Speech API: BCP-47 locale switches with the language picker; mic button swaps to red animated-pulse `MicOff` while listening; live interim transcript shown below textarea
- **Geolocation prompt** appears once urgency lands → top-3 nearest hospitals with distance + ER badge + "Directions" button (Google Maps deep-link). Manual-fallback dropdown (Bangalore / Mumbai / Delhi) when permission is denied
- Coords forwarded on subsequent chat sends so analytics rows carry geo context
- Error banner with one-click **Retry** that resends the last user message
- "New conversation" button resets state and aborts any in-flight stream
- Mobile-first responsive; SSR-safe (no `localStorage` access during render)
- Open Graph + Twitter card meta + theme color (`#0d9488` teal) — URL previews well when shared
- Patient dashboard hosts a CTA card linking to `/triage` (gated behind `useFeatureFlags().ai_triage`)

---

## React Query Patterns

**Query key factory** (`lib/constants/query-keys.ts`):
```typescript
queryKeys.appointments.list({ page: 1 })  // ["appointments", "list", { page: 1 }]
queryKeys.doctors.slots(1, "2026-04-27")   // ["doctors", "slots", 1, "2026-04-27"]
```

**Mutation pattern**: Every mutation invalidates relevant query keys on success and shows a toast notification:
```typescript
useMutation({
  mutationFn: api.cancelAppointment,
  onSuccess: () => {
    toast.success("Appointment cancelled");
    queryClient.invalidateQueries({ queryKey: queryKeys.appointments.all });
  },
});
```

---

## Adding a New Page

1. Create the route file: `src/app/(dashboard)/<role>/<page>/page.tsx`
2. Mark it `"use client"` if it uses hooks
3. Import from existing `lib/hooks/` and `lib/api/` modules
4. Use `PageHeader` for the title, `StatusBadge` for statuses, `Skeleton` for loading
5. No need to touch routing — App Router handles it automatically

---

## Build & Deploy

```bash
# Development
npm run dev              # http://localhost:3000 (hot reload)

# Production build
npm run build            # Compiles all 24 routes
npm start                # Serve production build

# Lint
npm run lint             # ESLint check
```

**Build output**: 29 static pages + 3 dynamic (`[appointmentId]`, `[patientId]`, `[jobId]`); the public `/triage` route is static

---

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `NEXT_PUBLIC_API_URL` | `http://localhost:8000/api/v1` | Backend API base URL |
| `NEXT_PUBLIC_ENVIRONMENT` | `dev` | Environment identifier |
| `NEXT_PUBLIC_AUTH_MODE` | `jwt` | Auth mode (jwt / firebase) |

---

## Route Map (32 routes)

| Route | Role | Description |
|-------|------|-------------|
| `/login` | Public | Login page with demo credentials |
| `/register` | Public | Registration with role selection |
| `/triage` | **Public — no auth** | **Phase 3** — multilingual Gemini triage chatbot, voice input, nearest-facility routing |
| `/patient` | Patient | Dashboard: stats + appointments + triage CTA card |
| `/patient/appointments` | Patient | List + book + cancel |
| `/patient/doctors` | Patient | Find doctors |
| `/patient/prescriptions` | Patient | Drug lists with status |
| `/patient/labs` | Patient | Test results + critical flags |
| `/patient/billing` | Patient | Invoice table |
| `/patient/profile` | Patient | Personal + medical info |
| `/doctor` | Doctor | Today's queue + stat cards |
| `/doctor/appointments` | Doctor | Full list + status transitions |
| `/doctor/consultation/[id]` | Doctor | SOAP workspace + **Phase 3.5** clinical AI (summarise SOAP, suggest ICD-10, drug interactions, discharge summary) |
| `/doctor/patients` | Doctor | Search + patient table |
| `/doctor/patients/[id]` | Doctor | History tabs + **TagManager** + **RiskFlagsCard** |
| `/doctor/profile` | Doctor | Profile |
| `/doctor/schedule` | Doctor | Weekly schedule grid |
| `/admin` | Admin | KPI dashboard (8 metrics) |
| `/admin/appointments` | Admin | All appointments table |
| `/admin/patients` | Admin | Registry + register dialog |
| `/admin/doctors` | Admin | Doctor list |
| `/admin/staff` | Admin | Staff CRUD |
| `/admin/beds` | Admin | Bed board + admit/discharge |
| `/admin/billing` | Admin | Invoices + payments |
| `/admin/labs` | Admin | Lab workflow + results |
| `/superadmin` | Super Admin | Cross-hospital dashboard |
| `/superadmin/hospitals` | Super Admin | Hospital CRUD |
| `/superadmin/disease-tags` | Super Admin | **Phase 2** — vocabulary table + Create/Edit/Deactivate |
| `/superadmin/cohorts` | Super Admin | **Phase 2** — tag selector + Recharts breakdown + Train launcher |
| `/superadmin/training-jobs` | Super Admin | **Phase 2** — filterable jobs list with status badges |
| `/superadmin/training-jobs/[jobId]` | Super Admin | **Phase 2** — Recharts loss-per-round chart + Apply Model + Cancel |
