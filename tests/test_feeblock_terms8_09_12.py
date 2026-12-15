"""TERMS8 (Khanh 09/12/2026): Điều 8 «Nguồn khách» of the broker terms, word for word as approved, in both copies of the
terms (db.broker_terms.articles and landing/src/strings.json), plus the sentences changed in older clauses.
The file name holds "feeblock" so tests/conftest.py does not stub broker_terms.has_accepted.
"""
import json
import pathlib

import pytest

from core import config
from db import broker_terms, landing_public, settings
from db.brokers import get_or_create_broker
from db.core import init_db


VI = [
    "Trang giới thiệu căn anh/chị gửi có thể kèm hàng «Xem danh mục cho thuê của môi giới này» và nút «Tạo yêu cầu thuê nhà». Nút này mở bot khách của TrueNest.",
    "Khi khách bấm tạo yêu cầu thuê nhà trong bot, kể cả khi vào bot từ trang giới thiệu căn của anh/chị, khách đó trở thành khách của TrueNest, không phải khách của cá nhân anh/chị.",
    "Nếu khách vào bot qua trang giới thiệu căn của anh/chị còn hạn, TrueNest ghi anh/chị là «môi giới nguồn» của yêu cầu ngay lúc khách tạo yêu cầu, và báo yêu cầu cho anh/chị đầu tiên trong hệ thống, trước cả môi giới Premium.",
    "Báo trước chỉ là thứ tự báo, không phải độc quyền và không làm khách thành khách của anh/chị. Các vòng sau TrueNest vẫn gửi yêu cầu cho môi giới khác có căn hợp, như với mọi khách.",
    "Mỗi môi giới được báo trước tối đa {{n:source_daily_cap}} yêu cầu mới mỗi ngày. Quá số này, khách vẫn tạo được yêu cầu nhưng anh/chị không được báo trước.",
    "Phí giới thiệu khách (điều 2) tính trên giao dịch của môi giới chốt giao dịch đó, kể cả khi người chốt là môi giới nguồn. Nếu môi giới khác chốt khách có nguồn là anh/chị, anh/chị không nhận khoản nào và không phải trả khoản nào cho giao dịch đó. Ngược lại, môi giới khác cũng không nhận gì từ giao dịch anh/chị chốt.",
    "Phí chỉ tính khi TrueNest đã chuyển liên hệ của khách cho anh/chị và anh/chị chốt giao dịch với chính khách đó trong {{n:fee_window_days}} ngày kể từ lần đầu TrueNest chuyển liên hệ của khách này cho anh/chị. Được báo trước là môi giới nguồn không phải là chuyển liên hệ và không làm phát sinh phí. TrueNest không xét khách đó đã quen với anh/chị từ trước hay chưa.",
    "TrueNest không chia, không chuyển và không giữ hộ hoa hồng giữa các môi giới. Nếu các môi giới tự thoả thuận chia hoa hồng, đó là việc riêng của họ và không liên quan TrueNest.",
    "Khách tự chọn môi giới để xin xem căn và để giao dịch. Khách xin xem căn của môi giới nào thì yêu cầu xem đó tới môi giới ấy, không phụ thuộc môi giới nguồn.",
    "Khách đặt lịch xem ngay trên trang giới thiệu căn của anh/chị thì chỉ anh/chị nhận lịch đó, theo quy tắc số điện thoại ở mục «Người thuê nhà» của điều khoản sử dụng.",
    "TrueNest không phân xử tranh chấp hoa hồng hay khách giữa các môi giới, ngoài các quy tắc trong điều này. Dữ liệu nguồn và lịch sử gửi khách TrueNest ghi lại là bản ghi của hệ thống, không phải bằng chứng về thoả thuận giữa các môi giới.",
    "Quyền được báo trước chỉ áp dụng khi anh/chị đang được nhận khách TrueNest theo điều 5 (không quá hạn phí) và đã đồng ý phiên bản điều khoản hiện hành."
]


EN = [
    "The listing page you send may include a row \"See this agent's rentals\" and a button \"Create a rental request\". The button opens the TrueNest client bot.",
    "When a client creates a rental request in the bot, including when they enter from your listing page, that client becomes a TrueNest client, not your own client.",
    "If the client enters the bot through your listing page while its link is valid, TrueNest records you as the \"source agent\" of the request at the moment the client creates it, and notifies you of the request first in the system, ahead of Premium agents.",
    "Being notified first is only an order of notice. It is not exclusive and does not make the client yours. In later rounds TrueNest still sends the request to other agents who have a matching listing, as with every client.",
    "Each agent is notified first for at most {{n:source_daily_cap}} new requests a day. Beyond that, the client can still create a request but you are not notified first.",
    "The referral fee (article 2) is charged on the transaction of the agent who closes it, including when that agent is the source agent. If another agent closes a transaction with a client whose source is you, you receive nothing and owe nothing for that transaction. Likewise, no other agent receives anything from a transaction you close.",
    "The fee applies only when TrueNest has passed the client's contact to you and you close a transaction with that same client within {{n:fee_window_days}} days of the first time TrueNest passed that client's contact to you. Being notified first as source agent is not a contact transfer and creates no fee. TrueNest does not check whether you already knew the client before.",
    "TrueNest does not split, pass on or hold commission between agents. If agents agree to share commission, that is their own arrangement and does not involve TrueNest.",
    "The client chooses which agent to ask for viewings and to deal with. A viewing request for an agent's listing goes to that agent, whatever the source agent is.",
    "A client who books a viewing directly on your listing page books only with you, under the phone number rules in section “Renters” of the Terms of Use.",
    "TrueNest does not arbitrate commission or client disputes between agents, beyond the rules in this article. The source and sending history TrueNest records are the system's record, not proof of any agreement between agents.",
    "The right to be notified first applies only while you can receive TrueNest clients under article 5 (no overdue fee) and have accepted the current terms version."
]


ADMIN = 1
A = 8201
ROOT = pathlib.Path(__file__).resolve().parent.parent
TITLE_VI = "Yêu cầu của khách tạo từ trang giới thiệu căn"
TITLE_EN = "Requests created from a listing page"


@pytest.fixture
def db(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "is_admin", lambda uid: uid == ADMIN)
    path = str(tmp_path / "t.db")
    init_db(path)
    get_or_create_broker(A, path=path)
    return path


def _filled(texts, days, cap):
    return [t.replace("{{n:fee_window_days}}", str(days)).replace("{{n:source_daily_cap}}", str(cap)) for t in texts]


def _article8(db, lang, pronoun=None):
    arts = broker_terms.articles(path=db, lang=lang, pronoun=pronoun)
    assert len(arts) == 8 and arts[7]["n"] == 8
    return arts[7]


def _strings():
    return json.loads((ROOT / "landing" / "src" / "strings.json").read_text(encoding="utf-8"))


# ---- the text, word for word ------------------------------------------------------------------------------------

def test_article_8_in_the_app_is_the_approved_text_clause_by_clause(db):
    for lang, approved, title in (("vi", VI, TITLE_VI), ("en", EN, TITLE_EN)):
        art = _article8(db, lang)
        assert art["title"] == title
        assert [c["n"] for c in art["clauses"]] == [f"8.{i}" for i in range(1, 13)]
        got = [c["text"] for c in art["clauses"]]
        want = _filled(approved, days=90, cap=20)
        for i, (g, w) in enumerate(zip(got, want), 1):
            assert g == w, f"8.{i} {lang}"
        assert got == want


def test_article_8_address_follows_the_brokers_pronoun(db):
    got = " ".join(c["text"] for c in _article8(db, "vi", "bạn")["clauses"])
    assert "anh/chị" not in got and "trang giới thiệu căn của bạn" in got and "môi giới nguồn" in got
    assert "anh/chị" in " ".join(c["text"] for c in _article8(db, "vi")["clauses"])


def test_article_8_in_the_landing_strings_is_the_approved_text_with_live_numbers():
    d = _strings()
    assert d["dk.130"] == {"vi": "<strong>8. " + TITLE_VI + "</strong>", "en": "<strong>8. " + TITLE_EN + "</strong>"}
    for i in range(12):
        key = "dk.%03d" % (131 + i)
        assert d[key]["vi"] == VI[i], key
        assert d[key]["en"] == EN[i], key
    # the two numbers are never typed in: they are the live placeholders
    assert "{{n:source_daily_cap}}" in d["dk.135"]["vi"] and "{{n:source_daily_cap}}" in d["dk.135"]["en"]
    assert "{{n:fee_window_days}}" in d["dk.137"]["vi"] and "{{n:fee_window_days}}" in d["dk.137"]["en"]


def test_the_terms_page_draws_article_8_after_article_7_and_the_cap_row_in_the_limits():
    html = (ROOT / "landing" / "src" / "pages" / "TrueNest-dieu-khoan.html").read_text(encoding="utf-8")
    keys = ["dk.%03d" % i for i in range(130, 143)]
    pos = [html.index("{{vi:%s}}" % k) for k in keys]
    assert pos == sorted(pos) and html.index("{{vi:dk.056}}") < pos[0] < html.index("{{vi:dk.057}}")
    assert html.index("{{vi:dk.070}}") < html.index("{{vi:dk.143}}") < html.index("{{vi:dk.071}}")
    assert "{{n:source_daily_cap}}" in _strings()["dk.143"]["vi"]


def test_older_sentences_were_changed_as_approved():
    d = _strings()
    assert d["dk.033"]["vi"].endswith("Khách tạo yêu cầu trong bot của TrueNest, kể cả qua trang giới thiệu căn của "
                                      "anh/chị, trở thành khách của TrueNest; phí chỉ phát sinh theo điều 8.7.")
    assert d["dk.033"]["en"].endswith('A client who creates a request in the TrueNest bot, including through your listing '
                                      'page, becomes a TrueNest client; the fee arises only under article 8.7.')
    assert d["dk.034"]["vi"].endswith(" Xem thêm điều 8.7.") and d["dk.034"]["en"].endswith(" See also article 8.7.")
    assert d["dk.085"]["vi"].endswith("Trang có thể kèm danh mục cho thuê của bạn và nút mở bot khách TrueNest; "
                                      "điều 8 của điều khoản phí (mục «Phí giới thiệu khách hàng») mô tả việc báo trước cho môi giới nguồn.")
    assert d["dk.085"]["en"].endswith("The page may include your rentals list and a button that opens the TrueNest "
                                      "client bot; article 8 of the fee terms (section “Referral fee”) describes how the source "
                                      "agent is notified first.")
    own_vi = "Khách anh/chị tự đưa vào hệ thống mà TrueNest chưa chuyển liên hệ cho anh/chị không bị tính phí."
    own_en = "Clients you add to the system yourself, whose contact TrueNest has not passed to you, carry no fee."
    assert d["dk.127"] == {"vi": own_vi, "en": own_en}
    assert d["dk.028"]["vi"].endswith("khách anh/chị tự đưa vào hệ thống mà TrueNest chưa chuyển liên hệ cho anh/chị "
                                      "không bị tính phí.")
    assert d["dk.028"]["en"].endswith("clients you add to the system yourself, whose contact TrueNest has not passed "
                                      "to you, carry no fee.")
    assert "khách của cá nhân" not in d["dk.028"]["vi"] and "Your own clients" not in d["dk.127"]["en"]
    assert d["dk.120"]["vi"] == ('Khi thay đổi điều khoản chung hoặc chấm dứt tài khoản, TrueNest thông báo qua Daisy và '
                                 'ghi ngày cập nhật trên trang này; thay đổi có hiệu lực từ ngày ghi, và môi giới cần '
                                 'đồng ý lại phiên bản mới để tiếp tục nhận khách TrueNest mới. Việc thay đổi số tiền '
                                 'hoặc cách tính trong điều khoản phí vẫn áp dụng sau <span class="num">7</span> ngày kể từ ngày '
                                 'TrueNest thông báo.')
    assert "trước <span" not in d["dk.120"]["vi"]


# ---- the numbers ------------------------------------------------------------------------------------------------

def test_the_numbers_in_article_8_follow_the_settings(db):
    settings.set("SHARE_START_DAILY_CAP", 7, actor=ADMIN, path=db)
    settings.set("TRUENEST_FEE_WINDOW_DAYS", 45, actor=ADMIN, path=db)
    vi = [c["text"] for c in _article8(db, "vi")["clauses"]]
    en = [c["text"] for c in _article8(db, "en")["clauses"]]
    assert "tối đa 7 yêu cầu mới mỗi ngày" in vi[4] and "trong 45 ngày kể từ lần đầu" in vi[6]
    assert "at most 7 new requests a day" in en[4] and "within 45 days of the first time" in en[6]
    assert not any("{{" in t for t in vi + en)
    assert broker_terms.numbers(db)["source_daily_cap"] == 7
    assert landing_public.public_numbers(db)["source_daily_cap"] == 7


def test_source_daily_cap_is_a_live_landing_number_with_the_setting_default():
    assert landing_public.TERMS_PRINTED["SHARE_START_DAILY_CAP"] == settings.REGISTRY["SHARE_START_DAILY_CAP"].default == 20
    assert json.loads((ROOT / "landing" / "src" / "numbers.json").read_text(encoding="utf-8"))["source_daily_cap"] == 20
    assert "source_daily_cap" in (ROOT / "landing" / "lib" / "logic.mjs").read_text(encoding="utf-8")
    assert '"source_daily_cap"' in (ROOT / "landing" / "build.py").read_text(encoding="utf-8")


# ---- the legal copy (docs/legal/current/tos.*.md) matches the landing, TOS_VERSION raised ------------------------

def test_the_legal_terms_copy_carries_the_cap_and_the_new_sentences(db):
    from account import legal_docs
    from db import consent
    assert consent.TOS_VERSION == "2026-12-15"     # TERMS1212 12/12
    settings.set("SHARE_START_DAILY_CAP", 7, actor=ADMIN, path=db)
    d = _strings()
    for lang, title in (("vi", TITLE_VI), ("en", TITLE_EN)):
        text = json.dumps(legal_docs.doc("tos", lang, path=db), ensure_ascii=False)
        assert title in text and "{{" not in text
        line = d["dk.143"][lang].replace('<span class="num">{{n:source_daily_cap}}</span>', "7")
        assert line in text, lang
        for key in ("dk.085", "dk.120"):
            want = d[key][lang].replace('<span class="num">7</span>', "7")
            if key == "dk.085":          # the md keeps its older first sentences; the added sentence is the approved one
                start = "Trang có thể kèm danh mục" if lang == "vi" else "The page may include your rentals list"
                want = want[want.index(start):]
            assert want in text, (key, lang)
    vi = json.dumps(legal_docs.doc("tos", "vi", path=db), ensure_ascii=False)
    assert "thông báo qua Daisy trước 7 ngày" not in vi

# ---- the version ------------------------------------------------------------------------------------------------

def test_raising_current_version_sends_every_old_broker_to_terms_missing(db):
    assert broker_terms.CURRENT_VERSION == "2026-12-10"
    broker_terms.accept(A, "2026-12-06", path=db)
    assert broker_terms.has_accepted(A, "2026-12-06", path=db) is True
    assert broker_terms.has_accepted(A, path=db) is False
    assert broker_terms.can_receive_truenest_clients(A, path=db) == (False, "terms_missing")
    broker_terms.accept(A, broker_terms.CURRENT_VERSION, path=db)
    assert broker_terms.can_receive_truenest_clients(A, path=db) == (True, None)


# ---- internal notes are never drawn (lượt 4) -------------------------------------------------------------------

def _all_text(doc):
    """Every string of the document joined (the JSON brackets of the structure are not text)."""
    out = []

    def walk(v):
        if isinstance(v, str):
            out.append(v)
        elif isinstance(v, dict):
            for x in v.values():
                walk(x)
        elif isinstance(v, list):
            for x in v:
                walk(x)
    walk(doc)
    return " ".join(out)


@pytest.mark.parametrize("kind", ["tos", "privacy"])
@pytest.mark.parametrize("lang", ["vi", "en"])
def test_no_internal_note_reaches_the_user(kind, lang):
    from account import legal_docs
    text = _all_text(legal_docs.doc(kind, lang))
    for word in ("LUẬT SƯ", "LAWYER", "Khanh", "Đo code", "WAITING", "CHỜ", "CẦN", "NEEDS", "Q1 ", "Q2 ", "Q4 ", "CODE CHƯA"):
        assert word not in text, (kind, lang, word)
    assert text.replace("[ngày đăng]", "").replace("[publish date]", "").count("[") == 0   # only the date placeholder stays


def test_the_three_shapes_leave_clean_text_and_the_table_and_list_stay_whole():
    from account import legal_docs
    strip = legal_docs.strip_internal_notes
    assert strip("A.\n[CẦN LUẬT SƯ: x\ny]\n\n## B") == "A.\n\n## B"                          # a note that fills its own lines
    assert strip("mô hình\n[CẦN LUẬT SƯ + kiểm]. TrueNest lập") == "mô hình. TrueNest lập"   # in front of a full stop
    assert strip("hết hạn 20 ngày\n  [CẦN LUẬT SƯ: số ngày], và bảo lưu") == "hết hạn 20 ngày, và bảo lưu"
    assert strip("| Bản ghi | 5 năm [LUẬT SƯ chốt số năm] |") == "| Bản ghi | 5 năm |"               # inside a table cell
    assert strip("- a\n    (Đo code 04/12: x.)\n  - b") == "- a\n  - b"                         # a bracketed side note
    privacy = legal_docs.doc("privacy", "vi")
    rows = [b["table"] for sec in privacy["sections"] for b in sec["blocks"] if "table" in b]
    assert any(row == ["Bản ghi giao dịch và phí", "5 năm kể từ ngày giao dịch"] for t in rows for row in t)


def test_the_source_files_and_their_hash_keep_the_notes():
    import hashlib
    from account import legal_docs
    root = legal_docs.ROOT
    assert "CẦN LUẬT SƯ" in (root / "tos.vi.md").read_text(encoding="utf-8")
    data = json.loads((root / "VERSIONS.json").read_text(encoding="utf-8"))
    for kind in ("tos", "privacy"):
        for lang in ("vi", "en"):
            src = (root / f"{kind}.{lang}.md").read_text(encoding="utf-8").replace("\r\n", "\n")
            assert data[kind]["sha256"][lang] == hashlib.sha256(src.encode("utf-8")).hexdigest()


def test_open_markers_lists_every_place_in_both_languages():
    from account import legal_docs
    by_file = {}
    for m in legal_docs.open_markers():
        by_file.setdefault(m["file"], []).append(m["text"])
    assert len(by_file["tos.vi.md"]) == 1 and len(by_file["privacy.vi.md"]) == 7      # was 9: LEGAL13 removed the bill-AI note; LANDVI3 removed the retention-years note (Khanh fixed 5 years, 09/12)
    assert len(by_file["tos.en.md"]) == 1 and len(by_file["privacy.en.md"]) == 5
    vi = " ".join(by_file["privacy.vi.md"])
    for part in ("CHỜ LUẬT SƯ", "Đo code", "Khanh quyết Q4", "72 giờ"):
        assert part in vi, part
