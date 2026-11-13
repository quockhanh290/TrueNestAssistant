"""Bot/server wiring for the shared listing photo policy."""
import asyncio

import pytest

from core import config
import db
import db.matching as matching
import db.send_rules as send_rules
from intake import feat_intake
from listings import feat_listings
from media import listing_photos
from media import photo_rules
from core.utils import _addphoto_pending


class _Bot:
    def __init__(self):
        self.messages = []

    async def send_message(self, chat_id, text, **_kwargs):
        self.messages.append((chat_id, text))

    async def send_chat_action(self, *_args, **_kwargs):
        return None


class _Ctx:
    def __init__(self):
        self.bot = _Bot()
        self.user_data = {}


class _Message:
    def __init__(self):
        self.replies = []

    async def reply_text(self, text, **_kwargs):
        self.replies.append(text)


class _Update:
    def __init__(self):
        self.effective_user = type("User", (), {"id": 901})()
        self.message = _Message()


async def _noop():
    return None


@pytest.fixture
def wired_db(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "wired.db"))
    db.init_db()
    db.get_or_create_broker(901, "broker", "Broker")
    db.set_tier(901, "pro")
    return 901


def _listing(uid, *, status="submitted", photos=1):
    return db.create_listing(
        uid, status=status, photo_file_ids=[f"p{i}" for i in range(photos)],
        parsed={"price_vnd": 12_000_000, "district": "Sơn Trà", "bedrooms": 2})


def test_bot_intake_zero_photo_does_not_create_listing_and_guided_has_no_skip(
        wired_db, monkeypatch):
    ctx = _Ctx()
    created = []
    monkeypatch.setattr(feat_intake.db, "create_listing",
                        lambda *args, **kwargs: created.append((args, kwargs)))

    asyncio.run(feat_intake._process_buffer(
        wired_db, {"texts": ["Cho thuê 12tr Sơn Trà"], "photos": [],
                   "chat_id": wired_db}, ctx))

    assert created == []
    assert ctx.bot.messages[-1][1] != photo_rules.REASON_MESSAGES["no_photo"]
    # The notice names the kept post since the owner popup of 06/11.
    kept = feat_intake.db.list_paste_drafts(wired_db)[0]
    assert ctx.bot.messages[-1][1] == feat_intake._kept_notice(kept, broker_id=wired_db)
    text, markup = feat_intake._guided_step_content({"step": feat_intake.GUIDED_STEPS.index("photos"),
                                                      "answers": {}})
    assert "Không có ảnh" not in text
    assert all(button.callback_data != "guided:nophoto"
               for row in markup.inline_keyboard for button in row)


def test_intake_keeps_first_twenty_and_reports_overflow(wired_db, monkeypatch):
    ctx = _Ctx()
    seen = {}
    monkeypatch.setattr(feat_intake.db, "get_broker_phone", lambda *_: None)
    monkeypatch.setattr(feat_intake.db, "create_listing",
                        lambda _uid, **kwargs: (seen.setdefault("photos", kwargs["photos"]), []))
    row = {"id": "tg:captured", "photo_file_ids": list(range(20)),
           "photo_urls": [], "parsed": {}, "missing_fields": []}
    monkeypatch.setattr(feat_intake.db, "get_listing", lambda *_: row)
    monkeypatch.setattr(feat_intake, "_confirm_summary", lambda *_args, **_kwargs: ("ok", None))

    async def no_sleep(*_args):
        return None
    monkeypatch.setattr(feat_intake.asyncio, "sleep", no_sleep)

    asyncio.run(feat_intake._process_buffer(
        wired_db, {"texts": ["Cho thuê 12tr Sơn Trà"],
                   "photos": [str(i) for i in range(21)], "chat_id": wired_db}, ctx))

    entries = listing_photos.list_entries({"photos": seen["photos"]})
    assert [entry["telegram_file_id"] for entry in entries] == [str(i) for i in range(20)]
    assert any(text == photo_rules.REASON_MESSAGES["too_many"]
               for _chat, text in ctx.bot.messages)


@pytest.mark.parametrize("status", ("submitted", "deposited", "rented"))
def test_delete_last_photo_keeps_status(status, wired_db):
    listing_id = _listing(wired_db, status=status, photos=1)
    db.update_listing(listing_id, photo_urls=["/media/" + "a" * 32 + ".jpg"])
    update, ctx = _Update(), _Ctx()
    asyncio.run(feat_listings._handle_photo_delete_answer(
        update, ctx, {"listing_id": listing_id, "page": 0, "filt": "s:a"}, "1"))
    ids = [e["id"] for e in listing_photos.list_entries(db.get_listing(listing_id))
           if listing_photos.telegram_media(e)]
    mask, sig = photo_rules.delete_choice_token(ids, [1])
    user = type("User", (), {"id": 901})()
    query = type("Query", (), {
        "data": f"photos:del:{listing_id}:{mask}:{sig}", "from_user": user,
        "answer": staticmethod(lambda *a, **k: _noop()),
        "edit_message_text": staticmethod(lambda *a, **k: _noop())})()
    asyncio.run(feat_listings.photo_delete_confirm_cb(
        type("Upd", (), {"callback_query": query})(), ctx))

    row = db.get_listing(listing_id)
    assert row["status"] == status
    assert row["photo_file_ids"] == row["photo_urls"] == []


def test_zero_photo_listing_is_hidden_refused_then_reenabled(wired_db):
    listing_id = _listing(wired_db, photos=0)
    client_id = db.create_client(wired_db, name="Lan")
    row = db.get_listing(listing_id)

    assert not matching.is_sendable(row)
    refusal = send_rules.send_refusal(wired_db, [listing_id], client_id)
    assert refusal == {"kind": "no_photo",
                       "text_vi": photo_rules.REASON_MESSAGES["no_photo"]}
    assert listing_id not in [item["listing"]["id"] for item in
                              matching.client_matches(wired_db, db.get_client(client_id))["items"]]

    _addphoto_pending[wired_db] = {"listing_id": listing_id,
                                   "photos": ["restored"],
                                   "captions": [], "task": None}
    asyncio.run(feat_listings._commit_addphotos(wired_db, wired_db, _Ctx()))
    assert matching.is_sendable(db.get_listing(listing_id))
    assert send_rules.send_refusal(wired_db, [listing_id], client_id) is None


def test_listing_with_photos_remains_sendable(wired_db):
    listing_id = _listing(wired_db, photos=2)
    assert matching.is_sendable(db.get_listing(listing_id))
