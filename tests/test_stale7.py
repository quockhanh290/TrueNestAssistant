import asyncio
import importlib
from types import SimpleNamespace

import pytest
from listings import feat_stale


@pytest.fixture(autouse=True)
def _clean_stale_round():
    feat_stale._STALE_SESSIONS.clear()
    feat_stale.stale_review.delete_broker(707)


def _listing(number, broker_id=707):
    return {"id": f"stale7-{number}", "broker_id": broker_id}


def _buttons(markup):
    return [button for row in markup.inline_keyboard for button in row]


class _Query:
    def __init__(self, data, uid=707, message_id=7070):
        self.data = data
        self.from_user = SimpleNamespace(id=uid)
        self.message = SimpleNamespace(message_id=message_id)
        self.edits = []
        self.answers = []

    async def answer(self, *args, **kwargs):
        self.answers.append((args, kwargs))

    async def edit_message_text(self, text, **kwargs):
        self.edits.append((text, kwargs.get("reply_markup")))


def _run(query):
    asyncio.run(feat_stale.stale_action_cb(
        SimpleNamespace(callback_query=query), None))


def _setup(monkeypatch, listings):
    feat_stale._STALE_SESSIONS.clear()
    monkeypatch.setattr(feat_stale, "get_pronoun", lambda uid: "anh")
    monkeypatch.setattr(feat_stale, "_listing_brief",
                        lambda listing, now=None: listing["id"])
    monkeypatch.setattr(feat_stale, "_stale_for_broker",
                        lambda uid, path=None, now=None: list(listings))
    monkeypatch.setattr(
        feat_stale.db, "get_listing",
        lambda listing_id: next((l for l in listings if l["id"] == listing_id), None))


def test_stale_status_rebuilds_progress_after_module_restart(monkeypatch):
    """Skip #1, reload, OK #2: the next card is #3, never #1."""
    listings = [_listing(i) for i in (1, 2, 3)]
    _setup(monkeypatch, listings)
    monkeypatch.setattr(feat_stale.feat_premium, "requires_tier",
                        lambda uid, tier: False)
    monkeypatch.setattr(feat_stale.listing_rules, "refresh_listing",
                        lambda *args, **kwargs: listings.pop(1))
    monkeypatch.setattr(feat_stale.listing_rules, "change_listing_status",
                        lambda *args, **kwargs: None)

    first = _Query("stale:skip:stale7-1")
    _run(first)
    assert "stale7-2" in first.edits[-1][0]

    # A real restart reloads the module and loses the in-memory session.
    importlib.reload(feat_stale)
    _setup(monkeypatch, listings)
    monkeypatch.setattr(feat_stale.feat_premium, "requires_tier",
                        lambda uid, tier: False)
    monkeypatch.setattr(feat_stale.listing_rules, "refresh_listing",
                        lambda *args, **kwargs: listings.pop(1))

    second = _Query("stale:ok:stale7-2")
    _run(second)
    assert "stale7-3" in second.edits[-1][0]
    assert "stale7-1" not in second.edits[-1][0]


def test_invalid_old_stale_callback_is_explicitly_handled(monkeypatch):
    _setup(monkeypatch, [])
    query = _Query("stale:skip:stale7-gone")
    _run(query)
    assert any(kwargs.get("show_alert") for _, kwargs in query.answers)
    assert "Phiên cập nhật tin cũ" in query.edits[-1][0]


def test_foreign_broker_stale_callbacks_do_not_write(monkeypatch):
    listing = _listing(1, broker_id=707)
    _setup(monkeypatch, [listing])
    before = dict(listing)
    writes = []
    monkeypatch.setattr(feat_stale.feat_premium, "requires_tier",
                        lambda uid, tier: True)
    monkeypatch.setattr(feat_stale.listing_rules, "refresh_listing",
                        lambda *args, **kwargs: writes.append(("refresh", args)))
    monkeypatch.setattr(feat_stale.listing_rules, "change_listing_status",
                        lambda *args, **kwargs: writes.append(("status", args)))
    monkeypatch.setattr(feat_stale.feat_write, "generate_post",
                        lambda *args, **kwargs: writes.append(("rewrite", args)))

    for action in ("ok", "rented", "unsure", "rewrite"):
        query = _Query(f"stale:{action}:stale7-1", uid=808)
        _run(query)
        assert query.edits == []
    assert writes == []
    assert listing == before


def test_free_broker_gets_no_rewrite_button_on_last_listing(monkeypatch):
    listings = [_listing(1)]
    _setup(monkeypatch, listings)
    monkeypatch.setattr(feat_stale.feat_premium, "requires_tier",
                        lambda uid, tier: False)
    monkeypatch.setattr(feat_stale.listing_rules, "refresh_listing",
                        lambda *args, **kwargs: listings.clear())

    query = _Query("stale:ok:stale7-1")
    _run(query)
    callbacks = [button.callback_data for button in _buttons(query.edits[-1][1])]
    assert not any(callback == "stale:rewrite:stale7-1" for callback in callbacks)


def test_pro_can_rewrite_the_last_stale_listing(monkeypatch):
    listings = [_listing(1)]
    _setup(monkeypatch, listings)
    monkeypatch.setattr(feat_stale.feat_premium, "requires_tier",
                        lambda uid, tier: True)
    monkeypatch.setattr(feat_stale.listing_rules, "refresh_listing",
                        lambda *args, **kwargs: listings.clear())

    query = _Query("stale:ok:stale7-1")
    _run(query)
    markup = query.edits[-1][1]
    callbacks = [button.callback_data for button in _buttons(markup)]
    assert "stale:rewrite:stale7-1" in callbacks
    assert len(callbacks) <= 6
    assert all(len(row) <= 3 for row in markup.inline_keyboard)


def test_stale_callback_rebuilds_progress_after_restart(monkeypatch):
    listings = [_listing(i) for i in (1, 2, 3)]
    _setup(monkeypatch, listings)

    first = _Query("stale:skip:stale7-1")
    _run(first)
    assert "stale7-2" in first.edits[-1][0]

    importlib.reload(feat_stale)
    _setup(monkeypatch, listings)

    second = _Query("stale:skip:stale7-2")
    _run(second)
    assert "stale7-3" in second.edits[-1][0]
    assert "stale7-1" not in second.edits[-1][0]
