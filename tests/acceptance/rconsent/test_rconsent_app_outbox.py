"""RENTERCONSENT, the renter mini app door (spec 1.2, section 4 item 12), the one-time RC8 message for old renters
(Q4: RC8 still coded, section 4 item 13), and the contact-details sentence of RC1 checked against the code path that
hands a Telegram name to an agent (Khanh 07/12: «người code PHẢI xác minh ... đúng cho cả tên/username Telegram»)."""
import json

import pytest

from rconsent_harness import (L, RC8, RC9, RENTER_TG, GatedRenter, agree, app, buttons, confirm, flag_off,  # noqa: F401
                              flag_on, post_times, prod, rw, stage, view, world)

LANG_ROUTE = "/api/renter/language"
DELETE_ROUTE = "/api/renter/profile/delete"


# ---- mini app ----------------------------------------------------------------------------------------------------
def test_old_renter_without_consent_cannot_write_from_the_mini_app(app, rw):
    rid = rw.request(tg=RENTER_TG, lang="vi", bridge=False)
    flag_on(rw)
    status, body = post_times(app, rid)
    assert status == 403, (status, body)
    assert body.get("error") == "renter_consent_required"
    assert body.get("error_vi") == RC9["vi"] and body.get("error_en") == RC9["en"]


def test_reads_language_and_delete_stay_open(app, rw):
    rw.request(tg=RENTER_TG, lang="vi", bridge=False)
    flag_on(rw)
    status, _ = app.call("GET", "/api/renter/profile", uid=RENTER_TG)
    assert status != 403
    status, body = app.call("POST", LANG_ROUTE, uid=RENTER_TG, body={"language": "en"})
    assert status == 200, (status, body)
    status, body = app.call("POST", DELETE_ROUTE, uid=RENTER_TG, body={})
    assert status != 403 and (body or {}).get("error") != "renter_consent_required", (status, body)


def test_after_consent_in_the_bot_the_mini_app_writes_again(app, rw, monkeypatch):
    from db import vntime
    import datetime as dt
    monkeypatch.setattr(vntime, "now", lambda: dt.datetime.fromtimestamp(rw.clock.t, vntime.VN_TZ))
    rid = rw.request(tg=RENTER_TG, lang="vi", bridge=False)
    flag_on(rw)
    agree(GatedRenter(rw, RENTER_TG, "vi"))
    status, body = post_times(app, rid)
    assert (body or {}).get("error") != "renter_consent_required", (status, body)


def test_flag_off_mini_app_unchanged(app, rw):
    rid = rw.request(tg=RENTER_TG, lang="vi", bridge=False)
    flag_off(rw)
    status, body = post_times(app, rid)
    assert (body or {}).get("error") != "renter_consent_required", (status, body)
    assert prod("core.renter_consent_gate")      # the feature exists (keeps this guard red until it lands)


def test_mini_app_shows_rc9_through_the_api_layer():
    """Four-state rule: the 403 is turned into a screen by the API hook, no fetch in pages. The code is
    renter_consent_required, NOT consent_required: api2.js already sends a 403 consent_required to the BROKER terms
    screen (onTermsRequired, /v3/terms), which a renter must never see (README C15)."""
    import pathlib
    import re
    root = pathlib.Path(__file__).resolve().parents[3]
    api = (root / "webapp/static/v2/api2.js").read_text(encoding="utf-8")
    assert "renter_consent_required" in api
    for rel in ("webapp/static/v3/pages-r3-me.js", "webapp/static/v3/pages-r3-offers.js",
                "webapp/static/v3/pages-r3-request.js", "webapp/static/v3/pages-schedule3.js"):
        assert re.search(r"fetch\(", (root / rel).read_text(encoding="utf-8")) is None, rel


# ---- RC8 once for old renters (renter_tick) ----------------------------------------------------------------------
def _quiet_off(monkeypatch):
    from db import settings
    monkeypatch.setattr(settings, "is_quiet_minute", lambda *a, **k: False)


def _first_offer(rw, mr):
    at = rw.q("SELECT MIN(created_at) m FROM match_responses WHERE request_id=?", mr)[0]["m"]
    assert at, "harness: no offer"
    return at


def test_new_homes_notice_reaches_the_renter_when_flag_off(rw, monkeypatch):
    """Control for the next test: the CB3 sample makes a real «new homes» notice 15 minutes after the first offer."""
    _quiet_off(monkeypatch)
    rid, mr, _ = rw.scene(lang="vi", tg=RENTER_TG)
    flag_off(rw)
    rw.clock.t = _first_offer(rw, mr) + 900
    bot = rw.tick()
    assert [r["ref"] for r in rw.log(rid, "notice:proposals")] == ["1"]
    assert not [c for c in rw.told_calls(bot, RENTER_TG, acks=True) if c["text"] == RC8["vi"]]
    assert prod("core.renter_consent_gate")      # the feature exists (keeps this control red until it lands)


def test_rc8_once_per_old_renter_and_new_homes_paused(rw, monkeypatch):
    _quiet_off(monkeypatch)
    rid, mr, _ = rw.scene(lang="vi", tg=RENTER_TG)     # an old renter: open request, offers, no consent row
    flag_on(rw)
    rw.clock.t = _first_offer(rw, mr) + 900
    bot = rw.bot()
    for _ in range(3):
        rw.tick(bot)
        rw.clock.t += 600
    calls = rw.told_calls(bot, RENTER_TG, acks=True)
    rc8 = [c for c in calls if c["text"] == RC8["vi"]]
    assert len(rc8) == 1, [c["text"][:60] for c in calls]
    assert "rc:ok" in [getattr(b, "callback_data", None) for b in buttons(rc8[0])]
    assert len(calls) == 1, "nothing but RC8 reaches an old renter who has not agreed (new homes paused)"
    assert rw.log(rid, "notice:proposals") == [], "the new-homes notice is held, not sent"


def test_no_rc8_when_flag_off_or_after_consent(rw, monkeypatch):
    _quiet_off(monkeypatch)
    rw.request(tg=RENTER_TG, lang="vi", bridge=False)
    flag_off(rw)
    bot = rw.bot()
    rw.tick(bot)
    assert not [c for c in rw.told_calls(bot, RENTER_TG, acks=True) if c["text"] == RC8["vi"]]
    flag_on(rw)
    from db import vntime
    import datetime as dt
    monkeypatch.setattr(vntime, "now", lambda: dt.datetime.fromtimestamp(rw.clock.t, vntime.VN_TZ))
    agree(GatedRenter(rw, RENTER_TG, "vi"))
    rw.tick(bot)
    assert not [c for c in rw.told_calls(bot, RENTER_TG, acks=True) if c["text"] == RC8["vi"]]


# ---- the RC1 sentence against the code: a Telegram name goes to an agent only at confirmation ----------------------
def test_telegram_name_reaches_the_agent_only_when_he_confirms(app, rw):
    """RC1 «thông tin liên lạc chỉ được chia cho môi giới khi môi giới xác nhận giờ xem». The kho road (/start k_ ->
    Telegram one tap) ends in renter_kho_ask.send_from_kho -> renter_schedule.save_schedule with channel telegram, the
    same write this stage() makes through the mini app. Before confirm: the agent's view, his queued asks and his bot
    messages carry no handle; the confirm answer does. Measured GREEN on main 180d7e0a (the sentence is true today);
    this pins it so the sentence stays true."""
    handle = "@hoa_kho_tg"
    s = stage(app, rw, channel="telegram", contact=handle)
    status, page = view(app, s.rid, L)
    assert status == 200, (status, page)
    assert handle.lstrip("@") not in json.dumps(page, ensure_ascii=False)
    asks = rw.q("SELECT payload FROM send_queue WHERE broker_id=?", L)
    assert asks and all(handle.lstrip("@") not in (r["payload"] or "") for r in asks)
    bot = rw.bot()
    rw.deliver(bot)
    to_agent = [str(c) for c in bot.calls if c.get("chat_id") == L]
    assert to_agent, "harness: the agent's bot was told about the viewing ask"
    assert all(handle.lstrip("@") not in c for c in to_agent)
    status, answer = confirm(app, s.rid, L, s.slots[0])
    assert status == 200, (status, answer)
    assert handle.lstrip("@") in json.dumps(answer, ensure_ascii=False)
