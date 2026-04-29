"""Cohort service — aggregates active patient_tags per hospital for FL.

A tag's cohort is "eligible for FL training" when at least
`MIN_HOSPITALS_FOR_FL` hospitals each have at least
`MIN_PATIENTS_PER_HOSPITAL` actively-tagged patients. The thresholds are
deliberately small so demos work with seeded data; sub-phase 2D will let
super admins override them per training job.
"""

from flask import abort
from sqlalchemy import func

from app.extensions import db
from app.models.disease_tag import DiseaseTag
from app.models.hospital import Hospital
from app.models.patient_tag import PatientTag

MIN_PATIENTS_PER_HOSPITAL = 5
MIN_HOSPITALS_FOR_FL = 2


def get_cohort_breakdown(disease_tag_id, min_patients=MIN_PATIENTS_PER_HOSPITAL):
    """Return cohort statistics for a disease tag, broken down by hospital.

    Includes hospitals with zero tagged patients so the UI can show the
    full tenant landscape and highlight which sites still need data.
    """
    tag = db.session.get(DiseaseTag, disease_tag_id)
    if tag is None:
        abort(404, description="Disease tag not found")

    counts_by_hospital = dict(
        db.session.query(PatientTag.hospital_id, func.count(PatientTag.id))
        .filter(
            PatientTag.disease_tag_id == disease_tag_id,
            PatientTag.is_active.is_(True),
        )
        .group_by(PatientTag.hospital_id)
        .all()
    )

    hospitals = (
        Hospital.query.filter_by(is_active=True).order_by(Hospital.id.asc()).all()
    )

    rows = []
    eligible_hospitals = 0
    hospitals_with_data = 0
    total = 0
    for hospital in hospitals:
        count = int(counts_by_hospital.get(hospital.id, 0))
        is_eligible = count >= min_patients
        rows.append(
            {
                "hospital_id": hospital.id,
                "hospital_name": hospital.name,
                "patient_count": count,
                "eligible": is_eligible,
            }
        )
        if count > 0:
            hospitals_with_data += 1
        if is_eligible:
            eligible_hospitals += 1
        total += count

    return {
        "disease_tag_id": tag.id,
        "disease_tag_slug": tag.slug,
        "disease_tag_display_name": tag.display_name,
        "total_patients": total,
        "hospitals_with_data": hospitals_with_data,
        "eligible_hospitals": eligible_hospitals,
        "eligible_for_training": eligible_hospitals >= MIN_HOSPITALS_FOR_FL,
        "min_patients_per_hospital": min_patients,
        "by_hospital": rows,
    }
