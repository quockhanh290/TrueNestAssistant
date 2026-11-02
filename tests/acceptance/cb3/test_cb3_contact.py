"""CB3 spec 13b: the only non-number contact channel is telegram. An empty telegram box takes the account username
from initData; no username is a field error. Zalo and WhatsApp take numbers only, so '@name' is refused."""
import hashlib
import hmac
import json
import time
from urllib.parse import urlencode

import pytest

from cb3_harness import (CONTACT, RENTER_TG, SALE_TOKEN, SCHED, SLOTS, app, post_times, pick_homes, rw, L, T)


def init_with(user_extra, token=SALE_TOKEN, uid=RENTER_TG):
    user = {"id": uid, "first_name": "T", **user_extra}
    data = {"auth_date": str(int(time.time())), "query_id": "AAH_test", "user": json.dumps(user, separators=(",", ":"))}
    check = "\n".join(f"{k}={v}" for k, v in sorted(data.items()))
    secret = hmac.new(b"WebAppData", token.encode(), hashlib.sha256).digest()
    data["hash"] = hmac.new(secret, check.encode(), hashlib.sha256).hexdigest()
    return urlencode(data)


def ready(app, rw):
    rid, _, _ = rw.scene()
    pick_homes(app, rid, L, T)
    return rid


def send(app, rid, contact, channel="telegram", init=None):
    body = {"slots": list(SLOTS), "channel": channel}
    if contact is not None:
        body["contact"] = contact
    return app.call("POST", SCHED + rid, uid=RENTER_TG, body=body, init=init)


@pytest.mark.parametrize("empty", ["", None, "   "], ids=["empty", "missing", "blank"])
def test_an_empty_telegram_box_takes_the_username_of_the_account(app, rw, empty):
    rid = ready(app, rw)
    status, body = send(app, rid, empty, init=init_with({"username": "hoa_thue"}))
    assert status == 200, body
    row = rw.rr(rid)
    assert row["phone"] == "@hoa_thue" and row["contact_channel"] == "telegram" and row["status"] == "chosen"


def test_an_empty_telegram_box_and_an_account_without_username_is_a_field_error(app, rw):
    rid = ready(app, rw)
    before = rw.snapshot(rid)
    status, body = send(app, rid, "", init=init_with({}))
    assert status == 400 and body.get("error") == "bad_field", (status, body)
    assert rw.snapshot(rid) == before


def test_a_typed_telegram_name_wins_over_the_account_username(app, rw):
    rid = ready(app, rw)
    assert send(app, rid, "@other_name", init=init_with({"username": "hoa_thue"}))[0] == 200
    assert rw.rr(rid)["phone"] == "@other_name"


@pytest.mark.parametrize("channel", ["zalo", "whatsapp"])
@pytest.mark.parametrize("typed", ["@hoa_thue", "hoa_thue"], ids=["at name", "bare name"])
def test_zalo_and_whatsapp_refuse_a_name_and_change_nothing(app, rw, channel, typed):
    rid = ready(app, rw)
    before = rw.snapshot(rid)
    status, body = send(app, rid, typed, channel=channel, init=init_with({"username": "hoa_thue"}))
    assert status == 400 and body.get("error") == "bad_field", (status, body)
    assert rw.snapshot(rid) == before


@pytest.mark.parametrize("channel", ["zalo", "whatsapp", "phone"])
def test_a_number_channel_with_an_empty_box_does_not_fall_back_to_the_username(app, rw, channel):
    rid = ready(app, rw)
    status, body = send(app, rid, "", channel=channel, init=init_with({"username": "hoa_thue"}))
    assert status == 400 and body.get("error") == "bad_field", (status, body)
