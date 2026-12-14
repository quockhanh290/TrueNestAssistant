"""CB2b acceptance tests: renter request to brokers, scan, private message, board channel, submit-time slot
(gate, 30/10/2026, main bbb810e).

ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail these tests; change product code only.
Spec: .coord/clientbot/spec-cb2.md sections 6, 9, 10; its last section ("before the CB2b tests") wins.
G10: meaning, not sentences (rows, statuses, buttons, chat ids, keywords). Time is the one fake clock.
Tests named test_pin_* pin behaviour that must keep working (green on the base commit, not xfail).
Owner decisions D11, D12, D13 and the mask_contacts decision of the spec's last section are covered.
Counts: 159 tests. On a4992b1 16 test_pin_* were green and 143 were red; the xfail marks were removed once the product was built.

INTERFACE FIXED HERE where the spec leaves the shape open (layers of 9.6: no rule in the Telegram file).
Call these through the module attribute (renter_scan.x, send_queue.y), the tests replace them there.

  renter_post.py (pure, imports neither telegram nor webapp, nor sqlite)
    mask_contacts(text) -> text
    build_broker_post(request_row) -> Vietnamese text; request_row is what db.renter.get_request returns.
        Contains the summary line; adds the move-in date (parsed_fields["move_in"]) and pets
        (parsed_fields["pets"]) only when stored.
  db/renter.py
    fetch_unsent_messages(limit=100, path=None, *, kinds=None)   kinds=None gives today's output
    renter_requests gains columns board_message_id INTEGER, board_closed_at REAL (added by migrate,
        idempotent, also on an existing file). Do NOT reuse match_requests.group_message_id: replies in the
        old group look a request up by that column and a channel message id could collide with it.
  db/renter_scan.py (domain, no telegram)
    LEAD_KIND = "renter_lead"                                     the send_queue kind of a private message
    bridge_request(renter_request_id, *, now=None, path=None) -> match request id (idempotent). Stores
        requirements_summary == db.match.request_summary_line(of that match request).
    prefilter_broker_ids(match_request_id, *, path=None) -> ids   the SQL prefilter of 9.2
    scan_request(match_request_id, *, now=None, path=None) -> {"prefiltered": n, "matched": n, "enqueued": n}
    dispatch_once(*, now=None, path=None) -> {"bridged": [...], "scanned": [...]}   sync; does 9.1 + 9.2
    Queue payload of a lead: {"request_id": match id, "text": final Vietnamese text}. Each listing line of
        the text starts with the bullet "•" as today's lead text does.
    D13: a broker in debt or banned who matches gets one row of the same kind, payload also has
        "limited": "debt" | "banned" (debt wins, same order as _broker_refusal); the text is built in the
        domain from that fact; the sender then shows only the off button.
    lead_still_due(match_request_id, broker_id, *, now=None, path=None) -> bool   the one D12 rule: False when
        the request is closed, expired or at its cap, unless this broker already proposed. Run at send time
        for LEAD_KIND. A dropped row leaves "queued", is never "sent", keeps sent_at NULL, is never retried.
    Ranking goes through matching.responder_candidates as a module attribute (the tests count those calls).
  feat_renter_dispatch.py (Telegram only: send, edit, buttons)
    async dispatch_tick(ctx): asyncio.to_thread(renter_scan.dispatch_once), then channel posts, then channel
        closing edits. A failure in the channel part never stops the rest.
    async send_tick(ctx): send_queue.send_due(sender) one slice; sender builds the buttons.
  bot.py register_jobs registers both ticks (dispatch 30 s, send about 1 s); the outbox job stays.
  config.py BOARD_CHANNEL_ID = os.getenv("BOARD_CHANNEL_ID", ""), read at call time.
  db/match.py
    take_slot_on_submit(request_id, broker_id, *, now=None, path=None) -> same kinds as hold_slot; the shared
        D10 rule, webapp/api.py only calls it (after all refusals, before saving).
    propose_refusal(...) for a renter request: no no_slot / slot_expired; {"kind": "full", "text_vi"} when
        this broker has no row and held count reached renter_owner.request_cap.
  webapp/api.py  full -> {"error": "full", "kind": "full", "error_vi"}, 410, on GET and POST.
    GET /api/propose adds hold_on_submit (bool) and preselect_ids (list), keys present on every request.
  Empty BOARD_CHANNEL_ID: one log line containing "BOARD_CHANNEL_ID" per request skipped, not per tick.
  Failed channel post: board_message_id stays NULL and the next dispatch_tick tries again.
"""
import ast
import asyncio
import json
import logging
import pathlib
import re
import sys
import threading
from concurrent.futures import ThreadPoolExecutor

import pytest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from cb2b_harness import (  # noqa: E402,F401
    B1, B2, B3, B4, B5, BASE_FIELDS, CHANNEL, DAY, HOUR, LEAK_NOTE, ORIGINAL, RENTER_NAME, RENTER_PHONE,
    RENTER_TG, REQ_OWNER, ROOT, buttons, digits, full_matcher, listing_row, insert_listings, make_ctx, need,
    prod, run, seed_variety, today_plus, variety_cases, w, wards_of,
)

EXTRA = list(range(7001, 7016))


def _tree(rel):
    p = ROOT / rel
    assert p.exists(), f"{rel} does not exist yet"
    return ast.parse(p.read_text(encoding="utf-8"))


def _imports(rel):
    out = set()
    for node in ast.walk(_tree(rel)):
        if isinstance(node, ast.Import):
            out.update(a.name.split(".")[0] for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            out.add(node.module.split(".")[0])
    return out


def _src(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def _lead_world(w, brokers=(B1, B2), fields=None, channel=False):
    """Brokers with a matching listing, one renter request bridged and scanned by the real tick."""
    for b in brokers:
        w.broker(b)
    if channel:
        w.board()
    rid = w.queue_renter(fields)
    bot = w.dispatch()
    mr = w.mr_of(rid)
    need("db.lead_priority", "mark_first_sent")(mr, w.clock.t, has_window=False)
    return rid, mr, bot


def _api():
    from webapp import api
    return api


def _d10(w, cap=None, brokers=(B1,), fields=None):
    """Renter request bridged by the CB2a helper, so D10 tests do not depend on the scan."""
    for b in brokers:
        w.broker(b)
    f = dict(BASE_FIELDS)
    f.update(fields or {})
    if cap is not None:
        f["max_brokers"] = cap
    rid, mr = w.renter_request(fields=f)
    need("db.lead_priority", "mark_first_sent")(mr, w.clock.t, has_window=False)
    return rid, mr


def _send(w, b, mr, ids=None):
    return _api().submit_propose(b, mr, ids if ids is not None else [w.listings[b]])


# =====================================================================================================
# 1. renter_post: mask_contacts and build_broker_post (section 6, G6)
# =====================================================================================================
BUDGETS = ["15tr", "15 trieu", "15.000.000", "100.000.000", "12,5tr", "500k", "15tr-20tr", "2PN 15tr", "1.5 ty",
           # the spec lists 9; these 3 complete the 12, from its own rule text
           "12,500,000", "20 triệu", "800 nghìn",
           # a 9 digit run followed by a money word is exempt too
           "123456789k"]
PHONES = ["0905123456", "+84 905 123 456", "0905.123.456", "090 512 3456",
          # the four zalo and @name forms the spec asks for
          "zalo 0905123456", "Zalo: 0905 123 456", "lien he @lan_thue", "zalo @hoa_thue"]
LINKS = ["https://zalo.me/0905123456", "http://nha.example.vn/a", "t.me/hoa_thue", "zalo.me/0905123456",
         "wa.me/84905123456", "hoa.thue@example.com", "viber 0905123456", "whatsapp 0905123456",
         "telegram @hoa_thue", "tele hoa_thue", "fb hoa.thue", "facebook hoa.thue"]


@pytest.mark.parametrize("text", BUDGETS)
def test_a_budget_string_survives_masking(text):
    assert text in need("renter.renter_post", "mask_contacts")(f"can {text} nhe")


@pytest.mark.parametrize("text", PHONES)
def test_a_phone_or_handle_is_removed(text):
    out = need("renter.renter_post", "mask_contacts")(f"can nha {text} nhe")
    assert "905123" not in digits(out) and "512345" not in digits(out), out
    assert "@" not in out and "zalo" not in out.lower() and "_thue" not in out, out


@pytest.mark.parametrize("text", LINKS)
def test_a_link_email_or_app_handle_is_removed(text):
    out = need("renter.renter_post", "mask_contacts")(f"can nha {text} nhe")
    low = out.lower()
    for piece in ("0905123456", "hoa_thue", "hoa.thue", "example", "http", "t.me", "wa.me", "zalo", "viber",
                  "whatsapp", "telegram", "tele", "facebook"):
        assert piece not in low, (piece, out)
    assert "849051" not in digits(out), out
    assert re.search(r"\bfb\b", low) is None, out


@pytest.mark.parametrize("text, keep, gone", [
    ("2PN 15.000.000 0905123456", "15.000.000", "0905123456"),
    ("ngan sach 100.000.000, goi 090 512 3456", "100.000.000", "5123456"),
    ("15tr 0905123456 zalo @hoa_thue", "15tr", "0905123456"),
])
def test_money_next_to_a_phone_keeps_the_money_and_loses_the_phone(text, keep, gone):
    out = need("renter.renter_post", "mask_contacts")(text)
    assert keep in out and gone not in digits(out), out


def test_a_dotted_international_phone_is_not_read_as_grouped_money():
    # Owner decision: the money exception needs no leading +, no leading 0 and a last group of 000.
    out = need("renter.renter_post", "mask_contacts")("goi +84.905.123.456 nhe")
    assert "905123456" not in digits(out), out


@pytest.mark.parametrize("text", ["905.123.456", "090.512.300", "337.123.142"])
def test_a_dotted_run_that_is_not_round_money_is_a_phone(text):
    out = need("renter.renter_post", "mask_contacts")(f"goi {text} nhe")
    assert text not in out and digits(text) not in digits(out), out


@pytest.mark.parametrize("text", ["100.000.000", "12,500,000", "1.250.000.000", "905.123.000"])
def test_round_grouped_money_is_kept(text):
    assert text in need("renter.renter_post", "mask_contacts")(f"gia {text} nhe")


@pytest.mark.parametrize("text", ["2PN · Hải Châu · dưới 15tr", "cần chuyển vào 15/11", "@abc", "nhà 3 tầng"])
def test_masking_leaves_ordinary_text_alone(text):
    assert need("renter.renter_post", "mask_contacts")(text).strip() == text


def test_renter_post_is_a_pure_layer():
    bad = _imports("renter/renter_post.py") & {"telegram", "webapp", "sqlite3", "feat_match", "utils"}
    assert not bad, bad


def test_broker_post_states_the_stored_needs(w):
    text = need("renter.renter_post", "build_broker_post")(w.rr(w.queue_renter()))
    for word in ("2", "Hải Châu", "15"):
        assert word in text, (word, text)


def test_broker_post_adds_move_in_and_pets_only_when_stored(w):
    build = need("renter.renter_post", "build_broker_post")
    day = today_plus(w, 30)
    plain = build(w.rr(w.queue_renter()))
    assert "thú cưng" not in plain.lower()
    full = build(w.rr(w.queue_renter({"move_in": day.isoformat(), "pets": True}, tg=RENTER_TG + 1)))
    assert "thú cưng" in full.lower(), full
    assert f"{day.day:02d}/{day.month:02d}" in full or f"{day.day}/{day.month}" in full or day.isoformat() in full, full


def test_broker_post_never_carries_who_the_renter_is(w):
    rid = w.queue_renter({"note": LEAK_NOTE, "areas": ["Hải Châu 0905123456"]})
    text = need("renter.renter_post", "build_broker_post")(w.rr(rid))
    for leak in (RENTER_NAME, "Hoa", RENTER_PHONE, ORIGINAL, "rr:", rid, str(RENTER_TG), "@", "http"):
        assert leak not in text, (leak, text)


def test_stored_summary_is_the_broker_flow_summary_line(w):
    rid = w.queue_renter()
    mr = need("db.renter_scan", "bridge_request")(rid)
    row = w.mr(mr)
    assert row["requirements_summary"]
    assert row["requirements_summary"] == w.match.request_summary_line(row)
    assert row["requirements_summary"] in need("renter.renter_post", "build_broker_post")(w.rr(rid))


# =====================================================================================================
# 2. Bridge (9.1)
# =====================================================================================================
def _fetch_kinds(w, **kw):
    try:
        return w.renter.fetch_unsent_messages(**kw)
    except TypeError as exc:
        raise AssertionError(f"fetch_unsent_messages has no kinds argument yet: {exc}")


def test_pin_fetch_unsent_default_output_is_every_kind_in_order(w):
    rid = w.queue_renter()
    w.clock.advance(1)                         # ids are random: order is by created_at
    w.renter.queue_message(RENTER_TG, "renter_other", {"a": 1}, request_id=rid)
    rows = w.renter.fetch_unsent_messages()
    assert [r["kind"] for r in rows] == ["renter_request_created", "renter_other"]
    assert len(w.renter.fetch_unsent_messages(limit=1)) == 1


def test_fetch_unsent_can_be_limited_to_one_kind(w):
    rid = w.queue_renter()
    w.renter.queue_message(RENTER_TG, "renter_other", {"a": 1}, request_id=rid)
    rows = _fetch_kinds(w, kinds=("renter_request_created",))
    assert [r["kind"] for r in rows] == ["renter_request_created"]


def test_dispatch_bridges_a_new_request_to_the_virtual_owner(w):
    rid = w.queue_renter()
    res = need("db.renter_scan", "dispatch_once")()
    mr = w.mr_of(rid)
    row = w.mr(mr)
    assert res["bridged"] == [mr]
    assert row["broker_id"] == w.PH and row["status"] == "open" and row["urgency"] == "normal"
    assert row["client_id"] == w.renter.VIRTUAL_CLIENT_PREFIX + rid
    assert w.renter.fetch_unsent_messages() == []


def test_dispatch_leaves_other_message_kinds_unsent(w):
    rid = w.queue_renter()
    w.renter.queue_message(RENTER_TG, "renter_other", {"a": 1}, request_id=rid)
    need("db.renter_scan", "dispatch_once")()
    assert [r["kind"] for r in w.renter.fetch_unsent_messages()] == ["renter_other"]


def test_a_second_pass_changes_nothing(w):
    rid = w.queue_renter()
    once = need("db.renter_scan", "dispatch_once")
    once()
    first = (w.match_count(rid), w.mr_of(rid))
    again = once()
    assert (w.match_count(rid), w.mr_of(rid)) == first and first[0] == 1
    assert again["bridged"] == []


def test_crash_after_bridge_before_mark_makes_no_second_match_request(w):
    rid = w.queue_renter()
    need("db.renter_scan", "bridge_request")(rid)          # the state a crash leaves: bridged, row still unsent
    assert len(w.renter.fetch_unsent_messages()) == 1
    need("db.renter_scan", "dispatch_once")()
    assert w.match_count(rid) == 1 and w.renter.fetch_unsent_messages() == []


def test_marking_failure_then_retry_makes_no_second_match_request(w):
    scan = prod("db.renter_scan")
    once = need("db.renter_scan", "dispatch_once")
    rid = w.queue_renter()
    real = w.renter.mark_message_sent

    def boom(*a, **k):
        raise RuntimeError("crash at mark")
    w.mp.setattr(w.renter, "mark_message_sent", boom)
    w.mp.setattr(scan, "mark_message_sent", boom, raising=False)
    try:
        once()
    except RuntimeError:
        pass
    w.mp.setattr(w.renter, "mark_message_sent", real)
    w.mp.setattr(scan, "mark_message_sent", real, raising=False)
    once()
    assert w.match_count(rid) == 1 and w.renter.fetch_unsent_messages() == []


def test_crash_during_the_scan_does_not_lose_the_request(w):
    # ADDED by the gate: 9.1 says mark, then scan. A crash between them must not leave a request nobody scans.
    scan = prod("db.renter_scan")
    once = need("db.renter_scan", "dispatch_once")
    w.broker(B1)
    rid = w.queue_renter()
    real = scan.scan_request

    def boom(*a, **k):
        raise RuntimeError("crash in scan")
    w.mp.setattr(scan, "scan_request", boom)
    try:
        once()
    except RuntimeError:
        pass
    w.mp.setattr(scan, "scan_request", real)
    once()
    assert w.queued_brokers(w.mr_of(rid)) == [B1] and w.match_count(rid) == 1


def test_a_request_closed_before_the_bridge_reaches_no_broker(w):
    # ADDED by the gate: the spec is silent; a closed request must not be advertised.
    w.broker(B1)
    rid = w.queue_renter()
    w.renter.close_request(rid)
    need("db.renter_scan", "dispatch_once")()
    assert w.match_count(rid) == 0 and w.queue_rows() == [] and w.renter.fetch_unsent_messages() == []


def test_one_broken_queue_row_does_not_stop_the_next(w):
    # ADDED by the gate: one bad row must not block every later renter request.
    w.renter.queue_message(RENTER_TG + 5, "renter_request_created", {}, request_id="rr:missing")
    w.broker(B1)
    rid = w.queue_renter()
    need("db.renter_scan", "dispatch_once")()
    assert w.queued_brokers(w.mr_of(rid)) == [B1]


def test_bridge_gives_the_match_request_the_renter_requests_expiry(w):
    rid = w.queue_renter(lifetime=5 * DAY)
    mr = need("db.renter_scan", "bridge_request")(rid)
    assert w.mr(mr)["expires_at"] == w.rr(rid)["expires_at"]


def test_match_request_row_holds_no_renter_original_text(w):
    rid = w.queue_renter({"note": LEAK_NOTE})
    mr = need("db.renter_scan", "bridge_request")(rid)
    blob = json.dumps(w.mr(mr), ensure_ascii=False, default=str)
    assert ORIGINAL not in blob and RENTER_PHONE not in blob and RENTER_NAME not in blob


# =====================================================================================================
# 3. Scan (9.2, G5)
# =====================================================================================================
def _real_uids(w, uids):
    return [u for u in uids if u > 0]


def test_pin_variety_seed_has_matches_misses_and_words_a_string_compare_would_miss(w):
    """Fixture check: if this seed had no such listings, the zero false negative test would prove nothing."""
    uids = seed_variety(w, n=60)
    assert wards_of("Hải Châu"), "catalog has no ward of Hải Châu: the ward trap is gone"
    rid = w.renter_request(fields=dict(variety_cases(w)["plain"]))[0]
    mr = w.mr_of(rid)
    hit = full_matcher(w, mr, uids)
    assert 0 < len(hit) < len(uids), len(hit)
    rows = w.q("SELECT parsed FROM tg_listings WHERE status='submitted'")
    exact_name = {json.loads(r["parsed"]).get("district") for r in rows}
    assert {"Quận Hải Châu", "hai chau", None} <= exact_name
    row = w.mr(mr)
    only_by_other_spelling = [
        u for u in hit
        if all(item["listing"]["parsed"].get("district") != "Hải Châu"
               for item in w.match.request_matching_listings(row, responder_broker_id=u, limit=None)["items"])]
    assert only_by_other_spelling, "no broker matches only through an alias or a ward: the trap is gone"
    ward_fields = variety_cases(w).get("ward_only")
    assert ward_fields, "no ward case"
    mr2 = w.renter_request(tg=RENTER_TG + 1, fields=dict(ward_fields))[1]
    ward_hit = full_matcher(w, mr2, uids)
    assert ward_hit, "the ward request matches nobody in the seed"
    print(f"\nseed 60 brokers: plain {len(hit)}, only by another spelling {len(only_by_other_spelling)},"
          f" ward {len(ward_hit)}")


def test_prefilter_never_drops_a_broker_the_full_matcher_keeps(w, capsys):
    pre = need("db.renter_scan", "prefilter_broker_ids")
    uids = seed_variety(w, n=200)
    report = []
    for i, (name, fields) in enumerate(variety_cases(w).items()):
        rid = w.queue_renter(fields, tg=RENTER_TG + 100 + i, queue=False)
        mr = need("db.renter_scan", "bridge_request")(rid)
        truth = full_matcher(w, mr, uids)
        kept = set(pre(mr))
        assert not (truth - kept), (name, sorted(truth - kept)[:10])
        report.append((name, len(truth), len(kept), len(uids) - len(kept)))
    with capsys.disabled():
        print("\nG5 name, full matcher, prefilter kept, removed:", report)
    assert all(r[1] > 0 for r in report[:2]), report


def test_prefilter_removes_brokers_rather_than_passing_everyone(w):
    pre = need("db.renter_scan", "prefilter_broker_ids")
    w.broker(B1)                                  # 12tr, 2PN, Hải Châu: fits
    w.broker(B2, listing=False)
    w.listing(B2, price=30_000_000)               # too dear
    w.broker(B3, listing=False)
    w.listing(B3, district="Sơn Trà")             # elsewhere
    w.broker(B4, listing=False)
    w.listing(B4, bedrooms=4)                     # wrong size
    w.broker(B5, listing=False)                   # nothing at all
    mr = need("db.renter_scan", "bridge_request")(w.queue_renter())
    assert sorted(pre(mr)) == [B1]


def test_scan_queues_each_matching_broker_and_only_those(w):
    w.broker(B1)
    w.broker(B2)
    w.broker(B3, listing=False)
    w.listing(B3, price=30_000_000)
    w.broker(B4, listing=False)
    w.db.create_listing(B4, status="draft", parsed={"price_vnd": 12_000_000, "bedrooms": 2, "district": "Hải Châu"},
                        raw_text="x" * 80, photo_file_ids=["1", "2", "3"])
    w.broker(B5)
    w.make_stale(w.listings[B5])
    mr = need("db.renter_scan", "bridge_request")(w.queue_renter())
    res = need("db.renter_scan", "scan_request")(mr)
    assert w.queued_brokers(mr) == [B1, B2]
    assert res["matched"] == 2 and res["enqueued"] == 2


def test_scan_respects_the_lead_off_switch_and_default_on(w):
    w.broker(B1)                                  # never touched the setting: default on
    w.broker(B2, notify_match=False)
    mr = need("db.renter_scan", "bridge_request")(w.queue_renter())
    need("db.renter_scan", "scan_request")(mr)
    assert w.queued_brokers(mr) == [B1]


def test_scan_skips_a_broker_already_told_or_already_engaged(w):
    for b in (B1, B2, B3):
        w.broker(b)
    mr = need("db.renter_scan", "bridge_request")(w.queue_renter())
    w.db.mark_notified(mr, B1)
    assert w.match.hold_slot(mr, B2)["kind"] == "held"
    need("db.renter_scan", "scan_request")(mr)
    assert w.queued_brokers(mr) == [B3]


def test_scan_never_picks_a_non_positive_broker(w):
    w.broker(B1)
    w.db.get_or_create_broker(-5555, "neg", "Neg")
    w.listings[-5555] = w.listing(-5555)
    mr = need("db.renter_scan", "bridge_request")(w.queue_renter())
    assert -5555 not in need("db.renter_scan", "prefilter_broker_ids")(mr)
    need("db.renter_scan", "scan_request")(mr)
    assert w.queued_brokers(mr) == [B1]


def test_scan_ranks_only_the_brokers_the_prefilter_kept(w):
    from db import matching
    w.broker(B1)
    for b in (B2, B3, B4):
        w.broker(b, listing=False)
        w.listing(b, district="Sơn Trà")
    mr = need("db.renter_scan", "bridge_request")(w.queue_renter())
    seen = []
    real = matching.responder_candidates
    w.mp.setattr(matching, "responder_candidates", lambda rid, *a, **k: (seen.append(rid), real(rid, *a, **k))[1])
    need("db.renter_scan", "scan_request")(mr)
    assert len(seen) >= 1, "ranking must go through matching.responder_candidates"
    assert set(seen) <= {B1}, seen


def test_every_matching_broker_is_told_whatever_the_renter_cap(w):
    # Owner decision D11: every broker with a matching listing is told, no cap and no batches.
    for b in EXTRA[:6]:
        w.broker(b)
    rid = w.queue_renter({"max_brokers": 3})
    need("db.renter_scan", "dispatch_once")()
    assert w.queued_brokers(w.mr_of(rid)) == EXTRA[:6]


def test_one_queue_row_per_request_broker_kind_however_often_it_scans(w):
    w.broker(B1)
    w.broker(B2)
    mr = need("db.renter_scan", "bridge_request")(w.queue_renter())
    scan = need("db.renter_scan", "scan_request")
    scan(mr)
    assert scan(mr)["enqueued"] == 0
    rows = w.queue_rows(mr)
    assert len(rows) == 2 and {r["kind"] for r in rows} == {need("db.renter_scan", "LEAD_KIND")}


def test_dispatch_tick_queues_and_never_sends_a_private_message(w):
    rid, mr, bot = _lead_world(w)
    assert w.queued_brokers(mr) == [B1, B2]
    assert bot.to(B1) == [] and bot.to(B2) == []


def test_the_scan_runs_off_the_event_loop_thread(w):
    scan = prod("db.renter_scan")
    real = need("db.renter_scan", "dispatch_once")
    seen = []

    def spy(*a, **k):
        seen.append(threading.get_ident())
        return real(*a, **k)
    w.mp.setattr(scan, "dispatch_once", spy)
    w.queue_renter()
    tick = need("renter.feat_renter_dispatch", "dispatch_tick")

    async def main():
        loop_thread = threading.get_ident()
        await tick(make_ctx(w.bot()))
        return loop_thread
    loop_thread = asyncio.run(main())
    assert seen and all(t != loop_thread for t in seen)


def test_the_ranking_runs_off_the_event_loop_thread(w):
    from db import matching
    tick = need("renter.feat_renter_dispatch", "dispatch_tick")
    w.broker(B1)
    w.queue_renter()
    seen = []
    real = matching.responder_candidates

    def spy(*a, **k):
        seen.append(threading.get_ident())
        return real(*a, **k)
    w.mp.setattr(matching, "responder_candidates", spy)

    async def main():
        loop_thread = threading.get_ident()
        await tick(make_ctx(w.bot()))
        return loop_thread
    loop_thread = asyncio.run(main())
    assert seen and loop_thread not in seen


def test_layers_hold_no_rule_in_the_telegram_file_and_no_telegram_in_the_domain():
    assert "telegram" not in _imports("db/renter_scan.py")
    assert "telegram" not in _imports("db/send_queue.py")
    src = _src("renter/feat_renter_dispatch.py")
    # The off button's callback data "notify:off:notify_match" is button layout and belongs here; reading
    # the setting or any other eligibility fact does not.
    for rule in ("SELECT ", "json_extract", "responder_candidates", "_passes_hard", "get_notify_prefs",
                 "was_notified", "has_unpaid_debt", "get_refresh_cooldown", "request_cap", "user_id > 0"):
        assert rule not in src, rule


def test_bot_registers_both_jobs_and_keeps_the_outbox_job():
    fn = next(n for n in ast.walk(_tree("bot.py"))
              if isinstance(n, ast.FunctionDef) and n.name == "register_jobs")
    text = ast.unparse(fn)
    assert "dispatch_tick" in text and "send_tick" in text, "ticks are not registered"
    assert "_outbox_poller" in text


def test_config_reads_board_channel_from_the_environment():
    assert re.search(r"BOARD_CHANNEL_ID\s*=\s*os\.getenv\(\s*[\"']BOARD_CHANNEL_ID", _src("core/config.py"))


# =====================================================================================================
# 4. Private message (9.4, G4)
# =====================================================================================================
def test_private_message_has_the_web_app_button_and_the_off_button(w):
    rid, mr, _ = _lead_world(w, brokers=(B1,))
    bot = w.send_ticks(w.bot())
    call = bot.to(B1)[0]
    btns = buttons(call)
    web = [b for b in btns if b.web_app is not None]
    assert len(web) == 1 and web[0].web_app.url.endswith("/xbroker/" + mr)
    assert "notify:off:notify_match" in [b.callback_data for b in btns]


def test_private_message_shows_at_most_three_listing_lines(w):
    w.broker(B1)
    w.more_listings(B1, 5)
    w.broker(B2)
    rid = w.queue_renter()
    w.dispatch()
    bot = w.send_ticks(w.bot())
    lines = {b: [x for x in bot.to(b)[0]["text"].splitlines() if x.lstrip().startswith("•")] for b in (B1, B2)}
    assert len(lines[B1]) == 3 and len(lines[B2]) == 1, lines


def test_private_message_carries_nothing_about_who_the_renter_is(w):
    rid, mr, _ = _lead_world(w, brokers=(B1,), fields={"note": LEAK_NOTE})
    bot = w.send_ticks(w.bot())
    text = bot.to(B1)[0]["text"]
    payload = w.queue_rows(mr)[0]["payload"]
    for blob in (text, payload):
        for leak in (RENTER_NAME, RENTER_PHONE, ORIGINAL, rid, str(RENTER_TG), "renter-client"):
            assert leak not in blob, (leak, blob)
    assert mr not in text


def test_private_message_does_not_talk_about_trial_uses(w):
    # A renter request costs no trial use (CB2a), so a free broker must not read a count here.
    w.broker(B1, trials_used=1)
    w.queue_renter()
    w.dispatch()
    low = w.send_ticks(w.bot()).to(B1)[0]["text"].lower()
    assert "lượt thử" not in low and "dùng thử" not in low and not re.search(r"còn \d+ lượt", low), low


def test_after_sending_the_broker_counts_as_told(w):
    rid, mr, _ = _lead_world(w, brokers=(B1,))
    w.send_ticks(w.bot())
    assert w.db.was_notified(mr, B1)
    assert w.queue_rows(mr)[0]["status"] == "sent"
    w.dispatch()
    assert len(w.queue_rows(mr)) == 1


def test_send_tick_goes_through_send_due(w):
    sq = prod("db.send_queue")
    calls = []
    real = sq.send_due

    async def spy(*a, **k):
        calls.append(1)
        return await real(*a, **k)
    w.mp.setattr(sq, "send_due", spy)
    tick = need("renter.feat_renter_dispatch", "send_tick")
    run(tick(make_ctx(w.bot())))
    assert len(calls) >= 1


def test_blocked_broker_is_marked_failed_and_the_others_still_arrive(w):
    from telegram.error import Forbidden
    rid, mr, _ = _lead_world(w)
    bot = w.bot()
    bot.fail_for[B1] = Forbidden("blocked")
    w.send_ticks(bot)
    status = {r["broker_id"]: r["status"] for r in w.queue_rows(mr)}
    assert status == {B1: "failed", B2: "sent"}


def test_a_negative_id_in_the_queue_is_never_sent_to(w):
    # enqueue only refuses the virtual owner today; any other negative id would go out.
    sq = prod("db.send_queue")
    rid, mr = w.renter_request()               # a real open request, so only the negative id can stop it
    sq.enqueue("renter_lead", mr, -5555, {"request_id": mr, "text": "t"})
    seen = []

    async def send(chat_id, payload):
        seen.append(chat_id)
    run(sq.send_due(send))
    assert seen == []


# ---- D12: a queued lead that no longer means anything is dropped at send time ------------------------
def _dropped(w, mr, b):
    row = [r for r in w.queue_rows(mr) if r["broker_id"] == b][0]
    return row["status"] not in ("queued", "sent") and row["sent_at"] is None


@pytest.mark.parametrize("how", ["renter_closed", "match_closed", "expired"])
def test_a_queued_lead_is_dropped_when_the_request_closed(w, how):
    from db import renter_owner
    rid, mr, _ = _lead_world(w, brokers=(B1, B2))
    if how == "renter_closed":
        w.renter.close_request(rid)
        renter_owner.sync_closed(now=w.clock.t)
    elif how == "match_closed":
        w.match.close_match_request(mr, notify=False)
    else:
        w.clock.advance(days=8)
    bot = w.send_ticks(w.bot(), n=4)
    assert bot.to(B1) == [] and bot.to(B2) == []
    assert _dropped(w, mr, B1) and _dropped(w, mr, B2), w.queue_rows(mr)
    w.send_ticks(bot, n=4)
    assert bot.attempts == [], "a dropped row is never retried"


def test_a_queued_lead_is_dropped_at_the_cap_and_who_proposed_is_not_affected(w):
    # LEADPRIO L6 (owner 2/11): the cap is fixed at 5, so this runs on five slots instead of three.
    late, proposers = EXTRA[:2], EXTRA[2:7]
    rid, mr, _ = _lead_world(w, brokers=late + proposers)
    for b in proposers:
        assert _send(w, b, mr)[1] == 200
    bot = w.send_ticks(w.bot(), n=4)
    assert all(bot.count_to(b) == 0 for b in late)
    assert all(_dropped(w, mr, b) for b in late), w.queue_rows(mr)
    assert all(bot.count_to(b) == 1 for b in proposers)
    w.dispatch(bot)
    w.send_ticks(bot, n=4)
    assert all(bot.count_to(b) == 0 for b in late), "no second try, no new row"
    assert len(w.queue_rows(mr)) == 7


def test_the_drop_rule_is_one_shared_domain_function(w):
    due = need("db.renter_scan", "lead_still_due")
    # LEADPRIO L6 (owner 2/11): the cap is fixed at 5, so this runs on five slots instead of three.
    brokers = EXTRA[:6]
    rid, mr = _d10(w, brokers=brokers)
    assert due(mr, brokers[5]) is True
    for b in brokers[:5]:
        assert _send(w, b, mr)[1] == 200
    assert due(mr, brokers[5]) is False
    assert due(mr, brokers[0]) is True, "a broker who already proposed is not affected"
    w.match.close_match_request(mr, notify=False)
    assert due(mr, brokers[5]) is False


def test_an_open_request_with_room_still_sends_its_lead(w):
    rid, mr, _ = _lead_world(w, brokers=(B1,), fields={"max_brokers": 3})
    assert w.send_ticks(w.bot()).count_to(B1) == 1


# ---- D13: a broker who may not answer hears there is a lead, and why not the details -------------------
FEE_WORDS = ("thanh toán", "phí", "công nợ")


def test_pin_debt_and_ban_helpers_make_the_facts_the_refusal_reads(w):
    """The D13 tests stop at the missing module today, so their setup is proved here on real code."""
    from db import vntime
    rid, mr = _d10(w, brokers=(B1, B2))
    until = w.ban(B2)
    w.in_debt(B1)
    req = w.db.get_propose_request(mr)
    assert w.match.propose_refusal(B1, req, [w.listings[B1]])["kind"] == "debt"
    banned = w.match.propose_refusal(B2, req, [w.listings[B2]])
    assert banned["kind"] == "banned" and vntime.fmt(until, "%d/%m") in banned["text_vi"]


def test_pin_the_steps_of_the_d12_and_channel_tests_exist(w):
    """Same reason: what those tests call after the missing module must be real."""
    from db import renter_owner
    rid, mr = w.renter_request()
    assert w.rr(rid)["expires_at"] and "requirements_summary" in w.mr(mr)
    w.renter.close_request(rid)
    renter_owner.sync_closed(now=w.clock.t)
    assert w.mr(mr)["status"] != "open"
    assert w.db.get_propose_response(mr, B1) is None


def _limited_run(w, setup):
    """B1 is limited by setup, B2 is a normal broker, B3 is limited the same way with nothing that fits."""
    w.broker(B1)
    w.broker(B2)
    w.broker(B3, listing=False)
    w.listing(B3, price=30_000_000)
    extra = setup(B1)
    setup(B3)
    rid = w.queue_renter({"note": LEAK_NOTE})
    w.dispatch()
    mr = w.mr_of(rid)
    bot = w.send_ticks(w.bot())
    return rid, mr, bot, extra


def _assert_limited(w, rid, mr, bot):
    # FEEBLOCK Q7 sentence 2 (FEEPAUSE 06/12 wording "... tạm ngừng chuyển khách mới ...") is sent to every newly
    # blocked broker; it is not a lead message, so it is set aside here (tests/test_feeblock_01_12.py covers it).
    bot.calls[:] = [c for c in bot.calls if "tạm ngừng chuyển khách mới" not in str(c.get("text") or "")]
    assert bot.count_to(B3) == 0, "no matching listing, no message"
    assert bot.count_to(B1) == 1
    call = bot.to(B1)[0]
    text = call["text"]
    # The queue payload keeps its request id for the sender; what can reach the broker is its text.
    payload = json.loads([r for r in w.queue_rows(mr) if r["broker_id"] == B1][0]["payload"])["text"]
    summary = w.mr(mr)["requirements_summary"]
    assert summary
    for blob in (text, payload):
        for leak in (summary, "Hải Châu", "15tr", "•", "12.000.000", mr, rid, RENTER_NAME, RENTER_PHONE):
            assert leak not in blob, (leak, blob)
    btns = buttons(call)
    # FEEBLOCK Q7 (01/12): a debt lead may carry the pay button (/v3/pay) and nothing else that opens an app screen.
    assert not [b for b in btns if (b.web_app is not None and not b.web_app.url.endswith("/v3/pay")) or b.url], \
        "no way to the propose form"
    # ADMINBROKERS luot 3 (29599914, 05/12): every renter_lead message, a limited one included, carries the
    # «Không có căn hợp» button (nofit:<request id>) before the off switch; it opens no screen and shows no detail.
    cbs = [b.callback_data for b in btns if b.callback_data]
    assert len(cbs) == 2 and cbs[0].startswith("nofit:") and cbs[1] == "notify:off:notify_match", cbs
    normal = bot.to(B2)[0]
    assert summary in normal["text"] and [b for b in buttons(normal) if b.web_app is not None]
    return text.lower()


def test_a_broker_in_debt_hears_of_the_lead_without_its_details(w):
    rid, mr, bot, _ = _limited_run(w, w.in_debt)
    low = _assert_limited(w, rid, mr, bot)
    assert "lead" in low or "khách" in low or "yêu cầu" in low, low
    assert any(word in low for word in FEE_WORDS), low


def test_a_banned_broker_hears_the_true_reason_and_the_end_date(w):
    from db import vntime
    rid, mr, bot, until = _limited_run(w, w.ban)
    low = _assert_limited(w, rid, mr, bot)
    assert "lead" in low or "khách" in low or "yêu cầu" in low, low
    assert vntime.fmt(until, "%d/%m") in low, low
    assert "trạng thái" in low or "báo sai" in low, low
    assert not any(word in low for word in FEE_WORDS), low


def test_debt_and_a_ban_together_read_as_debt(w):
    from db import vntime
    until = []

    def both(uid):
        w.in_debt(uid)
        until.append(w.ban(uid))
    rid, mr, bot, _ = _limited_run(w, both)
    low = _assert_limited(w, rid, mr, bot)
    assert any(word in low for word in FEE_WORDS), low
    assert vntime.fmt(until[0], "%d/%m") not in low and "báo sai" not in low, low


# =====================================================================================================
# 5. Board channel (9.5)
# =====================================================================================================
def test_empty_channel_setting_skips_the_post_keeps_private_and_logs_once_per_request(w, caplog):
    caplog.set_level(logging.INFO)
    rid, mr, bot = _lead_world(w, brokers=(B1,))
    w.dispatch(bot)
    w.dispatch(bot)
    assert bot.posts() == []
    assert w.queued_brokers(mr) == [B1]
    lines = [r for r in caplog.records if "BOARD_CHANNEL_ID" in r.getMessage()]
    assert len(lines) == 1, [r.getMessage() for r in lines]


def test_channel_post_is_one_masked_summary_with_a_url_button(w):
    rid, mr, bot = _lead_world(w, brokers=(B1,), fields={"note": LEAK_NOTE}, channel=True)
    w.dispatch(bot)
    assert len(bot.posts()) == 1
    post = bot.posts()[0]
    for leak in (RENTER_NAME, RENTER_PHONE, ORIGINAL, rid, "rr:", "@"):
        assert leak not in post["text"], leak
    assert not [x for x in post["text"].splitlines() if x.lstrip().startswith("•")], "no listing lines in public"
    btns = buttons(post)
    assert len(btns) == 1 and btns[0].web_app is None, "web_app buttons are not valid in a channel"
    assert btns[0].url.startswith(f"https://t.me/TrueNestTestBot?startapp=")


def test_channel_text_hides_a_phone_that_sits_in_a_printed_field(w):
    w.board()
    w.queue_renter({"areas": ["Hải Châu 0905123456"]})
    bot = w.dispatch()
    assert bot.posts(), "a request with no matching broker is still posted"
    assert "905123456" not in digits(bot.posts()[0]["text"]), bot.posts()[0]["text"]


def test_channel_text_is_masked_whatever_the_post_builder_returns(w):
    # Makes mutation 33 able to fail: this phone can only be stopped by mask_contacts on the channel path.
    need("renter.renter_post", "build_broker_post")
    w.mp.setattr(prod("renter.renter_post"), "build_broker_post", lambda *a, **k: "2PN Hải Châu goi 0905123456")
    w.board()
    w.queue_renter()
    bot = w.dispatch()
    assert bot.posts() and "905123456" not in digits(bot.posts()[0]["text"]), bot.posts()


def _router_route(code):
    """router.js fromStartParam, the x branch."""
    m = re.fullmatch(r"(l|c|x)_([A-Za-z0-9_-]{1,64})", code)
    assert m and m.group(1) == "x", code
    tail = m.group(2)
    return "/xbroker/" + ("mr:" + tail if re.fullmatch(r"[0-9a-f]{12}", tail) else tail)


def test_pin_router_turns_a_short_x_code_into_the_match_request_page():
    src = _src("webapp/static/v2/router.js")
    assert "/^(l|c|x)_([A-Za-z0-9_-]{1,64})$/" in src and "id = 'mr:' + id" in src


def test_channel_button_opens_this_request_with_a_rule_16_startapp_code(w):
    rid, mr, bot = _lead_world(w, brokers=(B1,), channel=True)
    code = buttons(bot.posts()[0])[0].url.split("startapp=")[1]
    assert re.fullmatch(r"[a-z0-9_]{1,64}", code), code        # CLAUDE.md rule 16: no ':' in startapp
    assert _router_route(code) == "/xbroker/" + mr


def test_channel_message_id_is_stored_for_the_closing_edit(w):
    rid, mr, bot = _lead_world(w, brokers=(B1,), channel=True)
    row = w.q("SELECT board_message_id, board_closed_at FROM renter_requests WHERE id=?", rid)[0]
    assert row["board_message_id"] and row["board_closed_at"] is None


def test_failed_channel_post_blocks_nothing_and_is_tried_again(w):
    w.broker(B1)
    w.board()
    rid = w.queue_renter()
    bot = w.bot()
    bot.fail_for[str(CHANNEL)] = RuntimeError("channel down")
    w.dispatch(bot)
    mr = w.mr_of(rid)
    assert w.queued_brokers(mr) == [B1] and w.rr(rid)["status"] == "proposed"
    w.send_ticks(bot)
    assert bot.count_to(B1) == 1
    bot.fail_for.clear()
    w.dispatch(bot)
    w.dispatch(bot)
    good = w.q("SELECT board_message_id FROM renter_requests WHERE id=?", rid)[0]["board_message_id"]
    assert good and len(bot.posts()) == 2                      # one failed, one good, no third


def test_no_bot_username_leaves_private_messages_working(w):
    w.mp.setattr(w.config, "BOT_USERNAME", "")
    rid, mr, bot = _lead_world(w, brokers=(B1,), channel=True)
    assert w.queued_brokers(mr) == [B1]


def test_closing_the_request_edits_the_channel_post_once(w):
    rid, mr, bot = _lead_world(w, brokers=(B1,), channel=True)
    posted = w.q("SELECT board_message_id FROM renter_requests WHERE id=?", rid)[0]["board_message_id"]
    w.renter.close_request(rid)
    w.dispatch(bot)
    w.dispatch(bot)
    assert len(bot.edits()) == 1
    edit = bot.edits()[0]
    assert edit["kw"]["message_id"] == posted and "đóng" in edit["text"].lower()
    assert w.q("SELECT board_closed_at FROM renter_requests WHERE id=?", rid)[0]["board_closed_at"]


def test_expiry_edits_the_channel_post_too(w):
    rid, mr, bot = _lead_world(w, brokers=(B1,), channel=True)
    w.clock.advance(days=8)
    from db import renter_owner
    renter_owner.sync_closed(now=w.clock.t)
    w.dispatch(bot)
    assert len(bot.edits()) == 1


def test_a_failed_closing_edit_harms_nothing(w):
    rid, mr, bot = _lead_world(w, brokers=(B1,), channel=True)
    w.renter.close_request(rid)
    bot.fail_edit = RuntimeError("message gone")
    w.broker(B2)
    rid2 = w.queue_renter(tg=RENTER_TG + 1)
    w.dispatch(bot)
    assert w.rr(rid)["status"] == "closed"
    assert B2 in w.queued_brokers(w.mr_of(rid2))


# =====================================================================================================
# 6. D10: the slot is taken at submit
# =====================================================================================================
def test_pin_opening_the_page_takes_no_slot(w):
    rid, mr = _d10(w)
    before = (w.slots(mr), w.slot_history(mr), w.q("SELECT * FROM match_waitlist"))
    body, code = _api().get_propose(B1, mr)
    assert code == 200 and body["has_slot"] is False
    assert (w.slots(mr), w.slot_history(mr), w.q("SELECT * FROM match_waitlist")) == before


def test_two_taps_open_then_send_saves_the_proposal(w):
    rid, mr = _d10(w)
    body, code = _api().get_propose(B1, mr)
    assert code == 200 and body.get("preselect_ids"), body.get("preselect_ids")
    res, code = _api().submit_propose(B1, mr, body["preselect_ids"])
    assert code == 200, res
    assert res["submitted_ids"] == [w.listings[B1]]
    rows = w.slots(mr)
    assert len(rows) == 1 and json.loads(rows[0]["listing_ids"]) == [w.listings[B1]]


def test_a_listing_that_does_not_fit_is_refused_and_takes_no_slot(w):
    rid, mr = _d10(w)
    dear = w.listing(B1, price=40_000_000)
    res, code = _send(w, B1, mr, [dear])
    assert code == 422 and res["error"] == "no_eligible", res
    assert w.slots(mr) == [] and w.slot_history(mr) == []


def test_another_brokers_listing_is_refused_and_takes_no_slot(w):
    rid, mr = _d10(w, brokers=(B1, B2))
    res, code = _send(w, B1, mr, [w.listings[B2]])
    assert code == 422, res
    assert w.slots(mr) == []


def test_a_stale_listing_is_refused_and_takes_no_slot(w):
    rid, mr = _d10(w)
    w.make_stale(w.listings[B1])
    res, code = _send(w, B1, mr)
    assert code == 422 and res["kind"] == "stale", res
    assert w.slots(mr) == []


def test_pin_a_broker_in_debt_is_refused_and_takes_no_slot(w):
    import db.deals
    rid, mr = _d10(w)
    # FEEBLOCK: the debt fact is DEBTGATE's overdue_fees (more than 7 days), not any unpaid deal.
    w.mp.setattr(db.deals, "overdue_fees", lambda *a, **k: {"count": 1, "total_vnd": 1, "oldest_overdue_days": 9,
                                                            "deal_ids": [1]})
    res, code = _send(w, B1, mr)
    assert code == 403 and res["kind"] == "debt", res
    assert w.slots(mr) == []


def test_pin_a_banned_broker_is_refused_and_takes_no_slot(w):
    import db.refresh
    rid, mr = _d10(w)
    w.mp.setattr(db.refresh, "get_refresh_cooldown", lambda *a, **k: w.clock.t + DAY)
    res, code = _send(w, B1, mr)
    assert code == 403 and res["kind"] == "banned", res
    assert w.slots(mr) == []


def test_a_failed_save_releases_the_slot_and_a_retry_works(w):
    import db
    rid, mr = _d10(w)
    tried = []

    def boom(*a, **k):
        tried.append(1)
        raise RuntimeError("disk")
    real = db.match.save_propose_response
    w.mp.setattr(db, "save_propose_response", boom)
    w.mp.setattr(db.match, "save_propose_response", boom)
    try:
        _send(w, B1, mr)
    except RuntimeError:
        pass
    assert len(tried) >= 1, "the save was never reached"
    assert w.slots(mr) == [], "the slot must be released"
    w.mp.setattr(db, "save_propose_response", real)
    w.mp.setattr(db.match, "save_propose_response", real)
    res, code = _send(w, B1, mr)
    assert code == 200, res


@pytest.mark.parametrize("cap", [5])  # LEADPRIO L6: fixed cap, the 3 and 10 cases are gone
def test_the_renter_cap_decides_who_gets_a_slot_and_one_more_is_told_full(w, cap):
    brokers = EXTRA[:cap + 1]
    rid, mr = _d10(w, cap=cap, brokers=brokers)
    for b in brokers[:-1]:
        res, code = _send(w, b, mr)
        assert code == 200, res
    last = brokers[-1]
    used = w.trial_used(last)
    res, code = _send(w, last, mr)
    assert code == 410 and res["error"] == "full" and res["kind"] == "full" and res["error_vi"], res
    assert len(w.slots(mr)) == cap
    assert last not in [r["responder_broker_id"] for r in w.slots(mr)]
    assert w.db.get_propose_response(mr, last) is None and w.trial_used(last) == used


def test_pin_sending_on_a_closed_request_takes_no_slot(w):
    rid, mr = _d10(w)
    w.match.close_match_request(mr, notify=False)
    res, code = _send(w, B1, mr)
    assert code == 410 and res["error"] == "closed", res
    assert w.slots(mr) == [] and w.slot_history(mr) == []


def test_pin_sending_on_an_expired_request_takes_no_slot(w):
    rid, mr = _d10(w)
    w.clock.advance(days=8)
    res, code = _send(w, B1, mr)
    assert code == 410 and res["error"] == "closed", res
    assert w.slots(mr) == [] and w.slot_history(mr) == []


def _race(w, brokers, fn):
    gate = threading.Barrier(len(brokers))

    def one(b):
        gate.wait()
        return fn(b)
    with ThreadPoolExecutor(len(brokers)) as pool:
        return list(pool.map(one, brokers))


@pytest.mark.parametrize("cap", [5])  # LEADPRIO L6: fixed cap, the 3 and 10 cases are gone
def test_racing_for_the_last_slot_has_exactly_one_winner(w, cap):
    takers, racers = EXTRA[:cap - 1], EXTRA[cap - 1:cap + 3]
    rid, mr = _d10(w, cap=cap, brokers=takers + racers)
    for b in takers:
        assert _send(w, b, mr)[1] == 200
    results = _race(w, racers, lambda b: _send(w, b, mr))
    codes = sorted(code for _, code in results)
    assert codes == [200] + [410] * (len(racers) - 1), results
    assert len(w.slots(mr)) == cap


def test_pin_the_race_harness_shows_one_winner_on_todays_hold_slot(w):
    """Proves _race really races: the shared write lock of hold_slot gives one held, the rest full."""
    # LEADPRIO L6 (owner 2/11): the cap is fixed at 5, so this runs on five slots instead of three.
    takers, racers = EXTRA[:4], EXTRA[4:8]
    rid, mr = _d10(w, brokers=takers + racers)
    for b in takers:
        assert w.match.hold_slot(mr, b)["kind"] == "held"
    kinds = sorted(r["kind"] for r in _race(w, racers, lambda b: w.match.hold_slot(mr, b)))
    assert kinds == ["full", "full", "full", "held"]


def test_a_full_request_does_not_open_the_form(w):
    # LEADPRIO L6 (owner 2/11): the cap is fixed at 5, so this runs on five slots instead of three.
    brokers = EXTRA[:6]
    rid, mr = _d10(w, brokers=brokers)
    for b in brokers[:5]:
        assert _send(w, b, mr)[1] == 200
    res, code = _api().get_propose(brokers[5], mr)
    assert code == 410 and res["error"] == "full" and res["kind"] == "full" and res["error_vi"], res


def test_a_full_refusal_comes_from_the_shared_rule(w):
    # LEADPRIO L6 (owner 2/11): the cap is fixed at 5, so this runs on five slots instead of three.
    brokers = EXTRA[:6]
    rid, mr = _d10(w, brokers=brokers)
    for b in brokers[:5]:
        assert _send(w, b, mr)[1] == 200
    # With the broker's real listing: the answer must not lean on what an empty list would do.
    refusal = w.match.propose_refusal(brokers[5], w.db.get_propose_request(mr), [w.listings[brokers[5]]])
    assert refusal and refusal["kind"] == "full" and refusal["text_vi"]


def test_a_renter_request_has_no_no_slot_refusal_in_the_shared_rule(w):
    rid, mr = _d10(w)
    assert w.match.propose_refusal(B1, w.db.get_propose_request(mr), [w.listings[B1]]) is None


def test_api_calls_the_shared_slot_function(w):
    need("db.match", "take_slot_on_submit")
    rid, mr = _d10(w)
    w.mp.setattr(w.match, "take_slot_on_submit", lambda *a, **k: {"kind": "full"})
    res, code = _send(w, B1, mr)
    assert code == 410 and res["kind"] == "full", res
    assert w.slots(mr) == []


def test_who_already_proposed_can_open_and_resend_on_a_full_request(w):
    # LEADPRIO L6 (owner 2/11): the cap is fixed at 5, so this runs on five slots instead of three.
    brokers = EXTRA[:5]
    rid, mr = _d10(w, brokers=brokers)
    for b in brokers:
        assert _send(w, b, mr)[1] == 200
    other = w.listing(brokers[0], price=13_000_000)
    body, code = _api().get_propose(brokers[0], mr)
    assert code == 200 and body["already_submitted"] == [w.listings[brokers[0]]]
    res, code = _send(w, brokers[0], mr, [other])
    assert code == 200, res
    row = [r for r in w.slots(mr) if r["responder_broker_id"] == brokers[0]][0]
    assert json.loads(row["listing_ids"]) == [other] and len(w.slots(mr)) == 5


def test_an_empty_slot_older_than_an_hour_can_still_send(w):
    rid, mr = _d10(w)
    assert w.match.hold_slot(mr, B1)["kind"] == "held"
    w.backdate_slot(mr, B1)
    res, code = _send(w, B1, mr)
    assert code == 200, res


def test_an_empty_old_slot_is_not_shown_as_expired_on_the_page(w):
    # ADDED by the gate: GET would otherwise paint "Hết giờ giữ chỗ" on a request that takes no hold.
    rid, mr = _d10(w)
    w.match.hold_slot(mr, B1)
    w.backdate_slot(mr, B1)
    body, code = _api().get_propose(B1, mr)
    assert code == 200 and body["slot_expired"] is False and body["request"]["expired"] is False


def test_a_released_slot_does_not_turn_into_slot_expired(w):
    rid, mr = _d10(w)
    w.match.hold_slot(mr, B1)
    assert w.db.release_empty_slot(mr, B1)
    res, code = _send(w, B1, mr)
    assert code == 200, res


def test_sending_never_touches_a_trial_use(w):
    w.broker(B1, trials_used=3)
    w.broker(B2, trials_used=1)
    rid, mr = w.renter_request()
    for b, used in ((B1, 3), (B2, 1)):
        assert _send(w, b, mr)[1] == 200
        assert w.trial_used(b) == used


def test_a_submit_time_proposal_reaches_the_renter_side_not_a_negative_chat(w):
    rid, mr = _d10(w)
    assert _send(w, B1, mr)[1] == 200
    bot = w.tick(w.bot())
    assert bot.bad_chat_ids() == []
    assert w.db.get_propose_response(mr, B1)


def test_pin_broker_request_still_refuses_without_a_hold(w):
    w.broker(REQ_OWNER, tier="premium")
    w.broker(B1)
    mr = w.real_request()
    res, code = _send(w, B1, mr)
    assert code == 403 and res["error"] == "no_slot", res
    assert w.slots(mr) == []


def test_pin_broker_request_hold_then_submit_still_works(w):
    w.broker(REQ_OWNER, tier="premium")
    w.broker(B1)
    mr = w.real_request()
    assert w.match.hold_slot(mr, B1)["kind"] == "held"
    res, code = _send(w, B1, mr)
    assert code == 200, res


def test_pin_broker_request_empty_slot_still_expires_after_an_hour(w):
    w.broker(REQ_OWNER, tier="premium")
    w.broker(B1)
    mr = w.real_request()
    w.match.hold_slot(mr, B1)
    w.backdate_slot(mr, B1)
    res, code = _send(w, B1, mr)
    assert code == 410 and res["error"] == "expired", res


# =====================================================================================================
# 7. Preselect and what GET /api/propose shows
# =====================================================================================================
def test_preselect_is_the_top_five_in_ranked_order(w):
    rid, mr = _d10(w)
    w.more_listings(B1, 6)
    body, code = _api().get_propose(B1, mr)
    ranked = [x["id"] for x in body["listings"]]
    assert code == 200 and len(ranked) == 7
    assert body.get("preselect_ids") == ranked[:5]
    assert body["hold_on_submit"] is True


def test_preselect_with_fewer_listings_takes_them_all(w):
    rid, mr = _d10(w)
    w.more_listings(B1, 1)
    body, _ = _api().get_propose(B1, mr)
    assert len(body.get("preselect_ids") or []) == 2


def test_preselect_leaves_out_a_stale_listing(w):
    rid, mr = _d10(w)
    fresh = w.more_listings(B1, 1)[0]
    w.make_stale(w.listings[B1])
    body, _ = _api().get_propose(B1, mr)
    assert body.get("preselect_ids") == [fresh]


def test_preselect_is_empty_once_the_broker_has_proposed(w):
    rid, mr = _d10(w)
    assert _send(w, B1, mr)[1] == 200
    body, code = _api().get_propose(B1, mr)
    assert code == 200 and body["preselect_ids"] == [] and body["hold_on_submit"] is True


def test_broker_request_page_has_no_preselect_and_no_hold_on_submit(w):
    w.broker(REQ_OWNER, tier="premium")
    w.broker(B1)
    mr = w.real_request()
    body, code = _api().get_propose(B1, mr)
    assert code == 200 and body.get("preselect_ids") == [] and body.get("hold_on_submit") is False


def test_the_propose_page_data_exposes_nobody(w):
    w.broker(B1)
    rid = w.queue_renter({"note": LEAK_NOTE})
    mr = w.bridge(rid)
    body, code = _api().get_propose(B1, mr)
    assert code == 200
    blob = json.dumps(body, ensure_ascii=False, default=str)
    for leak in (RENTER_NAME, RENTER_PHONE, ORIGINAL, rid, str(RENTER_TG), "renter-client", "R3 virtual"):
        assert leak not in blob, leak


# Static checks of the page source, by idea and whatever the quote style. They prove the code is there, not
# that the page behaves: the running page is checked by the closing gate's 390px screenshots. No browser here.
def _route_js():
    src = _src("webapp/static/v2/pages-more.js")
    return src.split("App.route('/xbroker/:id'")[1]


def test_page_has_a_title_for_the_full_refusal():
    table = re.search(r"REFUSAL_TITLE\s*=\s*\{(.*?)\}", _route_js(), re.S).group(1)
    assert re.search(r"(^|[\s,{])[\"'`]?full[\"'`]?\s*:", table), table


def test_page_applies_the_server_preselect_only_when_nothing_was_sent():
    js = _route_js()
    assert "preselect_ids" in js
    around = js[max(0, js.index("preselect_ids") - 200):js.index("preselect_ids") + 200]
    assert "sent" in around or "nSent" in around, around
    assert "sort(" not in around, "the server chooses, the page only applies"


def test_page_does_not_say_not_held_when_the_slot_is_taken_at_submit():
    js = _route_js()
    assert "hold_on_submit" in js, "the page must read hold_on_submit"
    for pill in re.finditer(r"pill\(\s*.?Chưa giữ chỗ", js):
        assert "hold_on_submit" in js[max(0, pill.start() - 200):pill.start()], "the pill must depend on it"


# =====================================================================================================
# 8. G7 parity, G3 pacing, G4 whole run
# =====================================================================================================
def test_same_summary_in_private_message_channel_and_page(w):
    rid, mr, bot = _lead_world(w, brokers=(B1,), channel=True)
    w.send_ticks(bot)
    summary = w.mr(mr)["requirements_summary"]
    body, code = _api().get_propose(B1, mr)
    assert summary and code == 200
    assert body["request"]["summary"] == summary
    assert summary in bot.to(B1)[0]["text"]
    assert summary in bot.posts()[0]["text"]


@pytest.fixture
def fast_disk(w, monkeypatch):
    """The 500-message pacing runs open ~6.000 short connections and commit ~2.500 times. On this disk each
    commit waits for an fsync (SQLite synchronous=FULL) and each new connection pays a first-touch cost of
    ~4 ms: together ~75% of the 80 s. The tests measure send timing on the fake clock, not durability, so the
    test runs (1) inside the product's own connection pool (db.core.reuse_connections, the one the bot runs
    with) and (2) with synchronous=OFF on the few connections that pool opens. Nothing in the product is
    touched and no assertion depends on either setting."""
    import sqlite3
    from db import core
    real = sqlite3.connect

    def connect(*a, **k):
        conn = real(*a, **k)
        conn.execute("PRAGMA synchronous=OFF")
        return conn
    monkeypatch.setattr(sqlite3, "connect", connect)
    with core.reuse_connections():
        yield


def _pace_run(w, tick, ticks=900):
    """Tick on the fake clock until the queue is empty."""
    for _ in range(ticks):
        run(tick())
        if not w.q("SELECT 1 FROM send_queue WHERE status='queued' LIMIT 1"):
            break
        w.clock.advance(0.25)


def _assert_paced(w, bot, uids):
    """Every send counts against the limit, a 429 included: Telegram counted that attempt too."""
    assert sorted(c for c, _ in bot.delivered) == sorted(uids), "each message arrives exactly once"
    times = sorted(t for _, t in bot.attempts)
    assert times
    start = 0
    for i, t in enumerate(times):
        while times[start] <= t - 1:
            start += 1
        assert i - start + 1 <= 25, (t, i - start + 1)
    assert not w.q("SELECT 1 FROM send_queue WHERE status!='sent'")


def _assert_one_per_chat_per_second(bot):
    by_chat = {}
    for chat, t in bot.attempts:
        by_chat.setdefault(chat, []).append(t)
    assert by_chat
    for chat, times in by_chat.items():
        times.sort()
        assert all(b - a >= 1 for a, b in zip(times, times[1:])), (chat, times)


def _fill_queue(w, n, kind="renter_lead"):
    from db import send_queue
    rid, mr = w.renter_request(tg=RENTER_TG + 77)      # a real open request: D12 drops an unknown one
    uids = list(range(3001, 3001 + n))
    for u in uids:
        send_queue.enqueue(kind, mr, u, {"request_id": mr, "text": "t"})
    return uids


def _fill_one_chat(w, kind="renter_lead"):
    """Four leads for one chat, two for another: four real requests, so the unique index allows it."""
    from db import send_queue
    chats = []
    for i in range(4):
        rid, mr = w.renter_request(tg=RENTER_TG + 80 + i)
        send_queue.enqueue(kind, mr, 3001, {"request_id": mr, "text": "t"})
        chats.append(3001)
        if i < 2:
            send_queue.enqueue(kind, mr, 3002, {"request_id": mr, "text": "t"})
            chats.append(3002)
    return chats


def _send_due_tick(w, bot):
    from db import send_queue

    async def send(chat_id, payload):
        await bot.send_message(chat_id=chat_id, text=payload["text"])
    return lambda: send_queue.send_due(send)


def test_pin_pacing_harness_on_the_cb2a_sender(w, fast_disk):
    """Proves the G3 measure on today's send_due, no 429."""
    uids = _fill_queue(w, 500)
    bot = w.bot()
    _pace_run(w, _send_due_tick(w, bot))
    _assert_paced(w, bot, uids)
    assert len(bot.calls) == 500


def test_pin_one_message_per_chat_per_second_on_the_cb2a_sender(w):
    chats = _fill_one_chat(w)
    bot = w.bot()
    _pace_run(w, _send_due_tick(w, bot))
    assert sorted(c for c, _ in bot.delivered) == sorted(chats)
    _assert_one_per_chat_per_second(bot)


def test_a_429_attempt_counts_against_the_limit_in_send_due(w, fast_disk):
    # Red today: send_due counts only rows it marked sent, so a 429 frees a place in the same second.
    uids = _fill_queue(w, 500)
    bot = w.bot()
    bot.retry_once = set(uids[::20])
    _pace_run(w, _send_due_tick(w, bot))
    _assert_paced(w, bot, uids)
    assert len(bot.calls) == 525


def test_500_messages_go_out_paced_through_429s_without_a_duplicate(w, fast_disk):
    tick = need("renter.feat_renter_dispatch", "send_tick")
    kind = need("db.renter_scan", "LEAD_KIND")
    uids = _fill_queue(w, 500, kind)
    bot = w.bot()
    bot.retry_once = set(uids[::20])
    ctx = make_ctx(bot)
    _pace_run(w, lambda: tick(ctx))
    _assert_paced(w, bot, uids)
    assert len(bot.calls) == 525


def test_many_messages_for_one_chat_go_one_per_second(w):
    tick = need("renter.feat_renter_dispatch", "send_tick")
    chats = _fill_one_chat(w, need("db.renter_scan", "LEAD_KIND"))
    bot = w.bot()
    ctx = make_ctx(bot)
    _pace_run(w, lambda: tick(ctx))
    assert sorted(c for c, _ in bot.delivered) == sorted(chats)
    _assert_one_per_chat_per_second(bot)


def test_no_message_ever_goes_to_a_negative_chat_in_a_whole_run(w):
    w.db.get_or_create_broker(-5555, "neg", "Neg")
    w.listings[-5555] = w.listing(-5555)
    rid, mr, bot = _lead_world(w, brokers=(B1, B2), channel=True)
    w.send_ticks(bot)
    assert _send(w, B1, mr)[1] == 200
    w.tick(bot)
    w.renter.close_request(rid)
    w.dispatch(bot)
    w.send_ticks(bot)
    assert bot.to(B1) and bot.posts()
    assert bot.bad_chat_ids() == []
    assert w.PH not in bot.chat_ids()


def test_every_broker_told_can_answer_with_what_the_page_offers(w):
    brokers = EXTRA[:5]
    rid, mr, _ = _lead_world(w, brokers=brokers)
    assert w.queued_brokers(mr) == brokers
    for b in brokers:
        body, code = _api().get_propose(b, mr)
        assert code == 200
        res, code = _api().submit_propose(b, mr, body["preselect_ids"])
        assert code == 200, res
