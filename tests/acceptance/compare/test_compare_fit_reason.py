"""COMPARE, "x/5 with its reason" (decided 2026-11-01). Spec: .coord/clientbot/spec-compare.md section 3.1.
Rule G10: data, elements and required words, never whole sentences.

Contract the tests expect from GET /api/renter/offers/<id>, on every entry of homes[]:
    fit_gaps:        list of at most 2 {"key": <fit_criteria key>, "state": "ask"|"miss", "text": <str>};
                     worst first (miss before ask, then heavier weight, then table order). [] when fit is None or 5.
    fit_reason_text: the gap texts joined with " . ", or None when fit_gaps is empty.
New text kinds (all five languages, NOT in PUBLIC_MINIAPP_TEXT_KINDS): offer_crit_<key> for the six keys
price bedrooms area property_type move_in pets, and offer_state_ask / offer_state_miss.
The gap text must contain the criterion label and the state word of the request's language."""
import re
import sqlite3
from contextlib import closing

import pytest

from compare_harness import L, LANGS, SON_TRA, app, need, page_of, phone, prod, rw, vn_date

pytest.importorskip("playwright.sync_api")

CRITS = ("price", "bedrooms", "area", "property_type", "move_in", "pets")
STATES = ("ask", "miss")
SCRIPT = {"ru": re.compile("[А-Яа-яЁё]"), "zh": re.compile("[一-鿿]"), "ko": re.compile("[가-힯]")}
VI_LETTERS = re.compile("[ăâđêôơưĂÂĐÊÔƠƯáàảãạấầẩẫậắằẳẵặéèẻẽẹếềểễệíìỉĩịóòỏõọốồổỗộớờởỡợúùủũụứừửữựýỳỷỹỵ]")
BASE = {"max_price": 15_000_000, "accepted_bedrooms": [2], "bedrooms": 2, "areas": SON_TRA,
        "district": "Sơn Trà", "ward": None, "max_brokers": 5}


def say(kind, lang):
    need("renter.renter_text", "OFFER_KINDS")
    return prod("renter.renter_text").get(kind, lang)


def gaps(home):
    assert "fit_gaps" in home and "fit_reason_text" in home, "spec 3.1: home carries fit_gaps and fit_reason_text"
    return home["fit_gaps"]


def single(rw, fields, lang="vi", **changes):
    """One compliant home is offered (the hard filter would refuse a bad one), then it is changed behind the API:
    price, bedrooms, district, pet_policy. That is how a real page meets a home that no longer fits."""
    lid = rw.home(L)
    rid = rw.request(raw_fields=fields, lang=lang)
    rw.offer(L, rw.mr_of(rid), [lid])
    names = {"price": "price_vnd"}
    if changes:
        rw.set_parsed(lid, **{names.get(k, k): v for k, v in changes.items()})
    return rid, lid


def expected_gaps(rw, rid, lid):
    listing = prod("db.listings").get_listing(lid)
    fields = rw.rr(rid)["parsed_fields"]
    rows = [r for r in prod("renter.renter_offers").fit_criteria(listing, fields, vn_date(rw, 0)) if r["fit"] < 1]
    order = {k: i for i, k in enumerate(CRITS)}
    rows.sort(key=lambda r: (r["fit"], -r["weight"], order[r["key"]]))
    return [(r["key"], "miss" if r["fit"] == 0 else "ask") for r in rows[:2]]


# ---- the reason is the table's own, so number and reason cannot disagree -----------------------------------------------

def test_gaps_equal_the_unmet_criteria_of_fit_criteria_for_every_home(app, rw):
    rid, _, ids = rw.scene()
    page = page_of(app, rid)
    with_gap = 0
    for name, lid in ids.items():
        price = prod("db.listings").get_listing(lid)["parsed"]["price_vnd"]
        want = expected_gaps(rw, rid, lid)
        homes = [h for h in page["homes"] if h["price_vnd"] == price]
        assert homes, name
        for home in homes:   # 12 million is shared by two homes, both with the same gap
            if home["fit"] == 5:
                assert gaps(home) == [], name
            else:
                got = [(g["key"], g["state"]) for g in gaps(home)]
                assert got == want, (name, want, got)
        with_gap += bool(want)
    assert with_gap >= 3, "control: the scene has homes with gaps (d, b, e are 4/5 on pets)"


def test_the_number_and_the_reason_move_together_when_the_home_changes(app, rw):
    rid, lid = single(rw, BASE)
    first = page_of(app, rid)["homes"][0]
    assert first["fit"] == 5 and gaps(first) == [] and first["fit_reason_text"] is None
    rw.set_parsed(lid, price_vnd=20_000_000)
    second = page_of(app, rid)["homes"][0]
    assert second["fit"] < 5
    # RENTNOTIFY4 0cf447b8 (29/11): an over-budget home says it through the over_budget flag, not a price gap.
    assert second["over_budget"] is True and "price" not in [g["key"] for g in gaps(second)]
    flag_text = prod("renter.renter_text").listing_change_more("vi", "over_budget")
    assert flag_text and flag_text in second["fit_reason_text"], (flag_text, second["fit_reason_text"])


def test_the_server_does_not_recompute_the_reason_elsewhere(app, rw, monkeypatch):
    """A forced fit_criteria answer must reach the page: the reason is read from it, nothing else."""
    rid, lid = single(rw, BASE)
    forced = [{"key": "area", "weight": 2, "fit": 0}, {"key": "pets", "weight": 1, "fit": 0.5},
              {"key": "price", "weight": 3, "fit": 0.5}]
    monkeypatch.setattr(prod("renter.renter_offers"), "fit_criteria", lambda listing, fields, today: forced)
    home = page_of(app, rid)["homes"][0]
    assert [(g["key"], g["state"]) for g in gaps(home)] == [("area", "miss"), ("price", "ask")], \
        "worst first, then heavier weight; at most 2"


# ---- the four cases --------------------------------------------------------------------------------------------------

def test_missing_data_reads_as_ask(app, rw):
    rid, lid = single(rw, dict(BASE, pets="allowed"), pet_policy="ask")
    home = page_of(app, rid)["homes"][0]
    assert [(g["key"], g["state"]) for g in gaps(home)] == [("pets", "ask")]
    text = home["fit_reason_text"].lower()
    assert say("offer_crit_pets", "vi").lower() in text and say("offer_state_ask", "vi").lower() in text


def test_unmet_reads_as_miss_and_is_not_worded_as_ask(app, rw):
    rid, lid = single(rw, BASE, price=20_000_000)
    home = page_of(app, rid)["homes"][0]
    # RENTNOTIFY4 0cf447b8 (29/11): the over-budget flag carries the reason; no separate price gap, no "ask" wording.
    assert home["over_budget"] is True and gaps(home) == []
    flag_text = prod("renter.renter_text").listing_change_more("vi", "over_budget")
    text = home["fit_reason_text"].lower()
    assert flag_text and flag_text.lower() in text and say("offer_state_ask", "vi").lower() not in text


def test_a_full_five_shows_no_reason(app, rw):
    rid, lid = single(rw, BASE)
    home = page_of(app, rid)["homes"][0]
    assert home["fit"] == 5 and gaps(home) == [] and home["fit_reason_text"] is None


def test_no_stated_need_means_no_number_and_no_reason(app, rw):
    rid, lid = single(rw, BASE)       # a request with no stated need is never matched, so empty it afterwards
    with closing(sqlite3.connect(rw.path)) as conn:
        conn.execute("UPDATE renter_requests SET parsed_fields=? WHERE id=?", ('{"max_brokers": 5}', rid))
        conn.commit()
    home = page_of(app, rid)["homes"][0]
    assert home["fit"] is None
    assert gaps(home) == [] and home["fit_reason_text"] is None


def test_at_most_two_reasons_even_when_four_criteria_fail(app, rw):
    rid, lid = single(rw, dict(BASE, pets="allowed"), price=20_000_000, bedrooms=3, district="Hải Châu",
                      pet_policy="not_allowed")
    home = page_of(app, rid)["homes"][0]
    got = gaps(home)
    # RENTNOTIFY4 0cf447b8: price/bedrooms misses are said by flags, so flags + gaps together are what shows.
    flags = int(bool(home["over_budget"])) + int(bool(home["bedrooms_miss"]))
    assert home["over_budget"] is True and home["bedrooms_miss"] is True, "control: both flags fire"
    assert 1 <= len(got) + flags and len(got) <= 2
    assert all(g["state"] == "miss" for g in got)
    assert home["fit_reason_text"]


def test_a_gone_home_has_no_reason(app, rw):
    rid, lid = single(rw, dict(BASE, pets="allowed"), pet_policy="ask")
    rw.set_status(lid, "rented")
    for home in page_of(app, rid)["homes"]:
        assert gaps(home) == [] and home["fit_reason_text"] is None


# ---- five languages --------------------------------------------------------------------------------------------------

def test_every_criterion_and_state_has_text_in_all_five_languages():
    kinds = need("renter.renter_text", "OFFER_KINDS")
    names = [f"offer_crit_{c}" for c in CRITS] + [f"offer_state_{s}" for s in STATES]
    assert not [n for n in names if n not in kinds], "new kinds missing from OFFER_KINDS"
    text = prod("renter.renter_text")
    for name in names:
        values = {lang: text.get(name, lang) for lang in LANGS}
        assert all(v.strip() and "{" not in v for v in values.values()), name
        assert len(set(values.values())) == 5, f"{name} falls back to another language"
        for lang, pattern in SCRIPT.items():
            assert pattern.search(values[lang]), (name, lang)
        assert not VI_LETTERS.search(values["en"]) and not VI_LETTERS.search(values["ru"]), name


def test_the_public_text_list_stays_at_twelve_keys():
    text = prod("renter.renter_text")
    assert len(text.PUBLIC_MINIAPP_TEXT_KINDS) == 12
    assert not [k for k in text.PUBLIC_MINIAPP_TEXT_KINDS if k.startswith(("offer_crit_", "offer_state_"))]


@pytest.mark.parametrize("lang", ["vi", "en", "ru", "zh", "ko"])
def test_the_api_reason_uses_the_language_of_the_request(app, rw, lang):
    rid, lid = single(rw, dict(BASE, pets="allowed"), lang=lang, pet_policy="ask")
    text = page_of(app, rid)["homes"][0].get("fit_reason_text")
    assert text, "spec 3.1: a 4/5 home has a reason"
    assert say("offer_crit_pets", lang) in text and say("offer_state_ask", lang) in text
    if lang != "vi":
        assert say("offer_state_ask", "vi") not in text


# ---- the renter sees it on the page, inside 390 px --------------------------------------------------------------------

def test_the_renter_sees_the_reason_next_to_the_number_and_the_page_does_not_overflow(app, rw, phone):
    rid, _, ids = rw.scene()
    page = page_of(app, rid)
    reason = [h for h in page["homes"] if h["price_vnd"] == 10_500_000][0].get("fit_reason_text")
    assert reason, "spec 3.1: the 4/5 home (pets ask) has a reason"
    p = phone()
    p.open(rid)
    p.wait("[data-broker]")
    assert reason in p.text("[data-offers-page]"), "brokers view"
    assert p.page_width() <= 390, "no sideways scroll in the brokers view"
    p.to_view("compare")
    assert reason in p.text("[data-offers-page]"), "compare view"
    assert p.page_width() <= 390, "no sideways scroll in the compare view"


def test_a_full_five_home_shows_no_reason_on_the_page(app, rw, phone):
    rid, lid = single(rw, BASE)
    p = phone()
    p.open(rid)
    p.wait("[data-broker]")
    body = p.text("[data-offers-page]").lower()
    for kind in [f"offer_state_{s}" for s in STATES]:
        assert say(kind, "vi").lower() not in body
