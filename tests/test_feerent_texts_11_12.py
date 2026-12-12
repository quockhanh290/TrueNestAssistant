"""FEERENT 5 (Khanh duyệt nguyên văn 11/12): the approved rent sentences, numbers read from the admin page.
FEEONLYRENT 12/12 (Khanh): the switch and the «% hoa hồng» versions are gone; only the switch parts of this file
changed, the approved wording is checked as before. Spec:
docs/design/feerent-spec-2026-12-11.md section 10. Acceptance tests (Opus)."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "acceptance" / "deal30"))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

import pytest  # noqa: E402

from db import broker_terms, gate, terms_sync  # noqa: E402
from deal30_harness import ADMIN, OWNER, fee_on, h, record, setting, truenest_renter  # noqa: E402,F401

A1 = ("phí bằng 25% một tháng tiền nhà niêm yết của căn trên TrueNest, tối thiểu 1.000.000 ₫ nhưng không quá 25% tiền "
      "nhà, tối đa 30.000.000 ₫. Hợp đồng dưới 6 tháng: nửa phí. Gia hạn không tính thêm.")


def _article_text():
    return "\n".join(c["text"] for a in broker_terms.articles(lang="vi") for c in a["clauses"])


@pytest.fixture
def charging(h):
    fee_on(rate=0.25)
    if gate.pilot_mode_status().get("enabled"):
        assert gate.set_pilot_mode(ADMIN, False)["kind"] == "ok"


def test_commission_sentences_are_gone(h, charging):
    text = _article_text()
    assert "phí bằng 25% hoa hồng" not in text and A1 in text
    assert "(25% hoa hồng)" not in broker_terms.plan_note_vi()
    assert terms_sync.change_text("TRUENEST_FEE_RATE", 0.25, 0.23) == "phí giới thiệu khách 25% → 23% một tháng tiền nhà"


def test_on_article_8_is_the_approved_sentence(h, charging):
    text = _article_text()
    assert A1 in text and "hoa hồng <<pn>> nhận được" not in text and "hoa hồng anh/chị nhận được" not in text


def test_on_article_reads_the_admin_numbers(h, charging):
    setting("TRUENEST_FEE_FLOOR_VND", 800_000)
    setting("TRUENEST_FEE_CAP_VND", 20_000_000)
    setting("TRUENEST_FEE_SHORT_LEASE_MONTHS", 4)
    setting("TRUENEST_FEE_MAX_SHARE", 0.2)
    text = _article_text()
    assert ("phí bằng 25% một tháng tiền nhà niêm yết của căn trên TrueNest, tối thiểu 800.000 ₫ nhưng không quá 20% "
            "tiền nhà, tối đa 20.000.000 ₫. Hợp đồng dưới 4 tháng: nửa phí. Gia hạn không tính thêm.") in text
    n = broker_terms.numbers()
    assert (n["floor_text"], n["cap_text"], n["max_share_text"], n["short_months"]) == \
        ("800.000 ₫", "20.000.000 ₫", "20%", 4)


def test_on_plan_note_notice_and_change_label(h, charging):
    assert "Phí khách TrueNest (25% một tháng tiền nhà) áp dụng cho mọi gói." in broker_terms.plan_note_vi()
    assert "thu phí giới thiệu khách: 25% một tháng tiền nhà cho giao dịch với khách" in \
        broker_terms.fee_on_text(OWNER, 1_765_000_000)
    assert terms_sync.change_text("TRUENEST_FEE_RATE", 0.25, 0.23) == "phí giới thiệu khách 25% → 23% một tháng tiền nhà"
    assert terms_sync.change_text("TRUENEST_FEE_RATE", 0.25, 0.23, "en") == \
        "client introduction fee 25% → 23% of one month's rent"


def test_pending_version_shows_its_own_numbers(h, charging):
    terms_sync.schedule({"TRUENEST_FEE_RATE": 0.23}, ADMIN)               # FEEONLYRENT: no switch to schedule
    pend = terms_sync.pending()
    nums = broker_terms.numbers_for_values(pend["values"])
    assert "on_rent" not in nums
    text = "\n".join(c["text"] for a in broker_terms.articles(lang="vi", nums=nums) for c in a["clauses"])
    assert A1.replace("phí bằng 25%", "phí bằng 23%") in text
    assert A1 in _article_text()                                           # what is in force today is unchanged


def test_payment_text_follows_the_deal_not_the_switch(h, charging):
    from account.feat_payment import payment_instructions_text
    lid = h.listing(building_name="Toà Trả Phí", price_vnd=10_000_000)
    tn = truenest_renter(h, [lid])
    _r, old = record(h, client_id=tn["client_id"], listing_id=lid)
    import sqlite3
    from contextlib import closing
    import db
    from core import config
    with closing(sqlite3.connect(config.DB_PATH)) as conn:     # FEEONLYRENT: a deal recorded before, on commission
        conn.execute("UPDATE deals SET fee_basis='commission' WHERE id=?", (old["id"],))
        conn.commit()
    old = db.get_deal(old["id"])
    lid2 = h.listing(building_name="Toà Trả Phí 2", price_vnd=10_000_000)
    tn2 = truenest_renter(h, [lid2], tg=88007003, name="Mai")
    _r, new = record(h, client_id=tn2["client_id"], listing_id=lid2)
    assert "(25% hoa hồng)" in payment_instructions_text(old)
    assert "chuyển phí giới thiệu (25% một tháng tiền nhà)" in payment_instructions_text(new)


def test_hint_says_rent(h):
    from core.hints import get_hint_text
    assert "có phí 25% một tháng tiền nhà" in get_hint_text("deals")      # FEEONLYRENT: the default rate is 25%
    assert "hoa hồng thực nhận" not in get_hint_text("deals")


def test_landing_numbers_carry_the_rent_terms(h):
    from db.landing_public import public_numbers
    n = public_numbers()
    assert (n["fee_floor_vnd"], n["fee_cap_vnd"], n["fee_max_share_pct"], n["fee_short_months"]) == \
        (1_000_000, 30_000_000, 25, 6) and "fee_on_rent" not in n


def test_landing_strings_have_the_approved_rent_sentence():
    root = pathlib.Path(__file__).resolve().parent.parent
    raw = (root / "landing" / "src" / "strings.json").read_text(encoding="utf-8")
    assert "một tháng tiền nhà của căn, tối thiểu" in raw and "hợp đồng dưới" in raw and "tháng chỉ một nửa" in raw


def test_deal_api_says_the_approved_rent_sentence(h, charging):
    from webapp import api_clients_deals
    assert "Nhập tiền nhà mỗi tháng để tính phí giới thiệu." in pathlib.Path(api_clients_deals.__file__).read_text(
        encoding="utf-8") or "Nhập tiền nhà mỗi tháng để tính phí giới thiệu." in pathlib.Path(
        api_clients_deals.__file__).parent.joinpath("broker_text.py").read_text(encoding="utf-8")
    js = (pathlib.Path(api_clients_deals.__file__).parent / "static" / "v3" / "pages-forms-more.js").read_text(
        encoding="utf-8")
    assert "Hợp đồng dưới " in js and "phí còn một nửa. Bỏ trống = tính đủ phí." in js


# ---- PILOTFREE (Khanh duyệt nguyên văn 11/12, phương án A, «chỉ khi đang thử», landing «nối thêm») ----
PILOT_VI = ("Trong giai đoạn thử nghiệm, TrueNest chưa thu phí giới thiệu khách. TrueNest sẽ báo trước cho anh qua bot "
            "trước khi bắt đầu thu; phí chỉ tính cho giao dịch ghi từ ngày bắt đầu thu.")
PILOT_EN = ("During the trial period, TrueNest does not charge the client introduction fee. TrueNest will tell you through "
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
