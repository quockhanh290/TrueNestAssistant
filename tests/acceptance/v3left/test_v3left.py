"""ACCEPTANCE (gate viết, Codex không sửa; R21). V3LEFT 26/11: 3 chỗ sót của mini app v3 môi giới sau V3REST.
Khanh giao 26/11 (qua phiên điều phối). Dùng lại thế giới bịa của tests/acceptance/v3rest/test_v3rest_fix.py
(Chromium thật 390x844, máy chủ HTTP thật + SQLite tạm, không DB thật, không tên/số thật).

  L1  /clients/:id/matches   hàng 1 chỉ còn "loại + số PN" (không cắt); tên đường dời xuống hàng 2, thay chỗ số PN
                             đang lặp ở hàng 2; diện tích vẫn còn ở hàng 2.  (ĐỔI BỐ CỤC — chờ Khanh duyệt ảnh)
  L2  /clients/:id/matches và /listings/:id/clients: chỉ một tiêu đề nhìn thấy (thanh đầu), như /clients ở V3REST F1;
                             vẫn giữ một h1 cho trình đọc màn hình.
  L3  /api/send/clients      chỉ tính tên đường cho các căn đang gửi (?ids=), không tính cả kho:
                             không gọi send_listing_options / khớp khách; trả đúng các căn xin, đúng thứ tự, chỉ căn của
                             chính môi giới; không có ids thì không trả "listings" (v2 không dùng). Màn /send/clients
                             vẫn ghi căn sẽ gửi (V3REST F5 phải xanh).

Chạy: python -m pytest tests/acceptance/v3left/test_v3left.py -q -p no:cacheprovider
"""
import importlib.util
import json
import urllib.request
from pathlib import Path

import pytest

pytest.importorskip("playwright.sync_api")

_SPEC = importlib.util.spec_from_file_location(
    "v3rest_world", Path(__file__).resolve().parents[1] / "v3rest" / "test_v3rest_fix.py")
R = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(R)

world = R.world          # fixture dùng chung (module scope trong tệp này)
open_page = R.open_page
LISTINGS = R.LISTINGS
PTYPE_VI = R.PTYPE_VI
BROKER = R.BROKER


def _api(world, path):
    sep = "&" if "?" in path else "?"
    url = "%s%s%sdemo=1&broker_id=%d" % (world.base, path, sep, BROKER)
    req = urllib.request.Request(url, headers={"X-Telegram-Init-Data": "x"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))


# ------------------------------------------------------------------------------------------------ L1
def test_l1_match_row_line1_is_type_bedrooms_line2_has_street_not_bedrooms(world):
    page, ctx = open_page(world, "/clients/{c1}/matches", ".v3-ml[data-id]")
    try:
        lid_key = {str(world.ids[k]): (k, p) for k, _, p in LISTINGS}
        rows = page.locator(".v3-ml[data-id]")
        seen = 0
        for i in range(rows.count()):
            row = rows.nth(i)
            key, p = lid_key[row.get_attribute("data-id")]
            if p["property_type"] == "studio":
                continue
            want = "%s %dPN" % (PTYPE_VI[p["property_type"]], p["bedrooms"])
            l1 = row.locator(".v3-ml__l1")
            txt = l1.inner_text().strip()
            assert txt == want, "căn %s: hàng 1 phải đúng '%s' (đường dời xuống hàng 2), đang là '%s'" % (key, want, txt)
            fits = l1.evaluate("e => e.scrollWidth <= e.clientWidth + 0.5")
            assert fits, "căn %s: hàng 1 '%s' bị cắt" % (key, txt)
            l2 = row.locator(".v3-ml__l2").inner_text()
            assert p["street"] in l2 or l2.rstrip().endswith("…"), "căn %s: hàng 2 thiếu tên đường: %r" % (key, l2)
            street = row.locator(".v3-ml__l2 [data-street]")
            assert street.count() == 1 and street.inner_text().strip() == p["street"], \
                "căn %s: hàng 2 cần một ô [data-street] chứa đúng tên đường" % key
            # Đường bị cắt thì phải hiện dấu "…": phần tử cha trực tiếp của chữ đường không được là flex
            # (text-overflow không áp cho nút chữ con của flex — ảnh sau 26/11 cắt cụt "Phạm Văn Đ" không có dấu ba chấm).
            trunc = street.evaluate("""s => { const w = document.createTreeWalker(s, NodeFilter.SHOW_TEXT); let n, el = null;
                while ((n = w.nextNode())) if (n.textContent.trim()) { el = n.parentElement; break; }
                const cs = getComputedStyle(el); return {disp: cs.display, to: cs.textOverflow, ov: cs.overflowX,
                  clipped: el.scrollWidth > el.clientWidth + 0.5}; }""")
            assert "flex" not in trunc["disp"] and trunc["to"] == "ellipsis" and trunc["ov"] == "hidden", \
                "căn %s: chữ đường không có dấu ba chấm khi bị cắt: %r" % (key, trunc)
            assert "%dPN" % p["bedrooms"] not in l2, "căn %s: hàng 2 vẫn lặp số PN: %r" % (key, l2)
            assert "%s m²" % p["area_m2"] in l2, "căn %s: hàng 2 mất diện tích: %r" % (key, l2)
            # Diện tích không bị đường đẩy ra ngoài khung (đường co lại, diện tích giữ nguyên).
            area_ok = row.locator(".v3-ml__l2").evaluate(
                "e => { const b = e.getBoundingClientRect(); return [...e.children].every(c => c.getBoundingClientRect().right <= b.right + 0.5"
                " || c.hasAttribute('data-street')); }")
            assert area_ok, "căn %s: diện tích ở hàng 2 bị đẩy ra ngoài khung" % key
            seen += 1
        assert seen >= 5, "chỉ kiểm được %d dòng" % seen
    finally:
        ctx.close()


# ------------------------------------------------------------------------------------------------ L2
TITLES_JS = """(t) => [...document.querySelectorAll('[data-page-title], h1, h2')].filter(e => {
    const r = e.getBoundingClientRect(), cs = getComputedStyle(e);
    if (!r.width || !r.height || cs.visibility === 'hidden' || r.width < 2 || r.height < 2) return false;
    return e.textContent.trim() === t; }).length"""
SR_H1_JS = """(t) => [...document.querySelectorAll('h1')].some(e => e.textContent.trim() === t)"""


@pytest.mark.parametrize("path,ready,title", [
    ("/clients/{c1}/matches", ".v3-ml[data-id]", "Căn hợp với khách"),
    ("/listings/{l1}/clients", 'a.v3-cl[data-go^="/clients/"]', "Khách hợp với căn"),
])
def test_l2_one_visible_title(world, path, ready, title):
    page, ctx = open_page(world, path, ready)
    try:
        n = page.evaluate(TITLES_JS, title)
        assert n == 1, "%s: đang có %d tiêu đề '%s' nhìn thấy (thanh đầu + chữ to); chỉ giữ một" % (path, n, title)
        assert page.evaluate(SR_H1_JS, title), "%s: mất h1 cho trình đọc màn hình" % path
    finally:
        ctx.close()


# ------------------------------------------------------------------------------------------------ L3
def test_l3_send_clients_only_computes_the_listings_being_sent(world, monkeypatch):
    import db.send_rules as send_rules
    import db.matching as matching
    calls = []
    orig_opts, orig_hm = send_rules.send_listing_options, matching.header_matches
    monkeypatch.setattr(send_rules, "send_listing_options", lambda *a, **k: calls.append("opts") or orig_opts(*a, **k))
    monkeypatch.setattr(matching, "header_matches", lambda *a, **k: calls.append("match") or orig_hm(*a, **k))
    l2, l1 = world.ids["l2"], world.ids["l1"]
    d = _api(world, "/api/send/clients?ids=%s,%s" % (l2, l1))
    assert not calls, "vẫn tính cả kho/khớp khách chỉ để lấy tên đường: %r" % calls
    got = [str(x["id"]) for x in d.get("listings", [])]
    assert got == [str(l2), str(l1)], "phải trả đúng 2 căn xin, đúng thứ tự xin: %r" % got
    by = {str(x["id"]): x for x in d["listings"]}
    street = dict((k, p["street"]) for k, _, p in LISTINGS)
    assert by[str(l1)]["street"] == street["l1"] and by[str(l2)]["street"] == street["l2"]
    for x in d["listings"]:
        assert x.get("title"), "căn %s thiếu title dự phòng" % x["id"]
        assert set(x) <= {"id", "title", "street", "bedrooms", "property_type"}, "lộ trường thừa: %r" % sorted(x)
    assert {c["id"] for c in d["clients"]}, "vẫn phải trả danh sách khách"
    assert all("req_summary" in c for c in d["clients"])


def test_l3_send_clients_ignores_foreign_unknown_and_bad_ids(world):
    import db
    other = BROKER + 1
    db.get_or_create_broker(other, "v3leftother", "Khác")
    foreign, _ = db.create_listing(other, raw_text="2PN Lê Duẩn 9tr", status="submitted", photo_file_ids=["f-o-1"],
                                   parsed={"price_vnd": 9_000_000, "bedrooms": 2, "street": "Lê Duẩn",
                                           "property_type": "apartment", "primary_phone": "0905000999"}, lenient=True)
    l1 = world.ids["l1"]
    d = _api(world, "/api/send/clients?ids=%s,%s,999999999,abc,%s" % (foreign, l1, l1))
    got = [str(x["id"]) for x in d.get("listings", [])]
    assert got == [str(l1)], "chỉ căn của chính môi giới, bỏ id lạ/sai/lặp: %r" % got


def test_l3_send_clients_without_ids_has_no_listings(world, monkeypatch):
    import db.send_rules as send_rules
    calls = []
    orig = send_rules.send_listing_options
    monkeypatch.setattr(send_rules, "send_listing_options", lambda *a, **k: calls.append(1) or orig(*a, **k))
    d = _api(world, "/api/send/clients")
    assert not calls and not d.get("listings"), "không có ids thì không tính/không trả căn (v2 không dùng)"
    assert d.get("clients"), "vẫn trả khách"


def test_l3_send_clients_page_passes_ids_and_names_listings(world):
    page, ctx = open_page(world, "/send/clients?ids={l1},{l2}", "[data-client]")
    try:
        head = page.inner_text(".v3-sendctx")
        assert "Hồ Xuân Hương" in head and "Võ Nguyên Giáp" in head, "đầu màn không ghi căn sẽ gửi: %r" % head
    finally:
        ctx.close()
