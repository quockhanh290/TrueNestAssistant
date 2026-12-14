"""MONEY2 round 0 acceptance: unit buttons, small management fee, strict rent answer.

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail anything here. If a test looks wrong, stop and report.

Owner decisions 2/11 (.coord/money2/spec.md section 1):
1. Keep the number keyboard (inputmode decimal). Every money box made by
   forms.js gets two small buttons "tr" and "k". 10 + tr goes the MONEY road
   and shows 10.000.000.
2. A small management fee is asked again like a rent, one rule for bot and web.
3. A rent answer with a part that cannot be read is refused and asked again,
   without harming the post reader or real answers.

Needs MONEY in the tree (moneyCommit, moneyRead in forms.js). On main every
browser test here is red because the buttons do not exist.

Run from a build tree:
  copy this file and post_path_baseline.json to tests/acceptance/money2/
  python -m pytest tests/acceptance/money2/test_money2.py -q
Needs Playwright Chromium (the Codex sandbox cannot run those; coordinator does).
Every test uses a temporary DB (Harness) or no DB at all.
"""
import asyncio
import hashlib
import json
import os
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(os.environ.get("TN_TREE") or Path(__file__).resolve().parents[3])
V2 = ROOT / "webapp" / "static" / "v2"
HERE = Path(__file__).resolve().parent
for extra in (ROOT, ROOT / "tests", ROOT / "tests" / "acceptance" / "smallfix"):
    if str(extra) not in sys.path:
        sys.path.insert(0, str(extra))


def _group(n):
    return f"{n:,}".replace(",", ".")


# ------------------------------------------------------------ phrases
# Every value below was measured on main cc51e76 with parse_price_answer.
# Answers a broker really writes: they must keep exactly this reading.
KEEP = {
    # a clause after a comma or full stop stays free, like a second line
    # (pinned by e2efix3 test_e3_q3 and test_e3_z10)
    "Giá mới 13tr nhé, chủ nhà vừa giảm cho khách thuê lâu": 13_000_000,
    "giá mới 13tr": 13_000_000, "12tr, chủ nhà vừa giảm": 12_000_000,
    "12tr. Chủ nhà vừa giảm": 12_000_000,
    "12 triệu/tháng": 12_000_000, "12tr/th": 12_000_000, "12tr/tháng": 12_000_000,
    "12tr/thang": 12_000_000, "12 tr/th": 12_000_000, "12tr/1 tháng": 12_000_000,
    "12tr 1 tháng": 12_000_000, "12tr một tháng": 12_000_000,
    "12 triệu một tháng": 12_000_000, "12tr mỗi tháng": 12_000_000, "12tr tháng": 12_000_000,
    "12.000.000/tháng": 12_000_000, "12.000.000đ/tháng": 12_000_000,
    "12.000.000 vnd": 12_000_000, "12,000,000": 12_000_000,
    # Cập nhật 17/11 theo PRICEVI 22db61cb: khoảng giá tháng lấy cận dưới (Khanh 16/11).
    "10-12tr": 10_000_000, "10 - 12tr": 10_000_000, "10tr-12tr": 10_000_000,
    "10tr - 12tr": 10_000_000, "10 đến 12tr": 10_000_000, "từ 10 đến 12tr": 10_000_000,
    "từ 10tr đến 12tr": 10_000_000, "10~12tr": 10_000_000, "10-12 triệu": 10_000_000,
    "10-12 triệu/tháng": 10_000_000, "5-7tr": 5_000_000, "8-9tr": 8_000_000,
    "khoảng 8-9tr": 8_000_000, "5tr - 7tr": 5_000_000, "từ 5tr đến 7tr": 5_000_000,
    "tu 5tr den 7tr": 5_000_000,
    "giá 12tr": 12_000_000, "giá: 12tr": 12_000_000, "gia 12tr": 12_000_000,
    "giá thuê 12tr": 12_000_000, "giá cho thuê 12tr": 12_000_000, "thuê 12tr": 12_000_000,
    "cho thuê 12tr": 12_000_000, "tầm 12tr": 12_000_000, "khoảng 12tr": 12_000_000,
    "khoang 12tr": 12_000_000, "tam 12tr": 12_000_000, "rent 12tr": 12_000_000,
    "price 12tr": 12_000_000, "giá 12000000": 12_000_000, "gia: 13500000": 13_500_000,
    "price-9.000.000": 9_000_000, "giá thuê: 12 triệu/tháng": 12_000_000,
    "12tr nhé": 12_000_000, "12tr nha": 12_000_000, "12tr ạ": 12_000_000,
    "12tr thôi": 12_000_000, "12tr thương lượng": 12_000_000,
    "12tr có thương lượng": 12_000_000, "12tr, thương lượng": 12_000_000,
    "12tr tl": 12_000_000, "12tr (tl)": 12_000_000, "12tr/tháng nhé": 12_000_000,
    "12tr.": 12_000_000, "12tr!": 12_000_000,
    "$500": 13_000_000, "500$": 13_000_000, "500 usd": 13_000_000, "500usd": 13_000_000,
    "$500/tháng": 13_000_000, "500 usd/tháng": 13_000_000,
    "12tr": 12_000_000, "12 tr": 12_000_000, "12 triệu": 12_000_000, "12m": 12_000_000,
    "15 củ": 15_000_000, "12tr5": 12_500_000, "8 tr 5": 8_500_000,
    "12tr5/tháng": 12_500_000, "12,5tr/tháng": 12_500_000, "giá 12tr5": 12_500_000,
    "9,5": 9_500_000, "14,5": 14_500_000, "14.5": 14_500_000,
    # pinned by tests/acceptance/smallfix/test_sf_gate_r2.py:68-77: a note on a later line
    "12tr\nthương lượng": 12_000_000, "Giá: 8tr\n(bao phí quản lý)": 8_000_000,
    "8tr/tháng\ncọc 1 tháng": 8_000_000,
}
# main stores 12tr / 1,5 tỷ / 7,5tr for these and loses or guesses a part.
REFUSE = [
    "12tr abc", "12tr abc def", "abc 12tr", "12 triệu xyz", "12tr5abc", "abc\n12tr",
    "15 triệu 1500 nghìn", "15tr 1500k", "1.500tr", "1,500tr", "1.500 triệu", "7.500.000k",
    "12tr rưỡi", "12tr/ngày", "12tr/tuần", "12tr/năm", "12tr/người",
]
# main already refuses these: must stay refused (R17 probes).
STILL_NOTHING = ["abc", "12 chai", "$500/week", "$500/night", "-5tr", "500k/đêm", "thương lượng", ""]
# bare small numbers: the reader gives nothing, the shared check asks in millions
STILL_ASKED = [("10", 10_000_000), ("145", 145_000_000), ("500", 500_000_000)]
SAMPLE_READ = ["12 triệu/tháng", "12tr/th", "10-12tr", "giá 12tr", "12tr thương lượng", "12tr"]
SAMPLE_REFUSE = ["12tr abc", "15 triệu 1500 nghìn", "1.500tr", "12tr/năm"]


# ------------------------------------------------------------ reader
@pytest.mark.parametrize("typed,vnd", list(KEEP.items()), ids=lambda v: repr(v)[:24])
def test_a_real_answer_keeps_todays_reading(typed, vnd):
    """Cập nhật 17/11 theo PRICEVI 22db61cb (khoảng giá lấy cận dưới)."""
    import db.money as money
    assert money.parse_price_answer(typed) == vnd, typed


@pytest.mark.parametrize("typed", REFUSE)
def test_an_answer_with_an_unreadable_part_is_refused_by_the_reader(typed):
    import db.money as money
    assert money.parse_price_answer(typed) is None, typed


@pytest.mark.parametrize("typed", STILL_NOTHING)
def test_text_refused_today_stays_refused(typed):
    import db.money as money
    assert money.parse_price_answer(typed) is None, typed


@pytest.mark.parametrize("typed", REFUSE + STILL_NOTHING[:-1])
def test_the_shared_check_refuses_the_same_text_and_never_stores_a_number(typed):
    from db.validate import FieldError, listing_value
    with pytest.raises(FieldError) as err:
        listing_value("price_vnd", typed, property_types=[], furnishing_values=[], balcony_directions=[])
    assert err.value.reason not in ("price_maybe_millions",), typed


@pytest.mark.parametrize("typed,suggest", STILL_ASKED)
def test_a_bare_small_rent_is_still_asked_in_millions(typed, suggest):
    from db.validate import FieldError, listing_value
    with pytest.raises(FieldError) as err:
        listing_value("price_vnd", typed, property_types=[], furnishing_values=[], balcony_directions=[])
    assert (err.value.reason, err.value.suggested_value) == ("price_maybe_millions", suggest)


def test_the_form_snapshot_reader_still_reads_a_stored_price():
    """webapp/api.py:509 compares a form snapshot with parse_price_answer."""
    import db.money as money
    for stored in ("12000000", "12000000.0", 12000000, 12000000.0, "14500000.0"):
        assert money.parse_price_answer(stored) == int(float(stored)), stored


def test_the_free_text_post_reader_itself_keeps_reading_inside_a_sentence():
    """parser.parse_price is the post reader. The strict rule is for answers only."""
    from intake import parser
    assert parser.parse_price("12tr abc")[0] == 12_000_000
    assert parser.parse_price("Cho thuê căn 2PN giá 10tr/tháng")[0] == 10_000_000


# ------------------------------------------------------------ post path
def _first_existing(*paths):
    """The first path that exists (the main-checkout D: path on Windows, else the same file in this tree)."""
    return next((p for p in paths if p.exists()), paths[0])


def _posts():
    out = []
    for name, path, field in (
            ("fwdfix_corpus", _first_existing(Path(r"D:\TrueNest\TrueNestAssistant\.coord\fwdfix\sim\corpus.json"),
                                              ROOT / ".coord" / "fwdfix" / "sim" / "corpus.json"), "text"),
            ("gold_posts", Path(os.environ.get("GOLD_POSTS_JSON") or r"D:\TrueNest\TrueNestPARSEGOLD\gold_posts.json"),
             None)):
        if not path.exists():
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            data = next((data[k] for k in ("posts", "items", "rows", "data", "cases") if isinstance(data.get(k), list)),
                        list(data.values()))
        for item in data:
            if isinstance(item, str):
                out.append((name, item))
            elif isinstance(item, dict):
                for key in ("text", "raw_text", "body", "post", "content", "description"):
                    if isinstance(item.get(key), str) and item[key].strip():
                        out.append((name, item[key]))
                        break
    return out


@pytest.mark.xfail(strict=False, reason="chờ việc C .coord/parser-amen-hl/PLAN.md — Khanh 14/11")
def test_no_post_changes_on_the_post_reading_path():
    """Owner: pass = 0 posts change. Baseline is main cc51e76 (spec section 5)."""
    from intake import parser
    from db import listing_rules
    base = json.loads((HERE / "post_path_baseline.json").read_text(encoding="utf-8"))
    posts = _posts()
    corpus = [p for p in posts if p[0] == "fwdfix_corpus"]
    assert len(corpus) == 30, len(corpus)
    priced = 0
    changed = []
    for name, text in posts:
        key = hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]
        want = base[name][key]
        price = parser.parse_price(text)
        field = (parser.parse_listing(text).get("fields") or {}).get("price_vnd")
        got = [price[0], price[1], field, listing_rules.price_answer_is_new_post(text)]
        priced += want[0] is not None
        if got != want:
            changed.append((name, key, want, got))
    assert priced >= 25, priced      # the walk really saw priced posts
    assert changed == [], changed[:5]


# ------------------------------------------------------------ bot = web, rent
@pytest.fixture
def h(monkeypatch, tmp_path):
    from sf_harness import Harness
    monkeypatch.setenv("LISTING_AI", "0")
    return Harness(monkeypatch, tmp_path)


def _stored(lid, field="price_vnd"):
    import db
    return db.get_listing(lid)["parsed"].get(field)


def _bot_edit(h, typed):
    from sf_harness import OWNER
    lid = h.listing()
    h.tap(OWNER, f"editfield:{lid}:price_vnd:0")
    return h.texts(h.text(OWNER, typed)), _stored(lid)


def _bot_intake(h, typed):
    from intake import feat_intake
    from sf_harness import OWNER
    lid = h.listing(status="pending_info", drop=("price_vnd",))
    ctx = h.ctx(OWNER)
    ctx.user_data.pop("awaiting", None)
    asyncio.run(feat_intake._ask_missing(OWNER, OWNER, lid, "price_vnd", ctx, []))
    return h.texts(h.text(OWNER, typed)), _stored(lid)


def _bot_refresh(h, typed):
    from sf_harness import OWNER
    lid = h.listing()
    h.ctx(OWNER).user_data["refresh_discount"] = {"listing_id": lid}
    return h.texts(h.text(OWNER, typed)), _stored(lid)


def _bot_guided(h, typed):
    from intake import feat_intake
    from sf_harness import OWNER
    gd = {"step": feat_intake.GUIDED_STEPS.index("price"), "answers": {}}
    ctx = h.ctx(OWNER)
    ctx.user_data["guided"] = gd
    out = h.texts(h.text(OWNER, typed))
    ctx.user_data.pop("guided", None)
    return out, gd["answers"].get("price_vnd")


def _web(h, typed):
    lid = h.listing()
    status, body = h.web("PUT", f"/api/listing/{lid}", {"fields": {"price_vnd": typed}})
    return status, body, _stored(lid)


@pytest.mark.parametrize("path", [_bot_edit, _bot_intake, _bot_refresh, _bot_guided],
                         ids=["edit", "intake", "refresh", "guided"])
@pytest.mark.parametrize("typed", SAMPLE_REFUSE)
def test_no_bot_path_stores_a_price_from_an_answer_with_an_unreadable_part(h, path, typed):
    out, stored = path(h, typed)
    old = {"_bot_edit": 12_000_000, "_bot_refresh": 12_000_000}.get(path.__name__)
    assert stored == old, (typed, out, stored)    # price unchanged, or still empty
    assert out.strip(), "the broker must get an answer"


@pytest.mark.parametrize("path", [_bot_edit, _bot_intake, _bot_refresh, _bot_guided],
                         ids=["edit", "intake", "refresh", "guided"])
@pytest.mark.parametrize("typed", SAMPLE_READ)
def test_every_bot_path_reads_a_real_answer_the_same(h, path, typed):
    """Cập nhật 17/11 theo PRICEVI 22db61cb ("10-12tr" lưu 10tr qua KEEP)."""
    out, stored = path(h, typed)
    assert stored == KEEP[typed], (typed, out, stored)


@pytest.mark.parametrize("typed", SAMPLE_REFUSE)
def test_the_mini_app_refuses_the_same_answer_with_a_reason(h, typed):
    status, body, stored = _web(h, typed)
    assert status == 400 and stored == 12_000_000, (typed, status, body, stored)


@pytest.mark.parametrize("typed", SAMPLE_READ)
def test_the_mini_app_reads_the_same_answer_as_the_bot(h, typed):
    """Cập nhật 17/11 theo PRICEVI 22db61cb ("10-12tr" lưu 10tr qua KEEP)."""
    status, body, stored = _web(h, typed)
    assert status == 200 and stored == KEEP[typed], (typed, status, body, stored)
    assert _bot_edit(h, typed)[1] == stored


def test_guided_and_refresh_read_a_decimal_like_the_other_paths(h):
    """They called parser.parse_price, which reads 14,5 as nothing. One reader now."""
    assert _bot_guided(h, "14,5")[1] == 14_500_000
    assert _bot_refresh(h, "14,5")[1] == 14_500_000


# ------------------------------------------------------------ management fee
FEE_ASKS = [("2", 2_000_000), ("2,5", 2_500_000), ("2.5", 2_500_000), ("20", 20_000_000)]
FEE_ASKS_NO_SUGGESTION_RULE = ["21", "500", "999"]     # the suggestion is an open question (spec 7.1)
FEE_READS = [("2tr", 2_000_000), ("2,5tr", 2_500_000), ("500k", 500_000), ("500.000", 500_000),
             ("2.500.000", 2_500_000), ("2500000", 2_500_000), ("1.500", 1_500), ("1000", 1_000),
             ("20tr", 20_000_000), ("0", 0)]
FEE_REFUSED = ["abc", "12tr abc", "21tr", "-1"]


def _fee(value):
    from db.validate import FieldError, listing_value
    try:
        return ("ok", listing_value("management_fee", value, property_types=[], furnishing_values=[],
                                    balcony_directions=[]))
    except FieldError as e:
        return ("err", e.reason, e.suggested_value)


@pytest.mark.parametrize("typed,suggest", FEE_ASKS)
def test_a_small_typed_fee_is_asked_like_a_rent(typed, suggest):
    assert _fee(typed) == ("err", "price_maybe_millions", suggest)


@pytest.mark.parametrize("typed", FEE_ASKS_NO_SUGGESTION_RULE)
def test_a_small_typed_fee_is_never_stored(typed):
    got = _fee(typed)
    assert got[0] == "err", got


@pytest.mark.parametrize("typed", FEE_ASKS_NO_SUGGESTION_RULE)
def test_a_fee_from_21_to_999_is_asked_in_thousands(typed):
    """Owner 2/11 (spec 11.1): "500" as a fee suggests 500 nghìn, not 500 triệu."""
    assert _fee(typed) == ("err", "price_maybe_thousands", int(typed) * 1000)


def test_the_thousands_question_says_nghin():
    """The bot and web share db/listing_rules._listing_error_text_base for this text."""
    from db.listing_rules import _listing_error_text_base
    text = _listing_error_text_base("management_fee", "price_maybe_thousands", 500_000)
    assert "500 nghìn" in text and "triệu/tháng" not in text, text


@pytest.mark.parametrize("typed,vnd", FEE_READS)
def test_a_readable_fee_is_stored_in_full(typed, vnd):
    # main: "500.000" -> 500 and "1.500" -> 1.5 (to_number tries float first)
    got = _fee(typed)
    assert got[0] == "ok" and got[1] == vnd, (typed, got)


@pytest.mark.parametrize("typed", FEE_REFUSED)
def test_an_unreadable_fee_is_refused(typed):
    assert _fee(typed)[0] == "err", typed


def test_an_empty_fee_stays_allowed():
    assert _fee("") == ("ok", None)


@pytest.mark.parametrize("stored", [500, 500.0, 2.5])
def test_a_small_fee_already_saved_does_not_block_other_edits(h, stored):
    """db.update_listing validates the whole parsed dict strictly (db/listings.py:226).
    Rows written before this lane hold small numbers; only typed text is asked."""
    import db
    from sf_harness import OWNER
    lid = h.listing()
    parsed = dict(db.get_listing(lid)["parsed"])
    parsed["management_fee"] = stored
    db.update_listing(lid, parsed=parsed, lenient=True)
    assert _stored(lid, "management_fee") == stored
    parsed["bedrooms"] = 3
    db.update_listing(lid, parsed=parsed)
    assert _stored(lid, "bedrooms") == 3 and _stored(lid, "management_fee") == stored
    assert h.web("PUT", f"/api/listing/{lid}", {"fields": {"bedrooms": 1}}, uid=OWNER)[0] == 200


def _fee_answer(h, lid, typed):
    """The bot takes a fee only in the after-save question (feat_intake.py:1307,
    2868-2887). The edit picker has no fee entry: _EDIT_QUESTION has no key for it."""
    from sf_harness import OWNER
    ctx = h.ctx(OWNER)
    ctx.user_data["optional_followup"] = {"listing_id": lid, "fields": ["management_fee"]}
    ctx.user_data["awaiting"] = {"listing_id": lid, "field": "management_fee", "remaining": [],
                                 "optional_followup": True}
    return h.texts(h.text(OWNER, typed))


@pytest.mark.parametrize("typed,_s", FEE_ASKS)
def test_bot_asks_about_a_small_fee_and_keeps_waiting(h, typed, _s):
    from sf_harness import OWNER
    lid = h.listing(management_fee=300_000)
    reply = _fee_answer(h, lid, typed)
    assert _stored(lid, "management_fee") == 300_000, reply
    assert "triệu" in reply, reply                      # listing_rules: asks in millions
    assert "Phí quản lý" in reply, reply
    assert h.texts(h.text(OWNER, "2tr")) and _stored(lid, "management_fee") == 2_000_000


@pytest.mark.parametrize("typed,vnd", [x for x in FEE_READS if x[0] != "0"])
def test_bot_and_mini_app_store_the_same_fee(h, typed, vnd):
    lid = h.listing()
    reply = _fee_answer(h, lid, typed)
    assert _stored(lid, "management_fee") == vnd, (typed, reply)
    lid2 = h.listing()
    status, body = h.web("PUT", f"/api/listing/{lid2}", {"fields": {"management_fee": typed}})
    assert status == 200 and _stored(lid2, "management_fee") == vnd, (typed, status, body)


@pytest.mark.parametrize("typed,suggest", FEE_ASKS)
def test_mini_app_asks_about_a_small_fee_like_a_rent(h, typed, suggest):
    lid = h.listing(management_fee=300_000)
    status, body = h.web("PUT", f"/api/listing/{lid}", {"fields": {"management_fee": typed}})
    assert status == 400, (typed, body)
    assert body.get("reason") == "price_maybe_millions" and body.get("suggested_value") == suggest, body
    assert _stored(lid, "management_fee") == 300_000


def test_a_small_fee_in_the_after_save_questions_is_asked_not_treated_as_a_new_post(h):
    """feat_intake _handle_answer, optional_followup: an error from _validate_edit
    sends the text to _process_buffer as a new post. A small number is a fee."""
    import db
    from sf_harness import OWNER
    lid = h.listing(status="submitted")
    ctx = h.ctx(OWNER)
    ctx.user_data["optional_followup"] = {"listing_id": lid, "fields": ["management_fee"]}
    ctx.user_data["awaiting"] = {"listing_id": lid, "field": "management_fee", "remaining": [],
                                 "optional_followup": True}
    before = len(db.list_listings(OWNER)) if hasattr(db, "list_listings") else None
    reply = h.texts(h.text(OWNER, "2"))
    assert _stored(lid, "management_fee") is None, reply
    assert "triệu" in reply, reply
    assert (ctx.user_data.get("awaiting") or {}).get("field") == "management_fee"
    if before is not None:
        assert len(db.list_listings(OWNER)) == before
    h.text(OWNER, "2tr")
    assert _stored(lid, "management_fee") == 2_000_000


# ------------------------------------------------------------ the buttons (browser)
STUBS = r"""
(function () {
  var fn = function () { return ''; };
  window.TrueNestUI = new Proxy({}, { get: function (t, k) {
    if (k === 'esc') return function (s) { return String(s == null ? '' : s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/"/g,'&quot;'); };
    if (k === 'ICON') return new Proxy({}, { get: function () { return fn; } });
    /* BROKER-EN 08/12: forms.js reads UI.T / UI.TN / UI.sv / UI.addressText / UI.lang / UI.address when present and
       falls back to the Vietnamese words otherwise; a stub answering '' for them blanked every label (the tr/k buttons). */
    if (['T', 'TN', 'sv', 'addressText', 'lang', 'address'].indexOf(k) >= 0) return undefined;
    return fn; } });
  window.TrueNestAPI = new Proxy({}, { get: function (t, k) { return k === 'newKey' ? function () { return 'k'; } : function () { return Promise.resolve({}); }; } });
  window.TrueNestApp = new Proxy({}, { get: function (t, k) { return k === 'current' ? function () { return '/x'; } : fn; } });
  var haptic = new Proxy({}, { get: function () { return fn; } });
  window.TrueNestPlatform = new Proxy({}, { get: function (t, k) { return k === 'haptic' ? haptic : fn; } });
})();
"""
MOUNT = r"""
(function (values, texts) {
  var host = document.getElementById('host');
  var cfg = { title: 't', mainText: 'Lưu',
    sections: [{ title: 'Tiền', fields: [
      { name: 'price_vnd', label: 'Giá', type: 'money' },
      { name: 'management_fee', label: 'Phí quản lý', type: 'money', optional: true },
      { name: 'budget_max', label: 'Ngân sách', type: 'money', optional: true },
      { name: 'note', label: 'Ghi chú', type: 'text', optional: true }] }],
    values: values || {} };
  if (texts) cfg.texts = texts;
  window.__api = window.TrueNestForms.create({ el: host, path: '/x', query: {} }, cfg);
})
"""
TOKENS = (V2 / "tokens.css")
APP_CSS = (V2 / "app2.css")


@pytest.fixture(scope="module")
def browser():
    pw = pytest.importorskip("playwright.sync_api")
    with pw.sync_playwright() as p:
        b = p.chromium.launch()
        yield b
        b.close()


def _open(browser, values=None, texts=None):
    pg = browser.new_page(viewport={"width": 390, "height": 800})
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.set_content('<!doctype html><meta charset="utf-8"><body><div class="view"><div id="host"></div></div>')
    pg.add_style_tag(content=TOKENS.read_text(encoding="utf-8"))
    pg.add_style_tag(content=APP_CSS.read_text(encoding="utf-8"))
    pg.add_script_tag(content=STUBS)
    pg.add_script_tag(content=(V2 / "forms.js").read_text(encoding="utf-8"))
    pg.evaluate("([v, t]) => (" + MOUNT.strip() + ")(v, t)", [values or {}, texts])
    pg.page_errors = errors
    return pg


@pytest.fixture
def page(browser):
    pg = _open(browser)
    yield pg
    pg.close()


def _unit(pg, field, unit):
    return pg.locator(f'[data-row="{field}"] button', has_text=re.compile(rf"^\s*{unit}\s*$"))


def _type(pg, field, typed):
    loc = pg.locator(f'input[name="{field}"]')
    loc.fill("")
    if typed:
        loc.press_sequentially(typed)
    return loc


def _state(pg, field):
    box = pg.locator(f'input[name="{field}"]').input_value()
    sent = pg.evaluate("v => String(window.TrueNestForms.moneyParse(v).value)", box)
    return box, sent


@pytest.mark.parametrize("field", ["price_vnd", "management_fee", "budget_max"])
def test_every_money_box_has_one_tr_and_one_k_button(page, field):
    assert _unit(page, field, "tr").count() == 1
    assert _unit(page, field, "k").count() == 1
    assert page.locator(f'[data-row="{field}"] button[type="button"]').count() >= 2


def test_a_box_that_is_not_money_has_no_unit_buttons(page):
    assert page.locator('[data-row="note"] button').count() == 0


def test_the_buttons_are_on_a_vietnamese_text_map(browser):
    """Owner 2/11 (spec 11.5): a renter form with cfg.texts shows tr/k only when the
    text map carries money_unit_tr and money_unit_k, which only the Vietnamese map has."""
    pg = _open(browser, texts={"form_invalid_title": "x", "money_unit_tr": "tr", "money_unit_k": "k"})
    try:
        assert _unit(pg, "price_vnd", "tr").count() == 1 and _unit(pg, "price_vnd", "k").count() == 1
    finally:
        pg.close()


def test_a_foreign_text_map_has_no_unit_buttons(browser):
    pg = _open(browser, texts={"form_invalid_title": "x"})
    try:
        assert _unit(pg, "price_vnd", "tr").count() == 0 and _unit(pg, "price_vnd", "k").count() == 0
    finally:
        pg.close()


@pytest.mark.parametrize("lang,has", [("vi", True), ("en", False), ("ru", False), ("zh", False), ("ko", False)])
def test_only_the_vietnamese_renter_texts_carry_the_unit_labels(lang, has):
    from renter import renter_text
    texts = renter_text._TEXT[lang]
    assert (("money_unit_tr" in texts) and ("money_unit_k" in texts)) == has
    if has:
        assert (texts["money_unit_tr"], texts["money_unit_k"]) == ("tr", "k")


@pytest.mark.parametrize("typed,unit,vnd", [
    ("10", "tr", 10_000_000), ("9,5", "tr", 9_500_000), ("14.5", "tr", 14_500_000),
    ("0,5", "tr", 500_000), ("1", "tr", 1_000_000), ("500", "k", 500_000),
    ("999", "k", 999_000), ("12,5", "tr", 12_500_000), ("2", "tr", 2_000_000)])
@pytest.mark.parametrize("field", ["price_vnd", "management_fee"])
def test_number_then_unit_button_becomes_the_full_grouped_number(page, field, typed, unit, vnd):
    _type(page, field, typed)
    _unit(page, field, unit).click()
    box, sent = _state(page, field)
    assert (box, sent) == (_group(vnd), str(vnd)), (typed, unit, box, sent)
    assert str(page.evaluate("n => window.__api.values()[n]", field)) in (_group(vnd), str(vnd))


@pytest.mark.parametrize("typed,unit,vnd", [("10", "tr", 10_000_000), ("500", "k", 500_000)])
def test_tapping_twice_or_tapping_the_other_unit_changes_nothing(page, typed, unit, vnd):
    _type(page, "price_vnd", typed)
    _unit(page, "price_vnd", unit).click()
    _unit(page, "price_vnd", unit).click()
    assert _state(page, "price_vnd")[0] == _group(vnd)
    _unit(page, "price_vnd", "k" if unit == "tr" else "tr").click()
    assert _state(page, "price_vnd") == (_group(vnd), str(vnd))


@pytest.mark.parametrize("typed,vnd", [("10tr", 10_000_000), ("500k", 500_000), ("12tr5", 12_500_000),
                                       ("15 triệu 500 nghìn", 15_500_000), ("7.500.000đ", 7_500_000)])
@pytest.mark.parametrize("unit", ["tr", "k"])
def test_a_box_that_already_has_a_unit_only_becomes_its_own_number(page, typed, vnd, unit):
    """Spec 3.3: the button never adds a second unit, it never multiplies."""
    _type(page, "price_vnd", typed)
    _unit(page, "price_vnd", unit).click()
    assert _state(page, "price_vnd") == (_group(vnd), str(vnd)), (typed, unit)


@pytest.mark.parametrize("typed", ["12tr abc", "abc", "1.500tr", "15 triệu 1500 nghìn"])
@pytest.mark.parametrize("unit", ["tr", "k"])
def test_a_box_the_reader_refuses_is_left_as_typed(page, typed, unit):
    _type(page, "price_vnd", typed)
    _unit(page, "price_vnd", unit).click()
    assert _state(page, "price_vnd") == (typed, typed), (typed, unit)


@pytest.mark.parametrize("typed,shown", [("14500000", "14.500.000"), ("500000", "500.000"), ("1500", "1.500")])
@pytest.mark.parametrize("unit", ["tr", "k"])
def test_a_number_of_a_thousand_or_more_is_never_multiplied(page, typed, shown, unit):
    _type(page, "price_vnd", typed)
    _unit(page, "price_vnd", unit).click()
    assert _state(page, "price_vnd")[0] == shown, (typed, unit)


@pytest.mark.parametrize("unit", ["tr", "k"])
def test_an_empty_or_zero_box_is_left_alone(page, unit):
    _unit(page, "price_vnd", unit).click()
    assert _state(page, "price_vnd")[0] == ""
    _type(page, "price_vnd", "0")
    _unit(page, "price_vnd", unit).click()
    assert _state(page, "price_vnd")[0] == "0"


def test_a_prefilled_amount_is_not_multiplied(browser):
    pg = _open(browser, values={"price_vnd": 12_000_000})
    try:
        before = _state(pg, "price_vnd")[0]
        assert before == "12.000.000"
        _unit(pg, "price_vnd", "tr").click()
        _unit(pg, "price_vnd", "k").click()
        assert _state(pg, "price_vnd")[0] == before
    finally:
        pg.close()


def test_the_unit_button_counts_as_a_change_to_the_form(browser):
    pg = _open(browser, values={"price_vnd": 9})
    try:
        _type(pg, "price_vnd", "13")
        _unit(pg, "price_vnd", "tr").click()
        assert str(pg.evaluate("window.__api.values().price_vnd")) in ("13.000.000", "13000000")
    finally:
        pg.close()


def test_the_small_amount_hint_goes_away_after_the_button(page):
    _type(page, "price_vnd", "10")
    hint = page.locator('[data-hint="price_vnd"]')
    assert hint.is_visible(), "main shows the under-1.000 hint at 10"
    _unit(page, "price_vnd", "tr").click()
    assert hint.is_hidden() or hint.inner_text().strip() == ""


def test_one_box_does_not_touch_the_next_box(page):
    _type(page, "price_vnd", "10")
    _type(page, "budget_max", "15")
    _unit(page, "budget_max", "tr").click()
    box_a = page.locator('input[name="price_vnd"]').input_value()
    assert box_a == "10" and _state(page, "budget_max")[0] == "15.000.000"


def test_the_number_keyboard_stays(page):
    """Owner decision 1; tests/test_money_input.py and SMALLFIX pin the same."""
    box = page.locator('input[name="price_vnd"]')
    assert box.get_attribute("inputmode") == "decimal"
    assert box.get_attribute("pattern") == "[0-9.,]*"


def test_the_box_stays_usable_at_390_and_nothing_is_pinned_to_the_bottom(page):
    box = page.locator('input[name="price_vnd"]').bounding_box()
    tr = _unit(page, "price_vnd", "tr").bounding_box()
    k = _unit(page, "price_vnd", "k").bounding_box()
    assert box["width"] >= 150, box
    assert tr["x"] >= box["x"] + box["width"] - 1 and k["x"] >= tr["x"] + tr["width"], (box, tr, k)
    assert k["x"] + k["width"] <= 390 and tr["height"] >= 30 and tr["width"] >= 32, (tr, k)
    assert page.evaluate("document.documentElement.scrollWidth") <= 390
    pos = page.evaluate("""() => Array.from(document.querySelectorAll('[data-row="price_vnd"] *'))
        .map(e => getComputedStyle(e).position)""")
    assert "fixed" not in pos and "sticky" not in pos, pos


def test_the_buttons_follow_the_design_rules(page):
    tr = _unit(page, "price_vnd", "tr")
    style = tr.evaluate("""e => { const s = getComputedStyle(e); return {sel: s.userSelect || s.webkitUserSelect,
        font: s.fontFamily, body: getComputedStyle(document.querySelector('input[name="price_vnd"]')).fontFamily}; }""")
    assert style["sel"] == "none", style                 # CLAUDE.md B11
    assert style["font"] == style["body"], style         # same type family as the box
    box_sel = page.locator('input[name="price_vnd"]').evaluate("e => getComputedStyle(e).userSelect")
    assert box_sel != "none"                             # a phone or price stays selectable


def test_no_colour_is_written_outside_the_token_file():
    pattern = re.compile(r"#[0-9a-fA-F]{3,6}\b")
    for name in ("forms.js", "app2.css"):
        hits = pattern.findall((V2 / name).read_text(encoding="utf-8"))
        assert hits == [], (name, hits[:5])


def test_no_page_error_while_tapping(page):
    _type(page, "price_vnd", "10")
    _unit(page, "price_vnd", "tr").click()
    _unit(page, "management_fee", "k").click()
    assert page.page_errors == [], page.page_errors


@pytest.mark.parametrize("typed,unit", [("10", "tr"), ("9,5", "tr"), ("500", "k")])
def test_web_with_a_button_stores_what_the_bot_stores_for_the_same_words(browser, typed, unit):
    """Unit button (web) = typing the unit in the bot: one reader, same number."""
    import db.money as money
    pg = _open(browser)
    try:
        _type(pg, "price_vnd", typed)
        _unit(pg, "price_vnd", unit).click()
        sent = _state(pg, "price_vnd")[1]
    finally:
        pg.close()
    assert money.parse_price_answer(sent) == money.parse_price_answer(typed + unit)
