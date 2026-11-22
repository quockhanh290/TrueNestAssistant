"""Broker UX review 21/11: expiry notice names the items, evening digest without outstanding work has no
action buttons, "following" clients exclude closed ones (hub count = list tile), /help full sentences."""
import datetime as dt

import bot
import db
from db import remind_digests, vntime
from intake import review_queue
from reminders import feat_remind_digests as digests


def test_expiry_notice_names_the_items_and_caps_at_three():
    assert review_queue.expiry_notice(2) == "2 tin chờ đã hết hạn, em đã bỏ rồi ạ."
    one = review_queue.expiry_notice(1, ["Sunrise · 9tr"])
    assert one == "1 tin chờ đã hết hạn, em đã bỏ rồi ạ: Sunrise · 9tr."
    many = review_queue.expiry_notice(5, ["A", "B", "A", "C", "D"])
    assert "A; B; C" in many and "và 2 tin khác" in many and "D" not in many
    assert "ảnh lẻ" in review_queue.expiry_notice(1, ["2 ảnh lẻ chờ chọn bài"])


def test_expire_due_returns_each_item_once_with_a_label(tmp_path, monkeypatch):
    db.init_db()
    now = 1_800_000_000.0
    db.paste_drafts.store_stray_photos(7, None, ["a", "b"], now=now - 10 * 86400)
    first = review_queue.expire_due(now=now)
    assert [i["kind"] for i in first] == ["stray"]
    assert "2 ảnh" in first[0]["label"]
    assert review_queue.expire_due(now=now + 3600) == []   # an item is never announced twice


def test_evening_digest_with_nothing_outstanding_has_no_action_buttons(monkeypatch):
    monkeypatch.setattr(remind_digests, "listing_ids_created", lambda *a, **k: [1])
    monkeypatch.setattr(digests.remind_budget, "mention_count", lambda *a, **k: 0)
    for name in ("digest_viewings_for_day", "deals_between", "feedback_viewings"):
        monkeypatch.setattr(remind_digests, name, lambda *a, **k: [])
    monkeypatch.setattr(digests.today, "listings_to_refresh", lambda *a, **k: [])
    monkeypatch.setattr(digests.today, "followup_clients_for", lambda *a, **k: [])
    now = dt.datetime(2026, 11, 21, 20, 5, tzinfo=vntime.VN_TZ)
    start, noon, end = digests._bounds(now)
    text, markup, items = digests._evening(7, now, start, noon, end)
    assert "Không có gì tồn đọng" in text and items == []
    callbacks = [b.callback_data for row in markup.inline_keyboard for b in row]
    assert "eve:now" not in callbacks and "eve:later" not in callbacks
    assert callbacks and all(c.startswith("off:") or "off" in c for c in callbacks)


def test_following_count_excludes_closed_clients_and_matches_the_list_flag():
    db.init_db()
    uid = 9811
    for status in ("new", "scheduled", "cancelled", "cancelled", "rented"):
        db.create_client(uid, name="K-" + status, status=status)
    assert db.following_client_count(uid) == 2
    from webapp import api_clients_deals as acd
    body, code = acd.list_clients_api(uid)
    assert code == 200 and body["following_count"] == 2
    assert sum(1 for i in body["clients"] if i["following"]) == 2
    assert len(body["clients"]) == 5


def test_help_text_has_full_sentences_not_stub_lines():
    text = bot.HELP_TEXT
    assert "- Free:" not in text and "\n- kho tin" not in text
    assert "tiếng Việt và tiếng Anh" in text and "Kho tin của {pn} là" in text
