"""V3FIX vòng 2 (27/11/2026): F7 /deals/new theo QA3 Q15 (Khanh 23/11, "theo quyết định mới nhất" 27/11).

Q15a: nhóm "Điều khoản (chỉ để ghi)" = giá thuê (ô tiền), ngày dọn vào (ô ngày), thời hạn = chip 6/12/24 tháng + ô gõ
      input[name="lease_months"] type="text" inputmode="numeric"; chạm chip điền số vào ô. Không có "30%".
Q15b: ô tùy chọn trống -> thân POST không có khoá đó (thân cũ giữ đúng).
Q15c: thời hạn 1-60 -> gửi số nguyên; 0, 61, chữ, số thập phân -> chặn lưu (không POST), báo "Thời hạn thuê từ 1 đến 60 tháng".
Bộ chạy node + DOM giả của tests/test_v3_n4a.py (chỉ dùng, không sửa).
Chạy: python -m pytest tests/test_v3fix2_f7.py -q
"""
import _layout  # noqa: F401  reorg: topic dirs on sys.path

import pytest

import test_v3_n4a as n4a
from test_v3_n4a import F7_PATH, PRESS, R7, field, needs_node, text_of, v3, writes_to

LEASE_ERR = "Thời hạn thuê từ 1 đến 60 tháng"


def deal_posts(r):
    return [w[2] for w in writes_to(r, "POST", "/api/deals")]


@needs_node
def test_q15a_terms_group_fields(tmp_path):
    html = v3(tmp_path, F7_PATH, replies=R7)["html"]
    t = text_of(html)
    assert "Điều khoản (chỉ để ghi)" in t, t[:600]
    rp = field(html, "rent_price_vnd")
    assert rp is not None and "data-money" in rp.attrs, "giá thuê là ô tiền như hoa hồng"
    mi = field(html, "move_in_date")
    assert mi is not None and mi.attrs.get("type") == "date"
    lm = field(html, "lease_months")
    assert lm is not None and lm.attrs.get("type") == "text", lm and lm.attrs  # inputmode numeric + chip: kiểm ở trình duyệt thật (test_v3fix_deals)
    for n in ("6 tháng", "12 tháng", "24 tháng"):
        assert n in t, "thiếu chip %s" % n
    assert "30%" not in t and "Lưu giao dịch" in t


@needs_node
def test_q15b_empty_optional_terms_not_sent(tmp_path):
    r = v3(tmp_path, F7_PATH, replies=R7, steps=[{"type": ["commission_amount", "14tr"]}, PRESS])
    posts = deal_posts(r)
    assert len(posts) == 1, posts
    for k in ("rent_price_vnd", "move_in_date", "lease_months"):
        assert k not in posts[0], posts[0]


@needs_node
def test_q15a_terms_sent_with_types(tmp_path):
    r = v3(tmp_path, F7_PATH, replies=R7, steps=[
        {"type": ["commission_amount", "14tr"]}, {"type": ["rent_price_vnd", "17tr"]},
        {"type": ["move_in_date", "2026-12-01"]}, {"type": ["lease_months", " 18 "]}, PRESS])
    posts = deal_posts(r)
    assert len(posts) == 1, posts
    b = posts[0]
    assert b["rent_price_vnd"] == "17000000" and b["move_in_date"] == "2026-12-01", b
    assert b["lease_months"] == 18 and isinstance(b["lease_months"], int), b


@needs_node
@pytest.mark.parametrize("bad", ["0", "61", "abc", "1.5"])
def test_q15c_bad_lease_blocks_save(tmp_path, bad):
    r = v3(tmp_path, F7_PATH, replies=R7, steps=[{"type": ["commission_amount", "14tr"]}, {"type": ["lease_months", bad]}, PRESS])
    assert not deal_posts(r), "thời hạn %r phải chặn lưu ở app" % bad
    assert r["afters"][-1]["errs"].get("lease_months") == LEASE_ERR, r["afters"][-1]["errs"]


@needs_node
def test_closed_date_prefilled_today_on_screen(tmp_path):
    """Ngày chốt mặc định hôm nay phải HIỆN trên ô (trước đây load() trả values thiếu closed_date nên ô hiện "Chọn ngày")."""
    html = v3(tmp_path, F7_PATH, replies=R7)["html"]
    cd = field(html, "closed_date")
    assert cd is not None and cd.attrs.get("value"), cd and cd.attrs
