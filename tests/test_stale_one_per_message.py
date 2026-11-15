import asyncio
from types import SimpleNamespace

import pytest
from listings import feat_stale


@pytest.fixture(autouse=True)
def _clean_stale_round():
    feat_stale._STALE_SESSIONS.clear()
    feat_stale.stale_review.delete_broker(7)


def _buttons(markup):
    return [button for row in markup.inline_keyboard for button in row]


def _listing(number):
    return {"id": f"listing-{number}", "broker_id": 7}


def test_stale_batch_has_at_most_six_buttons_for_all_batch_sizes(monkeypatch):
    """The stale reminder must obey the owner six-button ceiling."""
    monkeypatch.setattr(feat_stale, "get_pronoun", lambda uid: "anh")
    monkeypatch.setattr(feat_stale, "_listing_brief", lambda listing, now=None: listing["id"])

    for count in (0, 1, 10, 25):
        listings = [_listing(i) for i in range(count)]
        monkeypatch.setattr(feat_stale, "_stale_for_broker", lambda uid, path=None, now=None, listings=listings: listings)
        text, markup, total = feat_stale.build_stale_batch(7)
        assert total == count
        if markup is not None:
            assert len(_buttons(markup)) <= 6


class _Query:
    def __init__(self, data, message_id=100):
        self.data = data
        self.from_user = SimpleNamespace(id=7)
        self.edits = []
        self.message = SimpleNamespace(message_id=message_id)

    async def answer(self, *args, **kwargs):
        return None

    async def edit_message_text(self, text, **kwargs):
        self.edits.append((text, kwargs.get("reply_markup")))


def test_status_and_skip_edit_one_message_until_done(monkeypatch):
    """Status taps and skips advance the same message, ending with Menu."""
    remaining = [_listing(i) for i in range(4)]
    monkeypatch.setattr(feat_stale, "get_pronoun", lambda uid: "anh")
    monkeypatch.setattr(feat_stale, "_listing_brief", lambda listing, now=None: listing["id"])
    monkeypatch.setattr(feat_stale, "_stale_for_broker", lambda uid, path=None, now=None: list(remaining))
    monkeypatch.setattr(feat_stale.db, "get_listing", lambda listing_id: next(
        (item for item in remaining if item["id"] == listing_id), None))

    def remove_listing(uid, listing_id, *args, **kwargs):
        remaining[:] = [item for item in remaining if item["id"] != listing_id]

    monkeypatch.setattr(feat_stale.listing_rules, "refresh_listing", remove_listing)
    monkeypatch.setattr(feat_stale.listing_rules, "change_listing_status", remove_listing)
    monkeypatch.setattr(feat_stale.feat_premium, "requires_tier", lambda uid, tier: False)

    text, markup, _ = feat_stale.build_stale_batch(7)
    assert text and len(_buttons(markup)) <= 6
    for _ in range(4):
        status_query = _Query(markup.inline_keyboard[0][0].callback_data)
        asyncio.run(feat_stale.stale_action_cb(SimpleNamespace(callback_query=status_query), None))
        assert len(status_query.edits) == 1
        text, markup = status_query.edits[-1]
        if markup.inline_keyboard[0][0].callback_data.startswith("stale:"):
            assert len(_buttons(markup)) <= 6
    assert "Xong!" in text
    assert "Đã cập nhật 4 tin, bỏ qua 0 tin" in text
    assert len(_buttons(markup)) == 1

    remaining[:] = [_listing(i) for i in range(4)]
    feat_stale._STALE_SESSIONS.clear()
    feat_stale.stale_review.delete_broker(7)
    text, markup, _ = feat_stale.build_stale_batch(7)
    for _ in range(4):
        skip = next(button.callback_data for button in _buttons(markup)
                    if button.callback_data.startswith("stale:skip:"))
        skip_query = _Query(skip)
        asyncio.run(feat_stale.stale_action_cb(SimpleNamespace(callback_query=skip_query), None))
        assert len(skip_query.edits) == 1
        text, markup = skip_query.edits[-1]
        if markup.inline_keyboard[0][0].callback_data.startswith("stale:"):
            assert len(_buttons(markup)) <= 6
    assert "Xong!" in text
    assert "Đã cập nhật 0 tin, bỏ qua 4 tin" in text
    assert len(_buttons(markup)) == 1


def test_skip_keeps_position_and_batch_total_after_status_tap(monkeypatch):
    listings = [_listing(i) for i in range(4)]
    monkeypatch.setattr(feat_stale, "get_pronoun", lambda uid: "anh")
    monkeypatch.setattr(feat_stale, "_listing_brief", lambda listing, now=None: listing["id"])
    monkeypatch.setattr(feat_stale, "_stale_for_broker", lambda uid, path=None, now=None: list(listings))
    monkeypatch.setattr(feat_stale.db, "get_listing", lambda listing_id: next(
        (item for item in listings if item["id"] == listing_id), None))

    def remove(uid, listing_id, *args, **kwargs):
        listings[:] = [item for item in listings if item["id"] != listing_id]

    monkeypatch.setattr(feat_stale.listing_rules, "refresh_listing", remove)
    monkeypatch.setattr(feat_stale.feat_premium, "requires_tier", lambda uid, tier: False)
    _, markup, _ = feat_stale.build_stale_batch(7)

    skip_query = _Query("stale:skip:listing-0", message_id=200)
    asyncio.run(feat_stale.stale_action_cb(SimpleNamespace(callback_query=skip_query), None))
    text, markup = skip_query.edits[-1]
    assert "2/4" in text and "listing-1" in text

    ok_query = _Query("stale:ok:listing-1", message_id=200)
    asyncio.run(feat_stale.stale_action_cb(SimpleNamespace(callback_query=ok_query), None))
    text, markup = ok_query.edits[-1]
    assert "3/4" in text and "listing-2" in text
    assert "listing-0" not in text


def test_pro_rewrite_row_uses_real_tuple_keyboard_and_stays_bounded(monkeypatch):
    listings = [_listing(0), _listing(1)]
    monkeypatch.setattr(feat_stale, "get_pronoun", lambda uid: "anh")
    monkeypatch.setattr(feat_stale, "_listing_brief", lambda listing, now=None: listing["id"])
    monkeypatch.setattr(feat_stale, "_stale_for_broker", lambda uid, path=None, now=None: list(listings))
    monkeypatch.setattr(feat_stale.db, "get_listing", lambda listing_id: next(
        (item for item in listings if item["id"] == listing_id), None))
    monkeypatch.setattr(feat_stale.listing_rules, "refresh_listing",
                        lambda uid, listing_id, *args, **kwargs: listings.pop(0))
    monkeypatch.setattr(feat_stale.feat_premium, "requires_tier", lambda uid, tier: True)

    _, markup, _ = feat_stale.build_stale_batch(7)
    query = _Query(markup.inline_keyboard[0][0].callback_data, message_id=300)
    asyncio.run(feat_stale.stale_action_cb(SimpleNamespace(callback_query=query), None))
    edited = query.edits[-1][1]
    assert isinstance(edited, feat_stale.InlineKeyboardMarkup)
    assert sum(len(row) for row in edited.inline_keyboard) == 6
    assert max(len(row) for row in edited.inline_keyboard) <= 3


def test_legacy_stale_callbacks_are_still_accepted(monkeypatch):
    """Old status and more callback spellings must not crash."""
    listing = _listing(1)
    monkeypatch.setattr(feat_stale, "get_pronoun", lambda uid: "anh")
    monkeypatch.setattr(feat_stale, "_listing_brief", lambda listing, now=None: listing["id"])
    monkeypatch.setattr(feat_stale, "_stale_for_broker", lambda uid, path=None, now=None: [listing])
    monkeypatch.setattr(feat_stale.db, "get_listing", lambda listing_id: listing)
    monkeypatch.setattr(feat_stale.listing_rules, "refresh_listing", lambda *args, **kwargs: None)
    monkeypatch.setattr(feat_stale.listing_rules, "change_listing_status", lambda *args, **kwargs: None)
    monkeypatch.setattr(feat_stale.feat_premium, "requires_tier", lambda uid, tier: False)

    for callback in ("stale:ok:listing-1", "stale:rented:listing-1",
                     "stale:unsure:listing-1", "stale:more:1"):
        query = _Query(callback)
        asyncio.run(feat_stale.stale_action_cb(SimpleNamespace(callback_query=query), None))
        assert query.edits
