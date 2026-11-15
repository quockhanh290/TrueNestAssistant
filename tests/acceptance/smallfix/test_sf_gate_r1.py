"""SMALLFIX gate round 1 (Opus gate, rules G1 and G2): deciding tests for the
product bugs the round 1 gate reproduced on main 47242fa plus the SMALLFIX
lane. Each test is NEW (G1: shown with a reproduction, see the fix list
_gate_smallfix_round1.md) and is a strict xfail until Codex fixes product code.

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail these tests. Make them pass by changing product code only.

Real paths (rule R7): bot edit flow editfield:<lid>:price_vnd:0 + text, the
bot intake price question (feat_intake._ask_missing), PUT /api/listing/<id>
through a real HTTP server, POST /api/clients/parse, the bot client paste flow
and the real webapp/static/v2/forms.js run in node.

Sources (rule R8), measured 24/10 by the gate:
  main 47242fa bot edit and intake read the price with parser.parse_price:
    "8tr/tháng", "giá 8tr", "tầm 8tr", "8tr nhé", "8tr thương lượng" all read
    8,000,000 there; the lane's db.money.parse_price_answer returns None for
    every one of them, so the bot answers "Giá này em chưa hiểu".
    Spec section 3: "'14,5tr' and the other unit forms keep today's reading".
  lane db.money.parse_price_answer returns a tuple (min, max) for
    "tu 5tr den 7tr" and "5tr - 7tr"; feat_listings._validate_edit then
    compares a tuple with 0 (TypeError), feat_intake stores the tuple as
    price_vnd, db.validate.listing_value compares it with 1_000 (TypeError,
    HTTP 500). Rule R14: bad input is a 400, never a 500.
  main 47242fa PUT price_vnd "14500000.0" saves 14,500,000; the lane reads
    "14500000.0" as 14500000 trieu (one digit after the dot) and refuses it.
  lane forms.js moneyFormat drops a trailing "," or "." while the broker is
    still typing ("14," shows "14"), so typing 1, 4, comma, 5 key by key ends
    as "145" again. Spec section 3: "'14,5' shows '14,5', sends '14,5' or
    '14.5'".
  lane forms.js moneyHint("14.5") still says the server will ask again in
    trieu, but the server now saves 14,5 trieu straight (owner 23/10 C1).
  coordinator addition 23/10 at the end of _spec_smallfix.md: a client need
    "can 2PN tu 5tr den 7tr" keeps only the 5tr minimum on bot and web
    (parser.parse_query, measured: {'bedrooms': 2.0, 'min_price': 5000000.0}).
"""
import json
import subprocess

import pytest

import db
from intake import feat_intake
from sf_harness import FORMS_JS, OWNER, Harness, js_money

M145 = 14_500_000


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


def _stored(lid):
    return db.get_listing(lid)["parsed"].get("price_vnd")


def _bot_edit(h, lid, typed):
    h.tap(OWNER, f"editfield:{lid}:price_vnd:0")
    try:
        out = h.texts(h.text(OWNER, typed))
    except Exception as exc:  # a crash in the handler is a failure, not an error
        out = exc
    return out, _stored(lid)


def _bot_intake(h, typed):
    import asyncio
    lid = h.listing(status="pending_info", drop=("price_vnd",))
    ctx = h.ctx(OWNER)
    ctx.user_data.pop("awaiting", None)
    asyncio.run(feat_intake._ask_missing(OWNER, OWNER, lid, "price_vnd", ctx, []))
    try:
        out = h.texts(h.text(OWNER, typed))
    except Exception as exc:
        out = exc
    return out, _stored(lid)


def test_bot_price_answer_keeps_main_unit_readings(h):
    # must-stay partner (passes on main and lane)
    assert _bot_edit(h, h.listing(), "8tr")[1] == 8_000_000
    for typed in ("8tr/tháng", "giá 8tr", "tầm 8tr", "8tr nhé", "8tr thương lượng"):
        out, stored = _bot_edit(h, h.listing(), typed)
        # main 47242fa parser.parse_price(typed) -> 8_000_000 (gate probe 24/10)
        assert stored == 8_000_000, (typed, out, stored)
        out, stored = _bot_intake(h, typed)
        assert stored == 8_000_000, (typed, out, stored)


def test_price_range_in_a_price_box_never_crashes_bot_or_web(h):
    for typed in ("tu 5tr den 7tr", "5tr - 7tr"):
        out, stored = _bot_edit(h, h.listing(), typed)
        assert not isinstance(out, Exception), (typed, repr(out))
        assert isinstance(stored, (int, float)), (typed, stored)
        out, stored = _bot_intake(h, typed)
        assert not isinstance(out, Exception), (typed, repr(out))
        assert stored is None or isinstance(stored, (int, float)), (typed, stored)
        lid = h.listing()
        status, body = h.web("PUT", f"/api/listing/{lid}", {"fields": {"price_vnd": typed}})
        # rule R14: 400 with a reason, never 500
        assert status in (200, 400), (typed, status, body)
        assert isinstance(_stored(lid), (int, float)), (typed, _stored(lid))


def test_full_number_with_a_decimal_tail_is_not_read_as_millions(h):
    lid = h.listing()
    # main 47242fa: db.validate.listing_value("price_vnd", "14500000.0") -> 14500000.0
    status, body = h.web("PUT", f"/api/listing/{lid}", {"fields": {"price_vnd": "14500000.0"}})
    assert status == 200 and _stored(lid) == M145, (status, body, _stored(lid))
    # must-stay partner: a small decimal is still trieu
    lid2 = h.listing()
    status, body = h.web("PUT", f"/api/listing/{lid2}", {"fields": {"price_vnd": "14.5"}})
    assert status == 200 and _stored(lid2) == M145, (status, body)


KEYS_DRIVER = r'''
const vm = require('vm'), fs = require('fs');
const cases = JSON.parse(process.argv[2]);
const window = {TrueNestUI: {ICON: {}, esc: String}, TrueNestAPI: {}, TrueNestApp: {}, TrueNestPlatform: {}};
vm.runInNewContext(fs.readFileSync(process.argv[1], 'utf8'), {window});
const F = window.TrueNestForms;
const out = {};
cases.forEach(function (typed) {
  // one input event per key, caret at the end, as a phone keyboard types
  const input = {value: '', selectionStart: 0, setSelectionRange(a) { this.selectionStart = a; }};
  for (const ch of typed) {
    input.value = input.value.slice(0, input.selectionStart) + ch + input.value.slice(input.selectionStart);
    input.selectionStart += 1;
    F.moneyFormatInput(input);
  }
  out[typed] = {shown: input.value, sent: F.moneyParse(input.value).value,
                hint: typeof F.moneyHint === 'function' ? F.moneyHint(input.value) : null};
});
console.log(JSON.stringify(out));
'''


def _keys(cases):
    res = subprocess.run(["node", "-e", KEYS_DRIVER, str(FORMS_JS), json.dumps(cases)],
                         capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert res.returncode == 0, res.stderr
    return json.loads(res.stdout.strip().splitlines()[-1])


def test_typing_a_decimal_key_by_key_keeps_the_separator(h):
    got = _keys(["14,5", "14.5", "14500000", "15000"])
    # must-stay partners: grouping while typing
    assert got["14500000"]["shown"] == "14.500.000" and got["14500000"]["sent"] == "14500000", got
    assert got["15000"]["shown"] == "15.000" and got["15000"]["sent"] == "15000", got
    for typed in ("14,5", "14.5"):
        # spec section 3: "14,5" shows "14,5"; lane shows "145" (the separator
        # is dropped when it is the last key typed)
        assert got[typed]["shown"] == typed, (typed, got[typed])
        lid = h.listing()
        status, body = h.web("PUT", f"/api/listing/{lid}", {"fields": {"price_vnd": got[typed]["sent"]}})
        assert status == 200 and _stored(lid) == M145, (typed, got[typed], status, body)


def test_money_hint_does_not_promise_a_server_question_for_a_decimal():
    got = _keys(["145", "14,5"])
    assert got["145"]["hint"] is not None, "forms.js does not expose moneyHint on TrueNestForms"
    # must-stay partner: a bare small number is still asked again by the server
    assert "hỏi lại" in got["145"]["hint"], got["145"]
    # owner 23/10 C1: "14,5" is saved straight, so no "hỏi lại" promise
    assert "hỏi lại" not in (got["14,5"]["hint"] or ""), got["14,5"]
    # also what a pasted value shows
    pasted = js_money(["14,5"])["14,5"]
    assert pasted["sent"] in ("14,5", "14.5"), pasted


def test_studio_negation_needs_a_whole_word():
    from broker_clients import client_request as cr

    def beds(text):
        r = cr.parse_client_request(text)
        return r.get("bedrooms"), sorted(r.get("bedroom_options") or []), r.get("property_type")
    # must-stay partners: the new negations still work
    assert beds("ko cần studio, cần 2PN")[:2] == (2, [2])
    assert beds("khách cần 2PN, k cần studio")[:2] == (2, [2])
    # main 47242fa reads each of these as a studio client (0, [0], "studio");
    # the lane's (not|no|khong|ko|k)\s+... has no word boundary, so the "k" of
    # "500k", "200k" or "book" negates the studio and the need is lost (rule R17)
    for text in ("budget 500k studio Hai Chau",
                 "cần thuê studio giá 5tr, phí 200k studio có ban công",
                 "book studio near beach"):
        assert beds(text) == (0, [0], "studio"), (text, beds(text))


def _web_need(h, text):
    status, body = h.web("POST", "/api/clients/parse", {"kind": "client", "text": text})
    assert status == 200, body
    fields = body.get("fields") or {}
    req = fields.get("requirements") or {}
    lo = fields.get("budget_min", req.get("min_price", req.get("budget_min")))
    hi = fields.get("budget_max", req.get("max_price", req.get("budget_max")))
    return lo, hi, body


def test_client_need_range_tu_den_keeps_both_ends(h):
    # must-stay partner (passes on main): "5-7tr" keeps both ends
    lo, hi, body = _web_need(h, "Khách Lan 0905111222 cần 2PN 5-7tr Hải Châu")
    assert (lo, hi) == (5_000_000, 7_000_000), body
    for text in ("Khách Lan 0905111222 cần 2PN từ 5tr đến 7tr Hải Châu",
                 "Khach Lan 0905111222 can 2PN tu 5tr den 7tr Hai Chau"):
        lo, hi, body = _web_need(h, text)
        # parser.parse_query: {'bedrooms': 2.0, 'min_price': 5000000.0}, the 7tr is lost
        assert (lo, hi) == (5_000_000, 7_000_000), (text, body)
    saved = h.paste_client(OWNER, "Khách Hoa 0905444555 cần 2PN từ 5tr đến 7tr Hải Châu")
    assert saved, "paste saved nothing"
    assert (saved.get("budget_min"), saved.get("budget_max")) == (5_000_000, 7_000_000), saved
