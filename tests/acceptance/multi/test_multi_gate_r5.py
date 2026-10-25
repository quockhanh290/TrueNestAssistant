"""MULTI gate round 5: NEW tests for product bugs the gate reproduced (G1).

ACCEPTANCE FILE (R21): Codex must not edit this file; the gate removes a
marker once the test passes. Each test was shown red by an AssertionError on
the merged tree (main dae7379 plus the round 5 hand-in).
R5N1  Blocker 17: a dead or foreign /s/ link inside an edited text is refused only
      when it is the very last thing in the text. Followed by a space, a line
      break, a full stop or ")" it is accepted (200) and recorded as sent.
R5N2  Blocker 1: without a client name, Mẫu ngắn and Mẫu nhắc xem nhà still break:
      "께 매물 1개를 보내요:" (ko), "我给发1套房源：" and a line "，看完请联系我！" (zh),
      "отправляю 1 вариант:" (ru, no greeting, lowercase), "Chào em gửi chị 1 căn nhé:" (vi),
      and the closing sentence glued to the link line ("…/s/<token>, message me…").
R5N3  Round 4 item 3: Russian Mẫu nhắc xem nhà with one listing reads "1 объекта".
R5N4  Round 4 item 5: the link line added to an edited Vietnamese text is in English
      ("🔗 Photos and details:"); it must be in the message language.
R5N5  Round 4 item 12: the client-first picker says "Khách này chưa có yêu cầu cụ thể"
      for a client who has requirements, and "căn khớp" counts listings that do not match.
R5N6  Round 4 item 15: POST /api/share returns client_name None for a named client,
      so the result line reads "Đã gửi 2 căn cho khách".
Round 6 gate (merged tree b420d41 plus round 6): R5N1 and R5N2 pass and lost their
marker. R5N3-R5N6 and R5N7-R5N12 below stay strict xfail for the lane MULTI-CLEAN.
R5N7  Mẫu ngắn and Mẫu nhắc xem nhà without a client name address the tenant as "bạn"
      ("Chào bạn! Em gửi bạn 2 căn nhé"), also when the broker chose chị or anh;
      REQSPECS-CLEAN / PRONOUN 23/10: the tenant is anh or chị when chosen, else anh/chị.
R5N8  A link of another site that has "/s/" in its path (a map link) is refused as a
      dead share link; only this app's /s/ links are share links.
R5N9  Round 4 item 10: the Gửi không chọn khách row gives no success haptic.
R5N10 Round 4 item 13: the review chips have no selected state (aria-pressed).
R5N11 Round 4 item 14: choose-client rows have no letter avatar and no chevron.
R5N12 Round 4 item 15: the bot sends the dead-page sentence as its own literal
      instead of send_rules.DEAD_PAGE_NOTICE.
"""
import re

import pytest

import db
from db import share as share_db
from mt_harness import Harness, Mini

VI_LINK_LABEL = "🔗 Xem ảnh và chi tiết:"   # db/send_message.py VI_MAIN_LABEL
NO_REQ_HINT = "chưa có yêu cầu cụ thể"       # webapp/static/v2/pages-more.js render() hint


def xf(reason, lane="MULTI-CLEAN"):
    return pytest.mark.xfail(strict=True, raises=AssertionError,
                             reason=f"{lane} (MULTI gate r5): " + reason)


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


@pytest.fixture
def mini(h):
    made = []

    def make(broker, **kw):
        m = Mini(h, broker, **kw)
        made.append(m)
        return m
    yield make
    for m in made:
        m.close()


def _setup(h, uid, n=3):
    me = h.broker(uid)
    ids = h.listings(me, n, "G5")
    cid = h.client(me)
    return me, ids, cid


# ---------------------------------------------------------------- R5N1
SHAPES = {"space": "{url} nhé chị", "newline": "{url}\nChị ưng căn nào ạ?",
          "period": "{url}.", "paren": "({url})"}


@pytest.mark.parametrize("kind", ["expired", "foreign"])
@pytest.mark.parametrize("shape", sorted(SHAPES))
def test_dead_or_foreign_link_inside_the_text_is_refused(h, kind, shape):
    me, ids, cid = _setup(h, 8501)
    other = h.broker(8502)
    s, first = h.web_send(me, cid, ids[:2], "vi")
    assert s == 200 and first.get("token"), first
    own = first["token"]
    if kind == "expired":
        bad = share_db.create_share_page(me, ids[:2], client_id=cid)
        assert share_db.cancel_share_page(bad, me)
    else:
        bad = share_db.create_share_page(other, h.listings(other, 1, "G5X"))
    pages_before, sent_before = len(h.pages(me)), list(h.sent_ids(cid))
    url = h.base.rstrip("/") + "/s/" + bad
    text = "Chị xem: " + SHAPES[shape].format(url=url)
    s, body = h.web_send(me, cid, ids[:2], "vi", session_token=own, text=text)
    # round 4 item 17 / coordinator 23/10: a dead link is refused, nothing is created or recorded
    assert s == 400, f"[{kind}/{shape}] dead link accepted: {s} {body}"
    assert len(h.pages(me)) == pages_before and h.sent_ids(cid) == sent_before


# ---------------------------------------------------------------- R5N2
LANGS = ("vi", "en", "ko", "zh", "ru")


def _nameless(h, uid, key, lang, n):
    me = h.broker(uid)
    ids = h.listings(me, n, "G5N")
    cid = db.create_client(me, name="", phone="0901111111", status="new",
                           requirements={"bedrooms": 2.0, "district": "Sơn Trà",
                                         "max_price": 15_000_000.0})
    s, body = h.web_send(me, cid, ids, lang, template=key)
    assert s == 200, body
    return body.get("message") or ""


def _sentence_problems(text, lang):
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    probs = []
    for ln in lines:
        if re.match(r"^[,，.。!！?？:：;；]", ln):
            probs.append(f"line starts with punctuation: {ln!r}")
        if re.match(r"^[a-zа-яё]", ln):
            probs.append(f"line starts lowercase: {ln!r}")
        if "/s/" in ln and re.search(r"/s/[A-Za-z0-9_-]+(#so-sanh)?[,，]\s*\S", ln):
            probs.append(f"sentence glued to the link: {ln!r}")
    first = lines[0] if lines else ""
    if lang == "ko" and re.match(r"^(께|님)", first):
        probs.append(f"empty slot before a particle: {first!r}")
    if lang == "zh" and "给发" in text:
        probs.append("empty object after 给")
    if lang == "vi" and re.match(r"^Chào em\b", first):
        probs.append(f"greeting addresses 'em': {first!r}")
    return probs


# round 6: every short and viewing variant without a name is checked
BROKEN = [(k, lang) for k in ("short", "viewing") for lang in LANGS]
assert len(BROKEN) == 10


@pytest.mark.parametrize("n", [1, 2])
@pytest.mark.parametrize("key,lang", BROKEN)
def test_nameless_templates_read_as_whole_sentences(h, key, lang, n):
    text = _nameless(h, 8600 + LANGS.index(lang) * 10 + n, key, lang, n)
    assert text.strip(), "empty message"
    probs = _sentence_problems(text, lang)
    assert not probs, f"[{key}/{lang}/{n}] {probs}"


# ---------------------------------------------------------------- R5N3
@xf("R5N3 Russian viewing template plural for one listing")
def test_russian_viewing_one_listing_uses_the_singular():
    from db import send_message
    listing = {"id": "1", "parsed": {"price_vnd": 9_000_000, "bedrooms": 2, "district": "Sơn Trà"}}
    text = send_message.fill_template("viewing", "ru", {"name": "Lan"}, [listing], "chị", {})
    assert text, "empty message"
    # round 4 item 3: the same _ru_variant rule main uses (1 вариант / 2 варианта / 5 вариантов)
    assert "1 объекта" not in text, text.splitlines()[0]


# ---------------------------------------------------------------- R5N4
@xf("R5N4 added link line in the message language")
def test_added_link_line_is_in_vietnamese_for_a_vietnamese_text(h):
    me, ids, cid = _setup(h, 8701)
    s, body = h.web_send(me, cid, ids[:2], "vi", text="Chào Lan, em gửi chị 2 căn nhé")
    assert s == 200, body
    msg = body.get("message") or ""
    assert h.tokens(msg), f"no link line: {msg!r}"
    assert VI_LINK_LABEL in msg and "Photos and details" not in msg, msg


# ---------------------------------------------------------------- R5N5
# G2 (CLIENTBR-WEB gate r1, 24/10): mark removed, the test passes on the lane because
# /api/send/listings now carries the client's accepted_bedrooms and bedroom_choice_labels;
# the district/budget-only case stays pinned in clientbr_web/test_cbw_gate_r1.py.
def test_client_first_picker_header_tells_the_truth(h, mini):
    me = h.broker(8801)
    near = h.listings(me, 2, "G5P")
    far = h.listing(me, "G5FAR", district="Hải Châu", price=7_000_000.0)
    cid = h.client(me)
    m = mini(me)
    m.open(f"/clients/{cid}/matches")
    m.wait("[data-pick]", "picker cards")
    m.settle(300)
    txt = m.page.inner_text(".view:not([hidden])")
    assert f'data-pick="{far}"' in m.page.content(), "fixture: the far listing is on the page"
    assert NO_REQ_HINT not in txt, "header says the client has no requirements"
    stat = m.page.inner_text(".view:not([hidden]) .tn-id__stats > div:first-child b")
    assert stat.strip() == str(len(near)), f"'căn khớp' shows {stat!r}, matched {len(near)}"


# ---------------------------------------------------------------- R5N6
@xf("R5N6 client name in the share reply")
def test_share_reply_carries_the_client_name(h):
    me, ids, cid = _setup(h, 8901)
    s, body = h.web_send(me, cid, ids[:2], "vi")
    assert s == 200, body
    assert body.get("client_name") == "Lan", f"client_name {body.get('client_name')!r}"


# ---------------------------------------------------------------- R5N7
@xf("R5N7 nameless short/viewing call the tenant 'bạn'")
@pytest.mark.parametrize("key", ["short", "viewing"])
@pytest.mark.parametrize("pn", ["chị", "anh"])
def test_nameless_vietnamese_templates_use_the_tenant_pronoun(h, key, pn):
    me = h.broker(8951, pronoun=pn)
    ids = h.listings(me, 2, "G5V")
    cid = db.create_client(me, name="", phone="0901111111", status="new",
                           requirements={"bedrooms": 2.0, "district": "Sơn Trà",
                                         "max_price": 15_000_000.0})
    s, body = h.web_send(me, cid, ids, "vi", template=key)
    assert s == 200, body
    text = body.get("message") or ""
    assert text.strip(), "empty message"
    # db/send_message.py client_pronoun (REQSPECS-CLEAN): chosen anh/chị, never "bạn" for a tenant
    assert not re.search(r"(?i)\bbạn\b", text), f"[{key}/{pn}] {text.splitlines()[0]!r}"


# ---------------------------------------------------------------- R5N8
@xf("R5N8 a map link with /s/ is refused as a share link")
def test_other_site_link_with_s_path_is_not_a_share_link(h):
    me, ids, cid = _setup(h, 8961)
    s, first = h.web_send(me, cid, ids[:2], "vi")
    assert s == 200 and first.get("token"), first
    text = "Chị xem: {link}\nBản đồ: https://maps.example.com/s/abc123"
    s, body = h.web_send(me, cid, ids[:2], "vi", session_token=first["token"], text=text)
    assert s == 200, f"a non-share link was refused: {s} {body}"


# ---------------------------------------------------------------- R5N9
@xf("R5N9 no success haptic on the no-client row")
def test_no_client_row_gives_a_success_haptic(h, mini):
    me, ids, _cid = _setup(h, 8971)
    m = mini(me)
    m.open("/listings")
    m.board_select([ids[0]])
    m.press_main("board: Tiếp", expect=r"^Tiếp")
    m.tap("[data-client-none]", "choose-client: no-client row")
    m.settle(800)
    assert len(h.pages(me)) == 1, "fixture: one page was made"
    # CLAUDE.md B10: notificationOccurred reports the result
    assert "notify:success" in (m.tg().get("haptics") or []), m.tg().get("haptics")


def _open_review(h, mini, uid):
    me, ids, cid = _setup(h, uid)
    m = mini(me)
    m.open("/listings")
    m.board_select(ids[:2])
    m.press_main("board: Tiếp", expect=r"^Tiếp")
    m.choose_client(cid)
    m.wait("[data-template]", "review: template choice")
    return m


# ---------------------------------------------------------------- R5N10
@xf("R5N10 review chips without a selected state")
def test_review_chips_show_the_selected_template_and_language(h, mini):
    m = _open_review(h, mini, 8981)
    assert m.count("[data-template]") == 3, "fixture: three templates"
    assert m.count('[data-template][aria-pressed="true"]') == 1, "no selected template chip"
    assert m.count('[data-lang][aria-pressed="true"]') == 1, "no selected language chip"


# ---------------------------------------------------------------- R5N11
@xf("R5N11 choose-client rows without avatar and chevron")
def test_choose_client_rows_use_the_shared_client_row(h, mini):
    me, ids, cid = _setup(h, 8991)
    m = mini(me)
    m.open("/listings")
    m.board_select([ids[0]])
    m.press_main("board: Tiếp", expect=r"^Tiếp")
    m.wait(f'[data-client="{cid}"]', "choose-client: client row")
    # webapp/static/v2/ui2.js avatar(): span.tn-avatar, the Quản lý khách row look
    assert m.count(f'[data-client="{cid}"] .tn-avatar') == 1, "client row has no letter avatar"
    assert "›" in m.page.inner_text(f'.view:not([hidden]) [data-client="{cid}"]') or \
        m.count(f'[data-client="{cid}"] svg') >= 1, "client row has no chevron"


# ---------------------------------------------------------------- R5N12
@xf("R5N12 bot dead-page sentence is a literal")
def test_bot_dead_page_sentence_comes_from_send_rules(h, monkeypatch):
    from db import send_rules
    me, ids, cid = _setup(h, 9001)
    h.compose(me, cid, ids[:2], "vi")
    monkeypatch.setattr(send_rules, "DEAD_PAGE_NOTICE", "CÂU-BÁO-CHUNG")
    h.move_clock(31 * 86400)          # db/share.py SHARE_TTL_DAYS 30
    msg, others = h.copy(me)
    assert msg, f"no client message after the copy tap: {others}"
    assert any("CÂU-BÁO-CHUNG" in t for t in others), f"bot notice: {others}"


# ---------------------------------------------------------------- round 6 guards (green)
# The gate's round 6 mutations A3 (drop the "this review's page is still live" check),
# C2 (drop over_budget_note) and C4 (drop reason) survived every test; these pin them.
def test_own_review_link_is_refused_after_its_page_died(h):
    me, ids, cid = _setup(h, 9101)
    s, first = h.web_send(me, cid, ids[:2], "vi")
    assert s == 200 and first.get("token"), first
    own = first["token"]
    assert share_db.cancel_share_page(own, me)
    pages_before, sent_before = len(h.pages(me)), list(h.sent_ids(cid))
    text = "Chị xem: " + h.base.rstrip("/") + "/s/" + own + " nhé"
    s, body = h.web_send(me, cid, ids[:2], "vi", session_token=own, text=text)
    # round 4 item 17 / coordinator 23/10: never hand out a dead link, even this review's own
    assert s == 400 and body.get("error") == "bad_share_link", f"{s} {body}"
    assert len(h.pages(me)) == pages_before and h.sent_ids(cid) == sent_before


def test_send_listings_carries_the_over_budget_note(h):
    me = h.broker(9111)
    over = h.listing(me, "G5OB", price=5_400_000.0)
    cid = db.create_client(me, name="Lan", phone="0901111111", status="new",
                           requirements_raw="2PN Sơn Trà tầm 5tr",
                           requirements={"bedrooms": 2.0, "district": "Sơn Trà",
                                         "max_price": 5_000_000.0})
    db.update_client(cid, broker_id=me, budget_approx=True)
    s, out = h.web("GET", f"/api/send/listings?client_id={cid}", None, me)
    assert s == 200, out
    items = {str(i["id"]): i for i in out.get("items") or []}
    assert str(over) in items, f"listing missing: {list(items)}"
    # db/matching.py over_budget_note (MATCHFIX B2: 5tr budget, 5.4tr listing)
    assert items[str(over)].get("over_budget_note") == "Vượt ngân sách khoảng 400k", items[str(over)]


def test_send_listings_carries_the_no_criteria_reason(h):
    from db import matching
    me = h.broker(9121)
    h.listing(me, "G5NC")
    cid = db.create_client(me, name="Lan", phone="0901111111", status="new", requirements={})
    want = matching.client_matchability_reason(db.get_client(cid))
    assert want, "fixture: a client without criteria has a reason"
    s, out = h.web("GET", f"/api/send/listings?client_id={cid}", None, me)
    assert s == 200, out
    assert out.get("reason") == want, out.get("reason")
