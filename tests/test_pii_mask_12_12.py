"""PIIMASK 12/12 — test đỏ cho hàm che SĐT/link/email dùng chung (Opus viết; người sửa code không sửa tệp này).

Thiết kế đích:
- module mới `ai/pii_mask.py` với `mask(text) -> str`, nhãn `[SĐT]`, `[LINK]`, `[EMAIL]`;
- `db.market.ai_reader.mask` vẫn có và trả y hệt `ai.pii_mask.mask`;
- `ai/listing_ai.py` che ở ranh giới gửi mạng (chữ gửi lên API), còn grounding/đối chiếu vẫn chạy trên chữ gốc.

Luật «còn SĐT» (điều phối chốt 12/12): chỉ số ĐÚNG DẠNG điện thoại VN — bắt đầu bằng 0, 84 hoặc +84, rồi số quốc
gia: di động 9 chữ số đầu 3/5/7/8/9, hoặc cố định 10 chữ số đầu 2. Tổng 10–11 chữ số với đầu 0 (11–12 với đầu 84),
sau khi bỏ dấu phân cách (cách, chấm, phẩy, gạch, phẩy+cách). Dãy số dài không đúng dạng (giá, mã tin) phải đi qua
nguyên vẹn. Mọi SĐT, email, link dưới đây là GIẢ. Không gọi mạng: `urllib.request.urlopen` bị thay bằng hàm giả.
"""
import importlib
import json
import os
import re
import urllib.request
from collections import OrderedDict

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TIN = os.path.join(ROOT, ".coord", "market-ai-12-12", "data", "tin.jsonl")

# ------------------------------------------------------------------ công cụ nhận SĐT dạng VN

_SEP = r"(?:, |[ .,\-])"
_RUN = re.compile(r"(?<!\d)\d+(?:" + _SEP + r"\d+)*(?!\d)")
_VN_PHONE = re.compile(r"(?:0|84)(?:[35789]\d{8}|2\d{9})")


def vn_phones(text):
    """Các SĐT dạng VN trong text: một khúc liền các nhóm số (tách bởi dấu phân cách) ghép lại đúng dạng."""
    found = []
    for m in _RUN.finditer(str(text or "")):
        toks = re.split(_SEP, m.group(0))
        for i in range(len(toks)):
            for j in range(i + 1, len(toks) + 1):
                if _VN_PHONE.fullmatch("".join(toks[i:j])):
                    found.append(" ".join(toks[i:j]))
    return found


def _shared():
    try:
        return importlib.import_module("ai.pii_mask")
    except ImportError as exc:
        pytest.fail(f"chưa có module dùng chung ai/pii_mask.py ({exc})")


def test_cong_cu_nhan_sdt_khong_rong():
    """Kiểm chính công cụ test trước khi tin kết quả."""
    assert vn_phones("LH 0905,123,456") and vn_phones("+84 905 123 456") and vn_phones("0236 3 123 456")
    for s in ("120000000", "1.200.000.000", "1,200,000,000", "150000000đ", "2500000000", "123456789012",
              "8,500,000", "12,000,000, 15,000,000", "phòng 1, 2, 3"):
        assert not vn_phones(s), s


# ------------------------------------------------------------------ nhóm A: SĐT phải bị che

PHONE_CASES = [
    # lỗ lọt báo 12/12 (dấu phẩy)
    "0905,123,456",
    "0905, 123, 456",
    "0905,123456",
    "LH: 0905,123,456 (Zalo)",
    "+84,905,123,456",
    # chống lùi: các dạng đã che được
    "LH 0905 123 456 nhé",
    "Gọi 0905.123.456",
    "Số 090-512-3456",
    "LH0905123456",
    "Liên hệ +84 905 123 456",
    "WhatsApp 84905123456",
    "LH +84.905.123.456",
    "Giá 8,500,000/tháng, LH 0905,123,456",
]


@pytest.mark.parametrize("text", PHONE_CASES)
def test_a_che_sdt(text):
    m = _shared().mask(text)
    assert "[SĐT]" in m, m
    assert not vn_phones(m), (vn_phones(m), m)
    assert "905123456" not in re.sub(r"\D", "", m), m


@pytest.mark.parametrize("text", PHONE_CASES)
def test_a_che_sdt_qua_ai_reader(text):
    """Cùng ca, qua đường cũ db.market.ai_reader.mask — tách lỗ lọt thật khỏi việc thiếu module."""
    from db.market import ai_reader
    m = ai_reader.mask(text)
    assert "[SĐT]" in m and not vn_phones(m), (vn_phones(m), m)


def test_a_che_sdt_giu_gia_canh_ben():
    m = _shared().mask("Giá 8,500,000/tháng, LH 0905,123,456")
    assert "8,500,000" in m and "[SĐT]" in m and not vn_phones(m), m


# ------------------------------------------------------------------ nhóm B: không được đổi (mỗi ca một tham số)

KEEP_CASES = [
    "8,500,000",
    "12,000,000, 15,000,000",
    "12.000.000",
    "1,200,000,000",
    "1.200.000.000",
    "120000000",
    "150000000đ",
    "2500000000",
    "mã tin 123456789012",
    "giá 8tr5, 45m2, 6 tháng, 0905",
    "phòng 1, 2, 3",
    "tầng 2, 3, 4, 5",
    "2PN, 3WC",
]


@pytest.mark.parametrize("text", KEEP_CASES)
def test_b_khong_doi(text):
    assert _shared().mask(text) == text


@pytest.mark.parametrize("text", KEEP_CASES)
def test_b_khong_doi_qua_ai_reader(text):
    """Cùng ca, gọi qua đường cũ db.market.ai_reader.mask — cho thấy lỗi nào có sẵn trên code hiện tại."""
    from db.market import ai_reader
    assert ai_reader.mask(text) == text


# ------------------------------------------------------------------ nhóm C: ai_reader.mask == ai.pii_mask.mask

def test_c_ai_reader_dung_ham_chung():
    shared = _shared()
    from db.market import ai_reader
    if ai_reader.mask is shared.mask:
        return
    cases = PHONE_CASES + KEEP_CASES + ["Email: chunha.thu@gmail.com", "Xem https://zalo.me/g/abc123"]
    diff = [t for t in cases if ai_reader.mask(t) != shared.mask(t)]
    assert not diff, f"ai_reader.mask khác ai.pii_mask.mask ở {diff[:5]}"
    if not os.path.isfile(TIN):
        pytest.skip(f"thiếu {TIN} (dữ liệu đo không commit) — không so được trên 300 tin")
    with open(TIN, encoding="utf-8") as f:
        rows = [json.loads(line) for line in f if line.strip()]
    assert len(rows) >= 290
    diff = [o["id"] for o in rows if ai_reader.mask(o["text"]) != shared.mask(o["text"])]
    assert not diff, f"{len(diff)} tin cho kết quả khác, ví dụ {diff[:5]}"


# ------------------------------------------------------------------ nhóm D: listing_ai che ở ranh giới gửi mạng

POST = ("Cho thuê căn 2PN Sơn Trà, giá 8.500.000/tháng. LH 0905.123.456 hoặc 0935,678,901. "
        "Email chunha.gia@gmail.com, zalo.me/0905123456")
RAW_PHONES = ("905123456", "935678901")


class _Resp:
    def __init__(self, body):
        self._body = body

    def read(self):
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


@pytest.fixture
def net(monkeypatch):
    """Bật listing_ai với khoá giả, thay ngân sách/sức khoẻ AI bằng hàm rỗng, ghi lại payload gửi đi."""
    from ai import ai_budget, ai_health, listing_ai
    from db import settings

    orig_get = settings.get
    monkeypatch.setattr(settings, "get",
                        lambda key, path=None: True if key == "LISTING_AI" else orig_get(key, path))
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key-khong-that")
    monkeypatch.setattr(ai_budget, "reserve", lambda module, **k: object())
    monkeypatch.setattr(ai_budget, "settle", lambda *a, **k: None)
    monkeypatch.setattr(ai_health, "ok", lambda *a, **k: None)
    errors = []
    monkeypatch.setattr(ai_health, "failed", lambda module, exc=None, **k: errors.append(exc))
    monkeypatch.setattr(listing_ai, "_CACHE", OrderedDict())     # không dùng kết quả cũ của test khác
    monkeypatch.setattr(listing_ai, "_INFLIGHT", {})

    state = {"answer": {}, "sent": [], "errors": errors}

    def fake_urlopen(req, timeout=None):
        state["sent"].append(json.loads(req.data.decode("utf-8")))
        body = {"content": [{"type": "text", "text": json.dumps(state["answer"])}],
                "usage": {"input_tokens": 10, "output_tokens": 5}}
        return _Resp(json.dumps(body).encode("utf-8"))

    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)
    return state


def _user_turn(payload):
    return "".join(m["content"] for m in payload["messages"] if isinstance(m.get("content"), str))


def _assert_masked(state):
    assert state["sent"], f"không có lời gọi mạng nào (lỗi: {state['errors']})"
    for payload in state["sent"]:
        body = _user_turn(payload)
        assert "Sơn Trà" in body, "chữ tin không tới được API — test giả sai"
        whole = json.dumps(payload, ensure_ascii=False)
        assert not vn_phones(body), (vn_phones(body), body)
        digits = re.sub(r"\D", "", whole)
        for raw in RAW_PHONES:
            assert raw not in digits, (raw, body)
        assert "chunha.gia@gmail.com" not in whole and "@" not in body, body
        assert "zalo.me" not in whole.lower(), body
        assert "8.500.000" in body, f"giá bị che nhầm: {body}"


def test_d_read_listing_gui_chu_da_che(net):
    from ai import listing_ai
    listing_ai.read_listing(POST)
    _assert_masked(net)


def test_d_prefetch_gui_chu_da_che_va_read_listing_dung_lai(net):
    from ai import listing_ai
    listing_ai.prefetch(POST)
    _assert_masked(net)
    listing_ai.read_listing(POST)
    assert len(net["sent"]) == 1, "read_listing sau prefetch phải dùng lại câu trả lời, không gọi mạng lần hai"


def test_d_grounding_van_chay_tren_chu_goc(net, monkeypatch):
    """Giá AI trả đúng có trong tin gốc thì read_listing vẫn nhận (bộ luật bị tắt để giá chỉ đến từ AI)."""
    from ai import listing_ai
    monkeypatch.setattr(listing_ai.parser, "parse_listing", lambda text, photo_count=0: {
        "fields": {}, "missing": [], "confidence": {}})
    net["answer"] = {"price_vnd": 8500000}
    result = listing_ai.read_listing(POST)
    assert net["sent"], f"không có lời gọi mạng (lỗi: {net['errors']})"
    assert result["fields"].get("price_vnd") == 8500000, result
    net["answer"] = {"price_vnd": 9900000}           # giá không có trong tin: vẫn bị loại
    monkeypatch.setattr(listing_ai, "_CACHE", OrderedDict())
    result = listing_ai.read_listing(POST)
    assert result["fields"].get("price_vnd") != 9900000, result
