"""Bản chụp đêm Radar mini (sweep + supply) cho test bộ dựng market.db (db/market/build.py).

Đặc tả: docs/design/market-bulletin-spec-2026-12-11.md mục «13. Bộ dựng market.db». Lược đồ bảng Radar chép đúng
tên bảng/cột của bản chép D:/TrueNest/radar-backup-2026-11-28 (chỉ đọc sqlite_master, không chép dữ liệu thật).
Mọi bài, tên, SĐT, mã bài dưới đây là GIẢ.

Giờ chạy giả: NOW = 30/11/2026 04:40 giờ VN (thứ Hai) -> ngày dữ liệu D = 29/11 (Chủ nhật), tuần 23–29/11,
tuần trước 16–22/11, giá 30 ngày 31/10..29/11, supply_offer 35 ngày 26/10..29/11, ngân sách 90 ngày 01/09..29/11.

Số tính tay (EXPECTED bên dưới):
  Giá chào Sơn Trà·2PN 30 ngày [15,18,20,21,22,25,25]      -> n 7, p25 19.0, trung vị 21.0, p75 23.5
     (loại: dup_of, kind=sale, giá 150 tr và 0,5 tr, nhà phố 'house', bài 28/10 và 20/10 ngoài 30 ngày)
  Giá chào Tất cả·2PN = Sơn Trà + 1 tin không rõ quận 30 tr  -> n 8, p25 19.5, trung vị 21.5, p75 25.0
  Tuần Sơn Trà·2PN [15,20,25,25,21]                         -> n 5, trung vị 21.0, ≤20 tr 40 %, ≤22 tr 60 %
  Studio Ngũ Hành Sơn [6 (căn hộ 0 PN),7,8,9,10]           -> n 5, p25 7.0, trung vị 8.0, p75 9.0
  Hải Châu·1PN [9,10,12]                                    -> n 3, p25 9.5, trung vị 10.0, p75 11.0
  Khách Sơn Trà·2PN: 11 bài (1 bài ngân sách 200 tr ngoài khoảng, 1 cặp trùng giữ giờ sớm 18/11,
     bài 01/09 00:30 ở biên 90 ngày được tính, bài 31/08 23:30 bị loại), ngân sách [12,12,14,16,16,16,18,20,25,25]
     -> n 10, trung vị 16.0, ≥16 tr 70 %, ≥20 tr 30 %, ≥22 tr 20 %; ngày D 3 bài; tuần 6 bài
  Khách Tất cả·2PN = Sơn Trà + 1 bài «Hải Châu hoặc Thanh Khê» 22 tr -> 12 bài, 11 ngân sách, trung vị 16.0, ≥22 27.3 %
  Khách Liên Chiểu·3PN+: 12 bài ngày D không ghi ngân sách (để ngày D đủ 15 bài -> status 'ok')
"""
import hashlib
import json
import os
import sqlite3
from datetime import date, datetime, timedelta, timezone

VN = timezone(timedelta(hours=7))
NOW = datetime(2026, 11, 30, 4, 40, 0, tzinfo=VN)
DATA_DAY = "2026-11-29"
WEEK_START, WEEK_END, PREV_START = "2026-11-23", "2026-11-29", "2026-11-16"
STAMP_SWEEP = "20261130-041903"
STAMP_SUPPLY = "20261130-041905"     # hai tệp chụp lệch giây nhau: bộ dựng chọn từng loại độc lập
STAMP_YESTERDAY = "20261129-041902"

FAKE_PHONES = ("0905123456", "0905 123 456", "0912888777")
FAKE_NAMES = ("Nguyễn Văn Giả", "Trần Thị Thử")
FAKE_STREET = "12 Đường Giả Lập"
POST_PREFIX = "fbpost_"              # mã bài gốc, không được xuất hiện nguyên văn trong market.db

# Lược đồ chép từ bản chép Radar 28/11 (sqlite_master), chỉ các bảng bộ dựng đọc.
SWEEP_SCHEMA = """
CREATE TABLE stories(
        post_id TEXT PRIMARY KEY,
        group_id TEXT,
        creation_time INTEGER,
        poster_id TEXT,
        poster_name TEXT,
        message_text TEXT,
        intent TEXT,
        is_demand INTEGER DEFAULT 0,
        first_seen_at TEXT, image_urls TEXT);
CREATE TABLE runs(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        run_id TEXT,
        started_at TEXT,
        finished_at TEXT,
        group_id TEXT,
        calls INTEGER,
        pages INTEGER,
        stories_seen INTEGER,
        stories_new INTEGER,
        stories_dup INTEGER,
        demand_new INTEGER,
        verdict TEXT,
        note TEXT);
"""

SUPPLY_SCHEMA = """
CREATE TABLE supply_items (
  post_id TEXT PRIMARY KEY, group_id TEXT, poster_id TEXT, posted_at INTEGER, first_seen_date TEXT, kind TEXT,
  price_vnd INTEGER, price_raw TEXT, bedrooms REAL, bathrooms REAL, property_type TEXT, district TEXT,
  district_source TEXT, street_raw TEXT, street_norm TEXT, phones TEXT, has_phone INTEGER DEFAULT 0,
  has_image INTEGER DEFAULT 0, amenities TEXT, pets TEXT, floor INTEGER, direction TEXT, negotiable INTEGER,
  beach_distance TEXT, contract_term TEXT, deposit TEXT, price_includes TEXT, owner_or_agent TEXT, availability TEXT,
  nearby TEXT, text_hash TEXT, dup_of TEXT, dup_rule TEXT, parsed_at TEXT
);
"""


def ts_vn(day, hh=10, mm=0):
    y, m, d = map(int, day.split("-"))
    return int(datetime(y, m, d, hh, mm, tzinfo=VN).timestamp())


def k16(post_id):
    """Khoá supply_offer.k theo đặc tả: sha256(post_id)[:16]."""
    return hashlib.sha256(post_id.encode("utf-8")).hexdigest()[:16]


# ------------------------------------------------------------------ supply_items
# (post_id, first_seen_date, kind, price_triệu, bedrooms, property_type, district ASCII, dup_of, extra dict)
def supply_rows():
    rows = []
    n = [0]

    def add(day, price, bed, ptype, dist, kind="rent", dup_of=None, **extra):
        n[0] += 1
        rows.append(dict(post_id=f"{POST_PREFIX}s{n[0]:04d}", first_seen_date=day, kind=kind,
                         price_vnd=None if price is None else int(round(price * 1_000_000)),
                         bedrooms=bed, property_type=ptype, district=dist, dup_of=dup_of, **extra))
    # Sơn Trà 2PN: tuần này 15, 20, 25, 25 (căn hộ) + 21 (condo); 31/10 (biên 30 ngày) 18; 10/11 22
    add("2026-11-25", 15, 2.0, "apartment", "Son Tra", contract_term="long term", availability="now", pets="allowed",
        price_includes='["water"]', amenities='["wifi", "ac", "kitchen"]')                      # FLAG_ROW_ON
    add("2026-11-25", 20, 2.0, "apartment", "Son Tra", contract_term=None, availability=None, pets=None,
        price_includes="[]", amenities="[]")                                                     # FLAG_ROW_OFF
    add("2026-11-25", 25, 2.0, "apartment", "Son Tra")
    add("2026-11-29", 25, 2.0, "apartment", "Son Tra")
    add("2026-11-27", 21, 2.0, "condo", "Son Tra")
    add("2026-10-31", 18, 2.0, "apartment", "Son Tra")
    add("2026-11-10", 22, 2.0, "apartment", "Son Tra")
    # loại khỏi giá 30 ngày nhưng vẫn vào supply_offer (35 ngày, kind rent, không dup)
    add("2026-10-28", 10, 2.0, "apartment", "Son Tra")          # ngoài 30 ngày, trong 35 ngày
    add("2026-11-25", 150, 2.0, "apartment", "Son Tra")         # giá > 100 tr -> price_m NULL
    add("2026-11-25", 0.5, 2.0, "apartment", "Son Tra")         # giá < 1 tr  -> price_m NULL
    add("2026-11-25", 12, 2.0, "house", "Son Tra")              # nhà phố: không phải căn hộ
    add("2026-11-25", 30, 2.0, "apartment", None)               # không rõ quận: chỉ vào «Tất cả»
    # loại hẳn
    add("2026-10-20", 30, 2.0, "apartment", "Son Tra")          # ngoài 35 ngày
    add("2026-11-25", 5, 2.0, "apartment", "Son Tra", dup_of=f"{POST_PREFIX}s0001")
    add("2026-11-25", 50, 2.0, "apartment", "Son Tra", kind="sale")
    # Ngũ Hành Sơn studio: 7, 8, 9, 10 (studio) + 6 (căn hộ 0 PN = studio)
    for p in (7, 8, 9, 10):
        add("2026-11-26", p, None, "studio", "Ngu Hanh Son")
    add("2026-11-26", 6, 0.0, "apartment", "Ngu Hanh Son")
    # Hải Châu 1PN
    for p in (9, 10, 12):
        add("2026-11-28", p, 1.0, "apartment", "Hai Chau")
    for r in rows:
        r.setdefault("phones", json.dumps([FAKE_PHONES[0]]))
        r.setdefault("has_phone", 1)
        r.setdefault("price_raw", f"{r['price_vnd']} lh {FAKE_PHONES[2]}")
        r.setdefault("street_raw", FAKE_STREET)
        r.setdefault("poster_id", "poster_" + r["post_id"])
        r.setdefault("group_id", "group_9000000001")
        r.setdefault("parsed_at", r["first_seen_date"] + "T12:00:00+07:00")
        r.setdefault("text_hash", hashlib.sha1(r["post_id"].encode()).hexdigest())
    return rows


FLAG_ROW_ON = f"{POST_PREFIX}s0001"
FLAG_ROW_OFF = f"{POST_PREFIX}s0002"


# ------------------------------------------------------------------ stories (bài khách)
def _code(i):
    a = "abcdeghiklmnopqrstuvxy"
    return "K" + a[i // len(a) % len(a)] + a[i % len(a)]


def demand_rows(extra_day_posts=12):
    """(post_id, creation_time, message_text, is_demand, intent, poster_name)."""
    rows = []
    n = [0]

    def add(day, text, hh=10, mm=0, is_demand=1, intent="QUESTION"):
        n[0] += 1
        rows.append(dict(post_id=f"{POST_PREFIX}d{n[0]:04d}", creation_time=ts_vn(day, hh, mm), message_text=text,
                         is_demand=is_demand, intent=intent, poster_name=FAKE_NAMES[n[0] % 2]))

    def st2(i, budget):
        return (f"Bạn {_code(i)} cần thuê căn hộ 2 phòng ngủ ở Sơn Trà, ngân sách {budget} triệu/tháng. "
                f"Liên hệ {FAKE_PHONES[0]}")
    # Sơn Trà 2PN
    for i, b in enumerate((12, 16, 25)):
        add(DATA_DAY, st2(i, b), hh=9 + i)                       # ngày D
    for i, b in enumerate((20, 16, 200)):
        add("2026-11-24", st2(10 + i, b))                         # trong tuần; 200 tr ngoài khoảng
    for i, b in enumerate((12, 25, 16)):
        add("2026-11-02", st2(20 + i, b))
    add("2026-09-01", st2(30, 18), hh=0, mm=30)                   # biên 90 ngày: được tính
    add("2026-08-31", st2(31, 30), hh=23, mm=30)                  # ngoài 90 ngày: loại
    dup = st2(40, 14)
    add("2026-11-18", dup, hh=8)                                  # bản sớm: giữ
    add(DATA_DAY, dup, hh=20)                                     # bản muộn cùng chữ: bỏ
    # nhiều quận
    add("2026-11-26", "Bạn Khc cần thuê căn hộ 2 phòng ngủ ở Hải Châu hoặc Thanh Khê, ngân sách 22 triệu/tháng.")
    # Hải Châu 1PN: tiếng Việt + tiếng Anh
    add("2026-11-25", "Bạn Khf cần thuê căn hộ 1 phòng ngủ ở Hải Châu, ngân sách 9 triệu/tháng.")
    add("2026-11-28", "Hello, I am looking for a 1 bedroom apartment in Hai Chau, budget 10 million VND per month. "
        f"WhatsApp {FAKE_PHONES[1]}")
    # Ngũ Hành Sơn studio
    add("2026-11-27", "Bạn Khe cần thuê studio ở Ngũ Hành Sơn, ngân sách 8 triệu/tháng, cần wifi mạnh và yên tĩnh.")
    add("2026-11-10", "Bạn Khi cần thuê studio ở Ngũ Hành Sơn, ngân sách 7 triệu/tháng.")
    # ở ghép theo đầu người: vào demand_post, không vào ô nào
    add("2026-11-25", "Bạn Khg cần thuê phòng ở ghép tại Sơn Trà, 3 triệu/người.")
    # Liên Chiểu 3PN không ngân sách, ngày D
    for i in range(extra_day_posts):
        add(DATA_DAY, f"Bạn {_code(50 + i)} cần thuê căn hộ 3 phòng ngủ ở Liên Chiểu, dọn vào cuối tháng.", hh=11)
    # bị loại: bài bán (is_demand=1 nhưng không phải tìm thuê), bài cho thuê is_demand=0
    add("2026-11-27", f"Bán gấp căn hộ 2 phòng ngủ Sơn Trà giá 3 tỷ, liên hệ {FAKE_PHONES[0]}")
    add("2026-11-27", f"Cho thuê căn hộ 2PN Sơn Trà giá 15 triệu, liên hệ {FAKE_PHONES[0]}", is_demand=0,
        intent="LISTING")
    return rows


DUP_EARLY_TS = ts_vn("2026-11-18", 8)

EXPECTED = {
    "demand_post_n": 29,
    "supply_offer_n": 20,
    "price_lookup_rows": 36,   # (8 quận + «Tất cả») × 4 loại
    "cells": {
        ("Sơn Trà", "2"): dict(supply_n=7, supply_p25=19.0, supply_median=21.0, supply_p75=23.5,
                               week_supply_n=5, week_supply_median=21.0, week_le={"20": 40.0, "22": 60.0},
                               demand_n=11, demand_budget_n=10, demand_median=16.0,
                               demand_ge={"16": 70.0, "20": 30.0, "22": 20.0, "12": 100.0, "25.5": 0.0},
                               demand_day_n=3, demand_week_n=6),
        ("Tất cả", "2"): dict(supply_n=8, supply_p25=19.5, supply_median=21.5, supply_p75=25.0,
                              week_supply_n=6, week_supply_median=23.0,
                              demand_n=12, demand_budget_n=11, demand_median=16.0, demand_ge={"22": 27.3}),
        ("Ngũ Hành Sơn", "studio"): dict(supply_n=5, supply_p25=7.0, supply_median=8.0, supply_p75=9.0,
                                         week_supply_n=5, week_le={"8": 60.0},
                                         demand_n=2, demand_budget_n=2, demand_median=7.5),
        ("Hải Châu", "1"): dict(supply_n=3, supply_p25=9.5, supply_median=10.0, supply_p75=11.0,
                                week_le={"10": 66.7}, demand_n=2, demand_budget_n=2, demand_median=9.5,
                                demand_ge={"10": 50.0}),
        ("Hải Châu", "2"): dict(demand_n=1, demand_budget_n=1, demand_median=22.0, supply_n=0),
        ("Thanh Khê", "2"): dict(demand_n=1, demand_budget_n=1, demand_median=22.0),
        ("Liên Chiểu", "3+"): dict(demand_n=12, demand_budget_n=0, demand_median=None, demand_day_n=12),
    },
    "week": {  # (week_start, metric, dim) -> value
        (WEEK_START, "supply_n", ""): 17, (PREV_START, "supply_n", ""): 0,
        (WEEK_START, "demand_n", ""): 23, (PREV_START, "demand_n", ""): 1,
        (WEEK_START, "foreign_n", ""): 1,
        (WEEK_START, "apt_median", "2"): 23.0,
    },
}


def _write_db(path, schema, table, rows):
    con = sqlite3.connect(path)
    try:
        con.execute("PRAGMA journal_mode=DELETE")
        con.executescript(schema)
        for r in rows:
            cols = ",".join(r)
            con.execute(f"INSERT INTO {table} ({cols}) VALUES ({','.join('?' * len(r))})", tuple(r.values()))
        con.commit()
    finally:
        con.close()


def write_sweep(path, *, runs_start="2026-08-01 00:00:00", extra_day_posts=12, empty=False):
    _write_db(path, SWEEP_SCHEMA, "stories", [] if empty else demand_rows(extra_day_posts))
    con = sqlite3.connect(path)
    try:
        for i, (st, fin) in enumerate(((runs_start, runs_start), ("2026-11-29 23:50:00", "2026-11-29 23:58:00"))):
            con.execute("INSERT INTO runs (run_id, started_at, finished_at, group_id, verdict) VALUES (?,?,?,?,?)",
                        (f"run{i}", st, fin, "group_9000000001", "ok"))
        con.commit()
    finally:
        con.close()
    return path


def write_supply(path, *, empty=False):
    return _write_db(path, SUPPLY_SCHEMA, "supply_items", [] if empty else supply_rows()) or path


def set_age(path, seconds, now=NOW):
    t = now.timestamp() - seconds
    os.utime(path, (t, t))


def make_snapshots(dirpath, *, sweep=True, supply=True, stamp_sweep=STAMP_SWEEP, stamp_supply=STAMP_SUPPLY,
                   age_seconds=600, runs_start="2026-08-01 00:00:00", extra_day_posts=12, yesterday_decoy=True):
    """Dựng thư mục bản chụp kiểu /root/backup-staging. Trả về dict tên -> đường dẫn.

    yesterday_decoy: thêm cặp bản chụp hôm qua (rỗng) — bộ dựng phải bỏ qua vì tem không phải hôm nay.
    """
    os.makedirs(dirpath, exist_ok=True)
    out = {}
    if sweep:
        p = os.path.join(dirpath, f"sweep-{stamp_sweep}.db")
        write_sweep(p, runs_start=runs_start, extra_day_posts=extra_day_posts)
        set_age(p, age_seconds)
        out["sweep"] = p
    if supply:
        p = os.path.join(dirpath, f"supply-{stamp_supply}.db")
        write_supply(p)
        set_age(p, age_seconds)
        out["supply"] = p
    if yesterday_decoy:
        for kind, fn in (("sweep", write_sweep), ("supply", write_supply)):
            p = os.path.join(dirpath, f"{kind}-{STAMP_YESTERDAY}.db")
            fn(p, empty=True)
            set_age(p, 86400)
            out[kind + "_yesterday"] = p
    # tệp khác của Radar trong cùng thư mục: bộ dựng không được đụng
    p = os.path.join(dirpath, f"analysis-{stamp_sweep}.db")
    sqlite3.connect(p).close()
    set_age(p, age_seconds)
    out["other"] = p
    return out


def file_state(path):
    st = os.stat(path)
    with open(path, "rb") as f:
        h = hashlib.sha256(f.read()).hexdigest()
    return (st.st_size, st.st_mtime_ns, h)
