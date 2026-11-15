"""REDESIGN R2b-1 acceptance, round 0 (Claude Opus, 05/11; rule R21: Codex must not edit this file,
render_v2.js or render_form_v2.js). Spec: .coord/redesign/spec-r2b1.md. Base main 77b9089 (R1 + R2a merged).
Scope: outline item 2 (landlord_phone), item 3 (phone_is_own), item 6b (bot = web parity of the clients
that match one listing). Owner decision 05/11: the number in a forwarded post is the poster's number
("Số trong tin", primary_phone); landlord_phone ("Chủ nhà") is typed by the broker only.

Real paths: domain functions by module path (db.listing_rules; db/__init__.py is not touched in R2),
webapp/api.py in process AND the real HTTP server (mt_harness Harness.web, demo auth), the real bot
handlers (bot.on_callback / bot.on_text with fake Telegram objects), temp DB only. Front: the real v2
files rendered in Node (render_v2.js, render_form_v2.js) from the real API JSON; no browser.
Meaning, not whole sentences (G10): stored values, ids, order, class names, key presence.
"""
import asyncio
import importlib
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import time

os.environ.setdefault("BOT_DB_PATH", os.path.join(tempfile.mkdtemp(prefix="redesign_r2b1_"), "t.db"))
import pytest  # noqa: E402


def _root():
    for p in pathlib.Path(__file__).resolve().parents:
        if (p / "bot.py").exists() and (p / "geo/locations.py").exists():
            return p
    raise RuntimeError("repo root not found")


ROOT = _root()
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests" / "acceptance" / "multi"))
sys.path.insert(0, str(ROOT / "webapp"))
from mt_harness import (BROKER_PHONE, OWNER_PHONE, FakeChat, FakeMessage, FakeUser,  # noqa: E402
                        Harness, _in_thread, buttons)

import bot  # noqa: E402
import db  # noqa: E402
from db import listing_rules  # noqa: E402

DAY = 86400
LANDLORD = "0938777666"                 # typed by the broker; must never reach a client (R13)
LANDLORD_TYPED = "0938 777 666"
LANDLORD_DIGITS = "938777666"           # digit run without the leading 0 (catches +84 / spaced forms)
BOT_BUTTON_LIMIT = 6                    # owner 18/10 bot UX: at most 6 buttons per message


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


# ------------------------------------------------------------------ helpers
def need(module, name):
    """The R2b domain function, or a clean AssertionError naming what is missing (not an import crash)."""
    mod = importlib.import_module(module)
    fn = getattr(mod, name, None)
    assert callable(fn), f"R2b-1: {module}.{name} does not exist yet (spec-r2b1.md)"
    return fn


def digits(text):
    return re.sub(r"\D", "", text or "")


def detail(uid, lid):
    import api
    body, code = api.get_listing(uid, lid)
    assert code == 200, body
    return body


def http_json(h, path, uid):
    code, body = h.web("GET", path, None, uid)
    assert code == 200, (path, code, body)
    assert isinstance(body, dict), body
    return body


def set_landlord_web(uid, lid, value):
    """PUT /api/listing/<id> {"landlord_phone": value} in process; an exception on 77b9089 becomes an assertion."""
    import api
    try:
        body, code = api.update_listing(uid, lid, {"landlord_phone": value})
    except Exception as exc:  # noqa: BLE001 - base refuses the unknown field by raising
        raise AssertionError(f"PUT landlord_phone refused: {type(exc).__name__}: {exc}") from exc
    assert code == 200, (code, body)
    return body


def stored(lid):
    return (db.get_listing(lid) or {}).get("parsed") or {}


def tap(h, uid, data):
    try:
        return h.tap(uid, data)
    except Exception as exc:  # noqa: BLE001 - a handler crash is a failed expectation here
        raise AssertionError(f"bot callback {data!r} crashed: {type(exc).__name__}: {exc}") from exc


class _TextUpdate:
    def __init__(self, message):
        self.message = message
        self.callback_query = None

    @property
    def effective_user(self):
        return self.message.from_user

    @property
    def effective_chat(self):
        return self.message.chat

    @property
    def effective_message(self):
        return self.message


def say(h, uid, text):
    msg = FakeMessage(h, FakeChat(uid), FakeUser(uid), text=text)
    cursor = len(h.outbox)
    try:
        _in_thread(lambda: asyncio.run(bot.on_text(_TextUpdate(msg), h.ctx(uid))))
    except Exception as exc:  # noqa: BLE001
        raise AssertionError(f"bot text {text!r} crashed: {type(exc).__name__}: {exc}") from exc
    return cursor


def node(script, payload):
    exe = shutil.which("node")
    assert exe, "Node.js is required to render the v2 front without a browser"
    run = subprocess.run([exe, str(HERE / script)], input=json.dumps(payload),
                         capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert run.returncode == 0, run.stderr[-2000:]
    out = json.loads(run.stdout)
    assert "error" not in out, out
    return out


def detail_html(body):
    out = node("render_v2.js", {"page": "pages-listings.js", "route": "/listings/:id",
                                "params": {"id": str(body["id"])},
                                "api": {"listing": body, "profile": {"tier": "premium"}}})
    return out["html"].get("#d-body", "")


def contact_rows(html):
    """[row_html] of the .tn-detail-contact group in screen order (div / button / a rows with class tn-r)."""
    m = re.search(r'class="[^"]*\btn-detail-contact\b[^"]*"[^>]*>', html)
    assert m, "no .tn-detail-contact group on the detail"
    starts = [x.start() for x in re.finditer(r'<(?:div|button|a)\b[^>]*\bclass="tn-r\b', html[m.end():])]
    seg = html[m.end():]
    end = len(seg)
    rows = [seg[a:b] for a, b in zip(starts, starts[1:] + [end])]
    # stop at the end of the contact group: the next .tn-grp starts another block
    out = []
    for r in rows:
        cut = r.find('class="tn-grp')
        out.append(r if cut < 0 else r[:cut])
        if cut >= 0:
            break
    return out


def call_buttons(row):
    """[(classes, data-call)] of the call buttons in one row."""
    return [(m.group(1), m.group(2)) for m in
            re.finditer(r'<button\b[^>]*\bclass="([^"]*\btn-call\b[^"]*)"[^>]*\bdata-call="([^"]*)"', row)] + \
           [(m.group(2), m.group(1)) for m in
            re.finditer(r'<button\b[^>]*\bdata-call="([^"]*)"[^>]*\bclass="([^"]*\btn-call\b[^"]*)"', row)]


def matching_client(h, uid, name, *, urgency="normal", max_price=15_000_000.0, contact_days_ago=1.0):
    cid = db.create_client(uid, name=name, phone="0901111111", urgency=urgency,
                           requirements_raw="2PN Sơn Trà",
                           requirements={"bedrooms": 2.0, "district": "Sơn Trà", "max_price": max_price})
    import sqlite3
    conn = sqlite3.connect(h.db_path)
    try:
        stamp = time.time() - contact_days_ago * DAY
        conn.execute("UPDATE clients SET last_contact_at = ?, created_at = ? WHERE id = ?", (stamp, stamp - DAY, cid))
        conn.commit()
    finally:
        conn.close()
    return cid


# ============================================================ item 2: landlord_phone (data contract)
def test_landlord_phone_is_an_editable_field_stored_with_the_phone_rule(h):
    """Domain: landlord_phone is an edit field like primary_phone (same normaliser), optional, and separate."""
    me = h.broker(9501)
    lid = h.listing(me, "LLDOM")
    assert "landlord_phone" in listing_rules.EDITABLE_LISTING_FIELDS, "landlord_phone is not an editable listing field"
    res = listing_rules.edit_listing_field(me, lid, "landlord_phone", LANDLORD_TYPED, source="web")
    assert res.get("ok"), res
    p = stored(lid)
    assert p.get("landlord_phone") == LANDLORD, p.get("landlord_phone")          # spaces removed like primary_phone
    assert p.get("primary_phone") == OWNER_PHONE, "editing Chủ nhà must not touch Số trong tin"
    # a value that is not a phone is refused and nothing is stored
    try:
        bad = listing_rules.edit_listing_field(me, lid, "landlord_phone", "123", source="web")
    except db.FieldError:
        bad = {"ok": False}
    assert not bad.get("ok"), bad
    assert stored(lid).get("landlord_phone") == LANDLORD
    # optional: the broker may clear it
    cleared = listing_rules.edit_listing_field(me, lid, "landlord_phone", "", source="web")
    assert cleared.get("ok"), cleared
    assert not stored(lid).get("landlord_phone")
    assert lid in {r["id"] for r in db.search_listings(me, {}, limit=50, offset=0)}   # still a live listing


def test_landlord_phone_is_never_required_and_does_not_move_the_quality_score(h):
    """landlord_phone is optional: never in the missing lists, and setting or clearing it leaves the quality
    score unchanged (spec-r2b1.md 1.1)."""
    me = h.broker(9509)
    lid = h.listing(me, "LLQ")
    before_score = listing_rules.listing_quality(db.get_listing(lid))
    for step in (LANDLORD_TYPED, ""):
        res = listing_rules.edit_listing_field(me, lid, "landlord_phone", step, source="web")
        assert res.get("ok"), res
        row = db.get_listing(lid)
        assert "landlord_phone" not in (listing_rules.listing_quality_missing(row) or []), step
        assert "landlord_phone" not in (listing_rules.missing_required_fields(row) or []), step
        assert listing_rules.listing_quality(row) == before_score, (step, listing_rules.listing_quality(row), before_score)


def test_web_edit_and_detail_carry_landlord_phone(h):
    """Web: PUT sets it; GET /api/listing/<id> (in process and HTTP) returns landlord_phone next to phone."""
    me = h.broker(9502)
    lid = h.listing(me, "LLWEB")
    before = detail(me, lid)
    assert "landlord_phone" in before, "listing detail has no 'landlord_phone' key (spec-r2b1.md 1.2)"
    assert not before["landlord_phone"]
    body = set_landlord_web(me, lid, LANDLORD_TYPED)
    assert (body.get("listing") or {}).get("landlord_phone") == LANDLORD, body.get("listing")
    d = detail(me, lid)
    assert d["landlord_phone"] == LANDLORD and d["phone"] == OWNER_PHONE, (d["landlord_phone"], d["phone"])
    assert http_json(h, f"/api/listing/{lid}", me).get("landlord_phone") == LANDLORD


def test_bot_edit_menu_has_no_landlord_phone_and_keeps_one_tap_contact(h):
    """Owner 06/11 (replaces spec-r2b1.md 1.4): the landlord phone is edited ONLY in the mini app. The bot edit
    menu shows no landlord-phone button and no phone sub-menu; the contact button goes straight to editing the
    post's own number (1 tap, as before R2b-1), and 'Sửa đầy đủ trong ứng dụng' stays for everything else."""
    me = h.broker(9503)
    lid = h.listing(me, "LLBOT")
    since = tap(h, me, f"edit:{lid}:0")
    menu = [m for m in h.to(me, since) if m.get("markup") is not None]
    assert menu, "edit menu: no message"
    kb = buttons(menu[-1])
    assert len(kb) <= BOT_BUTTON_LIMIT, f"edit menu with {len(kb)} buttons: {kb}"
    datas = [d or "" for _t, d in kb]
    assert not any("landlord_phone" in d or d.startswith("editphone:") for d in datas), kb
    phone = [d for d in datas if d.startswith(f"editfield:{lid}:primary_phone:0:")]
    assert len(phone) == 1, f"edit menu has no direct editfield:{lid}:primary_phone:0:<filt> button: {kb}"
    raw = menu[-1]["markup"]
    assert "web_app" in json.dumps(raw, ensure_ascii=False, default=str), "edit menu lost the mini-app button"
    # the post's own number still edits in one step
    tap(h, me, phone[0])
    say(h, me, "0901 222 333")
    assert stored(lid).get("primary_phone") == "0901222333", stored(lid).get("primary_phone")
    assert not stored(lid).get("landlord_phone")
    # an editphone button left in an old chat message must not crash and must not open a landlord prompt
    since = tap(h, me, f"editphone:{lid}:0:all")
    for m in h.to(me, since):
        assert "chủ nhà" not in (m.get("text") or "").lower(), m
    # the 'Chủ nhà' button from the R2b-1 sub-menu (deployed 06/11 01:40) may still sit in old chats:
    # tapping it must not crash, must not start a landlord edit, and typing a number after it stores nothing
    tap(h, me, f"editfield:{lid}:landlord_phone:0:all")
    say(h, me, "0938 777 666")
    assert not stored(lid).get("landlord_phone"), stored(lid).get("landlord_phone")
    assert stored(lid).get("primary_phone") == "0901222333", stored(lid).get("primary_phone")
    # the web still edits the landlord phone (one rule, normalised)
    twin = h.listing(me, "LLTWIN")
    set_landlord_web(me, twin, LANDLORD_TYPED)
    assert stored(twin).get("landlord_phone") == LANDLORD


def test_intake_parser_and_ai_never_fill_landlord_phone(h, monkeypatch):
    """GUARD (green on 77b9089 on purpose; owner 05/11): a post's number is the poster's. The parser, the AI
    reader (even when the model returns a landlord_phone) and the web paste reader never set landlord_phone;
    the post's number lands in primary_phone."""
    from ai import listing_ai
    from intake import parser as listing_parser
    import api_clients_deals as api2
    me = h.broker(9504)
    text = ("Cho thuê căn hộ 2PN Sơn Trà, 65m2, full nội thất, giá 12tr/tháng. "
            "Liên hệ chủ nhà 0938 777 666 hoặc 0912 345 678")
    rule = listing_parser.parse_listing(text)
    assert "landlord_phone" not in (rule.get("fields") or {}), rule.get("fields")
    assert (rule.get("fields") or {}).get("primary_phone") == "0938777666", rule.get("fields")

    def fake_model(_text, **_kw):
        return {"landlord_phone": "0912345678", "primary_phone": "0938777666", "bedrooms": 2}
    monkeypatch.setattr(listing_ai, "_call_model", fake_model)
    listing_ai._CACHE.clear()
    ai = listing_ai.read_listing(text)
    assert "landlord_phone" not in (ai.get("fields") or {}), ai.get("fields")
    body = api2.parse_text_api("listing", text, broker_id=me)
    payload = body[0] if isinstance(body, tuple) else body
    assert "landlord_phone" not in json.dumps(payload, ensure_ascii=False), payload


def test_forward_to_save_and_ai_supplement_never_store_landlord_phone(h, monkeypatch):
    """GUARD (green on 77b9089 on purpose). (a) A post forwarded to the bot, then its photo, then Lưu: the saved
    listing has no landlord_phone even when the AI reader returns one. (b) A card reply read by the AI
    (db/listing_supplements.understand_reply) whose answer carries landlord_phone stores nothing for it, also
    once landlord_phone is an editable field (spec-r2b1.md 1.3: listing_supplements drops it)."""
    import datetime
    from types import SimpleNamespace
    from intake import feat_intake
    from ai import listing_ai
    from ai import reply_ai
    from db import listing_supplements
    me = h.broker(9506)
    monkeypatch.setenv("LISTING_AI", "1")
    monkeypatch.setattr(listing_ai, "_call_model",
                        lambda _t, **_k: {"landlord_phone": "0912345678", "primary_phone": "0938777666", "bedrooms": 2})
    listing_ai._CACHE.clear()
    origin = SimpleNamespace(type="channel", chat=SimpleNamespace(title="Kênh"), message_id=7,
                             date=datetime.datetime.fromtimestamp(time.time() - 3600, tz=datetime.timezone.utc))
    text = ("Cho thuê căn hộ 2PN Sơn Trà, 65m2, full nội thất, giá 12tr/tháng. "
            "Liên hệ chủ nhà 0938 777 666 hoặc 0912 345 678")
    msg = FakeMessage(h, FakeChat(me), FakeUser(me), text=text)
    msg.forward_origin = origin
    _in_thread(lambda: asyncio.run(bot.on_text(_TextUpdate(msg), h.ctx(me))))
    pm = FakeMessage(h, FakeChat(me), FakeUser(me))
    pm.photo = [SimpleNamespace(file_id="ph-fwdll", file_unique_id="u-fwdll", width=800, height=600, file_size=1000)]
    pm.forward_origin = origin
    cursor = len(h.outbox)
    _in_thread(lambda: asyncio.run(feat_intake.on_photo(_TextUpdate(pm), h.ctx(me))))
    rows = db.list_broker_listings(me, limit=50, statuses=["draft", "submitted", "pending_info"])
    assert len(rows) == 1, "setup: the forwarded post was not stored as a listing"
    lid = rows[0]["id"]
    save = [d for m in h.to(me, cursor) for _t, d in buttons(m) if d == f"cfm:save:{lid}"]
    if save:
        tap(h, me, save[0])
    p = stored(lid)
    assert p.get("primary_phone") and "landlord_phone" not in p, p
    # (b) AI reply reader
    asked = []
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    monkeypatch.setattr(reply_ai, "enabled", lambda *a, **k: True)

    def fake_reply(*_a, **_k):
        asked.append(1)
        return {"intent": "supplement", "fields": {"landlord_phone": "0912345678"}}
    monkeypatch.setattr(reply_ai, "call_model", fake_reply)
    target = h.listing(me, "LLSUP")
    res = listing_supplements.understand_reply(me, target, "ok em nhé, để anh hỏi chủ", source="bot")
    assert asked, f"setup: the AI reader was not asked ({res.get('via')}, {res.get('fallback_reason')})"
    assert "landlord_phone" not in stored(target), stored(target)
    assert "landlord_phone" not in (res.get("updated") or []), res.get("updated")


def test_landlord_phone_absent_from_every_client_text_surface(h):
    """GUARD (green on 77b9089 on purpose; R13): with landlord_phone present in the stored parsed JSON (written
    straight into the row, so this does not need the feature), the post builder in all 5 languages with
    show_phone on, the text cards in utils.py, the renter offer and debrief cards, and the reply log never
    contain it."""
    import sqlite3
    from listings import post_template
    from renter import renter_offers
    from renter import renter_debrief
    from core import utils
    from db import reply_log
    me = h.broker(9507)
    lid = h.listing(me, "LLSURF")
    row = db.get_listing(lid)
    parsed = dict(row.get("parsed") or {}, landlord_phone=LANDLORD)
    conn = sqlite3.connect(h.db_path)
    try:
        conn.execute("UPDATE tg_listings SET parsed = ? WHERE id = ?", (json.dumps(parsed, ensure_ascii=False), lid))
        conn.commit()
    finally:
        conn.close()
    row = db.get_listing(lid)
    assert (row.get("parsed") or {}).get("landlord_phone") == LANDLORD          # setup check
    surfaces = {}
    for lang in ("vi", "en", "ru", "zh", "ko"):
        surfaces[f"post {lang}"] = str(post_template.build_post(row["parsed"], lang, settings={"show_phone": True}))
    assert OWNER_PHONE[1:] in digits(surfaces["post vi"]), "setup: show_phone did not print the post number"
    surfaces["listing_line"] = utils.listing_line(row)
    surfaces["confirm summary"] = utils._confirm_summary(row, pn="chị")
    from db import renter as renter_db
    renter_db.migrate()
    today = renter_offers._today(time.time())
    for lang in ("vi", "en"):
        surfaces[f"renter offer {lang}"] = json.dumps(
            renter_offers._public_home(row, {}, "rq-ll", "b1", lang, today, False), ensure_ascii=False, default=str)
        surfaces[f"renter debrief {lang}"] = json.dumps(renter_debrief._listing(row, lang), ensure_ascii=False, default=str)
    reply_log.record_reply(me, lid, f"số chủ nhà {LANDLORD_TYPED}", fields={"landlord_phone": LANDLORD})
    surfaces["reply log"] = json.dumps(reply_log.list_replies(me), ensure_ascii=False, default=str)
    for where, text in surfaces.items():
        flat = text if isinstance(text, str) else json.dumps(text, ensure_ascii=False, default=str)
        assert LANDLORD_DIGITS not in digits(flat), f"landlord number in {where}"


# ============================================================ item 2: landlord_phone (front)
def test_detail_landlord_row_has_solid_call_first_and_post_number_quiet_second(h):
    """Front (mock detail.html): 'Chủ nhà' row first with the solid call (data-call = landlord), then
    'Số trong tin' with the quiet call (tn-call--q, data-call = primary_phone)."""
    me = h.broker(9505)
    lid = h.listing(me, "LLFRONT")
    set_landlord_web(me, lid, LANDLORD)
    rows = contact_rows(detail_html(detail(me, lid)))
    assert len(rows) >= 2, rows
    assert "Chủ nhà" in rows[0] and "Số trong tin" in rows[1], [r[:120] for r in rows]
    first, second = call_buttons(rows[0]), call_buttons(rows[1])
    assert len(first) == 1 and first[0][1] == LANDLORD, first
    assert "tn-call--q" not in first[0][0].split(), f"landlord call must be the solid button: {first}"
    assert len(second) == 1 and second[0][1] == OWNER_PHONE, second
    assert "tn-call--q" in second[0][0].split(), f"post number call must be the quiet button: {second}"


def test_detail_empty_landlord_row_offers_one_tap_edit_and_no_call(h):
    """Front: no landlord number -> the 'Chủ nhà' row is still drawn, has no call button and opens the edit
    form at landlord_phone in one tap (data-edit-field); 'Số trong tin' keeps its own call button."""
    me = h.broker(9506)
    lid = h.listing(me, "LLEMPTY")
    rows = contact_rows(detail_html(detail(me, lid)))
    landlord = [r for r in rows if "Chủ nhà" in r]
    assert len(landlord) == 1, [r[:120] for r in rows]
    assert not call_buttons(landlord[0]), landlord[0]
    assert re.search(r'data-edit-field="landlord_phone"', landlord[0]), landlord[0]
    post = [r for r in rows if "Số trong tin" in r]
    assert len(post) == 1 and [c[1] for c in call_buttons(post[0])] == [OWNER_PHONE], post


def test_listing_edit_form_has_landlord_phone_and_post_number_is_not_called_landlord(h):
    """Front form (pages-forms.js /listings/:id/edit, real field list): an optional tel input landlord_phone
    filled from the detail JSON; primary_phone stays and is no longer labelled as the landlord's number."""
    me = h.broker(9507)
    lid = h.listing(me, "LLFORM")
    set_landlord_web(me, lid, LANDLORD)
    out = node("render_form_v2.js", {"route": "/listings/:id/edit", "params": {"id": str(lid)},
                                     "api": {"listing": detail(me, lid)}})
    fields = {f["name"]: f for f in out["fields"]}
    assert "landlord_phone" in fields, sorted(fields)
    assert fields["landlord_phone"]["type"] == "tel" and not fields["landlord_phone"]["required"], fields["landlord_phone"]
    assert out["values"].get("landlord_phone") == LANDLORD, out["values"].get("landlord_phone")
    assert "primary_phone" in fields and out["values"].get("primary_phone") == OWNER_PHONE
    assert "chủ nhà" not in fields["primary_phone"]["label"].lower(), fields["primary_phone"]


# ============================================================ item 2: R13 privacy
def test_landlord_phone_never_reaches_a_client(h):
    """R13: with a landlord number stored, the /s/ page (vi and en), the web send preview, the web send message
    and the bot send message never contain it in any form."""
    import api
    import share
    me = h.broker(9508)
    lid = h.listing(me, "LLPRIV")
    cid = h.client(me)
    set_landlord_web(me, lid, LANDLORD_TYPED)
    assert stored(lid).get("landlord_phone") == LANDLORD                               # setup check
    surfaces = {}
    prev, code = api.send_preview(me, [lid], cid)
    assert code == 200, prev
    surfaces["send preview"] = json.dumps(prev, ensure_ascii=False)
    status, sent = h.web_send(me, cid, [lid], "vi")
    assert status == 200, sent
    surfaces["web message"] = json.dumps(sent, ensure_ascii=False)
    for lang in ("vi", "en"):
        page, pcode = share.render_share_page(sent["token"], lang)
        assert pcode == 200, pcode
        surfaces[f"/s/ {lang}"] = page if isinstance(page, str) else json.dumps(page, ensure_ascii=False)
    h.compose(me, cid, [lid])
    msg, _others = h.copy(me)
    assert msg, "bot send produced no client message"
    surfaces["bot message"] = msg
    for where, text in surfaces.items():
        assert LANDLORD_DIGITS not in digits(text), f"landlord number leaked in {where}"


# ============================================================ item 3: phone_is_own
def test_phone_is_own_compares_normalised_numbers(h):
    """Domain (pure): True only when the post number equals the broker's own number after normalising."""
    own = need("db.listing_rules", "phone_is_own")
    me = h.broker(9511)                                  # broker phone BROKER_PHONE = 0905123456
    assert own(me, {"primary_phone": BROKER_PHONE}) is True
    assert own(me, {"primary_phone": "0905 123 456"}) is True
    assert own(me, {"primary_phone": "+84905123456"}) is True
    assert own(me, {"primary_phone": OWNER_PHONE}) is False
    assert own(me, {}) is False and own(me, {"primary_phone": ""}) is False
    db.get_or_create_broker(9512, "user9512", "User 9512")           # no phone saved
    assert own(9512, {"primary_phone": BROKER_PHONE}) is False
    assert own(9512, {}) is False                                    # empty == empty is not "own"
    import sqlite3
    conn = sqlite3.connect(h.db_path)
    try:
        conn.execute("UPDATE brokers SET phone = ? WHERE user_id = ?", ("+84 905 123 456", 9512))
        conn.commit()
    finally:
        conn.close()
    assert db.get_broker_phone(9512) == "+84 905 123 456"           # setup check
    assert own(9512, {"primary_phone": BROKER_PHONE}) is True
    assert own(9512, {"primary_phone": OWNER_PHONE}) is False


def test_detail_phone_is_own_flag_and_server_label_follow_the_pronoun(h, monkeypatch):
    """API: phone_is_own (bool) + phone_own_label_vi (server text using the broker's own pronoun, null when
    not own). Two brokers with different pronouns get different labels; api reads the domain by module."""
    from db.brokers import broker_pronoun
    for uid, pron in ((9513, "anh"), (9514, "chị")):
        h.broker(uid, pronoun=pron)
        mine = db.create_listing(uid, status="submitted", photo_file_ids=["ph-own"], raw_text="x",
                                 parsed={"district": "Sơn Trà", "bedrooms": 2.0, "price_vnd": 9_000_000.0,
                                         "building_name": f"OWN{uid}", "area_m2": 60.0, "furnishing": "full",
                                         "primary_phone": "0905 123 456"}, missing_fields=[])
        d = detail(uid, mine)
        assert d.get("phone_is_own") is True, d.get("phone_is_own")
        label = d.get("phone_own_label_vi")
        assert isinstance(label, str) and label.strip(), label
        assert broker_pronoun(uid) in label.lower(), (pron, label)
        other = h.listing(uid, f"OTHER{uid}")
        d2 = detail(uid, other)
        assert d2.get("phone_is_own") is False and d2.get("phone_own_label_vi") in (None, ""), d2.get("phone_own_label_vi")
        assert http_json(h, f"/api/listing/{mine}", uid).get("phone_is_own") is True
    # R24 spy: api.listing_detail asks listing_rules.phone_is_own at call time
    need("db.listing_rules", "phone_is_own")
    monkeypatch.setattr(listing_rules, "phone_is_own", lambda broker_id, parsed, **kw: True)
    assert detail(9514, other).get("phone_is_own") is True


def test_front_shows_own_label_only_when_the_flag_is_true(h):
    """Front: span.tn-own inside the 'Số trong tin' row, text = phone_own_label_vi, only when phone_is_own."""
    me = h.broker(9515, pronoun="chị")
    mine = db.create_listing(me, status="submitted", photo_file_ids=["ph-own2"], raw_text="x",
                             parsed={"district": "Sơn Trà", "bedrooms": 2.0, "price_vnd": 9_000_000.0,
                                     "building_name": "OWNF", "area_m2": 60.0, "furnishing": "full",
                                     "primary_phone": BROKER_PHONE}, missing_fields=[])
    d = detail(me, mine)
    assert d.get("phone_is_own") is True and d.get("phone_own_label_vi"), d.get("phone_is_own")
    post = [r for r in contact_rows(detail_html(d)) if "Số trong tin" in r]
    assert len(post) == 1, post
    own = re.findall(r'<span\b[^>]*\bclass="[^"]*\btn-own\b[^"]*"[^>]*>(.*?)</span>', post[0], flags=re.S)
    assert len(own) == 1 and re.sub(r"<[^>]+>", "", own[0]).strip() == d["phone_own_label_vi"], own
    other = detail(me, h.listing(me, "OWNNOT"))
    assert other.get("phone_is_own") is False
    assert "tn-own" not in detail_html(other)
    # flag drives the label, not the number: same JSON with the flag forced off draws nothing
    assert "tn-own" not in detail_html(dict(d, phone_is_own=False, phone_own_label_vi=None))


# ============================================================ item 6b: bot = web, clients matching one listing
def _bot_listing_clients(h, uid, lid, max_pages=10):
    """Walk the bot 'khách hợp với căn này' screen with its own 'Xem thêm' button; return (client ids in
    order, every text shown). Each page: <= 4 client buttons, the next-page button is lclients:<lid>:<page+1>."""
    since = tap(h, uid, f"lclients:{lid}")
    ids, texts = [], []
    for page in range(max_pages):
        msgs = [m for m in h.to(uid, since) if m.get("markup") is not None]
        assert msgs, "bot lclients: no message with buttons"
        texts.append(msgs[-1].get("text") or "")
        kb = buttons(msgs[-1])
        assert len(kb) <= BOT_BUTTON_LIMIT, kb
        on_page = [re.match(r"^client:send:(.+):" + re.escape(lid) + r"$", d) for _t, d in kb]
        on_page = [m.group(1) for m in on_page if m]
        assert len(on_page) <= 4, f"page {page}: {len(on_page)} client buttons"
        ids += [c for c in on_page if c not in ids]
        nxt = [d for t, d in kb if d.startswith("lclients:") and "Xem thêm" in t]
        if not nxt:
            break
        assert nxt == [f"lclients:{lid}:{page + 1}"], nxt
        since = tap(h, uid, nxt[0])
    return ids, texts


@pytest.mark.parametrize("tier", ["free", "premium"])
def test_listing_clients_bot_equals_web_for_free_and_premium(h, tier):
    """Owner 05/11 (Q3) + plan rules 30/10: for a Free and a Premium broker, the bot lclients screen and
    GET /api/listing/<id>/clients list the same 20 client ids (22 match, the cap is 20) in the same order,
    and neither refuses Free."""
    me = h.broker(9520 if tier == "free" else 9521, tier=tier)
    lid = h.listing(me, f"LC{tier.upper()}", price=9_000_000.0)
    made = [matching_client(h, me, f"K{tier[0]}{i:02d}", urgency="urgent" if i % 3 == 0 else "normal",
                            max_price=10_000_000.0 + i * 1_000_000, contact_days_ago=1 + i) for i in range(22)]
    web = http_json(h, f"/api/listing/{lid}/clients", me)
    web_ids = [str(x["id"]) for x in web.get("items") or []]
    assert len(web_ids) == 20 and set(web_ids) <= {str(c) for c in made}, web_ids          # web cap 20
    bot_ids, texts = _bot_listing_clients(h, me, lid)
    assert "cần gói" not in " ".join(texts), texts                                     # no tier refusal on the bot
    assert [str(x) for x in bot_ids] == web_ids, (bot_ids, web_ids)
