"""MATCHFIX B2 acceptance: "đến / tối đa / tầm / max 5tr" read as the most the
client pays, on the bot and the web alike (gate round 0, rule G1).

ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail these
tests. Make them pass by changing product code only. If a test looks wrong,
stop and report file:line and the reason.

Sources (rule R8):
  owner 21/10 = memory project-xbroker-v1-decisions-21-10: "Câu 'đến/tối
    đa/tầm 5tr' phải đọc ra mức tối đa"; "0-5tr" = no floor (done, 18d5e26).
  measured 23/10 on 45ad178: bot paste (feat_clients.parse_client_freetext)
    and web POST /api/clients/parse give the same answer for 9 phrases;
    7 of 9 lose the budget silently (parser.py:677-744 knows only "dưới X",
    "trên/từ X" and "X-Y").
  spec = _spec_matchfix_b2.md section 3.6.

Rule R17: every must-read phrase is paired in the same test with a
must-stay-empty phrase that uses the same word next to a number that is not
money. 9 must-read, 9 must-stay-empty.

Owner 23/10 (Q6): "đến / tối đa / max / budget đến 5tr" is a hard max of 5tr;
"tầm / khoảng 5tr" stores max 5tr and is approximate (match up to 5.5tr with
an over-budget note), see test_mf2_budget_approx.py.
"""
import pytest

from mf2_harness import OWNER, Harness

TR = 1_000_000
BASE = "Khách {name} {phone} cần 2PN Sơn Trà {tail}"

# (must-read tail, expected (min, max)), (must-stay-empty tail)
PAIRS = [
    (("đến 5tr", (None, 5 * TR)), "đến tầng 5 cũng được"),
    (("tối đa 5tr", (None, 5 * TR)), "tối đa 2 trẻ nhỏ"),
    (("đến 5 triệu", (None, 5 * TR)), "dọn đến 5/12"),
    (("max 5tr", (None, 5 * TR)), "max 3 xe máy"),
    (("budget đến 5tr/tháng", (None, 5 * TR)), "đi bộ đến biển 5 phút"),
    (("tối đa 5.5tr", (None, 5_500_000)), "tối đa 5 người ở"),
    (("từ 4 đến 5tr", (4 * TR, 5 * TR)), "từ tầng 4 đến tầng 5"),
    # owner 23/10 (Q6): "tầm"/"khoảng" store max 5tr too, and matching then
    # allows up to +10% (test_mf2_budget_approx.py); the stored max is 5tr.
    (("tầm 5tr", (None, 5 * TR)), "cách biển tầm 500m"),
    (("khoảng 5tr", (None, 5 * TR)), "cách biển khoảng 300m"),
]
IDS = [p[0][0] for p in PAIRS]


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


def _budget(c):
    return (c.get("budget_min") or None, c.get("budget_max") or None)


def _web_parse(h, text):
    status, body = h.web("POST", "/api/clients/parse",
                         {"kind": "client", "text": text})
    assert status == 200, body
    req = (body.get("fields") or {}).get("requirements") or {}
    return (req.get("min_price") or None, req.get("max_price") or None)


@pytest.mark.parametrize("pair", PAIRS, ids=IDS)
def test_bot_paste_reads_budget_word_and_ignores_non_money(h, pair):
    (tail, expected), empty_tail = pair
    saved = h.paste_client(OWNER, BASE.format(name="Lan", phone="0905111222",
                                              tail=tail))
    assert saved is not None, "paste flow saved nothing"
    # feat_clients.py:541-549 -> parse_client_freetext -> parser.parse_query
    assert _budget(saved) == expected, (tail, _budget(saved))
    other = h.paste_client(OWNER, BASE.format(name="Mai", phone="0905333444",
                                              tail=empty_tail))
    assert other is not None
    assert _budget(other) == (None, None), (empty_tail, _budget(other))
    assert other.get("bedrooms") == 2                     # rest still read


@pytest.mark.parametrize("pair", PAIRS, ids=IDS)
def test_web_parse_reads_budget_word_and_ignores_non_money(h, pair):
    (tail, expected), empty_tail = pair
    got = _web_parse(h, BASE.format(name="Lan", phone="0905111222", tail=tail))
    # webapp/api_clients_deals.py:23 parse_text_api -> parse_client_freetext
    assert got == expected, (tail, got)
    assert _web_parse(h, BASE.format(name="Mai", phone="0905333444",
                                     tail=empty_tail)) == (None, None), empty_tail


NAMES = ("Lan", "Mai", "Hoa", "Tuan", "Binh", "Cuong", "Dung", "Giang",
         "Hai", "Khoa", "Long", "Minh", "Nam", "Oanh", "Phuc", "Quang", "Son",
         "Tam", "Uyen", "Vinh", "Xuan")


def test_bot_and_web_read_every_phrase_the_same(h):
    phone = 905_500_000
    names = iter(NAMES)
    for (tail, expected), empty_tail in PAIRS:
        for t in (tail, empty_tail):
            phone += 1
            text = BASE.format(name=next(names), phone=f"0{phone}", tail=t)
            saved = h.paste_client(OWNER, text)
            assert saved is not None, t
            assert _budget(saved) == _web_parse(h, text), t
        assert _budget(saved) == (None, None)
    # paired must-read: the bot reads the first phrase at all
    first = h.paste_client(OWNER, BASE.format(name=next(names), phone="0905999000",
                                              tail=PAIRS[0][0][0]))
    assert _budget(first) == PAIRS[0][0][1]


def test_bot_budget_fix_and_requirement_edit_read_den_5tr(h):
    # Paste with no budget, then "Sửa" -> budget -> "đến 5tr" (feat_clients.py:517-529).
    h.tap(OWNER, "clients:addmode:paste")
    h.text(OWNER, "Khách Lan 0905111222 cần 2PN Sơn Trà")
    h.tap(OWNER, "clients:pastefix")
    h.tap(OWNER, "clients:fix:budget")                   # feat_clients.py:919-934
    h.tap(OWNER, "clients:fixval:budget:custom")         # "Tự gõ", feat_clients.py:2130
    reply = h.texts(h.text(OWNER, "đến 5tr"))
    assert "chưa hiểu ngân sách" not in reply, reply
    h.tap(OWNER, "clients:pasteok")
    import db
    rows = db.list_clients(OWNER, limit=50)
    assert rows and _budget(db.get_client(rows[0]["id"])) == (None, 5 * TR)
    # Edit requirements on an existing client (feat_clients.py:1392-1399,
    # db/client_rules.py:140-155 merge_requirements -> parse_query).
    cid = h.client(name="Mai", bedrooms=2, district="Sơn Trà", max_price=9 * TR)
    h.tap(OWNER, f"client:editfield:{cid}:requirements")
    h.text(OWNER, "2PN Sơn Trà tối đa 7tr")
    assert _budget(db.get_client(cid)) == (None, 7 * TR)
    # must-stay-empty partner: a non-money "đến" keeps the old budget
    h.tap(OWNER, f"client:editfield:{cid}:requirements")
    h.text(OWNER, "2PN Sơn Trà dọn đến 5/12")
    assert _budget(db.get_client(cid)) == (None, 7 * TR)
