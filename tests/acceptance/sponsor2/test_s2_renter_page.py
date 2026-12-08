"""SPONSOR2 — trang khách: chưa bật thì KHÔNG BAO GIỜ thấy căn tài trợ; ≤ 3 căn trong MỤC RIÊNG, không chen vào danh
sách tự nhiên, luôn có nhãn; 1 căn/MG/yêu cầu; căn khách đã có thì không gửi; căn thiếu thông tin không gửi; công tắc
tắt thì ẩn mọi đường. Nguồn: research mục 9 (3 căn, mục riêng), 10.3, 11, 12, 13; memory 07/12; mẫu ảnh 05–06.

ACCEPTANCE FILE: Opus viết trước code. Codex không sửa, đổi tên, skip hay xfail; chỉ sửa mã sản phẩm.
"""
from sponsor2_harness import (B1, B2, B3, B4, OTHER_TG, RENTER_TG, SON_TRA, prod, rw,  # noqa: F401
                              sponsored_block, sponsored_keys, walk_keys)


def _keys(page):
    return [h["key"] for h in page["homes"]]


def _four_sponsors(rw, mr):
    out = []
    for uid in (B1, B2, B3, B4):
        lid = rw.good_home(uid, price=11_000_000 + uid % 7 * 100_000)
        rw.grant(uid, 2)
        out.append((uid, lid, rw.send(uid, mr, lid)))
    return out


# ---- khách chưa bật ----------------------------------------------------------------------------------------------

def test_renter_who_never_opted_in_is_refused_and_sees_nothing(rw):
    rid, mr, ids, lid = rw.ready(opt_in=False)
    assert rw.opted_in(RENTER_TG) is False, "default is OFF (no row = off)"
    res = rw.send(B1, mr, lid)
    assert res.get("ok") is False and res.get("reason") == "renter_off", res
    page = rw.offers(rid)
    assert sponsored_block(page) is None
    assert rw.holds() == [] and [r["kind"] for r in rw.ledger(B1)] == ["grant"]


def test_hidden_section_leaks_no_sponsored_key_anywhere(rw):
    """Bật → gửi → khách tắt: căn không còn ở bất kỳ đâu trong câu trả lời (kể cả khoá lồng)."""
    rid, mr, ids, lid = rw.ready()
    assert rw.send(B1, mr, lid).get("ok") is True
    key = sponsored_keys(rw.offers(rid))[0]
    rw.opt_in(RENTER_TG, False)
    page = rw.offers(rid)
    assert sponsored_block(page) is None
    assert key not in set(walk_keys(page)), "the sponsored home must not appear anywhere"
    assert str(lid) not in {str(h.get("listing_id")) for h in page["homes"]}


# ---- mục riêng, ≤ 3, nhãn ----------------------------------------------------------------------------------------

def test_section_is_separate_labelled_and_leaves_the_natural_list_untouched(rw):
    rid, mr, ids, lid = rw.ready()
    from renter import renter_offers
    before = rw.offers(rid)
    count_before = renter_offers.offer_stats(rw.rr(rid), rw.clock.t)["count"]
    assert rw.send(B1, mr, lid).get("ok") is True
    page = rw.offers(rid)
    assert _keys(page) == _keys(before), "natural list: same homes, same order"
    assert page["summary"]["homes"] == before["summary"]["homes"]
    assert renter_offers.offer_stats(rw.rr(rid), rw.clock.t)["count"] == count_before, \
        "a sponsored home is not counted toward the natural cap (research 2.2.4)"
    block = sponsored_block(page)
    assert block is not None
    assert block["title"] == "Căn tài trợ" and block["label"] == "Tài trợ", block
    assert len(block["homes"]) == 1
    home = block["homes"][0]
    assert home.get("sponsored") is True
    assert home["key"] not in _keys(page)


def test_label_follows_the_renter_language(rw):
    rw.switch(True)
    rid, mr, ids = rw.scene(lang="en")
    rw.opt_in(RENTER_TG, True, lang="en")
    lid = rw.good_home(B1)
    rw.grant(B1, 1)
    assert rw.send(B1, mr, lid).get("ok") is True
    block = sponsored_block(rw.offers(rid))
    texts = prod("renter.renter_text")
    assert block["label"] == texts.get("sponsored_label", "en") and block["label"]
    assert block["title"] == texts.get("sponsored_title", "en") and block["title"]


def test_at_most_three_sponsored_homes_per_request(rw):
    rid, mr, ids, _ = rw.ready(credits=0)
    results = _four_sponsors(rw, mr)
    oks = [r for _u, _l, r in results if r.get("ok")]
    assert len(oks) == 3, results
    last = results[-1][2]
    assert last.get("ok") is False and last.get("reason") == "cap_full", last
    assert rw.holds(B4) == [] and rw.credit.available(B4) == 2, "refused send keeps the credit"
    block = sponsored_block(rw.offers(rid))
    assert len(block["homes"]) == 3
    assert all(h.get("sponsored") is True for h in block["homes"])


def test_one_sponsored_home_per_broker_per_request(rw):
    rid, mr, ids, lid = rw.ready()
    other = rw.good_home(B1, price=11_200_000, building_name="Pearl")
    assert rw.send(B1, mr, lid).get("ok") is True
    res = rw.send(B1, mr, other)
    assert res.get("ok") is False and res.get("reason") == "already_sent", res
    assert len(rw.holds(B1)) == 1
    rid2, mr2 = rw.full_request(OTHER_TG)
    rw.opt_in(OTHER_TG, True)
    assert rw.send(B1, mr2, other).get("ok") is True, "the limit is per request, not per broker"


def test_listing_the_renter_already_has_cannot_be_sponsored(rw):
    from compare_harness import L
    rid, mr, ids, _ = rw.ready()
    rw.grant(L, 2)
    res = rw.send(L, mr, ids["a"])
    assert res.get("ok") is False and res.get("reason") == "duplicate", res
    assert rw.holds(L) == []


def test_listing_failing_the_round_1_gate_cannot_be_sponsored(rw):
    rid, mr, ids, _ = rw.ready()
    thin = rw.home(B1, 11_000_000)
    rw.set_parsed(thin, area_m2=None)
    assert rw.gaps_ok(thin)["ok"] is False
    res = rw.send(B1, mr, thin)
    assert res.get("ok") is False and res.get("reason") == "not_eligible", res
    assert rw.holds() == []


# ---- chỉ khi yêu cầu đã đủ chỗ tự nhiên (Khanh 07/12, H9) --------------------------------------------------

def test_free_natural_slot_refuses_with_natural_open_and_keeps_the_credit(rw):
    rid, mr, ids, lid = rw.ready(full=False)
    assert not rw.is_full(mr)
    res = rw.send(B1, mr, lid)
    assert res.get("ok") is False and res.get("reason") == "natural_open", res
    assert rw.holds() == [] and [r["kind"] for r in rw.ledger(B1)] == ["grant"]
    assert rw.credit.available(B1) == 3
    assert sponsored_block(rw.offers(rid)) is None


def test_once_the_round_fills_the_same_broker_may_send(rw):
    rid, mr, ids, lid = rw.ready(full=False)
    assert rw.send(B1, mr, lid).get("reason") == "natural_open"
    rw.ids_f = rw.home(rw.FILLER, 11_800_000, building_name="Pearl", area_m2=67)
    rw.offer(rw.FILLER, mr, [rw.ids_f])
    assert rw.is_full(mr)
    assert rw.send(B1, mr, lid).get("ok") is True, "natural_open is not sticky; it is not 'already_sent'"


# ---- công tắc Quản trị -------------------------------------------------------------------------------------------

def test_switch_off_hides_the_section_and_refuses_sends(rw):
    rid, mr, ids, lid = rw.ready()
    assert rw.send(B1, mr, lid).get("ok") is True
    rw.switch(False)
    assert sponsored_block(rw.offers(rid)) is None
    other = rw.good_home(B2)
    rw.grant(B2, 1)
    res = rw.send(B2, mr, other)
    assert res.get("ok") is False and res.get("reason") == "off", res
    assert rw.opted_in(RENTER_TG) is True, "the renter's choice is kept while the switch is off (11.1)"


def test_switch_defaults_to_off(rw):
    rid, mr, ids, lid = rw.ready(switch=False)
    res = rw.send(B1, mr, lid)
    assert res.get("ok") is False and res.get("reason") == "off", res
    assert sponsored_block(rw.offers(rid)) is None
