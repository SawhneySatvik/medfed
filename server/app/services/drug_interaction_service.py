"""Pairwise drug-interaction lookup against the curated rules table.

Public entry point: :func:`check_interactions(drug_names)` returns a
dict shaped to match :class:`DrugInteractionsResponseSchema`:

    {
      "items": [{drug_a, drug_b, severity, description, references_url}, ...],
      "unmatched_drugs": ["..."],   # names with no rule and no other matches
    }

`unmatched_drugs` lets the UI flag inputs we couldn't reason about so
the doctor isn't given false reassurance. A drug missing from the rules
table doesn't mean "safe" — it means "not in our curated list".
"""

from __future__ import annotations

import re
from itertools import combinations
from typing import Dict, Iterable, List, Set

from app.models.drug_interaction_rule import DrugInteractionRule

SEVERITY_RANK = {"major": 0, "moderate": 1, "minor": 2}


def _normalise(name: str) -> str:
    """Lowercase + strip + collapse whitespace + drop dose annotations.

    Examples:
      "Warfarin"           → "warfarin"
      "ibuprofen 400mg"    → "ibuprofen"
      "  Aspirin "         → "aspirin"
    """
    if not name:
        return ""
    cleaned = name.strip().lower()
    # Strip a trailing dose (digits + unit), e.g. "drug 400mg" or "drug 5 mg".
    cleaned = re.sub(r"\b\d+(\.\d+)?\s*(mg|g|mcg|µg|ml|iu|units?)\b.*$", "", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


def _ordered_pair(a: str, b: str) -> tuple[str, str]:
    return (a, b) if a < b else (b, a)


def check_interactions(drug_names: Iterable[str]) -> Dict[str, list]:
    """All-pairs lookup against the rules table.

    The set of normalised inputs is checked against
    :class:`DrugInteractionRule` rows; matches are returned sorted by
    severity (major → minor). Any input drug that did not appear in
    *any* matched rule is reported in ``unmatched_drugs`` — empirically
    safer than silently dropping unfamiliar drugs.
    """
    raw = [n for n in drug_names if n and n.strip()]
    normalised = sorted({_normalise(n) for n in raw if _normalise(n)})

    if len(normalised) < 2:
        return {"items": [], "unmatched_drugs": normalised}

    pairs: List[tuple[str, str]] = [
        _ordered_pair(a, b) for a, b in combinations(normalised, 2)
    ]
    pair_set = {pair for pair in pairs}

    rules = (
        DrugInteractionRule.query.filter(
            DrugInteractionRule.drug_a.in_(normalised),
            DrugInteractionRule.drug_b.in_(normalised),
        ).all()
    )

    matched_items = []
    matched_drugs: Set[str] = set()
    for rule in rules:
        if (rule.drug_a, rule.drug_b) in pair_set:
            matched_items.append(
                {
                    "drug_a": rule.drug_a,
                    "drug_b": rule.drug_b,
                    "severity": rule.severity,
                    "description": rule.description,
                    "references_url": rule.references_url,
                }
            )
            matched_drugs.add(rule.drug_a)
            matched_drugs.add(rule.drug_b)

    matched_items.sort(key=lambda r: SEVERITY_RANK.get(r["severity"], 99))
    unmatched = sorted(set(normalised) - matched_drugs)
    return {"items": matched_items, "unmatched_drugs": unmatched}
