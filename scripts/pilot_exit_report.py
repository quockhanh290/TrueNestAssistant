#!/usr/bin/env python3
"""Báo cáo chỉ-đọc các tiêu chí thoát pilot của TrueNest.

Không import mã ứng dụng: một số module ứng dụng tự migrate DB khi import. Kết nối
SQLite duy nhất của script dùng URI ``mode=ro``.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sqlite3
import sys
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo


VN = ZoneInfo("Asia/Ho_Chi_Minh")
STATUSES = {"DAT", "TRUOT", "CHUA DO"}
TEST_NAME = re.compile(r"test|demo|kevin", re.IGNORECASE)


class MissingSchema(RuntimeError):
    pass


def _read_only_connection(path: str) -> sqlite3.Connection:
    uri = Path(path).expanduser().resolve().as_uri() + "?mode=ro"
    conn = sqlite3.connect(uri, uri=True)
    conn.row_factory = sqlite3.Row
    # Defence in depth. mode=ro above is the actual no-write guarantee.
    conn.execute("PRAGMA query_only=ON")
    conn.execute("SELECT 1").fetchone()
    return conn


class Report:
    def __init__(self, conn: sqlite3.Connection, days: int, var_dir: Path):
        self.conn = conn
        self.days = days
        self.var_dir = var_dir
        self.now = dt.datetime.now(VN)
        self.today = self.now.date()
        self.start_day = self.today - dt.timedelta(days=days - 1)
        self.start_ts = dt.datetime.combine(self.start_day, dt.time.min, VN).timestamp()
        self.end_ts = dt.datetime.combine(self.today + dt.timedelta(days=1), dt.time.min, VN).timestamp()
        self._schema = {
            r["name"]: {c["name"] for c in conn.execute(f'PRAGMA table_info("{r["name"]}")')}
            for r in conn.execute("SELECT name FROM sqlite_schema WHERE type='table'")
        }
        self.excluded = 0
        self._active_cache: tuple[set[int], str | None] | None = None

    def need(self, table: str, *columns: str) -> None:
        if table not in self._schema:
            raise MissingSchema(f"thiếu bảng {table}")
        missing = [c for c in columns if c not in self._schema[table]]
        if missing:
            raise MissingSchema(f"bảng {table} thiếu cột {', '.join(missing)}")

    @staticmethod
    def row(criterion: str, threshold: str, measured: Any, status: str) -> dict[str, Any]:
        assert status in STATUSES
        return {"criterion": criterion, "threshold": threshold, "measured": measured, "status": status}

    def safe(self, criterion: str, threshold: str, fn) -> dict[str, Any]:
        try:
            return fn()
        except MissingSchema as exc:
            return self.row(criterion, threshold, f"CHUA DO: {exc}", "CHUA DO")
        except (sqlite3.Error, ValueError, TypeError, OSError) as exc:
            return self.row(criterion, threshold, f"CHUA DO: {type(exc).__name__}: {exc}", "CHUA DO")

    def active_brokers(self) -> tuple[set[int], str | None]:
        if self._active_cache is not None:
            return self._active_cache
        self.need("intake_events", "broker_id", "received_at")
        self.need("tg_listings", "broker_id", "created_at")
        self.need("brokers", "user_id")
        name_cols = [c for c in ("name", "display_name", "username") if c in self._schema["brokers"]]
        if not name_cols:
            raise MissingSchema("bảng brokers thiếu cột tên (name/display_name/username)")

        counts: dict[int, list[int]] = {}
        for r in self.conn.execute(
            "SELECT broker_id, COUNT(*) n FROM intake_events "
            "WHERE received_at>=? AND received_at<? AND broker_id IS NOT NULL GROUP BY broker_id",
            (self.start_ts, self.end_ts),
        ):
            counts[int(r["broker_id"])] = [int(r["n"]), 0]
        for r in self.conn.execute(
            "SELECT broker_id, COUNT(*) n FROM tg_listings "
            "WHERE created_at>=? AND created_at<? AND broker_id IS NOT NULL GROUP BY broker_id",
            (self.start_ts, self.end_ts),
        ):
            counts.setdefault(int(r["broker_id"]), [0, 0])[1] = int(r["n"])
        candidates = {bid for bid, (messages, listings) in counts.items() if messages >= 3 or listings >= 1}
        names: dict[int, str] = {}
        if candidates:
            marks = ",".join("?" for _ in candidates)
            selected = ", ".join(["user_id"] + name_cols)
            for r in self.conn.execute(f"SELECT {selected} FROM brokers WHERE user_id IN ({marks})", tuple(candidates)):
                names[int(r["user_id"])] = " ".join(str(r[c] or "") for c in name_cols)
        excluded = {bid for bid in candidates if bid < 0 or TEST_NAME.search(names.get(bid, ""))}
        self.excluded = len(excluded)
        self._active_cache = (candidates - excluded, None)
        return self._active_cache

    def brokers(self) -> dict[str, Any]:
        threshold = f">= 10 MG hoạt động ({self.days} ngày)"
        def calc():
            active, _ = self.active_brokers()
            value = f"{len(active)} MG; loại {self.excluded} tài khoản test/demo/Kevin hoặc id âm"
            return self.row("Số MG", threshold, value, "DAT" if len(active) >= 10 else "TRUOT")
        return self.safe("Số MG", threshold, calc)

    def pilot_days(self) -> dict[str, Any]:
        threshold = "Đợt 2 chạy >= 7 ngày; 3 ngày cuối không deploy sửa lỗi CHẶN"
        def calc():
            self.need("pilot_mode", "enabled", "changed_at", "round_no")
            r = self.conn.execute(
                "SELECT enabled, changed_at, round_no FROM pilot_mode WHERE id=1"
            ).fetchone()
            if not r or r["changed_at"] is None:
                return self.row("Số ngày", threshold, "CHUA DO: chưa có mốc bắt đầu đợt pilot", "CHUA DO")
            started = dt.datetime.fromtimestamp(float(r["changed_at"]), VN)
            elapsed = max(0, (self.today - started.date()).days)
            value = (f"đợt {int(r['round_no'] or 0)}, bắt đầu {started.isoformat(timespec='seconds')}, "
                     f"đã qua {elapsed} ngày; CHUA DO lịch sử deploy 3 ngày cuối")
            # The deploy condition is mandatory and has no source in this DB.
            return self.row("Số ngày", threshold, value, "CHUA DO")
        return self.safe("Số ngày", threshold, calc)

    def _names(self, ids) -> dict[int, str]:
        ids = set(ids)
        names: dict[int, str] = {}
        if not ids:
            return names
        name_cols = [c for c in ("name", "display_name", "username") if c in self._schema.get("brokers", ())]
        if not name_cols:
            return names
        marks = ",".join("?" for _ in ids)
        cols = ", ".join(["user_id"] + name_cols)
        for r in self.conn.execute(f"SELECT {cols} FROM brokers WHERE user_id IN ({marks})", tuple(ids)):
            names[int(r["user_id"])] = " ".join(str(r[c] or "") for c in name_cols)
        return names

    def system_errors(self) -> dict[str, Any]:
        threshold = "<= 1 lỗi/MG hoạt động/ngày; không kind nào ở >= 3 MG"
        def calc():
            active, _ = self.active_brokers()
            self.need("pilot_errors", "at", "broker_id", "source", "kind")
            if not active:
                return self.row("Lỗi hệ thống", threshold, "CHUA DO: không có MG hoạt động làm mẫu số", "CHUA DO")
            rows = list(self.conn.execute(
                "SELECT broker_id, kind FROM pilot_errors WHERE at>=? AND at<? "
                "AND source IN ('bot','webapp','outbox')",
                (self.start_ts, self.end_ts),
            ))
            # Every non-test broker counts, active or not: a broker who hit errors and
            # then left is exactly the signal this criterion must not drop.
            names = self._names({int(r["broker_id"]) for r in rows if r["broker_id"] is not None})
            kinds: dict[str, set[int]] = {}
            count = inactive = unattributed = 0
            for r in rows:
                kind = str(r["kind"] or "")
                if kind.casefold() in {"networkerror", "timedout"}:
                    continue
                if r["broker_id"] is None:
                    unattributed += 1
                    continue
                bid = int(r["broker_id"])
                if bid < 0 or TEST_NAME.search(names.get(bid, "")):
                    continue
                count += 1
                if bid not in active:
                    inactive += 1
                kinds.setdefault(kind or "(trống)", set()).add(bid)
            repeated = sorted(k for k, ids in kinds.items() if len(ids) >= 3)
            rate = count / (len(active) * self.days)
            value = (f"{count} lỗi / {len(active)} MG / {self.days} ngày = {rate:.3f} "
                     f"(trong đó {inactive} lỗi từ MG không còn hoạt động); "
                     f"{unattributed} lỗi không có broker_id (không tính vào tỉ lệ); "
                     f"kind >=3 MG: {repeated or 'không'}")
            return self.row("Lỗi hệ thống", threshold, value, "DAT" if rate <= 1 and not repeated else "TRUOT")
        return self.safe("Lỗi hệ thống", threshold, calc)

    def ai_errors(self) -> dict[str, Any]:
        threshold = "Lỗi AI <= 2% số lời gọi AI"
        def calc():
            self.need("pilot_errors", "at", "source")
            self.need("ai_calls", "called_at")
            errors = self.conn.execute(
                "SELECT COUNT(*) FROM pilot_errors WHERE source='ai' AND at>=? AND at<?",
                (self.start_ts, self.end_ts),
            ).fetchone()[0]
            calls = self.conn.execute(
                "SELECT COUNT(*) FROM ai_calls WHERE called_at>=? AND called_at<?",
                (self.start_ts, self.end_ts),
            ).fetchone()[0]
            if not calls:
                return self.row("Lỗi AI", threshold, f"CHUA DO: {errors} lỗi / 0 lời gọi", "CHUA DO")
            rate = errors / calls
            return self.row("Lỗi AI", threshold, f"{errors}/{calls} = {rate:.2%}", "DAT" if rate <= .02 else "TRUOT")
        return self.safe("Lỗi AI", threshold, calc)

    def silence(self) -> dict[str, Any]:
        threshold = "100% tin MG có reply cùng MG trong 30 giây"
        def calc():
            self.need("intake_events", "broker_id", "received_at")
            self.need("bot_reply_log", "broker_id", "at")
            # Reuse the exclusion rule, but include every message of every real broker,
            # not just messages belonging to brokers who qualify as active.
            self.active_brokers()
            name_cols = [c for c in ("name", "display_name", "username") if c in self._schema["brokers"]]
            events = list(self.conn.execute(
                "SELECT broker_id, received_at FROM intake_events WHERE received_at>=? AND received_at<? "
                "AND broker_id IS NOT NULL",
                (self.start_ts, self.end_ts),
            ))
            ids = {int(r["broker_id"]) for r in events}
            names: dict[int, str] = {}
            if ids:
                marks = ",".join("?" for _ in ids)
                cols = ", ".join(["user_id"] + name_cols)
                for r in self.conn.execute(f"SELECT {cols} FROM brokers WHERE user_id IN ({marks})", tuple(ids)):
                    names[int(r["user_id"])] = " ".join(str(r[c] or "") for c in name_cols)
            real = [r for r in events if int(r["broker_id"]) >= 0 and not TEST_NAME.search(names.get(int(r["broker_id"]), ""))]
            if not real:
                return self.row("Không im lặng", threshold, "CHUA DO: không có tin MG trong cửa sổ", "CHUA DO")
            matched = 0
            for r in real:
                if self.conn.execute(
                    "SELECT 1 FROM bot_reply_log WHERE broker_id=? AND at>=? AND at<=? LIMIT 1",
                    (r["broker_id"], r["received_at"], float(r["received_at"]) + 30),
                ).fetchone():
                    matched += 1
            share = matched / len(real)
            value = (f"{matched}/{len(real)} = {share:.2%}; ghép XẤP XỈ theo broker_id + thời điểm "
                     "(không có khóa message chung)")
            return self.row("Không im lặng", threshold, value, "DAT" if matched == len(real) else "TRUOT")
        return self.safe("Không im lặng", threshold, calc)

    def ai_cost(self) -> dict[str, Any]:
        threshold = "TB 3 ngày <= 50% ngân sách; không ngày nào chạm trần"
        def calc():
            self.need("ai_calls", "vn_day", "cost_usd")
            self.need("settings", "key", "value")
            budget = 10.0
            r = self.conn.execute("SELECT value FROM settings WHERE key='AI_DAILY_BUDGET_USD'").fetchone()
            if r:
                try:
                    budget = float(json.loads(r["value"]))
                except (ValueError, TypeError):
                    budget = float(r["value"])
            sums = {r["vn_day"]: float(r["total"] or 0) for r in self.conn.execute(
                "SELECT vn_day, SUM(cost_usd) total FROM ai_calls WHERE vn_day>=? AND vn_day<=? GROUP BY vn_day",
                (min(self.start_day, self.today - dt.timedelta(days=2)).isoformat(), self.today.isoformat()),
            )}
            days = [self.start_day + dt.timedelta(days=i) for i in range(self.days)]
            daily = {d.isoformat(): sums.get(d.isoformat(), 0.0) for d in days}
            last3 = [self.today - dt.timedelta(days=i) for i in range(2, -1, -1)]
            avg3 = sum(sums.get(d.isoformat(), 0.0) for d in last3) / 3
            touched = [d for d, cost in daily.items() if cost >= budget]
            value = {"daily_usd": daily, "average_3d_usd": round(avg3, 6), "budget_usd": budget,
                     "days_at_or_over_budget": touched}
            ok = avg3 <= budget * .5 and not touched
            if budget <= 0:
                return self.row("Chi phí AI", threshold, "CHUA DO: ngân sách <= 0", "CHUA DO")
            return self.row("Chi phí AI", threshold, value, "DAT" if ok else "TRUOT")
        return self.safe("Chi phí AI", threshold, calc)

    @staticmethod
    def _marker(path: Path) -> str | None:
        if not path.is_file():
            return None
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        return lines[0].strip() if lines else ""

    def backups(self) -> dict[str, Any]:
        threshold = ">= 7 bản R2 liên tiếp + 1 lần khôi phục thử đạt"
        def calc():
            logs = self.var_dir / "logs"
            backup = self._marker(logs / "backup_r2.last_ok")
            restore = self._marker(logs / "restore_r2.last_ok")
            if backup is None or restore is None:
                value = f"backup={backup or 'không rõ'}; restore={restore or 'không rõ'}"
            else:
                value = (f"backup cuối={backup}; restore cuối={restore}; CHUA DO 7 bản liên tiếp "
                         "vì last_ok chỉ chứa lần cuối")
            return self.row("Sao lưu", threshold, value, "CHUA DO")
        return self.safe("Sao lưu", threshold, calc)

    def build(self) -> dict[str, Any]:
        criteria = [self.brokers(), self.pilot_days(), self.system_errors(), self.ai_errors(),
                    self.silence(), self.ai_cost(), self.backups()]
        return {
            "generated_at_vn": self.now.isoformat(timespec="seconds"),
            "window_vn": {"from": self.start_day.isoformat(), "through": self.today.isoformat(), "days": self.days},
            "excluded_test_accounts": self.excluded,
            "criteria": criteria,
        }


def _plain(data: dict[str, Any]) -> str:
    headers = ("Tiêu chí", "Ngưỡng", "Giá trị đo", "Trạng thái")
    rows = []
    for item in data["criteria"]:
        measured = item["measured"]
        if isinstance(measured, (dict, list)):
            measured = json.dumps(measured, ensure_ascii=False, sort_keys=True)
        rows.append((item["criterion"], item["threshold"], str(measured), item["status"]))
    widths = [len(headers[i]) for i in range(4)]
    for row in rows:
        for i, value in enumerate(row):
            widths[i] = max(widths[i], len(value))
    line = " | ".join(headers[i].ljust(widths[i]) for i in range(4))
    sep = "-+-".join("-" * w for w in widths)
    body = [" | ".join(row[i].ljust(widths[i]) for i in range(4)) for row in rows]
    intro = (f"BÁO CÁO THOÁT PILOT — {data['generated_at_vn']}\n"
             f"Cửa sổ VN: {data['window_vn']['from']}..{data['window_vn']['through']} "
             f"({data['window_vn']['days']} ngày); loại {data['excluded_test_accounts']} tài khoản thử")
    return "\n".join([intro, line, sep] + body)


def main(argv: list[str] | None = None) -> int:
    # Cron captures bytes and Windows otherwise commonly defaults to cp1252,
    # which cannot represent the Vietnamese report.
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Báo cáo chỉ-đọc tiêu chí thoát pilot")
    parser.add_argument("--db", required=True, help="đường dẫn SQLite DB")
    parser.add_argument("--days", type=int, default=7)
    parser.add_argument("--var-dir", default="/var/lib/truenest/staging")
    parser.add_argument("--json", action="store_true", dest="as_json")
    args = parser.parse_args(argv)
    if args.days <= 0:
        parser.error("--days phải lớn hơn 0")
    try:
        conn = _read_only_connection(args.db)
    except sqlite3.Error as exc:
        print(f"Không mở được DB chỉ-đọc: {exc}", file=sys.stderr)
        return 2
    try:
        data = Report(conn, args.days, Path(args.var_dir)).build()
    finally:
        conn.close()
    if args.as_json:
        print(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(_plain(data))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
