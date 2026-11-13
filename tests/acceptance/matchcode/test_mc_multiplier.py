"""MATCHCODE: soft points join raw_score BEFORE completeness and freshness (spec 3.1).

Added by the coder: the spec's mutation 4 (add soft AFTER the multipliers)
was not caught by the gate's ranking tests, so this checks the factor directly."""
import db.matching as matching
from core.utils import completeness_score
from mc_harness import UID, client, fresh_db, listing  # noqa: F401
import db


def _mult(row):
    c, _missing = completeness_score(row)
    return 1.2 if c >= 80 else 0.9 if c < 50 else 1.0


def test_soft_points_are_scaled_by_the_completeness_factor(fresh_db):
    lid = listing(photos=3, amenities=["pool"], view=["sea"], foreigner_ok="yes",
                  ev_policy="allowed", min_lease_months=6, bathrooms=2, furnishing="full",
                  area_m2=70, building_name="Tower A", description="Bright flat, sea side",
                  primary_phone="0905123456", deposit_months=1, pet_policy="allowed")
    row = db.get_listing(lid) if hasattr(db, "get_listing") else None
    assert row is not None
    plain = db.get_client(client(), broker_id=UID)
    wants = db.get_client(client(want_amenities=["pool"], want_views=["sea"],
                                 needs_foreigner_ok=True, needs_ev=True, lease_months=12),
                          broker_id=UID)
    factor = _mult(row)
    assert factor != 1.0   # a factor of 1 could not tell the two orders apart
    now = 1_900_000_000.0
    gap = matching.raw_score(row, wants, now=now) - matching.raw_score(row, plain, now=now)
    fresh = matching.freshness(row, now)["multiplier"]
    assert abs(gap - matching.SOFT_FIT_MAX * factor * fresh) < 1e-6
