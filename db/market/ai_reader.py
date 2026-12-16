"""Nightly, privacy-masked AI reread of market supply posts."""
from __future__ import annotations

import argparse
import hashlib
import json
import logging
import os
import re
import sqlite3
import urllib.request
from datetime import timedelta
from pathlib import Path

from ai.anthropic_headers import anthropic_headers
from ai.pii_mask import mask
from . import build


log = logging.getLogger(__name__)
_URL = "https://api.anthropic.com/v1/messages"
_VERSION = "2023-06-01"
_MODEL = "claude-haiku-5-5"
# MKPROMPT 15/12: bump when data/market_ai_prompt.txt changes meaning; rows read with another version are re-read.
PROMPT_VERSION = "2026-12-15"
_ON = {"1", "true", "yes", "on"}
def _post(payload: dict) -> dict:
    """Make the module's only network request and return parsed Messages JSON."""
    key = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    if not key:
        raise RuntimeError("ANTHROPIC_API_KEY is missing")
    request = urllib.request.Request(
        _URL,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        method="POST",
        headers=anthropic_headers(key, _VERSION),
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        parsed = json.loads(response.read().decode("utf-8"))
    if not isinstance(parsed, dict):
        raise ValueError("Messages response is not an object")
    return parsed


def _alert(text: str) -> None:
    """Best-effort delivery through the existing ops bot alert channel."""
    try:
        from tgkit import admin_notify
        if not admin_notify.send_sync(text, via="ops"):
            log.warning("market_ai alert was not delivered")
    except Exception as exc:  # alerts must never stop the reader
        log.warning("market_ai alert failed (%s)", type(exc).__name__)


def _safe_alert(text: str) -> None:
    try:
        _alert(text)
    except Exception as exc:
        log.warning("market_ai alert failed (%s)", type(exc).__name__)


def vn_day(now) -> str:
    return now.astimezone(build.VN).date().isoformat()


def vn_month(now) -> str:
    return now.astimezone(build.VN).strftime("%Y-%m")


def cost_usd(input_tokens, output_tokens) -> float:
    return float(input_tokens or 0) * 0.10 / 1_000_000 + float(output_tokens or 0) * 0.50 / 1_000_000


def init_db(path) -> sqlite3.Connection:
    path = os.path.abspath(os.fspath(path))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    con = sqlite3.connect(path)
    con.executescript("""
CREATE TABLE IF NOT EXISTS ai_fields(
  text_hash TEXT PRIMARY KEY, has_term INT, wifi INT, kitchen INT, ac INT,
  pets TEXT, model TEXT, read_at TEXT, prompt_version TEXT NOT NULL DEFAULT '');
CREATE TABLE IF NOT EXISTS ai_posts(
  post_hash TEXT PRIMARY KEY, text_hash TEXT, first_seen_date TEXT);
CREATE TABLE IF NOT EXISTS ai_spend(
  id INTEGER PRIMARY KEY, vn_day TEXT, vn_month TEXT, input_tokens INT,
  output_tokens INT, cost_usd REAL, n_posts INT, at TEXT);
CREATE TABLE IF NOT EXISTS ai_runs(
  id INTEGER PRIMARY KEY, started_at TEXT, finished_at TEXT, status TEXT,
  read_n INT, skipped_cached INT, stopped_reason TEXT);
""")
    # Existing DBs made before MKPROMPT lack the column: add it (old rows get '' = read with an older prompt).
    if "prompt_version" not in {r[1] for r in con.execute("PRAGMA table_info(ai_fields)")}:
        con.execute("ALTER TABLE ai_fields ADD COLUMN prompt_version TEXT NOT NULL DEFAULT ''")
    con.commit()
    return con


def _prompt() -> str:
    path = Path(__file__).resolve().parents[2] / "data" / "market_ai_prompt.txt"
    return path.read_text(encoding="utf-8")


def _payload(items) -> dict:
    content = "\n".join(f'<tin id="{index}">{item["text"]}</tin>' for index, item in enumerate(items))
    return {
        "model": _MODEL,
        "max_tokens": 1500,
        "thinking": {"type": "disabled"},
        "system": _prompt(),
        "messages": [{"role": "user", "content": content}],
    }


def _tokens(response):
    usage = response.get("usage") if isinstance(response, dict) else None
    usage = usage if isinstance(usage, dict) else {}
    try:
        input_tokens = max(0, int(usage.get("input_tokens") or 0))
        output_tokens = max(0, int(usage.get("output_tokens") or 0))
    except (TypeError, ValueError):
        input_tokens = output_tokens = 0
    return input_tokens, output_tokens


def _answer(response):
    parts = response.get("content") if isinstance(response, dict) else None
    if not isinstance(parts, list):
        raise ValueError("Messages content is missing")
    raw = "".join(
        part.get("text", "") for part in parts
        if isinstance(part, dict) and part.get("type") == "text" and isinstance(part.get("text"), str)
    ).strip()
    fenced = re.fullmatch(r"```(?:json)?\s*(.*?)\s*```", raw, re.I | re.S)
    if fenced:
        raw = fenced.group(1)
    parsed = json.loads(raw)
    if not isinstance(parsed, list):
        raise ValueError("AI answer is not an array")
    return parsed


def _valid_answers(answer, size):
    valid = {}
    for item in answer:
        if not isinstance(item, dict) or "id" not in item:
            continue
        raw_id = item["id"]
        if isinstance(raw_id, bool) or not isinstance(raw_id, (int, str)):
            continue
        if isinstance(raw_id, str) and not re.fullmatch(r"\d+", raw_id):
            continue
        index = int(raw_id)
        if not 0 <= index < size:
            continue
        names = ("has_term", "wifi", "kitchen", "ac")
        if any(name not in item or not isinstance(item[name], bool) for name in names):
            continue
        pets = item.get("pets")
        if pets not in ("allowed", "not_allowed", None):
            pets = None
        valid[index] = tuple(int(item[name]) for name in names) + (pets,)
    return valid


def _spend(con, now, response, n_posts):
    input_tokens, output_tokens = _tokens(response)
    amount = cost_usd(input_tokens, output_tokens)
    con.execute(
        "INSERT INTO ai_spend(vn_day,vn_month,input_tokens,output_tokens,cost_usd,n_posts,at) "
        "VALUES (?,?,?,?,?,?,?)",
        (vn_day(now), vn_month(now), input_tokens, output_tokens, amount, n_posts,
         now.isoformat(timespec="seconds")),
    )
    return amount


def _spent(con, column, value):
    return float(con.execute(
        f"SELECT coalesce(sum(cost_usd),0) FROM ai_spend WHERE {column}=?", (value,)
    ).fetchone()[0] or 0)


def _cap(con, now, daily_cap, monthly_cap):
    day_spend = _spent(con, "vn_day", vn_day(now))
    if day_spend + 0.02 > daily_cap:
        return "cap_day", day_spend, daily_cap
    month_spend = _spent(con, "vn_month", vn_month(now))
    if month_spend + 0.02 > monthly_cap:
        return "cap_month", month_spend, monthly_cap
    return None


def _finish(con, run_id, now, status, read_n, skipped_cached, reason):
    con.execute(
        "UPDATE ai_runs SET finished_at=?,status=?,read_n=?,skipped_cached=?,stopped_reason=? WHERE id=?",
        (now.isoformat(timespec="seconds"), status, read_n, skipped_cached, reason, run_id),
    )
    con.commit()


def _source_posts(supply_path, sweep_path, supply_from, data_day):
    """MKOOM 16/12: stream (post_id, first_seen_date, text) in chunks of 500 instead of holding every message text
    (93k tin / 46 MB text -> RSS 254 MB before any candidate was built, 400 MB oom cap)."""
    supply = build._ro(supply_path)
    sweep = build._ro(sweep_path)
    try:
        cursor = supply.execute(
            "SELECT post_id,first_seen_date FROM supply_items "
            "WHERE kind='rent' AND dup_of IS NULL AND first_seen_date BETWEEN ? AND ? "
            "ORDER BY first_seen_date DESC, CAST(post_id AS TEXT) DESC",
            (supply_from.isoformat(), data_day.isoformat()),
        )
        while True:
            rows = cursor.fetchmany(500)
            if not rows:
                break
            texts = _texts(sweep, [str(row["post_id"]) for row in rows])
            for row in rows:
                yield str(row["post_id"]), row["first_seen_date"], texts.get(str(row["post_id"]))
    finally:
        supply.close()
        sweep.close()


def _texts(sweep, ids):
    if not ids:
        return {}
    marks = ",".join("?" for _ in ids)
    return {str(row["post_id"]): row["message_text"] for row in sweep.execute(
        f"SELECT post_id,message_text FROM stories WHERE post_id IN ({marks})", ids
    )}


def run(snapshot_dir, out, now=None, limit=None) -> int:
    if os.environ.get("MARKET_AI_ENABLED", "").strip().lower() not in _ON:
        return 0
    now = build._now_vn(now)
    con = init_db(out)
    started_at = now.isoformat(timespec="seconds")
    run_id = con.execute(
        "INSERT INTO ai_runs(started_at,finished_at,status,read_n,skipped_cached,stopped_reason) "
        "VALUES (?,NULL,'error',0,0,NULL)", (started_at,)
    ).lastrowid
    con.commit()
    read_n = skipped_cached = 0
    sweep_ro = None
    try:
        today, data_day = now.date(), now.date() - timedelta(days=1)
        cutoff = now - timedelta(seconds=300)
        sweep_path = build._snapshot(snapshot_dir, "sweep", today, cutoff)
        supply_path = build._snapshot(snapshot_dir, "supply", today, cutoff)
        if not sweep_path or not supply_path:
            _finish(con, run_id, now, "error", 0, 0, None)
            return 3
        rows = _source_posts(supply_path, sweep_path, data_day - timedelta(days=34), data_day)
        sweep_ro = build._ro(sweep_path)
        # Only rows read with the current prompt count as read; older rows stay in ai_fields (build keeps using
        # them) until INSERT OR REPLACE overwrites them with a fresh read.
        cached = {row[0] for row in con.execute(
            "SELECT text_hash FROM ai_fields WHERE prompt_version=?", (PROMPT_VERSION,))}
        candidates = {}
        order = []
        max_new = None if limit is None else max(0, int(limit))
        for post_id, first_seen_date, raw_text in rows:
            if not isinstance(raw_text, str) or len(raw_text) <= 40:
                continue
            cleaned = mask(raw_text[:2500])
            text_hash = hashlib.sha256(cleaned.encode("utf-8")).hexdigest()
            post = (hashlib.sha256(str(post_id).encode()).hexdigest()[:16], first_seen_date)
            if text_hash in cached:
                con.execute("INSERT OR REPLACE INTO ai_posts VALUES (?,?,?)", (post[0], text_hash, post[1]))
                skipped_cached += 1
                continue
            if text_hash in candidates:
                candidates[text_hash]["posts"].append(post)
                continue
            if max_new is not None and len(order) >= max_new:
                continue
            # Keep only the id of the first post carrying this text; the text is re-read when its batch is sent.
            candidates[text_hash] = {"hash": text_hash, "pid": post_id, "posts": [post]}
            order.append(text_hash)
        con.commit()

        daily_cap = float(os.environ.get("MARKET_AI_DAILY_USD", "1.0"))
        monthly_cap = float(os.environ.get("MARKET_AI_MONTHLY_USD", "15.0"))
        consecutive_errors = 0
        for offset in range(0, len(order), 20):
            batch = [candidates[key] for key in order[offset:offset + 20]]
            fetched = _texts(sweep_ro, [item["pid"] for item in batch])
            for item in batch:
                item["text"] = mask((fetched.get(item["pid"]) or "")[:2500])
            cap = _cap(con, now, daily_cap, monthly_cap)
            if cap:
                reason, spent, cap_value = cap
                message = f"market_ai cap {reason}: spent={spent:.6f} limit={cap_value:.6f}"
                log.error(message)
                _safe_alert(message)
                _finish(con, run_id, now, "cap", read_n, skipped_cached, reason)
                return 0

            response = None
            for attempt in range(2):
                try:
                    response = _post(_payload(batch))
                    break
                except Exception as exc:
                    log.warning("market_ai API attempt %d failed (%s)", attempt + 1, type(exc).__name__)
            if response is None:
                consecutive_errors += 1
            else:
                before_day = _spent(con, "vn_day", vn_day(now))
                _spend(con, now, response, len(batch))
                con.commit()
                after_day = _spent(con, "vn_day", vn_day(now))
                if before_day <= daily_cap * 0.5 < after_day:
                    log.warning("market_ai 50%% day spend %.6f / %.6f", after_day, daily_cap)
                try:
                    valid = _valid_answers(_answer(response), len(batch))
                except (TypeError, ValueError, json.JSONDecodeError) as exc:
                    log.warning("market_ai invalid batch response (%s)", type(exc).__name__)
                    consecutive_errors += 1
                else:
                    consecutive_errors = 0
                    for index, fields in valid.items():
                        item = batch[index]
                        con.execute(
                            "INSERT OR REPLACE INTO ai_fields(text_hash,has_term,wifi,kitchen,ac,pets,model,read_at,prompt_version) "
                            "VALUES (?,?,?,?,?,?,?,?,?)",
                            (item["hash"], *fields, _MODEL, now.isoformat(timespec="seconds"), PROMPT_VERSION),
                        )
                        for post_hash, first_seen_date in item["posts"]:
                            con.execute("INSERT OR REPLACE INTO ai_posts VALUES (?,?,?)",
                                        (post_hash, item["hash"], first_seen_date))
                        read_n += 1
                    con.commit()
            if consecutive_errors >= 3:
                _finish(con, run_id, now, "error", read_n, skipped_cached, "api_errors")
                return 5
        _finish(con, run_id, now, "ok", read_n, skipped_cached, None)
        return 0
    except (OSError, sqlite3.Error, ValueError, TypeError) as exc:
        # MGFIX 14/12: the journal only said "OperationalError" (staging failed every timer run since 13/12 and the
        # cause could not be read). A traceback names code lines only, never post text; an sqlite / OS message names
        # a file or a table, not a value.
        detail = str(exc) if isinstance(exc, (sqlite3.Error, OSError)) else ""
        log.error("market_ai read failed (%s%s)", type(exc).__name__, f": {detail}" if detail else "", exc_info=True)
        _finish(con, run_id, now, "error", read_n, skipped_cached, None)
        return 4
    finally:
        if sweep_ro is not None:
            sweep_ro.close()
        con.close()


def _read_jsonl(path):
    rows = []
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def _eval(eval_path, labels_path, out, now, limit=None):
    if os.environ.get("MARKET_AI_ENABLED", "").strip().lower() not in _ON:
        return 0
    now = build._now_vn(now)
    source = _read_jsonl(eval_path)
    labels = {str(row.get("id")): row for row in _read_jsonl(labels_path)}
    items = []
    for row in source:
        text = row.get("text")
        if isinstance(text, str) and len(text) > 40:
            items.append({"source_id": str(row.get("id")), "text": mask(text[:2500])})
    if limit is not None:
        items = items[:max(0, int(limit))]
    con = init_db(out)
    predictions = {}
    total_cost = 0.0
    try:
        daily_cap = float(os.environ.get("MARKET_AI_DAILY_USD", "1.0"))
        monthly_cap = float(os.environ.get("MARKET_AI_MONTHLY_USD", "15.0"))
        for offset in range(0, len(items), 20):
            batch = items[offset:offset + 20]
            cap = _cap(con, now, daily_cap, monthly_cap)
            if cap:
                reason, spent, cap_value = cap
                message = f"market_ai cap {reason}: spent={spent:.6f} limit={cap_value:.6f}"
                log.error(message)
                _safe_alert(message)
                return 0
            response = None
            for _ in range(2):
                try:
                    response = _post(_payload(batch))
                    break
                except Exception:
                    pass
            if response is None:
                return 5
            total_cost += _spend(con, now, response, len(batch))
            con.commit()
            try:
                valid = _valid_answers(_answer(response), len(batch))
            except (TypeError, ValueError, json.JSONDecodeError):
                return 5
            for index, fields in valid.items():
                predictions[batch[index]["source_id"]] = fields
    finally:
        con.close()
    names = ("has_term", "wifi", "kitchen")
    report = {"cost_usd": total_cost, "n": len(predictions)}
    for field_index, name in enumerate(names):
        pairs = [(values[field_index], labels[item_id].get(name)) for item_id, values in predictions.items()
                 if item_id in labels and isinstance(labels[item_id].get(name), bool)]
        report[name] = (sum(got == int(want) for got, want in pairs) / len(pairs)) if pairs else None
    print(json.dumps(report, ensure_ascii=False, sort_keys=True))
    return 0


def _compare(snapshot_dir, out, now):
    now = build._now_vn(now)
    supply_path = build._snapshot(snapshot_dir, "supply", now.date(), now - timedelta(seconds=300))
    if not supply_path:
        return 3
    con = build._ro(out)
    try:
        ai = {row[0]: row[1:] for row in con.execute(
            "SELECT p.post_hash,f.has_term,f.wifi,f.kitchen,f.ac,f.pets FROM ai_posts p "
            "JOIN ai_fields f ON f.text_hash=p.text_hash"
        )}
    finally:
        con.close()
    supply = build._ro(supply_path)
    totals = {name: [0, 0, 0] for name in ("has_term", "wifi", "kitchen", "ac", "pets")}
    try:
        for row in supply.execute("SELECT post_id,contract_term,amenities,pets FROM supply_items"):
            key = hashlib.sha256(str(row["post_id"]).encode()).hexdigest()[:16]
            if key not in ai:
                continue
            amenities = set(build._json_list(row["amenities"]))
            parser = (row["contract_term"] not in (None, ""), "wifi" in amenities,
                      "kitchen" in amenities, "ac" in amenities, row["pets"] == "allowed")
            values = ai[key]
            model = (bool(values[0]), bool(values[1]), bool(values[2]), bool(values[3]), values[4] == "allowed")
            for index, name in enumerate(totals):
                totals[name][0] += int(parser[index])
                totals[name][1] += int(model[index])
                totals[name][2] += 1
    finally:
        supply.close()
    print("field\tparser_pct\tai_pct\tn")
    for name, (parser_n, ai_n, total) in totals.items():
        print(f"{name}\t{100 * parser_n / total if total else 0:.1f}\t{100 * ai_n / total if total else 0:.1f}\t{total}")
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--snapshot-dir", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--limit", type=int)
    parser.add_argument("--now")
    parser.add_argument("--eval")
    parser.add_argument("--labels")
    parser.add_argument("--compare", action="store_true")
    args = parser.parse_args(argv)
    if args.eval:
        if not args.labels:
            parser.error("--eval requires --labels")
        return _eval(args.eval, args.labels, args.out, args.now, args.limit)
    if args.compare:
        return _compare(args.snapshot_dir, args.out, args.now)
    return run(args.snapshot_dir, args.out, now=args.now, limit=args.limit)


if __name__ == "__main__":
    raise SystemExit(main())
