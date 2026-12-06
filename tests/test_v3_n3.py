"""UI v3 nhóm N3 (23/11/2026): test chấp nhận, viết ĐỎ trước khi có code.

Đặc tả: docs/design/v3-n3-spec-2026-11-23.md. Chưa có mẫu v3 riêng: khung dòng v3 chung, bố cục từ mẫu cũ
(UI/mock-clientinfo-2026-11-08/ A2, UI/mock-redesign-2026-11-05/).
Phạm vi N3: v3/pages-clients.js (/clients, /clients/:id), v3/pages-matches.js (/clients/:id/matches,
/listings/:id/clients, /send/clients), phần thêm trong v3/v3.css + v3/ui3.js, v3/index.html.
KHÔNG thuộc N3: /send/review (N5), /clients/new, /clients/:id/edit (N4) — link tới chúng giữ nguyên.

TỆP CHẤP NHẬN: người code không sửa, đổi tên, skip hay xfail test trong tệp này; sửa code sản phẩm.

Cách chạy: bộ chạy node của tests/test_v3_n2.py (dùng lại qua import, không sửa), thêm ở đây một điều:
trả lời giả có {"__status": 404} thì fetch trả mã đó (để thử "khách không tồn tại").
Mỗi màn chạy CHỈ với tệp v3 + v2 pages-forms.js (TrueNestForms dùng chung, không đăng ký route N3) để
test không xanh nhờ v2; test thứ tự index.html nạp cả hai. Nhóm test_harness_* chạy cùng kịch bản trên
v2 THẬT để chứng minh bộ chạy và các mong đợi "như v2" (nhóm này xanh từ đầu).

HỢP ĐỒNG (đặc tả không ghi tên; người code theo đúng). H1, H2 của test_v3_n2.py áp dụng nguyên:
  H1. Màn v3 bọc trong phần tử class `v3-page` (UI3.page).  H2. href của mọi data-go = PF.href(data-go).
  K1. Dòng khách (/clients, /listings/:id/clients) là MỘT thẻ <a data-go="/clients/<id>"> chứa avatar chữ cái
      đầu (phần tử có class chứa "avatar", chữ = chữ cái đầu của từ cuối không phải số, như UI.avatar), tên,
      req_summary, nhãn trạng thái status_vi; khách gấp có "Gấp". Không <button> trong dòng.
  K2. /clients có lối /viewings và /deals (như v2; giữ ≤2 chạm từ trang chính tới Lịch xem / Hoa hồng),
      lối /clients/new trong nội dung; không nút đáy, không FAB.
  K3. Chi tiết khách: mỗi ô lưới nhu cầu mang `data-need="<khóa>"` (budget, bedrooms, property_type, district,
      move_in, pets, lease, wants, language — chỉ ô có giá trị); ô ĐẦU theo thứ tự HTML là budget; mỗi ô có
      <svg>. Ghi chú là khối riêng `data-client-note` (chứa req_summary + notes), không nằm trong lưới và
      không chứa ô data-need. Số điện thoại là `data-call="<số>"` (UI.bindCalls -> PF.openTel). Có data-go
      '/clients/<id>/edit'. Nút đáy: chữ nút chính giống v2 ("Gửi căn" / "Mở lại khách" khi đã hủy), ≤2 nút.
  K4. Căn phù hợp với khách: mỗi căn có phần tử `data-pick="<id>"` (bấm = chọn/bỏ chọn, như v2) và
      <a data-go="/listings/<id>"> cùng một khối dòng; khối dòng chứa điểm khớp (số match_score làm tròn).
      Bật "Hiện cả căn cũ" là phần tử data-stale="1" (như UI.staleToggle v2); gọi lại GET /api/send/listings
      với include_stale=1; lựa chọn giữ nguyên. Nút đáy chỉ có khi đã chọn ≥1, ≤2 nút, chữ nút chính chứa
      số đã chọn; bấm -> App.go('/send/review', {ids, client}). Số đã chọn theo từng bước GIỐNG v2.
  K5. Khách phù hợp với căn: dòng theo K1 kèm số match_score; như v2: không chọn, không nút đáy.
  K6. Chọn khách để gửi: mỗi khách là phần tử data-client="<id>" với aria-disabled="true" khi selectable=false
      (như v2); bấm khách mở -> App.go('/send/review', {ids: <ids từ query>, client: id}); bấm khách đã hủy
      không đi đâu; có data-client-none (Gửi không chọn khách); không ids -> "Chưa chọn căn nào" + lối /listings,
      không gọi API; không nút đáy (như v2).
Chưa kiểm được ở node (để cổng ảnh 390px, Khanh duyệt): ba hàng chữ, cột phải, sáng/tối, khung nhìn đầu.

Chạy: python -m pytest tests/test_v3_n3.py -q
"""
import _layout  # noqa: F401  reorg: topic dirs on sys.path
import itertools
import json
import re
import subprocess
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest

import test_v3_n1 as n1  # bộ chạy node + cổng tĩnh N1; chỉ dùng, không sửa
import test_v3_n2 as n2  # bộ chạy bấm theo bước + cây HTML N2; chỉ dùng, không sửa

V2, V3 = n1.V2, n1.V3
N3_FILES = ("pages-clients.js", "pages-matches.js")
needs_node = n1.needs_node
tree, text_of, go_nodes, bottom = n2.tree, n2.text_of, n2.go_nodes, n2.bottom
is_loading, has_retry, assert_v3_links, FAB = n2.is_loading, n2.has_retry, n2.assert_v3_links, n2.FAB

N3_ROUTES = {"pages-clients.js@v3": {"/clients", "/clients/:id"},
             "pages-matches.js@v3": {"/clients/:id/matches", "/listings/:id/clients", "/send/clients"}}
NOT_N3 = {"/send/review", "/clients/new", "/clients/:id/edit", "/listings", "/listings/:id", "/listings/new",
          "/listings/:id/edit", "/listings/:id/post", "/canxem", "/canxem/:kind/:id", "/viewings", "/deals"}

# --------------------------------------------------------------------------
# Bộ chạy: n2.DRIVER + mã trạng thái giả
# --------------------------------------------------------------------------
_OLD = "  const text = JSON.stringify(body);"
assert n2.DRIVER.count(_OLD) == 1
DRIVER = n2.DRIVER.replace(_OLD, "  if (body && body.__status) { status = body.__status; body = { error: 'not_found' }; }\n" + _OLD)

_seq = itertools.count()


def run(tmp_path, scripts, path, mode="data", replies=None, steps=()):
    spec = {"scripts": scripts, "path": path, "mode": mode, "replies": replies or {}, "empty": EMPTY,
            "prefs": {}, "steps": list(steps)}
    arg = Path(tmp_path) / ("v3n3_%d.json" % next(_seq))
    arg.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
    done = subprocess.run(["node", "-e", DRIVER, str(arg)], capture_output=True, text=True, encoding="utf-8", timeout=30)
    try:
        res = json.loads(done.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        raise AssertionError("node driver không in JSON: " + (done.stderr or done.stdout)[-3000:])
    assert not res.get("error"), "lỗi khi chạy trang: " + res["error"][:3000]
    return res


def v3_scripts():
    n1._need(*N3_FILES)
    return n1._v2(*n1.V2_BASE, "pages-forms.js") + [str(V3 / x) for x in ("theme.js", "ui3.js") + N3_FILES]


def v2_scripts():
    return n1._v2(*n1.V2_BASE, "pages-forms.js", "pages-lists.js", "pages-more.js", "pages-listings.js")


def v3(tmp_path, path, **kw):
    return run(tmp_path, v3_scripts(), path, **kw)


def v2(tmp_path, path, **kw):
    return run(tmp_path, v2_scripts(), path, **kw)


def gets(r, prefix):
    return [u[1] for u in r["urls"] if u[0] == "GET" and u[1].startswith(prefix)]


def call_paths(r, method="GET"):
    return [u[1].split("?")[0] for u in r["urls"] if u[0] == method]


def qs(url):
    return {k: v[0] for k, v in parse_qs(urlsplit(url).query).items() if k not in ("demo", "broker_id")}


def initial(name):
    words = name.split()
    named = [w for w in words if not w.isdigit()]
    return (named or words)[-1][0].upper()


# --------------------------------------------------------------------------
# Dữ liệu giả theo hình máy chủ (webapp/api_clients_deals.py) và v2
# --------------------------------------------------------------------------
CLIENTS = [
    {"id": "c1", "name": "Lan Nguyễn", "phone": "0905111222", "status": "searching", "status_vi": "Đang tìm",
     "urgency": "urgent", "req_summary": "2PN Sơn Trà dưới 12tr", "notes": "", "next_viewing": None, "following": True},
    {"id": "c2", "name": "Minh Trần", "phone": "", "status": "searching", "status_vi": "Đang tìm",
     "urgency": "normal", "req_summary": "Studio Hải Châu", "notes": "", "next_viewing": None, "following": True},
    {"id": "c3", "name": "Hoa Lê", "phone": "0905333444", "status": "cancelled", "status_vi": "Đã hủy",
     "urgency": "normal", "req_summary": "3PN Ngũ Hành Sơn", "notes": "", "next_viewing": None, "following": False},
]
CLIENTS_REPLY = {"/api/clients": {"clients": CLIENTS}}

DETAIL = {"id": "c1", "name": "Lan Nguyễn", "phone": "0905111222", "status": "searching", "status_vi": "Đang tìm",
          "urgency": "urgent", "budget_min": 8_000_000, "budget_max": 12_000_000, "bedrooms": 2, "bedroom_label": "2PN",
          "property_type": "apartment", "district": "Sơn Trà", "move_in_date": "2026-12-01", "pets": False,
          "lease_months": 12, "req_summary": "2PN Sơn Trà gần biển", "notes": "Khách thích tầng cao",
          "viewings": [], "sent_listings": [], "viewed_listings": [], "closed": False}


def detail_reply(**over):
    return {"/api/client/c1": dict(DETAIL, **over)}


def _match(i, score):
    return {"id": "L%d" % i, "title_plain": "2PN Đường Thử %d" % i, "price_vnd": 10_000_000 + i * 500_000, "bedrooms": 2,
            "district": "Sơn Trà", "status": "submitted", "match_score": score, "matched": True,
            "photo": "https://img.test/L%d.jpg" % i, "stale": False}


MATCHES = [_match(1, 92.4), _match(2, 85), _match(3, 70), _match(4, 61)]
MATCH_REPLY = {"/api/send/listings": {"items": MATCHES, "total": 4, "empty_state": None, "stale_count": 2,
                                      "hidden_stale_count": 3, "suggested_ids": ["L1", "L2"],
                                      "client": {"id": "c1", "name": "Lan Nguyễn"}, "max_listings": 3}}
MATCH_EMPTY = {"/api/send/listings": {"items": [], "total": 0, "empty_state": "no_match", "empty_title": "Chưa có căn khớp",
                                      "stale_count": 0, "client": {"id": "c1", "name": "Lan Nguyễn"}}}

LC_REPLY = {"/api/listing/L1/clients": {"count": 2, "items": [
    {"id": "c1", "name": "Lan Nguyễn", "status": "searching", "status_vi": "Đang tìm", "urgency": "urgent", "match_score": 88},
    {"id": "c2", "name": "Minh Trần", "status": "searching", "status_vi": "Đang tìm", "urgency": "normal", "match_score": 64}]}}

SC_REPLY = {"/api/send/clients": {"clients": [
    {"id": "c1", "name": "Lan Nguyễn", "selectable": True},
    {"id": "c2", "name": "Minh Trần", "selectable": True},
    {"id": "c3", "name": "Hoa Lê", "selectable": False, "reason_vi": "Khách đã hủy, mở lại khách để gửi căn."}]}}
SC_PATH = "/send/clients?ids=L1,L2"

EMPTY = dict(n1.EMPTY_REPLIES, **{
    "/api/clients": {"clients": []},
    "/api/send/clients": {"clients": []},
    "/api/send/listings": {"items": [], "total": 0, "empty_state": "no_match", "stale_count": 0},
    "/api/listing/L1/clients": {"items": [], "count": 0},
})


def pick(i):
    return {"click": '@[data-pick="L%d"]' % i}


def row_block(t, pid, go):
    """Khối dòng: tổ tiên gần nhất của phần tử data-pick có chứa thẻ data-go của căn."""
    picks = [x for x in t.nodes if x.attrs.get("data-pick") == pid]
    if not picks:
        return None
    for anc in [picks[0]] + list(picks[0].ancestors()):
        if any(k.attrs.get("data-go") == go for k in anc.walk()):
            return anc
    return None


# ==========================================================================
# 0. Bộ chạy trên v2 thật (xanh từ đầu)
# ==========================================================================
@needs_node
def test_harness_v2_clients_list_and_detail(tmp_path):
    r = v2(tmp_path, "/clients", replies=CLIENTS_REPLY)
    assert call_paths(r) == ["/api/clients"] or set(call_paths(r)) >= {"/api/clients"}
    assert go_nodes(r["html"], "/clients/c1") and go_nodes(r["html"], "/viewings") and go_nodes(r["html"], "/deals")
    d = v2(tmp_path, "/clients/c1", replies=detail_reply(), steps=[{"click": '@[data-call="0905111222"]'}, {"press": "main"}])
    assert bottom(d["buttons0"]) == ("Gửi căn", "Đặt lịch xem")
    assert d["afters"][0]["tels"] == ["0905111222"] and "/clients/c1/matches" in d["afters"][1]["pushes"]


@needs_node
def test_harness_v2_matches_pick_stale_and_send(tmp_path):
    steps = [pick(1), pick(3), {"click": '@[data-stale="1"]'}, {"press": "main"}]
    r = v2(tmp_path, "/clients/c1/matches", replies=MATCH_REPLY, steps=steps)
    first = gets(r, "/api/send/listings")[0]
    assert qs(first) == {"client_id": "c1", "include_stale": "0"}, first
    p1, p3, st, press = r["afters"]
    assert r["buttons0"] == {} and "1" in p1["buttons"]["main"]["text"] and "2" in p3["buttons"]["main"]["text"]
    assert qs(gets(st, "/api/send/listings")[-1]).get("include_stale") == "1" and "2" in st["buttons"]["main"]["text"]
    assert any(p == "/send/review" and set(q["ids"].split(",")) == {"L1", "L3"} and q["client"] == "c1" for p, q in press["queries"])


@needs_node
def test_harness_v2_listing_clients_and_send_clients(tmp_path):
    r = v2(tmp_path, "/listings/L1/clients", replies=LC_REPLY)
    assert go_nodes(r["html"], "/clients/c1") and "88" in text_of(r["html"]) and r["buttons"] == {}
    s = v2(tmp_path, SC_PATH, replies=SC_REPLY, steps=[{"click": '@[data-client="c3"]'}, {"click": '@[data-client="c1"]'}])
    t = tree(s["html"])
    c3 = [x for x in t.nodes if x.attrs.get("data-client") == "c3"][0]
    assert c3.attrs.get("aria-disabled") == "true" and s["buttons0"] == {}
    assert "/send/review" not in s["afters"][0]["pushes"]
    assert ("/send/review", {"ids": "L1,L2", "client": "c1"}) in [tuple(x) for x in s["afters"][1]["queries"]]


# ==========================================================================
# 1. Tệp, thứ tự nạp, cổng tĩnh, route
# ==========================================================================
def test_n3_files_exist():
    n1._need(*N3_FILES)


def test_index_loads_n3_before_v2_pages():
    index, srcs = n1._index_scripts()
    first_v2_page = min(i for i, s in enumerate(srcs) if re.match(r"/static/v2/pages-[\w-]+\.js$", s))
    for name in N3_FILES:
        assert "/static/v3/" + name in srcs, "index.html v3 chưa nạp /static/v3/" + name
        at = srcs.index("/static/v3/" + name)
        assert srcs.index("/static/v2/router.js") < at < first_v2_page, name + " phải nạp sau router.js, TRƯỚC mọi pages-*.js v2"
    for keep in ("pages-lists.js", "pages-more.js", "pages-listings.js", "pages-forms.js"):
        assert "/static/v2/" + keep in srcs, keep + " v2 phải vẫn nạp (route chưa làm: /viewings, /deals, /send/review, form)"
    only = re.search(r"BROKER_ONLY\s*=\s*\[([^\]]*)\]", index)
    assert only and all("'%s'" % n[:-3] in only.group(1) for n in N3_FILES), "BROKER_ONLY thiếu tệp N3"


def test_static_gate_on_n3_sources():
    n1._need(*N3_FILES)
    found = {}
    for name in N3_FILES + ("v3.css", "ui3.js"):
        src = (V3 / name).read_text(encoding="utf-8")
        bad = n1._v3_gate_violations(name, src)
        if name.endswith(".js") and re.search(r"""href=\\?["']\s*/""", src):
            bad.append("href cứng (phải qua U3.href / PF.href)")
        if name.endswith(".js") and re.search(r"\bfetch\b|XMLHttpRequest", src):
            bad.append("gọi mạng ngoài TrueNestAPI")
        found[name] = bad
    assert not {k: v for k, v in found.items() if v}, found


def test_n3_sources_do_not_reassign_shared_v2_objects():
    n1._need(*N3_FILES)
    found = {n: n1._overrides((V3 / n).read_text(encoding="utf-8")) for n in N3_FILES}
    assert not {k: v for k, v in found.items() if v}, found


@needs_node
def test_v3_registers_n3_routes_only(tmp_path):
    r = run(tmp_path, v3_scripts(), None)
    by = {}
    for f, p in r["routes"]:
        by.setdefault(f, set()).add(p)
    for f, want in N3_ROUTES.items():
        assert want <= by.get(f, set()), (f, sorted(by.get(f, set())))
    mine = by.get("pages-clients.js@v3", set()) | by.get("pages-matches.js@v3", set())
    assert not mine & NOT_N3, "route ngoài N3: %s" % sorted(mine & NOT_N3)


PAGES = [("/clients", CLIENTS_REPLY), ("/clients/c1", detail_reply()), ("/clients/c1/matches", MATCH_REPLY),
         ("/listings/L1/clients", LC_REPLY), (SC_PATH, SC_REPLY)]


@needs_node
@pytest.mark.parametrize("page,replies", PAGES, ids=[p for p, _ in PAGES])
def test_v3_routes_win_over_v2_in_index_order(tmp_path, page, replies):
    _, srcs = n1._index_scripts()
    allowed = set(n1.V2_BASE) | set(n1.V2_BROKER_PAGES) | {"pages-canxem.js"}
    scripts = []
    for s in srcs:
        name = s.rsplit("/", 1)[-1]
        if s.startswith("/static/v3/"):
            scripts.append(str(V3 / name))
        elif s.startswith("/static/v2/") and name in allowed:
            scripts.append(str(V2 / name))
    assert all(str(V3 / n) in scripts for n in N3_FILES), "index.html chưa nạp tệp N3"
    r = run(tmp_path, scripts, page, replies=replies)
    assert "v3-page" in r["html"], page + " vẫn do v2 dựng (không thấy khung v3-page)"


# ==========================================================================
# 2. /clients
# ==========================================================================
@needs_node
def test_clients_uses_same_api_calls_as_v2(tmp_path):
    r3 = v3(tmp_path, "/clients", replies=CLIENTS_REPLY)
    r2 = v2(tmp_path, "/clients", replies=CLIENTS_REPLY)
    assert "/api/clients" in call_paths(r3)
    assert set(call_paths(r3)) <= set(call_paths(r2)), set(call_paths(r3)) - set(call_paths(r2))
    assert gets(r3, "/api/clients")[0] == gets(r2, "/api/clients")[0], "tham số khác v2"


@needs_node
def test_clients_rows_are_v3_frame_avatar_text_badges_no_buttons(tmp_path):
    html = v3(tmp_path, "/clients", replies=CLIENTS_REPLY)["html"]
    assert "v3-page" in html
    assert_v3_links(html, "/clients")
    for c in CLIENTS:
        rows = go_nodes(html, "/clients/" + c["id"])
        assert len(rows) == 1, "%s: %d dòng" % (c["id"], len(rows))
        row = rows[0]
        assert row.tag == "a", c["id"] + ": dòng phải là một thẻ <a> chạm cả dòng"
        kids = list(row.walk())
        av = [k for k in kids if any("avatar" in x for x in k.cls)]
        assert av and av[0].text == initial(c["name"]), c["id"] + ": thiếu avatar chữ cái đầu %r" % initial(c["name"])
        for want in (c["name"], c["req_summary"], c["status_vi"]):
            assert want in row.text, "%s: thiếu %r trong dòng: %s" % (c["id"], want, row.text)
        assert ("Gấp" in row.text) == (c["urgency"] == "urgent"), c["id"] + ": huy hiệu Gấp sai"
        assert not [k for k in kids if k.tag == "button"], c["id"] + ": dòng không được có nút (kể cả nút Gọi của v2)"


@needs_node
def test_clients_has_add_viewings_deals_in_content_no_bottom_no_fab(tmp_path):
    r = v3(tmp_path, "/clients", replies=CLIENTS_REPLY)
    for to in ("/clients/new", "/deals", "/tools/templates", "/xbroker"):   # TOOLSREGROUP 23/11: /viewings đã chuyển ra trang chính
        assert go_nodes(r["html"], to), "thiếu lối " + to
    assert r["buttons"] == {}, "trang danh sách không có nút đáy: %s" % r["buttons"]
    assert not FAB.search(r["html"])


@needs_node
@pytest.mark.parametrize("mode", ["delay", "network", "401", "data"])
def test_clients_four_states(tmp_path, mode):
    r = v3(tmp_path, "/clients", mode=mode)
    html = r["html"]
    if mode == "delay":
        assert r["calls"] and is_loading(html) and not has_retry(html)
    elif mode == "network":
        assert "Thử lại" in html and 'role="alert"' in html
    elif mode == "401":
        assert not has_retry(html) and re.search(r"mở lại", html, re.I) and not is_loading(html)
    else:
        assert re.search(r"Chưa có khách", text_of(html)) and go_nodes(html, "/clients/new")
        assert not has_retry(html) and not is_loading(html)
        assert_v3_links(html, "/clients rỗng")
    assert "v3-page" in html and r["buttons"] == {}


# ==========================================================================
# 3. /clients/:id
# ==========================================================================
@needs_node
def test_client_detail_uses_same_api_calls_as_v2(tmp_path):
    r3 = v3(tmp_path, "/clients/c1", replies=detail_reply())
    r2 = v2(tmp_path, "/clients/c1", replies=detail_reply())
    assert "/api/client/c1" in call_paths(r3)
    assert set(call_paths(r3)) <= set(call_paths(r2)), set(call_paths(r3)) - set(call_paths(r2))


@needs_node
def test_client_detail_a2_budget_first_cell_and_separate_note(tmp_path):
    html = v3(tmp_path, "/clients/c1", replies=detail_reply())["html"]
    t = tree(html)
    cells = [x for x in t.nodes if "data-need" in x.attrs]
    keys = [x.attrs["data-need"] for x in cells]
    assert keys and keys[0] == "budget", "ô đầu lưới phải là ngân sách (mẫu A2): %s" % keys
    assert {"bedrooms", "district", "property_type"} <= set(keys), keys
    assert "8 – 12" in cells[0].text, "ô ngân sách: %r" % cells[0].text
    assert all(any(k.tag == "svg" for k in c.walk()) for c in cells), "ô nhu cầu thiếu icon"
    notes = [x for x in t.nodes if "data-client-note" in x.attrs]
    assert notes, "thiếu khối ghi chú riêng data-client-note"
    note = notes[0]
    assert "2PN Sơn Trà gần biển" in note.text and "Khách thích tầng cao" in note.text, note.text
    assert not [k for k in note.walk() if "data-need" in k.attrs], "ghi chú không được chứa ô lưới"
    grid = cells[0].parent
    assert grid not in list(note.ancestors()) and note not in list(grid.walk()), "ghi chú phải là khối riêng, ngoài lưới"
    assert "Lan Nguyễn" in t.root.text and "v3-page" in html


@needs_node
def test_client_detail_call_goes_to_open_tel_and_links_are_v3(tmp_path):
    r = v3(tmp_path, "/clients/c1", replies=detail_reply(), steps=[{"click": '@[data-call="0905111222"]'}])
    assert r["afters"][0]["tels"] == ["0905111222"], "Gọi phải qua UI.bindCalls -> PF.openTel"
    assert go_nodes(r["html"], "/clients/c1/edit"), "thiếu lối Sửa thông tin khách"
    assert_v3_links(r["html"], "/clients/c1")


@needs_node
def test_client_detail_no_phone_says_so(tmp_path):
    r = v3(tmp_path, "/clients/c1", replies=detail_reply(phone=""))
    assert "data-call" not in r["html"] and "Chưa có số điện thoại" in text_of(r["html"])


@needs_node
def test_client_detail_bottom_button_like_v2_goes_to_matches(tmp_path):
    r3 = v3(tmp_path, "/clients/c1", replies=detail_reply(), steps=[{"press": "main"}])
    r2 = v2(tmp_path, "/clients/c1", replies=detail_reply())
    b = r3["buttons0"]
    assert "main" in b and b["main"]["text"] == r2["buttons0"]["main"]["text"], (b, r2["buttons0"])
    assert len(b) <= 2 and "tertiary" not in b
    assert "/clients/c1/matches" in r3["afters"][0]["pushes"]


@needs_node
def test_client_detail_cancelled_shows_reopen_like_v2(tmp_path):
    rep = detail_reply(status="cancelled", status_vi="Đã hủy", closed=True)
    r3, r2 = v3(tmp_path, "/clients/c1", replies=rep), v2(tmp_path, "/clients/c1", replies=rep)
    assert bottom(r3["buttons"]) == bottom(r2["buttons"]) == ("Mở lại khách", None)
    assert "Khách này đã hủy" in text_of(r3["html"])


@needs_node
@pytest.mark.parametrize("mode", ["delay", "network", "401", "404"])
def test_client_detail_states(tmp_path, mode):
    if mode == "404":
        r = v3(tmp_path, "/clients/zz", replies={"/api/client/zz": {"__status": 404}})
    else:
        r = v3(tmp_path, "/clients/c1", mode=mode)
    html = r["html"]
    if mode == "delay":
        assert is_loading(html) and not has_retry(html)
    elif mode == "network":
        assert "Thử lại" in html and 'role="alert"' in html
    elif mode == "401":
        assert not has_retry(html) and re.search(r"mở lại", html, re.I) and not is_loading(html)
    else:
        assert "Không tìm thấy" in text_of(html) and not has_retry(html) and go_nodes(html, "/clients")
        assert_v3_links(html, "/clients/zz")
    assert "v3-page" in html and r["buttons"] == {}, "chưa có dữ liệu thì không có nút đáy"


# ==========================================================================
# 4. /clients/:id/matches
# ==========================================================================
@needs_node
def test_matches_uses_same_api_call_as_v2(tmp_path):
    r3 = v3(tmp_path, "/clients/c1/matches", replies=MATCH_REPLY)
    r2 = v2(tmp_path, "/clients/c1/matches", replies=MATCH_REPLY)
    assert set(call_paths(r3)) <= set(call_paths(r2)), set(call_paths(r3)) - set(call_paths(r2))
    a, b = gets(r3, "/api/send/listings"), gets(r2, "/api/send/listings")
    assert a and qs(a[0]) == qs(b[0]), (a, b)


@needs_node
def test_matches_rows_have_pick_link_and_score(tmp_path):
    r = v3(tmp_path, "/clients/c1/matches", replies=MATCH_REPLY)
    t = tree(r["html"])
    assert "v3-page" in r["html"]
    assert_v3_links(r["html"], "/clients/c1/matches")
    for m in MATCHES:
        blk = row_block(t, m["id"], "/listings/" + m["id"])
        assert blk is not None, m["id"] + ": thiếu data-pick + data-go cùng khối dòng"
        assert str(round(m["match_score"])) in blk.text, "%s: thiếu điểm khớp %d: %s" % (m["id"], round(m["match_score"]), blk.text)
        assert m["title_plain"] in blk.text or "Đường Thử" in blk.text, m["id"]
    assert go_nodes(r["html"], "/clients/c1"), "thiếu dòng đầu về khách (như v2)"
    assert r["buttons"] == {}, "chưa chọn mà đã có nút đáy"
    assert not FAB.search(r["html"])


@needs_node
def test_matches_pick_counts_follow_v2_step_by_step(tmp_path):
    steps = [pick(1), pick(2), pick(3), pick(4), pick(2)]
    r3 = v3(tmp_path, "/clients/c1/matches", replies=MATCH_REPLY, steps=steps)
    r2 = v2(tmp_path, "/clients/c1/matches", replies=MATCH_REPLY, steps=steps)

    def seq(r):
        out = []
        for a in r["afters"]:
            m = a["buttons"].get("main")
            out.append((re.findall(r"\d+", m["text"])[:1] if m else None, any("Tối đa" in x for x in a["toasts"])))
        return out
    assert seq(r3) == seq(r2), "chọn/giới hạn khác v2: v3=%s v2=%s" % (seq(r3), seq(r2))
    for a in r3["afters"]:
        assert "tertiary" not in a["buttons"] and len(a["buttons"]) <= 2
    assert not r3["clickErrors"], r3["clickErrors"]


@needs_node
def test_matches_unpick_all_hides_bottom(tmp_path):
    r = v3(tmp_path, "/clients/c1/matches", replies=MATCH_REPLY, steps=[pick(1), pick(1)])
    assert "main" in r["afters"][0]["buttons"] and r["afters"][1]["buttons"] == {}


@needs_node
def test_matches_send_goes_to_review_with_ids_and_client(tmp_path):
    r = v3(tmp_path, "/clients/c1/matches", replies=MATCH_REPLY, steps=[pick(2), pick(4), {"press": "main"}])
    last = r["afters"][-1]
    assert "2" in r["afters"][1]["buttons"]["main"]["text"]
    assert "/send/review" in last["pushes"], last["pushes"]
    assert any(p == "/send/review" and set(q.get("ids", "").split(",")) == {"L2", "L4"} and q.get("client") == "c1"
               for p, q in last["queries"]), last["queries"]


@needs_node
def test_matches_include_stale_like_v2(tmp_path):
    r = v3(tmp_path, "/clients/c1/matches", replies=MATCH_REPLY, steps=[pick(1), {"click": '@[data-stale="1"]'}])
    assert "Hiện cả căn cũ" in text_of(r["html"]), "thiếu công tắc Hiện cả căn cũ"
    assert "3 căn quá cũ" in text_of(r["html"]), "thiếu dòng báo số căn cũ bị ẩn (hidden_stale_count, như v2)"
    st = r["afters"][1]
    assert st["hit"], "không có phần tử data-stale=\"1\""
    calls = gets(st, "/api/send/listings")
    assert len(calls) >= 2 and qs(calls[-1]).get("include_stale") == "1", calls
    assert "1" in (st["buttons"].get("main") or {}).get("text", ""), "bật căn cũ làm mất lựa chọn (v2 giữ)"


@needs_node
def test_matches_empty_no_match_like_v2(tmp_path):
    r = v3(tmp_path, "/clients/c1/matches", replies=MATCH_EMPTY)
    html = r["html"]
    assert "Chưa có căn khớp" in text_of(html)
    assert go_nodes(html, "/clients/c1/edit") and go_nodes(html, "/listings"), "thiếu Nới tiêu chí / Xem tất cả căn"
    assert r["buttons"] == {} and not has_retry(html) and not is_loading(html)
    assert_v3_links(html, "/clients/c1/matches rỗng")


@needs_node
@pytest.mark.parametrize("mode", ["delay", "network", "401"])
def test_matches_states(tmp_path, mode):
    r = v3(tmp_path, "/clients/c1/matches", mode=mode)
    html = r["html"]
    if mode == "delay":
        assert is_loading(html) and not has_retry(html)
    elif mode == "network":
        assert "Thử lại" in html and 'role="alert"' in html
    else:
        assert not has_retry(html) and re.search(r"mở lại", html, re.I) and not is_loading(html)
    assert "v3-page" in html and r["buttons"] == {}


# ==========================================================================
# 5. /listings/:id/clients
# ==========================================================================
@needs_node
def test_listing_clients_rows_with_score_like_v2(tmp_path):
    r3 = v3(tmp_path, "/listings/L1/clients", replies=LC_REPLY)
    r2 = v2(tmp_path, "/listings/L1/clients", replies=LC_REPLY)
    assert set(call_paths(r3)) <= set(call_paths(r2)) and "/api/listing/L1/clients" in call_paths(r3)
    html = r3["html"]
    assert "v3-page" in html
    assert_v3_links(html, "/listings/L1/clients")
    for c in LC_REPLY["/api/listing/L1/clients"]["items"]:
        rows = go_nodes(html, "/clients/" + c["id"])
        assert len(rows) == 1 and rows[0].tag == "a", c["id"]
        row = rows[0]
        kids = list(row.walk())
        assert [k for k in kids if any("avatar" in x for x in k.cls)], c["id"] + ": thiếu avatar"
        assert c["name"] in row.text and str(c["match_score"]) in row.text, row.text
        assert ("Gấp" in row.text) == (c["urgency"] == "urgent")
        assert not [k for k in kids if k.tag == "button"]
    assert r3["buttons"] == r2["buttons"] == {}, "v2 không có nút đáy ở màn này"


@needs_node
@pytest.mark.parametrize("mode", ["delay", "network", "401", "data"])
def test_listing_clients_states(tmp_path, mode):
    r = v3(tmp_path, "/listings/L1/clients", mode=mode)
    html = r["html"]
    if mode == "delay":
        assert is_loading(html) and not has_retry(html)
    elif mode == "network":
        assert "Thử lại" in html and 'role="alert"' in html
    elif mode == "401":
        assert not has_retry(html) and re.search(r"mở lại", html, re.I) and not is_loading(html)
    else:
        assert "Chưa có khách phù hợp" in text_of(html) and go_nodes(html, "/listings/L1/edit")
        assert not has_retry(html)
        assert_v3_links(html, "/listings/L1/clients rỗng")
    assert "v3-page" in html and r["buttons"] == {}


# ==========================================================================
# 6. /send/clients
# ==========================================================================
@needs_node
def test_send_clients_rows_disabled_and_reason_like_v2(tmp_path):
    r3 = v3(tmp_path, SC_PATH, replies=SC_REPLY)
    r2 = v2(tmp_path, SC_PATH, replies=SC_REPLY)
    assert call_paths(r3) and set(call_paths(r3)) <= set(call_paths(r2))
    t = tree(r3["html"])
    by = {x.attrs["data-client"]: x for x in t.nodes if "data-client" in x.attrs}
    assert set(by) == {"c1", "c2", "c3"}, sorted(by)
    assert by["c3"].attrs.get("aria-disabled") == "true", "khách đã hủy phải aria-disabled=true như v2"
    assert by["c1"].attrs.get("aria-disabled") != "true" and by["c2"].attrs.get("aria-disabled") != "true"
    assert any(any("avatar" in c for c in k.cls) for k in by["c1"].walk()), "dòng khách thiếu avatar"
    assert text_of(r3["html"]).count("mở lại khách để gửi căn") == 1, "câu báo của máy chủ hiện đúng một lần như v2"
    assert [x for x in t.nodes if "data-client-none" in x.attrs], "thiếu Gửi không chọn khách (như v2)"
    assert "v3-page" in r3["html"] and r3["buttons"] == r2["buttons"] == {}
    assert_v3_links(r3["html"], "/send/clients")


@needs_node
def test_send_clients_pick_goes_to_review_and_cancelled_does_nothing(tmp_path):
    r = v3(tmp_path, SC_PATH, replies=SC_REPLY, steps=[{"click": '@[data-client="c3"]'}, {"click": '@[data-client="c2"]'}])
    a3, a2 = r["afters"]
    assert a3["hit"] and "/send/review" not in a3["pushes"], "bấm khách đã hủy không được đi tiếp"
    assert ("/send/review", {"ids": "L1,L2", "client": "c2"}) in [tuple(x) for x in a2["queries"]], a2["queries"]


@needs_node
def test_send_clients_without_ids_says_choose_listing_first(tmp_path):
    r = v3(tmp_path, "/send/clients")
    assert "Chưa chọn căn nào" in text_of(r["html"]) and go_nodes(r["html"], "/listings")
    assert "/api/send/clients" not in call_paths(r) and r["buttons"] == {} and "v3-page" in r["html"]
    assert_v3_links(r["html"], "/send/clients không ids")


@needs_node
@pytest.mark.parametrize("mode", ["delay", "network", "401", "data"])
def test_send_clients_states(tmp_path, mode):
    r = v3(tmp_path, SC_PATH, mode=mode)
    html = r["html"]
    if mode == "delay":
        assert is_loading(html) and not has_retry(html)
    elif mode == "network":
        assert "Thử lại" in html and 'role="alert"' in html
    elif mode == "401":
        assert not has_retry(html) and re.search(r"mở lại", html, re.I) and not is_loading(html)
    else:
        assert "Chưa có khách" in text_of(html) and go_nodes(html, "/clients/new") and not has_retry(html)
    assert "v3-page" in html and r["buttons"] == {}


# ==========================================================================
# 7. Từ trang chính: dòng "Khách cần căn" -> /clients/:id/matches (1 chạm), màn v3
# ==========================================================================
@needs_node
def test_hub_client_row_opens_v3_matches(tmp_path):
    n1._need(*N3_FILES)
    scripts = n1._v2(*n1.V2_BASE, "pages-forms.js") + [str(V3 / x) for x in ("theme.js", "ui3.js", "pages-hub.js") + N3_FILES]
    replies = dict(n1._hub_full(), **MATCH_REPLY)
    r = run(tmp_path, scripts, "/", replies=replies, steps=[{"click": '@[data-go="/clients/c1/matches"]'}])
    rows = go_nodes(r["html"], "/clients/c1/matches")
    assert rows and rows[0].tag == "a", "dòng Khách cần căn phải mở /clients/c1/matches"
    after = r["afters"][0]
    assert "/clients/c1/matches" in after["pushes"], after["pushes"]
    assert "v3-page" in after["html"] and gets(after, "/api/send/listings"), "màn Căn phù hợp với khách v3 không dựng sau 1 chạm"


# ==========================================================================
# 8. Sửa 5 lỗi nhìn thấy trên ảnh N3 (23/11)
# ==========================================================================
def _driver_with_body():
    old = "body = { error: 'not_found' };"
    assert DRIVER.count(old) == 1
    return DRIVER.replace(old, "body = body.__body || { error: 'not_found' };")


def v3_cancelled(tmp_path):
    spec = {"scripts": v3_scripts(), "path": "/clients/c1/matches", "mode": "data", "empty": EMPTY, "prefs": {}, "steps": [],
            "replies": {"/api/send/listings": {"__status": 400, "__body": {
                "error": "client_cancelled", "error_vi": "Khách này đã hủy. Bạn mở lại khách trước rồi mới đặt lịch, ghi deal hay gửi căn nhé."}}}}
    arg = Path(tmp_path) / ("v3n3c_%d.json" % next(_seq))
    arg.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
    done = subprocess.run(["node", "-e", _driver_with_body(), str(arg)], capture_output=True, text=True, encoding="utf-8", timeout=30)
    res = json.loads(done.stdout.strip().splitlines()[-1])
    assert not res.get("error"), res.get("error", "")[:2000]
    return res


@needs_node
def test_matches_cancelled_is_neutral_closed_block_without_error_title_or_retry(tmp_path):
    r = v3_cancelled(tmp_path)
    html, txt = r["html"], text_of(r["html"])
    assert "Khách này đã hủy" in txt and "data-reopen" in html and "Mở lại khách" in txt
    assert "Không tải được" not in txt and not has_retry(html) and "Thử lại" not in html
    assert not is_loading(html)


def test_matches_photo_taken_from_photos_array_like_listing_rows():
    src = (V3 / "pages-matches.js").read_text(encoding="utf-8")
    m = re.search(r"function matchPhoto\(l\) \{(.*?)\n  \}", src, re.S)
    assert m and "l.photos" in m.group(1) and "thumbnail" in m.group(1) and "web_url" in m.group(1)


@needs_node
def test_matches_row_photo_uses_photos_thumbnail_and_no_repeated_bed_in_title(tmp_path):
    items = [{"id": "L9", "title_plain": "2PN · Hoàng Sa", "bedrooms": 2, "price_vnd": 9_000_000, "district": "Sơn Trà",
              "matched": True, "match_score": 60, "photos": [{"id": "p", "thumbnail": "/photos/thumb/p.jpg", "web_url": None}]}]
    rep = {"/api/send/listings": {"items": items, "total": 1, "empty_state": None, "stale_count": 0, "suggested_ids": [],
                                  "client": {"id": "c1", "name": "Lan Nguyễn"}}}
    r = v3(tmp_path, "/clients/c1/matches", replies=rep)
    assert "/photos/thumb/p.jpg" in r["html"], "ảnh phải lấy từ photos[].thumbnail"
    l1 = re.search(r'v3-ml__l1">([^<]*)<', r["html"]).group(1)
    assert l1 == "Hoàng Sa", "tên căn không lặp 2PN: %r" % l1
    assert r["html"].count("2PN") == 1, "2PN chỉ còn ở hàng 2"


def test_clients_row_keeps_viewing_part_and_skeleton_has_gap():
    c = (V3 / "pages-clients.js").read_text(encoding="utf-8")
    assert "v3-cl__vw" in c and "v3-cl__ph" in c and "clientSkeleton(6, true)" in c
    css = (V3 / "v3.css").read_text(encoding="utf-8")
    assert re.search(r"\.v3-cl__vw\{[^}]*flex:none", css) and re.search(r"\.v3-cl__ph\{[^}]*text-overflow:ellipsis", css)
    assert "v3-gap" in (V3 / "ui3.js").read_text(encoding="utf-8")


def test_send_clients_cancelled_hint_aligned_with_section_title():
    css = (V3 / "v3.css").read_text(encoding="utf-8")
    assert re.search(r"\[data-cancelled-group\] \.tn-hint\{margin:0 10px", css)
