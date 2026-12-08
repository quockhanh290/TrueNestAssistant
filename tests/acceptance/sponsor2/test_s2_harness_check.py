"""SPONSOR2 — tự kiểm harness (XANH trên main là đúng): cảnh mẫu dựng được, căn tài trợ của B1 qua cổng điều kiện
đợt 1, credit đợt 1 cộng được. Nếu tệp này đỏ thì các ca đỏ khác KHÔNG nói gì về tính năng."""
from sponsor2_harness import B1, H, L, M, RENTER_TG, T, rw  # noqa: F401


def test_scene_builds_and_the_sponsor_listing_is_eligible_by_round_1_rules(rw):
    rid, mr, ids = rw.scene()
    assert rw.is_full(mr), "the default scene fills the natural round (5 brokers = cap)"
    assert len({B1, L, T, M, H, rw.FILLER}) == 6, "the sponsor broker is a fifth broker"
    lid = rw.good_home(B1)
    gaps = rw.gaps_ok(lid)
    assert gaps["ok"] is True, gaps
    body, code = __import__("webapp.api_renter", fromlist=["x"]).get_offers(RENTER_TG, rid, now=rw.clock.t)
    assert code == 200 and len(body["homes"]) == 6, (code, body.get("homes"))


def test_round_1_credit_works(rw):
    rw.grant(B1, 2)
    assert rw.credit.available(B1) == 2
    assert [r["kind"] for r in rw.ledger(B1)] == ["grant"]


def test_scene_without_the_fifth_broker_leaves_a_free_natural_slot(rw):
    rid, mr, ids = rw.scene(full=False)
    assert not rw.is_full(mr)


def test_second_full_request_is_full(rw):
    from sponsor2_harness import OTHER_TG
    rw.scene()
    rid2, mr2 = rw.full_request(OTHER_TG)
    assert rw.is_full(mr2)
