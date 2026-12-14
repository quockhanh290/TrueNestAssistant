"""ENALL2 12/12 (Khanh duyệt trước câu en): mọi câu Việt trong mã bot môi giới có bản Anh, trừ danh sách miễn có lý do.

Phạm vi quét: mọi tệp .py trong listings/, broker_clients/, reminders/, account/, intake/ và bot.py (trừ ops/admin), các
tệp db/ ở DB_FILES (ENALL3), cộng
mã bot khách gửi cho môi giới (renter/feat_askq.py, feat_renter_dispatch.py, renter_post.py, renter_askq.py,
renter_schedule.py và các câu broker_* của renter_text.py). Cặp mới ở core/bot_text_en_intake.py; miễn theo câu ở
tests/enall2_exempt_12_12.py; miễn cả tệp ở FILE_EXEMPT dưới đây.
"""
import ast
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import test_enall_12_12 as E1  # noqa: E402
from enall2_exempt_12_12 import EXEMPT as EXEMPT2  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
VI = E1.VI
FILE_EXEMPT = {
    "intake/parser.py": "KEYWORD: bộ đọc tin (từ khoá, tên toà nhà, loại căn), không gửi ai",
    "intake/number_words.py": "KEYWORD: chữ số tiếng Việt để đọc giá",
    "intake/normalize.py": "KEYWORD: chuẩn hoá tin đọc vào + tin mẫu",
    "account/admin_billing.py": "ADMIN: chỉ admin", "account/feat_metrics.py": "ADMIN: lệnh /metrics của admin",
    "account/ops_log.py": "ADMIN: nhật ký ops",
    "listings/post_template.py": "CLIENT: khung bài đăng gửi khách/nhóm, phải giữ tiếng Việt",
    "listings/templates_core.py": "CLIENT: mẫu tin nhắn môi giới gửi khách",
    "account/legal_docs.py": "CLIENT: văn bản pháp lý có bản en riêng",
    "account/bill_vision.py": "PROMPT: đọc ảnh bill bằng AI",
    "intake/fb_link.py": "OWNEN: có sẵn TEXT_EN, chọn theo broker_lang (FBLINK 12/12)",
}
RENTER = ["renter/feat_askq.py", "renter/feat_renter_dispatch.py", "renter/renter_post.py", "renter/renter_askq.py",
          "renter/renter_schedule.py"]
EXEMPT = dict(E1.EXEMPT, **EXEMPT2)
# vùng agent khác đang sửa (để lượt sau): (tệp, hàm). ENALL3 12/12: hết, feat_clients + feat_notify đã vào phạm vi.
LATER_FUNCS = set()
# ENALL3 12/12: tệp db/ có chữ bot gửi môi giới (lịch xem, gói, Liên môi giới, hỗ trợ, báo lỗi, nhãn trường); câu
# không gửi môi giới thì miễn theo câu (mã lý do) trong tests/enall2_exempt_12_12.py.
DB_FILES = ["db/%s.py" % n for n in (
    "viewings", "viewing_bands", "core", "brokers", "gate", "paysafe_text", "client_match_notice",
    "listing_match_notice", "deal_outcome", "deals", "lead_decline", "lead_priority", "matching", "xbroker",
    "xbroker_confirm", "xbroker_rent", "support", "pilot_bugs", "client_rules", "listing_rules", "share",
    "send_rules", "referral", "broker_terms")]


def scope_files():
    out = []
    for d in ("listings", "broker_clients", "reminders", "account", "intake"):
        for p in sorted((ROOT / d).glob("*.py")):
            rel = "%s/%s" % (d, p.name)
            if rel in FILE_EXEMPT or p.name.startswith("ops_"):
                continue
            out.append(rel)
    return out + ["bot.py"] + RENTER + DB_FILES


def _broker_lines_of_renter_text():
    """Line ranges of renter_text.py functions / constants whose name says «broker» (texts sent to the broker)."""
    tree = ast.parse((ROOT / "renter/renter_text.py").read_text(encoding="utf-8"))
    spans = []
    for node in tree.body:
        name = getattr(node, "name", None)
        if isinstance(node, ast.Assign):
            name = " ".join(getattr(t, "id", "") for t in node.targets)
        if name and "broker" in name.lower():
            spans.append((node.lineno, node.end_lineno))
    return spans


def _later_spans(f):
    if not any(f == a for a, _ in LATER_FUNCS):
        return []
    tree = ast.parse((ROOT / f).read_text(encoding="utf-8"))
    return [(n.lineno, n.end_lineno) for n in tree.body
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and (f, n.name) in LATER_FUNCS]


def _left(files=None):
    from core import bot_text_en
    out, total = [], 0
    todo = [(f, None) for f in (files or scope_files())]
    if files is None:
        todo.append(("renter/renter_text.py", _broker_lines_of_renter_text()))
    for f, spans in todo:
        later = _later_spans(f)
        for ln, s in E1._literals(ROOT / f):
            if spans is not None and not any(a <= ln <= b for a, b in spans):
                continue
            if any(a <= ln <= b for a, b in later):
                continue
            total += 1
            if s.strip() and bot_text_en.to_en(s) == s and s not in EXEMPT and len(VI.sub("", s).strip()) > 0:
                out.append("%s:%d %s" % (f, ln, s[:90]))
    return out, total


@pytest.mark.timeout(300)
def test_every_broker_sentence_has_english_or_a_reason():
    left, total = _left()
    assert total > 2000, "quét hỏng: chỉ thấy %d câu" % total
    assert not left, "%d câu còn tiếng Việt:\n%s" % (len(left), "\n".join(left[:40]))


def test_every_exemption_has_a_reason_code():
    codes = ("KEYWORD", "PROMPT", "REGEX", "DATA", "LOG", "ADMIN", "CLIENT", "NAME", "FRAGMENT", "LATER", "OWNEN")
    bad = [k for k, why in EXEMPT2.items() if not why.split(":")[0].strip() in codes]
    assert not bad, bad[:10]


def test_new_pairs_are_clean():
    from core import bot_text_en, bot_text_en_intake
    tok = bot_text_en._TOKEN
    bad = [vi for vi, en in bot_text_en_intake.PAIRS
           if not en.strip() or "Dear" in en
           or VI.search(tok.sub("", en).replace("trần hưng đạo", "").replace("Mường Thanh", ""))]
    assert not bad, bad[:10]
    assert len({vi for vi, _ in bot_text_en_intake.PAIRS}) == len(bot_text_en_intake.PAIRS), "khoá trùng"


def test_no_template_short_enough_to_swallow_other_lines():
    """«Căn {x}» từng biến «Căn hộ» thành «Listing hộ»: mẫu có ô trống phải có đủ chữ cố định."""
    from core import bot_text_en, bot_text_en_intake
    short = [vi for vi, _ in bot_text_en_intake.PAIRS
             if bot_text_en._TOKEN.search(vi) and len(bot_text_en._TOKEN.sub("", vi).strip()) < 4
             and any(t not in bot_text_en._ONE_WORD for t in bot_text_en._TOKEN.findall(vi))]
    assert not short, short
    assert bot_text_en.to_en("Căn hộ") == "Apartment"


@pytest.mark.parametrize("vi, en", [
    ("Cần hỏi thêm: ngân sách, khu vực", "Still to ask: budget, area"),
    ("• Xem nhiều, chưa ai đặt lịch: Căn 12 (5 lượt mở / 7 ngày) — Mới có 2 ảnh",
     "• Viewed a lot, no bookings yet: Listing 12 (5 opens / 7 days) — Only 2 photos"),
])
def test_composite_lines(vi, en):
    from core import bot_text_en
    assert bot_text_en.to_en(vi) == en


def test_subject_question_line():
    from core import bot_text_en
    out = bot_text_en.to_en("Căn 2PN · Sơn Trà: Cọc bao nhiêu tháng ạ?")
    assert out.startswith("2-bed · Son Tra: ") and not VI.search(out), out


def test_older_approved_sentences_keep_their_english():
    """Cặp mới không được đè câu đã duyệt trước (09/12, ENALL)."""
    from core import bot_text_en, bot_text_en_data, bot_text_en_enall
    bad = [vi for vi, en in list(bot_text_en_data.PAIRS) + list(bot_text_en_enall.PAIRS)
           if not bot_text_en._TOKEN.search(vi) and bot_text_en.to_en(vi) != en]
    assert not bad, bad[:10]
    assert bot_text_en.to_en("Đã đặt lịch xem ✓\n\n👤 Mai\n🏠 Sunrise\n🕙 Thứ 7, 13/12 lúc 09:00").startswith("Viewing booked ✓")


def test_vietnamese_broker_unchanged():
    from core import broker_lang
    assert broker_lang.bt(None, "Căn hộ") == "Căn hộ"


def test_mutation_dropping_a_pair_turns_the_scan_red(monkeypatch):
    from core import bot_text_en, bot_text_en_intake, broker_lang
    victim = "Dạ, em không ghép câu đó vào tin nhé."   # ENALL3: not in the mini app table (that one is a fallback now)
    monkeypatch.setattr(bot_text_en_intake, "PAIRS", [p for p in bot_text_en_intake.PAIRS if p[0] != victim])
    monkeypatch.setattr(broker_lang, "BOT_EN", {})
    monkeypatch.setattr(broker_lang, "_loaded", [])
    monkeypatch.setattr(bot_text_en, "_state", {})
    assert bot_text_en.to_en(victim) == victim


def test_namebar_fallback_name_follows_the_owner_language():
    from webapp import photo_namebar as P
    assert P._fallback({"lang": "en"}) == "Agent"
    assert P._fallback({}) == "Môi giới"
    assert P._parts({"name": "", "lang": "en"})[0][0] == "Agent"
