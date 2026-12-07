"""HOTRO 07/12, đặc tả review-06-12/hotro-dac-ta.md mục 8 (ý 1, 2, 3, 4, 5, 7, 8, 9, 11, 15, 16) ở bot môi giới.

Đường thật: lệnh đăng ký trong bot.py, bot.on_text / bot.on_callback, intake.feat_intake.on_photo, outbox web->bot
(feat_match.process_outbox_notifications), account.ops_act.act + support_reply (đường bot ops gọi qua opsreport).
Dùng harness GROUPB (OWNER xưng «anh») + OpsSpy của PILOTBUG."""
import asyncio
import pathlib
import re
import sqlite3
import sys
import types
import datetime as dt
from contextlib import closing

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests" / "acceptance" / "pilotbug"))
import pb_harness  # noqa: E402,F401  (đặt sys.path cho groupb + adminbrokers)
from pb_harness import OpsSpy  # noqa: E402
from gb_harness import Harness, FakeMessage, FakeChat, FakeUser, FakeUpdate, OWNER, buttons, to_user  # noqa: E402

import bot  # noqa: E402
import db  # noqa: E402
from core import config  # noqa: E402
from db import support  # noqa: E402

ADMIN_ID = 7790
OTHER = 7702
CATS = [n for _, n, _ in support.CATEGORIES]


@pytest.fixture(scope="module")
def schema_template(tmp_path_factory):
    import shutil
    folder = tmp_path_factory.mktemp("hotro_bot_tpl")
    with pytest.MonkeyPatch.context() as mp:
        first = Harness(mp, folder)
        db.get_or_create_broker(ADMIN_ID, "khanh_admin", "Khanh Admin")
        first.broker(OTHER, "chị")
        first.close()
        path = folder / "tpl.db"
        shutil.copyfile(first.db_path, path)
    return str(path)


class _Fast(Harness):
    _ready = False

    def broker(self, uid, pronoun="anh", tier="pro"):
        if uid == OWNER and not self._ready:
            self._ready = True
            return uid
        return super().broker(uid, pronoun, tier)


@pytest.fixture
def h(monkeypatch, tmp_path, schema_template):
    import shutil
    real = db.init_db
    db.init_db = lambda *a, **k: shutil.copyfile(schema_template, config.DB_PATH)
    try:
        harness = _Fast(monkeypatch, tmp_path)
    finally:
        db.init_db = real
    monkeypatch.setattr(config, "ADMIN_TELEGRAM_ID", ADMIN_ID)
    monkeypatch.setattr(support, "is_outside_group", lambda _bid: False)
    harness.ops = OpsSpy(monkeypatch)
    yield harness
    harness.close()


def sql(h, q, a=()):
    with closing(sqlite3.connect(h.db_path)) as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.execute(q, a)
        out = [dict(r) for r in cur.fetchall()] if cur.description else []
        conn.commit()
        return out


def handler_of(name):
    src = (ROOT / "bot.py").read_text(encoding="utf-8")
    m = re.search(r'CommandHandler\(\s*["\']%s["\']\s*,\s*([\w\.]+)' % re.escape(name), src)
    assert m, f"bot.py chưa đăng ký /{name}"
    obj = bot
    for part in m.group(1).split("."):
        obj = getattr(obj, part)
    return obj


def command(h, name, uid=OWNER):
    fn = handler_of(name)
    cursor = len(h.outbox)
    msg = FakeMessage(h, FakeChat(uid), FakeUser(uid), text="/" + name)

    async def go():
        await fn(FakeUpdate(message=msg), h.ctx(uid))
        await h._drain()
    asyncio.run(go())
    return h.outbox[cursor:]


def photo(h, uid=OWNER, caption=None, gid=None):
    from intake import feat_intake
    cursor = len(h.outbox)
    msg = FakeMessage(h, FakeChat(uid), FakeUser(uid))
    msg.photo = [types.SimpleNamespace(file_id="hs-shot-1", file_unique_id="hs-u1", width=800, height=1600, file_size=9000)]
    msg.caption, msg.media_group_id = caption, gid
    msg.date = dt.datetime.now(dt.timezone.utc)

    async def go():
        await feat_intake.on_photo(FakeUpdate(message=msg), h.ctx(uid))
        await h._drain()
    asyncio.run(go())
    return h.outbox[cursor:]


def texts(entries, uid=OWNER):
    return [e["text"] for e in to_user(entries, uid)]


def labels(entries, uid=OWNER):
    return [[getattr(b, "text", "") for b in buttons(e)] for e in to_user(entries, uid)]


def tap(h, entries, label, uid=OWNER):
    for e in reversed(to_user(entries, uid)):
        for b in buttons(e):
            if getattr(b, "text", "") == label:
                return h.tap(uid, b.callback_data)
    raise AssertionError(f"không thấy nút «{label}»: {labels(entries, uid)}")


def tickets(h):
    return sql(h, "SELECT * FROM support_tickets ORDER BY id")


def ban(h, uid=OWNER):
    sql(h, "INSERT OR REPLACE INTO spam_strikes (broker_id, strikes, banned, created_at, updated_at) VALUES (?,3,1,0,0)", (uid,))


def open_ticket(h, label="Đăng căn và ảnh", body="Gửi bài căn 2PN Hải Châu, bot đọc giá 8 triệu thành 80 triệu"):
    out = tap(h, command(h, "hotro"), label)
    return out, h.text(OWNER, body)


# ---------------------------------------------------------------- ý 1, 15
def test_hotro_asks_eleven_categories_then_saves_s4_and_o1(h):
    out = command(h, "hotro")
    assert texts(out) == ["Anh cần hỗ trợ về việc gì? Chọn một mục bên dưới."]
    flat = [x for row in labels(out) for x in row]
    assert flat == CATS + ["📱 Mở trong app", "Huỷ"]
    s2 = tap(h, out, "Đăng căn và ảnh")
    assert texts(s2) == ["Mục: Đăng căn và ảnh. Anh gõ một tin kể việc cần hỗ trợ, gửi kèm tối đa 3 ảnh nếu có. Gõ /huy để bỏ."]
    s4 = h.text(OWNER, "Gửi bài căn 2PN Hải Châu, bot đọc giá 8 triệu thành 80 triệu")
    t = tickets(h)
    assert len(t) == 1 and (t[0]["category"], t[0]["source"], t[0]["was_banned"]) == ("dang_can", "bot", 0)
    assert len(sql(h, "SELECT * FROM support_events WHERE kind='open'")) == 1
    assert texts(s4) == [f"Em đã gửi yêu cầu #{t[0]['id']} (Đăng căn và ảnh) cho TrueNest. Có trả lời em sẽ nhắn anh ngay tại đây."]
    assert labels(s4) == [["📱 Xem yêu cầu"]]
    o1 = h.ops.wait(lambda m: m["text"].startswith(f"🆘 Yêu cầu #{t[0]['id']} · Đăng căn và ảnh"))
    assert len(o1) == 1 and o1[0]["topic"] == "ho_tro"
    assert OpsSpy.labels(o1[0]) == ["✍️ Trả lời", "Đang xử lý", "Đóng yêu cầu", "📱 Mở yêu cầu"]
    assert not sql(h, "SELECT * FROM tg_listings"), "nội dung yêu cầu không được thành căn"


def test_baoloi_is_the_same_flow_and_not_in_menu(h):
    from account import help_commands
    assert handler_of("baoloi") is handler_of("hotro")
    menu = [c.lstrip("/") for c, _ in help_commands.menu_commands()]
    assert "hotro" in menu and "baoloi" not in menu
    assert ("hotro", "Hỏi hoặc báo lỗi cho TrueNest") in [(c.lstrip("/"), d) for c, d in help_commands.menu_commands()]
    assert texts(command(h, "baoloi")) == ["Anh cần hỗ trợ về việc gì? Chọn một mục bên dưới."]


# ---------------------------------------------------------------- ý 2, 3, 16
def test_banned_gets_s2b_ticket_khoa_and_other_text_gets_s14(h):
    ban(h)
    assert texts(command(h, "hotro")) == [
        "Tài khoản của anh đang bị khoá. Anh gõ một tin nói lý do anh cho rằng đây là nhầm lẫn, gửi kèm ảnh nếu có. "
        "TrueNest sẽ xem và trả lời qua bot. Gõ /huy để bỏ."]
    h.text(OWNER, "Em không vi phạm gì, nhờ xem lại giúp em")
    t = tickets(h)
    assert len(t) == 1 and (t[0]["category"], t[0]["was_banned"]) == ("khoa", 1)
    out = h.text(OWNER, "Căn 2PN Hải Châu giá 8 triệu")                     # ngoài luồng yêu cầu: vẫn bị chặn
    assert texts(out) == ["🚫 Tài khoản của anh đã bị khoá do vi phạm nhiều lần. Nếu anh cho rằng đây là nhầm lẫn, "
                          "gõ /hotro để gửi yêu cầu cho TrueNest."]
    assert labels(out) == [["Hỗ trợ"]]
    assert len(tickets(h)) == 1


def test_s14_uses_the_chosen_address_or_ban(h):
    from db import spam
    ban(h, OTHER)
    assert spam.is_muted_or_banned(OTHER)[1].startswith("🚫 Tài khoản của chị đã bị khoá")
    sql(h, "UPDATE brokers SET pronoun=NULL WHERE user_id=?", (OTHER,))
    assert spam.is_muted_or_banned(OTHER)[1].startswith("🚫 Tài khoản của bạn đã bị khoá")


def test_banned_photo_while_waiting_goes_into_the_ticket_not_intake(h, monkeypatch):
    from intake import feat_intake
    reached = []
    monkeypatch.setattr(feat_intake, "listing_create_gate", lambda *a, **k: reached.append(1), raising=False)
    ban(h)
    command(h, "hotro")
    out = photo(h)
    assert texts(out) == ["Em đã nhận 1 ảnh. Anh gõ thêm một tin mô tả để em gửi yêu cầu."]
    h.text(OWNER, "Đây là ảnh màn hình báo khoá")
    ev = sql(h, "SELECT photos FROM support_events WHERE kind='open'")
    assert len(ev) == 1 and ev[0]["photos"].count("hs-shot-1") == 1
    assert not sql(h, "SELECT * FROM tg_listings")


def test_photo_with_caption_opens_the_ticket(h):
    tap(h, command(h, "hotro"), "Mini app hiển thị sai")
    out = photo(h, caption="Màn Dashboard ghi 0 căn")
    t = tickets(h)
    assert len(t) == 1 and t[0]["category"] == "app"
    assert texts(out)[0].startswith(f"Em đã gửi yêu cầu #{t[0]['id']} (Mini app hiển thị sai)")


# ---------------------------------------------------------------- ý 7: không im lặng
def test_cancel_expiry_and_db_error_each_answer_once(h, monkeypatch):
    out = command(h, "hotro")
    assert texts(tap(h, out, "Huỷ")) == ["Đã huỷ yêu cầu hỗ trợ."]
    tap(h, command(h, "hotro"), "Lịch xem và nhắc")
    assert texts(command(h, "huy")) == ["Đã huỷ yêu cầu hỗ trợ."]
    # hết 10 phút: tin kế tiếp nhận S5 một lần rồi đọc bình thường, không thành yêu cầu
    tap(h, command(h, "hotro"), "Lịch xem và nhắc")
    h.ctx(OWNER).user_data["hotro"]["until"] = 0
    out = h.text(OWNER, "Câu này đến sau 10 phút")
    assert texts(out)[0] == "Yêu cầu hỗ trợ chưa gửi nên em đã huỷ. Cần thì anh gõ /hotro lại nhé."
    assert texts(out).count(texts(out)[0]) == 1 and not tickets(h)
    # lỗi ghi DB: S12, chờ vẫn giữ, gửi lại thì thành yêu cầu
    tap(h, command(h, "hotro"), "Câu hỏi hoặc góp ý khác")
    real = support.create_ticket
    monkeypatch.setattr(support, "create_ticket", lambda *a, **k: (_ for _ in ()).throw(sqlite3.OperationalError("locked")))
    assert texts(h.text(OWNER, "Cho em hỏi về gói Premium")) == ["Em chưa lưu được yêu cầu, anh gửi lại tin vừa rồi giúp em nhé."]
    monkeypatch.setattr(support, "create_ticket", real)
    assert texts(h.text(OWNER, "Cho em hỏi về gói Premium"))[0].startswith("Em đã gửi yêu cầu #")


# ---------------------------------------------------------------- ý 4, 5
def test_daily_cap_s11_and_banned_open_ticket_s11b(h):
    for i in range(10):
        support.create_ticket(OWNER, "khac", f"Câu hỏi thứ {i} hôm nay")
    out = command(h, "hotro")
    assert texts(out) == ["Hôm nay anh đã gửi 10 yêu cầu, đủ mức trong ngày. TrueNest vẫn đang xem các yêu cầu đã gửi; "
                          "mai anh gửi thêm được."]
    o6 = h.ops.wait(lambda m: "đã chạm trần 10 yêu cầu" in m["text"])
    command(h, "hotro")
    assert len(o6) == 1 and len(h.ops.wait(lambda m: "đã chạm trần" in m["text"], 0.2)) == 1
    ban(h, OTHER)
    first = support.create_ticket(OTHER, "khoa", "Xin mở lại tài khoản")
    assert texts(command(h, "hotro", OTHER), OTHER) == [
        f"Chị đã có yêu cầu #{first['id']} đang chờ TrueNest trả lời. Có trả lời em sẽ nhắn chị ngay."]


# ---------------------------------------------------------------- ý 8, 9 + R11
def _ops_act(h, msg, label):
    from account import ops_act
    data = OpsSpy.button(msg, label)
    _, _, alert_id, code = data.split(":")
    return ops_act.act(int(alert_id), code, ADMIN_ID)


def test_ops_reply_reaches_the_broker_and_more_done_buttons(h):
    from account import ops_act
    open_ticket(h)
    tid = tickets(h)[0]["id"]
    o1 = h.ops.wait(lambda m: m["text"].startswith(f"🆘 Yêu cầu #{tid}"))[0]
    res = _ops_act(h, o1, "✍️ Trả lời")
    assert (res["ok"], res["kind"]) == (True, "force_reply")
    assert res["text"] == f"Trả lời yêu cầu #{tid}: anh gõ câu trả lời bằng cách trả lời tin này. Em gửi nguyên văn cho môi giới."
    assert ops_act.SUPPORT_REPLY_RE.match(res["text"]).group(1) == str(tid)
    assert ops_act.support_reply(tid, "Lời của người lạ", OTHER)["kind"] == "not_admin"
    done = ops_act.support_reply(tid, "Em đã sửa giá căn này thành 8 triệu.", ADMIN_ID)
    assert done["text"] == f"Đã gửi trả lời yêu cầu #{tid} cho User {OWNER}."
    assert len(h.outbox_rows("support_reply")) == 1
    out = h.flush_outbox()
    assert texts(out) == [f"💬 TrueNest trả lời yêu cầu #{tid} (Đăng căn và ảnh):\n«Em đã sửa giá căn này thành 8 triệu.»"]
    assert labels(out) == [["💬 Hỏi thêm", "✅ Đã xong", "📱 Xem yêu cầu"]]
    more = tap(h, out, "💬 Hỏi thêm")
    assert texts(more) == [f"Anh gõ một tin hỏi thêm về yêu cầu #{tid}, em gửi tiếp cho TrueNest."]
    assert texts(h.text(OWNER, "Link gửi khách vẫn giá cũ")) == [f"Em đã gửi thêm vào yêu cầu #{tid}."]
    assert support.get(tid)["status"] == "new" and len(tickets(h)) == 1
    assert h.ops.wait(lambda m: m["text"].startswith(f"💬 Yêu cầu #{tid} có tin mới từ User {OWNER}:"))
    assert texts(tap(h, out, "✅ Đã xong")) == [f"Đã đóng yêu cầu #{tid}. Cảm ơn anh!"]
    assert texts(tap(h, out, "✅ Đã xong")) == [f"Đã đóng yêu cầu #{tid}. Cảm ơn anh!"]        # chạm hai lần: một sự kiện
    assert len(sql(h, "SELECT * FROM support_events WHERE kind='status' AND status='closed'")) == 1
    assert texts(tap(h, out, "💬 Hỏi thêm")) == [f"Yêu cầu #{tid} (Đăng căn và ảnh) đã đóng. Cần hỏi tiếp thì anh gõ /hotro."]
    assert texts(h.tap(OTHER, f"hotro:done:{tid}"), OTHER) == ["Không thấy yêu cầu này."]    # nút của người khác


def test_ops_close_bug_asks_outcome_and_sends_b7(h):
    open_ticket(h)
    tid = tickets(h)[0]["id"]
    o1 = h.ops.wait(lambda m: m["text"].startswith(f"🆘 Yêu cầu #{tid}"))[0]
    ask = _ops_act(h, o1, "Đóng yêu cầu")
    assert ask["text"].endswith(f"Đóng yêu cầu #{tid} với kết quả:")
    assert [[b[0] for b in row] for row in ask["buttons"]] == [["Đã sửa", "Không phải lỗi"], ["Chỉ đóng"]]
    from account import ops_act
    code = ask["buttons"][0][0][1].split(":")
    res = ops_act.act(int(code[2]), code[3], ADMIN_ID)
    assert res["text"].endswith(f"Đã chuyển yêu cầu #{tid} sang «Đã sửa».")
    again = ops_act.act(int(code[2]), code[3], ADMIN_ID)                       # bấm lại nút cũ
    assert not again["ok"]
    out = h.flush_outbox()
    assert texts(out)[0].startswith(f"✅ Lỗi anh báo #{tid} (Đăng căn và ảnh, ngày ")
    assert sql(h, "SELECT * FROM pilot_group_drafts WHERE source='support'")    # G1 vẫn sinh


# ---------------------------------------------------------------- ý 11
@pytest.mark.parametrize("channel", ["zalo", "whatsapp"])
def test_bridge_hotro_answers_s13_and_opens_nothing(h, monkeypatch, channel):
    from core import confirm_channel
    monkeypatch.setattr(confirm_channel, "current", lambda: channel)
    from intake import feat_bridge
    assert feat_bridge._BRIDGE_SUPPORT.fullmatch(" /HOTRO ") and feat_bridge._BRIDGE_SUPPORT.fullmatch("/baoloi")
    cursor = len(h.outbox)
    msg = FakeMessage(h, FakeChat(OWNER), FakeUser(OWNER), text="/hotro")
    asyncio.run(handler_of("hotro")(FakeUpdate(message=msg), h.ctx(OWNER)))
    assert texts(h.outbox[cursor:]) == ["Hỗ trợ chỉ mở trong Telegram: anh gõ /hotro trong chat với bot TrueNest."]
    assert not tickets(h) and not h.ctx(OWNER).user_data.get("hotro")


def test_support_flag_expires_with_the_wait():
    from core.support_exempt import is_support_exempt
    upd = types.SimpleNamespace(message=types.SimpleNamespace(text="tin thường"), callback_query=None)
    assert is_support_exempt(upd, types.SimpleNamespace(user_data={"hotro_active": 4102444800.0}))
    assert not is_support_exempt(upd, types.SimpleNamespace(user_data={"hotro_active": 1.0}))
    for cmd in ("/hotro", "/baoloi", "/baoloi@truenest_bot"):
        assert is_support_exempt(types.SimpleNamespace(message=types.SimpleNamespace(text=cmd), callback_query=None), None)


def test_group_gate_lets_support_through_for_outsiders(monkeypatch):
    from telegram.ext import ApplicationHandlerStop
    from core import group_gate
    from broker_clients import feat_guest_wire

    async def no(*_a, **_k):
        return False

    async def quiet(*_a, **_k):
        return None
    monkeypatch.setattr(group_gate, "allowed_async", no)
    monkeypatch.setattr(feat_guest_wire, "read_update", lambda _u: None)
    for name in ("send_refusal", "_refuse_message"):
        if hasattr(group_gate, name):
            monkeypatch.setattr(group_gate, name, quiet)
    user = types.SimpleNamespace(id=55501, language_code="vi")

    def upd(text):
        msg = types.SimpleNamespace(text=text, reply_text=quiet, chat=types.SimpleNamespace(type="private", id=55501))
        return types.SimpleNamespace(message=msg, edited_message=None, callback_query=None, inline_query=None,
                                     chosen_inline_result=None, effective_user=user, effective_chat=msg.chat)
    ctx = types.SimpleNamespace(user_data={}, bot=types.SimpleNamespace(send_message=quiet))
    assert asyncio.run(group_gate.bot_gate(upd("/hotro"), ctx)) is None
    with pytest.raises(ApplicationHandlerStop):
        asyncio.run(group_gate.bot_gate(upd("Căn 2PN Hải Châu 8 triệu"), ctx))
