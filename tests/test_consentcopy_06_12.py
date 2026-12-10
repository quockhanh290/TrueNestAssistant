"""CONSENTCOPY 06/12: consent screen wording approved verbatim by Khanh (vi); en is the proposed translation.

Pins the three new sentences in every place that holds them, checks the old wording is gone, and that raising
TOS_VERSION / PRIVACY_VERSION to 2026-12-06 makes a consent on the old 2026-12-04 version no longer count.
"""
from pathlib import Path

from db import consent, settings
from db.brokers import get_or_create_broker
from db.core import connect, init_db
from webapp import broker_text

ROOT = Path(__file__).resolve().parent.parent
V3 = ROOT / "webapp" / "static" / "v3"

CHK1_VI = ("Tôi đồng ý Điều khoản sử dụng, gồm phí giới thiệu khách {rate} hoa hồng, chỉ áp dụng cho khách giao dịch "
           "với tôi thông qua hệ thống TrueNest, không áp dụng cho khách của cá nhân tôi được quản lý thông qua hệ "
           "thống TrueNest.")
CHK1_EN = ("I accept the Terms of use, including the {rate} client introduction fee, which applies only to clients who "
           "deal with me through the TrueNest system, not to my own clients that I manage in the TrueNest system.")
CHK2_VI = "Tôi đồng ý TrueNest xử lý dữ liệu cá nhân của tôi theo Chính sách quyền riêng tư."
CHK2_EN = "I agree that TrueNest processes my personal data under the Privacy policy."
SUM_VI = ("Để giúp anh/chị đăng căn và tìm khách, em lưu tên, số điện thoại, tin và ảnh anh/chị gửi, và dùng AI Claude "
          "(Anthropic, Hoa Kỳ) để đọc tin. Số điện thoại và địa chỉ chi tiết không hiện trên danh mục cho thuê của hệ "
          "thống TrueNest. Anh/chị xem, sửa, xóa hoặc rút đồng ý được bất cứ lúc nào qua hotro@truenest.vn.")
SUM_EN = ("To post listings and find clients for you, I keep your name, phone, and the messages and photos you send, and I "
          "use the Claude AI (Anthropic, USA) to read them. Your phone and detailed address are not shown on the "
          "TrueNest public rental catalogue. You can see, correct, delete or withdraw consent any time via hotro@truenest.vn.")
PAIRS = [(CHK1_VI, CHK1_EN), (CHK2_VI, CHK2_EN), (SUM_VI, SUM_EN)]
OLD = ["gồm phí giới thiệu khách {rate} hoa hồng.", "gồm việc chuyển dữ liệu ra nước ngoài nêu trong đó",
       "không hiện trên trang công khai", "including the transfers abroad it describes",
       "never appear on public pages", "including the {rate} client introduction fee."]


def test_new_sentences_in_page_table_and_generated_js():
    page = (V3 / "pages-terms.js").read_text(encoding="utf-8")
    gen = (V3 / "i18n-en.js").read_text(encoding="utf-8")
    assert gen == broker_text.js_source(), "i18n-en.js not regenerated (python tools/gen_broker_i18n.py)"
    for vi, en in PAIRS:
        assert vi in page, vi
        assert broker_text.EN[vi] == en
        assert vi in gen and en in gen


def test_old_wording_is_gone():
    files = [V3 / "pages-terms.js", V3 / "i18n-en.js", ROOT / "webapp" / "broker_text.py"]
    for f in files:
        text = f.read_text(encoding="utf-8")
        for old in OLD:
            assert old not in text, (f.name, old)


def test_versions_raised_and_old_consent_no_longer_counts(tmp_path, monkeypatch):
    from core import config
    # RCONSENT 07/12 raised both again to 2026-12-07 (docs/legal/current/VERSIONS.json); the rule pinned here is
    # "raised past the 2026-12-04 consent, at least to the 06/12 wording", not the exact date.
    assert consent.TOS_VERSION >= "2026-12-06" and consent.PRIVACY_VERSION >= "2026-12-06"
    monkeypatch.setattr(config, "is_admin", lambda uid: uid == 1)
    db = str(tmp_path / "t.db")
    init_db(db)
    get_or_create_broker(4242, path=db)
    settings.set("CONSENT_GATE_ENABLED", True, actor=1, path=db)
    conn = connect(db)
    try:
        conn.executescript(consent._SCHEMA)
        for doc in ("tos", "privacy"):
            conn.execute("INSERT INTO broker_consent(broker_id,doc,version,accepted_at,channel) "
                         "VALUES (4242,?,'2026-12-04',1.0,'miniapp')", (doc,))
        conn.commit()
    finally:
        conn.close()
    assert consent.state(4242, path=db) != "ok"
    assert consent.accepted_at(4242, path=db) is None
    consent.accept(4242, consent.TOS_VERSION, consent.PRIVACY_VERSION, path=db)
    assert consent.state(4242, path=db) == "ok"
