"""V6 muc 2 (Khanh 17/11): mot con so ngan sach tron ("ngan sach 15 trieu") = khoang 15tr (+-20%),
khong phai "duoi 15tr". Tu khoa tran (duoi/den/toi da/max) van la tran cung. Bot = web."""
import pytest

from mf2_harness import OWNER, Harness

TR = 1_000_000


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


def _listings(h):
    return {p: h.listing(price_vnd=p * TR, building_name=f"V6B{p}") for p in (10, 12, 15, 18, 19)}


@pytest.mark.parametrize("tail,approx", [("ngân sách 15 triệu", True), ("15tr", True),
                                         ("dưới 15tr", False), ("tối đa 15tr", False),
                                         ("đến 15tr", False), ("max 15tr", False)])
def test_single_number_is_about_unless_cap_word(h, tail, approx):
    saved = h.paste_client(OWNER, f"Khách Lan 0905111222 cần 2PN Sơn Trà {tail}")
    assert saved is not None and saved.get("budget_max") == 15 * TR, saved
    assert bool(saved.get("budget_approx")) is approx, (tail, saved)


def test_about_15tr_matches_12_to_18_only_and_says_khoang(h):
    ls = _listings(h)
    saved = h.paste_client(OWNER, "Khách Lan 0905111222 cần 2PN Sơn Trà ngân sách 15 triệu")
    text = h.texts(h.tap(OWNER, f"client:match:{saved['id']}"))
    assert all(f"V6B{p}" in text for p in (12, 15, 18)), text
    assert "V6B10" not in text and "V6B19" not in text, text       # ngoai +-20%


def test_summary_says_khoang_for_approx_and_duoi_for_cap():
    from broker_clients import feat_clients
    assert feat_clients._fmt_budget({"max_price": 15 * TR, "budget_approx": True}) == "khoảng 15tr"
    assert feat_clients._fmt_budget({"max_price": 15 * TR}).startswith("dưới")


def test_web_parse_and_match_same_as_bot(h):
    ls = _listings(h)
    st, parsed = h.web("POST", "/api/clients/parse", {"kind": "client", "text": "Khách Lan 0905111222 cần 2PN Sơn Trà ngân sách 15 triệu"})
    assert st == 200, parsed
    req = (parsed.get("fields") or {}).get("requirements") or {}
    assert req.get("max_price") == 15 * TR and req.get("budget_approx") is True, req
    st, created = h.web("POST", "/api/clients", {"name": "Mai", "phone": "0905333444", "bedrooms": 2,
                                                  "district": "Sơn Trà", "budget_max": 15 * TR, "budget_approx": True})
    assert st == 201, created
    _, body = h.web("GET", f"/api/client/{created['id']}/matches")
    got = {i.get("id") for i in body.get("items") or []}
    assert {ls[12], ls[15], ls[18]} <= got and not ({ls[10], ls[19]} & got), got


def test_shared_summary_and_web_payload_say_khoang_not_cap(h):
    """V6.2b (staging 17/11): bot hub/list = web list = 'khoảng 15tr'; web gets budget_approx to say the same."""
    from db import client_rules
    assert "khoảng 15tr" in client_rules.client_req_summary({"budget_max": 15 * TR, "budget_approx": True})
    assert "<15tr" in client_rules.client_req_summary({"budget_max": 15 * TR})
    st, created = h.web("POST", "/api/clients", {"name": "Mai2", "phone": "0905333445", "bedrooms": 2,
                                                  "district": "Sơn Trà", "budget_max": 15 * TR, "budget_approx": True})
    assert st == 201, created
    _, one = h.web("GET", f"/api/client/{created['id']}")
    assert (one.get("client") or one).get("budget_approx") is True, one
    js = open("webapp/static/v2/pages-lists.js", encoding="utf-8").read() + open("webapp/static/v2/pages-more.js", encoding="utf-8").read()
    assert js.count("c.budget_approx ? 'khoảng '") == 2
