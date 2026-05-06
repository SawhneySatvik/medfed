"""
Seed script — creates default hospital, seed users, and sample demo data.

Idempotent: safe to run multiple times.

Usage:
    flask seed          (CLI command)
    python scripts/seed.py  (standalone)
"""

import sys
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


def run_seed():
    from app.extensions import bcrypt, db
    from app.models.admission import Admission
    from app.models.appointment import Appointment
    from app.models.bed import Bed
    from app.models.consultation import Consultation
    from app.models.disease_tag import DiseaseTag
    from app.models.doctor import Doctor, DoctorSchedule
    from app.models.hospital import Hospital
    from app.models.invoice import Invoice
    from app.models.patient import Patient
    from app.models.patient_tag import PatientTag
    from app.models.prescription import Prescription, PrescriptionItem
    from app.models.user import User

    print("Seeding database...")

    # 1. Default hospital — Bangalore (Hospital 1)
    hospital = Hospital.query.filter_by(id=1).first()
    if not hospital:
        hospital = Hospital(
            id=1,
            name="MedFlow General Hospital",
            address="123 Health Street",
            city="Bangalore",
            state="Karnataka",
            phone="+91-80-12345678",
            license_number="MF-DEV-001",
            latitude=12.9716,
            longitude=77.5946,
            specialties=["general", "cardio", "emergency", "ortho"],
            is_emergency_capable=True,
        )
        db.session.add(hospital)
        db.session.commit()
        print("  Created default hospital")
    else:
        # Backfill geo on existing rows so older seeds keep working.
        if hospital.latitude is None or hospital.longitude is None:
            hospital.latitude = 12.9716
            hospital.longitude = 77.5946
            hospital.specialties = ["general", "cardio", "emergency", "ortho"]
            hospital.is_emergency_capable = True
            db.session.commit()
            print("  Backfilled geo on default hospital")
        else:
            print("  Hospital already exists")

    # 2. Seed users
    seed_users = [
        {
            "email": "admin@medflow.dev",
            "password": "admin123",
            "first_name": "Admin",
            "last_name": "User",
            "role": "admin",
        },
        {
            "email": "doctor@medflow.dev",
            "password": "doctor123",
            "first_name": "Anil",
            "last_name": "Sharma",
            "role": "doctor",
        },
        {
            "email": "patient@medflow.dev",
            "password": "patient123",
            "first_name": "Priya",
            "last_name": "Patel",
            "role": "patient",
        },
    ]

    created_users = {}
    for u in seed_users:
        existing = User.query.filter_by(email=u["email"]).first()
        if not existing:
            user = User(
                email=u["email"],
                password_hash=bcrypt.generate_password_hash(u["password"]).decode("utf-8"),
                first_name=u["first_name"],
                last_name=u["last_name"],
                role=u["role"],
                hospital_id=1,
            )
            db.session.add(user)
            db.session.flush()
            created_users[u["role"]] = user
            print(f"  Created user: {u['email']} ({u['role']})")
        else:
            created_users[u["role"]] = existing
            print(f"  User already exists: {u['email']}")

    db.session.commit()

    # 3. Doctor profile
    doctor_user = created_users["doctor"]
    doctor = Doctor.query.filter_by(user_id=doctor_user.id).first()
    if not doctor:
        doctor = Doctor(
            user_id=doctor_user.id,
            hospital_id=1,
            specialization="General Medicine",
            department="Medicine",
            qualification="MBBS, MD",
            license_number="MCI-12345",
            consultation_fee=500.0,
        )
        db.session.add(doctor)
        db.session.flush()

        # Schedule: Mon-Fri, morning + evening
        for day in range(5):
            for start, end in [(time(9, 0), time(13, 0)), (time(14, 0), time(17, 0))]:
                db.session.add(DoctorSchedule(
                    doctor_id=doctor.id,
                    hospital_id=1,
                    day_of_week=day,
                    start_time=start,
                    end_time=end,
                    slot_duration_minutes=30,
                ))
        db.session.commit()
        print("  Created doctor profile with schedule")
    else:
        print("  Doctor profile already exists")

    # 4. Patient profile
    patient_user = created_users["patient"]
    patient = Patient.query.filter_by(user_id=patient_user.id).first()
    if not patient:
        patient = Patient(
            user_id=patient_user.id,
            hospital_id=1,
            uhid="MF-0001-0001",
            first_name="Priya",
            last_name="Patel",
            date_of_birth=date(1990, 5, 15),
            gender="female",
            blood_group="B+",
            phone="+91-9876543210",
            email="patient@medflow.dev",
            allergies=["Penicillin"],
            medical_history={"conditions": ["Mild asthma"], "notes": "Well controlled"},
        )
        db.session.add(patient)
        db.session.commit()
        print("  Created patient profile")
    else:
        print("  Patient profile already exists")

    # 5. Sample appointment (tomorrow)
    tomorrow = date.today() + timedelta(days=1)
    appt = Appointment.query.filter_by(
        patient_id=patient.id, doctor_id=doctor.id, scheduled_date=tomorrow
    ).first()
    if not appt:
        appt = Appointment(
            patient_id=patient.id,
            doctor_id=doctor.id,
            hospital_id=1,
            scheduled_date=tomorrow,
            slot_start=time(9, 0),
            slot_end=time(9, 30),
            status="scheduled",
            appointment_type="opd",
            reason="Routine check-up",
        )
        db.session.add(appt)
        db.session.commit()
        print(f"  Created appointment for {tomorrow}")
    else:
        print("  Appointment already exists")

    # 6. Beds (5 General, 3 Semi-Private, 2 ICU)
    if Bed.query.filter_by(hospital_id=1).count() == 0:
        beds = []
        for i in range(1, 6):
            beds.append(Bed(hospital_id=1, ward_name="General Ward", bed_number=f"GW-{i:02d}", bed_type="general"))
        for i in range(1, 4):
            beds.append(Bed(hospital_id=1, ward_name="Semi-Private", bed_number=f"SP-{i:02d}", bed_type="semi_private"))
        for i in range(1, 3):
            beds.append(Bed(hospital_id=1, ward_name="ICU", bed_number=f"ICU-{i:02d}", bed_type="icu"))
        db.session.add_all(beds)
        db.session.commit()
        print("  Created 10 beds (5 General, 3 Semi-Private, 2 ICU)")
    else:
        print("  Beds already exist")

    # 7. Sample consultation with SOAP (for a past appointment)
    past_appt = Appointment.query.filter_by(status="completed", hospital_id=1).first()
    if not past_appt:
        past_appt = Appointment(
            patient_id=patient.id,
            doctor_id=doctor.id,
            hospital_id=1,
            scheduled_date=date.today() - timedelta(days=3),
            slot_start=time(10, 0),
            slot_end=time(10, 30),
            status="completed",
            appointment_type="opd",
            reason="Headache and fever",
        )
        db.session.add(past_appt)
        db.session.flush()

        consultation = Consultation(
            appointment_id=past_appt.id,
            patient_id=patient.id,
            doctor_id=doctor.id,
            hospital_id=1,
            subjective="Patient reports persistent headache for 3 days with mild fever",
            objective="BP 130/85, Temperature 99.2F, mild tenderness in temporal region",
            assessment="Tension-type headache with viral fever",
            plan="Prescribe analgesics, antipyretics. Follow up in 1 week.",
            diagnosis="Tension-type headache",
            icd10_codes=[{"code": "G44.2", "description": "Tension-type headache"}],
            vitals={"bp_systolic": 130, "bp_diastolic": 85, "pulse": 78, "temperature": 99.2, "spo2": 98},
            status="completed",
        )
        db.session.add(consultation)
        db.session.flush()

        # Prescription
        rx = Prescription(
            consultation_id=consultation.id,
            patient_id=patient.id,
            doctor_id=doctor.id,
            hospital_id=1,
            status="active",
        )
        db.session.add(rx)
        db.session.flush()
        db.session.add_all([
            PrescriptionItem(prescription_id=rx.id, drug_name="Paracetamol", dosage="500mg", frequency="TID", duration="5 days", route="oral", instructions="After food"),
            PrescriptionItem(prescription_id=rx.id, drug_name="Ibuprofen", dosage="400mg", frequency="BD", duration="3 days", route="oral", instructions="After food"),
        ])

        # Invoice
        invoice = Invoice(
            invoice_number="INV-1-SEED-0001",
            hospital_id=1,
            patient_id=patient.id,
            appointment_id=past_appt.id,
            line_items=[
                {"description": "OPD Consultation - General Medicine", "amount": 500.0, "quantity": 1},
            ],
            subtotal=500.0,
            total=500.0,
            paid_amount=500.0,
            status="paid",
            payment_method="cash",
            paid_at=datetime.now(timezone.utc),
        )
        db.session.add(invoice)
        db.session.commit()
        print("  Created sample consultation, prescription, and invoice")
    else:
        print("  Sample consultation already exists")

    # ── Super Admin + Multi-Hospital (for FL demo) ──

    # Super admin user (not scoped to any hospital)
    sa_user = User.query.filter_by(email="superadmin@medflow.dev").first()
    if not sa_user:
        sa_user = User(
            email="superadmin@medflow.dev",
            password_hash=bcrypt.generate_password_hash("superadmin123").decode("utf-8"),
            first_name="Super",
            last_name="Admin",
            role="super_admin",
            hospital_id=None,
        )
        db.session.add(sa_user)
        db.session.commit()
        print("  Created super admin: superadmin@medflow.dev")
    else:
        print("  Super admin already exists")

    # Additional hospitals for FL demo + Phase 3 triage facility routing
    extra_hospitals = [
        {
            "id": 2,
            "name": "City Care Hospital",
            "city": "Bangalore",
            "state": "Karnataka",
            "license_number": "MF-DEV-002",
            # ~6km north of Hospital 1 — both serve the same metro area.
            "latitude": 13.0359,
            "longitude": 77.5970,
            "specialties": ["general", "pediatrics", "obg", "emergency"],
            "is_emergency_capable": True,
        },
        {
            "id": 3,
            "name": "Sunrise Medical Center",
            "city": "Mumbai",
            "state": "Maharashtra",
            "license_number": "MF-DEV-003",
            "latitude": 19.0760,
            "longitude": 72.8777,
            "specialties": ["general", "cardio", "ortho"],
            "is_emergency_capable": False,
        },
    ]

    for h_data in extra_hospitals:
        h = Hospital.query.filter_by(id=h_data["id"]).first()
        if not h:
            h = Hospital(**h_data, address=f"{h_data['name']} Campus", phone="+91-00-00000000")
            db.session.add(h)
            db.session.flush()
        elif h.latitude is None or h.longitude is None:
            # Backfill geo on existing rows.
            h.latitude = h_data["latitude"]
            h.longitude = h_data["longitude"]
            h.specialties = h_data["specialties"]
            h.is_emergency_capable = h_data["is_emergency_capable"]
            db.session.flush()
            print(f"  Backfilled geo on {h_data['name']}")
            continue

            hid = h_data["id"]
            suffix = hid

            # Admin for this hospital
            adm = User(
                email=f"admin{suffix}@medflow.dev",
                password_hash=bcrypt.generate_password_hash("admin123").decode("utf-8"),
                first_name=f"Admin{suffix}",
                last_name="User",
                role="admin",
                hospital_id=hid,
            )
            db.session.add(adm)

            # Doctor for this hospital
            doc_user = User(
                email=f"doctor{suffix}@medflow.dev",
                password_hash=bcrypt.generate_password_hash("doctor123").decode("utf-8"),
                first_name=f"Dr. Ravi" if hid == 2 else "Dr. Meena",
                last_name="Kumar" if hid == 2 else "Iyer",
                role="doctor",
                hospital_id=hid,
            )
            db.session.add(doc_user)
            db.session.flush()

            doc = Doctor(
                user_id=doc_user.id,
                hospital_id=hid,
                specialization="Cardiology" if hid == 2 else "Pediatrics",
                department="Medicine",
                qualification="MBBS, MD",
                license_number=f"MCI-{hid}0000",
                consultation_fee=600.0 if hid == 2 else 450.0,
            )
            db.session.add(doc)
            db.session.flush()

            for day in range(5):
                db.session.add(DoctorSchedule(
                    doctor_id=doc.id, hospital_id=hid,
                    day_of_week=day, start_time=time(9, 0),
                    end_time=time(13, 0), slot_duration_minutes=30,
                ))

            # Patient for this hospital
            pat_user = User(
                email=f"patient{suffix}@medflow.dev",
                password_hash=bcrypt.generate_password_hash("patient123").decode("utf-8"),
                first_name="Rahul" if hid == 2 else "Anita",
                last_name="Verma" if hid == 2 else "Nair",
                role="patient",
                hospital_id=hid,
            )
            db.session.add(pat_user)
            db.session.flush()

            pat = Patient(
                user_id=pat_user.id,
                hospital_id=hid,
                uhid=f"MF-{hid:04d}-0001",
                first_name=pat_user.first_name,
                last_name=pat_user.last_name,
                date_of_birth=date(1988, 3, 20) if hid == 2 else date(1995, 8, 10),
                gender="male" if hid == 2 else "female",
                blood_group="A+" if hid == 2 else "O-",
                email=pat_user.email,
            )
            db.session.add(pat)

            # Beds for this hospital
            for i in range(1, 4):
                db.session.add(Bed(hospital_id=hid, ward_name="General Ward", bed_number=f"GW-{i:02d}", bed_type="general"))
            db.session.add(Bed(hospital_id=hid, ward_name="ICU", bed_number="ICU-01", bed_type="icu"))

            db.session.commit()
            print(f"  Created {h_data['name']} with admin/doctor/patient/beds")
        else:
            print(f"  {h_data['name']} already exists")

    # ── Disease tag vocabulary (Phase 2 FL) ──────────────────
    default_tags = [
        ("diabetes_t2", "Type 2 Diabetes", "metabolic", "E11"),
        ("diabetes_t1", "Type 1 Diabetes", "metabolic", "E10"),
        ("hypertension", "Hypertension", "cardio", "I10"),
        ("ihd", "Ischemic Heart Disease", "cardio", "I25"),
        ("mi_history", "Prior Myocardial Infarction", "cardio", "I25.2"),
        ("stroke_history", "Prior Stroke", "neuro", "I69"),
        ("copd", "Chronic Obstructive Pulmonary Disease", "respiratory", "J44"),
        ("asthma", "Asthma", "respiratory", "J45"),
        ("ckd", "Chronic Kidney Disease", "renal", "N18"),
        ("obesity", "Obesity", "metabolic", "E66"),
    ]
    sa_user = User.query.filter_by(email="superadmin@medflow.dev").first()
    sa_id = sa_user.id if sa_user else None
    tags_created = 0
    for slug, display_name, category, icd in default_tags:
        if not DiseaseTag.query.filter_by(slug=slug).first():
            db.session.add(
                DiseaseTag(
                    slug=slug,
                    display_name=display_name,
                    category=category,
                    icd10_hint=icd,
                    created_by_user_id=sa_id,
                )
            )
            tags_created += 1
    if tags_created:
        db.session.commit()
        print(f"  Created {tags_created} disease tags")
    else:
        print("  Disease tag vocabulary already seeded")

    # ── Demo cohorts (Phase 2B) ──────────────────────────────
    # Spread tagged patients across the 3 seed hospitals so the cohort page
    # has meaningful bars on first run. Only fires when no patient_tags
    # exist yet — re-running is a no-op.
    from app.fl.synthetic import bootstrap_for_patient_tag

    if PatientTag.query.count() == 0:
        cohort_tags = {
            slug: DiseaseTag.query.filter_by(slug=slug).first()
            for slug in ("diabetes_t2", "hypertension", "copd", "asthma", "ckd")
        }
        # tag_slug -> per-hospital target counts (chosen so diabetes_t2 and
        # hypertension cross the eligibility threshold of 5/hospital, while
        # copd has uneven coverage and ckd stays below threshold somewhere).
        cohort_plan = {
            "diabetes_t2": {1: 8, 2: 7, 3: 6},
            "hypertension": {1: 6, 2: 5, 3: 5},
            "copd": {1: 5, 2: 6, 3: 2},
            "asthma": {1: 4, 2: 5, 3: 4},
            "ckd": {1: 5, 2: 3, 3: 2},
        }

        first_names = ["Asha", "Karan", "Ravi", "Pooja", "Vikram", "Sara", "Rohit", "Maya", "Arun", "Neha"]
        last_names = ["Patel", "Sharma", "Singh", "Khan", "Reddy", "Bose", "Joshi", "Iyer", "Nair", "Pillai"]

        cohort_patients_created = 0
        cohort_tags_applied = 0

        for slug, by_h in cohort_plan.items():
            tag = cohort_tags.get(slug)
            if tag is None:
                continue
            for hid, target in by_h.items():
                # Look up the hospital's doctor for the audit trail.
                hospital_doc = (
                    Doctor.query.filter_by(hospital_id=hid).first()
                )
                next_seq_row = (
                    Patient.query.filter_by(hospital_id=hid)
                    .order_by(Patient.id.desc())
                    .first()
                )
                next_seq = 1
                if next_seq_row and next_seq_row.uhid.startswith("MF-"):
                    try:
                        next_seq = int(next_seq_row.uhid.split("-")[-1]) + 1
                    except ValueError:
                        next_seq = 1

                for i in range(target):
                    fn = first_names[(hid * 3 + i) % len(first_names)]
                    ln = last_names[(hid * 5 + i) % len(last_names)]
                    patient = Patient(
                        hospital_id=hid,
                        uhid=f"MF-{hid:04d}-{next_seq + i:04d}",
                        first_name=fn,
                        last_name=ln,
                        date_of_birth=date(1970 + (i % 30), 1 + (i % 12), 1 + (i % 28)),
                        gender="male" if i % 2 == 0 else "female",
                    )
                    db.session.add(patient)
                    db.session.flush()
                    db.session.add(
                        PatientTag(
                            patient_id=patient.id,
                            disease_tag_id=tag.id,
                            hospital_id=hid,
                            tagged_by_doctor_id=hospital_doc.id if hospital_doc else None,
                            confidence="confirmed",
                        )
                    )
                    cohort_patients_created += 1
                    cohort_tags_applied += 1

        db.session.commit()
        print(
            f"  Created {cohort_patients_created} demo patients across 3 hospitals "
            f"with {cohort_tags_applied} tag applications"
        )
    else:
        print("  Cohort demo data already present")

    # ── Synthetic FL features (Phase 2C) ─────────────────────
    # Walk every active patient_tag and ensure a deterministic synthetic
    # payload exists on the patient — used by the FL trainer in 2D.
    rows = (
        db.session.query(PatientTag, DiseaseTag, Patient)
        .join(DiseaseTag, PatientTag.disease_tag_id == DiseaseTag.id)
        .join(Patient, PatientTag.patient_id == Patient.id)
        .filter(PatientTag.is_active.is_(True))
        .all()
    )
    bootstrapped = 0
    skipped = 0
    for _pt, tag, patient in rows:
        existing = (patient.medical_history or {}).get("fl_synthetic", {})
        if isinstance(existing, dict) and tag.slug in existing:
            skipped += 1
            continue
        bootstrap_for_patient_tag(patient, tag)
        bootstrapped += 1
    if bootstrapped:
        db.session.commit()
        print(f"  Generated synthetic FL features for {bootstrapped} patient_tag rows")
    else:
        print(f"  Synthetic FL features already present ({skipped} rows)")

    # ── Drug interaction rules (Phase 3.5B) ─────────────────────
    # 30 high-impact pairs covering anticoagulants, antiplatelets,
    # MAOIs/SSRIs, statins, NSAIDs, QT-prolongers, and common
    # primary-care concerns. Stored canonically with drug_a < drug_b.
    from app.models.drug_interaction_rule import DrugInteractionRule

    NLM = "https://www.nlm.nih.gov/medlineplus/druginteractions.html"
    drug_rules = [
        # ── Major (life-threatening if combined) ─────────────────
        ("ibuprofen", "warfarin", "major", "Increased bleeding risk: NSAIDs add antiplatelet effect to warfarin's anticoagulation. Consider acetaminophen.", NLM),
        ("aspirin", "warfarin", "major", "Combined antiplatelet + anticoagulant — major GI/intracranial bleed risk. Use only with strict INR monitoring.", NLM),
        ("clopidogrel", "warfarin", "major", "Dual antithrombotic therapy with very high bleeding risk; restrict to time-limited indications.", NLM),
        ("linezolid", "sertraline", "major", "Risk of serotonin syndrome — both increase serotonergic activity. Avoid combination.", NLM),
        ("linezolid", "fluoxetine", "major", "Serotonin syndrome risk; require 14-day washout from fluoxetine before linezolid.", NLM),
        ("phenelzine", "sertraline", "major", "MAOI + SSRI combination causes serotonin syndrome. Contraindicated.", NLM),
        ("tramadol", "phenelzine", "major", "Serotonin syndrome + seizure risk with MAOI + tramadol. Contraindicated.", NLM),
        ("simvastatin", "clarithromycin", "major", "Clarithromycin (CYP3A4 inhibitor) raises simvastatin levels → rhabdomyolysis risk. Hold statin.", NLM),
        ("atorvastatin", "clarithromycin", "major", "Increased atorvastatin exposure with risk of rhabdomyolysis; avoid or reduce dose.", NLM),
        ("amiodarone", "ciprofloxacin", "major", "Additive QT prolongation; risk of torsades de pointes. Avoid combination.", NLM),
        ("methotrexate", "trimethoprim", "major", "Trimethoprim potentiates methotrexate toxicity (pancytopenia). Avoid.", NLM),
        ("metformin", "iohexol", "major", "IV contrast can precipitate lactic acidosis in patients on metformin; hold metformin around contrast use.", NLM),

        # ── Moderate (caution + monitoring) ──────────────────────
        ("aspirin", "ibuprofen", "moderate", "Ibuprofen blocks aspirin's antiplatelet effect; if both needed, take aspirin ≥2 hours before ibuprofen.", NLM),
        ("amlodipine", "simvastatin", "moderate", "Amlodipine raises simvastatin AUC; cap simvastatin at 20 mg/day.", NLM),
        ("ciprofloxacin", "warfarin", "moderate", "Ciprofloxacin can potentiate warfarin (INR rise); monitor INR closely.", NLM),
        ("digoxin", "amiodarone", "moderate", "Amiodarone roughly doubles digoxin levels; halve digoxin dose and monitor.", NLM),
        ("digoxin", "furosemide", "moderate", "Loop-diuretic-induced hypokalaemia increases digoxin toxicity risk; monitor electrolytes.", NLM),
        ("lisinopril", "potassium chloride", "moderate", "ACE inhibitors retain potassium; supplemental KCl can cause hyperkalaemia.", NLM),
        ("lisinopril", "spironolactone", "moderate", "Combined potassium-sparing effect; monitor K+ and renal function.", NLM),
        ("metoprolol", "verapamil", "moderate", "Both reduce AV conduction; bradycardia and heart block risk.", NLM),
        ("clarithromycin", "warfarin", "moderate", "Clarithromycin potentiates warfarin; monitor INR, consider dose reduction.", NLM),
        ("fluconazole", "warfarin", "moderate", "Azoles inhibit warfarin metabolism; INR may rise sharply within 3-5 days.", NLM),
        ("paracetamol", "warfarin", "moderate", "Sustained acetaminophen >2 g/day can elevate INR; monitor with chronic use.", NLM),
        ("sertraline", "tramadol", "moderate", "Additive serotonergic activity; watch for serotonin syndrome signs.", NLM),
        ("ondansetron", "amiodarone", "moderate", "QT prolongation risk; obtain baseline ECG.", NLM),

        # ── Minor (rarely clinically significant) ────────────────
        ("ciprofloxacin", "ferrous sulfate", "minor", "Iron reduces fluoroquinolone absorption; separate doses by ≥2 hours.", NLM),
        ("levothyroxine", "calcium carbonate", "minor", "Calcium reduces levothyroxine absorption; take 4 hours apart.", NLM),
        ("levothyroxine", "ferrous sulfate", "minor", "Iron reduces levothyroxine absorption; separate by 4 hours.", NLM),
        ("doxycycline", "calcium carbonate", "minor", "Calcium chelates doxycycline, reducing absorption; separate by 2 hours.", NLM),
        ("metformin", "alcohol", "minor", "Heavy alcohol use raises lactic-acidosis risk on metformin; counsel moderation.", NLM),
    ]

    rules_added = 0
    for a, b, severity, description, ref in drug_rules:
        # Canonicalise pair: drug_a < drug_b lexicographically.
        if a > b:
            a, b = b, a
        existing = DrugInteractionRule.query.filter_by(drug_a=a, drug_b=b).first()
        if not existing:
            db.session.add(
                DrugInteractionRule(
                    drug_a=a, drug_b=b, severity=severity,
                    description=description, references_url=ref,
                )
            )
            rules_added += 1
    if rules_added:
        db.session.commit()
        print(f"  Created {rules_added} drug interaction rules")
    else:
        print("  Drug interaction rules already seeded")

    print("\nSeed complete. Ready for demo!")
    print("  Login: superadmin@medflow.dev / superadmin123  (Super Admin)")
    print("  Login: admin@medflow.dev / admin123             (Hospital 1 Admin)")
    print("  Login: doctor@medflow.dev / doctor123           (Hospital 1 Doctor)")
    print("  Login: patient@medflow.dev / patient123         (Hospital 1 Patient)")
    print("  Login: admin2@medflow.dev / admin123            (Hospital 2 Admin)")
    print("  Login: admin3@medflow.dev / admin123            (Hospital 3 Admin)")


if __name__ == "__main__":
    from app import create_app

    app = create_app()
    with app.app_context():
        run_seed()
