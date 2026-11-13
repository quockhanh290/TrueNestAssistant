"""CB2a mutation runner (khuon run_mutations.py). Khong dung vao cay san pham: chep ra thu muc tam, ap sua doi van ban
(moi sua doi phai khop dung `count` lan, neu khong -> NOAPPLY, khong dem la chet), chay toan bo test_cb2a.py, ghi cac test do.
DEAD = it nhat mot test do. ALIVE = khong test nao do. NOAPPLY = khong ap duoc. expected-hit = co test ten trong MUTATIONS.md nam trong so do.
Usage: python run_mutations_cb2a.py [--tree D:\\TrueNest\\TrueNestCB1] [--jobs 4] [--only M1,M2] [--out file]
"""
import argparse, concurrent.futures as cf, os, shutil, subprocess, sys, tempfile, re

MO = "db/match.py"; MA = "db/matching.py"; RO = "db/renter_owner.py"; SQ = "db/send_queue.py"; RN = "db/renter.py"
FM = "feat_match.py"; RR = "renter_rules.py"; CO = "db/core.py"; WA = "webapp/api.py"; DR = "scripts/dry_run_studio_migration.py"
S = []


def m(i, edits, expect=""):
    """edits: list of (file, old, new[, count]); expect: substring of a test name that should be red"""
    S.append((i, [e if len(e) == 4 else (*e, 1) for e in edits], expect))


# ---- group 1
m("M1", [(MO, " FROM brokers WHERE match_requests_sent > 0 AND user_id > 0", " FROM brokers WHERE match_requests_sent > 0")], "top_match_requesters")
m("M2", [(FM, '    if renter_owner.owner_delivery(r)["route"] != "broker":\n        log.info("contact reveal skipped for virtual renter owner")\n        return\n', "")], "reveal_contacts")
m("M3", [(MO, "if not renter_owner.is_virtual_owner(broker_id):\n            bump_match_stats(broker_id, path=path, requests_sent=1)", "if True:\n            bump_match_stats(broker_id, path=path, requests_sent=1)")], "never_move")
m("M4", [(MO, 'if not renter_owner.is_virtual_owner(row["broker_id"]):\n        bump_match_stats(row["broker_id"], path=path, requests_sent=-1)', 'if True:\n        bump_match_stats(row["broker_id"], path=path, requests_sent=-1)')], "never_move")
m("M5", [(MO, 'if req and not renter_owner.is_virtual_owner(req["broker_id"]):', "if req:")], "never_move")
m("M6a", [(MO, "WHERE mr.broker_id != ? AND mr.broker_id > 0", "WHERE mr.broker_id != ?")], "hidden_from_every_broker_list")
m("M6b", [(MO, "WHERE mr.broker_id != ? AND mr.broker_id > 0", "WHERE mr.broker_id != ? AND mr.broker_id != -900000001")], "hide_every_non_positive")
m("M7", [(MO, '" WHERE mr.broker_id > 0"', '" WHERE 1=1"')], "hide_every_non_positive")
m("M8", [(WA, "reqs = xmatch.list_requests_for(broker_id, limit=XBROKER_LIST_LIMIT)\n    items = []",
          'reqs = [dict(x, has_slot=True, slot_minutes_left=0, answered=False) for x in db.core.connect().execute("SELECT mr.*, 0 AS response_count FROM match_requests mr WHERE mr.broker_id != ?", (broker_id,)).fetchall()]\n    items = []')], "hidden_from_every_broker_list")
m("M9", [(MO, "WHERE mr.broker_id != ? AND mr.broker_id > 0", "WHERE mr.broker_id != ? AND mr.broker_id < 0")], "hidden_from_every_broker_list")
m("M10", [(MO, '    if req["broker_id"] == broker_id:\n        return {"kind": "own"}\n    if not request_open(req, now):\n        return _refusal(_closed_kind(req), broker_id=broker_id)\n    row = get_match_response',
           '    if req["broker_id"] == broker_id:\n        return {"kind": "own"}\n    if req["broker_id"] <= 0:\n        return _refusal("closed", broker_id=broker_id)\n    if not request_open(req, now):\n        return _refusal(_closed_kind(req), broker_id=broker_id)\n    row = get_match_response')], "hidden_request_can_still_be_held")
m("M11", [(MO, 'if reason == "expired" and delivery["route"] == "broker":\n        notices.append({"kind": "closed", "broker_id": delivery["chat_id"],', 'if reason == "expired":\n        notices.append({"kind": "closed", "broker_id": request["broker_id"],')], "pending_close_notices_never_address")
m("M12", [(MO, "    delivery = renter_owner.owner_delivery(request, path=path)\n    if count > 3:", '    delivery = {"route": "broker", "chat_id": request["broker_id"]}\n    if count > 3:')], "requirement_change_makes_no_notice")
m("M13a", [(FM, '                if renter_owner.owner_delivery(request)["route"] != "broker":\n                    continue\n', "")], "outbox_tick_sends_nothing")
m("M13b", [(FM, '                if (config.BROKER_GROUP_ID\n                        and renter_owner.owner_delivery(r)["route"] == "broker"):', "                if config.BROKER_GROUP_ID:")], "outbox_tick_sends_nothing")
m("M14a", [(FM, '    delivery = renter_owner.owner_delivery(r)\n    if delivery["route"] != "broker":\n        return\n    if n >= cap:', "    if n >= cap:")], "new_response_and_full_summary")
m("M14b", [(FM, '    delivery = renter_owner.owner_delivery(r)\n    if delivery["route"] != "broker":\n        return\n    resps = db.list_responses', "    resps = db.list_responses")], "new_response_and_full_summary")
m("M15", [(FM, 'if r and renter_owner.owner_delivery(r)["route"] == "broker":', "if r:")], "connect_decline")
m("M16a", [(RO, "if isinstance(owner, int) and owner > 0:", "if isinstance(owner, int):")], "owner_delivery")
m("M16b", [(RO, '    if not row:\n        return {"route": "skip"}\n    return {"route": "renter_queue"', '    return {"route": "renter_queue"')], "owner_delivery")
m("M16c", [(RO, "if isinstance(owner, int) and owner > 0:", "if False:")], "owner_delivery")
m("M17", [(RN, "return broker_id == PLATFORM_BROKER_ID", "return broker_id is not None and broker_id < 0")], "is_virtual_owner")
m("M18a", [(MO, '"SELECT COUNT(*) c FROM match_requests WHERE created_at >= ? AND broker_id > 0",\n                (cutoff,)', '"SELECT COUNT(*) c FROM match_requests WHERE created_at >= ?",\n                (cutoff,)')], "overview_and_metrics")
m("M18b", [(CO, '"SELECT COUNT(*) c FROM match_requests WHERE created_at >= ? AND broker_id > 0"', '"SELECT COUNT(*) c FROM match_requests WHERE created_at >= ?"')], "overview_and_metrics")
m("M18c", [(CO, " AND {REAL_BROKER_SQL}", "")], "overview_and_metrics")
m("M18d", [(CO, '"renter_requests": renter_requests,', "")], "own_count_line")
m("M18e", [(MO, '"renter_requests": renter_req,', "")], "own_count_line")
m("M18f", [(CO, "WHERE b.user_id > 0 AND (b.updated_at >= ?", "WHERE (b.updated_at >= ?")], "overview_and_metrics")
m("M19a", [(DR, '" WHERE id NOT LIKE \'renter-client:%\'"\n            "   AND bedrooms = 0 AND lower', '" WHERE bedrooms = 0 AND lower')], "dry_run_studio")
m("M19b", [(DR, '" WHERE id NOT LIKE \'renter-client:%\'"\n            "   AND status NOT IN', '" WHERE status NOT IN')], "dry_run_studio")
# ---- group 2
m("M20", [(RO, "            for match_id in ids:", "            for match_id in []:")], "customer_close_closes_the_broker_side")
m("M21", [(RO, "mr.status='closed'\"", "mr.status='closed_x'\"")], "match_request_closed_first")
m("M22", [(MO, "    renter_owner.sync_closed(now=now, path=path)\n    return len(rows)", "    return len(rows)")], "expire_old_requests_alone")
m("M23", [(FM, "    renter_owner.sync_closed()\n", "")], "tick_runs_the_sync")
m("M24", [(RR, "    renter_owner.sync_closed(_ts(now))\n", "")], "customer_close_closes_the_broker_side")
m("M25a", [(RN, "expires_at<=?", "expires_at<?", 2)], "expiry_after_seven_days")
m("M25b", [(RN, "expires_at<=?", "expires_at<=?+3600", 2)], "expiry_after_seven_days")
m("M26", [(RO, '" WHERE id=? AND status!=\'closed\'"', '" WHERE id=?"')], "second_run_changes_nothing")
m("M27", [(MO, "rows = [r for r in rows if _row_listing_ids(r)\n                and", "rows = [r for r in rows if True\n                and")], "expiry_message_counts")
m("M28", [(MO, 'and r["responder_broker_id"] != chosen]', "and True]")], "chosen_broker_is_not_told")
m("M29", [(MO, "SET close_notified_at = ?, closed_at", "SET close_notified_at = CASE WHEN 0 THEN ? ELSE NULL END, closed_at")], "expiry_message_counts")
m("M30", [(MO, "rows = [r for r in rows if _row_listing_ids(r)", 'rows = [r for r in rows if reason != "closed_by_customer" and _row_listing_ids(r)')], "customer_close_message_counts")
m("M31", [(MO, '    if not request_open(req, now):\n        return _refusal(_closed_kind(req), broker_id=broker_id)\n    row = get_match_response(request_id, broker_id, path=path)\n    if row:\n        return {"kind": "already", "submitted": bool(_row_listing_ids(row))}\n    from . import renter_owner',
           '    row = get_match_response(request_id, broker_id, path=path)\n    if row:\n        return {"kind": "already", "submitted": bool(_row_listing_ids(row))}\n    from . import renter_owner'),
          (MO, "        if not req or not request_open(dict(req), now):\n            return _refusal(_closed_kind(dict(req) if req else None), broker_id=broker_id)\n        if conn.execute(",
           "        if conn.execute(")], "holding_a_slot_on_an_already_closed")
m("M32", [(RO, '(row["client_id"] or "")', 'row["client_id"]')], "survives_a_match_request_whose_renter_row_is_missing")
# ---- group 3
m("M33", [(MA, 'if request and renter_owner.is_virtual_owner(request.get("broker_id")):', "if False:")], "receiver_rule_given_the_request")
m("M34", [(MA, 'if request and renter_owner.is_virtual_owner(request.get("broker_id")):', "if True:")], "receiver_rule_given_the_request")
m("M35", [(MA, "    from . import renter_owner\n    if request and", "    from . import renter_owner\n    if request is None:\n        return True, None\n    if request and")], "pin_receiver_rule_without_a_request")
m("M36", [(MA, "        return True\n    return gate.requires_tier(requester_id", "        return False\n    return gate.requires_tier(requester_id")], "requester_rule_virtual_owner")
m("M37", [(FM, "if not matching.requester_may_send_leads(requester):", 'if not db.gate.requires_tier(requester, "broadcast"):')], "bot_lead_goes_by_the_receiver_rule")
m("M38", [(MA, '    return gate.requires_tier(requester_id, "broadcast")', "    return True")], "free_requester_still_cannot_push")
m("M39", [(MO, "if not renter_owner.is_virtual_owner(req.get(\"broker_id\")):\n        from .trial", "if True:\n        from .trial")], "bot_and_web_agree_on_holding_a_slot")
m("M40", [(MO, 'if request and request.get("broker_id") == renter.PLATFORM_BROKER_ID:', "if False:")], "proposal_and_trial_counter")
m("M41", [(FM, "            db.mark_notified(request_id, uid)\n            sent += 1", '            db.mark_notified(request_id, uid)\n            db.consume_trial(uid, "xbroker_match")\n            sent += 1')], "bot_lead_goes_by_the_receiver_rule")
m("M42a", [(FM, 'if not prefs.get("notify_match", True):\n            continue', "if False:\n            continue")], "lead_notification_off_switch")
m("M42b", [(FM, "if db.was_notified(request_id, uid):\n            continue", "if False:\n            continue")], "goes_once_only")
m("M42c", [(FM, "if not uid or uid == requester or uid in engaged:", "if not uid or uid == requester:")], "goes_once_only")
m("M42d", [(FM, "        if not scored:\n            continue\n        pn = get_pronoun(uid)", "        pn = get_pronoun(uid)")], "goes_once_only")
m("M43", [(WA, "    result = xmatch.hold_slot(request_id, broker_id)\n    kind = result[\"kind\"]", '    _ok, _rem = db.check_trial(broker_id, "xbroker_match")\n    if not _ok:\n        return {"error": "trial_exhausted", "kind": "trial_exhausted", "error_vi": ""}, 403\n    result = xmatch.hold_slot(request_id, broker_id)\n    kind = result["kind"]')], "bot_and_web_agree")
# ---- group 4
m("M44", [(MO, "cap = renter_owner.request_cap(dict(req), path=path)", "cap = MAX_RESPONDERS")], "cap_decides_who_gets_a_slot")
m("M45", [(RO, "    if not is_virtual_owner((request_row or {}).get(\"broker_id\")):\n        from .match", "    if False:\n        from .match")], "broker_to_broker_requests_keep_the_fixed_cap")
m("M46", [(RO, "return value if value in (3, 5, 10) else 5", "return value")], "cap_decides_who_gets_a_slot")
m("M47", [(RO, 'value = (row or {}).get("parsed_fields", {}).get("max_brokers", 5)', "value = 5")], "cap_decides_who_gets_a_slot")
m("M48", [(FM, "    cap = renter_owner.request_cap(r)\n", "    cap = db.MAX_RESPONDERS\n")], "flips_to_matched_exactly_at_the_cap")
m("M49a", [(FM, "    if n >= cap:\n        db.update_match_request", "    if n >= cap - 1:\n        db.update_match_request")], "flips_to_matched_exactly_at_the_cap")
m("M49b", [(FM, "    if n >= cap:\n        db.update_match_request", "    if n >= cap + 1:\n        db.update_match_request")], "flips_to_matched_exactly_at_the_cap")
m("M50", [(MO, 'VALUES (?, ?, ?)",\n                (request_id, broker_id, now))\n            return {"kind": "full"}', 'SELECT ?, ?, ? WHERE 0",\n                (request_id, broker_id, now))\n            return {"kind": "full"}')], "cap_decides_who_gets_a_slot")
m("M51", [(RO, "    try:\n        value = int(value)\n    except (TypeError, ValueError):\n        return 5\n", "    value = int(value)\n")], "string_cap_never_crashes")
# ---- group 5
m("M52", [(SQ, "allowance = max(0, OVERALL_PER_SECOND - sent_recent)", "allowance = 10**9")], "overall_pace")
m("M53a", [(SQ, "OVERALL_PER_SECOND = 25", "OVERALL_PER_SECOND = 26")], "overall_pace")
m("M53b", [(SQ, "        processed += 1\n    return processed", "        processed += 1\n        __import__('time').sleep(0.05)\n    return processed")], "overall_pace")
m("M54a", [(SQ, "if row[\"broker_id\"] in seen_chats:\n            continue", "if False:\n            continue")], "one_message_per_chat")
m("M54b", [(SQ, "AND s.sent_at>? AND s.status='sent')", "AND s.sent_at>? AND s.status='sent' AND 0)")], "one_message_per_chat")
m("M54c", [(SQ, "if row[\"broker_id\"] in seen_chats:\n            continue", "if False:\n            continue"), (SQ, "AND s.sent_at>? AND s.status='sent')", "AND s.sent_at>? AND s.status='sent' AND 0)")], "one_message_per_chat")
m("M55a", [(SQ, "next_try = now + _retry_seconds(exc)", "next_try = now")], "429_waits")
m("M55b", [(SQ, "next_try = now + _retry_seconds(exc)", "next_try = now + 1")], "429_waits")
m("M55c", [(SQ, '            if error_name == "RetryAfter":\n                status = "queued"', '            if error_name == "RetryAfter":\n                status = "failed"')], "429_waits")
m("M56", [(SQ, 'fatal = (error_name == "Forbidden"', "fatal = (False")], "forbidden_and_chat_not_found")
m("M56b", [(SQ, 'and "chat not found" in str(exc).lower()))', "and False))")], "forbidden_and_chat_not_found")
m("M57a", [(SQ, "MAX_ATTEMPTS = 5", "MAX_ATTEMPTS = 4")], "other_errors_retry")
m("M57b", [(SQ, "MAX_ATTEMPTS = 5", "MAX_ATTEMPTS = 6")], "other_errors_retry")
m("M57c", [(SQ, 'status = "failed" if fatal or attempts >= MAX_ATTEMPTS else "queued"', 'status = "failed" if fatal else "queued"')], "other_errors_retry")
m("M58a", [(RN, "CREATE UNIQUE INDEX IF NOT EXISTS idx_send_queue_unique", "CREATE INDEX IF NOT EXISTS idx_send_queue_unique")], "table_has_the_columns")
m("M58b", [(RN, "ON send_queue(request_id, broker_id, kind);", "ON send_queue(request_id);")], "table_has_the_columns")
m("M59", [(SQ, '"INSERT OR IGNORE INTO send_queue"', '"INSERT OR REPLACE INTO send_queue"')], "sent_row_is_never_sent")
m("M60", [(SQ, '(attempts, status, next_try, row["id"]))\n                conn.commit()', '(attempts, status, next_try, row["id"]))\n                conn.commit()\n            break')], "failed_row_for_one_broker")
m("M61a", [(SQ, "if renter.is_virtual_owner(broker_id):\n        return False", "if False:\n        return False")], "nothing_is_ever_sent_to_the_virtual_owner")
m("M61b", [(SQ, '" AND broker_id!=?"', '" AND ?!=0"')], "nothing_is_ever_sent_to_the_virtual_owner")
m("M62", [(RN, "next_try_at REAL NOT NULL,\n            sent_at REAL\n", "next_try_at REAL NOT NULL\n")], "g5")
# ---- group 6
m("M63", [(RO, '        conn.commit()\n    return {"expired": expired,', '        conn.commit()\n    renter.queue_message(1, "renter_closed", {}, request_id="x", path=path)\n    return {"expired": expired,')], "g6")
m("M64", [(RO, "            if cur.rowcount:\n                renter_closed += cur.rowcount\n", '            if cur.rowcount:\n                renter_closed += cur.rowcount\n                conn.execute("UPDATE renter_message_queue SET sent_at=? WHERE request_id=?", (now, request_id))\n')], "g6")
# ---- pins
m("M-A", [(MA, "    from . import renter_owner\n    if request and", "    return True, None\n    from . import renter_owner\n    if request and")], "pin_receiver_rule_without_a_request")
m("M-B", [(MO, "MAX_RESPONDERS = 3 ", "MAX_RESPONDERS = 5 ")], "keep_the_fixed_cap_of_three")
m("M-C", [(FM, '    requester_id = r["broker_id"]\n    from db import renter_owner', '    return\n    requester_id = r["broker_id"]\n    from db import renter_owner')], "real_owner_still_gets")
m("M-D", [(FM, 'prefs = db.get_notify_prefs(uid)\n        if not prefs.get("notify_match", True):', 'prefs = {}\n        if not prefs.get("notify_match", True):')], "respects_the_off_switch_too")
m("M-E", [(MO, "def _close_notice_rows(request_id, reason, path=None):\n", "def _close_notice_rows(request_id, reason, path=None):\n    return []\n")], "still_notifies_responders_and_owner")

SKIP = {"__pycache__", ".git", ".wrangler", ".pytest_cache", "TrueNestAssistant", "docs", "ui", "stitch_ui", "logs", "_norm", "UI"}


def build_base(src, tmp):
    base = os.path.join(tmp, "base")

    def ig(d, names):
        rel = os.path.relpath(d, src)
        out = {n for n in names if n in ("__pycache__", ".git", ".wrangler", ".pytest_cache")}
        if rel == ".":
            out |= {n for n in names if n in SKIP}
        if rel == "tests":
            out |= {n for n in names if n not in ("acceptance", "conftest.py", "__init__.py", "test_flows.py")}
        if rel == os.path.join("tests", "acceptance"):
            out |= {n for n in names if n not in ("cb2a", "conftest.py", "__init__.py")}
        if rel == "webapp":
            out |= {n for n in names if n == "static"}
        return out
    shutil.copytree(src, base, ignore=ig)
    return base


def run_tests(root, tag, tmp):
    env = dict(os.environ, PYTHONIOENCODING="utf-8", BOT_DB_PATH=os.path.join(tmp, tag + ".db"))
    env.pop("ANTHROPIC_API_KEY", None)
    cmd = [sys.executable, "-m", "pytest", "tests/acceptance/cb2a/test_cb2a.py", "-q", "-p", "no:cacheprovider", "--tb=no", "-rfE"]
    p = subprocess.run(cmd, cwd=root, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=900)
    fails = re.findall(r"^(?:FAILED|ERROR) \S+?::(\S+)", p.stdout, re.M)
    tail = p.stdout.strip().splitlines()[-1] if p.stdout.strip() else ""
    return p.returncode, fails, tail


def one(spec, base, tmp):
    i, edits, expect = spec
    work = os.path.join(tmp, "w_" + i)
    shutil.copytree(base, work)
    try:
        for f, old, new, cnt in edits:
            path = os.path.join(work, f)
            norm = open(path, encoding="utf-8", newline="").read().replace("\r\n", "\n")
            c = norm.count(old)
            if c != cnt:
                return i, "NOAPPLY", "found %d of expected %d in %s" % (c, cnt, f)
            open(path, "w", encoding="utf-8", newline="").write(norm.replace(old, new))
        rc, fails, tail = run_tests(work, i, tmp)
        if rc == 0:
            return i, "ALIVE", tail
        hit = any(expect and expect in f for f in fails)
        return i, "DEAD", "%s | %d red | expected-hit=%s | first: %s" % (tail, len(fails), hit, ",".join(fails[:3]))
    except Exception as exc:
        return i, "ERR", repr(exc)
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--tree", default=r"D:\TrueNest\TrueNestCB1")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--only", default="")
    ap.add_argument("--out", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "mut_cb2a_results.txt"))
    a = ap.parse_args()
    tmp = tempfile.mkdtemp(prefix="cb2amut_")
    base = build_base(a.tree, tmp)
    rc, fails, tail = run_tests(base, "baseline", tmp)
    lines = ["BASELINE rc=%s | %s | red: %s" % (rc, tail, fails[:5])]
    print(lines[0], flush=True)
    if rc != 0:
        open(a.out, "w", encoding="utf-8").write("\n".join(lines) + "\n")
        sys.exit(2)
    specs = [s for s in S if not a.only or s[0] in a.only.split(",")]
    cnt = {}
    with cf.ThreadPoolExecutor(max_workers=a.jobs) as ex:
        for i, st, tail in ex.map(lambda s: one(s, base, tmp), specs):
            cnt[st] = cnt.get(st, 0) + 1
            line = "%-6s %-8s %s" % (i, st, tail)
            lines.append(line)
            print(line, flush=True)
    lines.append("SUMMARY %s of %d" % (cnt, len(specs)))
    print(lines[-1])
    open(a.out, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    shutil.rmtree(tmp, ignore_errors=True)
