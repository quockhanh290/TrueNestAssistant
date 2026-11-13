"""B8 spec 3 + Khanh Q3: the review is internal. The broker never sees it (summary, broker bot, broker API);
ranking / matching / plans do not read it (only the allowed files may name the module or the table). Deleting the
renter profile keeps stars + broker + date and drops the chips.
"""
import json

from b8_harness import (  # noqa: F401
    BROKER_TOKEN, L, RENTER_TG, ROOT, app, bot_done, broker_views, leaks, outsiders, payload_text, post_review, press_chip,
    press_star, press_words, prod, reviews, rw, tags_of, web_done)


def test_broker_texts_and_queue_carry_no_review(app, rw):
    sess, t0 = bot_done(app, rw)
    press_star(sess, 1)
    press_chip(sess, "pushy_deposit")
    press_chip(sess, "extra_fees")
    press_words(sess, "gửi")
    assert reviews(rw, sess.s.viewing_id)[0]["stars"] == 1, "harness: the review is stored"
    sess.at(t0 + 300).run()
    sess.at(t0 + 86400).run()
    assert leaks(sess.broker_texts) == [], f"the broker bot sent review words: {leaks(sess.broker_texts)}"
    assert leaks([payload_text(rw)]) == [], "nothing queued for brokers carries the review"
    assert sess.broker_summaries(), "harness: the S9 broker summary still goes"


def test_broker_api_reads_the_same_before_and_after_the_review(app, rw):
    sess, _ = bot_done(app, rw)
    before = broker_views(app, sess.s.rid)
    press_star(sess, 2)
    press_chip(sess, "late")
    press_words(sess, "gửi")
    assert reviews(rw, sess.s.viewing_id), "harness: the review is stored"
    after = broker_views(app, sess.s.rid)
    assert after == before, "a broker API answer changed after the renter rated the broker"
    raw = json.dumps(after, ensure_ascii=False)
    for word in ("renter_broker_review", '"stars"', "pushy_deposit", "extra_fees", "not_as_described"):
        assert word not in raw, word


def test_broker_cannot_open_the_admin_review_api(app, rw):
    web_done(app, rw)
    status, body = app.call("GET", "/api/admin/reviews", uid=L, token=BROKER_TOKEN)
    assert status == 403, (status, body)
    status, body = app.call("GET", f"/api/admin/reviews/{L}", uid=L, token=BROKER_TOKEN)
    assert status == 403, (status, body)


def test_only_the_allowed_files_name_the_module_or_the_table(app, rw):
    assert (ROOT / "renter/broker_review.py").exists(), "the shared module broker_review.py exists"
    mod, table = outsiders(ROOT)
    assert mod == [], f"spec 3: broker_review is imported only by the renter / admin files, found in {mod}"
    assert table == [], f"spec 3: renter_broker_review is read only by the renter / admin files, found in {table}"


def test_profile_delete_keeps_stars_broker_and_date_and_drops_chips(app, rw):
    s = web_done(app, rw)
    status, body = post_review(app, s.rid, s.viewing_id, 2, ["late", "pushy_deposit"])
    assert status == 200, (status, body)
    before = reviews(rw, s.viewing_id)[0]
    _, status = prod("renter.renter_profile").delete(RENTER_TG)
    assert status == 200
    after = reviews(rw, s.viewing_id)
    assert len(after) == 1, "Khanh Q3: the review row stays"
    row = after[0]
    assert row["stars"] == 2 and int(row["broker_id"]) == L, row
    assert float(row["created_at"]) == float(before["created_at"]), "the date stays"
    assert tags_of(row) == [], "Khanh Q3: the chips go"


def test_profile_delete_keeps_a_skip_row(app, rw):
    s = web_done(app, rw)
    post_review(app, s.rid, s.viewing_id, None)
    prod("renter.renter_profile").delete(RENTER_TG)
    row = reviews(rw, s.viewing_id)
    assert len(row) == 1 and row[0]["stars"] is None
