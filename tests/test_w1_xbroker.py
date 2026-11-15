import asyncio
import time

from core import config
import db
from broker_clients import feat_match

from db.match import create_match_request, get_match_request, request_summary_line


class _Bot:
    def __init__(self, edit_error=None):
        self.sent = []
        self.edits = []
        self.edit_error = edit_error

    async def send_message(self, *args, **kwargs):
        self.sent.append(kwargs)

    async def edit_message_text(self, *args, **kwargs):
        self.edits.append(kwargs)
        if self.edit_error:
            raise self.edit_error


class _Ctx:
    def __init__(self, edit_error=None):
        self.bot = _Bot(edit_error)
        self.user_data = {}


def _setup(tmp_path, monkeypatch):
    path = str(tmp_path / "w1_xbroker.sqlite")
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setenv("BOT_DB_PATH", path)
    monkeypatch.setattr(config, "BROKER_GROUP_ID", 246810)
    db.init_db()
    for uid in (4101, 4102):
        db.get_or_create_broker(uid, f"b{uid}", f"B{uid}")
    db.create_listing(4102, status="submitted", parsed={
        "price_vnd": 12_000_000, "bedrooms": 2, "district": "Hải Châu"},
        raw_text="x" * 80, photo_file_ids=["1", "2", "3"])
    cid = db.create_client(4101, name="Lan", requirements={
        "bedrooms": 2, "district": "Hải Châu", "min_price": 10_000_000,
        "max_price": 15_000_000})
    rid = create_match_request(4101, cid, "2PN · Hải Châu")
    db.update_match_request(rid, group_message_id=13579, path=path)
    return path, cid, rid


def _tick(ctx, monkeypatch):
    now = time.time() + 301
    monkeypatch.setattr(time, "time", lambda: now)
    asyncio.run(feat_match.process_outbox_notifications(ctx))


def test_requirement_change_edits_the_existing_group_message(tmp_path, monkeypatch):
    path, cid, _ = _setup(tmp_path, monkeypatch)
    ctx = _Ctx()
    db.update_client(cid, path=path, bedrooms=3)
    _tick(ctx, monkeypatch)
    assert ctx.bot.edits[0]["chat_id"] == 246810  # feat_match.py:820 group destination
    assert ctx.bot.edits[0]["message_id"] == 13579  # db/match.py:365 group_message_id
    assert "Đã cập nhật nhu cầu" in ctx.bot.edits[0]["text"]  # feat_match.py:824 marker


def test_group_edit_failure_does_not_drop_owner_notice(tmp_path, monkeypatch):
    path, cid, _ = _setup(tmp_path, monkeypatch)
    ctx = _Ctx(RuntimeError("message is not modified"))
    db.update_client(cid, path=path, bedrooms=3)
    _tick(ctx, monkeypatch)
    assert any(item.get("chat_id") == 4101 and "cập nhật nhu cầu" in item.get("text", "")
               for item in ctx.bot.sent)  # feat_match.py:829 owner notification


def test_closed_request_buttons_refuse_with_closed_text(tmp_path, monkeypatch):
    path, _, rid = _setup(tmp_path, monkeypatch)
    db.close_match_request(rid, reason="closed_by_owner", path=path)

    class Query:
        def __init__(self, data):
            self.data = data
            self.from_user = type("U", (), {"id": 4101})()
            self.edited = []

        async def answer(self):
            pass

        async def edit_message_text(self, text, **kwargs):
            self.edited.append(text)

    for callback in (f"mresp:view:{rid}", f"mresp:msg:{rid}:4102"):
        q = Query(callback)
        update = type("U", (), {"callback_query": q})()
        handler = (feat_match.match_responses_view
                   if ":view:" in callback else feat_match.match_relay_prompt)
        asyncio.run(handler(update, _Ctx()))
        assert q.edited and "đã đóng" in q.edited[-1].lower()  # db/match.py:946 closed refusal


def test_request_summary_uses_min_max_range_with_main_separator(tmp_path, monkeypatch):
    path, cid, _ = _setup(tmp_path, monkeypatch)
    summary = request_summary_line({"client_id": cid}, path=path)
    assert "10tr-15tr" in summary  # db/match.py:88-91 range format
    assert " · " in summary  # db/match.py:96 main summary separator
