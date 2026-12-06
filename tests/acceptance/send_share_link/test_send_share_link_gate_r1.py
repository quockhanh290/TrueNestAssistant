"""SENDLINK acceptance, added by the gate in round 1 (NEW, rule G1: each test
reproduces a product bug measured on the round 1 hand-in).

ACCEPTANCE FILE (rule R21): Codex must not edit, rename or skip anything here;
only the gate removes the xfail marks once the product is fixed.

Golden texts below were produced by feat_sendclient._build_client_message on
clean main f01dfb2 for the same two listings (spec B7: the template keeps
today's text exactly and only gains the link lines).
"""
import os

import pytest

from sl_harness import Harness

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.dirname(os.path.abspath(__file__)))))


def xfail(why):
    return pytest.mark.xfail(strict=True, raises=AssertionError,
                             reason="SENDLINK gate r1: " + why)


A = 81901

GOLDEN = {
    "vi": [
        "Chào Lan! Em có 2 căn phù hợp với nhu cầu của anh/chị đây ạ:",
        # B7AUD1 (owner 29/10): one price text, decimal comma.
        "1. 🏠 2PN GTOA0, Sơn Trà, 9,5tr/tháng",
        # FURN-SEND (owner 23/10, gate G2): the client message uses the post
        # words; this line said "full nội thất" before.
        "   📐 60m², nội thất đầy đủ",
        "   ✨ View biển, Hồ bơi",
        "2. 🏠 2PN Đường Hà Bổng, Sơn Trà, 6tr/tháng",
        "   📐 30m², nội thất cơ bản",
        # MULTI O6 (owner 23/10): the closing line uses the broker's pronoun
        # (here chị), capitalised at the sentence start; it was "Anh/chị ...".
        "Anh/chị ưng căn nào để em sắp xếp đi xem ạ? 😊",
    ],
    # SMALLFIX4 (owner 09/11): every non-Vietnamese client message folds place names and drops
    # "Đường" (post rule 30/10); English price "VND 12M/month" as in TPLEN.
    "en": [
        "Hi Lan! I found 2 properties matching your needs:",
        "1. 🏠 2BR apartment — GTOA0, Son Tra: VND 9.5M/month",
        "   📐 60m², Fully furnished",
        "   ✨ Sea view, Swimming pool",
        "2. 🏠 2BR apartment — Ha Bong, Son Tra: VND 6M/month",
        "   📐 30m², Basic furnishing",
        "Which one would you like to view? 😊",
    ],
    "ko": [
        "안녕하세요 Lan님! 요청하신 조건에 맞는 매물 2개를 찾았습니다:",
        "1. 🏠 2BR 아파트, GTOA0, Son Tra: 월 950만 VND",
        "   📐 60m², 풀옵션",
        "   ✨ 바다 전망, 수영장",
        "2. 🏠 2BR 아파트, Ha Bong, Son Tra: 월 600만 VND",
        "   📐 30m², 기본옵션",
        "어떤 매물을 보시겠어요? 😊",
    ],
    "zh": [
        "您好Lan！我找到了2套符合您需求的房源：",
        "1. 🏠 2房 公寓, GTOA0, Son Tra: 950万₫/月",
        "   📐 60m², 全配",
        "   ✨ 海景, 游泳池",
        "2. 🏠 2房 公寓, Ha Bong, Son Tra: 600万₫/月",
        "   📐 30m², 简配",
        "您想看哪一套呢？😊",
    ],
    "ru": [
        "Здравствуйте, Lan! Нашёл 2 варианта по вашему запросу:",
        "1. 🏠 2-комн. квартира — GTOA0, Son Tra: 9.5 млн ₫/мес",
        "   📐 60m², с мебелью",
        "   ✨ вид на море, бассейн",
        "2. 🏠 2-комн. квартира — Ha Bong, Son Tra: 6 млн ₫/мес",
        "   📐 30m², частично",
        "Какой вариант хотите посмотреть? 😊",
    ],
}


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


def _two_listings(uid):
    import db
    a = db.create_listing(
        uid, status="submitted", photo_file_ids=["ph-G-0"],
        raw_text="Cho thue can ho toa GTOA0",
        parsed={"district": "Sơn Trà", "bedrooms": 2.0, "price_vnd": 9_500_000.0,
                "building_name": "GTOA0", "area_m2": 60.0, "furnishing": "full",
                "highlights": ["View biển", "Hồ bơi"], "property_type": "apartment"},
        missing_fields=[])
    b = db.create_listing(
        uid, status="submitted", photo_file_ids=["ph-G-1"],
        raw_text="Cho thue can ho Ha Bong",
        parsed={"district": "Sơn Trà", "bedrooms": 2.0, "price_vnd": 6_000_000.0,
                "street": "Hà Bổng", "area_m2": 30.0, "furnishing": "basic",
                "property_type": "apartment"},
        missing_fields=[])
    return [a, b]


def _body_lines(h, text):
    """Non-empty lines without the share link lines (B1, B2)."""
    # 1f2bffd4 (LINKLINE, 21/11): a link is now a label line plus a URL-only line; both are link lines here.
    lines = [l for l in (text or "").splitlines() if l.strip()]
    drop = set()
    for i, line in enumerate(lines):
        if h.link_re().search(line):
            drop.add(i)
            if i > 0 and not h.link_re().search(lines[i - 1]) and line.strip() == h.link_re().search(line).group(0):
                drop.add(i - 1)
    return [l.rstrip() for i, l in enumerate(lines) if i not in drop]


# ------------------------------------------------- B7: template kept exactly
@pytest.mark.parametrize("lang", ["vi", "en", "ko", "zh", "ru"])
def test_bot_message_keeps_the_original_template(h, lang):
    h.broker(A, pronoun="chị")
    cid = h.client(A, name="Lan")
    lids = _two_listings(A)
    h.compose(A, cid, lids, lang)
    msg = h.copy(A) or ""
    assert h.tokens(msg), "no link in the composed message"
    assert _body_lines(h, msg) == GOLDEN[lang]


@pytest.mark.parametrize("lang", ["vi", "ru"])
def test_web_message_keeps_the_original_template(h, lang):
    h.broker(A, pronoun="chị")
    cid = h.client(A, name="Lan")
    lids = _two_listings(A)
    status, body = h.web_send(A, cid, lids, lang, name="Lan")
    assert status == 200, body
    assert _body_lines(h, body.get("message")) == GOLDEN[lang]


# ------------------------------- refusals that are not a deleted listing (kept)
def test_bot_sent_for_cancelled_client_shows_the_refusal_text(h):
    import db
    from db import client_rules
    h.broker(A)
    cid = h.client(A)
    lids = h.listings(A, 2, tag="GC")
    h.compose(A, cid, lids, "vi")
    db.update_client(cid, broker_id=A, status="cancelled")
    since = h.tap(A, "send2client:sent")
    assert h.sent_ids(cid) == []
    shown = "\n".join(h.texts(A, since))
    assert client_rules.CLIENT_CANCELLED_REFUSAL_TEXT in shown, shown


def test_bot_compose_for_cancelled_client_shows_the_refusal_text(h):
    import db
    from db import client_rules
    h.broker(A)
    cid = h.client(A)
    lids = h.listings(A, 2, tag="GD")
    h.tap(A, f"send2client:start:{cid}")
    for lid in lids:
        h.tap(A, f"send2client:toggle:{lid}")
    # S2CFAST 11/11: the compose (and its refusal) moved to the Done tap.
    db.update_client(cid, broker_id=A, status="cancelled")
    since = h.tap(A, "send2client:done")
    assert not h.pages(A), "a page was made for a refused send"
    shown = "\n".join(h.texts(A, since))
    assert client_rules.CLIENT_CANCELLED_REFUSAL_TEXT in shown, shown


# ------------------------------------------ B5 / N6: no page without address
def test_web_share_without_client_or_title_makes_no_page_without_address(h):
    h.broker(A)
    lids = h.listings(A, 1, tag="GN")
    h.set_base("")
    status, body = h.web("POST", "/api/share", {"listing_ids": lids}, A)
    assert status == 200, body
    assert not h.pages(A), "a page was created although there is no public address"
    assert "/s/" not in str(body)


# ---------------------------------------------- B8: mini app client send text
# Removed by the MULTI gate, round 8 (coordinator ruling 24/10, rule G2):
# test_mini_app_client_send_shares_the_composed_message searched the body of send()
# in pages-more.js for openTelegramShare(... r.message ...); that text lived only in the
# unreachable part removed by the owner ruling of 24/10. The composed message reaching the
# share box is pinned on the review page by tests/acceptance/multi (mt_harness share-box
# text) and by test_multi_gate_r7.py test_send_with_share_box_does_not_copy.


# ---------------------------------------------- B6: old single-listing message
def test_single_listing_old_message_is_removed():
    import inspect
    from broker_clients import feat_clients
    src = inspect.getsource(feat_clients.client_send_listing)
    assert "Liên hệ" not in src and "record_sent_to_client" not in src
