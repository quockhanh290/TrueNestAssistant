"""V3-API5 acceptance (spec docs/design/v3-api5-spec-2026-11-23.md).

Five small server changes the v3 mini app needs. Written BEFORE the code: every
test is red on main 18643be7 because the feature is missing. Each behaviour is
checked through the real HTTP routes (parity_helpers.web_call starts a real
temporary server) on the per-run temp DB of tests/conftest.py.
"""
import datetime as dt
import hashlib
import json
import os
import time
from contextlib import closing

import pytest

from core import config
import db
from db import vntime
from db.core import connect
from listings import post_template
import parity_helpers


A, B = 77301, 77302


def web_call(method, path, body, broker):
    """parity_helpers.web_call, plus an Idempotency-Key on PUT: PUT /api/deal/<id>
    is an idempotent route and the shared helper only adds the key for POST."""
    if method != "PUT":
        return parity_helpers.web_call(method, path, body, broker)
    import http.client
    import sys
    import threading
    import uuid
    from unittest.mock import patch
    webapp = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "webapp")
    if webapp not in sys.path:
        sys.path.insert(0, webapp)
    import server
    with patch.object(server, "DEV_MODE", True):
        srv = server.Server(("127.0.0.1", 0), server.Handler)
        thread = threading.Thread(target=srv.serve_forever, daemon=True)
        thread.start()
        try:
            path += ("&" if "?" in path else "?") + f"demo=1&broker_id={broker}"
            conn = http.client.HTTPConnection("127.0.0.1", srv.server_address[1], timeout=15)
            try:
                conn.request(method, path, body=json.dumps(body).encode(),
                             headers={"Content-Type": "application/json",
                                      "Idempotency-Key": uuid.uuid4().hex})
                response = conn.getresponse()
                raw = response.read().decode("utf-8", "replace")
            finally:
                conn.close()
        finally:
            srv.shutdown()
            srv.server_close()
            thread.join(timeout=5)
    try:
        return response.status, json.loads(raw)
    except ValueError:
        return response.status, raw
DAY = 86400


def _reset_db_file():
    """Delete the test DB; never a DB outside the temp dir (07/11)."""
    import tempfile
    tmp_root = os.path.normcase(os.path.realpath(tempfile.gettempdir()))
    path = os.path.normcase(os.path.realpath(config.DB_PATH))
    if not path.startswith(tmp_root + os.sep):
        raise RuntimeError(f"refusing to reset a DB outside the temp dir: {config.DB_PATH}")
    os.remove(config.DB_PATH)


@pytest.fixture(autouse=True)
def fresh_db():
    if os.path.exists(config.DB_PATH):
        _reset_db_file()
    db.init_db()
    for broker in (A, B):
        db.get_or_create_broker(broker, str(broker), f"Broker {broker}")
        db.update_broker(broker, tier="pro")


def _sql(query, args=()):
    with closing(connect()) as conn:
        conn.execute(query, args)
        conn.commit()


def _row(query, args=()):
    with closing(connect()) as conn:
        row = conn.execute(query, args).fetchone()
        return dict(row) if row else None


# ------------------------------------------------------------------ 1. xbroker/mine

def _xbroker_request(broker, client_name="Lan", summary="2PN Sơn Trà ≤ 15tr", x2=True):
    from db import match as xmatch
    from db import xbroker
    cid = db.create_client(broker, name=client_name)
    rid = xmatch.create_match_request(broker, cid, summary)
    if x2:
        with closing(connect()) as conn:
            xbroker._ensure(conn)
            conn.execute("INSERT INTO xbroker_posts (request_id, broker_id, client_id, source, created_at)"
                         " VALUES (?, ?, ?, 'web', ?)", (rid, broker, cid, time.time()))
            conn.commit()
    return rid, cid


def test_xbroker_mine_is_empty_for_a_broker_without_requests():
    status, body = web_call("GET", "/api/xbroker/mine", None, A)
    assert status == 200, body
    assert body == {"requests": []}


def test_xbroker_mine_one_row_per_request_with_state_days_and_proposals():
    from db import match as xmatch
    rid, cid = _xbroker_request(A)
    l1 = db.create_listing(B, status="submitted", parsed={"bedrooms": 2, "district": "Sơn Trà"})
    l2 = db.create_listing(B, status="submitted", parsed={"bedrooms": 2, "district": "Sơn Trà"})
    assert xmatch.save_propose_response(rid, B, [l1, l2])
    status, body = web_call("GET", "/api/xbroker/mine", None, A)
    assert status == 200, body
    assert len(body["requests"]) == 1          # one row per REQUEST, not per listing
    row = body["requests"][0]
    assert row["id"] == rid and row["client_id"] == cid
    assert row["client_name"] == "Lan"
    assert row["summary"] == "2PN Sơn Trà ≤ 15tr"
    assert row["request_state"] == "open"
    assert row["days_left"] == 7
    assert row["proposed_total"] == 2


def test_xbroker_mine_closed_and_expired_have_zero_days_left():
    from db import match as xmatch
    closed, _ = _xbroker_request(A, client_name="Đóng")
    xmatch.close_match_request(closed, notify=False)
    expired, _ = _xbroker_request(A, client_name="Hết hạn")
    _sql("UPDATE match_requests SET created_at = ? WHERE id = ?", (time.time() - 8 * DAY, expired))
    status, body = web_call("GET", "/api/xbroker/mine", None, A)
    assert status == 200, body
    by_id = {r["id"]: r for r in body["requests"]}
    assert by_id[closed]["request_state"] == "closed" and by_id[closed]["days_left"] == 0
    assert by_id[expired]["request_state"] == "expired" and by_id[expired]["days_left"] == 0
    assert by_id[closed]["proposed_total"] == 0


def test_xbroker_mine_shows_only_my_xbroker_requests():
    mine, _ = _xbroker_request(A)
    other, _ = _xbroker_request(B, client_name="Khách B")
    legacy, _ = _xbroker_request(A, client_name="Nhóm cũ", x2=False)
    status, body = web_call("GET", "/api/xbroker/mine", None, A)
    assert status == 200, body
    ids = [r["id"] for r in body["requests"]]
    assert ids == [mine]                       # not B's, not the old group-flow request
    status_b, body_b = web_call("GET", "/api/xbroker/mine", None, B)
    assert status_b == 200 and [r["id"] for r in body_b["requests"]] == [other]
    assert legacy not in ids


# ------------------------------------------------------------------ 2. profile

def _area_names():
    status, body = web_call("GET", "/api/area-options", None, A)
    assert status == 200
    return body["districts"], [w["name"] for w in body["wards"]]


def test_profile_old_row_returns_empty_work_areas_and_bio():
    status, body = web_call("GET", "/api/profile", None, A)
    assert status == 200
    assert body["work_areas"] == {"districts": [], "wards": []}
    assert body["bio"] == ""


def test_profile_put_work_areas_and_bio_round_trip():
    districts, wards = _area_names()
    areas = {"districts": [districts[0]], "wards": [wards[0], wards[1]]}
    bio = "  Chuyên căn hộ ven biển Sơn Trà, nhận khách nước ngoài.  "
    status, body = web_call("PUT", "/api/profile", {"fields": {"work_areas": areas, "bio": bio}}, A)
    assert status == 200, body
    status, prof = web_call("GET", "/api/profile", None, A)
    assert status == 200
    assert prof["work_areas"] == areas
    assert prof["bio"] == bio.strip()
    # The other broker is untouched (ownership is the server's r.broker).
    assert web_call("GET", "/api/profile", None, B)[1]["work_areas"] == {"districts": [], "wards": []}


@pytest.mark.parametrize("fields, field", [
    ({"work_areas": {"districts": [], "wards": ["Phường Không Có Thật"]}}, "work_areas"),
    ({"work_areas": {"districts": ["Quận Ma"], "wards": []}}, "work_areas"),
    ({"work_areas": ["Sơn Trà"]}, "work_areas"),
    ({"work_areas": {"districts": "Sơn Trà", "wards": []}}, "work_areas"),
    ({"work_areas": {"districts": [123], "wards": []}}, "work_areas"),
    ({"bio": 42}, "bio"),
    ({"bio": "x" * 301}, "bio"),
], ids=["unknown-ward", "unknown-district", "list-not-object", "string-not-list",
        "number-name", "bio-number", "bio-301"])
def test_profile_bad_work_areas_or_bio_is_400_and_writes_nothing(fields, field):
    status, body = web_call("PUT", "/api/profile", {"fields": fields}, A)
    assert status == 400, body
    assert body.get("field") == field, body
    status, prof = web_call("GET", "/api/profile", None, A)
    assert prof["work_areas"] == {"districts": [], "wards": []} and prof["bio"] == ""


def test_profile_work_areas_cap_is_ten_per_list():
    districts, wards = _area_names()
    assert len(wards) >= 11
    status, body = web_call("PUT", "/api/profile",
                            {"fields": {"work_areas": {"districts": [], "wards": wards[:11]}}}, A)
    assert (status, body.get("field")) == (400, "work_areas"), body
    status, body = web_call("PUT", "/api/profile",
                            {"fields": {"work_areas": {"districts": [], "wards": wards[:10]}}}, A)
    assert status == 200, body


# ------------------------------------------------------------------ 3. post settings

NEW_DEFAULTS = {"default_lang": "vi", "signature": "", "hashtags": False, "default_template": None}
OLD_KEYS = {"location_level": "full", "show_deposit": True, "show_costs": True,
            "show_terms": True, "show_phone": True}
PARSED = {"property_type": "apartment", "bedrooms": 2, "district": "Sơn Trà",
          "price_vnd": 12_000_000, "deposit_months": 1, "primary_phone": "0905123456"}


def _hashtag_lines(text):
    return [ln for ln in text.splitlines()
            if ln.strip() and all(tok.startswith("#") for tok in ln.split())]


def test_post_settings_get_has_new_keys_with_defaults():
    status, body = web_call("GET", "/api/post-settings", None, A)
    assert status == 200
    for key, value in NEW_DEFAULTS.items():
        assert key in body["settings"] and body["settings"][key] == value, key
    for key, value in OLD_KEYS.items():
        assert body["settings"][key] == value


def test_post_settings_put_new_keys_round_trip():
    values = {"default_lang": "en", "signature": "Kevin · 0905 123 456 · Zalo",
              "hashtags": True, "default_template": "baogia"}
    status, body = web_call("PUT", "/api/post-settings", values, A)
    assert status == 200, body
    got = web_call("GET", "/api/post-settings", None, A)[1]["settings"]
    assert {k: got[k] for k in values} == values
    assert web_call("GET", "/api/post-settings", None, B)[1]["settings"]["signature"] == ""


def test_post_settings_own_custom_template_is_accepted():
    tpl = db.create_template(A, "Mẫu của tôi", "Chào {client_name}")
    status, body = web_call("PUT", "/api/post-settings", {"default_template": tpl}, A)
    assert status == 200, body
    assert web_call("GET", "/api/post-settings", None, A)[1]["settings"]["default_template"] == tpl


@pytest.mark.parametrize("values", [
    {"default_lang": "fr"},
    {"default_lang": 1},
    {"signature": "x" * 201},
    {"signature": "1\n2\n3\n4"},
    {"signature": 5},
    {"hashtags": "yes"},
    {"default_template": "khong_co_mau"},
    {"default_template": "OTHER_BROKER"},
    {"watermark": True},
], ids=["lang-fr", "lang-int", "sig-201", "sig-4-lines", "sig-int", "hashtag-str",
        "tpl-unknown", "tpl-other-broker", "unknown-key"])
def test_post_settings_bad_values_are_400(values):
    # Valid new keys must be accepted first; otherwise this test would pass on
    # "every new key is unknown" instead of on the value rules.
    assert web_call("PUT", "/api/post-settings", {"hashtags": True}, A)[0] == 200
    if values.get("default_template") == "OTHER_BROKER":
        values = {"default_template": db.create_template(B, "Mẫu B", "Chào")}
    before = web_call("GET", "/api/post-settings", None, A)[1]["settings"]
    status, body = web_call("PUT", "/api/post-settings", values, A)
    assert status == 400, body
    assert body["error"] == "invalid_post_settings"
    assert web_call("GET", "/api/post-settings", None, A)[1]["settings"] == before


def test_build_post_signature_is_last_and_hashtag_switch():
    sig = "Kevin · 0905 123 456 · Zalo"
    on = post_template.build_post(PARSED, "vi", {"signature": sig, "hashtags": True})
    assert on.rstrip().endswith(sig)
    assert on.rstrip().splitlines()[-1] == sig
    tags = _hashtag_lines(on)
    assert len(tags) == 1 and "#chothue" in tags[0].split()
    off = post_template.build_post(PARSED, "vi", {"signature": sig, "hashtags": False})
    assert _hashtag_lines(off) == []
    assert off.rstrip().endswith(sig)
    en = post_template.build_post(PARSED, "en", {"signature": sig, "hashtags": True})
    assert en.rstrip().splitlines()[-1] == sig and len(_hashtag_lines(en)) == 1


def _old_fingerprint(parsed):
    payload = json.dumps({"parsed": {k: parsed.get(k) for k in post_template.TEMPLATE_FIELDS},
                          "settings": dict(OLD_KEYS)},
                         ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def test_default_new_keys_keep_old_posts_and_fingerprints():
    status, body = web_call("PUT", "/api/post-settings", dict(NEW_DEFAULTS), A)
    assert status == 200, body
    settings = db.get_post_settings(A)
    assert settings["hashtags"] is False and settings["signature"] == ""
    # Saved posts made before V3-API5 must not turn stale.
    assert post_template.build_post(PARSED, "vi", settings) == post_template.build_post(PARSED, "vi", {})
    assert post_template.template_fingerprint(PARSED, settings) == _old_fingerprint(PARSED)
    # A signature changes the text, so it must change the fingerprint.
    signed = dict(settings, signature="Kevin")
    assert post_template.template_fingerprint(PARSED, signed) != _old_fingerprint(PARSED)


def test_bot_and_web_post_are_identical_with_signature_and_hashtags():
    from listings import feat_write
    sig = "Kevin · 0905 123 456"
    assert web_call("PUT", "/api/post-settings", {"signature": sig, "hashtags": True}, A)[0] == 200
    lid = db.create_listing(A, status="submitted", parsed=dict(PARSED))
    bot_text = feat_write.generate_post(db.get_listing(lid), "vi", use_translation=False).strip()
    status, body = web_call("POST", f"/api/post/{lid}/generate", {"lang": "vi"}, A)
    assert status == 200, body
    assert body["text"] == bot_text
    assert bot_text.splitlines()[-1] == sig
    assert len(_hashtag_lines(bot_text)) == 1


# ------------------------------------------------------------------ 4 + 5. deals

def _deal(broker=A, *, client_id=None, commission=10_000_000):
    return db.create_deal(broker, client_id=client_id, client_name="Lan",
                          commission_vnd=commission, closed_at=time.time() - DAY)


def test_get_deal_detail_has_milestones():
    cid = db.create_client(A, name="Lan")
    did = _deal(client_id=cid)
    _sql("UPDATE deals SET bill_sent_at = ?, received_at = ? WHERE id = ?", (time.time(), None, did))
    status, body = web_call("GET", f"/api/deal/{did}", None, A)
    assert status == 200, body
    assert body["id"] == did and body["client_id"] == cid
    assert body["commission_vnd"] == 10_000_000
    assert body["closed_at"] == pytest.approx(db.get_deal(did)["closed_at"])
    assert body["paid"] is False
    assert body["bill_sent_at"] is not None and body["received_at"] is None
    assert body["can_edit"] is False and body["bill_pending"] is True
    for key in ("move_in_date", "move_in_source", "rent_price_vnd", "lease_months", "platform_fee_vnd"):
        assert key in body, key


def test_get_deal_of_another_broker_or_missing_is_404():
    mine = _deal(A)
    assert web_call("GET", f"/api/deal/{mine}", None, A)[0] == 200
    theirs = _deal(B)
    assert web_call("GET", f"/api/deal/{theirs}", None, A) == (404, {"error": "not_found"})
    assert web_call("GET", "/api/deal/deal:000000000000", None, A) == (404, {"error": "not_found"})


def test_old_deal_has_null_new_fields_and_move_in_falls_back_to_client():
    with_client = db.create_client(A, name="Có ngày")
    db.update_client(with_client, broker_id=A, move_in_date="2026-12-01")
    d1 = _deal(client_id=with_client)
    d2 = _deal(client_id=db.create_client(A, name="Không ngày"))
    s1, b1 = web_call("GET", f"/api/deal/{d1}", None, A)
    assert s1 == 200, b1
    assert (b1["rent_price_vnd"], b1["lease_months"]) == (None, None)
    assert (b1["move_in_date"], b1["move_in_source"]) == ("2026-12-01", "client")
    s2, b2 = web_call("GET", f"/api/deal/{d2}", None, A)
    assert s2 == 200
    assert (b2["move_in_date"], b2["move_in_source"]) == (None, None)


def test_create_deal_records_three_fields_and_fee_stays_own_client_zero():
    cid = db.create_client(A, name="Lan")
    db.update_client(cid, broker_id=A, move_in_date="2026-12-01")
    status, body = web_call("POST", "/api/deals", {
        "client_id": cid, "commission_amount": 10_000_000,
        "rent_price_vnd": 15_000_000, "move_in_date": "2026-12-15", "lease_months": 12}, A)
    assert status == 201, body
    row = db.get_deal(body["id"])
    assert (row["rent_price_vnd"], row["move_in_date"], row["lease_months"]) == (15_000_000, "2026-12-15", 12)
    assert int(row["fee_vnd"] or 0) == 0          # own client: fee 0, whatever the rent price
    s, detail = web_call("GET", f"/api/deal/{body['id']}", None, A)
    assert s == 200
    assert (detail["move_in_date"], detail["move_in_source"]) == ("2026-12-15", "deal")
    assert detail["rent_price_vnd"] == 15_000_000 and detail["lease_months"] == 12


@pytest.mark.parametrize("rent", [1_000_000, 15_000_000, 200_000_000, "12tr"])
def test_rent_price_never_changes_the_fee_of_a_charged_deal(rent):
    did = _deal(commission=10_000_000)
    _sql("UPDATE deals SET source='truenest', fee_reason='charged', fee_rate=0.3, fee_vnd=3000000"
         " WHERE id = ?", (did,))
    status, body = web_call("PUT", f"/api/deal/{did}", {"rent_price_vnd": rent}, A)
    assert status == 200, body
    row = db.get_deal(did)
    assert row["rent_price_vnd"] is not None
    assert row["fee_vnd"] == 3_000_000 and row["fee_rate"] == 0.3
    assert body["platform_fee_vnd"] in (3_000_000, None)


BAD_CREATE = [
    ({"rent_price_vnd": -5_000_000}, "rent_price_vnd"),
    ({"rent_price_vnd": "abc"}, "rent_price_vnd"),
    ({"rent_price_vnd": 900_000_000}, "rent_price_vnd"),
    ({"rent_price_vnd": 15}, "rent_price_vnd"),
    ({"move_in_date": "31/02/2026"}, "move_in_date"),
    ({"move_in_date": 20261201}, "move_in_date"),
    ({"move_in_date": (vntime.today() + dt.timedelta(days=3 * 366)).isoformat()}, "move_in_date"),
    ({"lease_months": 0}, "lease_months"),
    ({"lease_months": -3}, "lease_months"),
    ({"lease_months": 1.5}, "lease_months"),
    ({"lease_months": "mười hai"}, "lease_months"),
    ({"lease_months": True}, "lease_months"),
    ({"lease_months": 61}, "lease_months"),
]


@pytest.mark.parametrize("extra, field", BAD_CREATE, ids=[
    "rent-negative", "rent-text", "rent-over-cap", "rent-maybe-millions", "date-impossible",
    "date-number", "date-too-far", "lease-0", "lease-negative", "lease-decimal", "lease-text",
    "lease-bool", "lease-61"])
def test_create_deal_bad_new_field_is_400_and_creates_nothing(extra, field):
    cid = db.create_client(A, name="Lan")
    status, body = web_call("POST", "/api/deals",
                            dict({"client_id": cid, "commission_amount": 10_000_000}, **extra), A)
    assert status == 400, body
    assert body["field"] == field, body
    assert body["reason"] != "unknown_field", body
    assert db.list_deals(A) == []


@pytest.mark.parametrize("extra", [{"rent_price_vnd": -1}, {"lease_months": 0}, {"move_in_date": "x"}])
def test_edit_deal_bad_new_field_is_400_and_changes_nothing(extra):
    did = _deal()
    before = db.get_deal(did)
    status, body = web_call("PUT", f"/api/deal/{did}", extra, A)
    assert status == 400, body
    assert body["field"] == next(iter(extra)) and body["reason"] != "unknown_field", body
    assert db.get_deal(did) == before


@pytest.mark.parametrize("lock", ["paid", "bill"])
def test_new_fields_cannot_be_edited_after_fee_paid_or_bill_sent(lock):
    did = _deal()
    if lock == "paid":
        db.mark_deal_paid(did)
    else:
        _sql("UPDATE deals SET bill_sent_at = ? WHERE id = ?", (time.time(), did))
    status, body = web_call("PUT", f"/api/deal/{did}", {"lease_months": 12}, A)
    assert status == 409, body
    assert body["error"] == ("deal_paid" if lock == "paid" else "bill_pending")
    assert db.get_deal(did).get("lease_months") is None


def test_edit_new_fields_on_own_unlocked_deal_and_foreign_is_404():
    did = _deal()
    status, body = web_call("PUT", f"/api/deal/{did}",
                            {"move_in_date": "2026-12-20", "lease_months": 6}, A)
    assert status == 200, body
    row = db.get_deal(did)
    assert (row["move_in_date"], row["lease_months"]) == ("2026-12-20", 6)
    theirs = _deal(B)
    assert web_call("PUT", f"/api/deal/{theirs}", {"lease_months": 6}, A)[0] == 404
    assert db.get_deal(theirs).get("lease_months") is None
