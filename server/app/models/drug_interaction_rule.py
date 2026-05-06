"""DrugInteractionRule — curated pairwise interaction rules.

Phase 3.5B uses a small hand-maintained table instead of a live
pharmacology API for two reasons:

1. **Safety** — every rule has an explicit description + references_url
   so the doctor can see the source. Live API output is opaque.
2. **Reliability** — RxNav's interaction-list endpoint was deprecated
   by NLM in 2024. The seeded rules cover the highest-impact pairs in
   primary-care prescribing; the upgrade path (full RxNorm download or
   commercial API) is a Phase 4+ exercise.

Rows are global (no `hospital_id`). Slugs are stored as lowercased
canonical names (e.g. ``"warfarin"``, ``"ibuprofen"``); the service
normalises user input the same way before lookup. Pairs are stored
once with ``drug_a < drug_b`` lexicographically so we can query
either direction with a single index.
"""

import sqlalchemy as sa

from app.extensions import db
from app.models.base import TimestampMixin


class DrugInteractionRule(db.Model, TimestampMixin):
    __tablename__ = "drug_interaction_rules"

    id = sa.Column(sa.Integer, primary_key=True)
    drug_a = sa.Column(sa.String(80), nullable=False)
    drug_b = sa.Column(sa.String(80), nullable=False)
    severity = sa.Column(sa.String(10), nullable=False)  # major | moderate | minor
    description = sa.Column(sa.Text, nullable=False)
    references_url = sa.Column(sa.String(255), nullable=True)

    __table_args__ = (
        sa.UniqueConstraint("drug_a", "drug_b", name="uq_drug_pair"),
        sa.Index("ix_drug_pair_lookup", "drug_a", "drug_b"),
    )

    def __repr__(self):
        return f"<DrugInteractionRule {self.drug_a}+{self.drug_b}={self.severity}>"
