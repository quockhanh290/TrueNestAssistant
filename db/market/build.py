"""Dựng market.db từ hai bản chụp Radar bất biến của đêm gần nhất."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import shutil
import sqlite3
import statistics
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from . import insights, reader

VN = timezone(timedelta(hours=7))
DIST_VI = {
    "Son Tra": "Sơn Trà", "Ngu Hanh Son": "Ngũ Hành Sơn", "Hai Chau": "Hải Châu",
    "Thanh Khe": "Thanh Khê", "Cam Le": "Cẩm Lệ", "Lien Chieu": "Liên Chiểu",
    "Hoa Vang": "Hoà Vang", "Hoi An": "Hội An",
}
DISTRICTS = tuple(DIST_VI.values())
BEDS = ("studio", "1", "2", "3+")
LEVELS = tuple(x / 2 for x in range(6, 81))
EDGES = tuple(6 + 2 * i for i in range(18))
APT_TYPES = {"apartment", "condo", "studio"}

SCHEMA = """
CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE supply_offer (k TEXT PRIMARY KEY, day TEXT NOT NULL, district TEXT, bed TEXT, ptype TEXT, price_m REAL,
  has_term INT, has_avail INT, pets_ok INT, has_includes INT, has_wifi INT, has_ac INT, has_kitchen INT);
CREATE INDEX supply_offer_day ON supply_offer(day);
CREATE TABLE demand_post (k TEXT PRIMARY KEY, ts INTEGER NOT NULL, day TEXT NOT NULL, source TEXT NOT NULL,
  bed TEXT, budget_m REAL, districts TEXT NOT NULL, topics TEXT NOT NULL, is_vi INT NOT NULL);
CREATE INDEX demand_post_day ON demand_post(day);
CREATE TABLE price_lookup (district TEXT NOT NULL, bed TEXT NOT NULL,
  supply_n INT, supply_p25 REAL, supply_median REAL, supply_p75 REAL, supply_hist TEXT,
  demand_n INT, demand_budget_n INT, demand_median REAL, demand_ge TEXT,
  week_supply_n INT, week_supply_median REAL, week_supply_le TEXT,
  demand_day_n INT, demand_week_n INT, PRIMARY KEY (district, bed));
CREATE TABLE market_week (week_start TEXT NOT NULL, metric TEXT NOT NULL, dim TEXT NOT NULL DEFAULT '',
  value REAL, n INT, PRIMARY KEY (week_start, metric, dim));
CREATE TABLE topic_trend (week_start TEXT NOT NULL, topic TEXT NOT NULL,
  pct REAL, prev_pct REAL, z REAL, n INT, prev_n INT, PRIMARY KEY (week_start, topic));
CREATE TABLE insight_week (week_start TEXT NOT NULL, rank INT NOT NULL, kind TEXT NOT NULL, params TEXT NOT NULL,
  PRIMARY KEY (week_start, rank));
"""


def _now_vn(now):
    if now is None:
        return datetime.now(VN)
    if isinstance(now, str):
        now = datetime.fromisoformat(now)
    if now.tzinfo is None:
        now = now.astimezone()
    return now.astimezone(VN)


def _ro(path):
    con = sqlite3.connect(Path(path).resolve().as_uri() + "?mode=ro&immutable=1", uri=True)
    con.execute("PRAGMA query_only=1")
    con.row_factory = sqlite3.Row
    return con


def _snapshot(directory, kind, today, cutoff):
    prefix = f"{kind}-{today:%Y%m%d}-"
    found = []
    try:
        entries = os.scandir(directory)
    except OSError:
        return None
    with entries:
        for entry in entries:
            name = entry.name
            if not entry.is_file() or not name.startswith(prefix) or not name.endswith(".db"):
                continue
            stamp = name[len(kind) + 1:-3]
            try:
                datetime.strptime(stamp, "%Y%m%d-%H%M%S")
                if entry.stat().st_mtime <= cutoff.timestamp():
                    found.append((stamp, entry.path))
            except (OSError, ValueError):
                continue
    return max(found)[1] if found else None


def _stamp(path, kind):
    return Path(path).name[len(kind) + 1:-3]


def _bed(ptype, bedrooms):
    if ptype == "studio":
        return "studio"
    if bedrooms is None:
        return None
    try:
        n = float(bedrooms)
    except (TypeError, ValueError):
        return None
    return "studio" if n == 0 else "1" if n == 1 else "2" if n == 2 else "3+"


def _price(value):
    try:
        value = float(value) / 1_000_000
    except (TypeError, ValueError):
        return None
    return value if 1 <= value <= 100 else None


def _json_list(value):
    try:
        parsed = json.loads(value or "[]")
        return parsed if isinstance(parsed, list) else []
    except (TypeError, ValueError, json.JSONDecodeError):
        return []


def _parse_run(value):
    if not value:
        return None
    dt = datetime.fromisoformat(str(value))
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=VN)
    return dt.astimezone(VN)


def _full_week(data_day):
    end = data_day - timedelta(days=(data_day.weekday() + 1) % 7)
    start = end - timedelta(days=6)
    return start, end, start - timedelta(days=7)


def _pct(n, total):
    return round(100.0 * n / total, 1) if total else None


def _median(values):
    return round(float(statistics.median(values)), 1) if values else None


def _hist(values):
    counts = [0] * 19
    for value in values:
        counts[sum(1 for edge in EDGES if value >= edge)] += 1
    return [round(100.0 * n / len(values), 1) for n in counts] if values else []


def _map(values, predicate):
    if not values:
        return {}
    return {"%g" % level: _pct(sum(1 for value in values if predicate(value, level)), len(values))
            for level in LEVELS}


def _districts(parsed):
    values = set()
    for area in parsed.get("areas") or []:
        if isinstance(area, dict) and area.get("district"):
            values.add(area["district"])
    if parsed.get("district"):
        values.add(parsed["district"])
    return sorted(values)


def _load_supply(path, start_day, data_day, ai_path=None, ai_stats=None):
    ai_fields = {}
    if ai_path:
        ai_con = _ro(ai_path)
        try:
            ai_fields = {
                row[0]: row[1:]
                for row in ai_con.execute(
                    "SELECT p.post_hash, f.has_term, f.wifi, f.kitchen, f.ac, f.pets "
                    "FROM ai_posts p JOIN ai_fields f ON f.text_hash=p.text_hash"
                )
            }
        finally:
            ai_con.close()
    if ai_stats is not None:
        ai_stats["n"] = 0
    con = _ro(path)
    try:
        rows = con.execute(
            "SELECT post_id, first_seen_date, kind, price_vnd, bedrooms, property_type, district, "
            "contract_term, availability, pets, amenities, price_includes, dup_of FROM supply_items "
            "WHERE first_seen_date BETWEEN ? AND ?", (start_day.isoformat(), data_day.isoformat())).fetchall()
    finally:
        con.close()
    out = []
    for r in rows:
        if r["kind"] != "rent" or r["dup_of"] is not None:
            continue
        post_hash = hashlib.sha256(str(r["post_id"]).encode()).hexdigest()[:16]
        amenities = set(_json_list(r["amenities"]))
        includes = r["price_includes"] not in (None, "", "[]")
        flags = (
            int(r["contract_term"] not in (None, "")),
            int(r["pets"] == "allowed"),
            int("wifi" in amenities), int("ac" in amenities), int("kitchen" in amenities),
        )
        if post_hash in ai_fields:
            has_term, wifi, kitchen, ac, pets = ai_fields[post_hash]
            flags = (int(bool(has_term)), int(pets == "allowed"), int(bool(wifi)), int(bool(ac)), int(bool(kitchen)))
            if ai_stats is not None:
                ai_stats["n"] += 1
        out.append((
            post_hash, r["first_seen_date"],
            DIST_VI.get(r["district"], r["district"]), _bed(r["property_type"], r["bedrooms"]),
            r["property_type"], _price(r["price_vnd"]), flags[0],
            int(r["availability"] not in (None, "")), flags[1], int(includes),
            flags[2], flags[3], flags[4],
        ))
    return out


def _load_demand(path, data_day, window_start):
    from broker_clients import client_request as client_reader

    con = _ro(path)
    try:
        run = con.execute("SELECT min(started_at), max(finished_at) FROM runs").fetchone()
        radar_start = _parse_run(run[0])
        radar_last = run[1] or ""
        since = max(window_start, radar_start.date() if radar_start else window_start)
        since_ts = int(datetime.combine(since, datetime.min.time(), tzinfo=VN).timestamp())
        until_ts = int(datetime.combine(data_day + timedelta(days=1), datetime.min.time(), tzinfo=VN).timestamp())
        rows = con.execute(
            "SELECT creation_time, message_text FROM stories WHERE is_demand=1 AND creation_time>=? AND creation_time<?",
            (since_ts, until_ts)).fetchall()
    finally:
        con.close()
    seen = {}
    for row in sorted(rows, key=lambda x: x["creation_time"] or 0):
        text = row["message_text"] or ""
        if not client_reader.is_renter_request(text):
            continue
        key = reader.text_key(text)
        if key in seen:
            continue
        parsed = client_reader.parse_client_request(text) or {}
        ts = int(row["creation_time"])
        day = datetime.fromtimestamp(ts, VN).date().isoformat()
        bed = _bed(parsed.get("property_type"), parsed.get("bedrooms"))
        budget = reader.budget_vnd(parsed)
        budget_m = _price(budget)
        districts = _districts(parsed)
        topics = sorted(reader.topics_in(text, "demand"))
        seen[key] = (hashlib.sha1(key.encode()).hexdigest(), ts, day, "sweep", bed, budget_m,
                     json.dumps(districts, ensure_ascii=False, separators=(",", ":")),
                     json.dumps(topics, ensure_ascii=False, separators=(",", ":")),
                     int(reader.is_vietnamese(text)))
    return list(seen.values()), since, radar_last


def _cell_values(supply, demand, district, bed, supply_start, week_start, week_end):
    def supply_match(r, start):
        return (r[1] >= start and r[1] <= week_end and r[3] == bed and r[4] in APT_TYPES and r[5] is not None and
                (district == "Tất cả" or r[2] == district))
    prices = [r[5] for r in supply if supply_match(r, supply_start)]
    week_prices = [r[5] for r in supply if supply_match(r, week_start)]
    posts = [r for r in demand if r[4] == bed and (district == "Tất cả" or district in json.loads(r[6]))]
    budgets = [r[5] for r in posts if r[5] is not None]
    return prices, week_prices, posts, budgets


def _insert_lookups(con, supply, demand, data_day, week_start, week_end):
    supply_start = (data_day - timedelta(days=29)).isoformat()
    ws, we = week_start.isoformat(), week_end.isoformat()
    for district in DISTRICTS + ("Tất cả",):
        for bed in BEDS:
            prices, week_prices, posts, budgets = _cell_values(
                supply, demand, district, bed, supply_start, ws, we)
            row = (
                district, bed, len(prices),
                round(reader.quant(prices, .25), 1) if prices else None, _median(prices),
                round(reader.quant(prices, .75), 1) if prices else None,
                json.dumps(_hist(prices), separators=(",", ":")), len(posts), len(budgets), _median(budgets),
                json.dumps(_map(budgets, lambda value, level: value >= level), separators=(",", ":")),
                len(week_prices), _median(week_prices),
                json.dumps(_map(week_prices, lambda value, level: value <= level), separators=(",", ":")),
                sum(1 for r in posts if r[2] == data_day.isoformat()),
                sum(1 for r in posts if ws <= r[2] <= we),
            )
            con.execute("INSERT INTO price_lookup VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", row)


Z_MIN = 2.0
FIELD_COLS = (("contract_term", 6), ("availability", 7), ("pets_allowed", 8), ("price_includes", 9),
              ("wifi", 10), ("ac", 11), ("kitchen", 12))


def _z2(k1, n1, k2, n2):
    p = (k1 + k2) / (n1 + n2)
    se = math.sqrt(p * (1 - p) * (1 / n1 + 1 / n2))
    return 0.0 if se == 0 else (k1 / n1 - k2 / n2) / se


def _week_rows(supply, demand, start):
    """Các dòng market_week của một tuần + số đếm thô chủ đề (cho topic_trend)."""
    a, b = start.isoformat(), (start + timedelta(days=6)).isoformat()
    supplies = [r for r in supply if a <= r[1] <= b]
    posts = [r for r in demand if a <= r[2] <= b]
    foreign_posts = [r for r in posts if r[8] == 0]
    rows = [("supply_n", "", len(supplies), len(supplies)),
            ("demand_n", "", len(posts), len(posts)),
            ("foreign_n", "", len(foreign_posts), len(foreign_posts))]
    apt = {}
    for bed in BEDS:
        prices = [r[5] for r in supplies if r[3] == bed and r[4] in APT_TYPES and r[5] is not None]
        if prices:
            apt[bed] = _median(prices)
            rows.append(("apt_median", bed, apt[bed], len(prices)))
    counts = {t: 0 for t in reader.TOPIC_IDS}
    for r in posts:
        for t in set(json.loads(r[7])):
            if t in counts:
                counts[t] += 1
    if posts:
        rows += [("topic_pct", t, _pct(c, len(posts)), len(posts)) for t, c in counts.items()]
        rows.append(("area_pct", "", _pct(sum(1 for r in posts if json.loads(r[6])), len(posts)), len(posts)))
    if foreign_posts:
        for t in reader.TOPIC_IDS:
            c = sum(1 for r in foreign_posts if t in json.loads(r[7]))
            rows.append(("foreign_topic_pct", t, _pct(c, len(foreign_posts)), len(foreign_posts)))
    if supplies:
        for name, idx in FIELD_COLS:
            rows.append(("field_pct", name, _pct(sum(1 for r in supplies if r[idx]), len(supplies)), len(supplies)))
        for d in DISTRICTS:
            rows.append(("district_supply_pct", d, _pct(sum(1 for r in supplies if r[2] == d), len(supplies)),
                         len(supplies)))
    with_area = [r for r in posts if json.loads(r[6])]
    if with_area:
        for d in DISTRICTS:
            c = sum(1 for r in with_area if d in json.loads(r[6]))
            rows.append(("district_demand_pct", d, _pct(c, len(with_area)), len(with_area)))
    for bed in BEDS:
        budgets = [r[5] for r in posts if r[4] == bed and r[5] is not None]
        if not budgets:
            continue
        rows.append(("budget_median", bed, _median(budgets), len(budgets)))
        if bed in apt:
            rows.append(("budget_ge_apt", bed, _pct(sum(1 for v in budgets if v >= apt[bed]), len(budgets)),
                         len(budgets)))
    return rows, counts, len(posts)


def _insert_week(con, supply, demand, week_start, week_end, prev_start):
    dumped = {}
    for start in (week_start, prev_start):
        rows, counts, total = _week_rows(supply, demand, start)
        dumped[start] = (rows, counts, total)
        con.executemany("INSERT INTO market_week VALUES (?,?,?,?,?)",
                        [(start.isoformat(), metric, dim, value, n) for metric, dim, value, n in rows])
    rows_w, counts_w, n_w = dumped[week_start]
    _, counts_p, n_p = dumped[prev_start]
    ws = week_start.isoformat()
    trends = {}
    if n_w and n_p:
        for t in reader.TOPIC_IDS:
            row = (_pct(counts_w[t], n_w), _pct(counts_p[t], n_p), round(_z2(counts_w[t], n_w, counts_p[t], n_p), 2),
                   n_w, n_p)
            trends[t] = {"pct": row[0], "prev_pct": row[1], "z": row[2], "n": n_w, "prev_n": n_p}
            con.execute("INSERT INTO topic_trend VALUES (?,?,?,?,?,?,?)", (ws, t) + row)
    week = {(m, d): {"value": v, "n": n} for m, d, v, n in rows_w}
    prev = {(m, d): {"value": v, "n": n} for m, d, v, n in dumped[prev_start][0]}
    for item in insights.select_insights(week, prev, trends):
        con.execute("INSERT INTO insight_week VALUES (?,?,?,?)",
                    (ws, item["rank"], item["kind"],
                     json.dumps(item["params"], sort_keys=True, ensure_ascii=False)))


def _old_meta(path):
    if not os.path.isfile(path):
        return {}
    try:
        con = _ro(path)
        try:
            return dict(con.execute("SELECT key, value FROM meta"))
        finally:
            con.close()
    except sqlite3.Error:
        return {}


def _place(new_path, out_path, old):
    out_dir = os.path.dirname(out_path)
    if os.path.isfile(out_path):
        old_day = old.get("data_day", "").replace("-", "")
        if len(old_day) == 8 and old_day.isdigit():
            shutil.copy2(out_path, os.path.join(out_dir, f"market.{old_day}.db"))
    backups = sorted(Path(out_dir).glob("market.[0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9].db"))
    for stale in backups[:-3]:
        stale.unlink()
    os.replace(new_path, out_path)


def build(snapshot_dir, out, now=None, force=False):
    now = _now_vn(now)
    today, data_day = now.date(), now.date() - timedelta(days=1)
    out = os.path.abspath(out)
    old = _old_meta(out)
    if not force and old.get("data_day") == data_day.isoformat() and old.get("status") == "ok":
        return 0
    cutoff = now - timedelta(seconds=300)
    sweep = _snapshot(snapshot_dir, "sweep", today, cutoff)
    supply_path = _snapshot(snapshot_dir, "supply", today, cutoff)
    if not sweep or not supply_path:
        return 3

    week_start, week_end, prev_start = _full_week(data_day)
    supply_from = data_day - timedelta(days=34)
    window_start = data_day - timedelta(days=89)
    try:
        ai_requested = os.environ.get("MARKET_AI_FIELDS", "").strip().lower() in {"1", "true", "yes", "on"}
        ai_path = os.path.join(os.path.dirname(out), "market_ai.db")
        ai_on = ai_requested and os.path.isfile(ai_path)
        ai_stats = {}
        supply = _load_supply(supply_path, supply_from, data_day,
                              ai_path=ai_path if ai_on else None, ai_stats=ai_stats if ai_on else None)
        demand, demand_since, radar_last = _load_demand(sweep, data_day, window_start)
    except (OSError, sqlite3.Error, ValueError):
        return 4

    out_dir = os.path.dirname(out)
    os.makedirs(out_dir, exist_ok=True)
    new_path = os.path.join(out_dir, "market.new.db")
    if os.path.exists(new_path):
        os.unlink(new_path)
    try:
        con = sqlite3.connect(new_path)
        try:
            con.execute("PRAGMA journal_mode=DELETE")
            con.executescript(SCHEMA)
            con.executemany("INSERT INTO supply_offer VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)", supply)
            con.executemany("INSERT INTO demand_post VALUES (?,?,?,?,?,?,?,?,?)", demand)
            _insert_lookups(con, supply, demand, data_day, week_start, week_end)
            _insert_week(con, supply, demand, week_start, week_end, prev_start)
            day_n = sum(1 for r in demand if r[2] == data_day.isoformat())
            meta = {
                "schema_version": "1", "data_day": data_day.isoformat(),
                "week_start": week_start.isoformat(), "week_end": week_end.isoformat(),
                "prev_week_start": prev_start.isoformat(), "built_at": now.isoformat(timespec="seconds"),
                "snapshot_stamp": _stamp(sweep, "sweep"),
                "snapshot_stamp_supply": _stamp(supply_path, "supply"), "budget_window_days": "90",
                "demand_since": demand_since.isoformat(), "supply_from": supply_from.isoformat(),
                "supply_to": data_day.isoformat(), "radar_last_run_at": str(radar_last),
                "status": "ok" if day_n >= 15 else "thieu_cau",
                "code_release": os.environ.get("CODE_RELEASE", ""),
            }
            if ai_requested:
                meta.update({"ai_fields_on": "1" if ai_on else "0",
                             "ai_fields_n": str(ai_stats.get("n", 0))})
            con.executemany("INSERT INTO meta VALUES (?,?)", sorted(meta.items()))
            con.commit()
            if con.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise sqlite3.DatabaseError("integrity_check")
            if con.execute("SELECT count(*) FROM price_lookup").fetchone()[0] == 0:
                raise sqlite3.DatabaseError("empty")
        finally:
            con.close()
        _place(new_path, out, old)
        return 0
    except (OSError, sqlite3.Error):
        if os.path.exists(new_path):
            os.unlink(new_path)
        return 5


def _main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--snapshot-dir", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--now")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    return build(args.snapshot_dir, args.out, now=args.now, force=args.force)


if __name__ == "__main__":
    raise SystemExit(_main())
