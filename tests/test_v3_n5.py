"""UI v3 N5 — test ĐỎ cho 11 route môi giới còn lại (đặc tả docs/design/v3-n5-spec-2026-11-23.md).

Route: /viewings, /deals, /deals/:id, /tools, /tools/marketing, /tools/templates, /tools/templates/:key,
/shares, /xbroker, /xbroker/:id, /pick/:id. Mẫu: ui/mock-v3-broker-2026-11-23/ ảnh 31–35, 38–45.

HỢP ĐỒNG (code v3 phải giữ; test chỉ dựa vào các điểm này, không dựa vào cách viết bên trong):
  H0  Tệp: webapp/static/v3/pages-viewings.js, pages-deals.js, pages-tools3.js, pages-shares.js, pages-xbroker.js,
      pages-pick.js. Mỗi tệp chỉ đăng ký đúng route của mình (bảng N5_ROUTES). index.html nạp chúng SAU
      pages-forms-more.js và pages-forms-tools.js (để /deals/new, /viewings/new, /tools/templates/new,
      /tools/templates/:id/edit của N4 thắng :id/:key) và TRƯỚC mọi pages-*.js v2; cả 6 tên có trong BROKER_ONLY.
      RENTER_PATHS của v3/index.html không còn khớp /pick (màn chốt giờ là của môi giới, API role=broker).
  H1  Khung: UI3.page (class v3-page) ở mọi trạng thái. href của data-go = "/v3" + đường dẫn. Không FAB/tab dưới.
      Không '/v2', '#hex', 'fetch(', 'window.Telegram', 'location' trong mã; không gán lại TrueNestUI/API/Platform.
  H2  Bốn trạng thái: đang tải (khung xương), lỗi mạng ("Thử lại" + role="alert"; /pick: phần tử data-retry),
      hết phiên 401 (câu "mở lại", không Thử lại), rỗng (câu rỗng như v2 + lối tạo nếu v2 có). Mục không có: "Không tìm thấy".
  H3  Gọi API: tập GET của v3 ⊆ tập GET của v2 cho cùng màn; lệnh ghi (method, đường dẫn, thân) y v2.
  L1  /viewings: mỗi buổi là phần tử data-viewing="<id>". Nút hành động ngay trong trang (không trong sheet):
      <button data-vw="confirm|resched|decline|done|noshow|cancel|rebook" data-id="<id>">, đúng tập nút v2 theo loại
      buổi. Tab data-tab="upcoming|pending|past" (Sắp tới / Chờ chốt / Đã xem), mặc định upcoming. Lối
      data-go="/viewings/new" luôn có khi tải được (kể cả rỗng). Không nút đáy.
  L2  /deals: dòng data-go="/deals/<id>" (tên khách + hoa hồng fmtMoney). Lối data-go="/deals/new". Không nút đáy.
  L3  /deals/:id: ô name=commission_amount|closed_date|notes; nút đáy chính "Lưu thay đổi" (PUT chỉ trường đổi);
      nút data-delete "Xóa giao dịch" (27/11, trước là "Xóa deal") (showConfirm rồi POST /cancel). can_edit=false: không nút đáy, không data-delete.
  L4  /shares: nút data-share="open|copy|cancel" + data-token trên thẻ còn hiệu lực; open -> PF.openLink('/s/<token>').
  L5  /xbroker: dòng data-go="/xbroker/<id>"; trial.allowed=false có lối data-go="/profile/upgrade".
  L6  /xbroker/:id: thẻ căn chọn bằng data-pick="<listing id>"; yêu cầu x2 có bước data-av="<id>" data-ans=
      "available|rented"; chữ nút đáy như v2 ("Gửi N căn đề xuất" / "Gửi đề xuất").
  L7  /tools: dòng data-go="/tools/templates" và "/tools/marketing".
  L8  /tools/marketing: thẻ có data-go="/listings/<id>/post"; nút data-copy="<listing id>" chỉ khi có vi_text.
  L9  /tools/templates: dòng data-open="<key>" và nút data-copy="<key>"; lối data-go="/tools/templates/new".
  L10 /tools/templates/:key: textarea data-text; nút đáy chính "Sao chép tin", phụ "Gửi qua Telegram" khi
      PF.canShareText(); mẫu riêng có nút data-delete.
  L11 /pick/:id: khung giờ data-slot="<unix>"; chữ nút lấy từ texts máy chủ như v2 (pick_confirm / pick_decline).

Nhóm test_harness_v2_* chạy trên v2 thật và phải XANH ngay (chứng minh bộ chạy + mong đợi "như v2").
"""
import itertools
import json
import re
import subprocess
import time
from pathlib import Path

import pytest

import test_v3_n1 as n1
import test_v3_n2 as n2
import test_v3_n4a as n4a
from test_v3_n2 import FAB, assert_v3_links, go_nodes, text_of, tree

V2, V3 = n1.V2, n1.V3
needs_node = n1.needs_node
is_loading, has_retry = n1.is_loading, n1.has_retry
PRESS, BACK = n4a.PRESS, n4a.BACK

N5_FILES = ("pages-viewings.js", "pages-deals.js", "pages-tools3.js", "pages-shares.js", "pages-xbroker.js", "pages-pick.js")
N5_ROUTES = {
    "pages-viewings.js@v3": {"/viewings", "/viewings/:id"},
    "pages-deals.js@v3": {"/deals", "/deals/:id"},
    "pages-tools3.js@v3": {"/tools/marketing", "/tools/templates", "/tools/templates/:key"},
    "pages-shares.js@v3": {"/shares", "/shares/:token"},
    "pages-xbroker.js@v3": {"/xbroker", "/xbroker/:id"},
    "pages-pick.js@v3": {"/pick/:id"},
}

# --------------------------------------------------------------------------
# Bộ chạy: n4a.DRIVER + ghi lại sao chép / mở liên kết / chia sẻ Telegram
# --------------------------------------------------------------------------


def _build_driver():
    d = n4a.DRIVER
    reps = [
        ("copyText: () => Promise.resolve(true),",
         "copyText: t => { out.copies.push(String(t)); return Promise.resolve(true); },"
         " openLink: u => { out.links.push(String(u)); }, openTelegramShare: (u, t) => { out.shares.push(String(t || u || '')); },"
         " canShareText: () => true,"),
        ("const out = { confirms: [],", "const out = { copies: [], links: [], shares: [], confirms: [],"),
        ("confirms: out.confirms.slice(),",
         "copies: out.copies.slice(), links: out.links.slice(), shares: out.shares.slice(), confirms: out.confirms.slice(),"),
        # Ô lấy qua querySelector mang sẵn giá trị trong HTML (value="…" / nội dung textarea) như trình duyệt:
        # /deals/:id của v2 so mọi ô với giá trị cũ, ô chưa gõ không được coi là rỗng.
        ("decorateKid(kids[s], s); } return kids[s]; },",
         "decorateKid(kids[s], s); kidInit(kids[s], e, s); } return kids[s]; },"),
        # Ô đã gõ ở bước trước giữ giá trị đã gõ dù phần tử con được lấy sau (v2 đọc ô lúc bấm Lưu).
        ("const node = makeNode(n); node.value = val;",
         "const node = makeNode(n); node.value = val; typedVals[n.attrs.name || n.attrs.id || want] = val;"),
        # Nội dung chèn vào phần tử con của phần tử con (v2 /xbroker/:id: [data-body] > [data-confirm-box]) cũng tính là bên trong.
        ("const n = t._n, h = String(k.innerHTML || '');",
         "const n = t._n, deep = x => String(x.innerHTML || '') + Object.keys(x.kids || {}).map(q => deep(x.kids[q])).join(''), h = deep(k);"),
        ("function kidHas(k, t) {",
         "const typedVals = {};\nfunction kidInit(k, e, s) {\n"
         "  try { const n = parseTree(dump(e)).find(x => /^(input|textarea|select)$/.test(x.tag) && String(s).split(',').some(one => matchesSimple(x.tag, x.attrs, one)));\n"
         "    const tk = n && (n.attrs.name || n.attrs.id);\n"
         "    if (n && tk in typedVals) { k.value = typedVals[tk]; return; }\n"
         "    if (n) k.value = n.tag === 'textarea' ? n.text.replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '\"').replace(/&#39;/g, \"'\").replace(/&amp;/g, '&') : (n.attrs.value || ''); } catch (err) { /* bỏ qua */ }\n"
         "}\nfunction kidHas(k, t) {"),
    ]
    for old, new in reps:
        assert d.count(old) == 1, old
        d = d.replace(old, new)
    return d


DRIVER = _build_driver()
_seq = itertools.count()
_CACHE = {}


def _exec(tmp_path, spec):
    arg = Path(tmp_path) / ("v3n5_%d.json" % next(_seq))
    arg.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
    done = subprocess.run(["node", "-e", DRIVER, str(arg)], capture_output=True, text=True, encoding="utf-8", timeout=30)
    try:
        return json.loads(done.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        return {"error": "node driver không in JSON: " + (done.stderr or done.stdout)[-3000:]}


def run(tmp_path, scripts, path, **kw):
    spec = n4a._spec(scripts, path, **kw)
    key = json.dumps(spec, sort_keys=True, ensure_ascii=False)
    res = _CACHE.get(key)
    if res is None:
        res = _CACHE[key] = _exec(tmp_path, spec)
    assert not res.get("error"), "lỗi khi chạy trang: " + res["error"][:3000]
    return res


V2_PAGES = ("pages-forms.js", "pages-lists.js", "pages-more.js", "pages-tools.js", "pages-schedule.js")


def v2_scripts():
    return n1._v2(*n1.V2_BASE, *V2_PAGES)


def v3_scripts():
    n1._need(*N5_FILES)
    return (n1._v2(*n1.V2_BASE) + [str(V3 / x) for x in ("theme.js", "ui3.js") + n4a.N4A_FILES + N5_FILES]
            + n1._v2(*V2_PAGES))


def v2(tmp_path, path, **kw):
    return run(tmp_path, v2_scripts(), path, **kw)


def v3(tmp_path, path, **kw):
    r = run(tmp_path, v3_scripts(), path, **kw)
    assert "v3-page" in r["html"], path + ": màn không do v3 dựng (không thấy khung v3-page; route rơi về v2?)"
    return r


writes, writes_to, gets = n4a.writes, n4a.writes_to, n4a.gets


def last(r):
    return r["afters"][-1] if r.get("afters") else r


def all_html(r):
    return r["html"] + "".join(a["html"] for a in r.get("afters", []))


def get_paths(r):
    return {u[1].split("?")[0] for u in r["urls"] if u[0] == "GET"}


def attr_vals(html, attr, **match):
    return [n.attrs[attr] for n in tree(html).nodes
            if attr in n.attrs and all(n.attrs.get(k.replace("_", "-")) == v for k, v in match.items())]


def vw_actions(html):
    out = {}
    for n in tree(html).nodes:
        if "data-vw" in n.attrs:
            out.setdefault(n.attrs.get("data-id"), set()).add(n.attrs["data-vw"])
    return out


# --------------------------------------------------------------------------
# Dữ liệu giả theo hình máy chủ (hình dạng lấy từ v2: pages-lists.js, pages-more.js, pages-tools.js, pages-schedule.js)
# --------------------------------------------------------------------------
NOW = int(time.time()) // 3600 * 3600
_LV = {"client_id": "c1", "client_name": "Chị Lan", "listing_ids": ["L1"], "listing_titles": ["2PN Hoàng Sa"], "notes": ""}
V_PEND = dict(_LV, id="v1", scheduled_at=NOW + 2 * 86400, status="pending", status_vi="Chờ xác nhận")
V_SCHED = dict(_LV, id="v2", scheduled_at=NOW + 86400, status="scheduled", status_vi="Đã hẹn")
V_AWAIT = dict(_LV, id="v3", scheduled_at=NOW - 86400, status="scheduled", status_vi="Đã hẹn")
V_DONE = dict(_LV, id="v4", scheduled_at=NOW - 3 * 86400, status="done", status_vi="Đã xem")
VIEWINGS = {"/api/viewings": {"viewings": [V_PEND, V_SCHED, V_DONE], "awaiting_feedback": [V_AWAIT]}}
# VIEWFUTURE 02/12: v2 hẹn sau 1 ngày, chưa tới giờ thì không có "done" (Đã xem).
VIEW_ACTS = {"v1": {"confirm", "resched", "decline"}, "v2": {"resched", "cancel"}, "v3": {"done", "noshow"}}
VIEW_TABS = [{"click": '@[data-tab="pending"]'}, {"click": '@[data-tab="past"]'}, {"click": '@[data-tab="upcoming"]'}]

DEAL1 = {"id": "d1", "client_name": "Chị Lan", "listing_title": "2PN Hoàng Sa", "closed_at": NOW - 86400,
         "commission_vnd": 14_000_000, "notes": "", "can_edit": True, "paid": False}
DEAL2 = dict(DEAL1, id="d2", client_name="Anh Minh", commission_vnd=8_000_000)
DEALS = {"/api/deals": {"month": "2026-11", "month_total": 22_000_000, "fee_paid_vnd": None, "fee_owed_vnd": None,
                        "closed": [DEAL1], "negotiating": [DEAL2]}}
DEALS_LOCKED = {"/api/deals": dict(DEALS["/api/deals"], closed=[dict(DEAL1, can_edit=False, paid=True)])}
DEALS_EMPTY = {"/api/deals": dict(DEALS["/api/deals"], closed=[], negotiating=[], month_total=0)}

SHARE_A = {"token": "tokA", "title": "2PN Hoàng Sa", "client_name": "Chị Lan", "listing_count": 2, "view_count": 3,
           "booking_count": 1, "created_at": NOW - 86400, "expires_at": NOW + 6 * 86400, "cancelled": False, "expired": False}
SHARES = {"/api/shares": {"shares": [SHARE_A, dict(SHARE_A, token="tokB", cancelled=True)]},
          "/api/share-bookings": {"items": []}}

XB_REQ = {"id": "x1", "x2": True, "bedrooms": 2, "district": "Sơn Trà", "budget_max": 15_000_000, "urgency": "urgent",
          "days_left": 3, "my_count": 0, "match_count": 2, "proposed_total": 1, "cap": 15}
XBROKER = {"/api/xbroker": {"requests": [XB_REQ, dict(XB_REQ, id="x2", my_count=1, urgency="normal")],
                            "trial": {"allowed": True, "remaining": -1}}}
PROPOSE = {"/api/propose/x1": {"x2": True, "x2_info": {"days_left": 3, "proposed_total": 1, "cap": 15},
                               "request": {"open": True, "requirements": {"bedrooms": 2, "district": "Sơn Trà"}},
                               "listings": [{"id": "L1", "title_plain": "2PN Hoàng Sa", "price_vnd": 17_500_000, "bedrooms": 2,
                                             "district": "Sơn Trà"},
                                            {"id": "L2", "title_plain": "1PN Mỹ Khê", "price_vnd": 9_000_000, "bedrooms": 1,
                                             "district": "Sơn Trà"}],
                               "max_listings": 3, "already_submitted": []},
           "POST /api/propose/x1": {"ok": True, "submitted_count": 1}}
PROPOSE_STEPS = [{"click": '@[data-pick="L1"]'}, PRESS, {"click": '@[data-av="L1"][data-ans="available"]'}, PRESS]

TEMPLATES = {"/api/templates": {"items": [
    {"key": "b1", "title": "Gửi căn", "name": "Gửi căn", "content": "Gửi {client_name}", "filled": "Gửi chị Lan",
     "builtin": True, "langs": ["vi"], "lang": "vi"},
    {"key": "t5", "title": "Nhắc xem", "name": "Nhắc xem", "content": "Chào {client_name}", "filled": "Chào chị Lan",
     "builtin": False, "langs": ["vi"], "lang": "vi"}]}}
POSTS = {"/api/posts": {"items": [
    {"listing_id": "L1", "title": "2PN Hoàng Sa", "price_vnd": 17_500_000, "district": "Sơn Trà", "cover": "",
     "status": "submitted", "langs": ["vi"], "vi_text": "Cho thuê 2PN Hoàng Sa"},
    {"listing_id": "L2", "title": "1PN Mỹ Khê", "price_vnd": 9_000_000, "district": "Sơn Trà", "cover": "",
     "status": "submitted", "langs": [], "vi_text": ""}]}}

S1, S2 = NOW + 2 * 86400, NOW + 2 * 86400 + 3600
PICK_TEXTS = {"/api/renter/schedule-texts/vi": {"texts": {
    "pick_confirm": "Chốt giờ {date}", "pick_decline": "Nhờ khách chọn lại", "pick_decline_confirm": "Nhờ khách chọn lại giờ khác?",
    "pick_closed": "Yêu cầu đã đóng", "pick_empty": "Không còn khung giờ trống", "pick_subtitle": "Chọn một giờ",
    "pick_homes_section": "Căn khách chọn", "schedule_error": "Chưa tải được lịch", "pick_retry": "Thử lại",
    "pick_not_found": "Không tìm thấy yêu cầu"}}}
PICK_DATA = {"title": "Chị Lan · 2PN", "status": "open",
             "homes": [{"listing_id": "L1", "title": "2PN Hoàng Sa", "price_vnd": 17_500_000}],
             "slots": [{"slot_at": S1, "state": "free"}, {"slot_at": S2, "state": "free"}]}
PICK = n4a.merged(PICK_TEXTS, {"/api/renter-viewing/rr1": PICK_DATA,
                               "POST /api/renter-viewing/rr1/confirm": {"ok": True}})

# (đường dẫn, trả lời có dữ liệu) cho các kiểm chung
SCREENS = {
    "/viewings": VIEWINGS, "/deals": DEALS, "/deals/d1": DEALS, "/tools/marketing": POSTS,
    "/tools/templates": TEMPLATES, "/tools/templates/t5": TEMPLATES, "/shares": SHARES, "/xbroker": XBROKER,
    "/xbroker/x1": PROPOSE, "/pick/rr1": PICK,
}
PATHS = list(SCREENS)


# ==========================================================================
# 0. Bộ chạy trên v2 thật (xanh từ đầu)
# ==========================================================================
@needs_node
def test_harness_v2_viewings_actions_per_kind(tmp_path):
    r = v2(tmp_path, "/viewings", replies=VIEWINGS)
    acts = vw_actions(r["html"])
    assert {k: v for k, v in acts.items() if k in VIEW_ACTS} == VIEW_ACTS and "v4" not in acts
    assert go_nodes(r["html"], "/viewings/new") and r["buttons"] == {}


@needs_node
def test_harness_v2_viewings_cancel_and_noshow_writes(tmp_path):
    rc = v2(tmp_path, "/viewings", replies=VIEWINGS, steps=[{"click": '@[data-vw="cancel"][data-id="v2"]'}])
    w = writes_to(rc, "POST", "/api/viewing/v2/cancel")
    assert w and w[0][2] == {} and w[0][3] and rc["afters"][-1]["confirms"][0].startswith("Hủy lịch xem này?")
    rn = v2(tmp_path, "/viewings", replies=VIEWINGS, steps=[{"click": '@[data-vw="noshow"][data-id="v3"]'}])
    assert writes_to(rn, "POST", "/api/viewing/v3/cancel")[0][2] == {"no_show": True}


@needs_node
def test_harness_v2_deals_rows_and_detail_put_only_changed(tmp_path):
    r = v2(tmp_path, "/deals", replies=DEALS)
    assert go_nodes(r["html"], "/deals/d1") and go_nodes(r["html"], "/deals/d2") and go_nodes(r["html"], "/deals/new")
    d = v2(tmp_path, "/deals/d1", replies=DEALS, steps=[{"type": ["notes", "Khách cọc 2 tháng"]}, PRESS])
    assert d["buttons0"]["main"]["text"] == "Lưu thay đổi"
    w = writes_to(d, "PUT", "/api/deal/d1")
    assert w, ([(a["hit"], a["toasts"]) for a in d["afters"]], d["urls"], d.get("clickErrors"))
    assert w[0][2] == {"notes": "Khách cọc 2 tháng"}


@needs_node
def test_harness_v2_shares_buttons_open_and_cancel(tmp_path):
    r = v2(tmp_path, "/shares", replies=SHARES, steps=[{"click": '@[data-share="open"][data-token="tokA"]'}])
    assert set(attr_vals(r["html"], "data-share", data_token="tokA")) == {"open", "copy", "cancel"}
    assert not attr_vals(r["html"], "data-share", data_token="tokB")
    assert r["afters"][-1]["links"] == ["/s/tokA"]


@needs_node
def test_harness_v2_xbroker_rows_and_propose_x2_flow(tmp_path):
    r = v2(tmp_path, "/xbroker", replies=XBROKER)
    assert go_nodes(r["html"], "/xbroker/x1") and go_nodes(r["html"], "/xbroker/x2")
    p = v2(tmp_path, "/xbroker/x1", replies=PROPOSE, steps=PROPOSE_STEPS)
    assert writes_to(p, "POST", "/api/propose/x1"), (p["afters"][2]["hit"], p["afters"][1]["html"][-1800:], p.get("clickErrors"))
    assert p["afters"][0]["buttons"].get("main", {}).get("text") == "Gửi 1 căn đề xuất", (
        p["buttons0"], [(a["hit"], a["buttons"], a["toasts"]) for a in p["afters"]], p.get("clickErrors"), p["html"][:2500])
    assert writes_to(p, "POST", "/api/propose/x1")[0][2] == {"listing_ids": ["L1"], "availability": {"L1": "available"}}


@needs_node
def test_harness_v2_tools_marketing_and_templates(tmp_path):
    t = v2(tmp_path, "/tools", replies=TEMPLATES)
    assert go_nodes(t["html"], "/tools/templates") and go_nodes(t["html"], "/tools/marketing")
    m = v2(tmp_path, "/tools/marketing", replies=POSTS, steps=[{"click": '@[data-copy="L1"]'}])
    assert attr_vals(m["html"], "data-copy") == ["L1"] and m["afters"][-1]["copies"] == ["Cho thuê 2PN Hoàng Sa"]
    tl = v2(tmp_path, "/tools/templates", replies=TEMPLATES, steps=[{"click": '@[data-copy="t5"]'}])
    assert set(attr_vals(tl["html"], "data-open")) == {"b1", "t5"} and tl["afters"][-1]["copies"] == ["Chào chị Lan"]
    dt = v2(tmp_path, "/tools/templates/t5", replies=TEMPLATES)
    assert n2.bottom(dt["buttons0"]) == ("Sao chép tin", "Gửi qua Telegram") and "data-delete" in dt["html"]


@needs_node
def test_harness_v2_pick_confirm_and_decline(tmp_path):
    r = v2(tmp_path, "/pick/rr1", replies=PICK, steps=[PRESS])
    assert r["buttons0"]["main"]["text"].startswith("Chốt giờ") and r["buttons0"]["secondary"]["text"] == "Nhờ khách chọn lại"
    body = writes_to(r, "POST", "/api/renter-viewing/rr1/confirm")[0][2]
    assert body["slot_at"] == S1 and body["listing_ids"] == ["L1"]
    d = v2(tmp_path, "/pick/rr1", replies=PICK, steps=[{"press": "secondary"}])
    assert d["afters"][-1]["confirms"] == ["Nhờ khách chọn lại giờ khác?"]
    assert writes_to(d, "POST", "/api/renter-viewing/rr1/decline")


# ==========================================================================
# 1. Tệp, thứ tự nạp, cổng tĩnh, route
# ==========================================================================
def test_n5_files_exist():
    n1._need(*N5_FILES)


def test_index_loads_n5_after_n4_forms_and_before_v2_pages():
    index, srcs = n1._index_scripts()
    v2_pages = [i for i, s in enumerate(srcs) if re.match(r"/static/v2/pages-[\w-]+\.js$", s)]
    after = max(srcs.index("/static/v3/pages-forms-more.js"), srcs.index("/static/v3/pages-forms-tools.js"))
    for name in N5_FILES:
        src = "/static/v3/" + name
        assert src in srcs, "index.html v3 chưa nạp " + src
        at = srcs.index(src)
        assert after < at < min(v2_pages), name + " phải nạp sau pages-forms-more/tools và trước mọi pages-*.js v2"
    broker_only = re.search(r"BROKER_ONLY\s*=\s*\[([^\]]*)\]", index).group(1)
    for name in N5_FILES:
        assert "'" + name[:-3] + "'" in broker_only, name + " phải có trong BROKER_ONLY"


def test_renter_paths_no_longer_match_pick():
    index, _ = n1._index_scripts()
    js = re.search(r"RENTER_PATHS\s*=\s*/(.+?)/;", index).group(1)
    rx = re.compile(js)
    assert not rx.match("/pick/rr1"), "màn /pick là của môi giới: bỏ 'pick' khỏi RENTER_PATHS (nếu không ui3/pages-pick bị bỏ)"
    for p in ("/me", "/offers/x", "/schedule/x", "/booked"):
        assert rx.match(p), "đừng đổi các đường của khách: " + p


def test_viewing_card_layout_time_date_and_name_split():
    """Thẻ lịch xem: giờ và ngày là hai dòng (khối), cột trái rộng cố định; tên khách tách khỏi dòng phụ."""
    js = (V3 / "pages-viewings.js").read_text(encoding="utf-8")
    css = (V3 / "v3.css").read_text(encoding="utf-8")
    assert '<span class="v3-vw__tm v3-num">' in js and "<small>" in js
    assert re.search(r"\.v3-vw__tm\{[^}]*display:block[^}]*width:\d+px", css)
    assert re.search(r"\.v3-vw__tm small\{[^}]*display:block", css)
    assert '<b class="v3-vw__who">' in js and '<span class="v3-vw__sub">' in js
    assert re.search(r"\.v3-vw__who\{[^}]*display:block[^}]*text-overflow:ellipsis", css)
    assert re.search(r"\.v3-vw__sub\{[^}]*display:block", css)


def test_static_gate_on_n5_sources():
    n1._need(*N5_FILES)
    bad = {}
    for name in N5_FILES:
        src = (V3 / name).read_text(encoding="utf-8")
        v = n1._v3_gate_violations(name, src) + ["gán lại " + x for x in n1._overrides(src)]
        if v:
            bad[name] = v
    assert not bad, bad


@needs_node
def test_v3_registers_n5_routes_only(tmp_path):
    r = run(tmp_path, v3_scripts(), None)
    got = {}
    for f, p in r["routes"]:
        if f in N5_ROUTES:
            got.setdefault(f, set()).add(p)
    assert got == N5_ROUTES


@needs_node
@pytest.mark.parametrize("path,form_field,main", [
    ("/deals/new?client_id=c1", "commission_amount", "Lưu giao dịch"),
    ("/viewings/new?client_id=c1&listing_id=L1", "time", "Đặt lịch xem"),
    ("/tools/templates/new", "content", "Lưu mẫu"),
])
def test_n4_forms_still_win_over_n5_id_routes(tmp_path, path, form_field, main):
    r = v3(tmp_path, path, replies=n4a.merged(n4a.R6, n4a.R7, n4a.R9))
    assert re.search(r'name="%s"' % form_field, r["html"]), path + ": route :id/:key của N5 nuốt form N4"
    assert r["buttons0"]["main"]["text"] == main and "data-delete" not in r["html"]


# ==========================================================================
# 2. Chung cho 11 màn: khung, liên kết, bốn trạng thái, API như v2
# ==========================================================================
@needs_node
@pytest.mark.parametrize("path", PATHS)
def test_data_state_frame_links_and_same_gets_as_v2(tmp_path, path):
    r = v3(tmp_path, path, replies=SCREENS[path])
    html = r["html"]
    assert not is_loading(html) and not has_retry(html) and not FAB.search(html)
    assert_v3_links(html, path)
    assert not r.get("clickErrors") and not r.get("mutated")
    r2 = v2(tmp_path, path, replies=SCREENS[path])
    v3_gets, v2_gets = get_paths(r), get_paths(r2)
    if path == "/xbroker":
        assert "/api/xbroker/mine" in v3_gets
        v3_gets = v3_gets - {"/api/xbroker/mine"}
    assert v3_gets and v3_gets <= v2_gets, "GET khác v2: %s" % (v3_gets - v2_gets)


@needs_node
@pytest.mark.parametrize("path", PATHS)
def test_loading_state(tmp_path, path):
    r = v3(tmp_path, path, mode="delay")
    assert r["calls"] and is_loading(r["html"]) and not has_retry(r["html"])


@needs_node
@pytest.mark.parametrize("path", PATHS)
def test_network_error_state(tmp_path, path):
    html = v3(tmp_path, path, mode="network")["html"]
    if path.startswith("/pick/"):
        assert "data-retry" in html, "/pick lỗi mạng phải có nút thử lại (data-retry) như v2"
    else:
        assert "Thử lại" in html and 'role="alert"' in html


@needs_node
@pytest.mark.parametrize("path", PATHS)
def test_expired_session_state(tmp_path, path):
    r = v3(tmp_path, path, mode="401")
    assert not has_retry(r["html"]) and re.search(r"mở lại", r["html"], re.I) and not is_loading(r["html"])
    assert not (r["buttons"] or {}).get("main"), "hết phiên thì không có nút đáy chính"


@needs_node
@pytest.mark.parametrize("path,replies", [
    ("/deals/d9", DEALS), ("/xbroker/x9", {"/api/propose/x9": {"__status": 404, "__body": {"error": "not_found"}}}),
    ("/tools/templates/zz", TEMPLATES),
])
def test_not_found(tmp_path, path, replies):
    r = v3(tmp_path, path, replies=replies)
    assert "Không tìm thấy" in text_of(r["html"]) and not (r["buttons"] or {}).get("main")


@needs_node
@pytest.mark.parametrize("path,replies,text,link", [
    ("/viewings", {"/api/viewings": {"viewings": [], "awaiting_feedback": []}}, r"Chưa có lịch xem", "/viewings/new"),
    ("/deals", DEALS_EMPTY, r"Chưa có giao dịch", "/deals/new"),
    ("/shares", {"/api/shares": {"shares": []}, "/api/share-bookings": {"items": []}}, r"Chưa chia sẻ", None),
    ("/xbroker", {"/api/xbroker": {"requests": [], "trial": {"allowed": True, "remaining": -1}},
                  "/api/xbroker/mine": {"requests": []}}, r"Chưa gửi yêu cầu nào", None),
    ("/tools/marketing", {"/api/posts": {"items": []}}, r"Chưa có căn nào để lên bài", None),
])
def test_empty_states(tmp_path, path, replies, text, link):
    r = v3(tmp_path, path, replies=replies)
    assert re.search(text, text_of(r["html"])), path + " rỗng thiếu câu: " + text
    assert not has_retry(r["html"]) and not is_loading(r["html"])
    if link:
        assert go_nodes(r["html"], link), path + " rỗng thiếu lối " + link


# ==========================================================================
# 3. /viewings (L1)
# ==========================================================================
@needs_node
def test_viewings_rows_tabs_and_actions_match_v2(tmp_path):
    r = v3(tmp_path, "/viewings", replies=VIEWINGS, steps=VIEW_TABS)
    assert all(a["hit"] for a in r["afters"]), "thiếu tab data-tab=upcoming|pending|past"
    html = all_html(r)
    assert set(attr_vals(html, "data-viewing")) >= {"v1", "v2", "v3"}
    assert not vw_actions(html), "QA1 (Khanh 23/11): dòng buổi xem gọn, không nút; bộ nút nằm ở màn chi tiết"
    assert go_nodes(html, "/viewings/v1") and go_nodes(html, "/viewings/v2")
    assert "v1" in attr_vals(r["afters"][0]["html"], "data-viewing"), "tab Chờ chốt phải có buổi chờ xác nhận"


@needs_node
@pytest.mark.parametrize("vid", ["v1", "v2", "v3"])
def test_viewing_detail_buttons_match_v2(tmp_path, vid):
    r = v3(tmp_path, "/viewings/" + vid, replies=VIEWINGS)
    acts = vw_actions(all_html(r))
    assert acts.get(vid) == VIEW_ACTS[vid], acts


@needs_node
def test_viewings_has_new_link_and_no_bottom_button(tmp_path):
    r = v3(tmp_path, "/viewings", replies=VIEWINGS)
    assert go_nodes(r["html"], "/viewings/new") and r["buttons"] == {}


@needs_node
@pytest.mark.parametrize("vid,act,tab,body,ask,toast", [
    ("v2", "cancel", "upcoming", {}, "Hủy lịch xem này?", "Đã hủy lịch xem"),
    ("v1", "decline", "pending", {}, "Từ chối lịch xem này?", "Đã từ chối lịch xem"),
    ("v1", "confirm", "pending", {}, None, "Đã xác nhận lịch xem"),
    ("v3", "noshow", "past", {"no_show": True}, "Ghi khách không đến?", "Đã ghi khách không đến"),
])
def test_viewings_actions_write_like_v2(tmp_path, vid, act, tab, body, ask, toast):
    steps = [{"click": '@[data-vw="%s"][data-id="%s"]' % (act, vid)}]
    r = v3(tmp_path, "/viewings/" + vid, replies=VIEWINGS, steps=steps)
    end = "confirm" if act == "confirm" else ("cancel" if act in ("cancel", "noshow") else act)
    w = writes_to(r, "POST", "/api/viewing/%s/%s" % (vid, end))
    assert w and w[0][2] == body and w[0][3], "lệnh ghi phải như v2 (thân + Idempotency-Key)"
    if ask:
        assert r["afters"][-1]["confirms"] and r["afters"][-1]["confirms"][0].startswith(ask)
    assert any(toast in t for t in r["afters"][-1]["toasts"])


@needs_node
@pytest.mark.parametrize("extra,expect", [
    ({"preferred_band": "morning", "band_hours": []}, {"resched", "decline"}),
    ({}, {"confirm", "resched", "decline"}),
])
def test_viewings_pending_with_preferred_band_never_shows_done_or_cancel(tmp_path, extra, expect):
    """Lịch pending có preferred_band mà band_hours rỗng: chỉ Đổi giờ + Từ chối (không Xác nhận / Đã xem / Hủy lịch).
    Luật bot (broker_clients/feat_viewings.py): pending không bao giờ có Đã xem hay Hủy lịch. v2 pages-lists.js:294-300
    có lỗi else-chain rơi sang bộ nút 'đã hẹn' đúng ca này; v3 phải làm đúng. Ca đối chứng: không preferred_band
    thì Xác nhận / Đổi giờ / Từ chối."""
    vp = dict(V_PEND, **extra)
    replies = {"/api/viewings": {"viewings": [vp], "awaiting_feedback": []}}
    r = v3(tmp_path, "/viewings/v1", replies=replies)
    acts = vw_actions(all_html(r))
    assert acts.get("v1") == expect, acts


# ==========================================================================
# 4. /deals, /deals/:id (L2, L3)
# ==========================================================================
@needs_node
def test_deals_rows_and_new_link(tmp_path):
    r = v3(tmp_path, "/deals", replies=DEALS)
    html = r["html"]
    for did, name in (("d1", "Chị Lan"), ("d2", "Anh Minh")):
        rows = go_nodes(html, "/deals/" + did)
        assert rows and name in rows[0].text, "dòng deal phải dẫn /deals/%s và có tên khách" % did
    assert "14tr" in text_of(html).replace(" ", "") and go_nodes(html, "/deals/new") and r["buttons"] == {}


@needs_node
def test_deal_detail_fields_and_put_only_changed(tmp_path):
    r = v3(tmp_path, "/deals/d1", replies=DEALS, steps=[{"type": ["notes", "Khách cọc 2 tháng"]}, PRESS])
    for f in ("commission_amount", "closed_date", "notes"):
        assert 'name="%s"' % f in r["html"]
    assert r["buttons0"]["main"]["text"] == "Lưu thay đổi"
    assert writes_to(r, "PUT", "/api/deal/d1")[0][2] == {"notes": "Khách cọc 2 tháng"}


@needs_node
def test_deal_detail_unchanged_save_does_not_write(tmp_path):
    r = v3(tmp_path, "/deals/d1", replies=DEALS, steps=[PRESS])
    assert not writes_to(r, "PUT", "/api/deal/d1")
    assert any("Chưa có thay đổi" in t for t in r["afters"][-1]["toasts"])


@needs_node
def test_deal_detail_delete_confirms_then_cancels(tmp_path):
    r = v3(tmp_path, "/deals/d1", replies=DEALS, steps=[{"click": "@[data-delete]"}])
    assert r["afters"][-1]["confirms"][0].startswith("Xóa giao dịch này?")
    assert writes_to(r, "POST", "/api/deal/d1/cancel")


@needs_node
def test_deal_detail_locked_has_no_save_or_delete(tmp_path):
    r = v3(tmp_path, "/deals/d1", replies=DEALS_LOCKED)
    assert not (r["buttons"] or {}).get("main") and "data-delete" not in r["html"]
    assert "không thể sửa" in text_of(r["html"])


# ==========================================================================
# 5. /shares (L4)
# ==========================================================================
@needs_node
def test_shares_buttons_only_on_live_pages(tmp_path):
    assert not attr_vals(v3(tmp_path, "/shares", replies=SHARES)["html"], "data-share"), "dòng danh sách không nút"
    html = v3(tmp_path, "/shares/tokA", replies=SHARES)["html"]
    assert set(attr_vals(html, "data-share", data_token="tokA")) == {"open", "copy", "cancel"}
    assert not attr_vals(v3(tmp_path, "/shares/tokB", replies=SHARES)["html"], "data-share")
    assert "Chị Lan" in text_of(html)


@needs_node
def test_shares_open_uses_platform_link(tmp_path):
    r = v3(tmp_path, "/shares/tokA", replies=SHARES, steps=[{"click": '@[data-share="open"][data-token="tokA"]'}])
    assert r["afters"][-1]["links"] == ["/s/tokA?own=1"]   # H7: own opens are not counted


@needs_node
def test_shares_cancel_confirms_then_writes(tmp_path):
    r = v3(tmp_path, "/shares/tokA", replies=SHARES, steps=[{"click": '@[data-share="cancel"][data-token="tokA"]'}])
    assert r["afters"][-1]["confirms"][0].startswith("Hủy trang giới thiệu căn này?")
    w = writes_to(r, "POST", "/api/share/tokA/cancel")
    assert w and w[0][3]


# ==========================================================================
# 6. /xbroker, /xbroker/:id (L5, L6)
# ==========================================================================
@needs_node
def test_xbroker_rows_link_to_propose(tmp_path):
    r = v3(tmp_path, "/xbroker", replies=dict(XBROKER, **{"/api/xbroker/mine": {"requests": []}}))
    assert go_nodes(r["html"], "/xbroker/x1") and go_nodes(r["html"], "/xbroker/x2") and r["buttons"] == {}


@needs_node
def test_xbroker_trial_over_links_upgrade(tmp_path):
    rep = {"/api/xbroker": dict(XBROKER["/api/xbroker"], trial={"allowed": False, "remaining": 0, "required_tier": "premium"}),
           "/api/xbroker/mine": {"requests": []}}
    assert go_nodes(v3(tmp_path, "/xbroker", replies=rep)["html"], "/profile/upgrade")


@needs_node
def test_propose_x2_pick_confirm_available_then_send(tmp_path):
    r = v3(tmp_path, "/xbroker/x1", replies=PROPOSE, steps=PROPOSE_STEPS)
    assert set(attr_vals(r["html"], "data-pick")) >= {"L1", "L2"}
    assert not (r["buttons0"] or {}).get("main"), "chưa chọn căn thì chưa có nút gửi (như v2)"
    assert r["afters"][0]["buttons"]["main"]["text"] == "Gửi 1 căn đề xuất"
    assert r["afters"][1]["buttons"]["main"]["text"] == "Gửi đề xuất"
    assert writes_to(r, "POST", "/api/propose/x1")[0][2] == {"listing_ids": ["L1"], "availability": {"L1": "available"}}


@needs_node
def test_propose_respects_max_listings(tmp_path):
    rep = n4a.with_reply(PROPOSE, "/api/propose/x1", dict(PROPOSE["/api/propose/x1"], max_listings=1))
    r = v3(tmp_path, "/xbroker/x1", replies=rep, steps=[{"click": '@[data-pick="L1"]'}, {"click": '@[data-pick="L2"]'}])
    assert r["afters"][-1]["buttons"]["main"]["text"] == "Gửi 1 căn đề xuất"
    assert any("tối đa 1 căn" in t for t in r["afters"][-1]["toasts"])


# ==========================================================================
# 7. /tools, /tools/marketing, /tools/templates, /tools/templates/:key (L7–L10)
# ==========================================================================
@needs_node
def test_tools_rows(tmp_path):
    """TOOLSREGROUP 23/11: trang /tools đã bỏ; dòng nó từng có sống ở /clients và /listings (xem test_v3_tools_regroup.py)."""
    r = v3(tmp_path, "/tools/templates", replies=TEMPLATES)
    assert go_nodes(r["html"], "/tools/templates/new") and r["buttons"] == {}


@needs_node
def test_marketing_post_link_and_copy(tmp_path):
    r = v3(tmp_path, "/tools/marketing", replies=POSTS, steps=[{"click": '@[data-copy="L1"]'}])
    assert go_nodes(r["html"], "/listings/L1/post") and attr_vals(r["html"], "data-copy") == ["L1"]
    assert r["afters"][-1]["copies"] == ["Cho thuê 2PN Hoàng Sa"]
    assert any("Đã sao chép" in t for t in r["afters"][-1]["toasts"])


@needs_node
def test_templates_list_rows_copy_and_new(tmp_path):
    r = v3(tmp_path, "/tools/templates", replies=TEMPLATES, steps=[{"click": '@[data-copy="t5"]'}])
    assert set(attr_vals(r["html"], "data-open")) == {"b1", "t5"} and set(attr_vals(r["html"], "data-copy")) == {"b1", "t5"}
    assert r["afters"][-1]["copies"] == ["Chào chị Lan"] and go_nodes(r["html"], "/tools/templates/new")


@needs_node
def test_templates_list_opens_detail_and_keeps_context_query(tmp_path):
    path = "/tools/templates?client_id=c1&listing_id=L1"
    r3 = v3(tmp_path, path, replies=TEMPLATES, steps=[{"click": '@[data-open="b1"]'}])
    r2 = v2(tmp_path, path, replies=TEMPLATES)
    assert gets(r3, "/api/templates")[0] == gets(r2, "/api/templates")[0]
    assert any(str(p).startswith("/tools/templates/b1") for p in r3["afters"][-1]["pushes"])


@needs_node
def test_template_detail_buttons_copy_and_share(tmp_path):
    r = v3(tmp_path, "/tools/templates/t5", replies=TEMPLATES, steps=[PRESS, {"press": "secondary"}])
    assert "data-text" in r["html"] and n2.bottom(r["buttons0"]) == ("Sao chép tin", "Gửi qua Telegram")
    assert len(r["afters"][0]["copies"]) == 1 and len(r["afters"][1]["shares"]) == 1


@needs_node
def test_template_detail_delete_only_for_own_template(tmp_path):
    assert "data-delete" not in v3(tmp_path, "/tools/templates/b1", replies=TEMPLATES)["html"]
    r = v3(tmp_path, "/tools/templates/t5", replies=TEMPLATES, steps=[{"click": "@[data-delete]"}])
    assert r["afters"][-1]["confirms"][0].startswith("Xóa mẫu này?")
    assert writes_to(r, "POST", "/api/template/t5/delete")


# ==========================================================================
# 8. /pick/:id (L11)
# ==========================================================================
@needs_node
def test_pick_default_first_free_slot_and_confirm(tmp_path):
    r = v3(tmp_path, "/pick/rr1", replies=PICK, steps=[PRESS])
    assert set(attr_vals(r["html"], "data-slot")) >= {str(S1), str(S2)}
    assert r["buttons0"]["main"]["text"].startswith("Chốt giờ")
    body = writes_to(r, "POST", "/api/renter-viewing/rr1/confirm")[0][2]
    assert body["slot_at"] == S1 and body["listing_ids"] == ["L1"]


@needs_node
def test_pick_other_slot_then_confirm(tmp_path):
    r = v3(tmp_path, "/pick/rr1", replies=PICK, steps=[{"click": '@[data-slot="%d"]' % S2}, PRESS])
    assert writes_to(r, "POST", "/api/renter-viewing/rr1/confirm")[0][2]["slot_at"] == S2


@needs_node
def test_pick_decline_asks_then_writes(tmp_path):
    r = v3(tmp_path, "/pick/rr1", replies=PICK, steps=[{"press": "secondary"}])
    assert r["buttons0"]["secondary"]["text"] == "Nhờ khách chọn lại"
    assert r["afters"][-1]["confirms"] == ["Nhờ khách chọn lại giờ khác?"]
    assert writes_to(r, "POST", "/api/renter-viewing/rr1/decline")


@needs_node
def test_pick_closed_request_has_no_confirm(tmp_path):
    rep = n4a.with_reply(PICK, "/api/renter-viewing/rr1", dict(PICK_DATA, status="closed"))
    r = v3(tmp_path, "/pick/rr1", replies=rep)
    assert "Yêu cầu đã đóng" in text_of(r["html"]) and not (r["buttons"] or {}).get("main")


# ==========================================================================
# 9. Các câu / lối "như v2" mà test v3 ở trên đòi: kiểm trên v2 thật (xanh từ đầu)
# ==========================================================================
@needs_node
def test_harness_v2_texts_the_v3_tests_rely_on(tmp_path):
    for path, replies, text in [
        ("/viewings", {"/api/viewings": {"viewings": [], "awaiting_feedback": []}}, "Chưa có lịch xem"),
        ("/deals", DEALS_EMPTY, "Chưa có giao dịch"),
        ("/shares", {"/api/shares": {"shares": []}, "/api/share-bookings": {"items": []}}, "Chưa chia sẻ"),
        ("/xbroker", {"/api/xbroker": {"requests": [], "trial": {"allowed": True, "remaining": -1}}}, "Chưa có yêu cầu"),
        ("/tools/marketing", {"/api/posts": {"items": []}}, "Chưa có căn nào để lên bài"),
        ("/deals/d9", DEALS, "Không tìm thấy"),
        ("/tools/templates/zz", TEMPLATES, "Không tìm thấy"),
        ("/xbroker/x9", {"/api/propose/x9": {"__status": 404, "__body": {"error": "not_found"}}}, "Không tìm thấy"),
        ("/deals/d1", DEALS_LOCKED, "không sửa"),
        ("/pick/rr1", n4a.with_reply(PICK, "/api/renter-viewing/rr1", dict(PICK_DATA, status="closed")), "Yêu cầu đã đóng"),
    ]:
        assert text in text_of(v2(tmp_path, path, replies=replies)["html"]), (path, text)
    tl = v2(tmp_path, "/tools/templates", replies=TEMPLATES, steps=[{"click": '@[data-open="b1"]'}])
    assert go_nodes(tl["html"], "/tools/templates/new")
    assert any(str(p).startswith("/tools/templates/b1") for p in tl["afters"][-1]["pushes"]), tl["afters"][-1]["pushes"]
    rep = n4a.with_reply(PROPOSE, "/api/propose/x1", dict(PROPOSE["/api/propose/x1"], max_listings=1))
    mx = v2(tmp_path, "/xbroker/x1", replies=rep, steps=[{"click": '@[data-pick="L1"]'}, {"click": '@[data-pick="L2"]'}])
    assert any("tối đa 1 căn" in t for t in mx["afters"][-1]["toasts"]), mx["afters"][-1]["toasts"]
    dl = v2(tmp_path, "/deals/d1", replies=DEALS, steps=[{"click": "@[data-delete]"}])
    assert dl["afters"][-1]["confirms"][0].startswith("Xóa deal này?") and writes_to(dl, "POST", "/api/deal/d1/cancel")
    td = v2(tmp_path, "/tools/templates/t5", replies=TEMPLATES, steps=[{"click": "@[data-delete]"}])
    assert td["afters"][-1]["confirms"][0].startswith("Xóa mẫu này?") and writes_to(td, "POST", "/api/template/t5/delete")


# ==========================================================================
# 10. Sửa theo mẫu sau khi Khanh duyệt ảnh 35 / 38 / 45 (UI v3 N5-fix)
# ==========================================================================
def _css_rule(css, selector):
    m = re.search(re.escape(selector) + r"\s*\{([^}]*)\}", css)
    return m.group(1) if m else ""


def test_n5fix_template_block_has_inner_padding_and_plain_status():
    css = (V3 / "v3.css").read_text(encoding="utf-8")
    js = (V3 / "pages-tools3.js").read_text(encoding="utf-8")
    pad = re.search(r"padding:\s*(\d+)px\s+(\d+)px", _css_rule(css, ".v3-tt"))
    assert pad and int(pad.group(1)) > 0 and int(pad.group(2)) > 0, "khối tin phải có lề trong theo mẫu"
    st = _css_rule(css, ".v3-tt__st") + _css_rule(css, ".v3-tt__st--todo")
    assert "background" not in st and "var(--b-open)" not in st
    # nhãn trạng thái không còn là viên pill xanh lá (tn-s-open) nằm trong khối tin
    assert "v3-tt__st\">' + esc(T('Sẵn sàng gửi'))" in js and "'open', 'check') + '<span class=\"tn-hint v3-mkl\">" not in js
    assert "'<div data-blanks class=\"v3-tt__bl\"></div></div>'" not in js, "ô trạng thái phải nằm ngoài khối tin"


def test_n5fix_viewing_three_buttons_three_classes():
    js = (V3 / "pages-viewings.js").read_text(encoding="utf-8")
    css = (V3 / "v3.css").read_text(encoding="utf-8")
    for act, cls in (("confirm", "primary"), ("done", "primary"), ("resched", "soft"), ("cancel", "danger"), ("decline", "danger")):
        assert re.search(act + r"\s*:\s*'" + cls + "'", js), (act, cls)
    rules = {c: _css_rule(css, ".v3-vw__act .v3-vw__btn--" + c) for c in ("primary", "soft", "danger")}
    assert all(rules.values()) and len(set(rules.values())) == 3
    assert "var(--b-primary)" in rules["primary"] and "var(--b-urgent)" in rules["danger"]
    assert "background:transparent" in rules["danger"]


def test_n5fix_pick_slots_are_v3_chips_without_own_grey():
    js = (V3 / "pages-pick.js").read_text(encoding="utf-8")
    css = (V3 / "v3.css").read_text(encoding="utf-8")
    assert "schedule-slot v3-chip v3-slot" in js
    slot = _css_rule(css, ".v3-slot") + _css_rule(css, ".v3-slot.is-on,.v3-slot[aria-pressed=\"true\"]") + _css_rule(css, ".v3-slot:disabled")
    assert "var(--b-surface-2)" in slot and "var(--b-primary)" in slot
    assert "#" not in slot and "gray" not in slot and "grey" not in slot
