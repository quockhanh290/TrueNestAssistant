"""PILOTBUG lượt B: /baoloi in the broker bot, B7/B8 through the web→bot outbox, day 1/3/7 nudges + feedback questions,
group drafts (G1..G6). Spec: docs/design/pilotbug-spec-2026-12-06.md «Bot (lượt B)»; wording: cau-chu.md (pb_harness).

Real paths: bot.on_text / bot.on_callback with the GROUPB fake Telegram objects; the command handler registered for a command
in bot.py; the bot outbox poller (feat_match.process_outbox_notifications, as the GROUPB harness flushes it); the 5-minute
reminder dispatcher reminders.feat_reminders.reminder_tick(ctx, now) for the nudges (spec: they use reminder_log).
Broker under test: OWNER of the GROUPB harness, pronoun «anh», display name «User 7701».

Every entry point the spec does not name is resolved in ONE place, _entry() below (GIẢ ĐỊNH, lượt code khớp lại)."""
import asyncio
import datetime as dt
import json
import re
import sqlite3
import time
import types
from contextlib import closing

import pytest

import pb_harness as H
from pb_harness import CATEGORIES, CAT_NAME, TASKS, KILL_BUTTON, OPEN_TRIAL_BUTTON, WRITE_BUTTON, F_BUTTONS, OpsSpy, f_text
from pb_harness import http_call, need
from gb_harness import (Harness, FakeMessage, FakeChat, FakeUser, FakeUpdate, OWNER, buttons, to_user,  # noqa: E402
                        ROOT)

import bot  # noqa: E402
import db  # noqa: E402
from core import config  # noqa: E402
from db import vntime  # noqa: E402

ADMIN_ID = 7790
GATE_CHAT = -1007770001
P = "anh"                                   # OWNER's pronoun in the GROUPB harness
NAME = f"User {OWNER}"
VN = dt.timezone(dt.timedelta(hours=7))
OPENED = dt.datetime(2026, 12, 1, 15, 0, tzinfo=VN)       # first time OWNER opened Daisy (brokers.created_at)


# ---------------------------------------------------------------- GIẢ ĐỊNH: the only guessed entry points
def _entry(kind, arg=None):
    """GIẢ ĐỊNH (spec names no Python function for these; lượt B must match them, or change ONLY this helper with the gate):
      kind="command": the handler of /<arg> is the FIRST `CommandHandler("<arg>", X)` written in bot.py (PTB runs the first
                      match of a group), X resolved from the bot module namespace (e.g. feat_listings.cmd_cancel_addphoto).
      kind="photo":   a photo in private chat reaches intake.feat_intake.on_photo (registered for filters.PHOTO in bot.py);
                      the B6 check must sit inside or before that path.
      kind="ops":     a button of an ops message (send_ops_sync) carries OPSACT callback data «act:<env>:<alert_id>:<code>»
                      and is run by account.ops_act.act(alert_id, code, actor) — the path the ops bot already uses
                      (deploy/vps/ops_bot/ops_bot.py on_act_callback → opsreport act).
      kind="group_post": the Daisy post into the gate group goes through tgkit.admin_notify._post(token, method, payload).
      kind="ops_command": an ops-bot command (spec: /thongbao <nội dung> is a command of the OPS bot) is run in product
                      code by account.ops_act.command(name, text, actor, now=None, path=None) -> {ok, kind, text, buttons}
                      (same shape as act; the ops bot would reach it through opsreport like «act»). The draft message may
                      also be sent through send_ops_sync instead of being returned: both are accepted.
      kind="ops_text": the next free-text message of Khanh in the ops chat (G3 «Sửa chữ» → new draft) is run by
                      account.ops_act.text(text, actor, now=None, path=None) -> same shape."""
    if kind == "command":
        src = (ROOT / "bot.py").read_text(encoding="utf-8")
        m = re.search(r'CommandHandler\(\s*["\']%s["\']\s*,\s*([\w\.]+)' % re.escape(arg), src)
        if not m:
            pytest.fail(f"bot.py chưa đăng ký lệnh /{arg} (PILOTBUG)")
        obj = bot
        for part in m.group(1).split("."):
            obj = getattr(obj, part)
        return obj
    if kind == "photo":
        from intake import feat_intake
        return feat_intake.on_photo
    if kind == "ops":
        return need("account.ops_act", "act")
    if kind == "ops_command":
        return need("account.ops_act", "command")
    if kind == "ops_text":
        return need("account.ops_act", "text")
    if kind == "group_post":
        from tgkit import admin_notify
        return admin_notify, "_post"
    raise ValueError(kind)


# ---------------------------------------------------------------- fixtures and helpers
class _FastHarness(Harness):
    """The GROUPB harness on a copied database: OWNER (pronoun «anh», Pro, hints seen) and the admin row are already in
    the template, so the per-test setup skips init_db and the ~20 commits of Harness.broker (file budget < 30 s)."""
    _owner_ready = False

    def broker(self, uid, pronoun="anh", tier="pro"):
        if uid == OWNER and not self._owner_ready:
            self._owner_ready = True
            return uid
        return super().broker(uid, pronoun, tier)


@pytest.fixture(scope="module")
def schema_template(tmp_path_factory):
    """One real GROUPB Harness per module (real db.init_db + OWNER), plus the admin row; tests copy the file."""
    import shutil
    folder = tmp_path_factory.mktemp("pilotbug_bot_tpl")
    with pytest.MonkeyPatch.context() as mp:
        first = Harness(mp, folder)
        db.get_or_create_broker(ADMIN_ID, "khanh_admin", "Khanh Admin")
        first.close()
        src = first.db_path
    path = str(folder / "template.db")
    shutil.copyfile(src, path)
    return path


@pytest.fixture
def h(monkeypatch, tmp_path, schema_template):
    import shutil
    real = db.init_db
    db.init_db = lambda *a, **k: shutil.copyfile(schema_template, config.DB_PATH)
    try:
        harness = _FastHarness(monkeypatch, tmp_path)
    finally:
        db.init_db = real
    assert config.DB_PATH != schema_template
    monkeypatch.setattr(config, "ADMIN_TELEGRAM_ID", ADMIN_ID)
    # Admin APIs need a real signed initData (api_pilot refuses demo for admin, by design): sign with the ADMINBROKERS token.
    from adminbrokers_harness import BROKER_TOKEN
    monkeypatch.setattr(harness.server_mod, "BOT_TOKEN", BROKER_TOKEN)
    harness.ops = OpsSpy(monkeypatch)
    yield harness
    harness.close()


def sql(h, query, args=()):
    with closing(sqlite3.connect(h.db_path)) as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.execute(query, args)
        out = [dict(r) for r in cur.fetchall()] if cur.description else []
        conn.commit()
        return out


def command(h, name, uid=OWNER, args=()):
    handler = _entry("command", name)
    cursor = len(h.outbox)
    msg = FakeMessage(h, FakeChat(uid), FakeUser(uid), text="/" + name + "".join(" " + a for a in args))
    ctx = h.ctx(uid)
    ctx.args = list(args)

    async def go():
        await handler(FakeUpdate(message=msg), ctx)
        await h._drain()
    asyncio.run(go())
    return h.outbox[cursor:]


def photo(h, uid=OWNER):
    handler = _entry("photo")
    cursor = len(h.outbox)
    msg = FakeMessage(h, FakeChat(uid), FakeUser(uid))
    msg.photo = [types.SimpleNamespace(file_id="pb-shot-1", file_unique_id="pb-u1", width=800, height=1600, file_size=9000)]
    msg.date = dt.datetime.now(dt.timezone.utc)

    async def go():
        await handler(FakeUpdate(message=msg), h.ctx(uid))
        await h._drain()
    asyncio.run(go())
    return h.outbox[cursor:]


def texts(entries, uid=OWNER):
    return [e["text"] for e in to_user(entries, uid)]


def labels(entry):
    return [getattr(b, "text", "") or "" for b in buttons(entry)]


def with_button(entries, label, uid=OWNER):
    for e in reversed(to_user(entries, uid)):
        for b in buttons(e):
            if (getattr(b, "text", "") or "") == label:
                return e, b
    raise AssertionError(f"không thấy nút «{label}» trong {[labels(e) for e in to_user(entries, uid)]}")


def tap(h, entries, label, uid=OWNER):
    _, b = with_button(entries, label, uid)
    assert getattr(b, "callback_data", None), f"nút «{label}» không phải nút callback"
    return h.tap(uid, b.callback_data)


def link_of(b):
    wa = getattr(b, "web_app", None)
    return (getattr(wa, "url", None) if wa else None) or getattr(b, "url", None) or ""


def bugs(h):
    try:
        return sql(h, "SELECT * FROM pilot_bug_reports ORDER BY id")
    except sqlite3.OperationalError as exc:
        pytest.fail(f"chưa có bảng pilot_bug_reports: {exc}")


def tickets(h):
    """HOTRO 07/12: /baoloi là tên khác của /hotro; mô tả lỗi thành yêu cầu hỗ trợ (support_tickets + sự kiện open)."""
    try:
        return sql(h, "SELECT t.*, e.text AS body, e.photos AS photos FROM support_tickets t "
                      "JOIN support_events e ON e.ticket_id=t.id AND e.kind='open' ORDER BY t.id")
    except sqlite3.OperationalError as exc:
        pytest.fail(f"chưa có bảng support_tickets: {exc}")


def start_report(h, category_label="Đăng căn và ảnh"):
    out = command(h, "baoloi")
    return tap(h, out, category_label)


SUPPORT_CATS = ["Đăng căn và ảnh", "Khách và căn phù hợp", "Lịch xem và nhắc", "Gửi căn cho khách",
                "Tìm căn với môi giới khác", "Gói, phí và thanh toán", "Tài khoản bị khoá",
                "Bot Daisy trả lời sai hoặc im lặng", "Cầu Zalo / WhatsApp", "Mini app hiển thị sai",
                "Câu hỏi hoặc góp ý khác"]
S5 = "Yêu cầu hỗ trợ chưa gửi nên em đã huỷ. Cần thì anh gõ /hotro lại nhé."


class Clock:
    """Pins time.time() and db.vntime.now() (the spec: every time rule takes now_ts)."""

    def __init__(self, monkeypatch, when):
        self.mp, self.when = monkeypatch, when
        monkeypatch.setattr(time, "time", lambda: self.when.timestamp())
        monkeypatch.setattr(vntime, "now", lambda: self.when.astimezone(vntime.VN_TZ))

    def set(self, when):
        self.when = when


def ddmm(ts):
    return dt.datetime.fromtimestamp(ts, VN).strftime("%d/%m")


# ---------------------------------------------------------------- B1 (HOTRO 07/12: /baoloi là tên khác của /hotro)
def test_baoloi_is_in_the_menu_and_help_page():
    from account import help_commands
    menu = [(c.lstrip("/"), d) for c, d in help_commands.menu_commands()]
    assert ("hotro", "Hỏi hoặc báo lỗi cho TrueNest") in menu, "menu mang /hotro (L1)"
    assert "baoloi" not in [c for c, _ in menu], "/baoloi chỉ là tên khác, không chiếm chỗ trong menu"
    rows = [c for _, group in help_commands.GROUPS for c in group if c["cmd"] == "/baoloi"]
    assert len(rows) == 1 and rows[0]["text"] == "Tên khác của /hotro.", "trang Hướng dẫn vẫn nêu /baoloi"


# ---------------------------------------------------------------- B2..B6 trên luồng Hỗ trợ
def test_baoloi_asks_with_nine_categories_app_button_and_cancel(h):
    out = command(h, "baoloi")
    msg = to_user(out)[-1]
    assert msg["text"] == "Anh cần hỗ trợ về việc gì? Chọn một mục bên dưới."
    assert labels(msg) == SUPPORT_CATS + ["📱 Mở trong app", "Huỷ"], "11 mục Hỗ trợ + mở app + huỷ"
    rows = getattr(msg["markup"], "inline_keyboard", [])
    cat_rows = [r for r in rows if all((b.text in SUPPORT_CATS) for b in r)]
    assert all(len(r) <= 2 for r in cat_rows) and len(cat_rows) == 6, "11 mục, 2 nút/hàng"
    _, app_btn = with_button(out, "📱 Mở trong app")
    assert "/support/new" in link_of(app_btn)


def test_choosing_a_category_asks_for_the_description(h):
    out = start_report(h, "Đăng căn và ảnh")
    assert ("Mục: Đăng căn và ảnh. Anh gõ một tin kể việc cần hỗ trợ, gửi kèm tối đa 3 ảnh nếu có. "
            "Gõ /huy để bỏ.") in texts(out), texts(out)


def test_description_is_saved_as_a_bot_report_and_acknowledged(h):
    start_report(h, "Đăng căn và ảnh")
    out = h.text(OWNER, "Gửi album 5 ảnh mà bot chỉ lưu 3 ảnh")
    rows = tickets(h)
    assert len(rows) == 1
    r = rows[0]
    assert (r["broker_id"], r["category"], r["source"], r["was_banned"]) == (OWNER, "dang_can", "bot", 0)
    assert r["body"] == "Gửi album 5 ảnh mà bot chỉ lưu 3 ảnh" and not r["screen"]
    st = [e["status"] for e in sql(h, "SELECT status FROM support_events WHERE ticket_id=? AND kind='status'", (r["id"],))]
    assert st in ([], ["new"]), f"yêu cầu mới, không phải {st}"
    s4 = f"Em đã gửi yêu cầu #{r['id']} (Đăng căn và ảnh) cho TrueNest. Có trả lời em sẽ nhắn anh ngay tại đây."
    assert s4 in texts(out), texts(out)
    _, btn = with_button(out, "📱 Xem yêu cầu")
    assert f"/support/{r['id']}" in link_of(btn)
    assert sql(h, "SELECT COUNT(*) AS n FROM tg_listings")[0]["n"] == 0, "mô tả lỗi không được thành căn"
    assert bugs(h) == [], "luồng bot không còn ghi bảng báo lỗi cũ"


def test_bot_report_is_told_to_ops_from_chat_bot(h):
    start_report(h, "Bot Daisy trả lời sai hoặc im lặng")
    h.text(OWNER, "Bot đọc giá 8 triệu thành 80 triệu")
    tid = tickets(h)[0]["id"]
    msgs = h.ops.wait(lambda m: m["text"].startswith(f"🆘 Yêu cầu #{tid} "))
    assert len(msgs) == 1
    assert msgs[0]["text"].startswith(f"🆘 Yêu cầu #{tid} · Bot Daisy trả lời sai hoặc im lặng\n{NAME} · mã {OWNER}\n"
                                      f"Từ: chat bot, màn —\n«Bot đọc giá 8 triệu thành 80 triệu»"), msgs[0]["text"]
    assert msgs[0]["topic"] == "ho_tro", "tin ops về chủ đề Hỗ trợ"


def test_huy_or_cancel_button_cancels_the_report(h):
    start_report(h)
    assert "Đã huỷ yêu cầu hỗ trợ." in texts(command(h, "huy"))
    h.text(OWNER, "Câu này không phải mô tả lỗi")
    out = command(h, "baoloi")
    assert "Đã huỷ yêu cầu hỗ trợ." in texts(tap(h, out, "Huỷ"))
    h.text(OWNER, "Câu này cũng không phải mô tả lỗi")
    assert tickets(h) == []


def test_photo_while_waiting_gets_b6_and_never_reaches_listing_intake(h, monkeypatch):
    from intake import feat_intake
    reached = []

    async def spy(*a, **k):
        reached.append(1)
    monkeypatch.setattr(feat_intake, "drop_stale_confirming", spy)
    start_report(h)
    out = photo(h)
    assert texts(out) == ["Em đã nhận 1 ảnh. Anh gõ thêm một tin mô tả để em gửi yêu cầu."], texts(out)
    assert reached == [], "ảnh khi đang chờ mô tả không được vào luồng đọc căn (Q3)"
    h.text(OWNER, "Ảnh căn bị ghép nhầm sang căn khác")
    rows = tickets(h)
    assert [r["body"] for r in rows] == ["Ảnh căn bị ghép nhầm sang căn khác"], "vẫn chờ mô tả sau ảnh"
    assert json.loads(rows[0]["photos"]) and len(json.loads(rows[0]["photos"])) == 1, "ảnh đi vào yêu cầu"


def test_waiting_for_the_description_lasts_ten_minutes(h, monkeypatch):
    t0 = dt.datetime(2026, 12, 6, 14, 0, tzinfo=VN)
    clock = Clock(monkeypatch, t0)
    start_report(h)
    clock.set(t0 + dt.timedelta(minutes=9, seconds=59))
    h.text(OWNER, "Bot trả lời rất chậm hôm nay")
    assert len(tickets(h)) == 1, "9:59 vẫn trong hạn chờ"
    t1 = t0 + dt.timedelta(hours=1)
    clock.set(t1)
    start_report(h)
    clock.set(t1 + dt.timedelta(minutes=10, seconds=1))
    out = h.text(OWNER, "Câu này tới sau hạn chờ")
    assert len(tickets(h)) == 1, "quá 10 phút thì tin sau không phải mô tả (Q7)"
    assert texts(out).count(S5) == 1, "hết hạn thì báo S5 đúng một lần, không im lặng"
    out = h.text(OWNER, "Câu sau nữa")
    assert S5 not in texts(out) and len(tickets(h)) == 1


def test_another_command_while_waiting_drops_the_wait(h):
    start_report(h)
    command(h, "menu")
    h.text(OWNER, "Câu này đọc như bình thường")
    assert tickets(h) == []


# ---------------------------------------------------------------- B7 / B8 / O4 (web → bot outbox)
def web(h, method, path, body=None, uid=OWNER):
    h._port()
    sep = "&" if "?" in path else "?"
    if path.startswith("/api/admin/"):
        # Signed like test_a: admin routes never accept ?demo=1; broker routes keep the demo path of the GROUPB harness.
        from adminbrokers_harness import BROKER_TOKEN, sign_init_data
        status, data, raw = http_call(h._srv.server_address[1], method, path, init=sign_init_data(BROKER_TOKEN, uid), body=body)
        return status, data
    status, data, raw = http_call(h._srv.server_address[1], method, f"{path}{sep}demo=1&broker_id={uid}", body=body)
    return status, data


def web_bug(h, text="Bot đọc giá 8 triệu thành 80 triệu"):
    status, data = web(h, "POST", "/api/bugs", {"category": "bot_read", "text": text, "screen": "/report/new", "photos": []})
    assert status == 200, data
    return data["id"]


def set_status(h, bid, status, note=""):
    s, data = web(h, "PUT", f"/api/admin/bugs/{bid}", {"status": status, "note": note}, uid=ADMIN_ID)
    assert s == 200, data


def test_fixed_sends_b7_to_the_broker(h):
    bid = web_bug(h)
    created = bugs(h)[0]["created_at"]
    set_status(h, bid, "fixed")
    out = h.flush_outbox()
    b7 = (f"✅ Lỗi anh báo #{bid} (Bot đọc tin sai, ngày {ddmm(created)}) đã được sửa. Anh thử lại giúp em nhé. "
          f"Vẫn còn lỗi thì gõ /baoloi.")
    assert b7 in texts(out), texts(out)
    assert bugs(h)[0]["notified_at"]


def test_fixed_with_note_puts_the_note_in_b7(h):
    bid = web_bug(h)
    set_status(h, bid, "fixed", "Đã sửa cách đọc «8tr».")
    out = [t for t in texts(h.flush_outbox()) if t.startswith(f"✅ Lỗi anh báo #{bid} ")]
    assert len(out) == 1
    assert "đã được sửa. Đã sửa cách đọc «8tr». Anh thử lại giúp em nhé." in out[0], out[0]


def test_notbug_sends_b8_to_the_broker(h):
    bid = web_bug(h)
    set_status(h, bid, "notbug")
    b8 = (f"Lỗi anh báo #{bid} (Bot đọc tin sai): TrueNest kiểm tra thấy đây không phải lỗi hệ thống. "
          f"Cần hỏi thêm thì gõ /baoloi.")
    assert b8 in texts(h.flush_outbox())


def test_b7_that_cannot_be_delivered_is_told_to_ops_with_o4(h, monkeypatch):
    from telegram.error import Forbidden
    bid = web_bug(h)
    set_status(h, bid, "fixed")

    async def blocked(*a, **k):
        raise Forbidden("Forbidden: bot was blocked by the user")
    monkeypatch.setattr(h.ctx(0).bot, "send_message", blocked)
    try:
        h.flush_outbox()
    except Exception:  # noqa: BLE001 - the poller may re-raise; what matters is the ops line and the row
        pass
    msgs = h.ops.wait(lambda m: m["text"].startswith(f"Không nhắn được {NAME} về báo lỗi #{bid}: "))
    assert len(msgs) == 1, h.ops.sent
    assert msgs[0]["text"].endswith(".")
    assert bugs(h)[0]["notify_error"]


# ---------------------------------------------------------------- nudges day 1/3/7 (+ F questions)
def trial(h, monkeypatch, opened=OPENED, member=True, on=True):
    from db import gate, group_status
    sql(h, "UPDATE brokers SET created_at = ? WHERE user_id = ?", (opened.timestamp(), OWNER))
    if member:
        group_status.record(OWNER, True, now=opened.timestamp(), path=h.db_path)
    if on:
        gate.set_pilot_mode(ADMIN_ID, True, path=h.db_path)
    return Clock(monkeypatch, opened)


def day(n, hh=10, mm=0):
    d = OPENED.date() + dt.timedelta(days=n)
    return dt.datetime(d.year, d.month, d.day, hh, mm, tzinfo=VN)


def tick(h, clock, when):
    from reminders import feat_reminders
    clock.set(when)
    cursor = len(h.outbox)

    async def go():
        await feat_reminders.reminder_tick(h.ctx(0), now=when)
        await h._drain()
    asyncio.run(go())
    return h.outbox[cursor:]


def nudges(entries):
    return [e for e in to_user(entries) if (e.get("text") or "").startswith(("📋 ", "🎉 "))]


def feedback(h):
    try:
        return {(r["day"], r["question"]): r for r in sql(h, "SELECT * FROM pilot_feedback WHERE broker_id = ?", (OWNER,))}
    except sqlite3.OperationalError as exc:
        pytest.fail(f"chưa có bảng pilot_feedback: {exc}")


def test_nudge_goes_out_on_days_1_3_7_from_10_vn(h, monkeypatch):
    clock = trial(h, monkeypatch)
    for n, hh, mm, sent in ((0, 10, 0, False), (1, 9, 59, False), (1, 10, 0, True), (2, 10, 0, False),
                            (3, 10, 0, True), (7, 10, 0, True), (8, 10, 0, False)):
        out = nudges(tick(h, clock, day(n, hh, mm)))
        assert len(out) == (1 if sent else 0), (n, hh, mm, [e["text"] for e in out])


def test_nudge_is_sent_once_a_day_and_logged(h, monkeypatch):
    clock = trial(h, monkeypatch)
    assert len(nudges(tick(h, clock, day(1, 10, 0)))) == 1
    assert nudges(tick(h, clock, day(1, 10, 5))) == []
    assert nudges(tick(h, clock, day(1, 16, 0))) == []
    rows = sql(h, "SELECT * FROM reminder_log WHERE kind = 'pilot_nudge'")
    assert [(r["ref_id"], r["window_key"], r["status"]) for r in rows] == [(str(OWNER), "d1", "sent")]


def test_late_bot_sends_the_same_day_but_never_catches_up_the_next(h, monkeypatch):
    clock = trial(h, monkeypatch)
    assert nudges(tick(h, clock, day(2, 10, 0))) == [], "hôm qua (ngày 1) bỏ lỡ thì không gửi bù"
    assert len(nudges(tick(h, clock, day(3, 23, 0)))) == 1, "chạy lại cùng ngày sau 10:00 thì gửi"


def test_failed_nudge_is_not_marked_sent(h, monkeypatch):
    from telegram.error import Forbidden
    clock = trial(h, monkeypatch)

    async def blocked(*a, **k):
        raise Forbidden("Forbidden: bot was blocked by the user")
    monkeypatch.setattr(h.ctx(0).bot, "send_message", blocked)
    tick(h, clock, day(1))
    rows = sql(h, "SELECT status FROM reminder_log WHERE kind = 'pilot_nudge'")
    assert rows and all(r["status"] in ("failed", "skipped_blocked") for r in rows), rows


def test_no_nudge_when_switched_off_or_not_a_member(h, monkeypatch):
    """One condition off per nudge day: day 1 notify_pilot off, day 3 trial mode off, day 7 left the group."""
    from db import gate, group_status
    clock = trial(h, monkeypatch)
    db.set_notify_pref(OWNER, "notify_pilot", False)
    assert nudges(tick(h, clock, day(1))) == [], "notify_pilot tắt"
    db.set_notify_pref(OWNER, "notify_pilot", True)
    gate.set_pilot_mode(ADMIN_ID, False, path=h.db_path)
    assert nudges(tick(h, clock, day(3))) == [], "chế độ dùng thử tắt"
    gate.set_pilot_mode(ADMIN_ID, True, path=h.db_path)
    group_status.record(OWNER, False, now=clock.when.timestamp(), path=h.db_path)
    assert nudges(tick(h, clock, day(7))) == [], "không còn trong nhóm thử nghiệm"


def test_n1_names_three_tasks_in_q8_order_with_f1_and_buttons(h, monkeypatch):
    clock = trial(h, monkeypatch)
    now = OPENED.timestamp() + 600
    sql(h, "INSERT INTO tg_listings (id, broker_id, status, created_at, updated_at) VALUES ('pb-l1', ?, 'submitted', ?, ?)",
        (OWNER, now, now))                                           # T1
    sql(h, "INSERT INTO clients (id, broker_id, name, phone, created_at, updated_at) VALUES ('pb-c1', ?, 'Lan', '', ?, ?)",
        (OWNER, now, now))                                           # T3
    out = nudges(tick(h, clock, day(1)))
    assert len(out) == 1
    text = out[0]["text"]
    assert text.startswith(f"📋 Anh đã làm 2/15 việc dùng thử TrueNest. Nên thử tiếp:\n• {TASKS['T2'][0]}\n"
                           f"• {TASKS['T4'][0]}\n• {TASKS['T5'][0]}"), text
    assert f_text("F1", P) in text, "câu hỏi đầu của ngày đi chung tin"
    labs = labels(out[0])
    assert set(F_BUTTONS["F1"]) <= set(labs) and OPEN_TRIAL_BUTTON in labs and KILL_BUTTON in labs, labs
    _, trial_btn = with_button(out, OPEN_TRIAL_BUTTON)
    assert "viecthu" in link_of(trial_btn) or "/trial" in link_of(trial_btn)
    f = feedback(h)
    assert f[(1, "F1")]["asked_at"] and f[(1, "F1")]["answered_at"] is None


def test_n2_when_all_fifteen_done_asks_f3_on_day_7(h, monkeypatch):
    from core import pilot_progress as pp
    clock = trial(h, monkeypatch)
    monkeypatch.setattr(pp, "_measure", lambda conn, task, bid: {"status": "done", "count": 1, "first_at": 1.0})
    out = nudges(tick(h, clock, day(7)))
    assert len(out) == 1
    assert out[0]["text"].startswith("🎉 Anh đã thử đủ 15 việc. Cảm ơn anh!"), out[0]["text"]
    assert f_text("F3", P) in out[0]["text"] and "Nên thử tiếp" not in out[0]["text"]
    labs = labels(out[0])
    assert KILL_BUTTON in labs and set(F_BUTTONS["F3"]) <= set(labs) and OPEN_TRIAL_BUTTON not in labs, labs


def test_day1_answers_chain_f1_f2_then_thanks_and_tick_t8(h, monkeypatch):
    from core import pilot_progress as pp
    clock = trial(h, monkeypatch)
    first = tick(h, clock, day(1))
    out = tap(h, nudges(first), "Đăng được căn")
    assert f_text("F2", P) in texts(out)
    f2 = [e for e in to_user(out) if e["text"] == f_text("F2", P)][0]
    assert labels(f2) == F_BUTTONS["F2"]
    out = tap(h, out, "Không có chỗ nào")
    assert f_text("F8", P) in texts(out)
    f = feedback(h)
    assert f[(1, "F1")]["answered_at"] and f[(1, "F1")]["choice"]
    assert f[(1, "F2")]["answered_at"] and f[(1, "F2")]["choice"]
    t8 = {t["code"]: t for t in pp.detail(OWNER, path=h.db_path)["broker"]["tasks"]}["T8"]
    assert t8["status"] == "done" and t8["count"] == 2


def test_write_button_waits_for_free_text_and_saves_it(h, monkeypatch):
    clock = trial(h, monkeypatch)
    first = tick(h, clock, day(1))
    out = tap(h, nudges(first), WRITE_BUTTON)
    assert f_text("F7", P) in texts(out)
    out = h.text(OWNER, "Tôi đăng được 2 căn rồi")
    row = feedback(h)[(1, "F1")]
    assert row["text"] == "Tôi đăng được 2 căn rồi" and row["answered_at"]
    assert f_text("F2", P) in texts(out), "trả lời xong thì gửi câu kế"
    assert sql(h, "SELECT COUNT(*) AS n FROM tg_listings")[0]["n"] == 0


def test_day7_chain_f3_f4_f5_f6_then_thanks(h, monkeypatch):
    clock = trial(h, monkeypatch)
    out = nudges(tick(h, clock, day(7)))
    for answer, nxt in (("Dùng tiếp", "F4"), ("Dưới 100.000 ₫", "F5"), ("Bỏ qua", "F6")):
        out = tap(h, out, answer)
        assert f_text(nxt, P) in texts(out), (answer, texts(out))
        msg = [e for e in to_user(out) if e["text"] == f_text(nxt, P)][0]
        assert labels(msg) == F_BUTTONS[nxt]
    out = tap(h, out, "Có")
    assert f_text("F8", P) in texts(out)
    assert {q for (d, q) in feedback(h) if d == 7} == {"F3", "F4", "F5", "F6"}


def test_kill_button_turns_the_trial_nudge_off(h, monkeypatch):
    clock = trial(h, monkeypatch)
    out = tap(h, nudges(tick(h, clock, day(1))), KILL_BUTTON)
    assert "Đã tắt tin nhắc dùng thử. Bật lại ở Cài đặt thông báo." in texts(out)
    assert db.get_notify_prefs(OWNER)["notify_pilot"] in (False, 0)
    assert nudges(tick(h, clock, day(3))) == []


# ---------------------------------------------------------------- group drafts G1..G6
def gate_group(h):
    from db import settings
    settings.set("GROUPGATE_CHAT_ID", str(GATE_CHAT), ADMIN_ID, source="webapp")
    for name in ("clear_cache", "_clear_cache"):
        if getattr(settings, name, None):
            getattr(settings, name)()


def draft_message(h):
    bid = web_bug(h)
    set_status(h, bid, "fixed", "Đã sửa cách đọc giá.")
    msgs = h.ops.wait(lambda m: m["text"].startswith("📝 Nháp tin cho nhóm thử nghiệm:"))
    assert len(msgs) == 1, h.ops.sent
    return bid, msgs[0]


def press(msg, label):
    data = OpsSpy.button(msg, label)
    assert isinstance(data, str), f"nút «{label}»: {data!r}"
    m = re.fullmatch(r"act:([^:]*):(\d+):(.+)", data)
    assert m, f"GIẢ ĐỊNH OPSACT: callback «{data}»"
    return _entry("ops")(int(m.group(2)), m.group(3), ADMIN_ID)


def drafts(h):
    return sql(h, "SELECT * FROM pilot_group_drafts ORDER BY id")


def test_g1_draft_names_no_reporter(h):
    _, msg = draft_message(h)
    text = drafts(h)[0]["text"]
    for secret in (NAME, str(OWNER), f"user{OWNER}"):
        assert secret not in text and secret not in msg["text"]


def test_send_to_group_posts_the_draft_into_the_gate_group(h, monkeypatch):
    gate_group(h)
    _, msg = draft_message(h)
    posted = []
    mod, attr = _entry("group_post")
    monkeypatch.setattr(mod, attr, lambda token, method, payload: posted.append((token, method, payload)) or
                        {"ok": True, "result": {"message_id": 5}})
    res = press(msg, "Gửi vào nhóm")
    assert re.search(r"Đã gửi vào nhóm thử nghiệm lúc \d\d:\d\d\.", res["text"]), res
    sends = [p for p in posted if p[1] == "sendMessage"]
    assert len(sends) == 1
    assert int(sends[0][2]["chat_id"]) == GATE_CHAT and sends[0][2]["text"] == drafts(h)[0]["text"]
    assert drafts(h)[0]["status"] == "sent" and drafts(h)[0]["sent_at"]


def test_group_send_failure_keeps_the_draft(h, monkeypatch):
    gate_group(h)
    _, msg = draft_message(h)
    mod, attr = _entry("group_post")

    def boom(token, method, payload):
        raise RuntimeError("Bad Request: chat not found")
    monkeypatch.setattr(mod, attr, boom)
    res = press(msg, "Gửi vào nhóm")
    assert re.search(r"Không gửi được vào nhóm: .+\. Bản nháp vẫn giữ\.", res["text"]), res
    assert drafts(h)[0]["status"] == "draft" and drafts(h)[0]["error"]


def test_edit_button_asks_for_the_new_text(h):
    _, msg = draft_message(h)
    assert "Gõ lại cả tin, em thay bản nháp." in press(msg, "Sửa chữ")["text"]
    assert drafts(h)[0]["status"] == "draft"


def test_drop_button_drops_the_draft(h):
    _, msg = draft_message(h)
    assert "Đã bỏ bản nháp." in press(msg, "Bỏ")["text"]
    assert drafts(h)[0]["status"] == "dropped"


def test_gate_group_is_still_not_read_by_the_bot(h):
    gate_group(h)
    from core import group_intake
    assert group_intake._is_gate_group(GATE_CHAT) is True


# ---------------------------------------------------------------- chốt 06/12: O2, G2, G3, giờ yên lặng
DRAFT_HEAD = "📝 Nháp tin cho nhóm thử nghiệm:\n\n"
DRAFT_BUTTONS = ["Gửi vào nhóm", "Sửa chữ", "Bỏ"]


def test_o2_doing_button_in_o1_moves_the_bug_to_doing_without_telling_the_broker(h):
    bid = web_bug(h)
    o1 = h.ops.wait(lambda m: m["text"].startswith(f"🐞 Báo lỗi mới #{bid} "))
    assert len(o1) == 1
    before = len(h.outbox_rows())
    res = press(o1[0], "Đang xử lý")
    assert f"Đã chuyển #{bid} sang «Đang xử lý»." in res["text"], res
    assert bugs(h)[0]["status"] == "doing"
    assert len(h.outbox_rows()) == before, "O2 không nhắn môi giới"


def _ops_cmd(h, name, text):
    cursor = len(h.ops.sent)
    res = _entry("ops_command")(name, text, ADMIN_ID)
    msgs = [{"text": res.get("text") or "", "buttons": res.get("buttons") or []}] + h.ops.sent[cursor:]
    return res, msgs


def test_thongbao_makes_a_g2_draft_with_three_buttons(h):
    body = "Từ mai bot đọc được bài có nhiều giá trong một tin."
    _, msgs = _ops_cmd(h, "thongbao", body)
    hit = [m for m in msgs if m["text"] == DRAFT_HEAD + body]
    assert len(hit) == 1, [m["text"] for m in msgs]
    assert OpsSpy.labels(hit[0]) == DRAFT_BUTTONS
    rows = drafts(h)
    assert [(r["source"], r["text"], r["status"], r["bug_id"]) for r in rows] == [("thongbao", body, "draft", None)]


def test_thongbao_without_text_asks_for_it(h):
    _, msgs = _ops_cmd(h, "thongbao", "   ")
    assert any(m["text"] == "Gõ /thongbao kèm nội dung tin." for m in msgs), [m["text"] for m in msgs]
    assert drafts(h) == []


@pytest.mark.parametrize("wait,replaced", [(9 * 60 + 59, True), (10 * 60 + 1, False)])
def test_edit_replaces_the_draft_with_khanh_next_text_within_ten_minutes(h, monkeypatch, wait, replaced):
    t0 = dt.datetime(2026, 12, 6, 15, 0, tzinfo=VN)
    clock = Clock(monkeypatch, t0)
    _, msg = draft_message(h)
    old = drafts(h)[0]["text"]
    press(msg, "Sửa chữ")
    clock.set(t0 + dt.timedelta(seconds=wait))
    new = "🔧 TrueNest vừa sửa lỗi đọc giá. Cảm ơn anh chị!"
    cursor = len(h.ops.sent)
    res = _entry("ops_text")(new, ADMIN_ID)
    msgs = [{"text": (res or {}).get("text") or "", "buttons": (res or {}).get("buttons") or []}] + h.ops.sent[cursor:]
    if replaced:
        assert drafts(h)[0]["text"] == new and drafts(h)[0]["status"] == "draft"
        hit = [m for m in msgs if m["text"] == DRAFT_HEAD + new]
        assert len(hit) == 1 and OpsSpy.labels(hit[0]) == DRAFT_BUTTONS, [m["text"] for m in msgs]
    else:
        assert drafts(h)[0]["text"] == old, "quá 10 phút thì tin chữ không thay bản nháp"


def _quiet(start, end):
    db.set_quiet_hours(OWNER, {"mode": "custom", "start": start, "end": end})


def test_quiet_hours_over_10_delay_the_nudge_to_their_end_same_day(h, monkeypatch):
    clock = trial(h, monkeypatch)
    _quiet("09:00", "11:30")
    assert nudges(tick(h, clock, day(1, 10, 0))) == [], "giờ yên lặng phủ 10:00"
    assert nudges(tick(h, clock, day(1, 11, 0))) == []
    assert len(nudges(tick(h, clock, day(1, 11, 30)))) == 1, "hết giờ yên lặng cùng ngày thì gửi"


def test_quiet_hours_to_the_end_of_the_day_skip_the_nudge(h, monkeypatch):
    clock = trial(h, monkeypatch)
    _quiet("09:00", "00:00")
    for hh, mm in ((10, 0), (15, 0), (23, 59)):
        assert nudges(tick(h, clock, day(1, hh, mm))) == [], (hh, mm)
    assert nudges(tick(h, clock, day(2, 0, 5))) == [], "sang ngày khác không gửi bù"
