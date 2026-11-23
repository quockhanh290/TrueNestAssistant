"""KHO-RULE harness for "Xin xem" of a home with several prices (decisions 14, 18, 22, 23). Spec 2.M, 4.5.

The real routes are walked: stock -> ask -> offers -> save -> times -> the broker's /pick and confirm.
ACCEPTANCE FILE: the coder must not edit, rename, skip or xfail anything in this folder; change product code only.
"""
from types import SimpleNamespace

from khorule_renter_harness import (  # noqa: F401
    INCOMPLETE, L, M, OFFERS, RENTER_TG, STOCK, T, THIRD, app, ask, no_ops_send, offered, pair, prod, put, rw, sql,
    walk_dicts,
)
from cb3_harness import (  # noqa: F401
    BROKER_TOKEN, NAMES, OTHER_TG, PHONES, PICK, SLOTS, decline, leaks, post_times, together, view,
)


def named(rw):
    for uid, number in PHONES.items():
        rw.named_broker(uid, phone=number)


def ask_all(app, rid, uid=RENTER_TG):
    status, body = app.call("GET", STOCK + rid, uid=uid)
    assert status == 200 and body["items"], (status, body)
    status, answer = ask(app, rid, [item["key"] for item in body["items"]], uid=uid)
    assert status == 200, (status, answer)


def resave(app, rid, uid=RENTER_TG):
    """What the offers screen does on its button: it posts the keys of the visible ticked cards."""
    status, body = app.call("GET", OFFERS + rid, uid=uid)
    assert status == 200, (status, body)
    keys = list(dict.fromkeys(d["key"] for d in walk_dicts(body) if "key" in d and d.get("in_shortlist")))
    assert keys, "the asked home must be ticked on the offers screen"
    status, body = app.call("POST", OFFERS + rid + "/shortlist", uid=uid, body={"keys": keys})
    assert status == 200, (status, body)
    return keys


def scheduled(app, rw, low=11 * M, high=12 * M, save=False, build=None, **over):
    """The renter asked for the home and sent times. save=True also walks the save of the offers screen."""
    named(rw)
    dear, cheap = build(rw) if build else pair(rw, low, high, **over)
    rid = rw.request()
    ask_all(app, rid)
    if save:
        resave(app, rid)
    status, body = post_times(app, rid)
    assert status == 200, (status, body)
    return SimpleNamespace(rid=rid, dear=dear, cheap=cheap, slots=list(SLOTS))


def confirm_at(app, rid, uid, slot, agreed=None, chosen=None):
    body = {"slot_at": slot}
    if chosen is not None:
        body["listing_ids"] = chosen
    if agreed is not None:
        body["agreed_prices"] = agreed
    return app.call("POST", PICK + rid + "/confirm", uid=uid, token=BROKER_TOKEN, body=body)


def homes(app, rid, uid):
    status, body = view(app, rid, uid)
    assert status == 200 and body["homes"], (status, body)
    return body["homes"]


def refused(app, rw, rid, uid, slot, agreed=None, chosen=None):
    """A refusal writes nothing and tells nothing about the renter."""
    before = rw.snapshot(rid)
    assert before["intents"], "fixture: the broker was asked"
    status, body = confirm_at(app, rid, uid, slot, agreed, chosen)
    assert status in (400, 409), (status, body)
    assert rw.snapshot(rid) == before
    assert not leaks(body), body
    return status, body


def agreements(rw, rid, uid):
    rw.table("renter_ask_prices")
    rows = rw.q("SELECT * FROM renter_ask_prices WHERE request_id=? AND broker_id=?", rid, uid)
    return {r["listing_id"]: r["agreed_price_vnd"] for r in rows if r["agreed_price_vnd"] is not None}


def of_other_broker(uid, lid):
    return [NAMES[uid], PHONES[uid], str(uid), "user%s" % uid, lid]
