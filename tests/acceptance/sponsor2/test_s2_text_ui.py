"""SPONSOR2 — câu chữ nguyên văn (Khanh duyệt 07/12: research mục 11.2, 14, 15; memory dòng cuối «DUYỆT nguyên văn câu
nháp đợt 2») + cổng nguồn CLAUDE.md (không hex ngoài tokens.css, không fetch( ngoài api.js, bốn trạng thái màn chọn).
Hai câu «Căn tài trợ là gì?» và tin nhả chỗ cho MG: Khanh DUYỆT nguyên văn bản vi 07/12 (popup qua điều phối) →
ghim vi; bản en vẫn nháp (README).

ACCEPTANCE FILE: Opus viết trước code. Codex không sửa, đổi tên, skip hay xfail; chỉ sửa mã sản phẩm.
"""
import os
import re

import pytest

from sponsor2_harness import ROOT, need, prod, read

V3 = os.path.join(str(ROOT), "webapp", "static", "v3")
HEX = re.compile(r"#[0-9a-fA-F]{3,6}\b")

MG_TEXTS = {
    "SC1": ("Quảng cáo căn cho khách này ({gia} ₫)", {"gia": "5.000"},
            "Quảng cáo căn cho khách này (5.000 ₫)"),
    "SC2": ("Quảng cáo căn này cho khách? Em giữ 1 credit; chỉ trừ khi khách mở xem căn. Số dư khả dụng còn {n}.",
            {"n": 6}, "Quảng cáo căn này cho khách? Em giữ 1 credit; chỉ trừ khi khách mở xem căn. Số dư khả dụng còn 6."),
    "SC6": ("Khách đã mở xem căn quảng cáo {ten_can}, em đã trừ 1 credit. Số dư: {n}.", {"ten_can": "2PN · Mỹ An", "n": 6},
            "Khách đã mở xem căn quảng cáo 2PN · Mỹ An, em đã trừ 1 credit. Số dư: 6."),
    "SC7": ("{Pn} đã hết credit quảng cáo. Nạp thêm để quảng cáo căn này.", {"Pn": "Anh/chị"},
            "Anh/chị đã hết credit quảng cáo. Nạp thêm để quảng cáo căn này."),
    "SC12": ("Khách chưa mở căn quảng cáo {ten_can} sau 7 ngày nên em không trừ credit. Số dư: {n}.",
             {"ten_can": "2PN · Mỹ An", "n": 7},
             "Khách chưa mở căn quảng cáo 2PN · Mỹ An sau 7 ngày nên em không trừ credit. Số dư: 7."),
    "RELEASED": ("Căn quảng cáo {ten_can} không còn hiện cho khách ({ly_do}) nên em không trừ credit. "
                 "Số dư khả dụng: {n}.", {"ten_can": "2PN · Mỹ An", "ly_do": "căn đã gỡ", "n": 7},
                 "Căn quảng cáo 2PN · Mỹ An không còn hiện cho khách (căn đã gỡ) nên em không trừ credit. "
                 "Số dư khả dụng: 7."),
    "SENT": ("Em đã gửi căn quảng cáo cho khách. {ten_can}. Em đang giữ 1 credit, chỉ trừ khi khách mở xem căn. "
             "Số dư khả dụng còn {n}.", {"ten_can": "Căn 2PN · Mỹ An", "n": 6},
             "Em đã gửi căn quảng cáo cho khách. Căn 2PN · Mỹ An. Em đang giữ 1 credit, chỉ trừ khi khách mở xem căn. "
             "Số dư khả dụng còn 6."),
}
MG_PLAIN = {
    "SC5B": "Các căn còn thiếu thông tin. Bổ sung là quảng cáo được.",
    "SC13": "Hiện TrueNest chưa mở quảng cáo căn ạ.",
    "PICK_SCREEN_TITLE": "Quảng cáo căn cho khách",
    "PICK_SEND_BTN": "Quảng cáo căn này",
    "BALANCE_LABEL": "Số dư khả dụng",
    "TOPUP_BTN": "Nạp credit",
    "EDIT_BTN": "Sửa căn",
}
RENTER_VI = {
    "sponsored_label": "Tài trợ",                         # SR1
    "sponsored_title": "Căn tài trợ",                     # SR4
    "sponsored_optin": "Nhận thêm căn tài trợ",           # SR2 (thay, 11.2)
    "sponsored_note": ("Căn tài trợ do môi giới trả phí để giới thiệu, luôn có nhãn «Tài trợ», nằm ở mục riêng, "
                       "vẫn hợp nhu cầu của bạn. Bạn bỏ chọn được bất cứ lúc nào."),   # SR3 (thay, 11.2)
    "sponsored_privacy": "Nhận căn tài trợ",              # SR5
    "sponsored_what": ("Căn tài trợ là căn môi giới trả phí để giới thiệu tới bạn. Căn vẫn phải hợp nhu cầu bạn đã "
                       "gửi và đủ thông tin như các căn khác, luôn có nhãn «Tài trợ» và nằm ở mục riêng dưới các căn "
                       "đề xuất, tối đa 3 căn. Căn tài trợ không thay hay đẩy xuống các căn đề xuất thường. Bạn bỏ "
                       "chọn được bất cứ lúc nào ở Riêng tư & hồ sơ."),   # «Căn tài trợ là gì?» (duyệt 07/12)
}
RELEASED_REASONS = {"removed": "căn đã gỡ", "renter_off": "khách đã tắt nhận căn tài trợ",
                    "closed": "yêu cầu đã đóng"}


@pytest.mark.parametrize("name", sorted(MG_TEXTS))
def test_broker_template_is_verbatim(name):
    T = need("account.sponsor_text", name)
    template, slots, full = MG_TEXTS[name]
    assert T == template
    assert T.format(**slots) == full


@pytest.mark.parametrize("name", sorted(MG_PLAIN))
def test_broker_plain_text_is_verbatim(name):
    assert need("account.sponsor_text", name) == MG_PLAIN[name]


def test_release_reasons_are_verbatim():
    assert need("account.sponsor_text", "RELEASED_REASONS") == RELEASED_REASONS


def test_what_is_it_link_and_answer_are_in_the_renter_pages():
    src = read("webapp", "static", "v3", "pages-r3-request.js") + read("webapp", "static", "v3", "pages-r3-me.js")
    assert "sponsored_what" in src, "the «Căn tài trợ là gì?» link shows renter_text sponsored_what (from the API)"


def test_sc13_is_the_same_sentence_as_round_1_closed_body():
    T = prod("account.sponsor_text")
    assert need("account.sponsor_text", "SC13") == T.CLOSED_BODY


@pytest.mark.parametrize("kind", sorted(RENTER_VI))
def test_renter_text_is_verbatim_in_vietnamese_and_present_in_every_language(kind):
    texts = prod("renter.renter_text")
    try:
        vi = texts.get(kind, "vi")
    except KeyError:
        pytest.fail("renter_text kind %s missing" % kind)
    assert vi == RENTER_VI[kind]
    for lang in ("en", "ru", "zh", "ko"):
        assert texts.get(kind, lang).strip(), (kind, lang)


def test_broker_words_never_say_tai_tro_and_renter_words_never_say_quang_cao():
    """research 14: MG gọi «quảng cáo», khách gọi «Tài trợ»."""
    T = prod("account.sponsor_text")
    for name in list(MG_TEXTS) + ["SC5B", "PICK_SCREEN_TITLE", "PICK_SEND_BTN"]:
        assert "tài trợ" not in need("account.sponsor_text", name).lower(), name
    texts = prod("renter.renter_text")
    for kind in RENTER_VI:
        assert "quảng cáo" not in texts.get(kind, "vi").lower(), kind


# ---- màn chọn căn của MG (/v3/sponsor/:mr) -----------------------------------------------------------------------

def _pick_src():
    path = os.path.join(V3, "pages-sponsor.js")
    assert os.path.exists(path), "webapp/static/v3/pages-sponsor.js missing"
    return read("webapp", "static", "v3", "pages-sponsor.js")


def test_pick_screen_is_routed_loaded_and_uses_the_approved_words():
    src = _pick_src()
    assert re.search(r"App\.route\(\s*'/sponsor/:\w+'\s*,\s*(?:T\(\s*)?'Quảng cáo căn cho khách'", src), "route + title"
    assert "/static/v3/pages-sponsor.js" in read("webapp", "static", "v3", "index.html")
    T = prod("account.sponsor_text")
    for name in ("PICK_SEND_BTN", "BALANCE_LABEL", "TOPUP_BTN", "EDIT_BTN", "SC5B"):
        assert getattr(T, name, "\0") in src, name
    assert "Em giữ 1 credit; chỉ trừ khi khách mở xem căn. Số dư khả dụng còn " in src, "SC2 in showConfirm"
    assert "đã hết credit quảng cáo. Nạp thêm để quảng cáo căn này." in src, "SC7 on the zero-balance screen (10b)"
    assert "showConfirm" in src


def test_pick_screen_has_the_four_states():
    src = _pick_src()
    assert "skeleton" in src, "loading"
    assert "errorHtml" in src, "network error + 401 through the shared v3 error block"
    assert "401" in src or "expired" in src or "sessionExpired" in src, "401 state"
    assert prod("account.sponsor_text").SC5B in src, "empty state SC5b"


def test_pick_screen_obeys_the_layer_rules():
    src = _pick_src()
    assert not HEX.search(src), "no hex outside tokens.css"
    for banned in ("fetch(", "window.Telegram", "location.search", "location.href", "XMLHttpRequest"):
        assert banned not in src, banned
    assert "API.sponsorPick(" in src and "API.sponsorSend(" in src
    api = read("webapp", "static", "v2", "api2.js")
    assert re.search(r"sponsorPick:\s*function", api) and "/api/sponsor/pick/" in api
    assert re.search(r"sponsorSend:\s*function", api) and "/api/sponsor/send/" in api


def test_no_hex_in_any_v3_file_touching_sponsor():
    for name in os.listdir(V3):
        if name == "tokens.css" or not name.endswith((".js", ".css")):
            continue
        src = read("webapp", "static", "v3", name)
        if "sponsor" in src.lower():
            assert not HEX.search(src), name


# ---- phía khách ---------------------------------------------------------------------------------------------------

def test_renter_offers_page_renders_the_section_and_the_orange_label():
    src = read("webapp", "static", "v3", "pages-r3-offers.js")
    assert "sponsored" in src, "offers page reads page.sponsored"
    for banned in ("fetch(", "window.Telegram", "location.search"):
        assert banned not in src, banned
    css_rules = []
    for name in os.listdir(V3):
        if name.endswith(".css") and name != "tokens.css":
            css_rules += re.findall(r"([^{}]*sponsor[^{}]*)\{([^}]*)\}", read("webapp", "static", "v3", name))
    assert any("var(--b-primary)" in body and "var(--b-on-primary)" in body for _sel, body in css_rules), \
        "label «Tài trợ» = solid orange: background var(--b-primary), text var(--b-on-primary)"


def test_request_form_has_a_real_checkbox_and_privacy_has_a_switch():
    form = read("webapp", "static", "v3", "pages-r3-request.js")
    assert 'type="checkbox"' in form and "sponsored" in form
    me = read("webapp", "static", "v3", "pages-r3-me.js")
    assert "sponsored" in me
    api = read("webapp", "static", "v2", "api2.js")
    assert "/api/renter/sponsored" in api


def test_bot_and_web_share_one_decision_module():
    """Bot = mini app: bot draft button, «đã đủ» button and HTTP routes all go through db.sponsor_offers."""
    assert "sponsor_offers" in read("renter", "renter_rules.py")
    assert "sponsor_offers" in read("db", "renter_scan.py") or "sponsor_offers" in read("renter", "feat_renter_outbox.py")
    assert "sponsor_offers" in read("webapp", "server.py") or "sponsor_offers" in read("webapp", "api.py")
    assert "sponsor_offers" in read("renter", "renter_offers.py") or "sponsor_offers" in read("webapp", "api_renter.py")


def test_page_map_lists_the_pick_screen():
    doc = read("docs", "design", "v3-page-map-2026-11-23.md")
    assert "/sponsor/" in doc and "Quảng cáo căn cho khách" in doc
