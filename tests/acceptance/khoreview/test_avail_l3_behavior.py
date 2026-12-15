"""AVAIL L3 — test HÀNH VI (11/12/2026, viết đỏ trước, sau soát code chặn gộp lượt 3).

Bàn giao: lỗi 2 (tự xác nhận lách trạng thái / cổng nợ phí), lỗi 3 (AVAIL tắt phải như origin/main), lỗi 4 (bot không
hỏi: /send, Thư ký, A13 inline, A1c), mục 5 (lỗi giữa confirm_before_share, error_vi rỗng, ask trùng).
Mọi ca CHẠY mã thật: hàm miền, webapp.api, và handler bot thật lấy từ bot.main() (Application giả, như
tests/acceptance/askq) với update giả; tin bot đi qua hai làn gửi thật (feat_match.send_outbox_notifications,
feat_renter_dispatch.send_tick). Không dò chữ trong nguồn.
Câu chữ: so với APPROVED của test_avail_l3.py (= db/availability_text.py, Khanh duyệt 10/12).

ACCEPTANCE FILE: người sửa code làm các ca này xanh bằng cách đổi mã sản phẩm, không sửa tệp này.

Hợp đồng GIẢ ĐỊNH ở đây (spec/api_l3 không ghi):
- Bot /send, chế độ ask: bấm «Xong» (send2client:done) -> tin/khung có câu A7 và nút A8, A9 từng căn, S4; chưa tạo trang,
  chưa đổi căn. Bấm A9 một căn = căn đó đã thuê (bỏ khỏi gửi), câu hỏi còn lại; bấm A8 = gửi các căn còn lại; sau A8 có
  A12 rồi tin soạn sẵn. S4 = lưu «không hỏi nữa» + câu S5.
- Thư ký, chế độ ask: bấm «Gửi căn phù hợp» chưa gửi cho khách; MG nhận câu A7 + nút như trên; bấm A8 mới gửi.
- A13 / A1c: tin cho MG (gửi thẳng hoặc qua outbox) có đúng câu và hai nút [A3, A2]; bấm nút qua handler đăng ký trong
  bot.main() -> answer_ask (A4/A5), bấm lại -> A16.
- Một câu hỏi mở cho mỗi (MG, căn): gọi lại không tạo ask thứ hai.
"""
import asyncio
import itertools
import json
from types import SimpleNamespace

import pytest

from khoreview_harness import A, B, world, app  # noqa: F401
from test_avail_l3 import (  # noqa: F401  (on = fixture)
    BASE, PHOTOS, PHOTOS_X, T, _add, _age, _asks, _can, _fresh_now, _pages, _refresh_log, _second, on, trio,
)


def av():
    from db import availability
    return availability


# ---- bot giả + bấm nút qua handler thật ----------------------------------------------------------------------------

_MID = itertools.count(610001)


class Bot:
    """Ghi mọi lời gọi; send_message nhận cả kiểu gọi vị trí lẫn từ khoá (feat_tg_business.send_text)."""

    def __init__(self):
        self.calls = []

    async def send_message(self, chat_id=None, text=None, reply_markup=None, **kw):
        mid = next(_MID)
        self.calls.append({"method": "send_message", "chat_id": chat_id, "text": text or "", "markup": reply_markup,
                           "kw": kw, "message_id": mid})
        return SimpleNamespace(message_id=mid, chat_id=chat_id, chat=SimpleNamespace(id=chat_id))

    def __getattr__(self, name):
        if name.startswith("_"):
            raise AttributeError(name)

        async def rec(*a, **kw):
            mid = next(_MID)
            text = kw.get("text") or kw.get("caption") or ""
            self.calls.append({"method": name, "chat_id": kw.get("chat_id", a[0] if a else None), "text": text,
                               "markup": kw.get("reply_markup"), "kw": kw, "message_id": mid})
            return SimpleNamespace(message_id=mid)
        return rec

    def to(self, uid):
        return [c for c in self.calls if c["chat_id"] == uid and not c["kw"].get("business_connection_id")]

    def business(self):
        return [c for c in self.calls if c["kw"].get("business_connection_id")]


class _User:
    def __init__(self, uid):
        self.id = uid
        self.username = f"u{uid}"
        self.first_name = "Linh"
        self.last_name = None
        self.full_name = "Linh"
        self.is_bot = False
        self.language_code = "vi"


class _Chat:
    def __init__(self, cid):
        self.id = cid
        self.type = "private"
        self.title = None
        self.username = None

    async def send_action(self, *a, **k):
        return None


class _Msg:
    def __init__(self, bot, uid, message_id):
        self._bot = bot
        self.message_id = message_id
        self.chat = _Chat(uid)
        self.chat_id = uid
        self.from_user = _User(uid)
        self.text = ""
        self.caption = None
        self.reply_to_message = None

    async def reply_text(self, text, reply_markup=None, **kw):
        return await self._bot.send_message(chat_id=self.chat.id, text=text, reply_markup=reply_markup, **kw)

    async def reply_html(self, text, reply_markup=None, **kw):
        return await self.reply_text(text, reply_markup=reply_markup, **kw)

    async def edit_text(self, text, reply_markup=None, **kw):
        self._bot.calls.append({"method": "edit_message_text", "chat_id": self.chat.id, "text": text,
                                "markup": reply_markup, "kw": kw, "message_id": self.message_id})
        return self

    async def edit_reply_markup(self, reply_markup=None, **kw):
        self._bot.calls.append({"method": "edit_message_reply_markup", "chat_id": self.chat.id, "text": "",
                                "markup": reply_markup, "kw": kw, "message_id": self.message_id})
        return self

    async def delete(self, *a, **k):
        return True


class _Query:
    def __init__(self, bot, uid, data, message_id):
        self._bot = bot
        self.id = "q%d" % next(_MID)
        self.data = data
        self.from_user = _User(uid)
        self.message = _Msg(bot, uid, message_id)

    async def answer(self, text=None, show_alert=False, **kw):
        self._bot.calls.append({"method": "answer_callback_query", "chat_id": None, "text": text or "",
                                "markup": None, "kw": dict(kw, show_alert=show_alert), "message_id": None})

    async def edit_message_text(self, text, reply_markup=None, **kw):
        self._bot.calls.append({"method": "edit_message_text", "chat_id": self.from_user.id, "text": text,
                                "markup": reply_markup, "kw": kw, "message_id": self.message.message_id})

    async def edit_message_reply_markup(self, reply_markup=None, **kw):
        self._bot.calls.append({"method": "edit_message_reply_markup", "chat_id": self.from_user.id, "text": "",
                                "markup": reply_markup, "kw": kw, "message_id": self.message.message_id})


class _Update:
    _ids = itertools.count(880000)

    def __init__(self, query):
        self.update_id = next(_Update._ids)
        self.callback_query = query
        self.message = None
        self.edited_message = None
        self.inline_query = None
        self.chosen_inline_result = None
        self.effective_user = query.from_user
        self.effective_chat = query.message.chat
        self.effective_message = query.message


def ctx_for(bot):
    return SimpleNamespace(bot=bot, user_data={}, chat_data={}, bot_data={}, args=[], application=None,
                           job_queue=None, job=None)


_HANDLERS = []


@pytest.fixture
def handlers(monkeypatch, world):
    """Mọi CallbackQueryHandler mà bot.main() đăng ký (mọi group, đúng thứ tự), lấy bằng Application giả."""
    if _HANDLERS:
        return _HANDLERS
    import bot as botmod
    from core import config
    from telegram.ext import CallbackQueryHandler
    import db.core as dbcore
    found = []
    order = itertools.count()

    class _Jobs:
        def __getattr__(self, _n):
            return lambda *a, **k: None

    class _App:
        job_queue = _Jobs()
        bot = None

        def add_handler(self, handler, group=0, *a, **k):
            if isinstance(handler, CallbackQueryHandler):
                found.append((group, next(order), handler))

        def add_handlers(self, hs, group=0, *a, **k):
            pairs = hs.items() if isinstance(hs, dict) else [(group, hs)]
            for g, lst in pairs:
                for one in lst:
                    self.add_handler(one, g)

        def __getattr__(self, _n):
            return lambda *a, **k: None

    class _Builder:
        def __getattr__(self, _n):
            return lambda *a, **k: self

        def build(self):
            return _App()

    class _Application:
        @staticmethod
        def builder():
            return _Builder()

    monkeypatch.setattr(botmod, "Application", _Application)
    monkeypatch.setattr(botmod, "_single_instance_lock", lambda: None)
    monkeypatch.setattr(dbcore, "enable_connection_pool", lambda *a, **k: None)
    monkeypatch.setattr(botmod.listing_parser, "enable_parse_cache", lambda *a, **k: None)
    monkeypatch.setattr(config, "BOT_TOKEN", "111111:AVAIL_L3_TEST")
    botmod.main()
    assert found, "bot.main() không đăng ký CallbackQueryHandler nào"
    _HANDLERS.extend(sorted(found, key=lambda x: (x[0], x[1])))
    return _HANDLERS


def _matches(handler, data):
    pat = getattr(handler, "pattern", None)
    if pat is None:
        return True
    if hasattr(pat, "match"):
        return bool(pat.match(data))
    if callable(pat):
        return bool(pat(data))
    return False


async def _drain():
    for _ in range(25):
        await asyncio.sleep(0)


def tap(handlers, bot, uid, data, ctx, message_id=1):
    """MG bấm nút callback `data`: như PTB, mỗi group chạy handler đầu tiên khớp; ApplicationHandlerStop dừng hẳn."""
    from telegram.ext import ApplicationHandlerStop
    assert data, "nút không có callback_data"
    upd = _Update(_Query(bot, uid, data, message_id))
    cursor = len(bot.calls)
    groups = sorted({g for g, _, _ in handlers})

    async def go():
        for g in groups:
            pick = next((h for gg, _, h in handlers if gg == g and _matches(h, data)), None)
            if pick is None:
                continue
            try:
                await pick.callback(upd, ctx)
            except ApplicationHandlerStop:
                break
        await _drain()
    asyncio.run(go())
    return bot.calls[cursor:]


def deliver(bot, monkeypatch):
    """Hai làn gửi thật của bot môi giới (outbox_notifications và send_queue). Giờ yên lặng của MG tắt để ca không phụ
    thuộc giờ máy chạy."""
    from db import notify as db_notify
    monkeypatch.setattr(db_notify, "outbox_quiet_due", lambda *a, **k: None, raising=False)
    from broker_clients import feat_match
    from renter import feat_renter_dispatch
    errors = []
    for fn in (feat_match.send_outbox_notifications, feat_renter_dispatch.send_tick):
        for _ in range(2):
            try:
                asyncio.run(fn(ctx_for(bot)))
            except Exception as exc:                                 # noqa: BLE001 - ghi lại, ca vẫn đo tin gửi
                errors.append(repr(exc)[:160])
    return errors


def buttons(call):
    rows = getattr(call.get("markup"), "inline_keyboard", None) or []
    return [b for row in rows for b in row]


def calls_with(bot, uid, text):
    return [c for c in bot.to(uid) if text in (c["text"] or "")]


def button(calls, label):
    for c in reversed(calls):
        for b in buttons(c):
            if b.text == label:
                return b
    raise AssertionError(f"không có nút {label!r} trong {[[b.text for b in buttons(c)] for c in calls]}")


def texts(calls):
    return [(c["text"] or "")[:90] for c in calls]


def _open_asks(world, lid):
    return [a for a in _asks(world) if a["listing_id"] == lid and a["answered_at"] is None]


def _state1(world, lid):
    row = world.listing(lid)
    return row["status"], row.get("confirmed_at")


# =====================================================================================================================
# LỖI 2: chế độ «Luôn coi là còn trống» không được hồi sinh căn đã xoá / đã thuê / chưa đăng
# =====================================================================================================================

NOT_LIVE = ["deleted", "rented", "draft", "pending_info", "expired"]


@pytest.mark.parametrize("status", NOT_LIVE)
def test_l2_share_auto_never_changes_a_listing_that_is_not_submitted(world, on, status):
    _add(world, "kz", A, PHOTOS_X, status=status)
    _age(world, "kz", 9)
    before = _state1(world, "kz")
    av().share_auto(A, ["kz"])
    assert _state1(world, "kz") == before, f"share_auto đổi căn {status}: {before} -> {_state1(world, 'kz')}"


@pytest.mark.parametrize("status", ["deleted", "rented"])
def test_l2_web_share_in_auto_mode_does_not_revive_the_listing(world, on, status):
    from webapp import api
    trio(world)
    _add(world, "kz", A, PHOTOS_X, status=status)
    _age(world, "kz", 9)
    av().set_share_mode(A, "auto")
    before = _state1(world, "kz")
    api.create_share(A, ["ka", "kz"])
    assert _state1(world, "kz") == before
    assert world.listing("kz")["status"] == status


def test_l2_copy_link_in_auto_mode_does_not_revive_a_rented_listing(world, on):
    from webapp import api
    _add(world, "kz", A, PHOTOS_X, status="rented")
    _age(world, "kz", 9)
    av().set_share_mode(A, "auto")
    before = _state1(world, "kz")
    api.listing_link(A, "kz", {})
    assert _state1(world, "kz") == before


def test_l2_share_auto_still_confirms_a_live_listing(world, on):
    """Chứng minh ca trên không rỗng: căn đang đăng vẫn được xác nhận (E8)."""
    trio(world, days=6)
    assert av().share_auto(A, ["ka"]) == ["ka"] and _fresh_now(world, "ka")


# =====================================================================================================================
# LỖI 3: AVAIL tắt -> như origin/main (inline không tăng lượt xem, không tạo ask, không có tin)
# =====================================================================================================================

@pytest.fixture
def off(monkeypatch):
    monkeypatch.setenv("AVAIL_ENABLED", "0")
    from db import send_rules
    monkeypatch.setattr(send_rules, "public_base_url", lambda: BASE)


def _inline_card(world):
    from broker_clients import feat_inline
    cards = feat_inline.build_cards(A, feat_inline.search_own_listings(A, ""))
    assert cards, "fixture: không có thẻ inline"
    return cards[0]["id"]


def _choose(result_id, bot):
    from broker_clients import feat_inline
    chosen = SimpleNamespace(result_id=result_id, from_user=SimpleNamespace(id=A), query="", inline_message_id=None)
    asyncio.run(feat_inline.chosen_inline_result_handler(SimpleNamespace(chosen_inline_result=chosen),
                                                         ctx_for(bot)))


def _views(world):
    return {r["token"]: r["view_count"] for r in world.rows("SELECT token, view_count FROM share_pages")}


def test_l3_off_inline_chosen_does_not_bump_view_count_nor_ask(world, off, monkeypatch):
    _add(world, "ka", A, PHOTOS)
    rid = _inline_card(world)
    views = _views(world)
    assert views, "fixture: thẻ inline phải có trang /s/"
    bot = Bot()
    _choose(rid, bot)
    deliver(bot, monkeypatch)
    assert _views(world) == views, "chọn kết quả inline đã tăng view_count (khác origin/main)"
    assert _asks(world) == []
    assert not calls_with(bot, A, T("A13", ban="Bạn", can=_can(world, "ka")))


def test_l3_on_inline_chosen_does_not_bump_view_count_either(world, on):
    """Gửi inline không phải lượt khách xem trang: view_count chỉ tăng khi trang /s/ được mở."""
    _add(world, "ka", A, PHOTOS)
    rid = _inline_card(world)
    views = _views(world)
    _choose(rid, Bot())
    assert _views(world) == views


def test_l3_off_inline_followup_creates_no_ask(world, off):
    _add(world, "ka", A, PHOTOS)
    assert av().inline_followup(A, "ka") is None
    assert _asks(world) == []


def test_l3_off_client_report_creates_no_ask(world, off):
    _add(world, "ka", A, PHOTOS)
    from db import share
    token = share.create_share_page(A, ["ka"], path=world.path)
    share.create_listing_report(token, "ka", A, "rented", path=world.path)
    assert _asks(world) == []


# =====================================================================================================================
# LỖI 4a: A13 sau khi gửi inline — tin thật cho MG, nút thật, bấm ghi đúng
# =====================================================================================================================

def test_l4_inline_chosen_sends_a13_with_two_buttons_and_tap_rents(world, on, handlers, monkeypatch):
    _add(world, "ka", A, PHOTOS)
    _age(world, "ka", 5)
    rid = _inline_card(world)
    bot = Bot()
    _choose(rid, bot)
    deliver(bot, monkeypatch)
    want = T("A13", ban="Bạn", can=_can(world, "ka"))
    got = calls_with(bot, A, want)
    assert len(got) == 1, texts(bot.to(A))
    assert [b.text for b in buttons(got[0])] == [T("A3"), T("A2")]
    assert len(_open_asks(world, "ka")) == 1
    ctx = ctx_for(bot)
    out = tap(handlers, bot, A, button(got, T("A2")).callback_data, ctx, got[0]["message_id"])
    assert world.listing("ka")["status"] == "rented"
    assert any(T("A5", can=_can(world, "ka")) in (c["text"] or "") for c in out), texts(out)
    assert _open_asks(world, "ka") == []
    again = tap(handlers, bot, A, button(got, T("A3")).callback_data, ctx, got[0]["message_id"])
    assert any(T("A16") in (c["text"] or "") for c in again), texts(again)
    assert world.listing("ka")["status"] == "rented"


def test_l4_inline_chosen_in_auto_mode_sends_no_question(world, on, monkeypatch):
    _add(world, "ka", A, PHOTOS)
    _age(world, "ka", 5)
    av().set_share_mode(A, "auto")
    rid = _inline_card(world)
    bot = Bot()
    _choose(rid, bot)
    deliver(bot, monkeypatch)
    assert not calls_with(bot, A, T("A13", ban="Bạn", can=_can(world, "ka")))
    assert _asks(world) == [] and _fresh_now(world, "ka")


# =====================================================================================================================
# LỖI 4b: A1c — khách báo «đã có người thuê» (/s/ và debrief) -> tin cho MG chủ căn, nút trả lời
# =====================================================================================================================

def _report_rented(world, lid="ka"):
    from db import share
    token = share.create_share_page(A, [lid], path=world.path)
    share.create_listing_report(token, lid, A, "rented", path=world.path)


@pytest.mark.parametrize("door", ["report", "debrief"])
def test_l4_a1c_reaches_the_owner_with_buttons_and_available_answer_confirms(world, on, handlers, monkeypatch, door):
    trio(world, days=5)
    if door == "report":
        _report_rented(world)
    else:
        av().client_said_rented("ka", "debrief")
    bot = Bot()
    deliver(bot, monkeypatch)
    want = T("A1c", can=_can(world, "ka"))
    got = calls_with(bot, A, want)
    assert len(got) == 1, texts(bot.to(A))
    assert [b.text for b in buttons(got[0])] == [T("A3"), T("A2")]
    assert not calls_with(bot, B, want), "A1c chỉ gửi MG chủ căn"
    out = tap(handlers, bot, A, button(got, T("A3")).callback_data, ctx_for(bot), got[0]["message_id"])
    assert any(T("A4", can=_can(world, "ka")) in (c["text"] or "") for c in out), texts(out)
    assert _fresh_now(world, "ka") and world.listing("ka")["status"] == "submitted"
    assert _open_asks(world, "ka") == []


def test_l4_a1c_button_of_another_broker_writes_nothing(world, on, handlers, monkeypatch):
    trio(world, days=5)
    _report_rented(world)
    bot = Bot()
    deliver(bot, monkeypatch)
    got = calls_with(bot, A, T("A1c", can=_can(world, "ka")))
    assert got, texts(bot.to(A))
    tap(handlers, bot, B, button(got, T("A2")).callback_data, ctx_for(bot), got[0]["message_id"])
    assert world.listing("ka")["status"] == "submitted" and len(_open_asks(world, "ka")) == 1


# =====================================================================================================================
# LỖI 4c: bot /send hỏi trước khi gửi
# =====================================================================================================================

def _s2c(world, ids):
    import db
    db.update_broker(A, tier="pro")
    cid = db.create_client(A, name="Khách Thử", requirements_raw="2pn Hải Châu")
    bot = Bot()
    ctx = ctx_for(bot)
    ctx.user_data["send2client"] = {"client_id": cid, "selected": list(ids), "cands": list(ids), "page": 0,
                                    "auto": False, "template": "greet", "include_stale": False, "stale_count": 0}
    return bot, ctx


def _s2c_token(ctx):
    return (ctx.user_data.get("send2client") or {}).get("token")


def _page_ids(world, token):
    rows = world.rows("SELECT listing_ids FROM share_pages WHERE token=?", (token,))
    return json.loads(rows[0]["listing_ids"]) if rows else None


def _question(out, n):
    return [c for c in out if T("A7", n=n) in (c["text"] or "")]


def test_l4_send_fixture_off_composes_at_once(world, off, handlers):
    """Chứng minh khuôn /send chạy: AVAIL tắt -> bấm Xong soạn tin ngay, có trang /s/ chứa cả hai căn."""
    _add(world, "ka", A, PHOTOS)
    _second(world)
    bot, ctx = _s2c(world, ["ka", "kx"])
    out = tap(handlers, bot, A, "send2client:done", ctx)
    token = _s2c_token(ctx)
    assert token and sorted(_page_ids(world, token)) == ["ka", "kx"], texts(out)


def test_l4_send_ask_mode_shows_the_question_before_any_page(world, on, handlers):
    trio(world, days=5)
    _second(world, days=5)
    before = (_state1(world, "ka"), _state1(world, "kx"))
    pages = _pages(world)
    bot, ctx = _s2c(world, ["ka", "kx"])
    out = tap(handlers, bot, A, "send2client:done", ctx)
    q = _question(out, 2)
    assert q, texts(out)
    labels = [b.text for b in buttons(q[-1])]
    assert T("A8", n=2) in labels and T("S4") in labels, labels
    assert T("A9", can=_can(world, "ka")) in labels and T("A9", can=_can(world, "kx")) in labels, labels
    assert _pages(world) == pages and not _s2c_token(ctx)
    assert (_state1(world, "ka"), _state1(world, "kx")) == before


def test_l4_send_a8_confirms_shows_a12_and_composes(world, on, handlers):
    trio(world, days=5)
    _second(world, days=5)
    bot, ctx = _s2c(world, ["ka", "kx"])
    out = tap(handlers, bot, A, "send2client:done", ctx)
    q = _question(out, 2)
    assert q, texts(out)
    after = tap(handlers, bot, A, button(q, T("A8", n=2)).callback_data, ctx, q[-1]["message_id"])
    assert any(T("A12") in (c["text"] or "") for c in after), texts(after)
    assert _fresh_now(world, "ka") and _fresh_now(world, "kx")
    for lid in ("ka", "kx"):
        assert [r["claimed_status"] for r in _refresh_log(world, lid)] == ["available"]
    token = _s2c_token(ctx)
    assert token and sorted(_page_ids(world, token)) == ["ka", "kx"]


def test_l4_send_a9_drops_the_rented_listing_then_a8_sends_the_rest(world, on, handlers):
    trio(world, days=5)
    _second(world, days=5)
    bot, ctx = _s2c(world, ["ka", "kx"])
    out = tap(handlers, bot, A, "send2client:done", ctx)
    q = _question(out, 2)
    assert q, texts(out)
    out2 = tap(handlers, bot, A, button(q, T("A9", can=_can(world, "ka"))).callback_data, ctx, q[-1]["message_id"])
    assert world.listing("ka")["status"] == "rented"
    if not _s2c_token(ctx):                                          # câu hỏi còn lại -> A8 gửi các căn còn lại
        rest = [c for c in out2 if any(b.text.startswith("Còn trống cả") for b in buttons(c))]
        assert rest, texts(out2)
        nxt = next(b for b in buttons(rest[-1]) if b.text.startswith("Còn trống cả"))
        tap(handlers, bot, A, nxt.callback_data, ctx, rest[-1]["message_id"])
    token = _s2c_token(ctx)
    assert token and _page_ids(world, token) == ["kx"]
    assert _fresh_now(world, "kx")


def test_l4_send_s4_saves_auto_and_says_s5(world, on, handlers):
    trio(world, days=5)
    bot, ctx = _s2c(world, ["ka"])
    out = tap(handlers, bot, A, "send2client:done", ctx)
    q = _question(out, 1)
    assert q, texts(out)
    after = tap(handlers, bot, A, button(q, T("S4")).callback_data, ctx, q[-1]["message_id"])
    assert av().share_mode(A) == "auto"
    assert any(T("S5", ban="Bạn") in (c["text"] or "") for c in after), texts(after)


def test_l4_send_auto_mode_composes_without_question(world, on, handlers):
    trio(world, days=5)
    av().set_share_mode(A, "auto")
    bot, ctx = _s2c(world, ["ka"])
    out = tap(handlers, bot, A, "send2client:done", ctx)
    assert not _question(out, 1)
    assert _s2c_token(ctx) and _fresh_now(world, "ka")


# =====================================================================================================================
# LỖI 4d: Thư ký (Telegram Business) hỏi trước khi gửi căn cho khách
# =====================================================================================================================

def _sec29():
    import importlib.util
    import pathlib
    import db as _db
    path = pathlib.Path(_db.__file__).resolve().parents[1] / "tests" / "test_secretary_29_11.py"
    spec = importlib.util.spec_from_file_location("_sec29_for_avail", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture
def sec(world, monkeypatch):
    import datetime as dt
    from core import config
    from db import vntime
    s = _sec29()
    monkeypatch.setattr(config, "SECRETARY_TEST_IDS", frozenset({s.A}), raising=False)
    clock = s.Clock()
    monkeypatch.setattr(vntime, "now", lambda: dt.datetime.fromtimestamp(clock.t, vntime.VN_TZ))
    import db
    db.get_or_create_broker(s.A, str(s.A), f"Broker {s.A}")
    db.set_tier(s.A, "premium", days=0)   # SECEMBER 14/12 (Khanh): the secretary is Premium only
    from db import secretary_auto        # SECEMBER lượt 3: auto-ask on by default; this test is tap-only
    secretary_auto.set_settings(s.A, {"enabled": False})
    ids = [s.listing(s.A, price=9_000_000), s.listing(s.A, price=9_500_000)]
    from broker_clients import feat_secretary
    bot = Bot()
    s.connect_broker(feat_secretary, bot, clock)
    s.make_card(feat_secretary, bot, clock)
    card_msg = [c for c in bot.to(s.A) if buttons(c)][-1]
    return SimpleNamespace(s=s, uid=s.A, ids=ids, bot=bot, card=card_msg, feat=feat_secretary)


def _sec_match_cb(sec):
    return next(b.callback_data for b in buttons(sec.card) if b.text.startswith("Gửi căn phù hợp"))


def test_l4_secretary_auto_mode_sends_and_confirms(sec, on, handlers):
    """Chứng minh khuôn Thư ký chạy (nhánh auto đã có)."""
    av().set_share_mode(sec.uid, "auto")
    tap(handlers, sec.bot, sec.uid, _sec_match_cb(sec), ctx_for(sec.bot), sec.card["message_id"])
    assert len(sec.bot.business()) == 1


def test_l4_secretary_ask_mode_asks_before_sending_to_the_customer(sec, on, handlers, world):
    ctx = ctx_for(sec.bot)
    out = tap(handlers, sec.bot, sec.uid, _sec_match_cb(sec), ctx, sec.card["message_id"])
    assert sec.bot.business() == [], "chế độ hỏi: chưa được gửi cho khách trước khi MG trả lời"
    q = _question(out, 2)
    assert q, texts(out)
    labels = [b.text for b in buttons(q[-1])]
    assert T("A8", n=2) in labels and T("S4") in labels, labels
    tap(handlers, sec.bot, sec.uid, button(q, T("A8", n=2)).callback_data, ctx, q[-1]["message_id"])
    assert len(sec.bot.business()) == 1
    for lid in sec.ids:
        assert [r["claimed_status"] for r in _refresh_log(world, lid)] == ["available"], lid


# =====================================================================================================================
# MỤC 5 (handoff): lỗi phụ kiểm được bằng hành vi
# =====================================================================================================================

def test_m5_failure_inside_confirm_never_sends_a_listing_answered_rented(world, on, monkeypatch):
    """Lỗi giữa confirm_before_share: căn MG đã báo «đã thuê» không bao giờ lọt vào trang gửi khách."""
    from db import listing_rules
    from webapp import api
    trio(world, days=5)
    _second(world, days=5)
    real = listing_rules.refresh_listing
    seen = []

    def flaky(broker_id, listing_id, claimed_status=None, **kw):
        seen.append(listing_id)
        if len(seen) >= 2:
            raise RuntimeError("database is locked")
        return real(broker_id, listing_id, claimed_status, **kw)
    monkeypatch.setattr(listing_rules, "refresh_listing", flaky)
    api.create_share(A, ["ka", "kx"], availability={"ka": "rented", "kx": "available"})
    assert len(seen) >= 2, "fixture: lỗi phải xảy ra giữa chừng"
    for row in world.rows("SELECT listing_ids FROM share_pages"):
        assert "ka" not in json.loads(row["listing_ids"]), row


def test_m5_all_dropped_always_has_a_reason(world, on):
    """Bỏ hết căn (ở đây: căn không xác nhận được) -> 4xx kèm error_vi có chữ, không bao giờ rỗng."""
    from webapp import api
    trio(world, days=5)
    pages = _pages(world)
    body, status = api.create_share(A, ["kb"], availability={"kb": "available"})   # kb là căn của MG khác
    assert _pages(world) == pages
    assert status >= 400 and (body.get("error_vi") or body.get("reason") or "").strip(), (status, body)


def test_m5_client_reports_do_not_stack_asks(world, on, monkeypatch):
    trio(world, days=5)
    _report_rented(world)
    _report_rented(world)
    av().client_said_rented("ka", "debrief")
    assert len(_open_asks(world, "ka")) == 1, _asks(world)
    bot = Bot()
    deliver(bot, monkeypatch)
    assert len(calls_with(bot, A, T("A1c", can=_can(world, "ka")))) <= 1


def test_m5_inline_followup_twice_keeps_one_open_ask(world, on):
    trio(world, days=5)
    av().inline_followup(A, "ka")
    av().inline_followup(A, "ka")
    assert len(_open_asks(world, "ka")) == 1, _asks(world)
