"""UX bot khách đợt 2, section 5.4 (decision D5, Khanh 25/11): the renter liked none of the homes.
Spec: docs/specs/ux-renter-bot-2026-11-24.md "## 5.4 Không ưng căn nào".

ACCEPTANCE FILE (rule R21): written by the gate. The coder must not edit, rename, skip or xfail anything in this
folder; make the tests pass by changing product code only.

CALLBACK NAME FIXED BY THE GATE (spec 5.4): rb:mo:<request tail> = "Find more" (one more broker round).
World: S9ONE/CB3, broker Linh's viewing with two homes, en renter. The round state is read when the message is BUILT
through db.lead_priority.can_request_more; the tests set it with monkeypatch (a full round with a broker left is not
reachable in this sample). For "Find more" the real renter_rules.request_more runs (spied, not stubbed) and really
writes lead_rounds; db.gate.is_unlimited is set True so its own "round is full" check lets it through.
"""
import json

import pytest

from uxr2_harness import (  # noqa: F401
    L, RENTER_TG, Session, app, booked_lang, callbacks, datas_of, open_ask_any, press_data, prod, renter_bubble, rw,
    text_of, tx, walk, web_urls_of)
from uxr_harness import datas, labels, rows  # noqa: E402

OK_SENT = "You didn't like any of these homes. Shall we look for more?"
OPEN_SENT = ("Your request is still open; we'll tell you as soon as a new home comes in. "
             "For more homes, widen your criteria.")
LANGS = ("en", "vi", "ru", "zh", "ko")


def _set_round(monkeypatch, rw, rid, ok):
    lp = prod("db.lead_priority")
    mr = json.loads(rw.q("SELECT match_request_ids FROM renter_requests WHERE id=?", rid)[0]["match_request_ids"])[0]
    result = ({"ok": True, "match_request_id": mr, "round": 1, "cap": 5} if ok
              else {"ok": False, "reason": "not_full"})
    monkeypatch.setattr(lp, "can_request_more", lambda *a, **k: dict(result))
    return mr


def _viewing(app, rw):
    s = booked_lang(app, rw, "en")
    sess = Session(app, rw, s)
    open_ask_any(sess)
    return s, sess


def _answered(app, rw, monkeypatch, verdicts, ok=True, done=True):
    s, sess = _viewing(app, rw)
    _set_round(monkeypatch, rw, s.rid, ok)
    seen, _taps = walk(sess, verdicts)
    assert len(seen) == 2, f"harness: both homes answered: {seen}"
    if done:
        press_data(sess, "rb:dx:")
    return s, sess


def _open_requests(rw):
    return [r["id"] for r in rw.q("SELECT id, status FROM renter_requests WHERE renter_telegram_id=?", RENTER_TG)
            if r["status"] not in ("closed", "expired")]


def _rounds(rw, mr):
    return rw.q("SELECT COUNT(*) AS n FROM lead_rounds WHERE match_request_id=?", mr)[0]["n"]


def _tail(rid):
    return rid[3:]


# ---------------------------------------------------------------- 1. full round: Find more

def test_none_liked_full_round_offers_find_more_edit_request_and_stop(app, rw, monkeypatch):
    s, sess = _answered(app, rw, monkeypatch, "disliked", ok=True)
    body, found = text_of(sess.screen), datas_of(sess.screen)
    assert OK_SENT in body, f"after Done with no liked home the message says {OK_SENT!r}: {body!r}"
    assert tx("debrief_done", "en") not in body, f"the sentence replaces the summary: {body!r}"
    assert f"rb:mo:{_tail(s.rid)}" in found, f"Find more = rb:mo:<tail>: {found}"
    assert f"rb:ds:{_tail(s.rid)}" in found, f"Stop = rb:ds:<tail>: {found}"
    assert any("/request/" + s.rid in url for url in web_urls_of(sess.screen)), \
        f"Edit request is a web button to /request/<rid>: {web_urls_of(sess.screen)}"


def test_find_more_opens_one_round_locks_and_a_second_tap_opens_none(app, rw, monkeypatch):
    s, sess = _answered(app, rw, monkeypatch, "disliked", ok=True)
    mr = _set_round(monkeypatch, rw, s.rid, ok=True)
    monkeypatch.setattr(prod("db.gate"), "is_unlimited", lambda *a, **k: True)
    rules = prod("renter.renter_rules")
    opened, real = [], rules.request_more

    def counted(*a, **k):
        opened.append(a)
        return real(*a, **k)
    monkeypatch.setattr(rules, "request_more", counted)
    senders = [r["responder_broker_id"] for r in rw.q(
        "SELECT DISTINCT responder_broker_id FROM match_responses WHERE request_id=?", mr)]
    to_senders = lambda: rw.q("SELECT COUNT(*) AS n FROM send_queue WHERE broker_id IN (%s)"   # noqa: E731
                              % ",".join("?" * len(senders)), *senders)[0]["n"] if senders else 0
    open_before, rounds_before, sent_before = _open_requests(rw), _rounds(rw, mr), to_senders()
    renter, q = renter_bubble(rw, sess.screen, "en")
    mo = [d for d in datas(q) if d.startswith("rb:mo:")]
    assert mo, f"Find more (rb:mo) on the message: {rows(q)}"
    renter.tap(q, mo[0])
    assert len(opened) == 1, f"Find more calls renter_rules.request_more once: {len(opened)}"
    assert _rounds(rw, mr) == rounds_before + 1, f"exactly one more round: {rounds_before} -> {_rounds(rw, mr)}"
    assert len(labels(q)) == 1 and labels(q)[0].startswith("✓ "), f"type G: only the ✓ button stays: {labels(q)}"
    renter.tap(q, mo[0])
    assert len(opened) == 1 and _rounds(rw, mr) == rounds_before + 1, "a second tap must not open another round"
    assert _open_requests(rw) == open_before, "Find more creates no request and closes none"
    assert to_senders() == sent_before, f"brokers who already sent homes get no new lead: {senders}"


def test_find_more_check_label_says_five_more_agents_invited(app, rw, monkeypatch):
    s, sess = _answered(app, rw, monkeypatch, "disliked", ok=True)
    monkeypatch.setattr(prod("renter.renter_rules"), "request_more", lambda *a, **k: {"ok": True, "round": 2, "cap": 10})
    renter, q = renter_bubble(rw, sess.screen, "en")
    renter.tap(q, f"rb:mo:{_tail(s.rid)}")
    assert labels(q) == ["✓ 5 more agents invited"], f"en check label: {labels(q)}"


# ---------------------------------------------------------------- 2. round not full

def test_none_liked_round_not_full_says_still_open_with_two_buttons(app, rw, monkeypatch):
    s, sess = _answered(app, rw, monkeypatch, "disliked", ok=False)
    body, found = text_of(sess.screen), datas_of(sess.screen)
    assert OPEN_SENT in body, f"round not full: {OPEN_SENT!r}: {body!r}"
    assert not any(d.startswith("rb:mo:") for d in found), f"no Find more when the round is not full: {found}"
    assert f"rb:ds:{_tail(s.rid)}" in found and any("/request/" + s.rid in u for u in web_urls_of(sess.screen)), \
        f"Edit request (web) + Stop: {found} {web_urls_of(sess.screen)}"


# ---------------------------------------------------------------- 3. state changed between build and tap

def test_find_more_when_the_round_is_no_longer_full_turns_into_still_open_unlocked(app, rw, monkeypatch):
    s, sess = _answered(app, rw, monkeypatch, "disliked", ok=True)
    _set_round(monkeypatch, rw, s.rid, ok=False)
    monkeypatch.setattr(prod("renter.renter_rules"), "request_more",
                        lambda *a, **k: {"ok": False, "reason": "not_full"})
    renter, q = renter_bubble(rw, sess.screen, "en")
    renter.tap(q, f"rb:mo:{_tail(s.rid)}")
    assert OPEN_SENT in (q.text or ""), f"the message becomes the still-open sentence: {q.text!r}"
    assert not any(d.startswith("rb:mo:") for d in datas(q)) and f"rb:ds:{_tail(s.rid)}" in datas(q), \
        f"two buttons (Edit request web + Stop), no Find more: {rows(q)}"
    assert not any(label.startswith("✓ ") for label in labels(q)), f"not locked (no ✓ row): {labels(q)}"
    bad = {tx("stale", "en"), tx("error_generic", "en")}
    assert not any(t in bad for t in renter.toasts()), f"no error toast: {renter.toasts()}"


# ---------------------------------------------------------------- 4-5. which answers count

def test_one_liked_home_keeps_the_summary_and_no_new_sentence(app, rw, monkeypatch):
    _s, sess = _answered(app, rw, monkeypatch, ["liked", "disliked"], ok=True)
    body = text_of(sess.screen)
    assert OK_SENT not in body and OPEN_SENT not in body, f"one liked home: no 'none liked' sentence: {body!r}"
    assert tx("debrief_done", "en") in body, f"the usual summary stays (5.1 thanks + summary): {body!r}"
    assert [b for b in web_urls_of(sess.screen) if "/offers/" in b], f"See more homes stays: {web_urls_of(sess.screen)}"


def test_could_not_view_is_ignored_and_one_disliked_is_enough(app, rw, monkeypatch):
    _s, sess = _answered(app, rw, monkeypatch, ["not_viewed", "disliked"], ok=True)
    assert OK_SENT in text_of(sess.screen), f"not_viewed + disliked counts as none liked: {text_of(sess.screen)!r}"


def test_only_could_not_view_gets_no_new_sentence(app, rw, monkeypatch):
    s, sess = _answered(app, rw, monkeypatch, ["not_viewed", "not_viewed"], ok=True, done=False)
    shown = [text_of(sess.screen)]
    for extra in (0, 150):
        sess.at(rw.clock.t + extra)
        shown += [c["text"] for c in sess.tick()]
    assert not any(OK_SENT in t or OPEN_SENT in t for t in shown), f"no verdict at all: no new sentence: {shown}"


# ---------------------------------------------------------------- 6. automatic summary

def test_automatic_summary_also_says_none_liked(app, rw, monkeypatch):
    s, sess = _answered(app, rw, monkeypatch, "disliked", ok=True, done=False)
    calls = []
    for extra in (125, 300):
        sess.at(rw.clock.t + extra)
        calls += sess.tick()
    found = [c for c in calls if OK_SENT in c["text"]]
    assert len(found) == 1, f"the automatic summary (2 minutes, no Done) says {OK_SENT!r}: {[c['text'][:60] for c in calls]}"
    assert f"rb:mo:{_tail(s.rid)}" in callbacks(found[0]) and f"rb:ds:{_tail(s.rid)}" in callbacks(found[0]), \
        f"Find more + Stop on the automatic message: {callbacks(found[0])}"


# ---------------------------------------------------------------- wording in five languages

def _key_of(sentence):
    table = prod("renter.renter_text")._TEXT["en"]
    keys = [k for k, v in table.items() if v == sentence]
    assert keys, f"no en line equals {sentence!r} (spec 5.4 en master)"
    return keys[0]


@pytest.mark.parametrize("sentence", [OK_SENT, OPEN_SENT])
def test_new_sentences_exist_in_five_languages(sentence):
    key = _key_of(sentence)
    texts = prod("renter.renter_text")._TEXT
    missing = [lang for lang in LANGS if not texts[lang].get(key)]
    assert not missing, f"{key}: missing in {missing}"
    assert texts["vi"][key] != texts["en"][key], f"{key}: vi is not translated: {texts['vi'][key]!r}"
