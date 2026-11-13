"""SMALLFIX C acceptance: "14.5" / "14,5" in a price box is saved straight as
14,5 triệu on the mini app and on the bot, with no confirm step; a bare
"14500000" is accepted by the bot as by the web; three digits after a dot
stay a thousands group; one shared money reader (db/money.py) used by bot and
web; the price box opens the decimal keyboard (gate round 0, G1).

ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail these
tests. Make them pass by changing product code only. If a test looks wrong,
stop and report file:line and the reason.

Real paths (rule R7):
  web = the real webapp/static/v2/forms.js money box in node (what the box
        shows after the input event and what pages-forms.js:47 sends), then
        PUT /api/listing/<id> through a real HTTP server, once (no confirm).
  bot = edit flow editfield:<lid>:price_vnd:0 + text (feat_listings.py
        :1029-1037), and the missing-price question of intake
        (feat_intake.py:1881-1889).

Sources (rule R8), measured 23/10 on f01dfb2:
  forms.js:41-46 moneyParse strips every non-digit: "14.5" shows and sends
    "145"; the server then answers price_maybe_millions with suggested_value
    145,000,000 (db/validate.py:246-252) and the text "ý anh là 145000000
    triệu/tháng" (db/listing_rules.py:157).
  forms.js:141 money fields use inputmode numeric, :145 pattern="[0-9]*".
  bot edit "14.5" -> "Giá này em chưa hiểu..." (parser.parse_price needs a
    unit); bot intake "14.5" -> "Em chưa hiểu giá này lắm..."; "14,5tr"
    already reads 14,500,000; bare "14500000" is refused by the bot and
    saved by the web.
  owner 21/10 (memory project-xbroker-v1-decisions-21-10): "14.5" or "14,5"
    means 14,5 triệu, bot too. Owner 23/10 (round 0b): saved straight, no
    confirm; "15.000" stays thousands; bot accepts bare "14500000" through
    the shared reader. Owner 19/10 (memory project-ui-fix-decisions-19-10):
    numeric keyboard with a decimal dot.
  spec = _spec_smallfix.md section C.
"""
import asyncio
from pathlib import Path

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


def _web_price(h, lid, typed):
    """Type into the real money box and send once what the page sends.
    Returns (shown, status, body, stored)."""
    box = js_money([typed])[typed]
    status, body = h.web("PUT", f"/api/listing/{lid}", {"fields": {"price_vnd": box["sent"]}})
    return box["shown"], status, body, _stored(lid)


def _bot_edit_price(h, lid, typed):
    h.tap(OWNER, f"editfield:{lid}:price_vnd:0")
    out = h.texts(h.text(OWNER, typed))
    return out, _stored(lid)


def _bot_intake_price(h, typed):
    lid = h.listing(status="pending_info", drop=("price_vnd",))
    ctx = h.ctx(OWNER)
    ctx.user_data.pop("awaiting", None)
    asyncio.run(feat_intake._ask_missing(OWNER, OWNER, lid, "price_vnd", ctx, []))
    assert ctx.user_data["awaiting"]["field"] == "price_vnd"
    out = h.texts(h.text(OWNER, typed))
    return out, _stored(lid)


def test_money_box_keeps_the_decimal_and_full_numbers_unchanged():
    got = js_money(["14.5", "14,5", "14500000", "36.000.000", "14", "14500", "15.000"])
    # must-stay partners (pass on main, tests/test_money_input.py pins them)
    assert got["14500000"] == {"shown": "14.500.000", "sent": "14500000",
                               "sent_raw_paste": "14500000"}, got["14500000"]
    assert got["36.000.000"]["sent"] == "36000000", got["36.000.000"]
    assert got["14"]["sent"] == "14", got["14"]
    # must-stay-empty partners: three digits after a dot are a thousands
    # group, never a decimal (owner 23/10: "15.000" stays thousands)
    assert got["14500"]["shown"] == "14.500" and got["14500"]["sent"] == "14500", got["14500"]
    assert got["15.000"]["shown"] == "15.000" and got["15.000"]["sent"] == "15000", got["15.000"]
    # forms.js:41-46 + :51-63: the dot is stripped, the box shows "145"
    for typed in ("14.5", "14,5"):
        assert got[typed]["shown"] != "145" and got[typed]["sent"] != "145", got[typed]


def test_price_box_opens_the_decimal_keyboard():
    source = Path(FORMS_JS).read_text(encoding="utf-8")
    # forms.js:141 'numeric' (no dot on the iPhone pad); owner 19/10: decimal
    assert "f.type === 'money' ? 'decimal'" in source
    assert "f.type === 'money' ? 'numeric'" not in source
    assert 'pattern="[0-9]*" data-money' not in source          # forms.js:145
    assert 'pattern="[0-9.,]*" data-money' in source


def test_web_price_box_14_5_saves_fourteen_and_a_half_million_without_confirm(h):
    lid = h.listing()
    # must-stay partner (passes on main): a full number saves as typed
    _, status, body, stored = _web_price(h, lid, "14500000")
    assert status == 200 and stored == M145, (status, body, stored)
    for typed in ("14,5", "14.5"):
        lid2 = h.listing()
        shown, status, body, stored = _web_price(h, lid2, typed)
        # main: sends "145", 400 price_maybe_millions (db/validate.py:246-252)
        assert status == 200, (typed, shown, body)
        assert stored == M145, (typed, shown, stored)


def test_web_small_number_still_asks_and_names_the_right_amount(h):
    lid = h.listing()
    shown, status, body, stored = _web_price(h, lid, "145")
    # must-stay partner (passes on main): a bare small number is not saved
    assert status == 400 and body.get("reason") == "price_maybe_millions", body
    assert body.get("suggested_value") == 145_000_000, body
    assert stored == 12_000_000
    # db/listing_rules.py:157 prints the full VND before "triệu":
    # "ý anh là 145000000 triệu/tháng". The pronoun part goes to the
    # pronoun lane; only the number is checked here.
    text = body.get("error_vi") or ""
    assert "145000000 triệu" not in text, text
    assert "145 triệu" in text, text


def test_bot_edit_price_14_5_and_bare_full_number_save(h):
    lid = h.listing()
    # must-stay partners (pass on main)
    assert _bot_edit_price(h, lid, "14,5tr")[1] == M145
    assert _bot_edit_price(h, lid, "abc")[1] == M145          # garbage refused
    lid2 = h.listing()
    out, stored = _bot_edit_price(h, lid2, "14.5")
    # feat_listings.py:1029-1037 parse_price("14.5") -> None, price stays 12tr
    assert stored == M145, (out, stored)
    assert "chưa hiểu" not in out, out
    lid3 = h.listing()
    out, stored = _bot_edit_price(h, lid3, "14500000")
    # owner 23/10 C3: the bot accepts a bare full number like the web
    assert stored == M145, (out, stored)


def test_bot_intake_price_answer_14_5_and_bare_full_number_save(h):
    out, stored = _bot_intake_price(h, "14.5")
    # feat_intake.py:1881-1889 parse_price("14.5") -> "Em chưa hiểu giá này lắm"
    assert stored == M145, (out, stored)
    out, stored = _bot_intake_price(h, "14500000")
    assert stored == M145, (out, stored)


def test_bot_and_web_save_the_same_price_for_the_same_typing(h):
    for typed in ("14.5", "14,5", "14500000", "14.500.000"):
        web_lid, bot_lid = h.listing(), h.listing()
        bot_stored = _bot_edit_price(h, bot_lid, typed)[1]
        web_stored = _web_price(h, web_lid, typed)[3]
        assert web_stored == bot_stored == M145, (typed, web_stored, bot_stored)


def test_bot_and_web_share_one_money_reader(h, monkeypatch):
    """Spy on the shared reader: the bot edit, the bot intake answer and the
    web PUT all go through db.money (owner 23/10 C3: one shared reader)."""
    import db.money as money
    seen = []
    name = "parse_price_answer"
    # The spec names the function db.money.parse_price_answer(text).
    assert hasattr(money, name), "db/money.py has no parse_price_answer"
    real = getattr(money, name)

    def spy(text, *a, **k):
        seen.append(str(text))
        return real(text, *a, **k)
    monkeypatch.setattr(money, name, spy)
    _bot_edit_price(h, h.listing(), "14.5")
    _bot_intake_price(h, "14.5")
    _web_price(h, h.listing(), "14.5")
    assert len(seen) >= 3, seen
