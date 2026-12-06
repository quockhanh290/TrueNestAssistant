"""ACCEPTANCE FORMOFFER (docs/design/formoffer-2026-11-23.md) — viết trước, Codex không sửa.

Khanh 23/11 chọn B: form mini app lưu lần đầu một trong 4 trường mặc định -> bot mời
"… làm mặc định cho các tin sau?" qua Telegram, mỗi lần một câu, không mời lại.
"""
import asyncio
from collections import defaultdict
from contextlib import closing
from types import SimpleNamespace

import pytest

import db
from core import config

UID = 7_231_123
OTHER = 7_231_124


@pytest.fixture
def broker(tmp_path, monkeypatch):
    path = str(tmp_path / "formoffer.sqlite")
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setenv("BOT_DB_PATH", path)
    db.init_db()
    db.get_or_create_broker(UID, "formoffer", "Anh Form")
    db.update_broker(UID, pronoun="anh", phone="0905123458", display_name="Anh Form")
    db.get_or_create_broker(OTHER, "formoffer2", "Chi Khac")
    return UID


def _ld():
    from db import listing_defaults
    return listing_defaults


def _pet(ld):
    return ld.choices("pet_policy")[0][0]


def _listing(owner=UID, **extra):
    parsed = {"price_vnd": 12_000_000, "primary_phone": "0905123456",
              "district": "Hải Châu", "property_type": "apartment", "bedrooms": 1}
    parsed.update(extra)
    return db.create_listing(owner, status="submitted", photo_file_ids=["photo"], parsed=parsed)


def _put(lid, fields, uid=UID):
    from webapp import server
    path = f"/api/listing/{lid}"
    for route in server.ROUTES:
        params = route.match("PUT", path)
        if params is not None:
            data, code = route.fn(server.Req(uid, params, {}, {"fields": fields}))[:2]
            return code, data
    raise AssertionError("no PUT /api/listing/{id} route")


def _offer_rows():
    return [n for n in db.pop_unsent_notifications() if n["ntype"] == "listing_default_offer"]


def _payload(n):
    import json
    p = n["payload"]
    return json.loads(p) if isinstance(p, str) else p


def _offered(uid=UID):
    from db.core import connect
    ld = _ld()
    with closing(connect()) as conn:
        ld.migrate(conn)
        return {r["field"] for r in conn.execute(
            "SELECT field FROM broker_listing_default_offers WHERE broker_id = ?", (uid,))}


class _Bot:
    def __init__(self):
        self.sent = []

    async def send_message(self, chat_id, text, **kw):
        self.sent.append((chat_id, text, kw))
        return SimpleNamespace(message_id=len(self.sent))


def _bot_ctx():
    return SimpleNamespace(bot=_Bot(), application=SimpleNamespace(user_data=defaultdict(dict)))


def _run_outbox(ctx):
    from broker_clients import feat_match
    asyncio.run(feat_match.process_outbox_notifications(ctx, _release_expired=False))


def _buttons(kw):
    markup = kw.get("reply_markup")
    return [b.callback_data for row in markup.inline_keyboard for b in row] if markup else []


def _invites(ctx):
    return [s for s in ctx.bot.sent if "làm mặc định" in s[1]]


# ------------------------------------------------------------------ F1 phía web

def test_f1_form_save_queues_one_outbox_offer_in_field_order_without_marking(broker):
    ld = _ld()
    lid = _listing()
    code, _ = _put(lid, {"pet_policy": _pet(ld), "deposit_months": 2, "bedrooms": 2})
    assert code == 200
    rows = _offer_rows()
    assert len(rows) == 1, rows
    p = _payload(rows[0])
    assert int(p["broker_id"]) == UID
    assert [list(x) for x in p["offers"]] == [["deposit_months", "2"], ["pet_policy", _pet(ld)]]
    assert _offered() == set(), "web must not mark 'offered' — the bot marks it when it really sends"


def test_f1_no_offer_for_existing_default_already_offered_unchanged_or_other_fields(broker):
    ld = _ld()
    ld.set_default(UID, "deposit_months", "1")
    ld.offer_after_answer(UID, "min_lease_months", "6")          # đã mời trước đây (kể cả bấm Không)
    lid = _listing(pet_policy=_pet(ld))
    code, _ = _put(lid, {"deposit_months": 3, "min_lease_months": 12,
                         "pet_policy": _pet(ld), "bedrooms": 3})
    assert code == 200
    assert _offer_rows() == []


def test_f1_value_outside_the_choices_is_not_offered(broker):
    lid = _listing()
    code, _ = _put(lid, {"min_lease_months": 5})                 # 5 tháng không nằm trong lựa chọn
    assert code == 200
    assert _offer_rows() == []


def test_f1_offer_rule_lives_in_listing_defaults_and_is_read_only(broker):
    ld = _ld()
    assert hasattr(ld, "offer_candidates"), "one read-only rule shared by web and bot"
    got = ld.offer_candidates(UID, [("deposit_months", 1.0), ("bedrooms", 2), ("min_lease_months", "5")])
    assert [list(x) for x in got] == [["deposit_months", "1"]]
    assert _offered() == set()


# ------------------------------------------------------------------ F2 phía bot

def test_f2_bot_sends_only_the_first_offer_then_the_next_after_a_tap(broker):
    from intake import feat_intake
    ld = _ld()
    db.queue_notification("listing_default_offer",
                          payload={"broker_id": UID,
                                   "offers": [["deposit_months", "2"], ["pet_policy", _pet(ld)]]})
    ctx = _bot_ctx()
    _run_outbox(ctx)
    inv = _invites(ctx)
    assert len(inv) == 1, [s[1] for s in ctx.bot.sent]
    chat_id, text, kw = inv[0]
    assert chat_id == UID and "Cọc 2 tháng" in text
    assert _buttons(kw) == ["ldef:set:deposit_months:2", "ldef:no:deposit_months", "ldef:stop:deposit_months"]
    assert _offered() == {"deposit_months"}
    ud = ctx.application.user_data[UID]
    assert [list(x) for x in ud.get("pending_default_offers", [])] == [["pet_policy", _pet(ld)]]

    replies = []

    async def _noop(*a, **k):
        return None

    async def _reply(text, **kw):
        replies.append((text, kw))

    q = SimpleNamespace(from_user=SimpleNamespace(id=UID), data="ldef:set:deposit_months:2",
                        answer=_noop, edit_message_text=_noop,
                        message=SimpleNamespace(reply_text=_reply))
    asyncio.run(feat_intake.ldef_cb(SimpleNamespace(callback_query=q), SimpleNamespace(user_data=ud)))
    assert ld.get_defaults(UID) == {"deposit_months": "2"}
    assert len(replies) == 1 and "làm mặc định" in replies[0][0]
    assert _buttons(replies[0][1])[0] == f"ldef:set:pet_policy:{_pet(ld)}"
    assert _offered() == {"deposit_months", "pet_policy"}


def test_f2_held_while_a_missing_field_question_is_open(broker):
    db.queue_notification("listing_default_offer",
                          payload={"broker_id": UID, "offers": [["deposit_months", "2"]]})
    ctx = _bot_ctx()
    ctx.application.user_data[UID]["awaiting"] = {"listing_id": 1, "field": "price_vnd"}
    _run_outbox(ctx)
    assert _invites(ctx) == []
    assert _offered() == set()
    assert [list(x) for x in ctx.application.user_data[UID]["pending_default_offers"]] == [["deposit_months", "2"]]


def test_f2_offer_made_meanwhile_is_skipped_and_nothing_is_sent_twice(broker):
    ld = _ld()
    ld.set_default(UID, "deposit_months", "1")                   # đặt bằng /macdinh trước khi bot gửi
    db.queue_notification("listing_default_offer",
                          payload={"broker_id": UID,
                                   "offers": [["deposit_months", "2"], ["min_lease_months", "6"]]})
    ctx = _bot_ctx()
    _run_outbox(ctx)
    inv = _invites(ctx)
    assert len(inv) == 1 and _buttons(inv[0][2])[0] == "ldef:set:min_lease_months:6"
    db.queue_notification("listing_default_offer",
                          payload={"broker_id": UID, "offers": [["min_lease_months", "6"]]})
    _run_outbox(ctx)
    assert len(_invites(ctx)) == 1


def test_f2_end_to_end_form_save_reaches_the_broker_chat(broker):
    lid = _listing()
    assert _put(lid, {"min_lease_months": 6})[0] == 200
    ctx = _bot_ctx()
    _run_outbox(ctx)
    inv = _invites(ctx)
    assert len(inv) == 1 and inv[0][0] == UID
    assert _buttons(inv[0][2]) == ["ldef:set:min_lease_months:6", "ldef:no:min_lease_months", "ldef:stop:min_lease_months"]
