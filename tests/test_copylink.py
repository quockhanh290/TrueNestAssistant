"""COPYLINK acceptance (spec .coord/copylink/spec.md, owner 08/11).

"Sao chép link" on the mini-app listing detail: POST /api/listing/<id>/link returns the public
/s/<token> link of ONE listing, reusing the newest live no-client page of that listing, any
language (>= 7 days left; /s/ has its own language bar), instead of creating a page on every tap.
New pages are 'vi'.  Owner 08/11: copying a link never counts as a send and is never refused
for quota (Free send limit is being removed in FREESEND).

Server tests go through the real webapp/server.py Handler (parity_helpers.web_call, demo auth)
on the temporary test DB from conftest; UI tests read the static files only.
Checks meaning, not whole sentences (G10).
"""
import gc
import os
import pathlib
import re
import sqlite3
import time
from contextlib import closing

import pytest

from core import config
import db
from db import share as share_db
from parity_helpers import web_call

A, B = 78301, 78302
BASE = "https://mini.example"
ROOT = pathlib.Path(__file__).resolve().parents[1]
V2 = ROOT / "webapp" / "static" / "v2"


def _reset_db_file():
    import tempfile
    tmp_root = os.path.normcase(os.path.realpath(tempfile.gettempdir()))
    path = os.path.normcase(os.path.realpath(config.DB_PATH))
    if not path.startswith(tmp_root + os.sep):
        raise RuntimeError(f"refusing to reset a DB outside the temp dir: {config.DB_PATH}")
    os.remove(config.DB_PATH)


@pytest.fixture(autouse=True)
def fresh_db(monkeypatch):
    if os.path.exists(config.DB_PATH):
        _reset_db_file()
    db.init_db()
    for broker in (A, B):
        db.get_or_create_broker(broker, str(broker), f"Broker {broker}")
    monkeypatch.setattr(config, "WEBAPP_URL", BASE)
    yield
    gc.collect()


# ----------------------------------------------------------------------------- helpers
def sql(query, args=()):
    with closing(sqlite3.connect(config.DB_PATH)) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(query, args).fetchall()
        conn.commit()
        return [dict(r) for r in rows]


def tier(uid, name):
    exp = None if name == "free" else time.time() + 30 * 86400
    sql("UPDATE brokers SET tier = ?, tier_expires_at = ? WHERE user_id = ?", (name, exp, uid))


def listing(uid=A, status="submitted", price=9_000_000, photos=True):
    parsed = {"district": "Sơn Trà", "bedrooms": 2}
    if price:
        parsed["price_vnd"] = price
    return db.create_listing(uid, status=status, parsed=parsed,
                             photo_file_ids=["photo"] if photos else [])


def pages(uid=A):
    return sql("SELECT * FROM share_pages WHERE broker_id = ? ORDER BY created_at", (uid,))


def page_count(uid=A):
    return len(pages(uid))


def link(lid, uid=A):
    return web_call("POST", f"/api/listing/{lid}/link", {}, uid)


def other_page(uid, lid, **kw):
    """A page made by another path (e.g. send without client), possibly with odd attributes."""
    return share_db.create_share_page(uid, kw.pop("ids", [lid]), client_id=kw.pop("client_id", None),
                                      lang=kw.pop("lang", "vi"))


# ----------------------------------------------------------------------------- (a) reuse
def test_first_copy_creates_one_vietnamese_page_without_client_for_this_listing_only():
    lid = listing()
    code, body = link(lid)
    assert code == 200, (code, body)
    rows = pages()
    assert len(rows) == 1, rows
    row = rows[0]
    assert row["client_id"] in (None, "")
    assert __import__("json").loads(row["listing_ids"]) == [lid]
    assert row["lang"] == "vi"                                                   # (c)
    assert body.get("token") == row["token"]
    assert body.get("url") == f"{BASE}/s/{row['token']}"
    assert body.get("reused") is False
    assert body.get("lang") == "vi"


def test_second_copy_returns_the_same_link_and_creates_nothing():
    lid = listing()
    _, first = link(lid)
    code, second = link(lid)
    assert code == 200, (code, second)
    assert second.get("url") == first.get("url")
    assert second.get("reused") is True
    assert page_count() == 1


def test_page_made_by_send_without_client_is_reused():
    lid = listing()
    token = other_page(A, lid)
    code, body = link(lid)
    assert code == 200, (code, body)
    assert body.get("token") == token and body.get("reused") is True
    assert page_count() == 1


def test_newest_matching_page_is_the_one_reused():
    lid = listing()
    old = other_page(A, lid)
    new = other_page(A, lid)
    sql("UPDATE share_pages SET created_at = created_at - 3600 WHERE token = ?", (old,))
    code, body = link(lid)
    assert code == 200, (code, body)
    assert body.get("token") == new


@pytest.mark.parametrize("kind", ["client", "two_listings", "cancelled", "expired",
                                  "under_7_days", "other_broker"])
def test_pages_that_must_not_be_reused(kind):
    lid = listing()
    lid2 = listing()
    lid_b = listing(uid=B)
    if kind == "client":
        cid = db.create_client(A, name="Lan", phone="0905123456", status="new")
        bad = other_page(A, lid, client_id=cid)
    elif kind == "two_listings":
        bad = other_page(A, lid, ids=[lid, lid2])
    elif kind == "cancelled":
        bad = other_page(A, lid)
        share_db.cancel_share_page(bad, A)
    elif kind == "expired":
        bad = other_page(A, lid)
        sql("UPDATE share_pages SET expires_at = ? WHERE token = ?", (time.time() - 60, bad))
    elif kind == "under_7_days":
        bad = other_page(A, lid)
        sql("UPDATE share_pages SET expires_at = ? WHERE token = ?", (time.time() + 6 * 86400, bad))
    else:                                    # B's page can never carry A's listing link
        bad = share_db.create_share_page(B, [lid_b])
    before = page_count(A)
    code, body = link(lid)
    assert code == 200, (code, body)
    assert body.get("token") != bad and body.get("reused") is False, (kind, body)
    assert page_count(A) == before + 1


def test_page_with_8_days_left_is_reused():
    lid = listing()
    token = other_page(A, lid)
    sql("UPDATE share_pages SET expires_at = ? WHERE token = ?", (time.time() + 8 * 86400, token))
    code, body = link(lid)
    assert code == 200 and body.get("token") == token, (code, body)


def test_copy_link_does_not_touch_any_client_record():
    lid = listing()
    cid = db.create_client(A, name="Lan", phone="0905123456", status="new")
    before = {k: db.get_client(cid).get(k) for k in ("sent_listings", "status", "last_contact_at")}
    assert link(lid)[0] == 200
    after = {k: db.get_client(cid).get(k) for k in ("sent_listings", "status", "last_contact_at")}
    assert after == before


def test_page_in_another_language_is_reused_and_keeps_its_language():
    lid = listing()
    token = other_page(A, lid, lang="en")
    code, body = link(lid)
    assert code == 200 and body.get("token") == token and body.get("reused") is True, (code, body)
    assert body.get("lang") == "en"
    assert page_count() == 1


# ----------------------------------------------------------------------------- (b) never counted
def test_free_with_ten_pages_this_month_still_gets_a_new_link():
    tier(A, "free")
    for _ in range(10):
        share_db.create_share_page(A, [listing()])
    code, body = link(listing())
    assert code == 200 and body.get("reused") is False, (code, body)
    assert body.get("url", "").startswith(BASE + "/s/")
    assert page_count() == 11


def test_free_over_the_old_limit_reuses_and_never_gets_402():
    tier(A, "free")
    lid = listing()
    token = other_page(A, lid)
    for _ in range(12):
        share_db.create_share_page(A, [listing()])
    for _ in range(3):
        code, body = link(lid)
        assert code == 200 and body.get("token") == token, (code, body)
    code, body = link(listing())
    assert code != 402 and body.get("error") != "send_quota_exhausted", (code, body)
    assert code == 200


def test_premium_is_not_limited():
    tier(A, "premium")
    for _ in range(10):
        share_db.create_share_page(A, [listing()])
    code, body = link(listing())
    assert code == 200 and body.get("reused") is False, (code, body)
    assert page_count() == 11


# ----------------------------------------------------------------------------- ownership
def test_other_broker_cannot_get_a_link_for_my_listing():
    lid = listing(uid=A)
    assert link(lid, uid=A)[0] == 200                    # route exists; a reusable page now exists
    code, body = link(lid, uid=B)
    assert code == 404 and body.get("error") == "not_found", (code, body)
    assert "token" not in body and "url" not in body
    assert page_count(B) == 0 and page_count(A) == 1


def test_deleted_or_missing_listing_is_not_found():
    assert link(listing())[0] == 200                     # route exists
    lid = listing()
    sql("UPDATE tg_listings SET status = 'deleted' WHERE id = ?", (lid,))
    assert link(lid)[0] == 404
    assert link("no-such-listing")[0] == 404
    assert page_count() == 1


# ----------------------------------------------------------------------------- (d) not sendable
@pytest.mark.parametrize("status,word", [("draft", "nháp"), ("pending_info", "nháp"),
                                          ("rented", "thuê"), ("deposited", "cọc"),
                                          ("expired", "hết hạn")])
def test_listing_that_cannot_be_sent_gets_a_reason_by_status(status, word):
    lid = listing(status=status)
    code, body = link(lid)
    assert code == 400 and body.get("error") == "not_sendable", (code, body)
    text = (body.get("error_vi") or "").lower()
    assert word in text, (status, text)
    assert "không còn nữa" not in text                   # not the misleading send_refusal text
    assert page_count() == 0


def test_rented_listing_does_not_hand_out_its_old_link():
    lid = listing()
    token = other_page(A, lid)
    sql("UPDATE tg_listings SET status = 'rented' WHERE id = ?", (lid,))
    code, body = link(lid)
    assert code == 400 and body.get("error") == "not_sendable", (code, body)
    assert token not in str(body)


def test_listing_without_price_or_photo_gets_the_existing_reason():
    code, body = link(listing(price=None))
    assert code == 400 and body.get("error") == "no_price", (code, body)
    assert "giá" in (body.get("error_vi") or "")
    code, body = link(listing(photos=False))
    assert code == 400 and body.get("error") == "no_photo", (code, body)
    assert "ảnh" in (body.get("error_vi") or "")
    assert page_count() == 0


def test_uncertain_listing_can_be_copied():
    code, body = link(listing(status="uncertain"))
    assert code == 200 and body.get("url", "").startswith(BASE + "/s/"), (code, body)


def test_no_public_address_returns_503_and_creates_nothing(monkeypatch):
    monkeypatch.setattr(config, "WEBAPP_URL", "")
    code, body = link(listing())
    assert code == 503 and body.get("error") == "no_public_url", (code, body)
    assert body.get("error_vi")
    assert page_count() == 0


def test_shared_rule_lives_in_one_db_function():
    from db import copylink
    lid = listing()
    out = copylink.listing_link(A, lid)
    assert out.get("ok") is True and out.get("url") == f"{BASE}/s/{out.get('token')}"
    again = copylink.listing_link(A, lid)
    assert again.get("token") == out.get("token") and again.get("reused") is True
    refused = copylink.listing_link(B, lid)
    assert refused.get("ok") is False and refused["refusal"]["kind"] == "not_found"


# ----------------------------------------------------------------------------- UI (static)
def _src(name):
    return (V2 / name).read_text(encoding="utf-8")


def _work_group(src):
    start = src.index("tn-detail-work")
    end = src.index("var actBlock", start)
    return src[start:end]


def _copy_handler(src):
    i = src.find("[data-copy-link]")
    assert i >= 0, "no click handler for [data-copy-link]"
    return src[i:i + 1500]


def test_ui_copy_row_sits_in_the_edit_and_post_group_after_post():
    group = _work_group(_src("pages-listings.js"))
    assert "data-copy-link" in group
    assert "Sao chép link" in group
    assert "I.link(" in group
    assert group.index("Bài đăng") < group.index("Sao chép link")


def test_ui_bottom_buttons_unchanged():
    src = _src("pages-listings.js")
    i = src.rindex("buttons: function ()")
    block = src[i:i + 400]
    assert "main: { text: 'Gửi cho khách'" in block
    assert "Hẹn xem" in block
    assert "link" not in block.lower()


def test_ui_click_calls_api_layer_copies_and_reports():
    h = _copy_handler(_src("pages-listings.js"))
    assert "API.listingLink(" in h
    assert "PF.copyText(" in h
    assert "PF.haptic.success()" in h and "PF.haptic.error()" in h
    assert "Đã chép link" in h
    assert "UI.errorText(" in h


def test_ui_fallback_shows_a_selectable_readonly_link():
    src = _src("pages-listings.js")
    h = _copy_handler(src)
    assert "UI.sheet(" in h
    # SMALLFIX4 (owner 09/11): the field became a read-only multi-line <textarea> so the
    # whole link shows; same intent (full link inside a read-only, selectable field).
    assert re.search(r"<(?:input|textarea)[^>]*readonly[^>]*data-copy-link-url|"
                     r"<(?:input|textarea)[^>]*data-copy-link-url[^>]*readonly", src), \
        "fallback sheet needs a read-only <input|textarea data-copy-link-url>"
    assert "Nhấn giữ" in src


def test_ui_api_layer_has_listing_link():
    src = _src("api2.js")
    m = re.search(r"listingLink\s*:\s*function[^\n]*", src)
    assert m, "api2.js has no listingLink"
    line = m.group(0)
    assert "'POST'" in line and "/link'" in line and "Idempotency-Key" in line


@pytest.mark.parametrize("name", ["pages-listings.js", "api2.js"])
def test_ui_guards_no_hex_no_fetch_no_telegram_no_clipboard(name):
    src = _src(name)
    assert not re.search(r"#[0-9a-fA-F]{3,6}\b", src), "hex colour outside tokens.css"
    if name == "pages-listings.js":
        assert "fetch(" not in src
        assert "window.Telegram" not in src
        assert "navigator.clipboard" not in src
        assert "location.search" not in src


def test_route_registered_in_server():
    src = (ROOT / "webapp" / "server.py").read_text(encoding="utf-8")
    assert re.search(r'Route\("POST",\s*"/api/listing/\{listing\}/link"', src)
