import asyncio
from types import SimpleNamespace

from listings import feat_stale
from db import remind_digests


def _buttons(markup):
    return [button for row in markup.inline_keyboard for button in row]


def test_stale_morning_brief_has_three_listing_actions():
    # Product source contract: db/remind_digests.py:98-105 reserves these actions.
    brief = remind_digests.build_morning_brief(
        "bạn", ["• Tin cần làm mới — 1 căn quá 14 ngày"], [],
        stale_count=1, stale_listing_ids=["tg:abc123"])

    actions = brief[1][:3]
    assert [item["text"] for item in actions] == ["Mở căn", "Vẫn còn", "Đã cho thuê"]
    assert actions[0]["web_app"] == "/listings/tg:abc123"
    assert actions[1]["callback_data"] == "stale:ok:tg:abc123"
    assert actions[2]["callback_data"] == "stale:rented:tg:abc123"
    assert len(brief[1]) <= 5  # db/remind_digests.py:110 keeps the pre-dashboard cap.


class _Query:
    def __init__(self, data):
        self.data = data
        self.from_user = SimpleNamespace(id=4404)
        self.message = SimpleNamespace(message_id=4404)
        self.edits = []
        self.answers = []

    async def answer(self, *args, **kwargs):
        self.answers.append((args, kwargs))

    async def edit_message_text(self, text, **kwargs):
        self.edits.append((text, kwargs.get("reply_markup")))


def _run(query):
    asyncio.run(feat_stale.stale_action_cb(SimpleNamespace(callback_query=query), None))


def test_stale_rented_callback_uses_shared_status_and_offers_deal(monkeypatch):
    listing = {"id": "r4-1", "broker_id": 4404}
    monkeypatch.setattr(feat_stale, "get_pronoun", lambda uid: "bạn")
    monkeypatch.setattr(feat_stale, "_stale_for_broker",
                        lambda uid, path=None, now=None: [listing])
    monkeypatch.setattr(feat_stale.db, "get_listing",
                        lambda listing_id: listing if listing_id == "r4-1" else None)
    calls = []
    monkeypatch.setattr(feat_stale.listing_rules, "change_listing_status",
                        lambda *args, **kwargs: calls.append((args, kwargs)) or
                        {"ok": True, "kind": "changed"})
    monkeypatch.setattr(feat_stale.deals, "offer_deal_after_status",
                        lambda *args: True)
    monkeypatch.setattr(feat_stale.feat_premium, "requires_tier",
                        lambda uid, tier: False)

    query = _Query("stale:rented:r4-1")
    _run(query)

    # Product source contract: feat_stale.py:435-438 writes rented through listing_rules.
    assert calls and calls[0][0][0:3] == (4404, "r4-1", "rented")
    callbacks = [button.callback_data for button in _buttons(query.edits[-1][1])]
    assert "deal:new" in callbacks  # feat_stale.py:476-480 uses the existing deal flow.

