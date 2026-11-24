"""ACCEPTANCE FILE: the coder must not edit, rename, skip or xfail anything in this folder; change product code only.

KHO-A1 bot = web: the bot's one-step "Xin xem" leaves the same database facts as the mini app path
(POST stock ask + POST schedule) for the same home, times and contact. Spec .coord/kho-a1/spec.md section 4.
"""
import pathlib

from kho_a1_harness import (  # noqa: F401
    CONTACT, L, RENTER_TG, T, Chat, afternoon_slots, app, ask, code_of, facts, go_to_confirm_by_telegram, no_ops_send,
    pair, pick_times, post, post_times, prod, rw, stock_ok,
)

ROOT = pathlib.Path(__file__).resolve().parents[3]


def _bot_by_phone(rw, lid):
    chat = Chat(rw, username=None)
    chat.start(code_of(lid))
    pick_times(chat, (1, "a"))
    chat.tap(f"rb:kx:{chat.token()}:phone")
    chat.say(CONTACT)
    post(chat)
    request = chat.active()
    assert request, "the bot made no request"
    return request["id"]


def _web(app, rw):
    rid = rw.request(tg=RENTER_TG, lang="en")
    [item] = stock_ok(app, rid, uid=RENTER_TG)["items"]
    status, body = ask(app, rid, [item["key"]], uid=RENTER_TG)
    assert status == 200, body
    status, body = post_times(app, rid, afternoon_slots(1), "phone", CONTACT, uid=RENTER_TG)
    assert status == 200, body
    return rid


def test_bot_and_web_leave_the_same_facts(app, rw):
    dear, cheap = pair(rw)
    web = facts(rw, _web(app, rw))
    assert web["asks"] and sorted(b for b, *_ in web["asks"]) == [L, T], "fixture: the web path reached both"
    bot = facts(rw, _bot_by_phone(rw, dear))
    assert bot == web


def test_the_bot_goes_through_the_two_web_functions(rw, monkeypatch):
    """One rule, one place: the bot calls renter_stock.ask and renter_schedule.save_schedule, it does not copy them."""
    dear, _ = pair(rw)
    stock, schedule = prod("renter.renter_stock"), prod("renter.renter_schedule")
    calls = []
    real_ask, real_save = stock.ask, schedule.save_schedule
    monkeypatch.setattr(stock, "ask", lambda *a, **k: (calls.append("ask"), real_ask(*a, **k))[1])
    monkeypatch.setattr(schedule, "save_schedule",
                        lambda *a, **k: (calls.append(("save", sorted((a[2] if len(a) > 2 else k["body"])["slots"]))),
                                         real_save(*a, **k))[1])
    chat = Chat(rw)
    chat.start(code_of(dear))
    go_to_confirm_by_telegram(chat)
    post(chat)
    assert calls == ["ask", ("save", afternoon_slots(1))], calls


def test_the_bot_file_holds_no_copy_of_the_send_rules():
    source = (ROOT / "renter" / "feat_renter.py").read_text(encoding="utf-8")
    for needle in ("renter_viewing_ask", "INSERT INTO renter_shortlist", "INSERT INTO renter_contact_intents",
                   "INSERT INTO renter_availability"):
        assert needle not in source, needle
    assert (ROOT / "renter" / "renter_kho_ask.py").exists(), "the shared function lives in renter/renter_kho_ask.py"
    assert callable(getattr(prod("renter.renter_kho_ask"), "send_from_kho", None))
    assert callable(getattr(prod("db.viewing_bands"), "slots_for_bands", None))
