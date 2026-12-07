"""RENTERCONSENT, the renter bot (Ember). Spec section 1.1 + section 4 items 1-7, 9, 10. See README.md for the contract."""
import sqlite3

import pytest

from rconsent_harness import (ADMIN, LANGS, NEW, RC1, RC2, RC3, RC4, RC5, RC6, TEXT_REF, GatedRenter, agree,  # noqa: F401
                              built_app, consent_bubble, consent_rows, datas, edited, flag_off, flag_on, footprint,
                              gate_module, prod, rw, sent, texts, url_buttons, world)

ZERO = {"renter_drafts": 0, "renter_requests": 0, "renter_contact_share": 0, "renter_consent": 0}


def _handoff(rw):
    """A live /m/<name> shortlist code (same setup as ux_renter_bot/test_mhand.py)."""
    import sqlite3 as _sq
    from contextlib import closing
    from uxr_harness import seed_kho
    from kho_public_harness import A, add
    seed_kho(rw, lid="tg:aaaaaaaaaaaa")
    with closing(_sq.connect(rw.path)) as conn:
        conn.execute("UPDATE brokers SET tier='premium', tier_expires_at=? WHERE user_id=?", (rw.clock.t + 30 * 86400, A))
        conn.commit()
    add(rw.path, "tg:bbbbbbbbbbbb", A, price_vnd=11_500_000, district="Hải Châu", bedrooms=2)
    bp = prod("db.broker_page")
    bp.get_or_create_page(A)
    return "m_" + bp.create_handoff(A, ["tg:bbbbbbbbbbbb"], now=rw.clock.t)


# ---- section 4 item 1: switch off = nothing changes ----------------------------------------------------------------
def test_flag_off_start_is_the_old_greeting(world):
    flag_off(world)
    renter = GatedRenter(world, NEW, "vi")
    out = renter.start()
    assert renter.stopped == [False]
    assert not any("rc:ok" in datas(e["bubble"]) for e in out)
    assert RC1["vi"] not in texts(out)
    assert footprint(world, NEW)["renter_drafts"] == 1          # the old /start still writes its empty draft


def test_registered_in_admin_settings_default_off():
    from db import settings
    spec = settings.REGISTRY.get("RENTER_CONSENT_ENABLED")
    assert spec is not None, "RENTER_CONSENT_ENABLED is not in db.settings.REGISTRY"
    assert spec.default is False
    assert spec.group == "renter"


def test_gate_installed_after_rentergate_before_handlers():
    from core import renter_gate
    gate = gate_module()
    app_ = built_app()
    where = {}
    for group, handlers in app_.handlers.items():
        for h in handlers:
            cb = getattr(h, "callback", None)
            if cb is getattr(gate, "bot_gate", None):
                where.setdefault("consent", []).append(group)
            if cb is renter_gate.bot_gate:
                where.setdefault("rentergate", []).append(group)
    assert where.get("rentergate") == [-4], where
    assert where.get("consent") == [-3], where
    assert getattr(gate, "GATE_GROUP", None) == -3
    assert renter_gate.GATE_GROUP == -4


# ---- section 4 item 2: /start before consent ---------------------------------------------------------------------
@pytest.mark.parametrize("lang", LANGS)
def test_start_shows_rc1_with_two_buttons_and_writes_nothing(world, lang):
    flag_on(world)
    renter = GatedRenter(world, NEW, lang)
    out = renter.start()
    assert renter.stopped == [True]
    bubble = consent_bubble(out)
    if lang in RC1:
        assert bubble.text == RC1[lang]
    labels = [b.text for row in bubble.reply_markup.inline_keyboard for b in row]
    assert RC2[lang] in labels and RC3[lang] in labels, labels
    urls = url_buttons(bubble)
    assert len(urls) == 1 and urls[0][0] == RC3[lang] and "/legal/" in urls[0][1], urls
    assert footprint(world, NEW) == ZERO


def test_start_with_broker_link_writes_nothing_but_the_rentergate_pass(world):
    flag_on(world)
    code = _handoff(world)
    renter = GatedRenter(world, NEW, "vi")
    out = renter.start(code)
    assert consent_bubble(out).text == RC1["vi"]
    assert footprint(world, NEW) == ZERO
    assert world.q("SELECT COUNT(*) AS n FROM renter_message_queue WHERE renter_telegram_id=?", NEW)[0]["n"] == 0


# ---- section 4 item 3: text before consent -----------------------------------------------------------------------
def test_text_before_consent_no_ai_no_draft_rc4_once(world, monkeypatch):
    flag_on(world)
    from ai import demand_ai
    calls = []
    monkeypatch.setattr(demand_ai, "read_demand_ex", lambda *a, **k: calls.append(a) or None)
    renter = GatedRenter(world, NEW, "vi")
    first = renter.say("Cần thuê căn 2 phòng ngủ ở Sơn Trà, giá dưới 15 triệu")
    assert renter.stopped == [True]
    assert calls == []
    assert [e["text"] for e in sent(first)] == [RC4["vi"]]
    assert "rc:ok" in datas(sent(first)[0]["bubble"]), "RC4 carries the RC2/RC3 buttons again"
    world.clock.t += 20
    second = renter.say("alo")
    assert sent(second) == [], "a second text inside 60 s gets no new message"
    assert calls == []
    assert footprint(world, NEW) == ZERO


def test_photo_before_consent_is_held(world):
    flag_on(world)
    renter = GatedRenter(world, NEW, "en")
    out = renter.photo()
    assert renter.stopped == [True]
    assert [e["text"] for e in sent(out)] == [RC4["en"]]
    assert footprint(world, NEW) == ZERO


# ---- section 4 item 4: shared phone before consent -----------------------------------------------------------------
def test_shared_contact_before_consent_is_not_stored(world):
    flag_on(world)
    renter = GatedRenter(world, NEW, "vi")
    renter.share_contact("0900000001")
    assert renter.stopped == [True]
    assert footprint(world, NEW) == ZERO


# ---- old buttons and the doors left open -------------------------------------------------------------------------
def test_old_rb_button_answers_rc5_and_stops(world):
    flag_on(world)
    rid = world.request(tg=NEW, lang="vi", bridge=False)          # an old renter: a request, no consent row
    renter = GatedRenter(world, NEW, "vi")
    before = world.q("SELECT status FROM renter_requests WHERE id=?", rid)
    from uxr_harness import Bubble
    renter.tap(Bubble(renter, NEW, "old"), f"rb:cl:{rid[-6:]}")
    assert renter.stopped == [True]
    assert [a["text"] for a in renter.last_answers] == [RC5["vi"]]
    assert world.q("SELECT status FROM renter_requests WHERE id=?", rid) == before


def test_me_command_passes_the_gate(world):
    flag_on(world)
    renter = GatedRenter(world, NEW, "vi")
    renter.command("me")
    assert renter.stopped == [False]


# ---- section 4 items 5 + 6: the tap ------------------------------------------------------------------------------
def test_agree_writes_two_rows_edits_to_rc6(world):
    flag_on(world)
    renter = GatedRenter(world, NEW, "vi")
    first = renter.start()
    bubble = consent_bubble(first)
    out = renter.tap(bubble, "rc:ok")
    consent = prod("db.consent")
    got = [(r["doc"], r["version"], r["value"], r["channel"], r["lang"], r["text_ref"]) for r in consent_rows(world, NEW)]
    assert got == [("privacy", consent.PRIVACY_VERSION, 1, "renter_bot", "vi", TEXT_REF),
                   ("tos", consent.TOS_VERSION, 1, "renter_bot", "vi", TEXT_REF)]
    assert all(abs(r["accepted_at"] - world.clock.t) < 5 for r in consent_rows(world, NEW))
    assert any(e["message_id"] == bubble.message_id and e["text"] == RC6["vi"] for e in edited(out)), texts(out)
    # /start was replayed: the normal greeting/draft now exists
    assert footprint(world, NEW)["renter_drafts"] == 1


def test_agree_twice_still_two_rows_and_rows_never_change(world):
    flag_on(world)
    renter = GatedRenter(world, NEW, "en")
    bubble = consent_bubble(renter.start())
    renter.tap(bubble, "rc:ok")
    renter.tap(bubble, "rc:ok")
    assert len(consent_rows(world, NEW)) == 2
    with pytest.raises(sqlite3.DatabaseError):
        world.q("UPDATE renter_consent SET lang='xx' WHERE renter_telegram_id=?", NEW)
    assert {r["lang"] for r in consent_rows(world, NEW)} == {"en"}


def test_agree_replays_the_broker_link(world, monkeypatch):
    """The renter who came through /m/<name> does not tap the link again: the draft equals the no-gate draft."""
    code = _handoff(world)
    flag_off(world)
    plain = GatedRenter(world, NEW + 1, "vi")
    plain.start(code)
    want = prod("db.renter").get_draft(NEW + 1)
    assert want and want.get("parsed_fields"), "harness: the link fills a draft without the gate"
    flag_on(world)
    renter = GatedRenter(world, NEW, "vi")
    first = renter.start(code)
    assert prod("db.renter").get_draft(NEW) is None
    renter.tap(consent_bubble(first), "rc:ok")
    got = prod("db.renter").get_draft(NEW)
    assert got is not None, "after the tap the kept start code was not replayed"
    assert got["parsed_fields"] == want["parsed_fields"]
    assert got["step"] == want["step"]


def test_after_consent_text_reaches_the_bot(world):
    flag_on(world)
    renter = GatedRenter(world, NEW, "vi")
    agree(renter)
    renter.say("Cần thuê căn 2 phòng ngủ ở Sơn Trà, giá dưới 15 triệu")
    assert renter.stopped[-1] is False
    assert footprint(world, NEW)["renter_drafts"] == 1


# ---- section 4 item 7: language ----------------------------------------------------------------------------------
def test_unknown_telegram_language_english_rc1_and_language_row(world):
    flag_on(world)
    renter = GatedRenter(world, NEW, "fr")
    out = renter.start()
    bubble = consent_bubble(out)
    assert bubble.text.startswith(RC1["en"])
    assert {f"rc:l:{x}" for x in LANGS} <= set(datas(bubble)), datas(bubble)
    edits = renter.tap(bubble, "rc:l:ko")
    assert footprint(world, NEW) == {"renter_drafts": 0, "renter_requests": 0, "renter_contact_share": 0,
                                     "renter_consent": 0}
    ko = [e for e in edited(edits) if e["message_id"] == bubble.message_id]
    assert ko, "the language button edits the consent message"
    from rconsent_harness import consent_text
    assert ko[-1]["text"].startswith(consent_text("RC1", "ko"))
    assert "rc:ok" in datas(bubble)
    renter.tap(bubble, "rc:ok")
    assert {r["lang"] for r in consent_rows(world, NEW)} == {"ko"}


# ---- who is not asked --------------------------------------------------------------------------------------------
def test_admin_is_not_asked(world):
    flag_on(world)
    admin = GatedRenter(world, ADMIN, "vi")
    out = admin.start()
    assert admin.stopped == [False]
    assert not any("rc:ok" in datas(e["bubble"]) for e in out)


def test_unlimited_test_account_is_asked(world, monkeypatch):
    from core import config
    monkeypatch.setattr(config, "UNLIMITED_TELEGRAM_IDS", frozenset({NEW}))
    flag_on(world)
    renter = GatedRenter(world, NEW, "vi")
    assert consent_bubble(renter.start()).text == RC1["vi"]


# ---- section 4 items 9 + 10: delete profile, new policy version ---------------------------------------------------
def test_delete_profile_removes_consent_and_asks_again(world):
    flag_on(world)
    renter = GatedRenter(world, NEW, "vi")
    agree(renter)
    assert len(consent_rows(world, NEW)) == 2
    prod("renter.renter_profile").delete(NEW)
    assert consent_rows(world, NEW) == []
    assert consent_bubble(renter.start()).text == RC1["vi"]


def test_new_policy_version_asks_again(world, monkeypatch):
    flag_on(world)
    renter = GatedRenter(world, NEW, "vi")
    agree(renter)
    renter.start()
    assert renter.stopped[-1] is False
    monkeypatch.setattr(prod("db.consent"), "PRIVACY_VERSION", "2099-01-01")
    assert consent_bubble(renter.start()).text == RC1["vi"]


def test_old_renter_is_asked_at_the_next_message(world):
    """Q4 (Khanh 07/12): no grace days; an old renter with an open request is asked at his next message."""
    flag_on(world)
    world.request(tg=NEW, lang="vi", bridge=False)
    renter = GatedRenter(world, NEW, "vi")
    out = renter.say("còn căn nào không")
    assert renter.stopped == [True]
    assert [e["text"] for e in sent(out)] == [RC4["vi"]]
