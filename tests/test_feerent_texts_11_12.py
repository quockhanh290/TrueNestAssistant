"""FEERENT 5 (Khanh duyệt nguyên văn 11/12): every «% hoa hồng» sentence follows the admin switch TRUENEST_FEE_ON_RENT.
Off: unchanged byte for byte. On: the approved rent sentences, numbers read from the admin page. Spec:
docs/design/feerent-spec-2026-12-11.md section 10. Acceptance tests (Opus)."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "acceptance" / "deal30"))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

import pytest  # noqa: E402

from db import broker_terms, gate, terms_sync  # noqa: E402
from deal30_harness import ADMIN, OWNER, fee_on, h, record, setting, truenest_renter  # noqa: E402,F401

# FEEMONTH 13/12 (Khanh duyệt nguyên văn, C1): fee by lease months, no floor, no cap, no half fee, renewal = new deal
A1 = ("phí bằng 25% một tháng tiền nhà niêm yết của căn trên TrueNest, nhân số tháng thuê chia 12. Hợp đồng không ghi "
      "số tháng tính 12 tháng; ví dụ hợp đồng 6 tháng trả nửa mức đó, hợp đồng 24 tháng trả gấp đôi. Gia hạn hợp đồng "
      "với khách đó tính phí như một giao dịch mới, theo số tháng gia hạn, kể cả khi gia hạn sau 90 ngày kể từ Ngày "
      "giới thiệu.")


def _article_text():
    return "\n".join(c["text"] for a in broker_terms.articles(lang="vi") for c in a["clauses"])


@pytest.fixture
def charging(h):
    fee_on(rate=0.25)
    if gate.pilot_mode_status().get("enabled"):
        assert gate.set_pilot_mode(ADMIN, False)["kind"] == "ok"


def test_off_keeps_the_commission_sentences(h, charging):
    text = _article_text()
    assert "phí bằng 25% hoa hồng" in text and "một tháng tiền nhà" not in text
    assert "(25% hoa hồng)" in broker_terms.plan_note_vi()
    assert terms_sync.change_text("TRUENEST_FEE_RATE", 0.25, 0.23) == "phí giới thiệu khách 25% → 23% hoa hồng"


def test_on_article_8_is_the_approved_sentence(h, charging):
    setting("TRUENEST_FEE_ON_RENT", True)
    text = _article_text()
    assert A1 in text and "hoa hồng <<pn>> nhận được" not in text and "hoa hồng anh/chị nhận được" not in text


def test_on_article_reads_the_admin_numbers(h, charging):
    setting("TRUENEST_FEE_ON_RENT", True)
    setting("TRUENEST_FEE_FLOOR_VND", 800_000)
    setting("TRUENEST_FEE_CAP_VND", 20_000_000)
    setting("TRUENEST_FEE_SHORT_LEASE_MONTHS", 4)
    setting("TRUENEST_FEE_MAX_SHARE", 0.2)
    setting("TRUENEST_FEE_RATE", 0.30)
    text = _article_text()
    # FEEMONTH 13/12: the clause reads the admin rate; floor, cap, half fee and max share no longer appear in it
    assert "phí bằng 30% một tháng tiền nhà niêm yết của căn trên TrueNest, nhân số tháng thuê chia 12." in text
    assert "tối thiểu" not in text and "nửa phí" not in text and "20.000.000 ₫" not in text
    n = broker_terms.numbers()
    assert (n["on_rent"], n["floor_text"], n["cap_text"], n["max_share_text"], n["short_months"]) == \
        (True, "800.000 ₫", "20.000.000 ₫", "20%", 4)


def test_on_plan_note_notice_and_change_label(h, charging):
    setting("TRUENEST_FEE_ON_RENT", True)
    # FEEMONTH 13/12 (C7, Khanh duyệt nguyên văn): every summary adds «cho mỗi 12 tháng thuê» / «per 12 months of lease»
    assert "Phí khách TrueNest (25% một tháng tiền nhà cho mỗi 12 tháng thuê) áp dụng cho mọi gói." in \
        broker_terms.plan_note_vi()
    assert "thu phí giới thiệu khách: 25% một tháng tiền nhà cho mỗi 12 tháng thuê cho giao dịch với khách" in \
        broker_terms.fee_on_text(OWNER, 1_765_000_000)
    assert terms_sync.change_text("TRUENEST_FEE_RATE", 0.25, 0.23) == \
        "phí giới thiệu khách 25% → 23% một tháng tiền nhà cho mỗi 12 tháng thuê"
    assert terms_sync.change_text("TRUENEST_FEE_RATE", 0.25, 0.23, "en") == \
        "referral fee 25% → 23% of one month's rent per 12 months of lease"
    assert terms_sync.change_text("TRUENEST_FEE_RATE", 0.25, 0.23, on_rent=False) == \
        "phí giới thiệu khách 25% → 23% hoa hồng"


def test_pending_version_shows_its_own_basis(h, charging):
    terms_sync.schedule({"TRUENEST_FEE_ON_RENT": True}, ADMIN)
    pend = terms_sync.pending()
    nums = broker_terms.numbers_for_values(pend["values"])
    assert nums["on_rent"] is True
    text = "\n".join(c["text"] for a in broker_terms.articles(lang="vi", nums=nums) for c in a["clauses"])
    assert A1 in text
    assert "phí bằng 25% hoa hồng" in _article_text()                     # what is in force today is unchanged


def test_payment_text_follows_the_deal_not_the_switch(h, charging):
    from account.feat_payment import payment_instructions_text
    lid = h.listing(building_name="Toà Trả Phí", price_vnd=10_000_000)
    tn = truenest_renter(h, [lid])
    _r, old = record(h, client_id=tn["client_id"], listing_id=lid)
    setting("TRUENEST_FEE_ON_RENT", True)
    lid2 = h.listing(building_name="Toà Trả Phí 2", price_vnd=10_000_000)
    tn2 = truenest_renter(h, [lid2], tg=88007003, name="Mai")
    _r, new = record(h, client_id=tn2["client_id"], listing_id=lid2)
    assert "(25% hoa hồng)" in payment_instructions_text(old)
    # FEEMONTH 13/12 (C8): a by-month deal names its lease months; no months recorded = 12
    assert "chuyển phí giới thiệu (25% một tháng tiền nhà, hợp đồng 12 tháng)" in payment_instructions_text(new)


def test_hint_follows_the_switch(h):
    from core.hints import get_hint_text
    off = get_hint_text("deals")
    setting("TRUENEST_FEE_ON_RENT", True)
    assert "có phí 25% một tháng tiền nhà" in get_hint_text("deals") or \
        "có phí 30% một tháng tiền nhà" in get_hint_text("deals")
    assert "hoa hồng thực nhận" in off


def test_landing_numbers_carry_the_rent_terms(h):
    from db.landing_public import public_numbers
    setting("TRUENEST_FEE_ON_RENT", True)
    n = public_numbers()
    assert (n["fee_on_rent"], n["fee_floor_vnd"], n["fee_cap_vnd"], n["fee_max_share_pct"], n["fee_short_months"]) == \
        (True, 1_000_000, 0, 25, 6)                                     # FEEMONTH 13/12: cap 0 = none


def test_landing_strings_have_the_approved_rent_sentence():
    root = pathlib.Path(__file__).resolve().parent.parent
    raw = (root / "landing" / "src" / "strings.json").read_text(encoding="utf-8")
    # FEEMONTH 13/12 (C3, Khanh duyệt nguyên văn): by the actual months, renewal charged like a new lease
    assert ("một tháng tiền nhà của căn cho mỗi 12 tháng thuê, tính theo số tháng thực tế (6 tháng là một nửa, "
            "24 tháng là gấp đôi); gia hạn tính phí như ký mới.") in raw
    assert "không tính phí{{when:fee_on_rent}}, trừ gia hạn{{/when}}." in raw
    assert "tối thiểu {{n:fee_floor_vnd}}" not in raw and "tháng chỉ một nửa" not in raw


def test_deal_api_says_the_approved_rent_sentence(h, charging):
    from webapp import api_clients_deals
    assert "Nhập tiền nhà mỗi tháng để tính phí giới thiệu." in pathlib.Path(api_clients_deals.__file__).read_text(
        encoding="utf-8") or "Nhập tiền nhà mỗi tháng để tính phí giới thiệu." in pathlib.Path(
        api_clients_deals.__file__).parent.joinpath("broker_text.py").read_text(encoding="utf-8")
    js = (pathlib.Path(api_clients_deals.__file__).parent / "static" / "v3" / "pages-forms-more.js").read_text(
        encoding="utf-8")
    # FEEMONTH 13/12 (C5): the hint under the lease-months box follows the by-month rule
    assert "Phí tính theo số tháng thuê: 6 tháng bằng nửa phí 12 tháng. Bỏ trống = tính 12 tháng." in js
    assert "phí còn một nửa" not in js


# ---- PILOTFREE (Khanh duyệt nguyên văn 11/12, phương án A, «chỉ khi đang thử», landing «nối thêm») ----
PILOT_VI = ("Trong giai đoạn thử nghiệm, TrueNest chưa thu phí giới thiệu khách. TrueNest sẽ báo trước cho anh qua bot "
            "trước khi bắt đầu thu; phí chỉ tính cho giao dịch ghi từ ngày bắt đầu thu.")
PILOT_EN = ("During the trial period, TrueNest does not charge the referral fee. TrueNest will tell you through "
            "the bot before it starts charging; the fee then applies only to deals recorded from the start date.")


def _pilot(on):
    if bool(gate.pilot_mode_status().get("enabled")) != on:
        assert gate.set_pilot_mode(ADMIN, on)["kind"] == "ok"


def _fee_clauses(lang):
    arts = broker_terms.articles(lang=lang, pronoun="anh")
    title = "Phí và cách tính" if lang == "vi" else "Fee and calculation"
    return [c["text"] for a in arts if a["title"] == title for c in a["clauses"]]


def test_pilot_sentence_is_last_fee_clause_only_while_pilot(h):
    _pilot(True)
    assert _fee_clauses("vi")[-1] == PILOT_VI and _fee_clauses("en")[-1] == PILOT_EN
    _pilot(False)
    assert not any("giai đoạn thử nghiệm" in t for t in _fee_clauses("vi"))
    assert not any("trial period" in t for t in _fee_clauses("en"))


def test_pilot_sentence_in_legal_doc_right_after_the_fee_sentence(h):
    from account import legal_docs

    def body(lang):
        d = legal_docs.doc("tos", lang)
        return d if isinstance(d, str) else repr(d)
    _pilot(True)
    assert ("kể cả Premium. " + PILOT_VI.replace(" anh ", " anh/chị ")) in body("vi")
    assert ("including Premium. " + PILOT_EN) in body("en")
    _pilot(False)
    assert "giai đoạn thử nghiệm, TrueNest chưa thu phí giới thiệu" not in body("vi")
    assert "trial period" not in body("en")


def test_pilot_sentence_needs_no_new_consent(h, monkeypatch):
    """Khanh: the sentence must not change the Terms hash or version, so no broker agrees again."""
    import hashlib
    import json
    from account import legal_docs
    from db import consent
    data = json.loads((legal_docs.ROOT / "VERSIONS.json").read_text(encoding="utf-8"))
    for lang in ("vi", "en"):
        src = (legal_docs.ROOT / f"tos.{lang}.md").read_text(encoding="utf-8").replace("\r\n", "\n")
        assert "trước khi bắt đầu thu" not in src and "before it starts charging" not in src
        assert data["tos"]["sha256"][lang] == hashlib.sha256(src.encode("utf-8")).hexdigest()
    assert consent.TOS_VERSION == data["tos"]["version"]
    alerts = []
    monkeypatch.setattr(consent, "_ops_alert", lambda key, text: alerts.append(key))
    _pilot(False)
    off = consent.store_texts("vi")
    _pilot(True)
    on = consent.store_texts("vi")
    assert off["tos"] and on["tos"] and off["tos"] != on["tos"] and alerts == []
    _pilot(False)
    assert consent.store_texts("vi")["tos"] == off["tos"] and alerts == []


def test_landing_appends_the_notice_clause():
    import json
    s = json.loads((pathlib.Path(__file__).resolve().parent.parent / "landing" / "src" / "strings.json")
                   .read_text(encoding="utf-8"))
    vals = json.dumps(s, ensure_ascii=False)
    assert vals.count("TrueNest chưa thu phí này và sẽ báo trước khi bắt đầu thu.") == 2
    assert vals.count("TrueNest does not charge this fee and will tell you before it starts charging.") == 2
    assert "TrueNest chưa thu phí này.{{" not in vals
