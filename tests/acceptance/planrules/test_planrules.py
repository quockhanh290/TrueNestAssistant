"""PLANRULES acceptance (round 0, written by the gate; rule R21: Codex must not edit it).

Spec: _task_planrules.md next to this file.  Owner decisions: memory project-tier-decisions-30-10,
project-plan-rules-decisions-29-10 (M3-M6; M2 is replaced), project-pilot-mode-21-10.
Meaning, not whole sentences (G10).  Bot and web enter through the real handlers (R7):
  bot = bot.on_callback / bot.on_text with fake Telegram objects (tests/acceptance/groupb harness);
  web = the real webapp/server.py Handler on 127.0.0.1 port 0 (demo auth).
Every test runs on a temporary SQLite file (Harness).  Never touches broker_bot.db, port 8765,
cloudflared or Telegram.  Copy this file to tests/acceptance/planrules/ before round 1.

Sections: A stored tiers and legacy mapping | B Free and Premium by feature (web) | C bot = web parity |
D Free send quota (10 per month, up to 5 listings each) | E pilot and 14-day personal trial | F M3-M6 |
G leftover Pro/Max words | H admin and requests | I guards that are green on main on purpose.
Round 0b (owner answers of 30/10 applied): whole 13-row table approved; Free sees the match list on bot and web
(push notice stays Premium); personal trial starts only by the broker's own Trial button (bot callback
premium:trial, web POST /api/premium/trial, one shared function); Free and Premium both send up to 5 listings (Free: 10 sends per month).
"""
import asyncio
import os
import pathlib
import re
import sqlite3
import sys
import tempfile
import time
from contextlib import closing

os.environ.setdefault("BOT_DB_PATH", os.path.join(tempfile.mkdtemp(prefix="planrules_"), "t.db"))

import pytest  # noqa: E402


def _find_root():
    here = pathlib.Path(__file__).resolve()
    for parent in here.parents:
        if (parent / "bot.py").exists() and (parent / "locations.py").exists():
            return parent
    raise RuntimeError("repo root not found")


ROOT = _find_root()
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests" / "acceptance" / "groupb"))
from gb_harness import Harness  # noqa: E402

import config  # noqa: E402
import db  # noqa: E402

FREE, PREM, LEG_PRO, LEG_MAX, EXP_MAX = 8801, 8802, 8803, 8804, 8805
ADMIN = 9990
PRO_MAX = re.compile(r"\b(Pro|Max|PRO|MAX)\b")


# --------------------------------------------------------------------------- helpers
@pytest.fixture
def h(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "WEBAPP_URL", "https://mini.example")
    harness = Harness(monkeypatch, tmp_path)
    yield harness
    harness.close()


def sql(h, query, args=()):
    with closing(sqlite3.connect(h.db_path)) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(query, args).fetchall()
        conn.commit()
        return [dict(r) for r in rows]


def stored(h, uid, tier, days=30):
    """Write the stored tier straight into the table (the legacy values pro/max must stay writable here)."""
    h.broker(uid, tier="free")
    exp = None if tier == "free" else time.time() + days * 86400
    sql(h, "UPDATE brokers SET tier = ?, tier_expires_at = ? WHERE user_id = ?", (tier, exp, uid))
    return uid


def stored_expired(h, uid, tier, days_ago=1):
    h.broker(uid, tier="free")
    sql(h, "UPDATE brokers SET tier = ?, tier_expires_at = ? WHERE user_id = ?",
        (tier, time.time() - days_ago * 86400, uid))
    return uid


def trial_until(h, uid, ends_at):
    """Personal 14-day trial storage pinned by the spec: brokers.trial_ends_at (REAL, epoch seconds)."""
    cols = {r["name"] for r in sql(h, "PRAGMA table_info(brokers)")}
    if "trial_ends_at" not in cols:
        sql(h, "ALTER TABLE brokers ADD COLUMN trial_ends_at REAL")
    sql(h, "UPDATE brokers SET trial_ends_at = ? WHERE user_id = ?", (ends_at, uid))


def pilot_on(h, monkeypatch):
    from db import gate
    monkeypatch.setattr(config, "ADMIN_TELEGRAM_ID", ADMIN)
    res = gate.set_pilot_mode(ADMIN, True)
    assert res["kind"] == "ok", res


def pilot_off(h):
    from db import gate
    assert gate.set_pilot_mode(ADMIN, False)["kind"] == "ok"


def texts(entries):
    return [e.get("text") or "" for e in entries]


def gated_bot(entries):
    """A tier prompt reached the broker: the shared gate text starts with the lock sign."""
    return any("🔒" in t for t in texts(entries))


def tap_safe(h, uid, data):
    try:
        return h.tap(uid, data), None
    except Exception as exc:                      # a flow that starts after the gate may need data we do not set up
        return [], exc


def web_gated(code, body):
    return code in (402, 403) and isinstance(body, dict) and body.get("error") == "tier_required"


def web_ok(code):
    return code in (200, 201)


def web_viewings_open(h, uid):
    code, body = h.web("GET", "/api/viewings", uid=uid)
    assert code in (200, 402, 403), (code, body)
    return not web_gated(code, body)


def web_deals_open(h, uid):
    code, body = h.web("GET", "/api/deals", uid=uid)
    assert code in (200, 402, 403), (code, body)
    return not web_gated(code, body)


def bot_viewings_open(h, uid):
    out, _ = tap_safe(h, uid, "menu:viewings")
    return not gated_bot(out)


def bot_deals_open(h, uid):
    out, _ = tap_safe(h, uid, "menu:deals")
    return not gated_bot(out)


def vn_month_start_ts():
    from db import vntime
    ms = vntime.now().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    return vntime.to_ts(ms)


def make_share(h, uid, lid, created_at=None, client_id=None):
    from db import share
    token = share.create_share_page(uid, [lid], client_id=client_id)
    if created_at is not None:
        sql(h, "UPDATE share_pages SET created_at = ? WHERE token = ?", (created_at, token))
    return token


def share_count(h, uid):
    return sql(h, "SELECT COUNT(*) AS n FROM share_pages WHERE broker_id = ?", (uid,))[0]["n"]


def web_share(h, uid, ids, client_id=None):
    body = {"listing_ids": ids}
    if client_id:
        body["client_id"] = client_id
    return h.web("POST", "/api/share", body, uid=uid)


def setup_sender(h, uid, tier="free"):
    if tier is not None:
        stored(h, uid, tier)
    lid = h.listing(uid=uid)
    cid = h.client(uid=uid)
    return lid, cid


def prefill_month(h, uid, lid, n):
    ms = vn_month_start_ts()
    for _ in range(n):
        make_share(h, uid, lid, created_at=max(ms + 5, time.time() - 5))


def cb_list(out):
    return [b.callback_data for e in out for row in (getattr(e.get("markup"), "inline_keyboard", None) or [])
            for b in row if b.callback_data]


def bot_drive(h, uid, start, prefs):
    """Follow the real buttons of a bot flow: tap START, then at each screen the LAST button that starts
    with the first matching prefix, until nothing matches.  Returns the last screen."""
    out = h.tap(uid, start)
    for _ in range(9):
        calls = cb_list(out)
        pick = None
        for p in prefs:
            hit = [c for c in calls if c.startswith(p)]
            if hit:
                pick = hit[-1]
                break
        if not pick:
            break
        out = h.tap(uid, pick)
    return out


def count_rows(h, table):
    return sql(h, f"SELECT COUNT(*) AS n FROM {table}")[0]["n"]


def ints_in(text):
    return {int(x) for x in re.findall(r"(?<![\d.,])\d+(?![\d.,]\d)", text or "")}


# =========================================================================== A. stored tiers
@pytest.mark.parametrize("legacy", ["pro", "max"])
def test_a1_legacy_pro_and_max_are_premium_now(h, legacy):
    from db import gate
    stored(h, LEG_PRO, legacy)
    assert gate.effective_tier(LEG_PRO) == "premium"
    assert gate.real_tier(LEG_PRO) == "premium"


def test_a2_stored_premium_is_premium_and_free_stays_free(h):
    from db import gate
    stored(h, PREM, "premium")
    h.broker(FREE, tier="free")
    assert gate.effective_tier(PREM) == "premium"
    assert gate.effective_tier(FREE) == "free"


@pytest.mark.parametrize("old", ["pro", "max", "premium"])
def test_a3_expired_paid_tier_reads_as_free_and_keeps_the_row(h, old):
    from db import gate
    stored_expired(h, EXP_MAX, old)
    assert gate.effective_tier(EXP_MAX) == "free"
    assert sql(h, "SELECT tier FROM brokers WHERE user_id = ?", (EXP_MAX,))[0]["tier"] == old


def test_a4_reading_a_legacy_row_never_rewrites_it(h):
    """Spec section 5: no data fix in this lane.  Reads (bot + web) leave pro/max in the table."""
    stored(h, LEG_PRO, "pro")
    stored(h, LEG_MAX, "max")
    for uid in (LEG_PRO, LEG_MAX):
        h.web("GET", "/api/premium/status", uid=uid)
        h.web("GET", "/api/viewings", uid=uid)
        h.tap(uid, "menu:viewings")
        db.gate.effective_tier(uid)
    assert sql(h, "SELECT tier FROM brokers WHERE user_id = ?", (LEG_PRO,))[0]["tier"] == "pro"
    assert sql(h, "SELECT tier FROM brokers WHERE user_id = ?", (LEG_MAX,))[0]["tier"] == "max"


def test_a5_plan_cards_are_free_and_premium_at_149k(h):
    stored(h, FREE, "free")
    code, body = h.web("GET", "/api/premium/status", uid=FREE)
    assert code == 200, body
    plans = body["plans"]
    assert [p["tier"] for p in plans] == ["free", "premium"], plans
    assert plans[1]["price_vnd"] == 149000
    assert plans[0]["price_vnd"] == 0
    assert "thống kê" not in " ".join(plans[1]["benefits_vi"]).lower(), plans[1]     # coordinator: stats line dropped
    from db import gate
    assert "analytics" not in gate.FEATURE_TIER


def test_a6_status_reports_premium_for_legacy_max_and_no_max_label(h):
    stored(h, LEG_MAX, "max")
    code, body = h.web("GET", "/api/premium/status", uid=LEG_MAX)
    assert code == 200 and body["tier"] == "premium", body
    assert not PRO_MAX.search(" ".join(str(v) for p in body["plans"] for v in p.get("benefits_vi", [])))


# =========================================================================== B. Free vs Premium (web)
def test_b1_free_sees_the_viewing_list_and_the_deal_screen(h):
    stored(h, FREE, "free")
    assert web_viewings_open(h, FREE), "Free must open the viewing list (proposal table: Tạo và xem)"
    assert web_deals_open(h, FREE), "Free must open deals/commission (proposal table: Có)"


@pytest.mark.parametrize("who", ["premium", "pro", "max"])
def test_b1b_every_paid_value_opens_viewings_and_deals(h, who):
    stored(h, PREM, who)
    assert web_viewings_open(h, PREM)
    assert web_deals_open(h, PREM)


def test_b2_free_may_use_builtin_templates_but_not_create_new_ones(h):
    stored(h, FREE, "free")
    code, body = h.web("GET", "/api/templates", uid=FREE)
    assert code == 200, body
    code, body = h.web("POST", "/api/templates", {"name": "Mau A", "content": "Chao anh, em gui can nay nhe"}, uid=FREE)
    assert web_gated(code, body), (code, body)       # M1 measured: 201 on main (no gate at all)
    assert sql(h, "SELECT COUNT(*) AS n FROM templates WHERE broker_id = ?", (FREE,))[0]["n"] == 0


def test_b2b_premium_creates_templates(h):
    stored(h, PREM, "premium")
    code, body = h.web("POST", "/api/templates", {"name": "Mau A", "content": "Chao anh, em gui can nay nhe"}, uid=PREM)
    assert web_ok(code), (code, body)


def test_b3_free_has_the_stale_listing_suggestion_and_viewings_work_for_the_trial_flow(h):
    """Decision 30/10: Free keeps the stale-listing refresh suggestion (bot callback rf:)."""
    stored(h, FREE, "free")
    lid = h.listing(uid=FREE)
    h.set_confirmed(lid, 40)                                        # old enough to be a stale suggestion
    out = h.tap(FREE, f"rf:{lid}")                                  # no swallowing: an exception fails the test
    assert out, "the refresh screen did not open"
    assert not gated_bot(out), texts(out)
    assert any(t.strip() for t in texts(out)), "empty screen"


def test_b4_premium_only_features_stay_closed_for_free_in_the_bot(h):
    """Natural-language search, multi-language posts, posting a client request: Premium."""
    stored(h, FREE, "free")
    lid = h.listing(uid=FREE)
    cid = h.client(uid=FREE)
    out = h.text(FREE, "tìm tin 2PN Sơn Trà dưới 12 triệu")
    assert gated_bot(out), texts(out)
    out, _ = tap_safe(h, FREE, f"writelang:{lid}:ko")
    assert gated_bot(out), texts(out)
    out, _ = tap_safe(h, FREE, f"client:broadcast:{cid}")
    assert gated_bot(out), texts(out)


@pytest.mark.parametrize("who", ["premium", "pro", "max"])
def test_b5_all_paid_values_open_the_premium_features_in_the_bot(h, who):
    stored(h, PREM, who)
    lid = h.listing(uid=PREM)
    cid = h.client(uid=PREM)
    out = h.text(PREM, "tìm tin 2PN Sơn Trà dưới 12 triệu")
    assert not gated_bot(out), texts(out)
    out, _ = tap_safe(h, PREM, f"writelang:{lid}:ko")
    assert not gated_bot(out), texts(out)
    out, _ = tap_safe(h, PREM, f"client:broadcast:{cid}")
    assert not gated_bot(out), texts(out)             # on main: Pro is gated (broadcast needs max)


def test_b6a_free_sees_the_match_list_on_web_and_the_push_notice_stays_premium(h):
    stored(h, FREE, "free")
    h.listing(uid=FREE)
    cid = h.client(uid=FREE)
    code, body = h.web("GET", f"/api/client/{cid}/matches", uid=FREE)
    assert code == 200, (code, body)                               # main: 403 tier_required
    assert db.gate.feature_refusal(FREE, "auto_match") is None
    # the instant "new matching listing" notice is its own Premium key (pinned name: match_notice)
    stored(h, PREM, "premium")
    assert db.gate.feature_refusal(FREE, "match_notice") is not None
    assert db.gate.feature_refusal(PREM, "match_notice") is None


def test_b6b_bot_match_list_for_free_is_the_same_list_premium_gets(h):
    stored(h, FREE, "free")
    for _ in range(2):
        h.listing(uid=FREE)
    cid = h.client(uid=FREE)

    free_out, exc = tap_safe(h, FREE, f"client:match:{cid}")
    assert exc is None, exc
    stored(h, FREE, "pro")                                          # a paid value main already understands
    prem_out, exc = tap_safe(h, FREE, f"client:match:{cid}")
    assert exc is None, exc
    assert "Em tìm được" in " ".join(texts(prem_out)), texts(prem_out)     # setup: the computed list exists
    assert "Em tìm được" in " ".join(texts(free_out)), texts(free_out)     # main: Free gets the manual picker
    assert "Gói Pro" not in " ".join(texts(free_out))


def test_b6_premium_auto_match_is_open_for_legacy_pro_and_max_alike(h):
    for uid, who in ((LEG_PRO, "pro"), (LEG_MAX, "max"), (PREM, "premium")):
        stored(h, uid, who)
        h.listing(uid=uid)
        cid = h.client(uid=uid)
        code, body = h.web("GET", f"/api/client/{cid}/matches", uid=uid)
        assert code == 200, (who, code, body)
    # one answer for the three stored values
    assert db.gate.feature_refusal(LEG_PRO, "auto_match") is None
    assert db.gate.feature_refusal(PREM, "auto_match") is None
    assert db.gate.feature_refusal(LEG_MAX, "broadcast") is None


# =========================================================================== C. bot = web parity
STATES = ["free", "premium", "legacy_pro", "legacy_max", "expired_max", "pilot_free", "trial_active", "trial_ended"]


def build_state(h, monkeypatch, state, uid):
    if state == "free":
        stored(h, uid, "free")
    elif state == "premium":
        stored(h, uid, "premium")
    elif state == "legacy_pro":
        stored(h, uid, "pro")
    elif state == "legacy_max":
        stored(h, uid, "max")
    elif state == "expired_max":
        stored_expired(h, uid, "max")
    elif state == "pilot_free":
        stored(h, uid, "free")
        pilot_on(h, monkeypatch)
    elif state == "trial_active":
        stored(h, uid, "free")
        trial_until(h, uid, time.time() + 5 * 86400)
    elif state == "trial_ended":
        stored(h, uid, "free")
        trial_until(h, uid, time.time() - 86400)


@pytest.mark.parametrize("state", STATES)
def test_c1_viewing_list_bot_equals_web(h, monkeypatch, state):
    build_state(h, monkeypatch, state, FREE)
    assert web_viewings_open(h, FREE) is True, state                # every state sees the viewing list
    assert bot_viewings_open(h, FREE) is True, state


@pytest.mark.parametrize("state", STATES)
def test_c1b_deals_bot_equals_web(h, monkeypatch, state):
    build_state(h, monkeypatch, state, FREE)
    assert web_deals_open(h, FREE) is True, state                   # every state sees the deal screen
    assert bot_deals_open(h, FREE) is True, state


EXPECT_PREMIUM_NOW = {"free": False, "premium": True, "legacy_pro": True, "legacy_max": True,
                      "expired_max": False, "pilot_free": True, "trial_active": True, "trial_ended": False}


@pytest.mark.parametrize("state", STATES)
def test_c2_premium_only_feature_follows_the_same_answer_in_bot_and_web(h, monkeypatch, state):
    """Creating a template is Premium (web); natural-language search is Premium (bot).  Both must follow
    the one shared gate: the same state gives the same answer on both sides and equals the expected one."""
    build_state(h, monkeypatch, state, FREE)
    code, body = h.web("POST", "/api/templates", {"name": "Mau A", "content": "Chao anh, em gui can nay nhe"}, uid=FREE)
    web_open = not web_gated(code, body)
    out = h.text(FREE, "tìm tin 2PN Sơn Trà dưới 12 triệu")
    bot_open = not gated_bot(out)
    assert web_open == bot_open == EXPECT_PREMIUM_NOW[state], (state, code, body, texts(out))


# =========================================================================== D. Free send quota
def test_d1_free_sends_ten_then_the_eleventh_is_refused_on_web(h):
    lid, cid = setup_sender(h, FREE, "free")
    prefill_month(h, FREE, lid, 9)
    code, body = web_share(h, FREE, [lid], cid)                    # the 10th
    assert code == 200, (code, body)
    assert share_count(h, FREE) == 10
    code, body = web_share(h, FREE, [lid], cid)                    # the 11th
    assert code == 402 and body.get("error") == "send_quota_exhausted", (code, body)
    assert share_count(h, FREE) == 10                              # nothing was created
    assert not PRO_MAX.search(body.get("error_vi", "")), body
    assert "10" in body.get("error_vi", ""), body


def test_d2_free_sends_up_to_five_listings_in_one_send(h):
    stored(h, FREE, "free")
    cid = h.client(uid=FREE)
    ids = [h.listing(uid=FREE) for _ in range(6)]
    code, body = web_share(h, FREE, ids[:5], cid)
    assert code == 200, (code, body)                               # main: tier_required
    code, body = web_share(h, FREE, ids[:6], cid)
    assert code == 400 and body.get("error") == "too_many", (code, body)


def test_d3_free_one_listing_is_not_tier_blocked_any_more(h):
    lid, cid = setup_sender(h, FREE, "free")
    code, body = web_share(h, FREE, [lid], cid)
    assert code == 200, (code, body)                               # main: 402 tier_required
    code, body = h.web("GET", "/api/send/clients", uid=FREE)
    assert code == 200, (code, body)
    code, body = h.web("GET", "/api/send/listings", uid=FREE)
    assert code == 200, (code, body)


def test_d4_the_month_is_the_vietnam_calendar_month(h):
    lid, cid = setup_sender(h, FREE, "free")
    ms = vn_month_start_ts()
    for _ in range(10):                                            # ten sends in the LAST second of last month
        make_share(h, FREE, lid, created_at=ms - 1)
    code, body = web_share(h, FREE, [lid], cid)
    assert code == 200, (code, body)                               # last month does not count
    for _ in range(9):                                             # nine more this month: ten in total now
        make_share(h, FREE, lid, created_at=ms + 1)
    code, body = web_share(h, FREE, [lid], cid)
    assert code == 402 and body.get("error") == "send_quota_exhausted", (code, body)


def test_d5_other_brokers_sends_do_not_count(h):
    lid, cid = setup_sender(h, FREE, "free")
    lid2, _ = setup_sender(h, PREM, "free")
    prefill_month(h, PREM, lid2, 10)
    code, body = web_share(h, FREE, [lid], cid)
    assert code == 200, (code, body)


@pytest.mark.parametrize("who", ["premium", "pro", "max"])
def test_d6_premium_has_no_monthly_limit(h, who):
    lid, cid = setup_sender(h, PREM, who)
    prefill_month(h, PREM, lid, 12)
    code, body = web_share(h, PREM, [lid], cid)
    assert code == 200, (code, body)


def test_d7_bot_start_refuses_the_eleventh_and_does_not_open_the_picker(h):
    lid, cid = setup_sender(h, FREE, "free")
    prefill_month(h, FREE, lid, 10)
    out, exc = tap_safe(h, FREE, f"send2client:start:{cid}")
    assert exc is None, exc
    shown = [t for t in texts(out) if t]
    assert shown, "the bot said nothing"
    assert not gated_bot(out), shown                                 # a quota answer, not the plan-locked screen
    assert any(10 in ints_in(t) for t in shown), shown               # the monthly limit, as a number
    assert not any(PRO_MAX.search(t) for t in shown), shown
    kb = [b.callback_data for e in out for b in (getattr(e.get("markup"), "inline_keyboard", None) or [[]])[0:0] or []]
    labels = [getattr(b, "callback_data", "") or "" for e in out
              for row in (getattr(e.get("markup"), "inline_keyboard", None) or []) for b in row]
    assert not any(c.startswith("send2client:toggle") for c in labels), labels


def test_d8_bot_start_opens_for_free_with_quota_left(h):
    lid, cid = setup_sender(h, FREE, "free")
    prefill_month(h, FREE, lid, 3)
    out, exc = tap_safe(h, FREE, f"send2client:start:{cid}")
    assert exc is None, exc
    assert not gated_bot(out), texts(out)
    labels = [getattr(b, "callback_data", "") or "" for e in out
              for row in (getattr(e.get("markup"), "inline_keyboard", None) or []) for b in row]
    assert any(c.startswith("send2client:toggle") for c in labels), labels


def test_d9_quota_answer_is_the_same_in_bot_and_web_at_every_count(h):
    lid, cid = setup_sender(h, FREE, "free")
    for already in (9, 10):
        sql(h, "DELETE FROM share_pages WHERE broker_id = ?", (FREE,))
        prefill_month(h, FREE, lid, already)
        out, exc = tap_safe(h, FREE, f"send2client:start:{cid}")
        assert exc is None, exc
        labels = [getattr(b, "callback_data", "") or "" for e in out
                  for row in (getattr(e.get("markup"), "inline_keyboard", None) or []) for b in row]
        bot_open = any(c.startswith("send2client:toggle") for c in labels)
        code, body = web_share(h, FREE, [lid], cid)
        web_open = code == 200
        assert bot_open == web_open == (already < 10), (already, bot_open, code, body)
        if web_open:
            assert share_count(h, FREE) == already + 1


def test_d10_a_reused_session_page_is_not_a_second_send(h):
    """prepare_send reuses a usable session token (db/send_rules.py:255): re-previewing must not burn quota."""
    lid, cid = setup_sender(h, FREE, "free")
    code, body = web_share(h, FREE, [lid], cid)
    assert code == 200, (code, body)
    token = body.get("token") or (body.get("url") or "").rstrip("/").rsplit("/", 1)[-1]
    assert token
    before = share_count(h, FREE)
    code, body = h.web("POST", "/api/share", {"listing_ids": [lid], "client_id": cid, "session_token": token}, uid=FREE)
    assert code == 200, (code, body)
    assert share_count(h, FREE) == before


# =========================================================================== E. pilot and personal trial
def test_e1_global_pilot_still_lifts_free_to_premium_and_ends_back_to_free(h, monkeypatch):
    from db import gate
    stored(h, FREE, "free")
    pilot_on(h, monkeypatch)
    assert gate.effective_tier(FREE) == "premium"
    assert gate.real_tier(FREE) == "free"
    pilot_off(h)
    assert gate.effective_tier(FREE) == "free"


def test_e2_pilot_opens_posting_a_client_request_too_M4(h, monkeypatch):
    stored(h, FREE, "free")
    cid = h.client(uid=FREE)
    pilot_on(h, monkeypatch)
    out, _ = tap_safe(h, FREE, f"client:broadcast:{cid}")
    assert not gated_bot(out), texts(out)


def test_e3_personal_trial_is_premium_until_it_ends_then_free_with_data_kept(h):
    from db import gate
    stored(h, FREE, "free")
    lid = h.listing(uid=FREE)
    cid = h.client(uid=FREE)
    trial_until(h, FREE, time.time() + 3 * 86400)
    assert gate.effective_tier(FREE) == "premium"
    assert gate.real_tier(FREE) == "free"
    trial_until(h, FREE, time.time() - 60)
    assert gate.effective_tier(FREE) == "free"
    assert db.get_listing(lid) is not None and db.get_client(cid, broker_id=FREE) is not None


def test_e4_trial_boundary_is_exact(h):
    from db import gate
    stored(h, FREE, "free")
    trial_until(h, FREE, time.time() + 30)
    assert gate.effective_tier(FREE) == "premium"
    trial_until(h, FREE, time.time() - 1)
    assert gate.effective_tier(FREE) == "free"


def test_e5_trial_does_not_lower_a_paid_account_and_pilot_still_wins_after_trial_end(h, monkeypatch):
    from db import gate
    stored(h, PREM, "premium")
    trial_until(h, PREM, time.time() - 86400)
    assert gate.effective_tier(PREM) == "premium"
    stored(h, FREE, "free")
    trial_until(h, FREE, time.time() - 86400)
    pilot_on(h, monkeypatch)
    assert gate.effective_tier(FREE) == "premium"


def test_e6_after_the_trial_free_keeps_the_monthly_send_quota_not_a_hard_lock(h):
    lid, cid = setup_sender(h, FREE, "free")
    trial_until(h, FREE, time.time() - 86400)
    code, body = web_share(h, FREE, [lid], cid)
    assert code == 200, (code, body)


def test_e7_during_the_trial_sending_has_no_monthly_limit(h):
    lid, cid = setup_sender(h, FREE, "free")
    trial_until(h, FREE, time.time() + 86400)
    prefill_month(h, FREE, lid, 12)
    code, body = web_share(h, FREE, [lid], cid)
    assert code == 200, (code, body)


# =========================================================================== F. M3 - M6
@pytest.mark.parametrize("who", ["premium", "pro", "max"])
def test_f1_m3_premium_receives_leads_without_a_count(h, who):
    from db import matching
    stored(h, PREM, who)
    assert matching.receiver_may_get_lead(PREM) == (True, None)


def test_f2_m3_free_receives_while_trial_uses_remain_and_stops_at_zero(h):
    from db import matching
    stored(h, FREE, "free")
    assert matching.receiver_may_get_lead(FREE) == (True, 3)
    for _ in range(3):
        ok, _used = db.consume_trial(FREE, "xbroker_match")
        assert ok
    assert matching.receiver_may_get_lead(FREE) == (False, 0)


def test_f3_m3_free_trial_count_is_the_same_on_web(h):
    stored(h, FREE, "free")
    code, body = h.web("GET", "/api/trial/xbroker_match", uid=FREE)
    assert code == 200 and body["remaining"] == 3 and body["allowed"] is True, body
    stored(h, PREM, "premium")
    code, body = h.web("GET", "/api/trial/xbroker_match", uid=PREM)
    assert code == 200 and body["remaining"] == -1, body          # main: Premium not in TIER_ORDER -> 3


def test_f4_m3_pilot_gives_free_unlimited_leads(h, monkeypatch):
    from db import matching
    stored(h, FREE, "free")
    pilot_on(h, monkeypatch)
    for _ in range(3):
        db.consume_trial(FREE, "xbroker_match")
    allowed, remaining = db.check_trial(FREE, "xbroker_match")
    assert allowed and remaining == -1


def test_f5_m5_free_that_never_used_the_pilot_can_open_deals_anyway(h):
    stored(h, FREE, "free")
    assert db.gate.feature_refusal(FREE, "commission") is None
    assert db.gate.feature_refusal(FREE, "commission", readonly=True) is None


def test_f6_m6_hourly_cap_message_names_the_number_and_never_a_plan(h):
    from db import listing_rules
    stored(h, FREE, "free")
    for _ in range(10):
        h.listing(uid=FREE)
    refusal = listing_rules.listing_create_gate(FREE, source="web")
    assert refusal and refusal["kind"] == "rate_limited", refusal
    assert "10" in refusal["text_vi"] and not PRO_MAX.search(refusal["text_vi"]), refusal


def test_f7_m6_premium_has_one_hourly_cap_for_pro_max_and_premium(h):
    from db import listing_rules
    caps = {}
    for uid, who in ((LEG_PRO, "pro"), (LEG_MAX, "max"), (PREM, "premium")):
        stored(h, uid, who)
        # the limit is what the shared gate reports when the broker is exactly at it
        for limit in range(10, 61):
            while db.count_recent_listings(uid, hours=1) < limit:
                h.listing(uid=uid)
            refusal = listing_rules.listing_create_gate(uid, source="web")
            if refusal and refusal.get("kind") == "rate_limited":
                caps[who] = refusal["limit"]
                break
    assert len(caps) == 3 and len(set(caps.values())) == 1, caps
    assert set(caps.values()) == {30}, caps                        # coordinator OQ-6: Premium 30 per hour


def test_f8_m6_free_card_keeps_the_unlimited_wording_but_names_no_old_plan(h):
    stored(h, FREE, "free")
    code, body = h.web("GET", "/api/premium/status", uid=FREE)
    free_card = next(p for p in body["plans"] if p["tier"] == "free")
    benefits = " ".join(free_card["benefits_vi"]).lower()
    assert "không giới hạn" in benefits, free_card
    assert not PRO_MAX.search(" ".join(free_card["benefits_vi"]))


# =========================================================================== G. leftover Pro / Max words
def _all_user_texts(h):
    """Texts a broker can read on the plan paths, collected through the real handlers."""
    bag = []
    stored(h, FREE, "free")
    lid = h.listing(uid=FREE)
    cid = h.client(uid=FREE)
    for data in ("menu:premium", "premium:plans", "menu:viewings", "menu:deals", f"client:broadcast:{cid}",
                 f"writelang:{lid}:ko", "premium:want:premium"):
        out, _ = tap_safe(h, FREE, data)
        bag += [("bot " + data, t) for t in texts(out)]
        for e in out:
            for row in (getattr(e.get("markup"), "inline_keyboard", None) or []):
                bag += [("bot button " + data, getattr(b, "text", "") or "") for b in row]
    bag += [("bot natural search", t) for t in texts(h.text(FREE, "tìm tin 2PN Sơn Trà dưới 12 triệu"))]
    for method, path, body in (("GET", "/api/premium/status", None), ("GET", "/api/viewings", None),
                               ("GET", "/api/deals", None), ("GET", "/api/send/clients", None),
                               ("POST", "/api/templates", {"name": "Mau A", "content": "Chao anh, em gui nay nhe"}),
                               ("GET", "/api/xbroker", None), ("GET", "/api/trial/xbroker_match", None)):
        code, resp = h.web(method, path, body, uid=FREE)
        bag.append((f"web {method} {path} {code}", repr(resp) if not isinstance(resp, str) else resp))
    return bag


def test_g1_no_pro_or_max_word_in_any_text_a_free_broker_can_read(h):
    hits = [(where, t[:90]) for where, t in _all_user_texts(h) if PRO_MAX.search(t)]
    assert not hits, hits


def test_g3_expiry_notice_goes_to_expired_premium_pro_and_max_alike_without_old_names(h):
    import feat_reminders
    from db import vntime

    class RS:
        def __init__(self):
            self.sent = []

        async def send(self, kind, broker_id, keys, text, markup=None, pref=None, now=None):
            self.sent.append((kind, broker_id, text))

    for uid, who in ((PREM, "premium"), (LEG_PRO, "pro"), (LEG_MAX, "max")):
        stored_expired(h, uid, who, days_ago=1)
    rs = RS()
    asyncio.run(feat_reminders.premium_expiry(rs, vntime.now()))
    got = {b for _k, b, _t in rs.sent}
    assert got == {PREM, LEG_PRO, LEG_MAX}, got                    # main: only tier pro is found
    assert not any(PRO_MAX.search(t) for _k, _b, t in rs.sent), rs.sent


SOURCE_FILES = ["webapp/share.py", "feat_premium.py", "db/brokers.py", "webapp/api.py", "feat_match.py",
                "feat_clients.py", "webapp/static/v2/pages-more.js", "webapp/static/v2/pages-lists.js",
                "feat_stale.py", "feat_referral.py", "db/referral.py", "utils.py", "feat_payment.py",
                "db/premium.py", "bot.py", "write_core.py", "webapp/static/v2/pages-hub.js",
                "webapp/static/v2/ui2.js", "webapp/static/v2/pages-listings.js", "feat_notify.py",
                "db/gate.py", "db/match.py", "webapp/api_clients_deals.py", "feat_reminders.py", "hints.py"]
_LIT = re.compile(r"""(["'`])((?:(?!\1).)*)\1""")


def lint_pro_max(rel, source):
    """Quoted strings and ONE-LINE docstrings are scanned; only the body lines of a multi-line docstring
    and comment lines are skipped.  The font name Be Vietnam Pro is not a plan name."""
    hits = []
    in_doc = False
    for no, line in enumerate(source.splitlines(), 1):
        stripped = line.strip()
        if stripped.count('"""') % 2 == 1:
            in_doc = not in_doc
            continue
        if in_doc or stripped.startswith(("#", "//", "*", "/*")):
            continue
        for m in _LIT.finditer(line):
            lit = m.group(2).replace("Be Vietnam Pro", "")
            if PRO_MAX.search(lit):
                hits.append(f"{rel}:{no}: {lit[:70]}")
                break
    return hits


def test_g4_lint_no_pro_or_max_inside_a_string_literal_of_the_plan_files():
    """Lint (complement of g1-g3, not a behaviour test) over the plan files, hints.py included."""
    hits = []
    for rel in SOURCE_FILES:
        hits += lint_pro_max(rel, (ROOT / rel).read_text(encoding="utf-8", errors="replace"))
    assert not hits, f"{len(hits)} leftover:\n" + "\n".join(hits[:40])


def test_g4b_the_lint_itself_flags_a_one_line_docstring_and_skips_a_multiline_body():
    one = 'def f():\n    """Mo khoa goi Pro cho moi gioi."""\n    return 1\n'
    assert lint_pro_max("x.py", one), "a one-line docstring with a plan name must be flagged"
    many = 'def f():\n    """Intro\n    goi Max cu nam trong than\n    """\n    return 1\n'
    assert not lint_pro_max("x.py", many), "the body of a multi-line docstring is not scanned"
    assert not lint_pro_max("x.py", 'font = "Be Vietnam Pro"\n')


# =========================================================================== H. admin and requests
def test_h1_admin_test_tier_accepts_premium(h, monkeypatch):
    monkeypatch.setattr(config, "ADMIN_TELEGRAM_ID", ADMIN)
    h.broker(ADMIN, tier="free")
    code, body = h.web("PUT", "/api/admin/test-tier", {"tier": "premium"}, uid=ADMIN)
    assert code == 200, (code, body)
    assert db.gate.effective_tier(ADMIN) == "premium"
    code, body = h.web("PUT", "/api/admin/test-tier", {"tier": "free"}, uid=ADMIN)
    assert code == 200 and db.gate.effective_tier(ADMIN) == "free", (code, body)


def test_h2_upgrade_request_is_for_premium(h):
    stored(h, FREE, "free")
    code, body = h.web("POST", "/api/premium/request", {"tier": "premium"}, uid=FREE)
    assert code == 200, (code, body)
    pending = db.get_pending_premium_request(FREE)
    assert pending and pending["tier_requested"] == "premium", pending


def test_h3_granting_premium_sets_a_30_day_period(h):
    stored(h, FREE, "free")
    try:
        exp = db.set_tier(FREE, "premium", days=30)
    except Exception as exc:
        raise AssertionError(f"set_tier(premium) raised {exc!r}")
    assert exp and 29 * 86400 < exp - time.time() < 31 * 86400
    assert db.gate.effective_tier(FREE) == "premium"


def test_h4_a_legacy_max_account_asking_for_premium_is_not_told_it_is_a_downgrade_error(h):
    """Max merged into Premium: a stored max/pro account is already Premium; asking again is a plain
    'already on it' answer (409), never a bad_tier 400 and never an upgrade-to-higher conversion."""
    stored(h, LEG_MAX, "max")
    code, body = h.web("POST", "/api/premium/request", {"tier": "premium"}, uid=LEG_MAX)
    assert code == 409, (code, body)
    assert body.get("error") != "bad_tier", body


# =========================================================================== I. guards green on main
def test_i1_guard_free_still_creates_a_viewing_and_sees_clients(h):
    """Green on main on purpose: widening the gates must not close what Free already does."""
    stored(h, FREE, "free")
    lid = h.listing(uid=FREE)
    cid = h.client(uid=FREE)
    code, body = h.web("GET", "/api/clients", uid=FREE)
    assert code == 200, (code, body)
    before = count_rows(h, "viewings")
    out = bot_drive(h, FREE, f"vw:c:{cid}", ["vw:time:", "vw:date:", "vw:lpick:toggle:tg"])
    assert count_rows(h, "viewings") == before + 1, texts(out)
    when = time.strftime("%Y-%m-%d", time.localtime(time.time() + 3 * 86400))
    code, body = h.web("POST", "/api/viewings", {"client_id": cid, "listing_ids": [lid], "date": when,
                                                   "time": "15:00"}, uid=FREE)
    assert code in (200, 201), (code, body)
    assert count_rows(h, "viewings") == before + 2


def bulk_listings(h, uid, n):
    base = sql(h, "SELECT * FROM tg_listings WHERE broker_id = ? LIMIT 1", (uid,))[0]
    cols = list(base)
    with closing(sqlite3.connect(h.db_path)) as conn:
        for k in range(n):
            row = dict(base)
            row["id"] = f"bulk-{uid}-{k}"
            if "content_hash" in row:
                row["content_hash"] = f"bulk-hash-{uid}-{k}"
            conn.execute(f"INSERT INTO tg_listings ({','.join(cols)}) VALUES ({','.join('?' * len(cols))})",
                         [row[c] for c in cols])
        conn.commit()


def test_i2_guard_over_300_listings_is_stopped_for_free_and_premium(h):
    """Over 300 active listings stops Free and paid alike. Written to hold both before BF2
    (Enterprise gate) and after it (listing_cap_refusal), so the cap itself is guarded."""
    from db import listing_rules

    def capped(uid):
        if hasattr(db, "requires_enterprise_tier"):
            return bool(db.requires_enterprise_tier(uid))
        return listing_rules.listing_cap_refusal(uid) is not None

    stored(h, FREE, "free")
    stored(h, PREM, "pro")                                           # a paid account (legacy value on main)
    h.listing(uid=FREE)
    h.listing(uid=PREM)
    assert not capped(FREE) and not capped(PREM)
    bulk_listings(h, FREE, 300)
    bulk_listings(h, PREM, 300)                                      # now 301 active listings each
    assert db.active_listing_count(FREE) == 301 == db.active_listing_count(PREM)
    assert capped(FREE) is True
    assert capped(PREM) is True                                      # paying Premium does not lift it


def test_i3_guard_free_cannot_use_other_brokers_data_through_the_new_send_door(h):
    """Green on main on purpose: opening send2client to Free keeps the ownership check."""
    lid, cid = setup_sender(h, FREE, "free")
    other_lid = h.listing(uid=PREM)
    stored(h, PREM, "free")
    code, body = web_share(h, FREE, [other_lid], cid)
    assert code != 200, (code, body)
    assert share_count(h, FREE) == 0


# =========================================================================== J. owner answers of 30/10, round 0b
def _toggles(out):
    return [getattr(b, "callback_data", "") or "" for e in out
            for row in (getattr(e.get("markup"), "inline_keyboard", None) or []) for b in row]


def _ids(h, uid, n):
    return [h.listing(uid=uid) for _ in range(n)]


@pytest.mark.parametrize("who", ["premium", "pro", "max"])
def test_j1_premium_sends_five_and_the_sixth_is_refused_on_web(h, who):
    stored(h, PREM, who)
    cid = h.client(uid=PREM)
    ids = _ids(h, PREM, 6)
    code, body = web_share(h, PREM, ids[:5], cid)
    assert code == 200, (code, body)                               # main: 4 is the limit
    code, body = web_share(h, PREM, ids[:6], cid)
    assert code == 400 and body.get("error") == "too_many", (code, body)
    shown = ints_in(body.get("error_vi", ""))
    assert 5 in shown and 4 not in shown, body                      # the limit 5 is in the sentence, never the old 4


def test_j2_picker_limit_comes_from_one_constant_for_bot_and_web(h):
    stored(h, PREM, "premium")
    cid = h.client(uid=PREM)
    ids = _ids(h, PREM, 6)
    code, body = h.web("GET", f"/api/send/listings?client_id={cid}", uid=PREM)
    assert code == 200 and body["max_listings"] == 5, (code, body)
    out, exc = tap_safe(h, PREM, f"send2client:start:{cid}")
    assert exc is None, exc
    for lid in ids:
        tap_safe(h, PREM, f"send2client:toggle:{lid}")
    picked = h.ctx(PREM).user_data.get("send2client", {}).get("selected", [])
    assert len(picked) == 5, picked                                # the sixth tap is refused by the shared limit


def test_j3_free_picker_is_the_premium_picker_and_five_listings_count_once(h):
    stored(h, FREE, "free")
    cid = h.client(uid=FREE)
    ids = _ids(h, FREE, 6)
    code, body = h.web("GET", f"/api/send/listings?client_id={cid}", uid=FREE)
    assert code == 200 and body["max_listings"] == 5, (code, body)          # no Free-only cap
    free_suggest = body.get("suggested_ids") or []
    stored(h, PREM, "premium")
    pcid = h.client(uid=PREM)
    for _ in range(6):
        h.listing(uid=PREM)
    code, pbody = h.web("GET", f"/api/send/listings?client_id={pcid}", uid=PREM)
    assert code == 200 and len(free_suggest) == len(pbody.get("suggested_ids") or []), (free_suggest, pbody)
    out, exc = tap_safe(h, FREE, f"send2client:start:{cid}")
    assert exc is None, exc
    for lid in ids:
        tap_safe(h, FREE, f"send2client:toggle:{lid}")
    picked = h.ctx(FREE).user_data.get("send2client", {}).get("selected", [])
    assert len(picked) == 5, picked                                         # bot: 5 yes, the sixth refused
    code, body = web_share(h, FREE, ids[:5], cid)
    assert code == 200, (code, body)
    assert share_count(h, FREE) == 1                                        # one send, not five


def test_j3b_tenth_send_with_five_listings_passes_eleventh_is_blocked_whatever_the_count(h):
    stored(h, FREE, "free")
    cid = h.client(uid=FREE)
    ids = _ids(h, FREE, 5)
    prefill_month(h, FREE, ids[0], 9)
    code, body = web_share(h, FREE, ids, cid)                               # the 10th, 5 listings
    assert code == 200, (code, body)
    assert share_count(h, FREE) == 10
    for chosen in (ids[:1], ids):                                           # the 11th, 1 or 5 listings
        code, body = web_share(h, FREE, chosen, cid)
        assert code == 402 and body.get("error") == "send_quota_exhausted", (len(chosen), code, body)
    assert share_count(h, FREE) == 10


def test_j3c_quota_bot_equals_web_with_five_listings(h):
    stored(h, FREE, "free")
    cid = h.client(uid=FREE)
    ids = _ids(h, FREE, 5)
    prefill_month(h, FREE, ids[0], 10)
    out, exc = tap_safe(h, FREE, f"send2client:start:{cid}")
    assert exc is None, exc
    assert not any(c.startswith("send2client:toggle") for c in _toggles(out)), _toggles(out)
    code, body = web_share(h, FREE, ids, cid)
    assert code == 402 and body.get("error") == "send_quota_exhausted", (code, body)


def test_j4_trial_lifts_the_quota_not_the_five_listing_limit(h):
    stored(h, FREE, "free")
    cid = h.client(uid=FREE)
    ids = _ids(h, FREE, 6)
    prefill_month(h, FREE, ids[0], 12)
    trial_until(h, FREE, time.time() + 86400)
    code, body = web_share(h, FREE, ids[:5], cid)
    assert code == 200, (code, body)
    code, body = web_share(h, FREE, ids[:6], cid)
    assert code == 400 and body.get("error") == "too_many", (code, body)


# ---- personal trial button
def trial_end(h, uid):
    cols = {r["name"] for r in sql(h, "PRAGMA table_info(brokers)")}
    if "trial_ends_at" not in cols:
        return None
    return sql(h, "SELECT trial_ends_at FROM brokers WHERE user_id = ?", (uid,))[0]["trial_ends_at"]


def web_trial(h, uid):
    return h.web("POST", "/api/premium/trial", {}, uid=uid)


def bot_trial(h, uid):
    return tap_safe(h, uid, "premium:trial")


def test_j5_first_press_starts_fourteen_days_on_web(h):
    stored(h, FREE, "free")
    code, body = web_trial(h, FREE)
    assert code == 200, (code, body)
    end = trial_end(h, FREE)
    assert end and 13.9 * 86400 < end - time.time() < 14.1 * 86400, end
    assert db.gate.effective_tier(FREE) == "premium"


def test_j6_second_press_does_not_extend(h):
    stored(h, FREE, "free")
    code, body = web_trial(h, FREE)
    assert code == 200, (code, body)
    first = trial_end(h, FREE)
    assert first
    code, body = web_trial(h, FREE)
    assert code == 409 and isinstance(body, dict) and body.get("error") == "trial_used", (code, body)
    assert trial_end(h, FREE) == first
    bot_trial(h, FREE)
    assert trial_end(h, FREE) == first


def test_j7_press_after_the_trial_ended_is_refused_and_stays_free(h):
    stored(h, FREE, "free")
    trial_until(h, FREE, time.time() - 86400)
    gone = trial_end(h, FREE)
    code, body = web_trial(h, FREE)
    assert code == 409 and isinstance(body, dict) and body.get("error") == "trial_used", (code, body)
    bot_trial(h, FREE)
    assert trial_end(h, FREE) == gone
    assert db.gate.effective_tier(FREE) == "free"


def test_j8_paid_account_cannot_start_a_trial(h):
    stored(h, PREM, "premium")
    code, body = web_trial(h, PREM)
    assert code == 409 and isinstance(body, dict) and body.get("error") == "already_premium", (code, body)
    assert trial_end(h, PREM) is None


def test_j9_not_open_during_the_global_pilot(h, monkeypatch):
    stored(h, FREE, "free")
    pilot_on(h, monkeypatch)
    code, body = web_trial(h, FREE)
    assert code == 409 and isinstance(body, dict) and body.get("error") == "pilot_active", (code, body)
    assert trial_end(h, FREE) is None
    bot_trial(h, FREE)
    assert trial_end(h, FREE) is None


def test_j10_trial_button_every_state_gives_its_own_answer_on_bot_and_web(h, monkeypatch):
    """Four states, four distinct answers, same on both sides: fresh starts; paid, used and pilot are
    refused with their own error name and their own bot sentence (no state shares a message)."""
    uids = {"fresh": 8811, "paid": 8812, "used": 8813, "pilot": 8814}
    for state, uid in uids.items():
        for side_uid in (uid, uid + 100):                            # one account for web, one for bot
            stored(h, side_uid, "premium" if state == "paid" else "free")
            if state == "used":
                trial_until(h, side_uid, time.time() - 86400)
    expect_error = {"fresh": None, "paid": "already_premium", "used": "trial_used", "pilot": "pilot_active"}
    bot_says = {}
    for state in ("fresh", "paid", "used", "pilot"):                 # pilot last: it is global
        if state == "pilot":
            pilot_on(h, monkeypatch)
        web_uid, bot_uid = uids[state], uids[state] + 100
        code, body = web_trial(h, web_uid)
        if state == "fresh":
            assert code == 200, (state, code, body)
        else:
            assert code == 409 and body.get("error") == expect_error[state], (state, code, body)
        before = trial_end(h, bot_uid)
        out, exc = bot_trial(h, bot_uid)
        assert exc is None, (state, exc)
        assert (trial_end(h, bot_uid) != before) == (state == "fresh"), state
        bot_says[state] = " ".join(t.strip() for t in texts(out))
        assert bot_says[state].strip(), (state, "the bot said nothing")
    assert len(set(bot_says.values())) == 4, bot_says               # four states, four different sentences


def test_j10b_error_order_paid_first_then_pilot_then_used(h, monkeypatch):
    stored(h, PREM, "premium")
    trial_until(h, PREM, time.time() - 86400)                        # paid AND used
    pilot_on(h, monkeypatch)                                         # and the pilot is on
    code, body = web_trial(h, PREM)
    assert code == 409 and body.get("error") == "already_premium", (code, body)
    stored(h, FREE, "free")
    trial_until(h, FREE, time.time() - 86400)                        # free, used, pilot on
    code, body = web_trial(h, FREE)
    assert code == 409 and body.get("error") == "pilot_active", (code, body)
    pilot_off(h)
    code, body = web_trial(h, FREE)
    assert code == 409 and body.get("error") == "trial_used", (code, body)


def test_j11_nothing_starts_a_trial_by_itself(h):
    stored(h, FREE, "free")
    h.text(FREE, "tìm tin 2PN Sơn Trà dưới 12 triệu")                  # touches a locked feature
    h.web("POST", "/api/templates", {"name": "Mau A", "content": "Chao anh, em gui can nay nhe"}, uid=FREE)
    h.web("GET", "/api/premium/status", uid=FREE)
    h.tap(FREE, "menu:premium")
    assert trial_end(h, FREE) is None


def test_j12_status_and_plan_screen_offer_the_button_only_to_who_can_press_it(h):
    stored(h, FREE, "free")
    code, body = h.web("GET", "/api/premium/status", uid=FREE)
    assert code == 200 and body.get("trial_available") is True, body
    out = h.tap(FREE, "menu:premium")
    assert "premium:trial" in _toggles(out), _toggles(out)
    stored(h, PREM, "premium")
    code, body = h.web("GET", "/api/premium/status", uid=PREM)
    assert body.get("trial_available") is False, body
    assert "premium:trial" not in _toggles(h.tap(PREM, "menu:premium"))


def test_j13_pilot_end_notice_carries_the_trial_button(h, monkeypatch):
    stored(h, FREE, "free")
    pilot_on(h, monkeypatch)
    h.web("GET", "/api/today", uid=FREE)                          # opening the mini app counts as use
    h.tap(FREE, "menu:premium")                                   # and so does any bot use
    db.gate.note_bot_use(FREE)                                    # the shared recorder, called directly (bot.py:90)
    pilot_off(h)
    sent = h.flush_outbox()
    mine = [e for e in sent if e.get("chat_id") == FREE]
    assert mine, "no end-of-pilot notice reached the broker"
    assert "premium:trial" in _toggles(mine), _toggles(mine)
    assert not any(PRO_MAX.search(t) for t in texts(mine)), texts(mine)


# =========================================================================== K. reviewer additions (30/10)
def _last_token(h, uid):
    return sql(h, "SELECT token FROM share_pages WHERE broker_id = ? ORDER BY created_at DESC, rowid DESC LIMIT 1",
               (uid,))[0]["token"]


def test_k1_a_cancelled_share_page_still_counts_as_a_send(h):
    stored(h, FREE, "free")
    cid = h.client(uid=FREE)
    ids = _ids(h, FREE, 5)
    prefill_month(h, FREE, ids[0], 9)
    code, body = web_share(h, FREE, ids, cid)                        # the 10th send, 5 listings = 1 send
    assert code == 200, (code, body)
    assert share_count(h, FREE) == 10
    code, body = h.web("POST", f"/api/share/{_last_token(h, FREE)}/cancel", {}, uid=FREE)
    assert code == 200, (code, body)                                 # cancelling is allowed ...
    code, body = web_share(h, FREE, ids[:1], cid)                    # ... but it does not give the send back
    assert code == 402 and body.get("error") == "send_quota_exhausted", (code, body)


def test_k2_free_creates_a_deal_and_a_viewing_through_the_bot_and_the_web(h):
    stored(h, FREE, "free")
    lid = h.listing(uid=FREE)
    cid = h.client(uid=FREE)
    v0, d0 = count_rows(h, "viewings"), count_rows(h, "deals")
    bot_drive(h, FREE, f"vw:c:{cid}", ["vw:time:", "vw:date:", "vw:lpick:toggle:tg"])
    assert count_rows(h, "viewings") == v0 + 1, "the bot did not create the viewing"
    bot_drive(h, FREE, "deal:new", ["deal:ml:none", "deal:mc:"])
    h.text(FREE, "5 triệu")                                          # the commission question of the real flow
    assert count_rows(h, "deals") == d0 + 1, "the bot did not create the deal"
    when = time.strftime("%Y-%m-%d", time.localtime(time.time() + 4 * 86400))
    code, body = h.web("POST", "/api/viewings", {"client_id": cid, "listing_ids": [lid], "date": when,
                                                   "time": "10:00"}, uid=FREE)
    assert code in (200, 201), (code, body)
    code, body = h.web("POST", "/api/deals", {"client_id": cid, "listing_id": lid,
                                                "commission_amount": 5000000}, uid=FREE)
    assert code in (200, 201), (code, body)
    assert count_rows(h, "viewings") == v0 + 2 and count_rows(h, "deals") == d0 + 2


@pytest.mark.parametrize("who", ["free", "premium"])
def test_k3_choose_three_best_keeps_three_for_both_plans(h, who):
    """The button 'Chon 3 can hop nhat' selects the server list suggested_ids: exactly 3 while 5 can be sent."""
    stored(h, PREM, who)
    cid = h.client(uid=PREM)
    ids = _ids(h, PREM, 5)                                           # five listings that all match the client
    code, body = h.web("GET", f"/api/send/listings?client_id={cid}", uid=PREM)
    assert code == 200, (code, body)
    assert body["max_listings"] == 5, body
    assert body["matched_count"] >= 3, body                          # not vacuous: at least 3 really match
    assert len(body["suggested_ids"]) == 3, body["suggested_ids"]
    assert set(body["suggested_ids"]) <= {str(x) for x in ids}


@pytest.mark.parametrize("who", ["free", "premium", "pro", "max"])
def test_k4_multilang_post_web_equals_bot(h, who):
    """fb_multilang: Premium only.  The web save-post route and the bot writelang button give the same answer."""
    stored(h, PREM, who)
    lid = h.listing(uid=PREM)
    code, body = h.web("PUT", f"/api/post/{lid}", {"lang": "ko", "text": "Hello, apartment for rent"}, uid=PREM)
    out, exc = tap_safe(h, PREM, f"writelang:{lid}:ko")
    web_closed = isinstance(body, dict) and body.get("error") == "tier_required"   # main answers 400 here, not 402
    bot_closed = gated_bot(out)
    assert web_closed == bot_closed == (who == "free"), (who, code, body, texts(out))


def test_k4b_broadcast_has_no_web_surface_so_only_the_bot_is_pinned(h):
    """Measured on main: client:broadcast is bot-only (no /api route).  Free closed, Premium open in the bot."""
    stored(h, FREE, "free")
    stored(h, PREM, "premium")
    cid = h.client(uid=FREE)
    cid2 = h.client(uid=PREM)
    out, _ = tap_safe(h, FREE, f"client:broadcast:{cid}")
    assert gated_bot(out), texts(out)
    out, _ = tap_safe(h, PREM, f"client:broadcast:{cid2}")
    assert not gated_bot(out), texts(out)


def test_k5_the_referral_reward_grants_premium_days_and_stacks(h):
    from db import referral
    stored(h, FREE, "free")
    first = referral.grant_referral_reward(FREE)
    assert first and 29 * 86400 < first - time.time() < 31 * 86400, first
    assert db.gate.effective_tier(FREE) == "premium"
    assert db.gate.real_tier(FREE) == "premium"
    second = referral.grant_referral_reward(FREE)                    # the second reward adds one more period
    assert second and 29 * 86400 < second - first < 31 * 86400, (first, second)
    assert db.gate.effective_tier(FREE) == "premium"


def test_k6_old_accounts_keep_their_expiry_date(h):
    stored(h, LEG_PRO, "pro", days=20)
    stored(h, LEG_MAX, "max", days=45)
    before = {u: sql(h, "SELECT tier, tier_expires_at FROM brokers WHERE user_id = ?", (u,))[0]
              for u in (LEG_PRO, LEG_MAX)}
    for u in (LEG_PRO, LEG_MAX):
        assert db.gate.effective_tier(u) == "premium"                # reads as Premium ...
        code, body = h.web("GET", "/api/premium/status", uid=u)
        assert code == 200 and body.get("tier") == "premium", (u, body)
        assert abs(body["tier_expires_at"] - before[u]["tier_expires_at"]) < 1, (u, body)
        h.tap(u, "menu:premium")
    after = {u: sql(h, "SELECT tier, tier_expires_at FROM brokers WHERE user_id = ?", (u,))[0]
             for u in (LEG_PRO, LEG_MAX)}
    assert after == before, (before, after)                          # ... and no row was rewritten


def test_k7_a_broker_who_used_the_global_pilot_can_still_press_the_trial_button(h, monkeypatch):
    """OQ-14 (proposal yes): using the pilot does not spend the personal trial."""
    stored(h, FREE, "free")
    pilot_on(h, monkeypatch)
    h.web("GET", "/api/today", uid=FREE)
    db.gate.note_bot_use(FREE)
    pilot_off(h)
    h.flush_outbox()
    code, body = web_trial(h, FREE)
    assert code == 200, (code, body)
    assert trial_end(h, FREE) and trial_end(h, FREE) > time.time() + 13 * 86400


def test_k8_end_of_pilot_notice_is_one_per_round_and_only_for_who_used_it(h, monkeypatch):
    other = 8806
    stored(h, FREE, "free")
    stored(h, other, "free")                                         # never opened anything during the pilot
    pilot_on(h, monkeypatch)
    h.web("GET", "/api/today", uid=FREE)
    db.gate.note_bot_use(FREE)
    pilot_off(h)
    sent = h.flush_outbox() + h.flush_outbox()                       # a second flush must not repeat it
    mine = [e for e in sent if e.get("chat_id") == FREE]
    assert len(mine) == 1, texts(mine)
    assert not [e for e in sent if e.get("chat_id") == other], "a broker who never used the pilot got a notice"
    pilot_on(h, monkeypatch)                                         # a new round: one more notice, again one
    h.web("GET", "/api/today", uid=FREE)
    pilot_off(h)
    again = [e for e in h.flush_outbox() + h.flush_outbox() if e.get("chat_id") == FREE]
    assert len(again) == 1, texts(again)
