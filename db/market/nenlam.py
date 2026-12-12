"""NENLAM9 12/12: trộn thẻ «Nên làm» theo lớp + chống lặp bằng market_card_log (bao-cao.md mục 4).

Thứ tự lớp: a khách cụ thể (tối đa 2) → b khách mới tìm đúng loại căn (1) → c giá (1) → b2 gửi ngay cho khách (1)
→ d sửa tin (1) → e thẻ tuần (1, chỉ 1 ngày mỗi tuần, xoay chủ đề). Tối đa 5 thẻ; ít hơn
cũng được, không lấp bằng thẻ giá.
Chống lặp (kênh app): cùng (loại, khoá) hiện 2 ngày dữ liệu liền mà số không đổi (sig) thì nghỉ 3 ngày;
đã bấm nút thì nghỉ 7 ngày. Đã hiện trong chính ngày dữ liệu này thì giữ nguyên (mở lại trang không đổi thẻ).

Đo 2 tuần dùng miễn phí: ``python -m db.market.nenlam --stats [--days 14]`` đếm hiện/bấm theo loại thẻ.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import sqlite3
from contextlib import closing

from db.core import connect
from db.migrate import migrate_market_card_log

from .cards_new import LAYER

LAYER_CAP = (("a", 2), ("b", 1), ("c", 1), ("b2", 1), ("d", 1), ("e", 1))
WEEKLY_ORDER = ("result", "lease_edge", "pets", "post")
REST_SAME_DAYS, SAME_RUN = 3, 2
REST_OPENED_DAYS = 7
MAX_CARDS = 5


def card_key(card):
    if "key" in card:
        return str(card["key"])
    return str((card.get("listing_ids") or [""])[0])


def card_sig(card):
    return card.get("sig") or hashlib.sha1(str(card.get("why") or "").encode("utf-8")).hexdigest()[:12]


def _day(iso):
    return dt.date.fromisoformat(iso)


def _log_rows(broker_id, since, path=None):
    with closing(connect(path)) as conn:
        migrate_market_card_log(conn)
        return [dict(r) for r in conn.execute(
            "SELECT data_day, kind, listing_id, sig, opened_at FROM market_card_log "
            "WHERE broker_id=? AND channel='app' AND data_day>=?", (broker_id, since))]


def _rested(card, rows, data_day, now_ts):
    kind, key, sig = card["kind"], card_key(card), card_sig(card)
    mine = [r for r in rows if r["kind"] == kind and r["listing_id"] == key]
    if any(r["opened_at"] and float(r["opened_at"]) >= now_ts - REST_OPENED_DAYS * 86400 for r in mine):
        return True
    if any(r["data_day"] == data_day for r in mine):
        return False
    past = sorted({r["data_day"]: r for r in mine if r["data_day"] < data_day}.values(),
                  key=lambda r: r["data_day"], reverse=True)
    if not past:
        return False
    last = _day(past[0]["data_day"])
    run, prev = 0, None
    for r in past:
        d = _day(r["data_day"])
        if (prev is not None and (prev - d).days != 1) or (r["sig"] or "") != sig:
            break
        run, prev = run + 1, d
    return run >= SAME_RUN and (_day(data_day) - last).days <= REST_SAME_DAYS


def _weekly_pick(cands, rows, data_day):
    """Một thẻ tuần: đã có thẻ tuần ở ngày khác trong tuần này thì thôi; hôm nay có rồi thì giữ."""
    weekly = [r for r in rows if r["kind"] in WEEKLY_ORDER]
    today = [r for r in weekly if r["data_day"] == data_day]
    if today:
        keep = [c for c in cands if (c["kind"], card_key(c)) in {(r["kind"], r["listing_id"]) for r in today}]
        return keep[:1]
    monday = (_day(data_day) - dt.timedelta(days=_day(data_day).weekday())).isoformat()
    if any(monday <= r["data_day"] < data_day for r in weekly):
        return []
    last = {}
    for r in weekly:
        last[r["kind"]] = max(last.get(r["kind"], ""), r["data_day"])
    def rank(c):
        first = 0 if c["kind"] == "result" else 1          # kết quả tuần trước luôn trước
        return (first, last.get(c["kind"], ""), WEEKLY_ORDER.index(c["kind"]) if c["kind"] in WEEKLY_ORDER else 9)
    return sorted(cands, key=rank)[:1]


def mix(old_cards, new_cards, broker_id, data_day, now=None, path=None, max_cards=MAX_CARDS):
    """Trộn thẻ cũ (cards()) + thẻ mới (cards_new) theo lớp; bỏ thẻ đang nghỉ; đánh số lại."""
    now_ts = (now.timestamp() if now else dt.datetime.now().timestamp())
    since = (_day(data_day) - dt.timedelta(days=21)).isoformat() if data_day else "0000"
    rows = _log_rows(broker_id, since, path) if data_day else []
    pool = []
    for card in list(new_cards) + list(old_cards):   # cùng lớp: thẻ mới (cụ thể hơn) trước, vd. ít ảnh trước thiếu thông tin
        card = dict(card)
        card.setdefault("key", card_key(card))
        card.setdefault("layer", LAYER.get(card["kind"], "d"))
        card.setdefault("sig", card_sig(card))
        if not data_day or not _rested(card, rows, data_day, now_ts):
            pool.append(card)
    out = []
    for layer, cap in LAYER_CAP:
        cands = [c for c in pool if c["layer"] == layer]
        out += _weekly_pick(cands, rows, data_day) if layer == "e" and data_day else cands[:cap]
    out = out[:int(max_cards)]
    for n, card in enumerate(out, 1):
        card["n"] = n
    return out


def mark_opened(broker_id, kind, key, now_ts, path=None):
    """Ghi lần bấm nút của thẻ (kênh app, ngày dữ liệu gần nhất đã hiện thẻ đó). Trả số dòng ghi."""
    with closing(connect(path)) as conn:
        migrate_market_card_log(conn)
        row = conn.execute(
            "SELECT MAX(data_day) FROM market_card_log WHERE broker_id=? AND kind=? AND listing_id=? AND channel='app'",
            (broker_id, kind, str(key))).fetchone()
        if not row or not row[0]:
            return 0
        cur = conn.execute(
            "UPDATE market_card_log SET opened_at=? WHERE broker_id=? AND kind=? AND listing_id=? AND channel='app' "
            "AND data_day=? AND opened_at IS NULL", (int(now_ts), broker_id, kind, str(key), row[0]))
        conn.commit()
        return cur.rowcount


def stats_by_kind(since_day, path=None):
    """[{kind, shown, opened, brokers}] từ market_card_log kênh app, data_day ≥ since_day."""
    with closing(connect(path)) as conn:
        migrate_market_card_log(conn)
        return [{"kind": r[0], "shown": r[1], "opened": r[2], "brokers": r[3]} for r in conn.execute(
            "SELECT kind, COUNT(*), SUM(opened_at IS NOT NULL), COUNT(DISTINCT broker_id) FROM market_card_log "
            "WHERE channel='app' AND data_day>=? GROUP BY kind ORDER BY COUNT(*) DESC", (since_day,))]


def _main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--stats", action="store_true")
    ap.add_argument("--days", type=int, default=14)
    ap.add_argument("--db")
    args = ap.parse_args(argv)
    if args.stats:
        since = (dt.date.today() - dt.timedelta(days=args.days)).isoformat()
        print(json.dumps(stats_by_kind(since, args.db), ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(_main())
    except sqlite3.Error as exc:
        raise SystemExit(f"loi DB: {exc}")
