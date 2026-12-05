"""OPSACT 2c acceptance: which debt is this bill for. Spec: .coord/opsact/spec-2c.md.

ACCEPTANCE FILE: written by the gate. The coder must not edit it.
Broker and admin taps enter through bot.on_callback; only Telegram is faked.
"""
import io
import json
import re
import sqlite3
import time
from contextlib import redirect_stdout

import pytest

from opsbot2b_harness import (ADMIN, BROKER, BROKER2, STRANGER, FakeBot, Race, broker_ctx, cb, deal_row, dump,
                              load_ops_bot, need, outbox_rows, run, seed_deal)

A, B = "Anh Tuấn - 2PN An Thượng", "Chị Mai - Studio Mỹ An"
ASK = "Bạn ơi, bill này cho khoản nào ạ?"
SENT = "Em đã gửi bill cho admin kiểm tra rồi nhé ⏳"
EXPIRED = "Hết hạn rồi, bạn up lại ảnh giúp em nhé."
NO_DEBT = "Bạn không còn công nợ nào. Ảnh này em bỏ qua nhé 😊"
SEND_FAILED = "Em chưa gửi được bill. Bạn thử up lại giúp em nhé."
CHANGED = "Bill này đã thay đổi."
ALL_CLEAR = "✅ Đã xác nhận thanh toán, cảm ơn bạn!\nCông nợ đã được xóa. Bạn tiếp tục nhé 🎉"
STILL_OWES = "✅ Đã xác nhận thanh toán, cảm ơn bạn!\nBạn tiếp tục nhé 🎉"
REJECTED = "Bill chưa được duyệt. Tin vẫn giữ ở nháp. Bạn bấm «Đã thanh toán» gửi lại ảnh bill khác để em đăng tiếp."  # DEBTGATE C16, PRIVACYBILL A 04/12


def u16(text):
    return len(text.encode("utf-16-le")) // 2


def full(n):
    return f"{n:,}".replace(",", ".") + "đ"


def plain(text):
    return text.replace("<b>", "").replace("</b>", "")


def sql(path, query, *args):
    conn = sqlite3.connect(path)
    try:
        conn.execute(query, args)
        conn.commit()
    finally:
        conn.close()


class W:
    def __init__(self, path, wire, monkeypatch):
        import bot
        from core import config
        self.path, self.wire, self.mp, self.bot_mod = path, wire, monkeypatch, bot
        self.bot = FakeBot()
        self.ctx = {}
        self.closed = time.time() - 30 * 86400
        monkeypatch.setattr(config, "INTAKE_EVENTS", False)
        monkeypatch.setattr(config, "WEBAPP_URL", "https://app.example.test")
        clock = [int(time.time()) - 3600.0]

        def tick():
            clock[0] += 1.0
            return clock[0]

        monkeypatch.setattr(need("account.admin_billing"), "bill_sent_now", tick)

    def debt(self, name, fee, broker=BROKER, pending=False):
        did = seed_deal(self.path, broker=broker, commission_vnd=fee * 5, bill_sent=pending)
        self.closed += 60
        sql(self.path, "UPDATE deals SET client_name=?, fee_vnd=?, fee_reason='charged', closed_at=? WHERE id=?",
            name, fee, self.closed, did)
        return did

    def two(self, pending=False):
        return self.debt(A, 1_200_000, pending=pending), self.debt(B, 2_700_000)

    def context(self, uid):
        if uid not in self.ctx:
            self.ctx[uid] = broker_ctx(self.bot)
        return self.ctx[uid]

    def tap(self, uid, data, caption="bill"):
        update, q = cb(uid, data, caption)
        run(self.bot_mod.on_callback(update, self.context(uid)))
        assert len(q.answers) == 1, (data, q.answers)
        return q

    def yes(self, uid=BROKER, file_id="file-1"):
        self.context(uid).user_data["receipt_pending"] = {"file_id": file_id, "caption": ""}
        return self.tap(uid, "pay:receipt_yes")

    def ask(self, uid=BROKER, file_id="file-1"):
        q = self.yes(uid, file_id)
        assert q.edits and "bill này cho khoản nào" in q.edits[-1][0], q.edits
        return q

    def pick(self, q, label, uid=BROKER):
        found = [b for b in buttons(q) if b.text == label or b.text.startswith(label + " · ")]
        assert len(found) == 1, (label, [b.text for b in buttons(q)])
        return self.tap(uid, found[0].callback_data)

    def photos(self):
        if self.wire.fail:
            return [{"caption": c, "file": p, "data": [b.callback_data for r in kw["reply_markup"].inline_keyboard
                                                       for b in r]}
                    for _, p, c, kw in self.bot.photos]
        return [{"caption": p["caption"], "file": raw,
                 "data": re.findall(r"bill:[a-z0-9]+:(?:confirm|reject):[A-Za-z0-9:_-]+\.[0-9a-z]+", json.dumps(p))}
                for _, p, raw in self.wire.photos]

    def send(self, choice):
        self.pick(self.ask(), choice)
        photos = self.photos()
        assert photos
        return photos[-1]

    def decide(self, photo, action):
        data = next(d for d in photo["data"] if f":{action}:" in d)
        target, token = data.split(f":{action}:", 1)[1].rsplit(".", 1)
        return need("account.admin_billing").decide_bill(action, target, token, path=self.path)

    def state(self, did):
        row = deal_row(self.path, did)
        return row["paid"], row["bill_sent_at"]


def buttons(q):
    return [b for row in q.edits[-1][1]["reply_markup"].inline_keyboard for b in row]


def labels(q):
    rows = q.edits[-1][1]["reply_markup"].inline_keyboard
    assert all(len(r) == 1 for r in rows), rows
    assert len(rows) <= 6
    for b in buttons(q):
        assert b.callback_data is None or len(b.callback_data.encode()) <= 64
    return [r[0].text for r in rows]


@pytest.fixture
def w(dbp, wire, monkeypatch):
    return W(dbp, wire, monkeypatch)


@pytest.fixture(params=["ops", "broker_bot"])
def door(request, w):
    w.wire.fail = request.param == "broker_bot"
    return w


# ---------------------------------------------------------------- the question

def test_two_debts_show_the_approved_question(w):
    w.two(pending=True)
    q = w.ask()
    text, kw = q.edits[-1]
    assert text == (f"{ASK}\n\n1. {A}: 1.200.000đ (đang chờ duyệt bill)\n2. {B}: 2.700.000đ")
    assert labels(q) == ["1 · 1.200.000đ", "2 · 2.700.000đ", "Tất cả · 3.900.000đ"]
    assert not kw.get("parse_mode")
    assert not w.photos() and not w.bot.photos


def test_pilot_hides_every_amount_from_the_broker_only(w):
    w.two(pending=True)
    from db import gate
    assert gate.set_pilot_mode(ADMIN, True, path=w.path)["kind"] == "ok"
    q = w.ask()
    assert q.edits[-1][0] == f"{ASK}\n\n1. {A} (đang chờ duyệt bill)\n2. {B}"
    assert labels(q) == ["1", "2", "Tất cả"]
    w.pick(q, "Tất cả")
    assert "3.900.000đ" in w.photos()[-1]["caption"]


def test_one_debt_keeps_the_old_path(door):
    did = door.debt(A, 1_200_000)
    q = door.yes()
    assert q.edits[-1][0] == SENT
    photo = door.photos()[-1]
    assert did in photo["data"][0] and "📅 Ngày chốt:" in photo["caption"]


def test_no_debt_keeps_the_old_sentence(w):
    assert w.yes().edits[-1][0] == NO_DEBT
    assert not w.photos()


@pytest.mark.parametrize("n", [2, 3, 4, 5])
def test_up_to_five_debts_fit_on_one_page(w, n):
    fees = [1_000_000 + i * 10_001 for i in range(n)]
    for i, fee in enumerate(fees):
        w.debt(f"Khách {i + 1}", fee)
    assert labels(w.ask()) == [f"{i + 1} · {full(f)}" for i, f in enumerate(fees)] + [f"Tất cả · {full(sum(fees))}"]


@pytest.mark.parametrize("n", [6, 7, 9, 10])
def test_from_six_debts_pages_wrap_and_keep_numbering(w, n):
    fees = [800_000 + i * 12_345 for i in range(n)]
    for i, fee in enumerate(fees):
        w.debt(f"Khách {i + 1}", fee)
    q = w.ask()
    tail = ["Xem thêm", "Mở dashboard", f"Tất cả · {full(sum(fees))}"]
    for start in list(range(0, n, 3)) + [0]:
        assert labels(q) == [f"{i + 1} · {full(fees[i])}" for i in range(start, min(n, start + 3))] + tail
        for i, fee in enumerate(fees):
            assert f"{i + 1}. Khách {i + 1}: {full(fee)}" in q.edits[-1][0]
        link = next(b for b in buttons(q) if b.text == "Mở dashboard")
        from core import config  # V3CUT 27/11: tiền tố theo công tắc WEBAPP_UI, không cứng /v2
        assert link.web_app.url == "https://app.example.test/%s/dashboard" % (config.WEBAPP_UI if config.WEBAPP_UI in ("v2", "v3") else "v2")
        q = w.pick(q, "Xem thêm")
    assert not w.photos()


def test_a_debt_on_a_later_page_can_be_picked(w):
    ids = [w.debt(f"Khách {i + 1}", 900_000 + i) for i in range(7)]
    q = w.pick(w.ask(), "Xem thêm")
    w.pick(q, "5")
    assert ids[4] in w.photos()[-1]["data"][0]
    assert [w.state(d)[1] is not None for d in ids] == [i == 4 for i in range(7)]


def test_equal_closing_times_have_a_stable_order(w):
    ids = [w.debt(f"Khách {i}", 1_000_000 + i) for i in range(4)]
    sql(w.path, "UPDATE deals SET closed_at=?", w.closed)
    got = [d["id"] for d in need("db").unpaid_deals(BROKER, path=w.path)]
    assert got == sorted(ids)


def test_names_cannot_break_the_list(w):
    w.debt("Anh\nTuấn\n2. Giả", 1_200_000)
    w.debt("M" * 100, 2_700_000)
    lines = w.ask().edits[-1][0].split("\n")
    assert len(lines) == 4 and lines[2] == "1. Anh Tuấn 2. Giả: 1.200.000đ"


def test_a_very_long_list_stays_inside_telegram(w):
    for i in range(60):
        w.debt(f"K{i} " + "x" * 90, 1_000_000)
    q = w.ask()
    assert u16(q.edits[-1][0]) <= 4096
    assert "1. K0 " in q.edits[-1][0]
    q = w.pick(q, "Xem thêm")
    assert u16(q.edits[-1][0]) <= 4096 and "4. K3 " in q.edits[-1][0]


# ---------------------------------------------------------------- picking

@pytest.mark.parametrize("idx", [0, 1])
def test_the_picked_debt_gets_the_bill(door, idx):
    ids = door.two()
    q = door.pick(door.ask(), str(idx + 1))
    assert q.edits[-1][0] == SENT
    photo, = door.photos()
    assert ids[idx] in photo["data"][0] and (A, B)[idx] in photo["caption"]
    assert door.state(ids[idx])[1] is not None and door.state(ids[1 - idx])[1] is None


def test_two_uploads_can_cover_two_debts(w):
    a, b = w.two()
    w.send("1")
    w.send("2")
    first, second = w.photos()
    assert a in first["data"][0] and b in second["data"][0]
    assert w.state(a)[1] and w.state(b)[1] and w.state(a)[1] != w.state(b)[1]


def test_all_sends_one_photo_with_total_and_lines(door):
    a, b = door.two()
    door.pick(door.ask(), "Tất cả")
    photo, = door.photos()
    body = plain(photo["caption"]).replace("[Bản thử] ", "")
    assert body == ("💰 Broker Lan Anh vừa up bill chuyển khoản!\n\n💵 Số tiền: 3.900.000đ\n"
                    f"📝 Deal: {A}: 1.200.000đ\n📝 Deal: {B}: 2.700.000đ\n\n"
                    "Bạn check tài khoản giúp em nhé 👇")
    assert "<b>Lan Anh</b>" in photo["caption"] and "<b>3.900.000đ</b>" in photo["caption"]
    assert len(photo["data"]) == 2 and all(len(d.encode()) <= 64 for d in photo["data"])
    assert a not in photo["data"][0] and b not in photo["data"][0]
    assert door.state(a)[1] is not None and door.state(a) == door.state(b)


def test_group_caption_is_escaped(w):
    w.debt("<b>A&B", 1_200_000)
    w.debt(B, 2_700_000)
    assert "📝 Deal: &lt;b&gt;A&amp;B: 1.200.000đ" in w.send("Tất cả")["caption"]


def test_group_caption_is_cut_and_keeps_the_total(door):
    for i in range(30):
        door.debt(f"Khách {i + 1} " + "&😀" * 20, 1_000_001)
    caption = door.send("Tất cả")["caption"]
    base = caption.replace("[Bản thử] ", "")
    assert u16(base) <= 960
    assert "<b>30.000.030đ</b>" in base
    assert "\n…\n" in base and base.endswith("Bạn check tài khoản giúp em nhé 👇")
    assert "📝 Deal: Khách 1 " in base


@pytest.mark.parametrize("choice", ["1", "Tất cả"])
def test_double_tap_sends_one_photo_and_keeps_the_message(w, choice):
    w.two()
    q = w.ask()
    first = w.pick(q, choice)
    second = w.pick(q, choice)
    assert first.edits[-1][0] == SENT and second.edits == []
    assert len(w.photos()) == 1


def test_two_taps_at_the_same_moment_send_one_photo(w):
    import asyncio
    w.two()
    w.wire.fail = True
    data = next(b.callback_data for b in buttons(w.ask()) if b.text.startswith("Tất cả"))

    class Slow(FakeBot):
        async def send_photo(self, **kw):
            await asyncio.sleep(0.05)
            return await super().send_photo(**kw)

    ctx = w.context(BROKER)
    ctx.bot = slow = Slow()

    async def both():
        await asyncio.gather(*(w.bot_mod.on_callback(cb(BROKER, data)[0], ctx) for _ in range(2)))

    run(both())
    assert len(slow.photos) == 1


def test_two_open_questions_keep_their_own_photo(w):
    a, b = w.two()
    w.wire.fail = True
    first, second = w.ask(file_id="photo-a"), w.ask(file_id="photo-b")
    w.pick(second, "2")
    w.pick(first, "1")
    sent = w.photos()
    assert [p["file"] for p in sent] == ["photo-b", "photo-a"]
    assert b in sent[0]["data"][0] and a in sent[1]["data"][0]


@pytest.mark.parametrize("how", ["restart", "another_broker", "menu", "forged"])
def test_an_unknown_question_sends_nothing(w, how):
    w.two()
    w.debt("Của Minh", 500_000, broker=BROKER2)
    w.debt("Của Minh 2", 600_000, broker=BROKER2)
    data, uid = buttons(w.ask())[0].callback_data, BROKER
    if how == "restart":
        w.ctx.clear()
    elif how == "another_broker":
        uid = BROKER2
    elif how == "menu":
        from core.utils import clear_pending_steps
        clear_pending_steps(w.context(BROKER), BROKER)
    else:
        data = "pay:pick:ffffffff:0"
    before = dump(w.path)
    q = w.tap(uid, data)
    assert q.edits[-1][0] == EXPIRED
    assert not w.photos() and not w.bot.photos and dump(w.path) == before


@pytest.mark.parametrize("tail", ["99", "-1", "p99", "x", ""])
def test_a_bad_choice_is_harmless(w, tail):
    w.two()
    nonce = buttons(w.ask())[0].callback_data.rsplit(":", 1)[0]
    w.tap(BROKER, f"{nonce}:{tail}")
    assert not w.photos() and not w.bot.photos


@pytest.mark.parametrize("change", ["fee", "sent", "paid"])
def test_a_changed_pick_redraws_and_sends_nothing(w, change):
    a, _ = w.two()
    w.debt("Khách 3", 800_000)
    q = w.ask()
    column, value = {"fee": ("fee_vnd", 1_300_000), "sent": ("bill_sent_at", 12.5), "paid": ("paid", 1)}[change]
    sql(w.path, f"UPDATE deals SET {column}=? WHERE id=?", value, a)
    new = w.pick(q, "1")
    assert new.edits[-1][0].startswith(ASK) and not w.photos()
    assert buttons(new)[0].callback_data != buttons(q)[0].callback_data
    assert w.pick(q, "2").edits == [] and not w.photos()


def test_an_unchanged_pick_survives_a_change_elsewhere(w):
    a, b = w.two()
    q = w.ask()
    sql(w.path, "UPDATE deals SET fee_vnd=1300000 WHERE id=?", a)
    w.pick(q, "2")
    assert b in w.photos()[-1]["data"][0]


def test_all_needs_the_list_that_was_shown(w):
    w.two()
    q = w.ask()
    w.debt("Khoản mới", 500_000)
    new = w.pick(q, "Tất cả")
    assert "Tất cả · 4.400.000đ" in labels(new) and not w.photos()


@pytest.mark.parametrize("left,text", [(1, EXPIRED), (0, NO_DEBT)])
def test_a_shrunk_list_uses_the_old_sentences(w, left, text):
    ids = w.two()
    q = w.ask()
    for did in ids[: 2 - left]:
        sql(w.path, "UPDATE deals SET paid=1 WHERE id=?", did)
    assert w.pick(q, "Tất cả").edits[-1][0] == text
    assert not w.photos()


def test_failed_send_writes_nothing(w):
    a, b = w.two()

    class Down(FakeBot):
        async def send_photo(self, **kw):
            raise RuntimeError("down")

    w.wire.fail = True
    q = w.ask()
    w.context(BROKER).bot = down = Down()
    w.pick(q, "Tất cả")
    assert w.state(a) == w.state(b) == (0, None)
    assert down.to(BROKER) == [SEND_FAILED]


def test_failed_replacement_keeps_the_old_group(w):
    a, b = w.two()
    old = w.send("Tất cả")
    before = w.state(a), w.state(b)
    q = w.ask()

    class Down(FakeBot):
        async def send_photo(self, **kw):
            raise RuntimeError("down")

    w.wire.fail = True
    w.context(BROKER).bot = Down()
    w.pick(q, "1")
    assert (w.state(a), w.state(b)) == before
    assert w.decide(old, "confirm")["ok"]


def test_a_debt_changed_during_send_is_not_half_written(w):
    a, b = w.two()

    class Meanwhile(FakeBot):
        async def send_photo(self, **kw):
            sql(w.path, "UPDATE deals SET paid=1 WHERE id=?", a)
            return await super().send_photo(**kw)

    w.wire.fail = True
    q = w.ask()
    w.context(BROKER).bot = fake = Meanwhile()
    w.pick(q, "Tất cả")
    assert w.state(b) == (0, None)
    assert fake.to(BROKER) == [SEND_FAILED]
    data = fake.photos[-1][3]["reply_markup"].inline_keyboard[0][0].callback_data
    assert w.tap(ADMIN, data).answers == [(CHANGED, True)]
    assert w.state(b) == (0, None)


def test_no_admin_uses_the_old_sentence(w):
    a, b = w.two()
    q = w.ask()
    from core import config
    w.mp.setattr(config, "ADMIN_TELEGRAM_ID", 0)
    w.pick(q, "Tất cả")
    assert w.state(a) == w.state(b) == (0, None)
    assert any("chưa cấu hình" in t for t in w.bot.to(BROKER))


# ---------------------------------------------------------------- deciding a group

@pytest.mark.parametrize("action", ["confirm", "reject"])
def test_one_decision_closes_every_member_once(door, action):
    a, b = door.two()
    photo = door.send("Tất cả")
    res = door.decide(photo, action)
    assert res["ok"]
    if action == "confirm":
        assert door.state(a)[0] == door.state(b)[0] == 1
        assert res["notice"]["text"] == ALL_CLEAR
        again = "Deal này đã xác nhận thanh toán rồi."
    else:
        assert door.state(a) == door.state(b) == (0, None)
        assert res["notice"]["text"] == REJECTED
        again = "Bill này đã xử lý rồi."
    assert res["notice"]["broker_id"] == BROKER
    second = door.decide(photo, action)
    assert (second["ok"], second["text"], second["notice"]) == (False, again, None)


def test_reject_after_confirm_is_refused(w):
    w.two()
    photo = w.send("Tất cả")
    assert w.decide(photo, "confirm")["ok"]
    assert w.decide(photo, "reject")["text"] == "Deal này đã xác nhận thanh toán rồi, không từ chối được."


@pytest.mark.parametrize("action", ["confirm", "reject"])
def test_broker_bot_button_decides_the_group(w, action):
    a, b = w.two()
    w.wire.fail = True
    photo = w.send("Tất cả")
    data = next(d for d in photo["data"] if f":{action}:" in d)
    assert w.tap(STRANGER, data).answers[0][1] is True
    assert w.state(a)[0] == 0 and w.state(a)[1] is not None
    q = w.tap(ADMIN, data, caption="💰 Broker A<B & C")
    assert q.captions[-1][0].startswith("💰 Broker A&lt;B &amp; C\n\n")
    assert w.state(a)[0] == w.state(b)[0] == (1 if action == "confirm" else 0)
    assert w.bot.to(BROKER) == [ALL_CLEAR if action == "confirm" else REJECTED]


@pytest.mark.parametrize("action", ["confirm", "reject"])
def test_cli_decides_the_group_and_queues_one_notice(w, action):
    a, b = w.two()
    data = next(d for d in w.send("Tất cả")["data"] if f":{action}:" in d)
    target, token = data.split(f":{action}:", 1)[1].rsplit(".", 1)
    report = need("tgkit.ops_report")
    out = io.StringIO()
    with redirect_stdout(out):
        assert report.main(["--env", "staging", f"bill-{action}", target, token]) == 0
    assert json.loads(out.getvalue())["ok"] is True
    assert len(outbox_rows(w.path, "admin_action_notice")) == 1
    assert w.state(a)[0] == w.state(b)[0] == (1 if action == "confirm" else 0)


def test_group_button_fits_the_installed_ops_bot(w):
    w.two()
    w.mp.setenv("TRUENEST_ENV", "e" * 21)
    photo = w.send("Tất cả")
    ops = load_ops_bot("ops_bot_opsact2c")
    assert len(photo["data"]) == 2
    for data in photo["data"]:
        head, token = data.rsplit(".", 1)
        assert ops.BILL_RE.fullmatch(data)
        assert len(f"{head}.{'z' * 10}".encode()) <= 64


def test_wrong_mark_changes_nothing(w):
    w.two()
    target = w.send("Tất cả")["data"][0].split(":confirm:", 1)[1].rsplit(".", 1)[0]
    before = dump(w.path)
    for token in (None, "1", "BAD"):
        assert need("account.admin_billing").decide_bill("confirm", target, token, path=w.path)["text"] == CHANGED
    assert dump(w.path) == before


@pytest.mark.parametrize("action", ["confirm", "reject"])
@pytest.mark.parametrize("route", ["decide", "core_bare", "core_expected"])
def test_no_single_path_splits_a_group(w, action, route):
    a, b = w.two()
    w.send("Tất cả")
    mod = need("account.admin_billing")
    sent = w.state(a)[1]
    before = w.state(a), w.state(b)
    if route == "decide":
        res = mod.decide_bill(action, a, mod.bill_token(sent), path=w.path)
    else:
        kw = {"expected_sent_at": sent} if route == "core_expected" else {}
        res = getattr(mod, f"{action}_bill")(a, path=w.path, **kw)
    assert (res["ok"], res["text"], res["notice"]) == (False, CHANGED, None)
    assert (w.state(a), w.state(b)) == before


@pytest.mark.parametrize("action", ["confirm", "reject"])
def test_group_write_is_all_or_nothing(w, action):
    a, b = w.two()
    photo = w.send("Tất cả")
    before = w.state(a), w.state(b)
    sql(w.path, f"CREATE TRIGGER stop_b BEFORE UPDATE ON deals WHEN OLD.id='{b}' "
                "BEGIN SELECT RAISE(ABORT, 'stop'); END")
    try:
        res = w.decide(photo, action)
    except sqlite3.DatabaseError:
        res = {"ok": False}
    assert not res["ok"]
    assert (w.state(a), w.state(b)) == before


def test_a_member_changed_outside_stops_the_group(w):
    a, b = w.two()
    photo = w.send("Tất cả")
    sql(w.path, "UPDATE deals SET bill_sent_at=NULL WHERE id=?", a)
    assert w.decide(photo, "confirm")["text"] == CHANGED
    assert w.state(b)[0] == 0


def test_simultaneous_group_decisions_have_one_winner(w):
    a, b = w.two()
    photo = w.send("Tất cả")
    race = Race().install(w.mp, "bill_groups")
    got = race.run(lambda: w.decide(photo, "confirm"), lambda: w.decide(photo, "reject"))
    assert sum(r["ok"] for r in got) == 1
    assert sum(bool(r["notice"]) for r in got) == 1
    assert w.state(a)[0] == w.state(b)[0]


# ---------------------------------------------------------------- replacing (D3)

@pytest.mark.parametrize("idx", [0, 1])
def test_picking_a_member_cancels_the_whole_group(door, idx):
    ids = door.two()
    old = door.send("Tất cả")
    new = door.send(str(idx + 1))
    other = ids[1 - idx]
    assert door.state(ids[idx])[1] is not None and door.state(other) == (0, None)
    for action in ("confirm", "reject"):
        res = door.decide(old, action)
        assert (res["ok"], res["text"], res["notice"]) == (False, CHANGED, None)
    assert door.state(other) == (0, None)
    res = door.decide(new, "confirm")
    assert res["ok"] and res["notice"]["text"] == STILL_OWES
    assert door.decide(old, "confirm")["text"] == CHANGED


def test_replaced_member_can_be_sent_again(w):
    a, b = w.two()
    w.send("Tất cả")
    w.send("1")
    q = w.ask()
    assert q.edits[-1][0].endswith(f"2. {B}: 2.700.000đ")
    w.pick(q, "2")
    assert b in w.photos()[-1]["data"][0] and w.state(a)[1] != w.state(b)[1]


def test_a_second_all_replaces_the_first(w):
    a, b = w.two()
    old, new = w.send("Tất cả"), w.send("Tất cả")
    assert old["data"] != new["data"]
    assert w.decide(old, "confirm")["text"] == CHANGED
    assert w.decide(new, "confirm")["ok"] and w.state(a)[0] == w.state(b)[0] == 1


def test_all_replaces_older_single_bills(w):
    a, b = w.two()
    old = w.send("1")
    new = w.send("Tất cả")
    assert w.decide(old, "confirm")["text"] == CHANGED
    assert w.decide(new, "confirm")["ok"] and w.state(a)[0] == w.state(b)[0] == 1


# ---------------------------------------------------------------- D4

def test_single_confirm_drops_the_false_sentence_while_debt_remains(w):
    w.two()
    first, second = w.send("1"), w.send("2")
    assert w.decide(first, "confirm")["notice"]["text"] == STILL_OWES
    assert w.decide(second, "confirm")["notice"]["text"] == ALL_CLEAR


def test_group_confirm_drops_it_when_a_newer_debt_remains(w):
    w.two()
    photo = w.send("Tất cả")
    w.debt("Khoản mới", 500_000)
    assert w.decide(photo, "confirm")["notice"]["text"] == STILL_OWES


def test_another_brokers_debt_does_not_count(w):
    w.two()
    w.debt("Của Minh", 500_000, broker=BROKER2)
    assert w.decide(w.send("Tất cả"), "confirm")["notice"]["text"] == ALL_CLEAR


# ---------------------------------------------------------------- waiting alert

def test_waiting_group_is_one_alert_with_the_total(w):
    a, b = w.two()
    single = w.debt("Của Minh", 500_000, broker=BROKER2, pending=True)
    target = w.send("Tất cả")["data"][0].split(":confirm:", 1)[1].rsplit(".", 1)[0]
    sent = w.state(a)[1]
    items = {i["target"]: i for i in need("account.ops_signals_money").bill_wait(time.time() + 2 * 86400, path=w.path)}
    assert set(items) == {target, single}
    item = items[target]
    assert item["key"] == f"bill_wait:{target}:{int(sent)}"
    assert (item["data"]["fee"], item["data"]["deal_id"], item["data"]["bill_sent_at"]) == (3_900_000, target, sent)
    assert "số phí 3.900.000đ" in need("account.ops_act")._text("bill_wait", item["data"])


@pytest.mark.parametrize("action", ["confirm", "reject"])
def test_waiting_alert_decides_the_whole_group(w, action):
    a, b = w.two()
    w.send("Tất cả")
    data, = [i["data"] for i in need("account.ops_signals_money").bill_wait(time.time() + 2 * 86400, path=w.path)]
    fn = getattr(need("account.admin_billing"), f"{action}_bill")
    assert fn(data["deal_id"], path=w.path, expected_sent_at=data["bill_sent_at"])["ok"]
    assert w.state(a)[0] == w.state(b)[0] == (1 if action == "confirm" else 0)


# ---------------------------------------------------------------- round 2: found by reading the first implementation

@pytest.mark.parametrize("route", ["decide", "core"])
@pytest.mark.parametrize("action", ["confirm", "reject"])
@pytest.mark.parametrize("tables", ["none", "some"])
def test_an_unknown_group_is_gone(w, tables, action, route):
    w.two()
    if tables == "some":
        w.send("Tất cả")
    before = dump(w.path)
    mod = need("account.admin_billing")
    target = "many:000000000000"
    if route == "decide":
        res = mod.decide_bill(action, target, "abc", path=w.path)
    else:
        res = getattr(mod, f"{action}_bill")(target, path=w.path)
    assert (res["ok"], res["kind"], res["text"]) == (False, "not_found", "Deal này không còn nữa.")
    assert res["notice"] is None and dump(w.path) == before


@pytest.mark.parametrize("action", ["confirm", "reject"])
def test_a_missing_member_stops_the_whole_group(w, action):
    a, b = w.two()
    photo = w.send("Tất cả")
    sql(w.path, "DELETE FROM deals WHERE id=?", a)
    before = dump(w.path)
    res = w.decide(photo, action)
    assert (res["ok"], res["text"], res["notice"]) == (False, CHANGED, None)
    assert dump(w.path) == before


@pytest.mark.parametrize("action", ["confirm", "reject"])
def test_a_refused_group_decision_writes_nothing(w, action):
    a, b = w.two()
    photo = w.send("Tất cả")
    sql(w.path, "UPDATE deals SET bill_sent_at=NULL WHERE id=?", a)
    before = dump(w.path)
    assert w.decide(photo, action)["text"] == CHANGED
    assert dump(w.path) == before


def test_group_caption_cuts_the_name_at_100_and_a_label_at_120(w):
    import db
    real = db.get_broker
    w.mp.setattr(db, "get_broker", lambda *a, **kw: {**(real(*a, **kw) or {}), "display_name": "Q" * 300})
    w.debt("W" * 300, 1_200_000)
    w.debt(B, 2_700_000)
    caption = w.send("Tất cả")["caption"]
    name, = re.findall(r"(Q+)…", caption)
    label, = re.findall(r"(W+)…", caption)
    assert len(name) in (99, 100) and len(label) in (119, 120)


def test_the_worst_name_still_leaves_the_total(door):
    import db
    real = db.get_broker
    door.mp.setattr(db, "get_broker", lambda *a, **kw: {**(real(*a, **kw) or {}), "display_name": "&" * 300})
    door.debt("&" * 300, 1_200_000)
    door.debt("&" * 300, 2_700_000)
    base = door.send("Tất cả")["caption"].replace("[Bản thử] ", "")
    assert u16(base) <= 960
    assert "<b>3.900.000đ</b>" in base and base.endswith("Bạn check tài khoản giúp em nhé 👇")


@pytest.mark.parametrize("tail", ["²", "p²"])
def test_a_digit_that_is_not_a_number_is_harmless(w, tail):
    for i in range(6):
        w.debt(f"Khách {i + 1}", 1_000_000)
    stem = buttons(w.ask())[0].callback_data.rsplit(":", 1)[0]
    before = dump(w.path)
    w.tap(BROKER, f"{stem}:{tail}")
    assert not w.photos() and not w.bot.photos and dump(w.path) == before


def test_the_question_uses_the_shared_fee_rule(w):
    from db import gate
    w.two()
    w.mp.setattr(gate, "fee_is_shown", lambda *a, **kw: False)
    assert labels(w.ask()) == ["1", "2", "Tất cả"]


def test_a_group_that_could_not_be_recorded_is_reported(door):
    import db
    a, b = door.two()
    q = door.ask()

    def broken(*a, **kw):
        raise sqlite3.OperationalError("database is locked")

    door.mp.setattr(db, "record_bill_group", broken)
    door.pick(q, "Tất cả")
    assert door.bot.to(BROKER) == [SEND_FAILED]
    assert (door.state(a), door.state(b)) == ((0, None), (0, None))
    assert door.decide(door.photos()[-1], "confirm")["text"] == "Deal này không còn nữa."


@pytest.mark.parametrize("timed", [False, True])
@pytest.mark.parametrize("action", ["confirm", "reject"])
def test_a_group_born_just_before_a_single_update_is_not_split(w, action, timed):
    """C6 without a lock taken before the UPDATE (OPSACT r2 pins that the condition holds at the write)."""
    import db
    a, b = w.two(pending=True)
    old = w.state(a)[1]
    born = old + 5
    snaps = [{"id": a, "fee": 1_200_000, "bill_sent_at": old}, {"id": b, "fee": 2_700_000, "bill_sent_at": None}]
    real, fired = sqlite3.connect, []

    class Conn(sqlite3.Connection):
        def execute(self, query, *args):
            if not fired and str(query).lstrip().lower().startswith("update deals"):
                fired.append(1)
                assert db.record_bill_group("many:aaaaaaaaaaaa", BROKER, born, snaps, path=w.path)
            return super().execute(query, *args)

    w.mp.setattr(sqlite3, "connect", lambda *x, **kw: real(*x, **{"factory": Conn, **kw}))
    kw = {"expected_sent_at": old} if timed else {}
    res = getattr(need("account.admin_billing"), f"{action}_bill")(a, path=w.path, **kw)
    assert fired == [1], "no UPDATE of deals was seen"
    assert (res["ok"], res["text"], res["notice"]) == (False, CHANGED, None)
    assert (w.state(a), w.state(b)) == ((0, born), (0, born))


@pytest.mark.parametrize("column,value", [("bill_sent_at", 1_700_000_000.5), ("fee_vnd", 999_000)])
def test_a_bill_or_fee_changed_during_send_is_not_grouped(w, column, value):
    """C2: the paid case is above; a newer bill or another fee must stop the group too."""
    a, b = w.two()

    class Meanwhile(FakeBot):
        async def send_photo(self, **kw):
            sql(w.path, f"UPDATE deals SET {column}=? WHERE id=?", value, a)
            return await super().send_photo(**kw)

    w.wire.fail = True
    q = w.ask()
    w.context(BROKER).bot = fake = Meanwhile()
    w.pick(q, "Tất cả")
    assert w.state(a) == (0, value if column == "bill_sent_at" else None)
    assert w.state(b) == (0, None)
    assert fake.to(BROKER) == [SEND_FAILED]
    data = fake.photos[-1][3]["reply_markup"].inline_keyboard[0][0].callback_data
    assert w.tap(ADMIN, data).answers == [(CHANGED, True)]
