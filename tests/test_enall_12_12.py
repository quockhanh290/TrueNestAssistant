"""ENALL 12/12 (Khanh duyệt trước câu en cho mọi phần còn thiếu): môi giới chọn English không còn thấy chữ Việt.

1. Mini app v3: các màn môi giới chưa nằm trong test_broker_en_03_12 (chi tiết yêu cầu hỗ trợ, Điều khoản, cổng
   nhóm, khoá tài khoản, báo cáo căn, hiệu quả trang cá nhân, nhóm căn, sửa mẫu, cập nhật căn cũ), cả bốn trạng thái.
2. Bot môi giới: mọi câu Việt viết trong 8 tệp gửi môi giới (hoa hồng, phí và bill, gửi căn cho khách, thư ký,
   bản tin sáng, gợi ý menu) phải qua core.bot_text_en.to_en ra tiếng Anh, trừ danh sách MIỄN ghi rõ lý do.
   Chưa phủ (để lượt sau): intake/feat_intake.py và các tệp bot khác ngoài BOT_FILES.
Chỉ miễn: tên riêng/địa danh, tiếng Việt viết bằng chính nó, mảnh ghép không đứng một mình, tin chỉ gửi admin,
từ khoá đọc lệnh người gõ.
"""
import ast
import re
from pathlib import Path

import pytest

import test_broker_en_03_12 as E
import test_v3_n1 as n1

ROOT = Path(__file__).resolve().parents[1]
VI = E.VI

# ---------------------------------------------------------------- 1. mini app
EXTRA = ("pages-report.js", "pages-page-report.js", "pages-broker-page.js")
TERMS = {"consent_state": "ok", "tos_version": "2026-12-12", "privacy_version": "2026-12-12", "tos_accepted": True,
         "privacy_accepted": True, "consent_accepted_at": 1796000000, "effective_at": 1796000000,
         "fee_status": {"charging": True, "since": 1796000000}, "numbers": {"on_rent": True, "rate_text": "25%"}, "version": 3,
         "pending": {"version": 4, "effective_at": 1796600000, "changes_vi": "Phi 25%", "changes_en": "Fee 25%",
                     "numbers": {"on_rent": True, "rate_text": "25%"}}}
SUPPORT_ONE = {"id": 5, "category": "dang_can", "category_name": "Posting", "status_key": "answered", "status_name": "Replied",
               "text": "photo missing", "created_at": 1796000000, "updated_at": 1796000000, "source": "app",
               "thread": [{"kind": "msg", "text": "photo missing", "at": 1796000000}, {"kind": "reply", "text": "fixed", "at": 1796000500}]}
REPLIES = dict(E.L2_REPLIES, **{"/api/terms": TERMS, "/api/support/5": SUPPORT_ONE, "/api/broker-page": E._L2C_KHO})
SCREENS = ["/terms", "/terms/tos", "/support/5", "/settings/kho/report", "/settings/kho/groups/1", "/tools/templates/1/edit",
           "/listings/1/report", "/groupgate", "/accountblocked", "/report/new", "/dupupdate/tok1/2"]


def _run(tmp_path, path, mode, replies=REPLIES, lang="en"):
    sc = E.scripts(E.en_table_file(tmp_path) if lang == "en" else None)
    sc = sc + [str(n1.V3 / n) for n in E.L2_PAGES + EXTRA if (n1.V3 / n).is_file()]
    res = n1.run(tmp_path, sc, path=path, mode=mode, replies=replies, prefs={"tn3.lang": "en"} if lang == "en" else {},
                 name="enall_%s_%s" % (lang, mode))
    assert not res.get("error"), res.get("error", "")[:800]
    return res


@n1.needs_node
@pytest.mark.timeout(120)
@pytest.mark.parametrize("path", SCREENS)
@pytest.mark.parametrize("mode", ["data", "network", "401", "delay"])
def test_english_screen_has_no_vietnamese(tmp_path, path, mode):
    left = E.vietnamese_left(_run(tmp_path, path, mode)["html"])
    assert not left, "%s [%s] còn chữ Việt: %s" % (path, mode, left[:10])


@n1.needs_node
@pytest.mark.timeout(60)
def test_support_detail_english_wording_and_vietnamese_unchanged(tmp_path):
    en = " | ".join(E.visible(_run(tmp_path, "/support/5", "data")["html"]))
    for want in ("TrueNest replied", "from the app", "Ask more"):
        assert want in en, en
    vi = " | ".join(E.visible(_run(tmp_path, "/support/5", "data", lang="vi")["html"]))
    for want in ("TrueNest trả lời", "từ app", "Hỏi thêm", "Gửi lúc"):
        assert want in vi, vi


@n1.needs_node
@pytest.mark.timeout(60)
def test_mutation_missing_entry_turns_screen_red(tmp_path, monkeypatch):
    monkeypatch.delitem(E.broker_text.EN, "Hỏi thêm")
    left = E.vietnamese_left(_run(tmp_path, "/support/5", "data")["html"])
    assert "Hỏi thêm" in left


# ---------------------------------------------------------------- 2. bot môi giới
BOT_FILES = ["broker_clients/feat_deals.py", "account/feat_payment.py", "account/debt_text.py", "broker_clients/feat_sendclient.py",
             "broker_clients/feat_secretary.py", "db/secretary.py", "db/remind_digests.py", "core/hints.py"]
# Miễn (chữ Việt được phép còn trong mã): lý do theo từng câu.
_FRAGMENT = "mảnh ghép, câu đầy đủ có cặp riêng"
_ADMIN = "chỉ gửi admin (Khanh), không gửi môi giới"
_KEYWORD = "từ khoá đọc chữ người gõ, không hiện ra"
EXEMPT = {
    "🇻🇳 Tiếng Việt": "tên ngôn ngữ viết bằng chính nó",
    "Khách: ": _FRAGMENT, "Nhu cầu: ": _FRAGMENT, "Cần hỏi thêm: ": _FRAGMENT, " sao chép": _FRAGMENT,
    ": bấm gửi để em đưa nội dung cho ": _FRAGMENT, "dọn vào ": _FRAGMENT, "Khách": _FRAGMENT, "căn vừa cho thuê": _FRAGMENT,
    "{VN_WD_FULL[d.weekday()]}, {d.day}/{d.month} lúc {d.strftime('%H:%M')}": _FRAGMENT,
    "có phí 30% trên hoa hồng thực nhận": _FRAGMENT, " một tháng tiền nhà cho mỗi 12 tháng thuê": _FRAGMENT, "có phí ": _FRAGMENT,   # FEEMONTH 13/12: C7 tail
    "trạng thái: {st_label.get(c['status'], CLIENT_STATUS_LABEL.get(c['status'], c['status']))}": _FRAGMENT,
    "👤 {c.get('name') or '(chưa có tên)'}": "chỉ có tên khách; tên rỗng ra «(no name)» qua cặp «(chưa có tên)»",
    "Căn {id}": "mẫu quá chung (khớp mọi dòng «Căn ...»), để lượt sau",
    "Đã ghi nhận giao dịch. {NO_FEE_NOTE_VI[:-1]} ạ.": "đã có cặp ở bảng duyệt 12/12 theo câu sau khi ghép",
    "đã thuê": _FRAGMENT, "đã cọc": _FRAGMENT, "đàm phán": _FRAGMENT, "chốt giao dịch": _FRAGMENT, "kí HĐ": _FRAGMENT,
    "hoàn thành": _FRAGMENT,
    "bỏ qua": _KEYWORD, "hủy": _KEYWORD,
    "\n\n{get_pronoun(admin_id).capitalize()} check tài khoản giúp em nhé 👇": _ADMIN,
    "✅ <b>Đã xác nhận nhận tiền</b>": _ADMIN, "❌ <b>Chưa thấy tiền về</b>": _ADMIN, "Chỉ admin mới xác nhận được ạ.": _ADMIN,
    "✅ Đã nhận tiền": _ADMIN, "❌ Chưa thấy": _ADMIN,
}
_REGEXY = re.compile(r"\\[sdwb(]|\(\?|\[\^|\|")


def _literals(path):
    text = path.read_text(encoding="utf-8")
    tree = ast.parse(text)
    skip = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Dict):
            keys = [k.value for k in node.keys if isinstance(k, ast.Constant)]
            if "en" in keys:
                skip.update(id(v) for k, v in zip(node.keys, node.values) if isinstance(k, ast.Constant) and k.value == "vi")
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Module)) and node.body:
            b = node.body[0]
            if isinstance(b, ast.Expr) and isinstance(b.value, ast.Constant):
                skip.add(id(b.value))
        if isinstance(node, ast.JoinedStr):
            skip.update(id(v) for v in node.values)
        if isinstance(node, ast.Call) and getattr(node.func, "attr", "") in ("info", "warning", "error", "exception", "debug"):
            skip.update(id(a) for a in node.args)      # log, không gửi ai
    for node in ast.walk(tree):
        if id(node) in skip:
            continue
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            s = node.value
        elif isinstance(node, ast.JoinedStr):
            s = "".join(v.value if isinstance(v, ast.Constant) else "{" + ast.get_source_segment(text, v.value) + "}" for v in node.values)
        else:
            continue
        if VI.search(s) and not _REGEXY.search(s):
            yield node.lineno, s


def _left():
    from core import bot_text_en
    out, total = [], 0
    for f in BOT_FILES:
        for ln, s in _literals(ROOT / f):
            total += 1
            if s.strip() and bot_text_en.to_en(s) == s and s not in EXEMPT and len(VI.sub("", s).strip()) > 0:
                out.append("%s:%d %s" % (f, ln, s[:80]))
    return out, total


def test_every_broker_sentence_in_the_bot_files_has_english():
    left, total = _left()
    assert total > 300, "quét hỏng: chỉ thấy %d câu" % total
    assert not left, "%d câu còn tiếng Việt:\n%s" % (len(left), "\n".join(left[:30]))


def test_exempt_list_has_no_stale_entries():
    """Câu miễn mà không còn trong mã thì xoá khỏi danh sách (giữ danh sách đúng hiện trạng)."""
    seen = {s for f in BOT_FILES for _, s in _literals(ROOT / f)}
    assert sorted(k for k in EXEMPT if k not in seen) == []


def test_new_pairs_are_clean():
    from core import bot_text_en, bot_text_en_enall
    tok = bot_text_en._TOKEN
    bad = []
    for vi, en in bot_text_en_enall.PAIRS:
        if not en.strip() or VI.search(tok.sub("", en)) or "Dear" in en:
            bad.append(vi)
    assert not bad, bad
    assert len({vi for vi, _ in bot_text_en_enall.PAIRS}) == len(bot_text_en_enall.PAIRS), "khoá trùng"


@pytest.mark.parametrize("vi, en", [
    ("Hoa hồng chỉ trong khoảng 100 nghìn đến 5 tỷ, anh nhập lại giúp em nhé.",
     "Commission must be between 100,000 ₫ and 5 billion ₫. Please enter it again."),
    ("Đã lưu giao dịch Mai: hoa hồng 8.000.000đ 🎉", "Transaction saved for Mai: commission 8.000.000đ 🎉"),
    ("Em chưa đăng tin này được.\nChị còn 2 khoản phí quá 7 ngày, tổng 500.000đ (khoản cũ nhất quá hạn 9 ngày).\n"
     "Tin em đang giữ ở nháp. Thanh toán xong, em đăng tiếp tin này.",
     "I can't post this listing yet.\nYou have 2 fees more than 7 days overdue, 500.000đ in total (the oldest is 9 days "
     "overdue).\nI'm keeping the listing as a draft and will post it once you've paid."),
    ("☀️ Chào buổi sáng anh!", "☀️ Good morning!"),
    ("Đã đặt lịch xem ✓\n\n👤 Mai\n🏠 Sunrise\n🕙 Thứ 7, 13/12 lúc 09:00",
     "Viewing booked ✓\n\n👤 Mai\n🏠 Sunrise\n🕙 Saturday, 13/12 at 09:00"),
])
def test_rendered_messages_come_out_in_english(vi, en):
    from core import bot_text_en
    assert bot_text_en.to_en(vi) == en


def test_secretary_card_lines_are_english():
    from core import bot_text_en
    card = ("📨 Khách mới hỏi thuê (chế độ thư ký)\nKhách: Mai\nNhu cầu: 2PN Hai Chau\nCần hỏi thêm: ngân sách\n"
            "Căn phù hợp: 3 căn của anh\nCó thể gửi tin nhắn đến 21:30 (giờ VN)\n"
            "Em chưa gửi tin nhắn nào cho khách. Em chỉ gửi khi anh bấm nút gửi bên dưới.")
    out = bot_text_en.to_en(card)
    assert not VI.search(out.replace("Hai Chau", "")), out
    assert "Still to ask: budget" in out and "Matching listings: 3 of yours" in out


def test_vietnamese_broker_unchanged():
    """Bảng chỉ dùng khi môi giới chọn en: core.broker_lang.bt với lang vi trả nguyên câu Việt."""
    from core import broker_lang
    vi = "Đã hủy thay đổi."
    assert broker_lang.table()[vi] == "Change cancelled."
    assert broker_lang.bt(None, vi) == vi       # None = nhóm / không rõ môi giới: luôn tiếng Việt


@pytest.mark.parametrize("vi, en", [
    ("2PN · Sơn Trà", "2-bed · Son Tra"), ("Nhà 3PN · Hải Châu", "House 3-bed · Hai Chau"),
    ("Phòng · Lê Duẩn, Hải Châu", "Room · Lê Duẩn, Hai Chau"), ("Mặt bằng · Ngũ Hành Sơn", "Commercial space · Ngu Hanh Son"),
    ("Căn hộ · Sông Hàn Residence", "Apartment · Sông Hàn Residence"), ("Studio · Sơn Trà", "Studio · Son Tra"),
    ("Căn chưa đủ thông tin", "Listing with missing details"), ("Hải Châu", "Hai Chau"),
])
def test_market_card_listing_title_in_english(vi, en):
    from db.market import copy
    assert copy.listing_title(vi, "en") == en
    assert copy.listing_title(vi, "vi") == vi


def test_mutation_dropping_a_pair_turns_the_gate_red(monkeypatch):
    from core import bot_text_en, bot_text_en_enall, broker_lang
    pairs = [p for p in bot_text_en_enall.PAIRS if p[0] != "Đã hủy thay đổi."]
    monkeypatch.setattr(bot_text_en_enall, "PAIRS", pairs)
    monkeypatch.setattr(broker_lang, "BOT_EN", {})
    monkeypatch.setattr(broker_lang, "_loaded", [])
    monkeypatch.setattr(bot_text_en, "_state", {})
    left, _ = _left()
    assert any("Đã hủy thay đổi." in x for x in left)
