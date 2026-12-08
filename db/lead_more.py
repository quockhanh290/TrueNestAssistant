"""OFFERBAL 07/12 (Khanh decision 3 + section 9 of review-06-12/offer-balance-dac-ta-07-12.md): find more agents.

Two hours after the current round's first lead (lead_rounds.first_sent_at, else opened_at), or after the renter's last
«Yêu cầu thêm» / the last run of this rule, a request with fewer than AUTO_MORE_MIN_HOMES homes on its offers page
gets, in ONE run: (1) one reminder to each agent who was told and neither sent nor pressed «Không có căn hợp»;
(2) one invitation to the agents with a close home (the near_match road); (3) when the round is full, the next round
for the agents left. The renter's «Yêu cầu thêm» runs the same three steps at once.

Read-only planning (plan_more) is separated from the writes (apply_more), which run inside the caller's
BEGIN IMMEDIATE transaction; the renter_notice_log rows written with them are the claim that stops a second planner.
The count of homes (renter_offers.offer_stats) and the renter messages live in the renter layer (renter_notify).
"""
import json
from contextlib import closing

from .core import connect, _now
from . import settings

MORE_KIND = "notice:auto_more"       # renter message OB5; its renter_notice_log row (ref = run number) is the run log
NONE_KIND = "notice:auto_none"       # renter message «nobody left to invite», once per request
IDLE_KIND = "auto:idle"              # a due run that found nothing to do (log only: the clock restarts from it)
TAP_KIND = "more:tap"                # the renter's «Yêu cầu thêm» (log only, restarts the 2-hour clock)
REMIND_KIND = "renter_lead_remind"   # send_queue: one reminder per agent per request (unique index)
CLOCK_KINDS = (MORE_KIND, NONE_KIND, IDLE_KIND, TAP_KIND)


def wait_seconds(path=None):
    return int(settings.get("AUTO_MORE_MINUTES", path)) * 60


def min_homes(path=None):
    return int(settings.get("AUTO_MORE_MIN_HOMES", path))


def max_runs(path=None):
    return int(settings.get("AUTO_MORE_MAX_ROUNDS", path))


def _latest_round(conn, match_request_id):
    row = conn.execute("SELECT * FROM lead_rounds WHERE match_request_id=? ORDER BY round DESC LIMIT 1",
                       (match_request_id,)).fetchone()
    return dict(row) if row else None


def clock_start(conn, renter_request_id, match_request_id):
    """The moment the 2 hours count from: the later of the current round's first lead (else its opening) and the
    last run / tap logged for this request. None when the request has no round yet."""
    current = _latest_round(conn, match_request_id)
    if not current:
        return None
    start = float(current.get("first_sent_at") or current.get("opened_at") or 0)
    marks = ",".join("?" for _ in CLOCK_KINDS)
    last = conn.execute(f"SELECT MAX(created_at) FROM renter_notice_log WHERE request_id=? AND kind IN ({marks})",
                        (renter_request_id, *CLOCK_KINDS)).fetchone()[0]
    return max(start, float(last or 0))


def runs(conn, renter_request_id):
    """How many automatic runs did something (each one told the renter OB5)."""
    return conn.execute("SELECT COUNT(*) FROM renter_notice_log WHERE request_id=? AND kind=?",
                        (renter_request_id, MORE_KIND)).fetchone()[0]


def due(conn, renter_request, now, path=None):
    """Every condition of the automatic run but the count of homes (the caller measures it with offer_stats, which
    must not run under a write lock). Returns the match request id when due, else None."""
    from . import match
    if renter_request.get("status") not in ("open", "proposed"):
        return None
    if float(renter_request.get("expires_at") or 0) <= now:
        return None
    ids = renter_request.get("match_request_ids") or []
    if isinstance(ids, str):
        ids = json.loads(ids or "[]")
    if not ids:
        return None
    if runs(conn, renter_request["id"]) >= max_runs(path):          # B7: at most AUTO_MORE_MAX_ROUNDS runs
        return None
    if conn.execute("SELECT 1 FROM renter_contact_intents WHERE request_id=? AND status='booked' LIMIT 1",
                    (renter_request["id"],)).fetchone():             # B7: a booked viewing, no more agents pulled in
        return None
    start = clock_start(conn, renter_request["id"], ids[0])
    if start is None or now < start + wait_seconds(path):
        return None
    request = match.get_match_request(ids[0], path=path)
    if not request or not match.request_open(request, now):
        return None
    return ids[0]


def _declined(conn, match_request_id):
    from . import lead_decline
    lead_decline.ensure_table(conn)
    return {row[0] for row in conn.execute("SELECT broker_id FROM lead_declines WHERE request_id=?",
                                           (match_request_id,))}


def plan_more(match_request_id, renter_request, now, *, path=None):
    """Read-only: what one run would do now. Returns {round, full, next_round, remind: [(broker_id, payload)],
    near: [(broker_id, payload)], remaining: bool}. Payloads carry the round the agents will answer in."""
    from . import group_status, lead_priority, match, matching, near_match, renter_scan
    request = match.get_match_request(match_request_id, path=path)
    if not request or not match.request_open(request, now):
        return None
    with closing(connect(path)) as conn:
        current = _latest_round(conn, match_request_id) or {"round": 1}
        held = lead_priority.held_count(match_request_id, conn=conn, include_renter_asked=False)
        responded = {row[0] for row in conn.execute(
            "SELECT responder_broker_id FROM match_responses WHERE request_id=?", (match_request_id,))}
        declined = _declined(conn, match_request_id)
        told = [(row["broker_id"], row["payload"]) for row in conn.execute(
            "SELECT broker_id,payload FROM send_queue WHERE request_id=? AND kind=? AND status='sent'"
            " ORDER BY id", (match_request_id, renter_scan.LEAD_KIND))]
        reminded = {row[0] for row in conn.execute(
            "SELECT broker_id FROM send_queue WHERE request_id=? AND kind=?", (match_request_id, REMIND_KIND))}
        near_uses = conn.execute("SELECT COUNT(*) FROM near_invites WHERE match_request_id=?",
                                 (match_request_id,)).fetchone()[0]
        # section 9 step 1 «nhắc lại 1 lần»: the reminders belong to the first run (automatic or tap) of a request only
        ran_before = conn.execute("SELECT 1 FROM renter_notice_log WHERE request_id=? AND kind IN (?,?) LIMIT 1",
                                  (renter_request["id"], MORE_KIND, TAP_KIND)).fetchone() is not None
    number = int(current.get("round") or 1)
    per_round = lead_priority.brokers_per_round(path)
    state = lead_priority.round_state(match_request_id, now, path=path)
    full = held >= state["cap"]
    next_round = number + 1 if full else number
    payload_state = {"round": next_round, "cap": per_round * next_round if full else state["cap"],
                     "phase": "open", "window_ends_at": None, "has_window": None}
    renter_full = dict(renter_request)
    if isinstance(renter_full.get("parsed_fields"), str):
        renter_full["parsed_fields"] = json.loads(renter_full["parsed_fields"] or "{}")
    post = renter_scan._lead_post(renter_full)
    criteria = match.request_criteria(request, path=path)
    excluded = group_status.renter_excluded(path)
    remind = []
    for broker_id, raw in ([] if ran_before else told):
        if broker_id in responded or broker_id in declined or broker_id in reminded or broker_id in excluded:
            continue
        if not renter_scan._broker_leads_enabled(broker_id, path=path) or match._broker_refusal(broker_id, path=path):
            continue
        try:
            was_near = bool(json.loads(raw or "{}").get("near"))
        except (TypeError, ValueError):
            was_near = False
        items = (near_match.broker_items(match_request_id, broker_id, now=now, path=path) if was_near
                 else matching.responder_candidates(broker_id, criteria, now=now).get("items") or [])
        if not items or (not was_near and float(items[0].get("score", 0)) < 40):
            continue                                   # his matching home is gone: nothing to remind him of
        payload = renter_scan._lead_payload(request, renter_full, post, items, broker_id=broker_id, now=now,
                                            path=path, priority_state=payload_state, near=was_near)
        remind.append((broker_id, dict(payload, remind=True)))
    near = []
    if near_uses < near_match.MAX_USES:
        for row in near_match.candidates(match_request_id, now=now, path=path)[:near_match.MAX_PER_USE]:
            payload = renter_scan._lead_payload(request, renter_full, post, row["items"],
                                                broker_id=row["broker_id"], now=now, path=path,
                                                priority_state=payload_state, near=True)
            near.append((row["broker_id"], payload))
    remaining = full and lead_priority._has_remaining_broker(request, path=path, skip_declined=True)
    return {"round": number, "full": full, "next_round": next_round, "remind": remind, "near": near,
            "remaining": bool(remaining), "near_uses": int(near_uses)}


def apply_more(conn, plan, match_request_id, now, *, force_round=False):
    """Write one run inside the caller's transaction. Opens the next round when the round is full and somebody can
    use it (a reminded agent, a close agent, an agent left), or when force_round (the renter's tap, already checked by
    can_request_more). Returns {did, round (the opened one or None), reminded, invited}."""
    current = _latest_round(conn, match_request_id) or {"round": 1}
    if int(current.get("round") or 1) != plan["round"]:
        return {"did": False, "round": None, "reminded": 0, "invited": 0, "stale": True}
    invited = []
    for broker_id, payload in plan["near"]:
        if conn.execute(
                "INSERT OR IGNORE INTO send_queue(kind,request_id,broker_id,payload,status,attempts,next_try_at)"
                " VALUES ('renter_lead',?,?,?,'queued',0,?)",
                (match_request_id, broker_id, json.dumps(payload, ensure_ascii=False), now)).rowcount:
            invited.append(broker_id)
    if invited:
        conn.execute("INSERT INTO near_invites(match_request_id,use_no,invited_at,broker_ids) VALUES (?,?,?,?)",
                     (match_request_id, plan["near_uses"] + 1, now, json.dumps(invited)))
    opened = None
    if plan["full"] and (force_round or invited or plan["remaining"] or plan["remind"]):
        opened = plan["next_round"]
        conn.execute("INSERT OR IGNORE INTO lead_rounds(match_request_id,round,opened_at) VALUES (?,?,?)",
                     (match_request_id, opened, now))
    reminded = 0
    if opened is None:
        # A new round already sends its lead again to every told agent who has not sent (renter_scan, LEADPRIO «new
        # window»): that IS his reminder. Only a round that stays open needs the reminder row.
        for broker_id, payload in plan["remind"]:
            reminded += conn.execute(
                "INSERT OR IGNORE INTO send_queue(kind,request_id,broker_id,payload,status,attempts,next_try_at)"
                " VALUES (?,?,?,?,'queued',0,?)",
                (REMIND_KIND, match_request_id, broker_id, json.dumps(payload, ensure_ascii=False), now)).rowcount
    else:
        reminded = len(plan["remind"])
    return {"did": bool(reminded or invited or opened), "round": opened, "reminded": reminded,
            "invited": len(invited)}


def log(conn, renter_request_id, kind, ref, now):
    return conn.execute("INSERT OR IGNORE INTO renter_notice_log(request_id,kind,ref,created_at) VALUES (?,?,?,?)",
                        (renter_request_id, kind, str(ref), now)).rowcount


def page_flags(renter_request_id, path=None):
    """What the offers page says above the list (mock 07 / 09): auto_more once a run invited more agents (OB5),
    auto_none when the latest run found nobody left. Missing tables read as nothing happened."""
    try:
        with closing(connect(path)) as conn:
            rows = conn.execute(
                "SELECT kind FROM renter_notice_log WHERE request_id=? AND kind IN (?,?) ORDER BY created_at DESC,"
                " rowid DESC", (renter_request_id, MORE_KIND, NONE_KIND)).fetchall()
    except Exception as exc:                 # noqa: BLE001 - a missing table is the safe default
        if "no such table" not in str(exc).lower():
            raise
        rows = []
    kinds = [row[0] for row in rows]
    return {"auto_more": MORE_KIND in kinds, "auto_none": bool(kinds) and kinds[0] == NONE_KIND}
