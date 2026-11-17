"""Gate PRONOUN-1b: for a broker who chose "anh", every client rule sentence is main's
sentence word for word (main c73ccc2 wrote "anh" / "Anh" in place of the word), and for
"chị" and an unchosen broker only the address word changes. The gate found
"Tên khách Bạn là bắt buộc" (a word added after the label) with the full suite green."""
import re

import pytest

import db.brokers
import db.match
from db import client_rules

LABELS = {
    "name": "Tên khách", "requirements_raw": "Phần nhu cầu", "notes": "Ghi chú",
    "budget_min": "Ngân sách", "budget_max": "Ngân sách", "bedrooms": "Số phòng ngủ",
    "district": "Khu vực", "ward": "Phường/xã", "phone": "SĐT", "move_in_date": "Ngày dọn vào",
    "pets": "Thông tin thú cưng", "lease_months": "Thời hạn thuê", "other": "Thông tin này",
}
REASONS = ["required", "out_of_range", "min_gt_max", "price_maybe_millions",
           "not_in_catalog", "bad_format"]


def _main_error_text(field, reason):
    """main c73ccc2 db.client_rules._client_error_text_base, copied as it was."""
    label = LABELS.get(field, "Thông tin này")
    if reason == "required":
        return f"{label} là bắt buộc, anh nhập lại giúp em nhé."
    if reason == "out_of_range":
        limits = {"name": "tối đa 100 ký tự", "requirements_raw": "tối đa 2.000 ký tự",
                  "notes": "tối đa 4.000 ký tự", "bedrooms": "từ 0 đến 10 phòng"}
        return f"{label} {limits.get(field, 'ngoài khoảng cho phép')}, anh nhập lại giúp em nhé."
    if reason == "min_gt_max":
        return "Ngân sách tối thiểu đang lớn hơn ngân sách tối đa. Anh nhập lại giúp em nhé."
    if reason == "price_maybe_millions":
        return "Ý anh là số tiền tính theo triệu phải không ạ?"
    if reason == "not_in_catalog" and field in ("district", "ward"):
        return f"{label} chưa có trong danh mục khu vực, anh nhập lại giúp em nhé."
    return f"{label} chưa đúng định dạng, anh nhập lại giúp em nhé."


def _swap(text, pn):
    text = re.sub(r"(?<!\w)Anh(?!\w)", pn.capitalize(), text)
    return re.sub(r"(?<!\w)anh(?!\w)", pn, text)


MAIN_FIXED = {
    "duplicate": "Em thấy có khách đang mở trùng thông tin. Anh muốn dùng khách cũ hay vẫn tạo mới?",
    "cancel": "Anh dùng nút Hủy khách để xác nhận nhé.",
    "debt": "Anh còn công nợ chưa thanh toán 💰\nAnh up bill chuyển khoản vào chat riêng với em để tiếp tục nhé!",
    "no_slot": "Anh chưa giữ slot cho yêu cầu này.",
    "no_inventory": "Anh chưa có tin nào phù hợp với yêu cầu này. Anh gửi tin vào bot trước đã nhé! 📝",
    "closed": "Yêu cầu này đã đóng rồi ạ.",
}


@pytest.mark.parametrize("word", ["anh", "chị", None])
@pytest.mark.parametrize("field", sorted(LABELS))
@pytest.mark.parametrize("reason", REASONS)
def test_client_error_text_is_main_sentence_with_the_word(field, reason, word):
    broker = {"pronoun": word}
    pn = db.brokers.broker_pronoun(broker=broker)
    got = client_rules.client_error_text(field, reason, broker=broker)
    assert got == _swap(_main_error_text(field, reason), pn), (field, reason, word)


@pytest.mark.parametrize("word", ["anh", "chị", None])
def test_fixed_client_and_refusal_sentences_keep_main_words(word, monkeypatch):
    broker = {"pronoun": word}
    pn = db.brokers.broker_pronoun(broker=broker)
    monkeypatch.setattr(db.brokers, "get_broker", lambda *a, **k: dict(broker))
    assert client_rules.duplicate_client_text(broker=broker) == _swap(MAIN_FIXED["duplicate"], pn)
    assert client_rules.cancel_via_cancel_text(broker=broker) == _swap(MAIN_FIXED["cancel"], pn)
    for kind in ("debt", "no_slot", "no_inventory", "closed"):
        got = db.match._refusal(kind, 1)["text_vi"]
        assert got == _swap(MAIN_FIXED[kind], pn), (kind, word, got)
