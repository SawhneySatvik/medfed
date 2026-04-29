"""DiseaseTag service — vocabulary CRUD, owned by super_admin."""

from flask import abort
from sqlalchemy import func, or_

from app.extensions import db
from app.models.disease_tag import DiseaseTag
from app.models.patient_tag import PatientTag
from app.utils.pagination import paginate


def _enrich_with_counts(tags):
    """Attach patient_count (active patient_tags) to each DiseaseTag instance."""
    if not tags:
        return tags
    ids = [t.id for t in tags]
    counts = dict(
        db.session.query(PatientTag.disease_tag_id, func.count(PatientTag.id))
        .filter(PatientTag.disease_tag_id.in_(ids), PatientTag.is_active.is_(True))
        .group_by(PatientTag.disease_tag_id)
        .all()
    )
    for t in tags:
        t.patient_count = int(counts.get(t.id, 0))
    return tags


def list_disease_tags(q=None, category=None, is_active=None, page=1, per_page=50):
    query = DiseaseTag.query
    if q:
        like = f"%{q}%"
        query = query.filter(
            or_(DiseaseTag.slug.ilike(like), DiseaseTag.display_name.ilike(like))
        )
    if category:
        query = query.filter(DiseaseTag.category == category)
    if is_active is not None:
        query = query.filter(DiseaseTag.is_active.is_(is_active))
    query = query.order_by(DiseaseTag.display_name.asc())
    result = paginate(query, page, per_page)
    _enrich_with_counts(result["items"])
    return result


def list_active_for_picker(q=None):
    """Lightweight list for the doctor tag-picker autocomplete."""
    query = DiseaseTag.query.filter(DiseaseTag.is_active.is_(True))
    if q:
        like = f"%{q}%"
        query = query.filter(
            or_(DiseaseTag.slug.ilike(like), DiseaseTag.display_name.ilike(like))
        )
    return query.order_by(DiseaseTag.display_name.asc()).limit(50).all()


def get_disease_tag(tag_id):
    return DiseaseTag.query.get_or_404(tag_id, description="Disease tag not found")


def create_disease_tag(data, created_by_user_id):
    existing = DiseaseTag.query.filter_by(slug=data["slug"]).first()
    if existing:
        abort(409, description=f"Disease tag with slug '{data['slug']}' already exists")
    tag = DiseaseTag(created_by_user_id=created_by_user_id, **data)
    db.session.add(tag)
    db.session.commit()
    tag.patient_count = 0
    return tag


def update_disease_tag(tag_id, data):
    tag = get_disease_tag(tag_id)
    for key, value in data.items():
        setattr(tag, key, value)
    db.session.commit()
    _enrich_with_counts([tag])
    return tag


def soft_delete_disease_tag(tag_id):
    """Soft delete by flipping is_active=False. Existing patient_tags are not touched."""
    tag = get_disease_tag(tag_id)
    tag.is_active = False
    db.session.commit()
    return tag
