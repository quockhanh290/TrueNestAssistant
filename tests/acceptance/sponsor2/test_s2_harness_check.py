"""SPONSOR2 — tự kiểm harness (XANH trên main là đúng): cảnh mẫu dựng được, căn tài trợ của B1 qua cổng điều kiện
đợt 1, credit đợt 1 cộng được. Nếu tệp này đỏ thì các ca đỏ khác KHÔNG nói gì về tính năng."""
from sponsor2_harness import B1, H, L, M, RENTER_TG, T, rw  # noqa: F401


def test_scene_builds_and_the_sponsor_listing_is_eligible_by_round_1_rules(rw):
    rid, mr, ids = rw.scene()
    assert len({B1, L, T, M, H}) == 5, "the sponsor broker is a fifth broker"
    lid = rw.good_home(B1)
    gaps = rw.gaps_ok(lid)
    assert gaps["ok"] is True, gaps
    body, code = __import__("webapp.api_renter", fromlist=["x"]).get_offers(RENTER_TG, rid, now=rw.clock.t)
    assert code == 200 and len(body["homes"]) == 5, (code, body.get("homes"))


def test_round_1_credit_works(rw):
    rw.grant(B1, 2)
    assert rw.credit.available(B1) == 2
    assert [r["kind"] for r in rw.ledger(B1)] == ["grant"]
