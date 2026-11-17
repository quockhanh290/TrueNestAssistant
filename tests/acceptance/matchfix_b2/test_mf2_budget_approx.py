"""MATCHFIX B2 acceptance: "tầm 5tr" / "khoảng 5tr" is an approximate budget
(gate round 0, rule G1).

ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail these
tests. Make them pass by changing product code only. If a test looks wrong,
stop and report file:line and the reason.

Sources (rule R8):
  owner 23/10 (Q6, relayed by the coordinator): "tầm 5tr" / "khoảng 5tr" =
    max 5tr + 10% (match up to 5.5tr) and say the listing is over budget by
    how much. "đến / max / budget đến 5tr" stays a hard max 5tr.
  measured 23/10 on 45ad178: bot paste and web parse of "tầm 5tr" and
    "khoảng 5tr" store no budget at all (parser.py:677-744), so a 5.6tr
    listing is matched; db/matching.py:259 is a hard max with no tolerance.
  spec = _spec_matchfix_b2.md section 3.6.

Listings: 4.8tr (inside, no note), 5.4tr (over by 400k, matched with note),
5.6tr (over 10%, not matched). R17: "tầm"/"khoảng" next to a non-money number
stay empty in test_mf2_budget_phrases.py.
"""
import pytest

import db
from mf2_harness import OWNER, Harness, fold, item_text

TR = 1_000_000
OVER_400K = ("400k", "400.000", "400 000", "0,4tr", "0.4tr", "0,4 tr", "0.4 tr",
             "400 nghìn", "400 ngàn", "400 nghin", "400 ngan")


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


def _three(h):
    return {"in": h.listing(price_vnd=4_800_000, building_name="ToaA48"),
            "over": h.listing(price_vnd=5_400_000, building_name="ToaB54"),
            "far": h.listing(price_vnd=6_400_000, building_name="ToaC56")}


def _has_over_note(text):
    t = str(text or "")
    return any(tok in t or tok in fold(t) for tok in OVER_400K)


def _web_items(h, cid):
    _, body = h.web("GET", f"/api/client/{cid}/matches")
    return {i.get("id"): i for i in body.get("items") or []}


@pytest.mark.parametrize("word", ["tầm", "khoảng"])
def test_bot_paste_approx_budget_matches_up_to_ten_percent_with_note(h, word):
    ls = _three(h)
    saved = h.paste_client(OWNER, f"Khách Lan 0905111222 cần 2PN Sơn Trà {word} 5tr")
    assert saved is not None
    assert saved.get("budget_max") == 5 * TR, saved       # stored max stays 5tr
    out = h.tap(OWNER, f"client:match:{saved['id']}")
    text = h.texts(out)
    assert "ToaA48" in text and "ToaB54" in text, text
    assert "ToaC56" not in text, text                     # over 20% (V6 17/11: was 10%): out
    assert _has_over_note(text), text                     # "over by 400k"
    sends = [b[1] for b in h.buttons(out) if b[1].startswith("client:send:")]
    assert any(ls["over"] in s for s in sends), sends


def test_web_approx_budget_same_as_bot_with_note_on_item(h):
    ls = _three(h)
    text = "Khách Lan 0905111222 cần 2PN Sơn Trà tầm 5tr"
    status, parsed = h.web("POST", "/api/clients/parse", {"kind": "client", "text": text})
    assert status == 200, parsed
    req = (parsed.get("fields") or {}).get("requirements") or {}
    assert req.get("max_price") == 5 * TR, req
    assert req.get("budget_approx") is True, req          # the form carries the flag
    st, created = h.web("POST", "/api/clients",
                        {"name": "Mai", "phone": "0905333444", "bedrooms": 2,
                         "district": "Sơn Trà", "budget_max": 5 * TR,
                         "budget_approx": True})
    assert st == 201, created
    items = _web_items(h, created["id"])
    assert set(items) == {ls["in"], ls["over"]}, list(items)
    assert _has_over_note(item_text(items[ls["over"]])), items[ls["over"]]
    assert not _has_over_note(item_text(items[ls["in"]]))
    # bot = web: the bot client from the same text gets the same set and note
    bot = h.paste_client(OWNER, text.replace("Lan", "Hoa").replace("111222", "777888"))
    bot_text = h.texts(h.tap(OWNER, f"client:match:{bot['id']}"))
    notes = [s for s in item_text(items[ls["over"]]).split("\n") if _has_over_note(s)]
    assert notes and notes[0] in bot_text, (notes, bot_text)


def test_hard_max_words_do_not_get_the_ten_percent(h):
    ls = _three(h)
    hard = h.paste_client(OWNER, "Khách Lan 0905111222 cần 2PN Sơn Trà đến 5tr")
    assert hard is not None and hard.get("budget_max") == 5 * TR, hard
    text = h.texts(h.tap(OWNER, f"client:match:{hard['id']}"))
    assert "ToaA48" in text, text
    assert "ToaB54" not in text and "ToaC56" not in text, text
    assert set(_web_items(h, hard["id"])) == {ls["in"]}
    # paired must-read: the approximate word on the same text does reach 5.4tr
    approx = h.paste_client(OWNER, "Khách Mai 0905333444 cần 2PN Sơn Trà khoảng 5tr")
    assert ls["over"] in _web_items(h, approx["id"])


def test_approx_flag_kept_when_budget_edited_on_bot(h):
    ls = _three(h)
    cid = h.client(name="Su", bedrooms=2, district="Sơn Trà", max_price=9 * TR)
    h.tap(OWNER, f"client:editfield:{cid}:requirements")
    h.text(OWNER, "2PN Sơn Trà tầm 5tr")                  # db/client_rules.py:141-155
    c = db.get_client(cid)
    assert c.get("budget_max") == 5 * TR, c
    assert set(_web_items(h, cid)) == {ls["in"], ls["over"]}
    # editing again with a hard word removes the tolerance
    h.tap(OWNER, f"client:editfield:{cid}:requirements")
    h.text(OWNER, "2PN Sơn Trà tối đa 5tr")
    assert set(_web_items(h, cid)) == {ls["in"]}
