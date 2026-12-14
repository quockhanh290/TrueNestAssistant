"""DEMANDHOOK lô A-3 — khối số đếm trong bản tin sáng (khung 24h = "hôm qua").

ACCEPTANCE FILE (rule R21): written by the gate (Opus). Do not edit, rename, skip or xfail.
Spec: .coord/demandhook-2026-11-29/spec.md, lô A-3 + luật L1–L8.

HỢP ĐỒNG GIAO DIỆN cho người code:
  * Đường thật: ``reminders.feat_remind_digests.run(ReminderSender(bot), now)`` (cửa sổ 08:00–11:00
    giờ VN) → ``_morning(broker_id, now, start_ts, noon_ts, end_ts)`` → ``db.remind_digests.
    build_morning_brief(...)``. Số đếm tính trước bằng ``db.demand_counts`` (xem
    test_demandhook_rules.py), hàm ghép chữ là hàm thuần.
  * ``load_counts`` dùng ``now`` được truyền vào (test cũng vá time.time / vntime.now về cùng giờ).
  * Câu (đọc trên chữ đã bỏ thẻ HTML, mỗi ý một dòng):
      dòng 1  "Hôm qua N người đang tìm thuê <khu>"   (<khu> theo area_phrase, L6, L8)
      dòng 2  "M người hợp ít nhất một căn của <anh/chị> — căn hợp nhiều nhất: <tên căn> (K người)"
      dòng 3  "P người tìm <loại> <khoảng giá> mà kho <anh/chị> chưa có"   (chỉ khi P ≥ 3)
      MG kho trống: dòng 1 có thêm "chuyển tiếp 1 bài là sáng mai có số người hợp căn".
  * Nút: "📝 Chuyển tiếp thêm căn"; "✏️ Bổ sung căn thiếu thông tin" chỉ khi có căn đang cho thuê
    thiếu quận / số phòng / giá; "Tắt bản tin sáng" với callback_data "notify:off:notify_digest".
  * Cờ: ``notify_digest`` (/thongbao). Tắt → không có khối; MG kho trống không có tin.
  * Một tin mỗi ngày: chung khoá gửi-một-lần "morning_brief".

Hand totals (fixture 24h, cells c1..c9 — xem test_demandhook_rules.py):
  MG A có căn đang cho thuê: a1 NHS 1PN 13,2tr · a2 Sơn Trà 2PN 19tr · a7 Sơn Trà 1PN 12tr ·
  a3 NHS 3PN 30tr; và căn không tính: Hải Châu nháp / đã thuê / đã xoá, NHS studio đã thuê.
  Khu (L6) = NHS + Sơn Trà (2 căn mỗi quận) → N = 19 (không phải 12 + 9 = 21).
  M = ô c1 3 + c2 2 + c3 4 + c9 3 = 12 (cộng theo từng căn sẽ ra 17). K = a2, 7 người.
  P = c8 studio dưới 7tr, 4 người (căn studio đã thuê không lấp chỗ trống).
  MG kho trống, không mã khu → people_total 46, "ở Đà Nẵng".
  MG kho trống, mã khu k_son_tra (lô A-1) → Sơn Trà 24h = 2 + 4 + 3 = 9.
"""
import asyncio
import datetime as dt
import re
import time
from contextlib import closing
import sqlite3

import pytest
from telegram.error import BadRequest

import db
from db import vntime
from db.listing_rules import district_code
from reminders import feat_remind_digests
from reminders.feat_reminders import ReminderSender

from dh_harness import (BotHarness, CL, EXPECTED, HC, NHS, ST, assert_no_zero_no_source,
                        demand_counts, kb_spec, no_counts, plain, run, write_counts)

NOW = dt.datetime(2026, 11, 29, 8, 30, tzinfo=vntime.VN_TZ)
A, E, B = 7301, 7302, 7303           # A has listings, E has none, B only in Cẩm Lệ (no demand)
ACTION_FIELDS = ("callback_data", "url", "web_app", "switch_inline_query",
                 "switch_inline_query_current_chat", "login_url", "copy_text")


class StrictBot:
    """Records sends; rejects a button with no action like Telegram does."""

    def __init__(self):
        self.calls = []

    async def send_message(self, chat_id, text, reply_markup=None, parse_mode=None, **kw):
        self.calls.append({"chat_id": chat_id, "text": text, "markup": reply_markup})
        for row in (reply_markup.inline_keyboard if reply_markup else []):
            for b in row:
                if not [f for f in ACTION_FIELDS if getattr(b, f, None)]:
                    raise BadRequest("Can't parse inlinekeyboardbutton: text buttons are not "
                                     "allowed in the inline keyboard")

    def to(self, uid):
        return [c for c in self.calls if c["chat_id"] == uid]


def _clock(monkeypatch, now):
    ts = vntime.to_ts(now)
    monkeypatch.setattr(time, "time", lambda: ts)
    monkeypatch.setattr(vntime, "now", lambda *a, **k: now)


def _listing(broker, district, bedrooms, price, status="submitted"):
    parsed = {}
    if district:
        parsed["district"] = district
    if bedrooms is not None:
        parsed["bedrooms"] = bedrooms
    if price is not None:
        parsed["price_vnd"] = price
    created = db.create_listing(broker, raw_text="Cho thuê căn hộ test", parsed=parsed,
                                status="draft" if status == "draft" else "submitted")
    lid = created if isinstance(created, str) else created[0]
    if status not in ("submitted", "draft"):
        db.set_listing_status(lid, status)
    return lid


def _active(path, *uids):
    ts = vntime.to_ts(NOW)
    with closing(sqlite3.connect(path)) as conn, conn:
        for uid in uids:
            conn.execute("UPDATE brokers SET last_seen_at = ?, created_at = ? WHERE user_id = ?",
                         (ts - 3600, ts - 5 * 86400, uid))


def build(monkeypatch, tmp_path, *, extra_incomplete=False):
    h = BotHarness(monkeypatch, tmp_path)
    _clock(monkeypatch, NOW - dt.timedelta(hours=2))
    for uid in (A, E, B):
        db.get_or_create_broker(uid, f"user{uid}", f"User {uid}")
        db.update_broker(uid, pronoun="anh")
        db.set_broker_phone(uid, "0905123456")
    ids = {
        "a1": _listing(A, NHS, 1, 13_200_000),
        "a2": _listing(A, ST, 2, 19_000_000),
        "a7": _listing(A, ST, 1, 12_000_000),
        "a3": _listing(A, NHS, 3, 30_000_000),
        "hc_draft": _listing(A, HC, 1, 5_000_000, "draft"),
        "hc_deleted": _listing(A, HC, 1, 5_000_000, "deleted"),
        "hc_rented": _listing(A, HC, 1, 5_000_000, "rented"),
        "nhs_rented": _listing(A, NHS, 0, 5_000_000, "rented"),
        "b1": _listing(B, CL, 1, 9_000_000),
    }
    if extra_incomplete:
        ids["a_nodistrict"] = _listing(A, None, 2, 9_000_000)
    _active(h.db_path, A, E, B)
    _clock(monkeypatch, NOW)
    return h, ids


def send(now=NOW, bot=None):
    bot = bot or StrictBot()
    asyncio.run(feat_remind_digests.run(ReminderSender(bot), now))
    return bot


def demand_msgs(bot, uid):
    return [c for c in bot.to(uid) if "người đang tìm thuê" in plain(c["text"])]


def lines(text):
    return [plain(x) for x in re.split(r"\n", text or "") if plain(x)]


def line_num(text, pattern):
    for ln in lines(text):
        m = re.search(pattern, ln)
        if m:
            return int(m.group(1)), ln
    return None, None


def btn(markup, label):
    return [b for row in (markup.inline_keyboard if markup else []) for b in row if b.text == label]


# 1. MG có căn → N, M, K, P đúng như tính tay; người tìm 2 quận chỉ đếm 1 lần.
def test_broker_with_listings_gets_the_hand_counted_block(monkeypatch, tmp_path):
    demand_counts()
    build(monkeypatch, tmp_path)
    write_counts(tmp_path, monkeypatch, now=NOW)
    bot = send()
    got = demand_msgs(bot, A)
    assert len(got) == 1, [plain(c["text"]) for c in bot.to(A)]
    text = got[0]["text"]
    n, ln = line_num(text, r"Hôm qua (\d+) người đang tìm thuê ở (?:%s|%s) hoặc (?:%s|%s)"
                     % (NHS, ST, NHS, ST))
    assert n == EXPECTED["24h"][(NHS, ST)] == 19, lines(text)
    m, ln2 = line_num(text, r"(\d+) người hợp ít nhất một căn")
    assert m == 12, lines(text)
    assert "căn hợp nhiều nhất" in ln2 and "(7 người)" in ln2, ln2
    p, ln3 = line_num(text, r"(\d+) người tìm .+ mà danh mục .*chưa có")   # KHOCAN2 06/12 (ea4fb264): «kho» -> «danh mục»
    assert p == 4, lines(text)
    assert btn(got[0]["markup"], "📝 Chuyển tiếp thêm căn"), kb_spec(got[0]["markup"])
    assert not btn(got[0]["markup"], "✏️ Bổ sung căn thiếu thông tin"), kb_spec(got[0]["markup"])
    off = btn(got[0]["markup"], "Tắt bản tin sáng")
    assert off and off[0].callback_data == "notify:off:notify_digest", kb_spec(got[0]["markup"])
    assert_no_zero_no_source(text, "broker A brief")


def test_missing_info_button_only_when_an_open_listing_lacks_a_field(monkeypatch, tmp_path):
    demand_counts()
    build(monkeypatch, tmp_path, extra_incomplete=True)
    write_counts(tmp_path, monkeypatch, now=NOW)
    bot = send()
    got = demand_msgs(bot, A)
    assert len(got) == 1, [plain(c["text"]) for c in bot.to(A)]
    assert btn(got[0]["markup"], "✏️ Bổ sung căn thiếu thông tin"), kb_spec(got[0]["markup"])
    # the listing with no district changes neither the districts nor the numbers
    n, _ = line_num(got[0]["text"], r"Hôm qua (\d+) người đang tìm thuê")
    m, _ = line_num(got[0]["text"], r"(\d+) người hợp ít nhất một căn")
    assert (n, m) == (19, 12), lines(got[0]["text"])


# 2. Ô thiếu quận hoặc thiếu số phòng không làm tăng M.
def test_incomplete_cells_do_not_raise_m(monkeypatch, tmp_path):
    demand_counts()
    build(monkeypatch, tmp_path)
    data = __import__("dh_harness").sample()
    cells = data["windows"]["24h"]["cells"]
    # people who would fit a1 (NHS 1PN 13,2tr) but have no district / no bedrooms / no budget
    cells += [{"districts": [], "bed_min": 1, "bed_max": 1, "budget_bucket_m": 10, "people": 20},
              {"districts": [NHS], "bed_min": None, "bed_max": None, "budget_bucket_m": 10, "people": 30},
              {"districts": [NHS], "bed_min": 1, "bed_max": 1, "budget_bucket_m": None, "people": 40}]
    write_counts(tmp_path, monkeypatch, now=NOW, data=data)
    bot = send()
    got = demand_msgs(bot, A)
    assert len(got) == 1
    m, _ = line_num(got[0]["text"], r"(\d+) người hợp ít nhất một căn")
    assert m == 12, lines(got[0]["text"])


# 3. Giá căn bằng đúng ngân sách × 1,2 thì hợp; vượt 1 đồng thì không.
@pytest.mark.parametrize("price,expected_m", [(13_200_000, 5), (13_200_001, None)])
def test_price_boundary_in_the_brief(monkeypatch, tmp_path, price, expected_m):
    demand_counts()
    h = BotHarness(monkeypatch, tmp_path)
    _clock(monkeypatch, NOW - dt.timedelta(hours=2))
    uid = 7310
    db.get_or_create_broker(uid, "u", "U")
    db.update_broker(uid, pronoun="anh")
    _listing(uid, NHS, 1, price)            # c1 3 + c2 2 = 5 when it fits
    _active(h.db_path, uid)
    _clock(monkeypatch, NOW)
    write_counts(tmp_path, monkeypatch, now=NOW)
    bot = send()
    got = demand_msgs(bot, uid)
    assert len(got) == 1, [plain(c["text"]) for c in bot.to(uid)]
    m, ln = line_num(got[0]["text"], r"(\d+) người hợp ít nhất một căn")
    assert m == expected_m, (price, lines(got[0]["text"]))
    assert_no_zero_no_source(got[0]["text"], "price boundary")


# 4. MG kho trống → có tin, chỉ gồm khối số đếm (toàn thành phố khi không có mã khu).
def test_empty_inventory_broker_gets_the_block_only(monkeypatch, tmp_path):
    demand_counts()
    build(monkeypatch, tmp_path)
    write_counts(tmp_path, monkeypatch, now=NOW)
    bot = send()
    mine = bot.to(E)
    assert len(mine) == 1, [plain(c["text"]) for c in mine]
    text = mine[0]["text"]
    n, ln = line_num(text, r"Hôm qua (\d+) người đang tìm thuê ở Đà Nẵng")
    assert n == EXPECTED["24h"]["city"] == 46, lines(text)
    assert "chuyển tiếp 1 bài là sáng mai có số người hợp căn" in plain(text), plain(text)
    assert "hợp ít nhất một căn" not in plain(text) and "📌" not in text, plain(text)
    assert btn(mine[0]["markup"], "📝 Chuyển tiếp thêm căn"), kb_spec(mine[0]["markup"])
    assert not btn(mine[0]["markup"], "✏️ Bổ sung căn thiếu thông tin")
    off = btn(mine[0]["markup"], "Tắt bản tin sáng")
    assert off and off[0].callback_data == "notify:off:notify_digest", kb_spec(mine[0]["markup"])
    assert_no_zero_no_source(text, "empty broker brief")


def test_empty_inventory_broker_uses_the_area_code_from_start(monkeypatch, tmp_path):
    # L6: no listing yet → district of the k_ code saved at /start (lô A-1), read back from the DB.
    demand_counts()
    h = BotHarness(monkeypatch, tmp_path)
    uid = 7320

    async def go():
        await h.onboard(uid, ["k_" + district_code(ST)])
    no_counts(tmp_path, monkeypatch)
    run(go())
    h.ctxs.clear()                          # nothing carried in memory: the brief reads the DB
    _active(h.db_path, uid)
    _clock(monkeypatch, NOW)
    write_counts(tmp_path, monkeypatch, now=NOW)
    bot = send()
    mine = bot.to(uid)
    assert len(mine) == 1, [plain(c["text"]) for c in mine]
    n, _ = line_num(mine[0]["text"], r"Hôm qua (\d+) người đang tìm thuê có tính " + ST)
    assert n == EXPECTED["24h"][ST] == 9, lines(mine[0]["text"])


# 5. Cờ bản tin tắt → không có tin (MG kho trống), không có khối (MG có căn).
def test_digest_flag_off_means_no_block(monkeypatch, tmp_path):
    demand_counts()
    build(monkeypatch, tmp_path)
    write_counts(tmp_path, monkeypatch, now=NOW)
    db.set_notify_pref(E, "notify_digest", False)
    db.set_notify_pref(A, "notify_digest", False)
    bot = send()
    assert bot.to(E) == [], [plain(c["text"]) for c in bot.to(E)]
    assert demand_msgs(bot, A) == [], [plain(c["text"]) for c in bot.to(A)]


# 6. Tệp cũ hơn 3 giờ → bản tin giống hệt khi không có số; MG kho trống không có tin.
def test_stale_file_gives_todays_brief_unchanged(monkeypatch, tmp_path):
    demand_counts()
    build(monkeypatch, tmp_path, extra_incomplete=True)
    bounds = feat_remind_digests._bounds(NOW)
    no_counts(tmp_path, monkeypatch)
    baseline = {uid: feat_remind_digests._morning(uid, NOW, *bounds) for uid in (A, E, B)}
    write_counts(tmp_path, monkeypatch, now=NOW, age=dt.timedelta(hours=3, minutes=5))
    stale = {uid: feat_remind_digests._morning(uid, NOW, *bounds) for uid in (A, E, B)}
    for uid in (A, E, B):
        b, s = baseline[uid], stale[uid]
        assert (b is None) == (s is None), (uid, b, s)
        if b is not None:
            assert s[0] == b[0], (uid, s[0], b[0])
            assert kb_spec(s[1]) == kb_spec(b[1]), (uid, kb_spec(s[1]), kb_spec(b[1]))
            assert "người đang tìm thuê" not in plain(s[0]), plain(s[0])
    assert baseline[E] is None, "an empty-inventory broker gets nothing without counts"
    bot = send()
    assert bot.to(E) == [], [plain(c["text"]) for c in bot.to(E)]


# 7. Không có số 0 nào; không có chữ Facebook / Radar — kể cả MG mà khu không ai tìm.
def test_no_zero_and_no_source_for_any_broker(monkeypatch, tmp_path):
    demand_counts()
    build(monkeypatch, tmp_path)
    write_counts(tmp_path, monkeypatch, now=NOW)
    bot = send()
    for uid in (A, E, B):
        for c in bot.to(uid):
            assert_no_zero_no_source(c["text"], f"broker {uid}")
            assert not re.search(r"(?<!\d)0 người", plain(c["text"])), plain(c["text"])
    # B: only Cẩm Lệ, nobody looks there → no "hợp" line at all (L7)
    for c in bot.to(B):
        assert "hợp ít nhất một căn" not in plain(c["text"]), plain(c["text"])


# 8. Chạy cửa sổ gửi 2 lần trong một ngày → chỉ 1 tin mỗi MG.
def test_one_message_per_day(monkeypatch, tmp_path):
    demand_counts()
    build(monkeypatch, tmp_path)
    write_counts(tmp_path, monkeypatch, now=NOW)
    bot = StrictBot()
    send(NOW, bot)
    later = NOW + dt.timedelta(hours=1)
    _clock(monkeypatch, later)
    write_counts(tmp_path, monkeypatch, now=later, name="demand_counts_2.json")
    send(later, bot)
    assert len(bot.to(E)) == 1, [plain(c["text"]) for c in bot.to(E)]
    assert len(bot.to(A)) == 1, [plain(c["text"]) for c in bot.to(A)]


def test_brief_never_writes_the_counts_file(monkeypatch, tmp_path):
    demand_counts()
    build(monkeypatch, tmp_path)
    path = write_counts(tmp_path, monkeypatch, now=NOW)
    before = path.read_bytes()
    import os
    mtime = os.stat(path).st_mtime_ns
    send()
    assert path.read_bytes() == before and os.stat(path).st_mtime_ns == mtime
