"""Nearest-facilities haversine + endpoint tests (Phase 3D)."""

import pytest

from app.extensions import db
from app.models.hospital import Hospital
from app.services import triage_service


# ── Pure haversine ────────────────────────────────────────────────────


def test_haversine_zero_distance_for_same_point():
    assert triage_service.haversine_km(12.97, 77.59, 12.97, 77.59) == pytest.approx(0.0, abs=1e-6)


def test_haversine_bangalore_to_mumbai_roughly_840km():
    # Bangalore (12.9716, 77.5946) → Mumbai (19.0760, 72.8777). The
    # great-circle distance is ~840 km — assert a generous window so we
    # don't fail on tiny refactors.
    d = triage_service.haversine_km(12.9716, 77.5946, 19.0760, 72.8777)
    assert 820 <= d <= 860


def test_haversine_is_symmetric():
    a = triage_service.haversine_km(12.97, 77.59, 19.07, 72.87)
    b = triage_service.haversine_km(19.07, 72.87, 12.97, 77.59)
    assert a == pytest.approx(b, rel=1e-9)


# ── Service ────────────────────────────────────────────────────────────


@pytest.fixture
def world_with_hospitals(app):
    """Seed 4 hospitals: 3 with geo, 1 without; one not emergency-capable.

    The conftest fixture pre-creates Hospital id=1 with no coordinates.
    Update it in place to a known location and add fresh rows for the
    remaining test hospitals.
    """
    with app.app_context():
        h1 = Hospital.query.get(1)
        h1.name = "H1 Bangalore"
        h1.city = "Bangalore"
        h1.latitude = 12.9716
        h1.longitude = 77.5946
        h1.specialties = ["general", "cardio", "emergency"]
        h1.is_emergency_capable = True
        rows = [
            Hospital(
                id=2, name="H2 Bangalore North", city="Bangalore", license_number="H2",
                latitude=13.0359, longitude=77.5970,
                specialties=["pediatrics", "emergency"],
                is_emergency_capable=True, is_active=True,
            ),
            Hospital(
                id=3, name="H3 Mumbai", city="Mumbai", license_number="H3",
                latitude=19.0760, longitude=72.8777,
                specialties=["cardio", "ortho"],
                is_emergency_capable=False, is_active=True,
            ),
            Hospital(
                id=4, name="H4 Unmapped", city="Delhi", license_number="H4",
                latitude=None, longitude=None,
                specialties=["general"],
                is_emergency_capable=True, is_active=True,
            ),
        ]
        db.session.add_all(rows)
        db.session.commit()
        yield


def test_nearest_returns_3_sorted(world_with_hospitals, app):
    with app.app_context():
        rows = triage_service.nearest_hospitals(
            latitude=12.97, longitude=77.59, urgency="ROUTINE", limit=3
        )
    assert [r["hospital_id"] for r in rows] == [1, 2, 3]
    assert rows[0]["distance_km"] < rows[1]["distance_km"] < rows[2]["distance_km"]
    assert rows[0]["distance_km"] < 5  # H1 is essentially co-located with the user
    # H4 (no geo) must never appear.
    assert all(r["hospital_id"] != 4 for r in rows)


def test_emergency_filters_out_non_capable(world_with_hospitals, app):
    with app.app_context():
        rows = triage_service.nearest_hospitals(
            latitude=12.97, longitude=77.59, urgency="EMERGENCY", limit=10
        )
    ids = [r["hospital_id"] for r in rows]
    assert 3 not in ids  # Mumbai hospital is not emergency-capable
    assert 1 in ids and 2 in ids
    assert all(r["is_emergency_capable"] for r in rows)


def test_routine_includes_non_emergency_capable(world_with_hospitals, app):
    with app.app_context():
        rows = triage_service.nearest_hospitals(
            latitude=12.97, longitude=77.59, urgency="ROUTINE", limit=10
        )
    ids = [r["hospital_id"] for r in rows]
    assert 3 in ids


def test_maps_url_contains_destination_lat_lng(world_with_hospitals, app):
    with app.app_context():
        rows = triage_service.nearest_hospitals(
            latitude=12.97, longitude=77.59, urgency="ROUTINE", limit=1
        )
    url = rows[0]["maps_directions_url"]
    assert url.startswith("https://www.google.com/maps/dir/")
    assert "destination=12.9716%2C77.5946" in url
    assert "travelmode=driving" in url


def test_limit_clamped_to_10(world_with_hospitals, app):
    with app.app_context():
        rows = triage_service.nearest_hospitals(
            latitude=12.97, longitude=77.59, urgency="ROUTINE", limit=999
        )
    assert len(rows) <= 10


def test_no_geo_hospitals_yields_empty(app):
    """Conftest's Hospital id=1 has no lat/lng; if it's the only row,
    the service should return an empty list."""
    with app.app_context():
        rows = triage_service.nearest_hospitals(
            latitude=12.97, longitude=77.59, urgency="ROUTINE"
        )
    assert rows == []


# ── Endpoint ───────────────────────────────────────────────────────────


def test_nearest_endpoint_happy_path(client, world_with_hospitals):
    resp = client.post(
        "/api/v1/triage/nearest-facilities",
        json={"latitude": 12.97, "longitude": 77.59, "urgency": "ROUTINE", "limit": 3},
    )
    assert resp.status_code == 200
    items = resp.json["items"]
    assert len(items) == 3
    assert items[0]["hospital_id"] == 1
    assert "maps_directions_url" in items[0]


def test_nearest_endpoint_rejects_invalid_lat(client):
    resp = client.post(
        "/api/v1/triage/nearest-facilities",
        json={"latitude": 999, "longitude": 77.59},
    )
    assert resp.status_code in (400, 422)


def test_nearest_endpoint_default_urgency_is_urgent(client, world_with_hospitals):
    """Without explicit urgency, defaults to URGENT — non-emergency
    hospitals still appear (filter is only on EMERGENCY)."""
    resp = client.post(
        "/api/v1/triage/nearest-facilities",
        json={"latitude": 12.97, "longitude": 77.59},
    )
    assert resp.status_code == 200
    ids = [r["hospital_id"] for r in resp.json["items"]]
    # H3 (Mumbai, not emergency-capable) is included on URGENT.
    assert 3 in ids


def test_nearest_endpoint_emergency_excludes_non_capable(client, world_with_hospitals):
    resp = client.post(
        "/api/v1/triage/nearest-facilities",
        json={"latitude": 12.97, "longitude": 77.59, "urgency": "EMERGENCY"},
    )
    assert resp.status_code == 200
    ids = [r["hospital_id"] for r in resp.json["items"]]
    assert 3 not in ids
