"""Đọc market.db bất biến thành cấu trúc dùng chung cho app và bot."""
from __future__ import annotations

import json
import os
import sqlite3
from pathlib import Path

PRICE_LEVELS = {
    "studio": [5, 6, 7, 8, 9, 10],
    "1": [7, 8, 9, 10, 12, 14],
    "2": [14, 16, 18, 20, 22, 25],
    "3+": [20, 22, 25, 28, 30, 35],
}


def _default_path() -> str:
    env = os.environ.get("MARKET_DB_PATH")
    if env:
        return env
    from core import config
    return str(Path(config.DB_PATH).resolve().parent / "market" / "market.db")


def _ro(path: str) -> sqlite3.Connection:
    uri = Path(path).resolve().as_uri() + "?mode=ro&immutable=1"
    con = sqlite3.connect(uri, uri=True)
    con.row_factory = sqlite3.Row
    return con


def load_market(path: str | None = None):
    """Trả dữ liệu tổng hợp; tệp hoặc lược đồ chưa có được coi là chưa có số."""
    path = path or _default_path()
    if not os.path.isfile(path):
        return None
    try:
        con = _ro(path)
        try:
            meta = dict(con.execute("SELECT key, value FROM meta"))
            cells = {}
            for row in con.execute("SELECT * FROM price_lookup"):
                item = dict(row)
                item["demand_ge"] = {float(k): v for k, v in json.loads(item["demand_ge"] or "{}").items()}
                item["week_supply_le"] = {float(k): v for k, v in json.loads(item["week_supply_le"] or "{}").items()}
                item["supply_hist"] = json.loads(item["supply_hist"] or "[]")
                cells[(item["district"], item["bed"])] = item
            week_start = meta.get("week_start")
            prev_start = meta.get("prev_week_start")
            week, prev_week = {}, {}
            for row in con.execute("SELECT * FROM market_week"):
                target = week if row["week_start"] == week_start else prev_week if row["week_start"] == prev_start else None
                if target is not None:
                    target[(row["metric"], row["dim"])] = {"value": row["value"], "n": row["n"]}
            trends = {r["topic"]: dict(r) for r in con.execute(
                "SELECT * FROM topic_trend WHERE week_start=?", (week_start,))}
            insights = []
            for row in con.execute("SELECT * FROM insight_week WHERE week_start=? ORDER BY rank", (week_start,)):
                item = dict(row)
                item["params"] = json.loads(item["params"] or "{}")
                insights.append(item)
            return {"meta": meta, "cells": cells, "week": week, "prev_week": prev_week,
                    "trends": trends, "insights": insights, "path": path}
        finally:
            con.close()
    except (OSError, sqlite3.Error, ValueError, json.JSONDecodeError):
        return None
