"""S9 spec sections 2, 3 and 6 (API): what is stored, who may write, the shared summary."""
import pytest

from s9_harness import (L, M, MINUS, NAMES, PLUS, REASONS, RENTER_TG, SECRET_NOTE, T, VERDICTS, answer_all, app, payload_text, view,
                        at_ask, booked_at, confirm, get_page, homes, need, page_ok, post, rows, rw, vn_ts)
from contactlog_harness import cancel_visit  # noqa: E402


def test_the_table_has_the_columns_of_the_spec(app, rw):
    booked_at(app, rw)
    rw.table("renter_debrief")
    assert {"request_id", "viewing_id", "broker_id", "listing_id", "verdict", "tags", "reason", "note",
            "created_at", "updated_at"} <= rw.columns("renter_debrief")


def test_before_the_asking_hour_the_page_is_empty_and_writing_is_refused(app, rw):
    s = booked_at(app, rw)
    at_ask(s, extra=-60)
    body = page_ok(app, s.rid)
    assert body["viewings"] == [] and body["done"] is False
    at_ask(s)
    key = homes(page_ok(app, s.rid))[0]["key"]
    at_ask(s, extra=-60)
    status, body = post(app, s.rid, key, "liked")
    assert status == 409 and body.get("error") == "too_early", (status, body)
    assert rows(rw, s.rid) == []


def test_at_the_asking_hour_the_page_lists_every_shortlisted_home_of_that_broker(app, rw):
    s = booked_at(app, rw)
    at_ask(s)
    body = page_ok(app, s.rid)
    assert len(body["viewings"]) == 1
    v = body["viewings"][0]
    assert v["broker_name"] == NAMES[L]
    assert len(v["homes"]) == len(rw.q("SELECT * FROM renter_shortlist WHERE request_id=? AND broker_id=?", s.rid, L))
    for h in v["homes"]:
        assert h["verdict"] is None and h["title"] and h["price_text"]
        assert str(h["key"]) not in {str(r["listing_id"]) for r in rw.q("SELECT listing_id FROM renter_shortlist")}, \
            "home keys are opaque, not raw listing ids"


def test_a_stranger_cannot_read_or_write(app, rw):
    s = booked_at(app, rw)
    at_ask(s)
    key = homes(page_ok(app, s.rid))[0]["key"]
    status, body = get_page(app, s.rid, uid=RENTER_TG + 1)
    assert status in (403, 404) and "viewings" not in body
    status, _ = post(app, s.rid, key, "liked", uid=RENTER_TG + 1)
    assert status in (403, 404)
    assert rows(rw, s.rid) == []


@pytest.mark.parametrize("verdict", VERDICTS)
def test_each_verdict_is_stored_on_its_home(app, rw, verdict):
    s = booked_at(app, rw)
    at_ask(s)
    key = homes(page_ok(app, s.rid))[0]["key"]
    reason = "renter_busy" if verdict == "not_viewed" else None
    status, body = post(app, s.rid, key, verdict, reason=reason)
    assert status == 200, (status, body)
    stored = rows(rw, s.rid)
    assert len(stored) == 1 and stored[0]["verdict"] == verdict and stored[0]["broker_id"] == L
    assert stored[0]["viewing_id"] == rw.intent(s.rid, L)["viewing_id"]
    assert [h["verdict"] for h in homes(page_ok(app, s.rid)) if h["key"] == key] == [verdict]


@pytest.mark.parametrize("bad", [
    {"verdict": "love"}, {"verdict": "liked", "tags": ["smells_great"]}, {"verdict": "liked", "reason": "renter_busy"},
    {"verdict": "not_viewed", "reason": "aliens"}, {"verdict": "not_viewed"}, {"verdict": "liked", "note": "x" * 501}])
def test_unknown_values_are_refused_and_nothing_is_written(app, rw, bad):
    s = booked_at(app, rw)
    at_ask(s)
    key = homes(page_ok(app, s.rid))[0]["key"]
    status, _ = post(app, s.rid, key, bad["verdict"], tags=bad.get("tags", ()), reason=bad.get("reason"),
                     note=bad.get("note"))
    assert status == 400
    assert rows(rw, s.rid) == []


def test_every_listed_tag_and_reason_is_accepted(app, rw):
    s = booked_at(app, rw)
    at_ask(s)
    key = homes(page_ok(app, s.rid))[0]["key"]
    assert post(app, s.rid, key, "liked", tags=PLUS + MINUS)[0] == 200
    for reason in REASONS:
        assert post(app, s.rid, key, "not_viewed", reason=reason)[0] == 200


def test_tapping_again_replaces_the_answer_of_that_home_only(app, rw):
    s = booked_at(app, rw)
    at_ask(s)
    keys = [h["key"] for h in homes(page_ok(app, s.rid))]
    assert len(keys) >= 2, "harness: broker L needs two shortlisted homes"
    assert post(app, s.rid, keys[0], "liked", tags=["bright"])[0] == 200
    assert post(app, s.rid, keys[1], "disliked", tags=["noisy"])[0] == 200
    first = {r["listing_id"]: dict(r) for r in rows(rw, s.rid)}
    rw.clock.t += 60
    assert post(app, s.rid, keys[0], "may_close", tags=[])[0] == 200
    after = {h["key"]: h for h in homes(page_ok(app, s.rid))}
    assert after[keys[0]]["verdict"] == "may_close" and after[keys[0]]["tags"] == []
    assert after[keys[1]]["verdict"] == "disliked" and after[keys[1]]["tags"] == ["noisy"]
    again = {r["listing_id"]: dict(r) for r in rows(rw, s.rid)}
    assert len(again) == 2
    changed = [lid for lid in again if again[lid]["updated_at"] != first[lid]["updated_at"]]
    assert len(changed) == 1


def test_answering_changes_nothing_on_the_broker_side(app, rw):
    s = booked_at(app, rw)
    before = {t: rw.q(f"SELECT * FROM {t}") for t in ("brokers", "viewings", "renter_contact_intents")}
    at_ask(s)
    answer_all(app, s, "not_viewed", reason="broker_moved")
    for t, old in before.items():
        assert [dict(r) for r in rw.q(f"SELECT * FROM {t}")] == [dict(r) for r in old], f"{t} changed"


def test_the_free_note_is_kept_only_in_the_debrief_table(app, rw):
    s = booked_at(app, rw)
    at_ask(s)
    answer_all(app, s, "liked", note=SECRET_NOTE)
    assert all(r["note"] == SECRET_NOTE for r in rows(rw, s.rid))
    assert SECRET_NOTE not in payload_text(rw)
    assert SECRET_NOTE not in str(view(app, s.rid, L)[1])


# ---- summary and done --------------------------------------------------------------------------------------------

def _two_viewings(app, rw):
    s = booked_at(app, rw, uids=(L, T))
    assert confirm(app, s.rid, T, s.slots[2])[0] == 200
    return s


def test_done_waits_for_every_home_of_every_viewing_that_is_due(app, rw):
    s = _two_viewings(app, rw)
    at_ask(s, T)
    answer_all(app, s, "liked")
    body = page_ok(app, s.rid)
    assert body["done"] is True and all(h["verdict"] for h in homes(body))


def test_done_is_false_while_a_later_viewing_is_still_ahead(app, rw):
    s = _two_viewings(app, rw)
    at_ask(s, L)
    assert rw.clock.t < rw.intent(s.rid, T)["slot_at"], "harness: T's viewing must be later"
    answer_all(app, s, "liked")
    assert page_ok(app, s.rid)["done"] is False


def test_the_summary_orders_may_close_liked_disliked_not_viewed_and_shows_only_minus_tags(app, rw):
    """The scene has three homes (two of L, one of T): one per verdict, liked is covered by the next test."""
    s = _two_viewings(app, rw)
    at_ask(s, T)
    hs = homes(page_ok(app, s.rid))
    assert len(hs) == 3, "harness: L has two homes and T one"
    plan = [("not_viewed", (), "already_rented"), ("disliked", ("damp", "bright"), None),
            ("may_close", ("noisy", "as_photos"), None)]
    for h, (verdict, tags, reason) in zip(hs, plan):
        assert post(app, s.rid, h["key"], verdict, tags=tags, reason=reason)[0] == 200
    lines = page_ok(app, s.rid)["summary"]
    assert [line["verdict"] for line in lines] == ["may_close", "disliked", "not_viewed"]
    text = {line["verdict"]: line["text"] for line in lines}
    assert "Ồn" in text["may_close"] and "Đúng như ảnh" not in text["may_close"]
    assert "Mùi/ẩm" in text["disliked"] and "Sáng" not in text["disliked"]
    assert "Tới nơi căn đã cho thuê" in text["not_viewed"]


def test_liked_comes_after_may_close_and_before_disliked(app, rw):
    s = _two_viewings(app, rw)
    at_ask(s, T)
    hs = homes(page_ok(app, s.rid))
    for h, verdict in zip(hs, ("disliked", "liked", "may_close")):
        assert post(app, s.rid, h["key"], verdict)[0] == 200
    assert [line["verdict"] for line in page_ok(app, s.rid)["summary"]] == ["may_close", "liked", "disliked"]


def test_the_page_and_the_bot_read_one_shared_function(app, rw):
    s = booked_at(app, rw)
    at_ask(s)
    answer_all(app, s, "liked")
    fn = need("renter.renter_debrief", "page")
    shared = fn(RENTER_TG, s.rid, rw.clock.t)
    web = page_ok(app, s.rid)
    assert shared["summary"] == web["summary"] and shared["done"] == web["done"]
    assert [h["verdict"] for h in homes(shared)] == [h["verdict"] for h in homes(web)]
    assert need("renter.renter_debrief", "record") and need("renter.renter_debrief", "summary_lines")


def test_a_cancelled_viewing_is_not_asked_about(app, rw):
    s = booked_at(app, rw)
    cancel_visit(app, s)
    rw.clock.t = s.slot + 3600
    assert page_ok(app, s.rid)["viewings"] == []


# ---- texts ------------------------------------------------------------------------------------------------------------

def test_every_debrief_text_exists_in_five_languages_with_the_same_placeholders():
    import re
    rt = __import__("s9_harness").prod("renter.renter_text")
    keys = [k for k in rt.KINDS if k.startswith("debrief_")]
    assert len(keys) >= 15, f"S9 texts must be keys starting with debrief_ in renter_text.KINDS, found {keys}"
    for key in keys:
        vi = rt.get(key, "vi")
        holes = sorted(re.findall(r"\{(\w+)\}", rt._TEXT["vi"][key]))
        for lang in ("en", "ru", "zh", "ko"):
            assert rt._TEXT[lang].get(key), (key, lang)
            assert sorted(re.findall(r"\{(\w+)\}", rt._TEXT[lang][key])) == holes, (key, lang)
        assert vi


def test_the_approved_vietnamese_words_are_used():
    rt = __import__("s9_harness").prod("renter.renter_text")
    vi = " ".join(str(rt._TEXT["vi"][k]) for k in rt.KINDS if k.startswith("debrief_"))
    for words in ("Ưng", "Không ưng", "Có thể chốt", "Không xem được", "Đúng như ảnh", "Giá chưa xứng",
                  "Môi giới nhiệt tình", "Tới nơi căn đã cho thuê", "Xem thêm căn khác", "Dừng ở đây",
                  "Trả lời ngay", "Căn tiếp ›", "Gõ thêm ghi chú", "Tóm tắt các căn bạn đã xem"):
        assert words in vi, words
