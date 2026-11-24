"""UX bot khách đợt 1, section 1: nothing is written before the renter confirms.
Spec: docs/specs/ux-renter-bot-2026-11-24.md section 1 (rb:kc, rb:kp from /kho, rb:edit, /start with a draft).

ACCEPTANCE FILE (rule R21): written by the gate. The coder must not edit, rename, skip or xfail anything in this
folder; make the tests pass by changing product code only.

Fixed by the gate (see uxr_harness.py): callback rb:back:<token> (↩ Back, last row first) and rb:no:<token> (Cancel,
last row second) on the Rewrite screen; i18n key "draft_dropped" for the /start sentence of 1.4.
"Tells the brokers" is measured as a call of renter_rules.close_request_for (the one function that cancels the booked
visits and queues the broker notices, renter_rules.py close_request_for).

KNOWN CONFLICT (report to the coordinator, do not edit): tests/acceptance/kho_public/test_kho_start.py
test_close_old_and_create_new_goes_through_the_close_function_and_stays_one_open_request asserts the old request is
closed right after rb:kc, and test_open_request_asks_with_two_buttons_and_never_attaches_alone asserts the pin right
after rb:kp. Spec 1.1 / 1.2 reverse both.
"""

from uxr_harness import (  # noqa: F401
    FULL_EN, KHO_CODE, KHO_LID, UID, Renter, confirm_card, data_with, datas, draft_of, kho_links, kho_to_confirm,
    open_requests, pins, prod, rows, rw, seed_kho, spy, status_of, world)


def _kho_with_open_request(world, monkeypatch):
    seed_kho(world)
    old = world.request(tg=UID, lang="en", bridge=False)
    closes = spy(monkeypatch, prod("renter.renter_rules"), "close_request_for")
    renter = Renter(world, UID, "en")
    renter.start(KHO_CODE)
    q = renter.newest_with("rb:kn:")
    assert q is not None, "harness: /start k_<code> with an open request offers attach / new"
    return old, closes, renter, q


def _close_and_new(world, monkeypatch):
    old, closes, renter, q = _kho_with_open_request(world, monkeypatch)
    renter.tap(q, "rb:kn:" + KHO_CODE)
    kc = data_with(q, "rb:kc:")
    renter.tap(q, kc)
    return old, closes, renter


# ---------------------------------------------------------------- 1.1 rb:kc

def test_close_old_and_new_only_builds_a_draft_and_the_old_request_stays_open(world, monkeypatch):
    old, closes, renter = _close_and_new(world, monkeypatch)
    assert closes == [], "rb:kc must not close the old request, cancel its visits or tell brokers before rb:ok"
    assert status_of(world, old) == "open", "the old request stays open until the new draft is confirmed"
    draft = draft_of()
    assert draft and draft["parsed_fields"].get("district") == "Hải Châu", "rb:kc builds the new kho draft"


def test_close_old_and_new_then_cancel_keeps_the_old_request(world, monkeypatch):
    old, closes, renter = _close_and_new(world, monkeypatch)
    card = kho_to_confirm(renter, renter.newest_with("rb:kw:"))
    renter.tap(card, data_with(card, "rb:no:"))
    assert closes == [], "cancelling the new draft must not close anything"
    assert status_of(world, old) == "open", "after Cancel the old request is untouched"


def test_close_old_and_new_closes_the_old_request_only_when_the_draft_is_confirmed(world, monkeypatch):
    old, closes, renter = _close_and_new(world, monkeypatch)
    assert closes == [], "nothing is closed at rb:kc (spec 1.1)"
    card = kho_to_confirm(renter, renter.newest_with("rb:kw:"))
    renter.tap(card, data_with(card, "rb:ok:"))
    assert closes == [(UID, old)], f"rb:ok closes the old request once through close_request_for: {closes}"
    assert status_of(world, old) == "closed"
    still_open = open_requests(world)
    assert len(still_open) == 1 and still_open[0] != old, f"exactly one open request, the new one: {still_open}"


def test_close_old_and_new_at_the_weekly_limit_keeps_the_old_request(world, monkeypatch):
    """Gate 24/11: if the new request cannot be created (weekly limit), confirming must not close the old one first -
    otherwise the renter is left with no open request at all."""
    rules = prod("renter.renter_rules")
    real_get = rules.settings.get
    monkeypatch.setattr(rules.settings, "get",
                        lambda key, *a, **k: 1 if key == "RENTER_REQUESTS_PER_WEEK" else real_get(key, *a, **k))
    old, closes, renter = _close_and_new(world, monkeypatch)
    card = kho_to_confirm(renter, renter.newest_with("rb:kw:"))
    renter.tap(card, data_with(card, "rb:ok:"))
    assert closes == [], f"at the weekly limit the old request must not be closed: {closes}"
    assert status_of(world, old) == "open", "the renter keeps the old request when the new one cannot be made"


# ---------------------------------------------------------------- 1.2 rb:kp (kho, attach to the open request)

def test_attach_from_kho_writes_no_pin_and_no_kho_link_before_send(world, monkeypatch):
    _old, _closes, renter, q = _kho_with_open_request(world, monkeypatch)
    renter.tap(q, "rb:kp:" + KHO_CODE)
    assert draft_of() and draft_of()["step"] == "kho_when", "setup: attach opens the kho draft (times first)"
    assert pins(world) == [], f"rb:kp must not pin the home before the renter sends: {pins(world)}"
    assert kho_links(world) == [], f"rb:kp must not link the request to the kho entry before send: {kho_links(world)}"


def test_attach_from_kho_then_cancel_leaves_no_pin(world, monkeypatch):
    _old, _closes, renter, q = _kho_with_open_request(world, monkeypatch)
    renter.tap(q, "rb:kp:" + KHO_CODE)
    card = kho_to_confirm(renter, renter.newest_with("rb:kw:"))
    renter.tap(card, data_with(card, "rb:no:"))
    assert pins(world) == [] and kho_links(world) == [], "a cancelled attach leaves no pin and no kho link"


def test_guard_attach_from_kho_then_send_pins_the_home(world, monkeypatch):          # GUARD
    _old, _closes, renter, q = _kho_with_open_request(world, monkeypatch)
    renter.tap(q, "rb:kp:" + KHO_CODE)
    card = kho_to_confirm(renter, renter.newest_with("rb:kw:"))
    renter.tap(card, data_with(card, "rb:ok:"))
    assert [r["target"] for r in pins(world)] == ["kho:" + KHO_LID]


# ---------------------------------------------------------------- 1.3 rb:edit

def test_rewrite_keeps_the_draft_fields_until_new_text(world):
    renter = Renter(world, UID, "en")
    card = confirm_card(renter)
    before = dict(draft_of()["parsed_fields"])
    assert before.get("max_price"), "setup: the typed request was read"
    renter.tap(card, data_with(card, "rb:edit:"))
    after = draft_of()
    assert after is not None, "the draft must still exist after Rewrite"
    assert after["parsed_fields"] == before, \
        f"Rewrite must keep the old fields until new text arrives: before {before}, after {after['parsed_fields']}"


def test_rewrite_back_returns_to_the_same_confirm_card(world):
    renter = Renter(world, UID, "en")
    card = confirm_card(renter)
    card_text, fields = card.text, dict(draft_of()["parsed_fields"])
    renter.tap(card, data_with(card, "rb:edit:"))
    last = rows(card)[-1] if rows(card) else []
    back = [d for _l, d in last if d and d.startswith("rb:back:")]
    assert back, f"the Rewrite screen has [↩ Back][Cancel]; last row is {last}"
    renter.tap(card, back[0])
    assert any(d.startswith("rb:ok:") for d in datas(card)), f"Back shows the confirm card again: {rows(card)}"
    assert card.text == card_text, "Back shows the SAME confirm card text"
    draft = draft_of()
    assert draft["step"] == "confirm" and draft["parsed_fields"] == fields, "Back restores the confirm step and fields"


# ---------------------------------------------------------------- 1.4 /start with a draft and an open request

def _texts(entries):
    return "\n".join(str(e.get("text") or "") for e in entries)


def _has_key():
    return "draft_dropped" in prod("renter.renter_text").KINDS


def test_start_with_unfinished_draft_and_open_request_says_the_draft_was_dropped(world):
    world.request(tg=UID, lang="en", bridge=False)
    prod("db.renter").save_draft(UID, "tok1", "confirm", {"max_price": 9_000_000}, "studio Hai Chau 9tr", "en",
                                 world.clock.t)
    out = Renter(world, UID, "en").start()
    assert draft_of() is None, "setup: /start still drops the draft when a request is open"
    assert _has_key(), "renter_text needs the new key 'draft_dropped' (5 languages), spec 1.4"
    sentence = prod("renter.renter_text").get("draft_dropped", "en")
    assert sentence in _texts(out), f"/start must say the unfinished draft was dropped; replies: {_texts(out)!r}"


def test_draft_dropped_sentence_exists_in_all_five_languages(world):
    assert _has_key(), "renter_text needs the new key 'draft_dropped', spec 1.4"
    get = prod("renter.renter_text").get
    en = get("draft_dropped", "en")
    for lang in ("vi", "ru", "zh", "ko"):
        assert get("draft_dropped", lang) and get("draft_dropped", lang) != en, f"draft_dropped not translated: {lang}"


def test_guard_start_with_open_request_and_no_draft_shows_the_request(world):          # GUARD
    rid = world.request(tg=UID, lang="en", bridge=False)
    out = Renter(world, UID, "en").start()
    assert any(d == "rb:close:" + rid for e in out for d in datas(e["bubble"])), "the open request card is shown"
    if _has_key():
        assert prod("renter.renter_text").get("draft_dropped", "en") not in _texts(out), "no draft, no draft notice"


# ---------------------------------------------------------------- GUARD: posting still works

def test_guard_confirm_still_creates_the_request(world):          # GUARD
    renter = Renter(world, UID, "en")
    card = confirm_card(renter)
    renter.tap(card, data_with(card, "rb:ok:"))
    assert len(open_requests(world)) == 1, "rb:ok on a typed draft creates one open request"
