"""TERMS1212 12/12 (Khanh duyệt nguyên văn mục 1, 2, 4, 6, 7, 8, 11, 12; nguồn ra-dieu-khoan-12-12-cau-moi.md):
the Terms and the Privacy policy drawn by the real renderer (account.legal_docs.doc) on a temporary database, with the
fee-on-rent switch on and off, in Vietnamese and English, carry every approved sentence word for word."""
import hashlib
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "acceptance" / "deal30"))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

import pytest  # noqa: E402

from deal30_harness import fee_on, h, setting  # noqa: E402,F401

ROOT = pathlib.Path(__file__).resolve().parent.parent / "docs" / "legal" / "current"

# ---- the approved sentences, copied from the approval file ------------------------------------------------------
M1 = {"vi": "Nếu căn không có giá niêm yết trên TrueNest, tiền nhà tính phí là số tiền nhà anh/chị khai khi ghi giao dịch.",
      "en": "If a listing has no price listed on TrueNest, the rent used to calculate the fee is the rent you enter when "
            "you record the transaction."}
M2 = {"vi": "Phí được làm tròn tới 100.000 ₫ gần nhất và không vượt giới hạn nói trên.",
      "en": "The fee is rounded to the nearest 100,000 ₫ and never exceeds the limits above."}
M4_EN = "at least 1,000,000 ₫ but no more than 25% of the rent, and at most 30,000,000 ₫"
M6 = {"vi": "Việc thay đổi số tiền hoặc cách tính trong điều khoản phí vẫn áp dụng sau 7 ngày kể từ ngày TrueNest thông báo.",
      "en": "Changes to the money figures or the way the fee is calculated in the fee terms still apply 7 days after "
            "TrueNest gives notice."}
M7 = {"vi": "Anh/chị ghi giao dịch trong app ngay khi chốt, đúng khách, đúng căn, đúng các con số dùng tính phí.",
      "en": "Record a transaction in the app as soon as it closes, with the correct client, listing and figures used to "
            "calculate the fee."}
M11_H = {"vi": "Xác nhận căn còn trống", "en": "Availability confirmation"}
M11 = {"vi": "TrueNest có thể hỏi anh/chị căn còn trống không. Căn đã đăng nhưng lâu ngày không được xác nhận có thể bị "
             "gắn nhãn «chưa xác nhận», rồi tạm ẩn khỏi danh mục công khai và khỏi gợi ý cho khách. Khi anh/chị xác "
             "nhận lại, căn hiện lại. Nếu nhiều môi giới cùng đăng một căn, các môi giới dùng chung một thẻ căn: một "
             "người báo «đã thuê» thì thẻ chung đó cũng ẩn với mọi người.",
       "en": "TrueNest may ask you whether a listing is still available. A listing that stays live but has not been "
             "confirmed for a long time may be labelled \"not confirmed\" and then hidden from the public catalogue and "
             "from client suggestions. When you confirm again, it shows again. When several agents post the same "
             "listing, they share one listing card: if one agent reports it as rented, that shared card is hidden for "
             "everyone."}
M12 = {"vi": "Nhãn «Xác nhận N ngày trước» và «Xác nhận hôm nay» cho biết lần gần nhất có môi giới xác nhận căn còn "
             "trống. Nhãn không bảo đảm căn còn trống tại thời điểm khách xem; khách nên hỏi lại môi giới.",
       "en": "The labels \"Confirmed N days ago\" and \"Confirmed today\" show when an agent last confirmed that a "
             "listing was still available. A label does not guarantee that the listing is still available when a client "
             "views it; clients should check with the agent."}
M8 = {"vi": ["Tin đăng công khai của người khác: TrueNest đọc một số tin cho thuê và tin tìm nhà đăng công khai trên các "
             "nhóm mạng xã hội để tổng hợp số liệu thị trường. Tin có thể có họ tên, số điện thoại hoặc địa chỉ do người "
             "đăng tự công khai. TrueNest che đường dẫn, địa chỉ email và các dãy số dài trước khi đưa tin cho AI, nhưng "
             "tên người và tên toà nhà có thể còn.",
             "Tổng hợp số liệu thị trường từ tin đăng công khai (giá, khu vực, nguồn cung và cầu) để môi giới Premium "
             "xem bản tin thị trường. Số liệu hiển thị cho môi giới là tổng hợp, không nêu tên người đăng.",
             "đọc tin đăng, yêu cầu thuê, dịch bài đăng, và đọc tin đăng công khai của bên thứ ba để tổng hợp số liệu "
             "thị trường."],
      "en": ["Third parties' public posts: TrueNest reads some rental and rental-wanted posts that people publish openly "
             "in social-media groups, to compile market figures. Posts may include names, phone numbers or addresses "
             "that the poster made public. TrueNest masks links, email addresses and long digit strings before the AI "
             "reads a post, but personal names and building names may remain.",
             "Compiling market figures from public posts (price, area, supply and demand) for the market bulletin shown "
             "to Premium agents. Figures shown to agents are aggregated and do not name the poster.",
             "reads posts and rental requests, translates posts, and reads third parties' public posts to compile market "
             "figures."]}
OLD = {"vi": ["đúng căn, đúng hoa hồng.", "Việc thay đổi số tiền trong điều khoản phí"],
       "en": ["listing and commission.", "Changes to the money figures in the fee terms"]}


def _strings(node):
    """Every piece of text of a rendered document, one per entry (a clause, a paragraph, a list item, a heading)."""
    if isinstance(node, str):
        yield node
    elif isinstance(node, dict):
        if "clauses" in node:                     # a fee article: «n.m. text» is how the page draws it; text alone here
            yield node["title"]
        for key, value in node.items():
            if key not in ("n", "kind", "version"):
                yield from _strings(value)
    elif isinstance(node, list):
        for item in node:
            yield from _strings(item)


def _render(kind, lang):
    from account import legal_docs
    return list(_strings(legal_docs.doc(kind, lang)))


@pytest.mark.parametrize("lang", ["vi", "en"])
@pytest.mark.parametrize("on_rent", [False, True])
def test_terms_carry_every_approved_sentence(h, lang, on_rent):
    fee_on(rate=0.25)
    setting("TRUENEST_FEE_FLOOR_VND", 1_000_000)
    setting("TRUENEST_FEE_CAP_VND", 30_000_000)
    setting("TRUENEST_FEE_MAX_SHARE", 0.25)
    if on_rent:
        setting("TRUENEST_FEE_ON_RENT", True)
    parts = _render("tos", lang)
    text = "\n".join(parts)
    for sentence in (M6[lang], M7[lang], M11[lang], M12[lang]):          # both fee modes
        assert sentence in text, sentence
    assert M11_H[lang] in parts                                          # its own sub-heading
    for old in OLD[lang]:
        assert old not in text, old
    if on_rent:                                                          # mục 1, 2: only where the rent basis is written
        clause = next(p for p in parts if M1[lang] in p)
        assert clause.endswith((" Gia hạn không tính thêm. " if lang == "vi" else " Renewals are not charged again. ")
                               + M1[lang] + " " + M2[lang])
        if lang == "en":                                                 # mục 4
            assert M4_EN in clause and "1.000.000" not in text and "30.000.000" not in text
        else:
            assert "tối thiểu 1.000.000 ₫ nhưng không quá 25% tiền nhà, tối đa 30.000.000 ₫" in clause
        # mục 7 left §4 alone: its «{{fee_rate}} hoa hồng» swap must still turn the basis into rent
        assert ("Phí giới thiệu khách (25% một tháng tiền nhà)" if lang == "vi"
                else "The fee (25% of one month's rent)") in text
    else:
        assert M1[lang] not in text and M2[lang] not in text
        assert ("Phí giới thiệu khách (25% hoa hồng)" if lang == "vi" else "The fee (25% of commission)") in text


@pytest.mark.parametrize("lang", ["vi", "en"])
@pytest.mark.parametrize("on_rent", [False, True])
def test_privacy_carries_the_market_sentences(h, lang, on_rent):
    if on_rent:
        setting("TRUENEST_FEE_ON_RENT", True)
    text = "\n".join(_render("privacy", lang))
    for sentence in M8[lang]:
        assert sentence in text, sentence


def test_version_raised_and_hashes_stamped():
    from db import consent
    assert (consent.TOS_VERSION, consent.PRIVACY_VERSION) == ("2026-12-12", "2026-12-12")
    data = json.loads((ROOT / "VERSIONS.json").read_text(encoding="utf-8"))
    for kind in ("tos", "privacy"):
        assert data[kind]["version"] == "2026-12-12"
        for lang in ("vi", "en"):
            body = (ROOT / f"{kind}.{lang}.md").read_text(encoding="utf-8").replace("\r\n", "\n")
            assert data[kind]["sha256"][lang] == hashlib.sha256(body.encode("utf-8")).hexdigest()
