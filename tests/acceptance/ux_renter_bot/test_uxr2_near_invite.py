"""NEARMATCH on the renter bot after a viewing where nothing was liked (spec 5.1 first bullet, 5.2, 8).

ACCEPTANCE FILE (rule R21): the coder must not edit, rename, skip or xfail anything here.
World: the UX renter bot round 2 world (S9ONE/CB3, en renter, broker Linh's viewing with two homes), as in
tests/acceptance/ux_renter_bot/test_uxr2_none_liked.py. The round state and the close-match state are read when the
message is BUILT through db.lead_priority.can_request_more and db.near_match.can_invite; the tests set them with
monkeypatch. Callback fixed by the gate: rb:nm:<request tail>.
Lives in this folder (not tests/acceptance/near_match) on purpose: this world leaves shared state that breaks the
LEADPRIO-based near_match world when it runs first; pytest runs near_match/ before ux_renter_bot/.
"""
import pytest

from uxr2_harness import (  # noqa: F401
    RENTER_TG, Session, app, booked_lang, datas_of, open_ask_any, press_data, prod, renter_bubble, rw, text_of, tx,
    walk, web_urls_of)
from uxr_harness import datas, labels, rows  # noqa: E402

NEAR_SENT = "All agents with exact matches have replied."   # RENTERCOPY 07/12 B13
OPEN_SENT = ("Your request is still open; we'll tell you as soon as a new home comes in. "
             "For more homes, widen your criteria.")
LANGS = ("en", "vi", "ru", "zh", "ko")


def _tail(rid):
    return rid[3:]


def _state(monkeypatch, near_ok, more_ok=False):
    lp = prod("db.lead_priority")
    more = ({"ok": True, "match_request_id": "x", "round": 1, "cap": 5} if more_ok
            else {"ok": False, "reason": "no_broker"})
    monkeypatch.setattr(lp, "can_request_more", lambda *a, **k: dict(more))
    near = prod("db.near_match")
    got = {"ok": True, "count": 3, "uses": 0} if near_ok else {"ok": False, "reason": "no_near"}
    monkeypatch.setattr(near, "can_invite", lambda *a, **k: dict(got))


def _answered(app, rw, monkeypatch, near_ok=True, more_ok=False):
    s = booked_lang(app, rw, "en")
    sess = Session(app, rw, s)
    open_ask_any(sess)
    _state(monkeypatch, near_ok, more_ok)
    seen, _taps = walk(sess, "disliked")
    assert len(seen) == 2, f"harness: both homes answered: {seen}"
    press_data(sess, "rb:dx:")
    return s, sess


def test_none_liked_without_exact_brokers_offers_the_close_invite(app, rw, monkeypatch):
    s, sess = _answered(app, rw, monkeypatch, near_ok=True)
    body, found = text_of(sess.screen), datas_of(sess.screen)
    assert NEAR_SENT in body, f"5.2 invite sentence: {body!r}"
    assert f"rb:nm:{_tail(s.rid)}" in found, f"Invite close matches = rb:nm:<tail>: {found}"
    assert not any(d.startswith("rb:mo:") for d in found), f"never both buttons: {found}"
    assert f"rb:ds:{_tail(s.rid)}" in found and any("/request/" + s.rid in u for u in web_urls_of(sess.screen)), \
        "Edit request (web) and Stop stay"


def test_find_more_still_wins_when_the_round_is_full(app, rw, monkeypatch):
    s, sess = _answered(app, rw, monkeypatch, near_ok=True, more_ok=True)
    found = datas_of(sess.screen)
    assert f"rb:mo:{_tail(s.rid)}" in found and not any(d.startswith("rb:nm:") for d in found), \
        f"Find more, not the close invite: {found}"


def test_no_close_brokers_keeps_the_still_open_sentence(app, rw, monkeypatch):
    _s, sess = _answered(app, rw, monkeypatch, near_ok=False)
    assert OPEN_SENT in text_of(sess.screen)
    assert not any(d.startswith("rb:nm:") for d in datas_of(sess.screen))


def test_tap_invites_once_and_locks(app, rw, monkeypatch):
    s, sess = _answered(app, rw, monkeypatch, near_ok=True)
    rules = prod("renter.renter_rules")
    calls = []

    def fake(*a, **k):
        calls.append(a)
        return {"ok": True, "invited": 3, "round": 2}
    monkeypatch.setattr(rules, "invite_near", fake)
    renter, q = renter_bubble(rw, sess.screen, "en")
    renter.tap(q, f"rb:nm:{_tail(s.rid)}")
    assert len(calls) == 1, f"one call to renter_rules.invite_near: {len(calls)}"
    assert labels(q) == ["✓ 3 agents invited"], f"type G lock, en label: {labels(q)}"
    renter.tap(q, f"rb:nm:{_tail(s.rid)}")
    assert len(calls) == 1, "a second tap invites nobody"


def test_tap_after_the_state_changed_turns_into_still_open_unlocked(app, rw, monkeypatch):
    s, sess = _answered(app, rw, monkeypatch, near_ok=True)
    _state(monkeypatch, near_ok=False)
    monkeypatch.setattr(prod("renter.renter_rules"), "invite_near",
                        lambda *a, **k: {"ok": False, "reason": "no_near"})
    renter, q = renter_bubble(rw, sess.screen, "en")
    renter.tap(q, f"rb:nm:{_tail(s.rid)}")
    assert OPEN_SENT in (q.text or ""), f"becomes the still-open sentence: {q.text!r}"
    assert not any(label.startswith("✓ ") for label in labels(q)), f"not locked: {labels(q)}"
    bad = {tx("stale", "en"), tx("error_generic", "en")}
    assert not any(t in bad for t in renter.toasts()), f"no error toast: {renter.toasts()}"


# ---------------------------------------------------------------- wording
KEYS = ("near_invite_prompt", "btn_near_invite", "near_invite_done", "near_label_price", "near_label_area")


@pytest.mark.parametrize("key", KEYS)
def test_new_keys_exist_in_five_languages(key):
    texts = prod("renter.renter_text")._TEXT
    missing = [lang for lang in LANGS if not texts[lang].get(key)]
    assert not missing, f"{key}: missing in {missing}"
    assert texts["vi"][key] != texts["en"][key], f"{key}: vi is not translated"


def test_en_master_sentences_follow_the_spec():
    en = prod("renter.renter_text")._TEXT["en"]
    assert en["near_invite_prompt"].startswith(NEAR_SENT), en["near_invite_prompt"]
    for key, holes in (("near_invite_prompt", ("{n}", "{pct}")), ("near_invite_done", ("{n}",)),
                       ("near_label_price", ("{amount}", "{pct}")), ("near_label_area", ("{district}", "{wanted}"))):
        assert all(h in en[key] for h in holes), f"{key} keeps {holes}: {en[key]!r}"
    assert en["near_label_price"].startswith("Close match") and en["near_label_area"].startswith("Close match")
