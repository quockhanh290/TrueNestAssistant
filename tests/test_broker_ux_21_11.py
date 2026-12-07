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
    assert "tiếng Việt và tiếng Anh" in text and "Nguồn nhà của {pn} là" in text


def test_bot_clients_command_counts_only_followed_clients_like_the_app():
    """Retest 22/11: /clients said "Khách hàng (23)" / "Còn 19 khách khác" while the app said 8 following."""
    import asyncio
    from broker_clients import feat_clients
    db.init_db()
    uid = 9812
    for status in ("new", "new", "scheduled", "cancelled", "cancelled", "cancelled", "rented"):
        db.create_client(uid, name="K-" + status, status=status)

    class Msg:
        texts = []

        async def reply_text(self, text, **kw):
            Msg.texts.append(text)

    asyncio.run(feat_clients._send_client_list(Msg(), uid, 0, "a", "a", False))
    text = Msg.texts[-1]
    assert "Khách hàng (3)" in text and "khách khác" not in text
    assert text.count("K-cancelled") == 0 and text.count("K-rented") == 0
    assert db.following_client_count(uid) == 3
    # explicit closed-status filter still shows the closed ones; an urgency filter keeps the same "following" rule
    Msg.texts.clear()
    asyncio.run(feat_clients._send_client_list(Msg(), uid, 0, "cancelled", "a", False))
    assert Msg.texts[-1].count("K-cancelled") == 3 and "Khách hàng (3)" in Msg.texts[-1]
    db.create_client(uid, name="K-urgent-open", status="new", urgency="urgent")
    db.create_client(uid, name="K-urgent-closed", status="cancelled", urgency="urgent")
    Msg.texts.clear()
    asyncio.run(feat_clients._send_client_list(Msg(), uid, 0, "a", "urgent", False))
    assert "K-urgent-open" in Msg.texts[-1] and "K-urgent-closed" not in Msg.texts[-1] and "Khách hàng (1)" in Msg.texts[-1]


def test_renter_confirm_card_drops_blank_move_in_in_every_language(monkeypatch, tmp_path):
    """Retest 22/11: the live confirm card (not just the helper) printed "move-in -" when the date was empty."""
    # The area price line (market_line) has its own dash and only shows when data/market_cells.db exists;
    # point it at a missing file so the result does not depend on the machine running the test.
    monkeypatch.setenv("MARKET_CELLS_PATH", str(tmp_path / "no_market_cells.db"))
    from renter import feat_renter
    parsed = {"max_price": 15_000_000, "bedrooms": 2, "areas": [{"district": "Sơn Trà"}]}
    for lang in ("en", "vi", "ko", "zh", "ru"):
        body, _ = feat_renter._step_view({"language": lang, "token": "t", "step": "confirm",
                                          "parsed_fields": parsed})
        assert "—" not in body, (lang, body)
    body, _ = feat_renter._step_view({"language": "en", "token": "t", "step": "confirm",
                                      "parsed_fields": dict(parsed, move_in="2026-12-01")})
    assert "move in 01/12" in body          # RENTERCOPY 07/12 A9: the "Here's what I understood" card
