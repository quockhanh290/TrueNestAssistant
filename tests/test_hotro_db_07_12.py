"""HOTRO 07/12, đặc tả review-06-12/hotro-dac-ta.md mục 8 (ý 4, 5, 6, 10, 14) ở tầng dữ liệu db.support.

Mỗi test một tệp SQLite riêng (tmp_path). Giờ truyền vào (now_ts), ngày tính theo giờ Việt Nam."""
import datetime as dt
import sqlite3
from contextlib import closing

import pytest

from core import config
import db
from db import support, vntime

VN = dt.timezone(dt.timedelta(hours=7))
B1, B2 = 880001, 880002


@pytest.fixture
def world(monkeypatch, tmp_path):
    path = str(tmp_path / "hotro.db")
    monkeypatch.setattr(config, "DB_PATH", path)
    db.init_db()
    for uid in (B1, B2):
        db.get_or_create_broker(uid, f"u{uid}", f"Môi giới {uid}")
    monkeypatch.setattr(support, "is_outside_group", lambda _bid: False)
    return path


def ts(y, mo, d, h, mi=0):
    return dt.datetime(y, mo, d, h, mi, tzinfo=VN).timestamp()


def ban(path, uid):
    with closing(sqlite3.connect(path)) as conn:
        conn.execute("INSERT OR REPLACE INTO spam_strikes (broker_id, strikes, banned, created_at, updated_at) "
                     "VALUES (?, 3, 1, 0, 0)", (uid,))
        conn.commit()


def raw(path, q, a=()):
    with closing(sqlite3.connect(path)) as conn:
        conn.row_factory = sqlite3.Row
        return [dict(r) for r in conn.execute(q, a).fetchall()]


# ---------------------------------------------------------------- ý 6: chỉ thêm dòng
def test_tables_refuse_update_and_delete(world):
    t = support.create_ticket(B1, "khac", "Cho em hỏi cách đổi số điện thoại", now_ts=ts(2026, 12, 7, 9))
    with closing(sqlite3.connect(world)) as conn:
        for q in ("UPDATE support_tickets SET category='goi'", "DELETE FROM support_tickets",
                  "UPDATE support_events SET text='x'", "DELETE FROM support_events"):
            with pytest.raises(sqlite3.DatabaseError, match="append-only"):
                conn.execute(q)
    assert support.get(t["id"])["category"] == "khac"


def test_status_is_the_newest_status_event(world):
    t = support.create_ticket(B1, "app", "Màn Dashboard ghi 0 căn", now_ts=ts(2026, 12, 7, 9))
    support.set_status(t["id"], "doing", now_ts=ts(2026, 12, 7, 10))
    support.reply(t["id"], "Em đã sửa rồi ạ", now_ts=ts(2026, 12, 7, 11))
    kinds = [e["kind"] for e in support.get(t["id"])["events"]]
    assert kinds.count("status") == 3                # new, doing, replied: thêm dòng, không sửa dòng
    assert support.get(t["id"])["status"] == "replied"
    out, changed = support.set_status(t["id"], "closed", "fixed", now_ts=ts(2026, 12, 7, 12))
    assert changed and out["status_key"] == "fixed" and out["status_name"] == "Đã sửa"
    # đóng rồi: bấm lại không thêm sự kiện, không dòng outbox thứ hai
    _, again = support.set_status(t["id"], "closed", "notbug", now_ts=ts(2026, 12, 7, 13))
    assert not again
    assert len(raw(world, "SELECT * FROM outbox_notifications WHERE ntype='support_closed'")) == 1


# ---------------------------------------------------------------- ý 4: trần ngày VN + O6 một lần
def test_eleventh_ticket_refused_until_vn_midnight_and_o6_once(world):
    cap = []
    day = ts(2026, 12, 7, 8)
    for i in range(10):
        support.create_ticket(B1, "khac", f"Câu hỏi số {i} của em", now_ts=day + i)
    for _ in range(2):
        with pytest.raises(support.SupportError) as exc:
            support.create_ticket(B1, "khac", "Câu hỏi số 11 của em", now_ts=day + 60, notify_cap=cap.append,
                                  notify_ops=lambda p: pytest.fail("không O1 khi quá trần"))
        assert exc.value.code == "daily_limit" and exc.value.extra["n"] == 10
    assert len(raw(world, "SELECT * FROM support_tickets")) == 10
    assert len(cap) == 1 and cap[0]["text"] == f"Môi giới {B1} · mã {B1} đã chạm trần 10 yêu cầu hôm nay; tin sau không mở yêu cầu mới."
    # 23:59 VN vẫn chặn; 00:00 VN hôm sau mở lại (máy Calgary cách VN 14 giờ: không dùng ngày của máy)
    with pytest.raises(support.SupportError):
        support.create_ticket(B1, "khac", "Vẫn hôm nay giờ VN", now_ts=ts(2026, 12, 7, 23, 59))
    assert support.create_ticket(B1, "khac", "Sang ngày mới giờ VN", now_ts=ts(2026, 12, 8, 0, 0))["id"]


def test_banned_two_per_day_and_one_open(world):
    ban(world, B1)
    t = support.create_ticket(B1, "goi", "Em không vi phạm gì, xin mở lại", now_ts=ts(2026, 12, 7, 9))
    head = raw(world, "SELECT * FROM support_tickets WHERE id=?", (t["id"],))[0]
    assert (head["category"], head["was_banned"]) == ("khoa", 1)       # bị khoá: luôn danh mục «khoa»
    with pytest.raises(support.SupportError) as exc:
        support.create_ticket(B1, "khoa", "Yêu cầu thứ hai khi yêu cầu đầu còn mở", now_ts=ts(2026, 12, 7, 10))
    assert exc.value.code == "open_limit" and exc.value.extra["so"] == t["id"]
    support.set_status(t["id"], "closed", now_ts=ts(2026, 12, 7, 11))
    t2 = support.create_ticket(B1, "khoa", "Yêu cầu thứ hai sau khi đóng", now_ts=ts(2026, 12, 7, 12))
    support.set_status(t2["id"], "closed", now_ts=ts(2026, 12, 7, 13))
    with pytest.raises(support.SupportError) as exc:
        support.create_ticket(B1, "khoa", "Yêu cầu thứ ba trong ngày", now_ts=ts(2026, 12, 7, 14))
    assert exc.value.code == "daily_limit" and exc.value.extra["n"] == 2


def test_outside_group_two_per_day(world, monkeypatch):
    monkeypatch.setattr(support, "is_outside_group", lambda bid: bid == B2)
    for i in range(2):
        support.create_ticket(B2, "khac", f"Câu hỏi ngoài nhóm {i}", now_ts=ts(2026, 12, 7, 9, i))
    with pytest.raises(support.SupportError) as exc:
        support.create_ticket(B2, "khac", "Câu hỏi ngoài nhóm thứ ba", now_ts=ts(2026, 12, 7, 10))
    assert exc.value.extra["n"] == 2


# ---------------------------------------------------------------- ý 9 (tầng dữ liệu), 10
def test_followup_reopens_and_closed_ticket_takes_no_message(world):
    o4 = []
    t = support.create_ticket(B1, "dang_can", "Bot đọc giá 8 triệu thành 80 triệu", now_ts=ts(2026, 12, 7, 9))
    support.reply(t["id"], "Em sửa rồi ạ", now_ts=ts(2026, 12, 7, 10))
    support.add_message(B1, t["id"], "Link gửi khách vẫn giá cũ", now_ts=ts(2026, 12, 7, 11), notify_ops=o4.append)
    assert support.get(t["id"])["status"] == "new"
    assert o4 and o4[0]["text"] == f"💬 Yêu cầu #{t['id']} có tin mới từ Môi giới {B1}:\n«Link gửi khách vẫn giá cũ»"
    with pytest.raises(support.SupportError) as exc:
        support.add_message(B2, t["id"], "Yêu cầu của người khác", now_ts=ts(2026, 12, 7, 12))
    assert exc.value.status == 404
    support.set_status(t["id"], "closed", actor="broker", broker_id=B1, now_ts=ts(2026, 12, 7, 12))
    with pytest.raises(support.SupportError) as exc:
        support.add_message(B1, t["id"], "Hỏi tiếp sau khi đóng", now_ts=ts(2026, 12, 7, 13))
    assert exc.value.code == "closed"
    assert not raw(world, "SELECT * FROM outbox_notifications WHERE ntype='support_closed'")   # môi giới tự đóng: S9 ngay


def test_auto_close_after_seven_days_replied_without_message(world):
    t = support.create_ticket(B1, "khac", "Hỏi cách gia hạn gói", now_ts=ts(2026, 12, 1, 9))
    support.reply(t["id"], "Anh vào Cài đặt › Gói ạ", now_ts=ts(2026, 12, 1, 10))
    other = support.create_ticket(B2, "khac", "Yêu cầu chưa trả lời", now_ts=ts(2026, 12, 1, 9))
    assert support.auto_close(now_ts=ts(2026, 12, 8, 9, 59)) == []
    assert support.auto_close(now_ts=ts(2026, 12, 8, 10, 1)) == [t["id"]]
    assert support.get(t["id"])["status"] == "closed" and support.get(other["id"])["status"] == "new"
    assert not raw(world, "SELECT * FROM outbox_notifications WHERE ntype='support_closed'")   # không nhắn


# ---------------------------------------------------------------- ý 14: ops hỏng
def test_ops_failure_keeps_ticket_and_counts_in_o7(world):
    def broken(_payload):
        raise RuntimeError("telegram down")
    t = support.create_ticket(B1, "bot", "Gửi 3 tin liền mà bot im lặng", now_ts=ts(2026, 12, 7, 9), notify_ops=broken)
    ev = [e["kind"] for e in support.get(t["id"])["events"]]
    assert "notify_fail" in ev
    support.create_ticket(B2, "app", "Nút gọi không bấm được", now_ts=ts(2026, 12, 7, 9), notify_ops=lambda p: True)
    assert support.ops_counts() == (2, 0, 1)
    assert support.text("O7", n=2, m=0, k=1) == "Hỗ trợ: 2 mới · 0 đang xử lý · 1 chưa báo được"
    # môi giới không nhận được trả lời không tính là «chưa báo được» cho ops
    support.mark_notified(t["id"], False, "Forbidden")
    support.mark_notified(t["id"], True)
    assert support.ops_counts()[2] == 1


def test_o1_wording_and_photo_count(world):
    seen = []
    ban(world, B1)
    t = support.create_ticket(B1, "khoa", "Em không vi phạm gì", photos=["/media/a.jpg"], now_ts=ts(2026, 12, 7, 9),
                              notify_ops=seen.append, source="bot")
    assert seen[0]["text"] == (f"🆘 Yêu cầu #{t['id']} · Tài khoản bị khoá · 🚫 tài khoản bị khoá\nMôi giới {B1} · mã {B1}\n"
                               "Từ: chat bot, màn —\n«Em không vi phạm gì»\n1 ảnh")


# ---------------------------------------------------------------- dữ liệu Báo lỗi PILOTBUG chuyển sang yêu cầu
def test_legacy_bug_reports_become_tickets_once(world):
    from db import pilot_bugs
    r = pilot_bugs.create_report(B1, "photo", "Gửi 5 ảnh mà bot lưu 3", source="bot", now_ts=ts(2026, 12, 6, 9))
    pilot_bugs.update_report(r["id"], "fixed", "Đã sửa lỗi ghép album", now_ts=ts(2026, 12, 6, 10))
    mine = support.list_mine(B1)
    support.list_mine(B1)                                    # migrate chạy lại: không chép lần hai
    assert len(raw(world, "SELECT * FROM support_tickets WHERE legacy_bug_id=?", (r["id"],))) == 1
    t = [x for x in mine if x["text"] == "Gửi 5 ảnh mà bot lưu 3"][0]
    assert (t["category"], t["source"], t["status_key"]) == ("dang_can", "bot", "fixed")
    full = support.get_mine(B1, t["id"])
    assert [e["text"] for e in full["thread"] if e["kind"] == "reply"] == ["Đã sửa lỗi ghép album"]
    assert support.count_today(B1, now_ts=ts(2026, 12, 6, 11)) == 0      # dữ liệu cũ không ăn vào trần


def test_vn_day_bounds_against_host_clock():
    # 7/12 23:30 giờ VN = 7/12 09:30 Calgary: vẫn ngày 7/12 VN
    start, end = support.vn_day_bounds(ts(2026, 12, 7, 23, 30))
    assert start == ts(2026, 12, 7, 0) and end == ts(2026, 12, 8, 0)
    assert vntime.from_ts(start).hour == 0


def test_banned_followups_capped_at_three_per_vn_day(world):
    ban(world, B1)
    t = support.create_ticket(B1, "khoa", "Xin mở lại tài khoản", now_ts=ts(2026, 12, 7, 8))
    support.reply(t["id"], "Anh chờ em xem lại ạ", now_ts=ts(2026, 12, 7, 8, 30))
    for i in range(3):
        support.add_message(B1, t["id"], f"Em hỏi thêm lần {i}", now_ts=ts(2026, 12, 7, 9, i))
    with pytest.raises(support.SupportError) as exc:
        support.add_message(B1, t["id"], "Em hỏi thêm lần thứ tư", now_ts=ts(2026, 12, 7, 10))
    assert exc.value.code == "followup_limit" and exc.value.extra["n"] == 3
    assert support.add_message(B1, t["id"], "Sang ngày mới giờ VN", now_ts=ts(2026, 12, 8, 0, 1))["id"] == t["id"]
