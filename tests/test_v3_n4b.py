"""UI v3 nhóm N4 lượt B (23/11/2026): test chấp nhận, viết ĐỎ trước khi có code.

Đặc tả: docs/design/v3-n4-spec-2026-11-23.md mục F1/F2/F3; mục "QUYẾT ĐỊNH CỦA KHANH" cuối tệp được ưu tiên.
Lượt B = v3/pages-forms-listing.js (dựng trên v3/forms3.js có sẵn):
  F1 /listings/new (mẫu 13), F2 = trạng thái lỗi của F1 (mẫu 14), F3 /listings/:id/edit (mẫu 15).
Quyết định Khanh áp dụng: mọi chỗ đụng dữ liệu/máy chủ giữ y v2 (trường, luật bắt buộc, thân gửi, ảnh bắt buộc ≥1);
Phòng ngủ / Phòng tắm = stepper −/+ theo mẫu nhưng giá trị gửi y chip v2; KHÔNG nút "Lưu nháp" ở F1; KHÔNG nút "Huỷ"
ở form sửa (BackButton đã có). Màn N5 (/dupupdate/form, /listings/:id, /listings/:id/post) không thuộc lượt này.

TỆP CHẤP NHẬN: người code không sửa, đổi tên, skip hay xfail test trong tệp này; sửa code sản phẩm.

Cách chạy: bộ chạy node của tests/test_v3_n4a.py (api2.js, ui2.js, router.js, forms.js THẬT của v2, fetch giả theo
"METHOD /path", gõ / chip / bàn phím / showConfirm), dùng lại bằng import (không sửa n1/n2/n4a), thêm ở đây:
  * {'files': [{name, type, size}, ...]}: chọn tệp ở ô <input type="file"> (gán .files rồi gọi onchange / sự kiện
    'change' của chính ô đó; ô không có trình nghe riêng thì phát 'change' ủy quyền từ ô file trong HTML);
  * {'stepper': [trường, '1' | '-1']}: bấm <button data-step> trong phần tử data-stepper="<trường>" (nút disabled
    thì không bấm được, như trình duyệt);
  * {'tap': 'chữ'}: bấm nút dựng bằng createElement có đúng chữ đó (v2 dựng bản nháp RAWDESC như vậy), không có thì
    bấm nút đầu tiên trong HTML chứa chữ đó;
  * ghi thêm Content-Type mỗi lần gọi (ảnh tải lên đi API.uploadPhoto: POST /api/photos, thân = tệp, Content-Type
    = loại tệp); URL.createObjectURL giả.
Mỗi kịch bản chạy trên v2 THẬT và v3 (tệp v3 nạp TRƯỚC pages-forms.js v2, đúng thứ tự index.html; route v3 đăng ký
trước thì thắng). test_harness_* chỉ chạy v2 (xanh từ đầu, chứng minh bộ chạy và mong đợi "như v2"); test có tham
số impl chạy cùng kịch bản trên v2 và v3 với cùng mong đợi (bản v2 xanh, bản v3 đỏ tới khi có code); test *_v3 chỉ v3.

HỢP ĐỒNG (đặc tả không ghi tên; người code theo đúng). H1/H2 của n2 và K1–K10 của n4a áp dụng nguyên, thêm:
  L1. Ô dùng đúng tên trường v2 (price_vnd, property_type, bedrooms, bathrooms, area_m2, district, ward, street,
      building_name, house_number, unit_number, floor_number, alley_info, furnishing, deposit_months, management_fee,
      electricity_price, electricity_unit, water_price, water_unit, min_lease_months, pet_policy, available_from,
      lease_type, foreigner_ok, ev_policy, amenities, highlights, primary_phone, landlord_phone, description,
      private_note); chip một chọn = <button data-v> trong data-chips|data-field (K2); tiện ích / điểm nổi bật giữ
      khối tag_list v2 (nút gợi ý data-tag-add + data-tag-value).
  L2. Stepper Phòng ngủ / Phòng tắm (mẫu 13/15): phần tử data-stepper="bedrooms|bathrooms" chứa <button data-step="-1">
      và <button data-step="1"> và số đang chọn. Giá trị như chip v2: phòng ngủ 0..4 (0 = Studio, 4 = 4PN+),
      phòng tắm 1..4. F1 mở ra TRỐNG như chip v2 (chưa chọn = lỗi "Bắt buộc nhập", không tự gửi 1); bấm "+" lúc trống
      = 1; "−" tắt (disabled) ở mức thấp nhất, "+" tắt ở 4; bấm lúc tắt không đổi. Bấm = haptic select. F3 điền sẵn.
      Không còn nhóm chip bedrooms/bathrooms (data-chips) trong v3.
  L3. Ảnh: <input type="file" accept="image/jpeg,image/png,image/webp" multiple>, mỗi tệp hợp lệ tải ngay bằng
      API.uploadPhoto; sai loại -> "Chỉ nhận ảnh JPEG, PNG hoặc WebP.", >10 MB -> "Ảnh vượt quá 10 MB." (không tải);
      tối đa 20 (ô file disabled khi đủ); ảnh lỗi tải có nút "Thử lại" (data-photo-retry); nút × = data-photo-remove
      ="<thứ tự>"; ảnh đầu có huy hiệu "Ảnh bìa"; chú thích "Ảnh đầu là ảnh bìa. Tối đa 20 ảnh." (mẫu 13).
      F1: nút chính tắt khi chưa có ảnh xong hoặc đang tải (như v2). F3: xóa ảnh đã lưu hỏi showConfirm câu v2 rồi
      DELETE /api/listing/<id>/photo/<entry>; ảnh mới đi fields.photo_add_urls.
  L4. Nút đáy: F1 chính "Đăng căn" (mẫu 13), F3 chính "Lưu thay đổi" (tắt khi chưa đổi, như v2); không nút phụ
      trên form (bỏ Lưu nháp, không Huỷ). Màn xong giữ y nút v2.
  L5. F3 RAWDESC giữ v2: nút "Viết lại từ tin gốc" (khi can_rewrite_description) -> GET description-preview ->
      bản nháp có "Dòng đã bỏ" + "Thêm lại" (gọi lại với add=<index>) + "Dùng" (điền ô mô tả, tính là thay đổi);
      "Khách chưa thấy mô tả này" + nút data-desc-confirm "Cho khách thấy" (POST description/confirm {text}),
      409 -> "Mô tả vừa đổi ở nơi khác". Chip gợi ý quận data-district-pick khi căn chưa có quận. Banner 409
      conflict có nút data-reload "Tải lại" (tải lại căn).
Chỗ đặc tả / mẫu mơ hồ, viết theo v2 THẬT (đã chạy trên v2 để kiểm):
  * F1 bắt buộc nhiều hơn danh sách đặc tả: forms.js ép 11 trường căn (giá, quận, loại, PN, WC, nội thất, cọc, thuê
    tối thiểu, thú cưng, vào ở từ, SĐT) + ảnh; lỗi ô là "Bắt buộc nhập" (không phải câu mẫu 14 "Nhập giá thuê, ví dụ
    12.500.000"); banner v2 "Còn N ô chưa điền" (nhận cả "Còn N chỗ cần điền" của mẫu).
  * F1 chưa có ảnh: v2 TẮT nút chính nên không bao giờ hiện lỗi "Thêm ít nhất 1 ảnh"; mẫu 14 vẽ nút bật. Giữ v2.
  * "Lấy từ bài đăng" chỉ có ở màn Bài đăng (pages-more.js, N5), F1/F3 v2 không có; F1 v2 không có đọc tin. Không test.
  * Thêm/xóa ảnh mới ở F1 không làm form "có thay đổi" (v2 không hỏi khi Quay lại nếu chỉ thêm ảnh).
Chưa kiểm được ở node (để cổng ảnh 390px + Telegram thật): khớp mẫu 13–15, hậu tố đ/tháng và m², sáng/tối, bàn phím thật.

Chạy: python -m pytest tests/test_v3_n4b.py -q
"""
import _layout  # noqa: F401  reorg: topic dirs on sys.path
import itertools
import json
import re
import subprocess
from pathlib import Path

import pytest

import test_v3_n1 as n1    # bộ chạy node + cổng tĩnh N1; chỉ dùng
import test_v3_n2 as n2    # cây HTML, bấm theo bước; chỉ dùng
import test_v3_n4a as n4a  # bộ chạy form (gõ, chip, bàn phím, showConfirm, trả lời theo lần gọi); chỉ dùng

V2, V3 = n1.V2, n1.V3
MINE = "pages-forms-listing.js"
needs_node = n1.needs_node
tree, text_of, go_nodes = n2.tree, n2.text_of, n2.go_nodes
is_loading, has_retry, assert_v3_links, FAB = n2.is_loading, n2.has_retry, n2.assert_v3_links, n2.FAB
field, chip_group, banner_count, vn_day, merged = n4a.field, n4a.chip_group, n4a.banner_count, n4a.vn_day, n4a.merged
with_reply, html_buttons, assert_no_draft_or_cancel = n4a.with_reply, n4a.html_buttons, n4a.assert_no_draft_or_cancel
DISCARD, DIRTY_LINE = n4a.DISCARD, n4a.DIRTY_LINE
ROUTES = {"/listings/new", "/listings/:id/edit"}
IMPLS = ["v2", "v3"]

# --------------------------------------------------------------------------
# Bộ chạy: n4a.DRIVER + chọn tệp ảnh, stepper, nút createElement, Content-Type
# --------------------------------------------------------------------------
STEPS_B = r'''        } else if (st.files) {
          const fl = st.files.map(f => ({ name: f.name, type: f.type, size: f.size, toString: () => 'FILE:' + f.name }));
          const fnode = parseTree(curHtml).find(x => x.tag === 'input' && x.attrs.type === 'file');
          hit = fnode ? fnode.attrs : null;
          let fired = 0;
          all.forEach(x => {
            if (x.tagName !== 'INPUT' || (x._kidSel && /name=/.test(x._kidSel))) return;
            const hs = (x._h.change || []).slice(); if (typeof x.onchange === 'function') hs.push(x.onchange);
            if (!hs.length) return;
            x.files = fl; fired++;
            hs.forEach(f => { try { f({ type: 'change', target: x, currentTarget: x, preventDefault: noop, stopPropagation: noop }); } catch (e) { out.clickErrors.push(String(e && e.stack || e).slice(0, 400)); } });
          });
          if (!fired && fnode) { const node = makeNode(fnode); node.files = fl; node.value = 'C:\\fakepath\\' + fl[0].name; fireAll('change', node); }
        } else if (st.stepper) {
          const nodes = parseTree(curHtml), f = String(st.stepper[0]), d = String(st.stepper[1]);
          const inField = x => { for (let p = x.parent; p; p = p.parent) if (p.attrs['data-stepper'] === f) return true; return false; };
          const n = nodes.find(x => x.tag === 'button' && x.attrs['data-step'] === d && inField(x));
          hit = n ? n.attrs : null;
          if (n && !('disabled' in n.attrs)) clickOn(makeNode(n));
        } else if (st.tap) {
          const want = String(st.tap);
          const cand = all.filter(x => x.tagName === 'BUTTON' && String(x.textContent || '').trim() === want && (x._h.click || []).length && !x.disabled);
          if (cand.length) {
            const b = cand[cand.length - 1]; hit = 'el:' + want;
            b._h.click.slice().forEach(f => { try { f({ type: 'click', target: b, currentTarget: b, preventDefault: noop, stopPropagation: noop }); } catch (e) { out.clickErrors.push(String(e && e.stack || e).slice(0, 400)); } });
          } else { const n = findTarget(curHtml, 'text:' + want); hit = n ? n.attrs : null; if (n) clickOn(makeNode(n)); }
        } else if (st.kbd) {'''


def _build_driver():
    d = n4a.DRIVER
    reps = [
        ("        } else if (st.kbd) {", STEPS_B),
        ("(init && init.headers && init.headers['Idempotency-Key']) || null]);",
         "(init && init.headers && init.headers['Idempotency-Key']) || null, (init && init.headers && init.headers['Content-Type']) || null]);"),
        ("const seqIdx = {};", "const seqIdx = {};\nlet blobN = 0; global.URL.createObjectURL = () => 'blob:fake/' + (++blobN); global.URL.revokeObjectURL = noop;"),
    ]
    for old, new in reps:
        assert d.count(old) == 1, old
        d = d.replace(old, new)
    return d


DRIVER = _build_driver()
_seq = itertools.count()
_CACHE = {}


def _spec(scripts, path, mode="data", replies=None, steps=(), confirm=True):
    return {"scripts": scripts, "path": path, "mode": mode, "replies": replies or {}, "empty": n4a.EMPTY,
            "prefs": {}, "steps": list(steps), "confirm": confirm}


def _exec(tmp_path, spec):
    arg = Path(tmp_path) / ("v3n4b_%d.json" % next(_seq))
    arg.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
    done = subprocess.run(["node", "-e", DRIVER, str(arg)], capture_output=True, text=True, encoding="utf-8", timeout=30)
    try:
        return json.loads(done.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        return {"error": "node driver không in JSON: " + (done.stderr or done.stdout)[-3000:]}


def _key(spec):
    return json.dumps(spec, sort_keys=True, ensure_ascii=False)


def scripts_for(impl):
    if impl == "v2":
        return n1._v2(*n1.V2_BASE, "pages-forms.js")
    n1._need("forms3.js", MINE)
    return (n1._v2(*n1.V2_BASE) + [str(V3 / x) for x in ("theme.js", "ui3.js", "forms3.js", MINE)]
            + n1._v2("pages-forms.js"))


def run(tmp_path, impl, path, **kw):
    spec = _spec(scripts_for(impl), path, **kw)
    k = _key(spec)
    res = _CACHE.get(k)
    if res is None:
        res = _CACHE[k] = _exec(tmp_path, spec)
    assert not res.get("error"), "lỗi khi chạy trang: " + res["error"][:3000]
    if impl == "v3":
        assert "v3-page" in res["html"], path + ": màn không do v3 dựng (không thấy khung v3-page; route rơi về v2?)"
    return res


def writes(r):
    """Lệnh ghi theo thứ tự: (method, đường dẫn không query, thân (JSON hoặc chuỗi), Idempotency-Key, Content-Type)."""
    out = []
    for u in r["urls"]:
        if u[0] == "GET":
            continue
        body = u[2]
        try:
            body = json.loads(body) if body else None
        except ValueError:
            pass
        out.append((u[0], u[1].split("?")[0], body, u[3] if len(u) > 3 else None, u[4] if len(u) > 4 else None))
    return out


def writes_to(r, method, path):
    return [w for w in writes(r) if w[0] == method and w[1] == path]


def gets(r, prefix):
    return [u[1] for u in r["urls"] if u[0] == "GET" and u[1].startswith(prefix)]


def preview_adds(r):
    """Tham số add của các lần GET description-preview (lang=vi bắt buộc; add trống = lần đầu)."""
    from urllib.parse import urlsplit, parse_qs
    out = []
    for u in gets(r, "/api/post/L1/description-preview"):
        q = parse_qs(urlsplit(u).query, keep_blank_values=True)
        assert q.get("lang") == ["vi"], u
        out.append((q.get("add") or [""])[0])
    return out


def last(r):
    return r["afters"][-1]["html"] if r.get("afters") else r["html"]


def has_disabled(html, pred):
    return any(pred(n) and "disabled" in n.attrs for n in tree(html).nodes)


# --------------------------------------------------------------------------
# Dữ liệu giả theo hình máy chủ (webapp/api.py) và v2
# --------------------------------------------------------------------------
CODES = {"/api/listing-codes": {"fields": {
    "property_type": {"apartment": {"vi": "Căn hộ"}, "house": {"vi": "Nhà phố"}, "studio": {"vi": "Studio"},
                      "villa": {"vi": "Biệt thự"}},
    "pet_policy": {"allowed": {"vi": "Cho nuôi"}, "no": {"vi": "Không nuôi"}},
    "amenities": {"pool": {"vi": "Hồ bơi"}, "gym": {"vi": "Phòng gym"}},
    "lease_type": {"long_term": {"vi": "Dài hạn"}}, "view": {"sea": {"vi": "Biển"}},
    "electricity_unit": {"kwh": {"vi": "theo kWh"}}, "water_unit": {"m3": {"vi": "theo khối"}}}}}
PROFILE = {"/api/profile": {"name": "Kevin Do", "phone": "0905123123", "tier": "pro", "stats": {}}}
PHOTO_OK = {"POST /api/photos": [{"url": "https://cdn.test/p1.jpg", "thumbnail_url": "https://cdn.test/p1_t.jpg"},
                                 {"url": "https://cdn.test/p2.jpg"}]}
CREATED = {"id": "L9", "status": "submitted", "quality_score": 72, "missing_fields": ["area_m2", "building_name"]}
R1 = merged(CODES, n4a.AREA, PROFILE, PHOTO_OK, {"POST /api/listings": CREATED})
JPG = {"name": "a.jpg", "type": "image/jpeg", "size": 200_000}
PHOTO = {"files": [JPG]}
PRESS, BACK = n4a.PRESS, n4a.BACK
DAY = vn_day(3)
DUP = {"__status": 409, "__body": {"error": "duplicate_listing", "error_vi": "Căn này giống căn bạn đã đăng.",
                                   "candidates": [{"id": "L7", "name": "2PN Hoàng Sa", "price_vnd": 17_500_000,
                                                   "district": "Sơn Trà", "preview": {"fields": ["price_vnd"]}}]}}

LD = {"id": "L1", "title_plain": "2PN Hoàng Sa", "price_vnd": 17_500_000, "property_type": "apartment", "bedrooms": 2,
      "bathrooms": 2, "area_m2": 70, "district": "Sơn Trà", "ward": "", "building_name": "", "address": "Hoàng Sa",
      "deposit_months": 2, "furnishing": "full", "available_from": "2026-12-01", "min_lease_months": 6,
      "pet_policy": "no", "phone": "0905123123", "landlord_phone": "", "description": "Căn đẹp gần biển",
      "description_view": {"confirmed": False}, "can_rewrite_description": True, "missing_required": [],
      "amenity_codes": ["pool"], "highlights": [], "status": "submitted",
      "photos": [{"id": "ph1", "web_url": "https://cdn.test/a.jpg", "thumbnail": "https://cdn.test/a_t.jpg"},
                 {"id": "ph2", "web_url": "https://cdn.test/b.jpg"}]}


def listing(**over):
    return {"/api/listing/L1": dict(LD, **over)}


R3 = merged(CODES, n4a.AREA, PROFILE, PHOTO_OK, listing(),
            {"PUT /api/listing/L1": {"updated": ["price_vnd", "bedrooms"], "listing": {"status": "submitted"}}})
F3 = "/listings/L1/edit"


def rooms(impl, name, to, start=None):
    """Chọn số phòng: v2 bấm chip data-v; v3 bấm stepper (L2: trống + '+' = 1)."""
    if impl == "v2":
        return [{"chip": [name, str(to)]}]
    if start is None:
        return [{"stepper": [name, "1"]}] if to >= 1 and to == 1 else (
            [{"stepper": [name, "1"]}, {"stepper": [name, "-1"]}] if to == 0 else
            [{"stepper": [name, "1"]}] * to)
    d = to - start
    return [{"stepper": [name, "1" if d > 0 else "-1"]}] * abs(d)


def fill1(impl, price="14tr"):
    """Điền F1 hợp lệ (đủ trường forms.js ép bắt buộc)."""
    return ([PHOTO, {"type": ["price_vnd", price]}, {"chip": ["property_type", "apartment"]}]
            + rooms(impl, "bedrooms", 2) + rooms(impl, "bathrooms", 1)
            + [{"type": ["area_m2", "70"]}, {"type": ["district", "Sơn Trà"]}, {"chip": ["furnishing", "full"]},
               {"type": ["deposit_months", "2"]}, {"type": ["min_lease_months", "6"]}, {"chip": ["pet_policy", "no"]},
               {"type": ["available_from", DAY]}, {"click": '@[data-tag-value="pool"]'},
               {"type": ["description", "Căn đẹp gần biển"]}])


# Kịch bản theo tên: hàm(impl) -> (đường dẫn, kw). Chạy song song trước một lần (fixture warm).
SCEN = {
    "f1_open": lambda i: ("/listings/new", dict(replies=R1)),
    "f1_save": lambda i: ("/listings/new", dict(replies=R1, steps=fill1(i) + [PRESS])),
    "f1_dirty_back": lambda i: ("/listings/new", dict(replies=R1, steps=[{"type": ["price_vnd", "14tr"]}, BACK], confirm=False)),
    "f1_clean_back": lambda i: ("/listings/new", dict(replies=R1, steps=[BACK])),
    "f1_photo_only_back": lambda i: ("/listings/new", dict(replies=R1, steps=[PHOTO, BACK])),
    "f1_required": lambda i: ("/listings/new", dict(replies=R1, steps=[PHOTO, PRESS])),
    "f1_uploading": lambda i: ("/listings/new", dict(replies=with_reply(R1, "POST /api/photos", {"__delay": True}), steps=[PHOTO])),
    "f1_photo_bad": lambda i: ("/listings/new", dict(replies=R1, steps=[{"files": [
        {"name": "x.gif", "type": "image/gif", "size": 1000}, {"name": "big.jpg", "type": "image/jpeg", "size": 11 * 1024 * 1024}]}])),
    "f1_photo_retry": lambda i: ("/listings/new", dict(replies=with_reply(R1, "POST /api/photos", [{"__network": True}, {"url": "https://cdn.test/p1.jpg"}]),
                                                    steps=[PHOTO, {"click": "text:Thử lại"}])),
    "f1_photo_limit": lambda i: ("/listings/new", dict(replies=with_reply(R1, "POST /api/photos", {"url": "https://cdn.test/p.jpg"}),
                                                    steps=[{"files": [dict(JPG, name="p%d.jpg" % k) for k in range(21)]}])),
    "f1_photo_remove": lambda i: ("/listings/new", dict(replies=R1, steps=[PHOTO, {"click": '@[data-photo-remove="0"]'}])),
    "f1_stepper_bounds": lambda i: ("/listings/new", dict(replies=R1, steps=[{"stepper": ["bedrooms", "1"]}] * 5 + [{"stepper": ["bedrooms", "-1"]}] * 5
                                                       + [{"stepper": ["bathrooms", "1"]}, {"stepper": ["bathrooms", "-1"]}])),
    "f1_studio_4plus": lambda i: ("/listings/new", dict(replies=R1, steps=fill1(i)[:3] + rooms(i, "bedrooms", 0) + rooms(i, "bathrooms", 4)
                                                     + fill1(i)[3 + len(rooms(i, "bedrooms", 2)) + len(rooms(i, "bathrooms", 1)):] + [PRESS])),
    "f1_money_server": lambda i: ("/listings/new", dict(
        replies=with_reply(R1, "POST /api/listings", [{"__status": 400, "__body": {"error": "bad_field", "field": "price_vnd",
                                                                                  "reason": "price_maybe_millions", "suggested_value": 14_000_000}}, CREATED]),
        steps=fill1(i, price="14") + [PRESS, {"click": "text:Đúng, điền"}, PRESS])),
    "f1_dup_new": lambda i: ("/listings/new", dict(replies=with_reply(R1, "POST /api/listings", [DUP, CREATED]),
                                                steps=fill1(i) + [PRESS, {"click": "text:Vẫn tạo mới"}])),
    "f1_dup_update": lambda i: ("/listings/new", dict(replies=with_reply(R1, "POST /api/listings", DUP),
                                                   steps=fill1(i) + [PRESS, {"click": "text:Cập nhật căn cũ"}])),
    "f1_network_save": lambda i: ("/listings/new", dict(replies=with_reply(R1, "POST /api/listings", [{"__network": True}, CREATED]),
                                                     steps=fill1(i) + [PRESS, PRESS])),
    "f1_401_save": lambda i: ("/listings/new", dict(replies=with_reply(R1, "POST /api/listings", {"__status": 401, "__body": {"error": "unauthorized"}}),
                                                 steps=fill1(i) + [PRESS])),
    "f1_pending": lambda i: ("/listings/new", dict(replies=with_reply(R1, "POST /api/listings", dict(
        CREATED, status="pending_info", photos_link="https://t.me/truenest_bot?start=photos_L9")), steps=fill1(i) + [PRESS, {"press": "secondary"}])),
    "f1_again": lambda i: ("/listings/new", dict(replies=R1, steps=fill1(i) + [PRESS, {"click": "text:Thêm căn khác"}])),
    "f1_kbd": lambda i: ("/listings/new", dict(replies=R1, steps=[{"type": ["price_vnd", "14tr"]}, {"kbd": "open"}, {"kbd": "close"}])),
    "f1_load_delay": lambda i: ("/listings/new", dict(replies=R1, mode="delay")),
    "f1_load_network": lambda i: ("/listings/new", dict(replies=R1, mode="network")),
    "f1_load_401": lambda i: ("/listings/new", dict(replies=R1, mode="401")),
    # F3
    "f3_open": lambda i: (F3, dict(replies=R3)),
    "f3_save": lambda i: (F3, dict(replies=R3, steps=[{"type": ["price_vnd", "18tr"]}] + rooms(i, "bedrooms", 3, start=2) + [PRESS])),
    "f3_dirty_back": lambda i: (F3, dict(replies=R3, steps=[{"type": ["price_vnd", "18tr"]}, BACK], confirm=False)),
    "f3_clean_back": lambda i: (F3, dict(replies=R3, steps=[BACK])),
    "f3_conflict": lambda i: (F3, dict(replies=with_reply(R3, "PUT /api/listing/L1", {"__status": 409, "__body": {"error": "conflict"}}),
                                    steps=[{"type": ["price_vnd", "18tr"]}, PRESS, {"click": "text:Tải lại"}])),
    "f3_400": lambda i: (F3, dict(replies=with_reply(R3, "PUT /api/listing/L1", {"__status": 400, "__body": {
        "error": "bad_field", "field": "price_vnd", "reason": "out_of_range", "error_vi": "Giá chưa đúng, anh xem lại."}}),
        steps=[{"type": ["price_vnd", "18tr"]}, PRESS])),
    "f3_required": lambda i: (F3, dict(replies=R3, steps=[{"type": ["min_lease_months", ""]}, PRESS])),
    "f3_photo_delete": lambda i: (F3, dict(replies=R3, steps=[{"click": '@[data-photo-remove="1"]'}])),
    "f3_photo_last_no": lambda i: (F3, dict(replies=merged(R3, listing(photos=LD["photos"][:1])),
                                         steps=[{"click": '@[data-photo-remove="0"]'}], confirm=False)),
    "f3_photo_add": lambda i: (F3, dict(replies=R3, steps=[PHOTO, {"type": ["price_vnd", "18tr"]}, PRESS])),
    "f3_rawdesc": lambda i: (F3, dict(replies=merged(R3, {"/api/post/L1/description-preview": [
        {"description": "Mô tả mới", "dropped": [{"index": 1, "text": "Liên hệ 0905 xxx", "can_add": True}]},
        {"description": "Mô tả mới\nLiên hệ", "dropped": []}]}),
        steps=[{"click": "text:Viết lại từ tin gốc"}, {"tap": "Thêm lại"}, {"tap": "Dùng"}, PRESS])),
    "f3_district_pick": lambda i: (F3, dict(replies=merged(R3, listing(district="", district_options=["Sơn Trà", "Hải Châu"])),
                                         steps=[{"click": '@[data-district-pick="Hải Châu"]'}, PRESS])),
    "f3_missing": lambda i: (F3, dict(replies=merged(R3, listing(missing_required=[{"field": "deposit_months"}])))),
    "f3_network_save": lambda i: (F3, dict(replies=with_reply(R3, "PUT /api/listing/L1", [{"__network": True}, {"updated": ["price_vnd"]}]),
                                        steps=[{"type": ["price_vnd", "18tr"]}, PRESS, PRESS])),
    "f3_401_save": lambda i: (F3, dict(replies=with_reply(R3, "PUT /api/listing/L1", {"__status": 401, "__body": {"error": "unauthorized"}}),
                                    steps=[{"type": ["price_vnd", "18tr"]}, PRESS])),
    "f3_kbd": lambda i: (F3, dict(replies=R3, steps=[{"type": ["price_vnd", "18tr"]}, {"kbd": "open"}, {"kbd": "close"}])),
    "f3_load_delay": lambda i: (F3, dict(replies=R3, mode="delay")),
    "f3_load_network": lambda i: (F3, dict(replies=R3, mode="network")),
    "f3_load_401": lambda i: (F3, dict(replies=R3, mode="401")),
    "f3_404": lambda i: ("/listings/L404/edit", dict(replies=merged(R3, {"/api/listing/L404": {"__status": 404, "__body": {"error": "not_found"}}}))),
}


@pytest.fixture(scope="module")
def warm(tmp_path_factory):
    """Chạy song song mọi kịch bản (v2 luôn; v3 khi đủ tệp) để cả tệp dưới 30 giây."""
    from concurrent.futures import ThreadPoolExecutor
    tmp = tmp_path_factory.mktemp("v3n4b_warm")
    impls = ["v2"] + (["v3"] if (V3 / MINE).is_file() and (V3 / "forms3.js").is_file() else [])
    todo = {}
    for impl in impls:
        for fn in SCEN.values():
            path, kw = fn(impl)
            spec = _spec(scripts_for(impl), path, **kw)
            todo.setdefault(_key(spec), spec)
    with ThreadPoolExecutor(max_workers=8) as ex:
        for k, res in zip(todo, ex.map(lambda s: _exec(tmp, s), todo.values())):
            _CACHE[k] = res
    return True


def sc(tmp_path, impl, name):
    path, kw = SCEN[name](impl)
    return run(tmp_path, impl, path, **kw)


# ==========================================================================
# 0. Bộ chạy trên v2 thật (xanh từ đầu)
# ==========================================================================
@needs_node
def test_harness_v2_f1_photo_upload_payload_and_done(tmp_path, warm):
    r = sc(tmp_path, "v2", "f1_save")
    assert r["buttons0"]["main"] == {"text": "Lưu căn", "disabled": True}, "v2: chưa có ảnh thì nút chính tắt"
    assert r["afters"][0]["buttons"]["main"]["disabled"] is False, "v2: có ảnh thì nút bật"
    up = writes_to(r, "POST", "/api/photos")
    assert [(w[2], w[4]) for w in up] == [("FILE:a.jpg", "image/jpeg")], "ảnh đi API.uploadPhoto: thân = tệp, Content-Type = loại tệp"
    (body,) = [w[2] for w in writes_to(r, "POST", "/api/listings")]
    f = body["fields"]
    assert f["photo_add_urls"] == ["https://cdn.test/p1.jpg"] and f["price_vnd"] == "14000000"
    assert f["bedrooms"] == 2 and f["bathrooms"] == 1 and f["area_m2"] == 70 and f["district"] == "Sơn Trà"
    assert f["primary_phone"] == "0905123123" and f["amenities"] == ["pool"] and f["available_from"] == DAY
    assert writes_to(r, "POST", "/api/listings")[0][3], "POST mang Idempotency-Key"
    assert "Đã lưu căn" in text_of(last(r)) and "72/100" in text_of(last(r)) and "diện tích, tên toà nhà" in text_of(last(r))
    assert n2.bottom(r["buttons"]) == ("Xem căn", None) or r["buttons"]["main"]["text"] == "Xem căn"


@needs_node
def test_harness_v2_f1_required_errors_and_photo_rules(tmp_path, warm):
    r = sc(tmp_path, "v2", "f1_required")
    e = r["afters"][-1]["errs"]
    assert set(e) == {"price_vnd", "property_type", "bedrooms", "bathrooms", "district", "furnishing", "deposit_months",
                      "min_lease_months", "pet_policy", "available_from"}, e
    assert set(e.values()) == {"Bắt buộc nhập"} and banner_count(last(r)) == 10
    assert not writes_to(r, "POST", "/api/listings")
    bad = sc(tmp_path, "v2", "f1_photo_bad")
    assert not writes_to(bad, "POST", "/api/photos")
    t = text_of(last(bad))
    assert "Chỉ nhận ảnh JPEG, PNG hoặc WebP." in t and "Ảnh vượt quá 10 MB." in t
    lim = sc(tmp_path, "v2", "f1_photo_limit")
    assert len(writes_to(lim, "POST", "/api/photos")) == 20
    assert has_disabled(last(lim), lambda n: n.tag == "input" and n.attrs.get("type") == "file")


@needs_node
def test_harness_v2_f3_changed_only_expected_and_rawdesc(tmp_path, warm):
    r = sc(tmp_path, "v2", "f3_save")
    assert r["buttons0"]["main"] == {"text": "Lưu thay đổi", "disabled": True}
    assert [w[2] for w in writes_to(r, "PUT", "/api/listing/L1")] == [
        {"fields": {"price_vnd": "18000000", "bedrooms": 3}, "expected": {"price_vnd": "17500000", "bedrooms": 2}}]
    assert "Đã cập nhật 2 mục" in text_of(last(r)) and r["buttons"]["main"]["text"] == "Xong"
    d = sc(tmp_path, "v2", "f3_rawdesc")
    assert preview_adds(d) == ["", "1"]
    assert "Dòng đã bỏ" in text_of(d["afters"][0]["html"])
    assert [w[2] for w in writes_to(d, "PUT", "/api/listing/L1")] == [
        {"fields": {"description": "Mô tả mới\nLiên hệ"}, "expected": {"description": "Căn đẹp gần biển"}}]


@needs_node
def test_harness_v2_f3_photo_delete_confirm_and_conflict_reload(tmp_path, warm):
    r = sc(tmp_path, "v2", "f3_photo_delete")
    assert r["afters"][0]["confirms"] == ["Xóa ảnh đã lưu này?"]
    assert [w[:2] for w in writes(r)] == [("DELETE", "/api/listing/L1/photo/ph2")]
    n = sc(tmp_path, "v2", "f3_photo_last_no")
    assert n["afters"][0]["confirms"] == ["Xóa ảnh cuối? Căn sẽ thiếu ảnh và ẩn khỏi gửi khách."] and not writes(n)
    c = sc(tmp_path, "v2", "f3_conflict")
    assert "Căn đã được sửa ở nơi khác" in text_of(c["afters"][1]["html"])
    assert len(gets(c, "/api/listing/L1")) == 2, "Tải lại phải tải lại căn"


# ==========================================================================
# 1. Tệp, thứ tự nạp, cổng tĩnh, route (đỏ tới khi có tệp v3)
# ==========================================================================
def _src():
    return (V3 / MINE).read_text(encoding="utf-8")


def test_n4b_file_exists():
    n1._need("forms3.js", MINE)


def test_index_loads_listing_form_before_listing_detail_and_v2_pages():
    index, srcs = n1._index_scripts()
    me = "/static/v3/" + MINE
    assert me in srcs, "index.html v3 chưa nạp " + me
    at = srcs.index(me)
    first_v2_page = min(i for i, s in enumerate(srcs) if re.match(r"/static/v2/pages-[\w-]+\.js$", s))
    assert srcs.index("/static/v2/forms.js") < at and srcs.index("/static/v3/forms3.js") < at, "nạp sau forms.js v2 + forms3.js"
    assert at < first_v2_page, "phải nạp TRƯỚC mọi pages-*.js v2 (route v3 thắng)"
    assert at < srcs.index("/static/v3/pages-listings.js"), \
        "phải nạp TRƯỚC v3/pages-listings.js (/listings/:id) để /listings/new không bị /listings/:id nuốt"
    only = re.search(r"BROKER_ONLY\s*=\s*\[([^\]]*)\]", index)
    assert only and "'pages-forms-listing'" in only.group(1), "BROKER_ONLY thiếu pages-forms-listing"
    assert "/static/v2/pages-forms.js" in srcs, "pages-forms.js v2 vẫn nạp (F.noteSheet, F.clientMatchPrompt)"


def test_static_gate_on_listing_form_source():
    n1._need(MINE)
    src = _src()
    bad = n1._v3_gate_violations(MINE, src)
    if re.search(r"""href=\\?["']\s*/""", src):
        bad.append("href cứng (phải qua U3.href / PF.href)")
    if re.search(r"\bfetch\b|XMLHttpRequest|sendBeacon|FormData", src):
        bad.append("gọi mạng ngoài TrueNestAPI")
    if re.search(r"""["'`]/api/""", src):
        bad.append("đường dẫn /api/ tự viết (API chỉ qua api2.js)")
    if re.search(r"(?<![\w.-])location\b|\bhistory\.|window\.Telegram", src):
        bad.append("location/history/window.Telegram (chỉ lớp bọc nền tảng)")
    if re.search(r"#[0-9a-fA-F]{3,8}\b", src):
        bad.append("mã màu hex")
    if re.search(r"/v2\b", src):
        bad.append("chuỗi /v2")
    assert not bad, bad


def test_listing_form_does_not_reassign_shared_objects_or_rewrite_money():
    n1._need(MINE)
    src = _src()
    shared = r"(?:window\.)?TrueNest(?:Forms|Forms3|UI|UI3|API|App|Platform)\s*(?:\.\s*\w+|\[[^\]]+\])?\s*=(?!=)"
    assert not (n1._overrides(src) + re.findall(shared, src)), "không gán đè đối tượng dùng chung"
    assert re.search(r"moneyParse|F3?\.money\b|\.money\(", src), "luật tiền dùng của v2 (moneyParse / TrueNestForms3.money)"
    assert not re.search(r"function\s+money(?:Parse|Read|Number)\b", src), "không viết lại hàm đọc tiền"
    assert re.search(r"uploadPhoto", src) and re.search(r"deleteListingPhoto", src), "ảnh qua API.uploadPhoto / deleteListingPhoto"


def test_listing_form_source_has_no_draft_or_cancel_text():
    n1._need(MINE)
    bad = re.findall(r"Lưu nháp|['\">]\s*Hu[ỷy]\s*['\"<]", _src())
    assert not bad, "Khanh 23/11: bỏ Lưu nháp, không thêm Huỷ: %s" % bad


@needs_node
def test_registers_only_f1_f3_routes_and_no_overlap(tmp_path):
    _, srcs = n1._index_scripts()
    v3s = [str(V3 / s.rsplit("/", 1)[-1]) for s in srcs if s.startswith("/static/v3/")]
    n1._need(MINE)
    r = n4a.run(tmp_path, n1._v2(*n1.V2_BASE) + v3s, None)
    by = {}
    for f, p in r["routes"]:
        by.setdefault(f, set()).add(p)
    assert by.get(MINE + "@v3") == ROUTES, sorted(by.get(MINE + "@v3", set()))
    others = set().union(*[v for k, v in by.items() if k != MINE + "@v3"]) if len(by) > 1 else set()
    assert not ROUTES & others, "route F1/F3 trùng với tệp v3 khác (N1–N3, lượt A): %s" % sorted(ROUTES & others)


@needs_node
@pytest.mark.parametrize("path,rep", [("/listings/new", R1), (F3, R3)], ids=["F1", "F3"])
def test_index_order_v3_form_wins(tmp_path, path, rep):
    _, srcs = n1._index_scripts()
    allowed = set(n1.V2_BASE) | set(n1.V2_BROKER_PAGES) | {"pages-canxem.js"}
    scripts = []
    for s in srcs:
        name = s.rsplit("/", 1)[-1]
        if s.startswith("/static/v3/"):
            scripts.append(str(V3 / name))
        elif s.startswith("/static/v2/") and name in allowed:
            scripts.append(str(V2 / name))
    assert str(V3 / MINE) in scripts, "index.html chưa nạp " + MINE
    r = n4a.run(tmp_path, scripts, path, replies=rep)
    assert "v3-page" in r["html"] and field(r["html"], "price_vnd") is not None, \
        path + ": theo thứ tự index.html màn phải là form căn v3 (không phải chi tiết căn / form v2)"


# ==========================================================================
# 2. F1 /listings/new — chạy cùng kịch bản trên v2 và v3
# ==========================================================================
@needs_node
@pytest.mark.parametrize("impl", IMPLS)
def test_f1_main_disabled_until_photo_uploaded(tmp_path, warm, impl):
    r = sc(tmp_path, impl, "f1_open")
    assert r["buttons0"]["main"]["disabled"] is True, "chưa có ảnh thì nút chính tắt (máy chủ từ chối căn 0 ảnh)"
    assert "secondary" not in r["buttons0"] and "tertiary" not in r["buttons0"], "form chỉ một nút đáy (bỏ Lưu nháp)"
    up = sc(tmp_path, impl, "f1_uploading")
    assert up["afters"][0]["buttons"]["main"]["disabled"] is True, "ảnh đang tải thì nút chính tắt"
    assert "Đang tải" in text_of(up["afters"][0]["html"])
    ok = sc(tmp_path, impl, "f1_save")
    assert ok["afters"][0]["buttons"]["main"]["disabled"] is False
    fld = [n for n in tree(r["html"]).nodes if n.tag == "input" and n.attrs.get("type") == "file"]
    assert fld and fld[0].attrs.get("accept") == "image/jpeg,image/png,image/webp" and "multiple" in fld[0].attrs


@needs_node
@pytest.mark.parametrize("impl", IMPLS)
def test_f1_valid_save_payload_same_as_v2(tmp_path, warm, impl):
    r = sc(tmp_path, impl, "f1_save")
    ref = sc(tmp_path, "v2", "f1_save")
    assert [w[2] for w in writes_to(r, "POST", "/api/listings")] == [w[2] for w in writes_to(ref, "POST", "/api/listings")]
    assert [(w[2], w[4]) for w in writes_to(r, "POST", "/api/photos")] == [("FILE:a.jpg", "image/jpeg")]
    assert writes_to(r, "POST", "/api/listings")[0][3], "POST /api/listings mang Idempotency-Key (API.newKey)"
    end = r["afters"][-1]
    assert end["closing"][-1] is False and "success" in end["haptics"]
    assert "Đã lưu căn" in text_of(last(r)) and "Còn trống" in text_of(last(r)) and "72/100" in text_of(last(r))
    assert "diện tích, tên toà nhà" in text_of(last(r))
    assert r["buttons"]["main"]["text"] == "Xem căn"


@needs_node
@pytest.mark.parametrize("impl", IMPLS)
def test_f1_required_errors_same_as_v2_no_api(tmp_path, warm, impl):
    """F2 (mẫu 14): thiếu ô bắt buộc -> lỗi từng ô như v2 + banner 'Còn N', không gọi POST /api/listings."""
    r = sc(tmp_path, impl, "f1_required")
    e = r["afters"][-1]["errs"]
    assert e == sc(tmp_path, "v2", "f1_required")["afters"][-1]["errs"], "lỗi ô khác v2: %s" % e
    html = last(r)
    assert banner_count(html) == len(e) == 10 and 'role="alert"' in html
    assert not writes_to(r, "POST", "/api/listings") and "error" in r["afters"][-1]["haptics"]
    assert r["afters"][-1]["buttons"]["main"]["disabled"] is False, "có ảnh: nút chính vẫn bật để sửa rồi bấm lại"


@needs_node
@pytest.mark.parametrize("impl", IMPLS)
def test_f1_photo_type_size_limit_retry_remove(tmp_path, warm, impl):
    bad = sc(tmp_path, impl, "f1_photo_bad")
    t = text_of(last(bad))
    assert "Chỉ nhận ảnh JPEG, PNG hoặc WebP." in t and "Ảnh vượt quá 10 MB." in t and not writes_to(bad, "POST", "/api/photos")
    assert bad["afters"][-1]["buttons"]["main"]["disabled"] is True, "ảnh lỗi không tính là ảnh"
    lim = sc(tmp_path, impl, "f1_photo_limit")
    assert len(writes_to(lim, "POST", "/api/photos")) == 20, "tối đa 20 ảnh"
    assert has_disabled(last(lim), lambda n: n.tag == "input" and n.attrs.get("type") == "file"), "đủ 20 thì ô chọn ảnh tắt"
    rt = sc(tmp_path, impl, "f1_photo_retry")
    assert any(n.attrs.get("data-photo-retry") == "0" for n in tree(rt["afters"][0]["html"]).nodes), "ảnh lỗi tải có nút Thử lại"
    assert len(writes_to(rt, "POST", "/api/photos")) == 2 and rt["afters"][-1]["buttons"]["main"]["disabled"] is False
    rm = sc(tmp_path, impl, "f1_photo_remove")
    assert rm["afters"][-1]["buttons"]["main"]["disabled"] is True and not writes_to(rm, "DELETE", "/api/listing/L1/photo/ph1")
    assert rm["afters"][-1]["confirms"] == [], "xóa ảnh mới chưa lưu không hỏi (như v2)"


@needs_node
@pytest.mark.parametrize("impl", IMPLS)
def test_f1_server_money_suggestion_accept_resends(tmp_path, warm, impl):
    r = sc(tmp_path, impl, "f1_money_server")
    ref = sc(tmp_path, "v2", "f1_money_server")
    mid = r["afters"][-3]
    assert "Đúng, điền 14 triệu" in text_of(mid["html"]) and mid["errs"] == ref["afters"][-3]["errs"]
    bodies = [w[2] for w in writes_to(r, "POST", "/api/listings")]
    assert bodies == [w[2] for w in writes_to(ref, "POST", "/api/listings")] and len(bodies) == 2
    assert str(bodies[1]["fields"]["price_vnd"]) == "14000000"


@needs_node
@pytest.mark.parametrize("impl", IMPLS)
def test_f1_duplicate_ask_create_new_same_key_and_update_old(tmp_path, warm, impl):
    r = sc(tmp_path, impl, "f1_dup_new")
    mid = r["afters"][-2]["html"]
    assert "Có thể trùng căn" in text_of(mid) and go_nodes(mid, "/listings/L7") and "Cập nhật căn cũ" in text_of(mid)
    first, second = writes_to(r, "POST", "/api/listings")
    assert second[2] == dict(first[2], duplicate_action="new") and second[3] == first[3], "Vẫn tạo mới: cùng thân + cùng khoá"
    assert "Đã lưu căn" in text_of(last(r))
    u = sc(tmp_path, impl, "f1_dup_update")
    assert "/dupupdate/form" in u["pushes"], "Cập nhật căn cũ mở màn /dupupdate/form (N5/v2) như v2"
    if impl == "v3":
        assert_v3_links(mid, "trùng căn")


@needs_node
@pytest.mark.parametrize("impl", IMPLS)
def test_f1_network_and_401_on_save(tmp_path, warm, impl):
    r = sc(tmp_path, impl, "f1_network_save")
    a = r["afters"][-2]
    assert "Chưa lưu được" in text_of(a["html"]) and 'role="alert"' in a["html"] and a["buttons"]["main"]["disabled"] is False
    first, second = writes_to(r, "POST", "/api/listings")
    assert first[2] == second[2] and first[3] == second[3], "gửi lại đúng thân + khoá cũ"
    s = sc(tmp_path, impl, "f1_401_save")
    end = s["afters"][-1]
    assert re.search(r"mở lại", text_of(end["html"]), re.I) and end["buttons"] == {} and not has_retry(end["html"])
    assert end["closing"][-1] is False


@needs_node
@pytest.mark.parametrize("impl", IMPLS)
def test_f1_pending_photos_done_buttons(tmp_path, warm, impl):
    r = sc(tmp_path, impl, "f1_pending")
    done = r["afters"][-2]
    assert n2.bottom(done["buttons"]) == ("Gửi ảnh qua bot", "Xem căn") and "Chờ ảnh" in text_of(done["html"])
    assert "Gửi ảnh cho bot" in text_of(done["html"])
    assert r["pushes"][-1] == "/listings/L9", "Xem căn -> App.replace('/listings/<id>')"
    a = sc(tmp_path, impl, "f1_again")
    end = a["afters"][-1]
    pv = field(end["html"], "price_vnd")
    assert pv is not None and not pv.attrs.get("value"), "Thêm căn khác = form mới, ô giá trống (v2 api.reset)"


@needs_node
@pytest.mark.parametrize("impl", IMPLS)
def test_f1_dirty_back_asks_clean_back_does_not(tmp_path, warm, impl):
    r = sc(tmp_path, impl, "f1_dirty_back")
    typed, back = r["afters"]
    assert typed["closing"][-1] is True and back["confirms"] == [DISCARD]
    assert field(back["html"], "price_vnd") is not None, "trả lời Không thì ở lại form"
    assert sc(tmp_path, impl, "f1_clean_back")["afters"][0]["confirms"] == []
    assert sc(tmp_path, impl, "f1_photo_only_back")["afters"][-1]["confirms"] == [], "chỉ thêm ảnh: không hỏi (như v2)"


@needs_node
@pytest.mark.parametrize("impl", IMPLS)
def test_f1_keyboard_hides_bottom_bar(tmp_path, warm, impl):
    r = sc(tmp_path, impl, "f1_kbd")
    assert r["afters"][-2]["bar"] == {"hidden": True} and r["afters"][-1]["bar"] == {"hidden": False}


@needs_node
@pytest.mark.parametrize("mode", ["delay", "network", "401"])
@pytest.mark.parametrize("impl", IMPLS)
def test_f1_load_states(tmp_path, warm, impl, mode):
    r = sc(tmp_path, impl, "f1_load_" + mode)
    html = r["html"]
    assert r["buttons"] == {}, "chưa có form thì không có nút đáy"
    if mode == "delay":
        assert is_loading(html) and not has_retry(html)
    elif mode == "network":
        assert "Thử lại" in text_of(html) and 'role="alert"' in html and not is_loading(html)
    else:
        assert not has_retry(html) and re.search(r"mở lại", text_of(html), re.I)


# ---------- F1 chỉ v3: nút, stepper, ảnh theo mẫu 13/14 ----------
def _stepper(html, name):
    st = [n for n in tree(html).nodes if n.attrs.get("data-stepper") == name]
    assert st, "thiếu stepper data-stepper=%s (mẫu 13)" % name
    btns = {b.attrs.get("data-step"): b for b in st[0].walk() if b.tag == "button"}
    return st[0], btns


def test_v3_stepper_row_single_line_css():
    """Stepper PN/WC: icon, nhãn, −, giá trị, + cùng một hàng ngang, cùng đường giữa (Khanh 23/11)."""
    css = (V3 / "v3.css").read_text(encoding="utf-8")
    assert re.search(r"\.tn-fr__note:has\(\.v3-stepw\)\{[^}]*display:flex[^}]*align-items:center", css), "hàng note chứa stepper phải flex + căn giữa"
    assert re.search(r"\.v3-step\{[^}]*display:flex[^}]*align-items:center", css), ".v3-step flex + align-items:center"
    assert re.search(r"\.v3-step \.v3-step__ctl\{[^}]*display:inline-flex[^}]*align-items:center", css), "nhóm −/giá trị/+ flex căn giữa"
    assert re.search(r"\.v3-step \.v3-step__lb\{[^}]*display:block", css), "nhãn không bị luật '.v3-step span span' đè"


def test_f3_v3_keeps_primary_phone_input():
    """F3: máy chủ bắt buộc primary_phone -> v3 không ẩn ô 'Số trong tin' / mục Liên hệ, báo thiếu như v2."""
    src = _src()
    assert "hideMissingContact" not in src and "v3-hide" not in src
    assert "{ name: 'primary_phone', label: 'Số trong tin', type: 'tel', required: true, serverRequired: true, placeholder: 'Số điện thoại' }" in src
    assert "{ name: 'landlord_phone', label: 'Chủ nhà', type: 'tel', placeholder: 'Số điện thoại' }" in src
    assert "label: 'Số điện thoại chủ nhà', type: 'tel', required: true, serverRequired: true, placeholder: 'Số điện thoại' }" in src


def test_v3_phone_inputs_have_border_css():
    """Ô SĐT F1/F3 không còn trông như khối trống: viền theo token + bo như ô khác (Khanh 23/11)."""
    css = (V3 / "v3.css").read_text(encoding="utf-8")
    m = re.search(r'\.tn-fr input\[name="primary_phone"\],\.tn-fr input\[name="landlord_phone"\]\{([^}]*)\}', css)
    assert m, "thiếu luật viền cho ô primary_phone / landlord_phone"
    assert re.search(r"border:1px solid var\(--b-line\)", m.group(1)) and "var(--r-field)" in m.group(1)
    assert not re.search(r"#[0-9a-fA-F]{3,6}", m.group(1))


def test_f1_v3_photo_required_in_source():
    """F1: máy chủ từ chối căn 0 ảnh -> ảnh bắt buộc, nút 'Đăng căn' khoá tới khi có ảnh tải xong."""
    src = _src()
    assert "Cần có ít nhất 1 ảnh để đăng căn." in src and "Thêm ít nhất 1 ảnh trước khi lưu" in src
    assert "mainDisabled: function () { return !picker.newUrls().length || picker.pending(); }" in src
    assert "{ name: 'photos', type: 'photo_picker', required: true, serverRequired: true }" in src


@needs_node
def test_f1_v3_buttons_text_no_draft_and_links(tmp_path, warm):
    r = sc(tmp_path, "v3", "f1_open")
    assert r["buttons0"]["main"]["text"] == "Đăng căn", "nút chính F1 = 'Đăng căn' (mẫu 13): %s" % r["buttons0"]
    assert_no_draft_or_cancel(r["buttons0"], r["html"], "F1")
    assert_v3_links(r["html"], "F1") and not FAB.search(r["html"])
    t = text_of(r["html"])
    assert "Ảnh đầu là ảnh bìa. Tối đa 20 ảnh." in t and "Thêm ảnh" in t
    ok = sc(tmp_path, "v3", "f1_save")
    assert "Ảnh bìa" in text_of(ok["afters"][0]["html"]), "ảnh đầu có huy hiệu Ảnh bìa (mẫu 13/15)"


@needs_node
def test_f1_v3_fields_like_v2(tmp_path, warm):
    html = sc(tmp_path, "v3", "f1_open")["html"]
    p = field(html, "price_vnd")
    assert p is not None and "data-money" in p.attrs and p.attrs.get("inputmode") == "decimal"
    assert (chip_group(html, "property_type") or set()) >= {"apartment", "house", "studio", "villa"}
    assert chip_group(html, "furnishing") == {"full", "basic", "empty"} and chip_group(html, "pet_policy") == {"allowed", "no"}
    assert field(html, "district") is not None and field(html, "district").tag == "select"
    assert field(html, "available_from").attrs.get("type") == "date"
    assert field(html, "primary_phone").attrs.get("inputmode") == "tel"
    assert field(html, "primary_phone").attrs.get("value") == "0905123123", "SĐT chủ nhà điền sẵn từ hồ sơ (như v2)"
    for nm in ("area_m2", "deposit_months", "min_lease_months", "street", "building_name", "description"):
        assert field(html, nm) is not None, "thiếu ô v2: " + nm
    assert any(n.attrs.get("data-tag-value") == "pool" for n in tree(html).nodes), "tiện ích giữ gợi ý từ codeOptions('amenities')"
    assert chip_group(html, "bedrooms") is None and chip_group(html, "bathrooms") is None, "PN/WC là stepper, không còn chip"


@needs_node
def test_f1_v3_stepper_empty_bounds_and_haptic(tmp_path, warm):
    r = sc(tmp_path, "v3", "f1_stepper_bounds")
    st, b = _stepper(r["html"], "bedrooms")
    assert set(b) >= {"1", "-1"}
    assert "disabled" in b["-1"].attrs, "trống: '−' tắt"
    a = r["afters"]
    after4 = a[4]["html"]
    _, b4 = _stepper(after4, "bedrooms")
    # BEDS4 (Khanh 09/12): form MG cho tới 10 phòng, nên ở 4 nút '+' vẫn bật (trần 10 kiểm ở test_beds4_09_12)
    assert "disabled" not in b4["1"].attrs, "4 phòng: '+' vẫn bật (trần mới 10)"
    assert a[4]["hit"] is not None and a[3]["hit"] is not None
    _, b0 = _stepper(a[9]["html"], "bedrooms")
    assert "disabled" in b0["-1"].attrs, "0 (Studio) thì '−' tắt"
    _, bt = _stepper(a[11]["html"], "bathrooms")
    assert "disabled" in bt["-1"].attrs, "phòng tắm thấp nhất 1: '−' tắt"
    assert a[0]["haptics"].count("select") >= 1, "bấm stepper = haptic select"
    assert a[0]["closing"][-1] is True, "đổi stepper là thay đổi (xác nhận đóng app)"


@needs_node
def test_f1_v3_stepper_studio_and_4plus_send_same_as_v2_chips(tmp_path, warm):
    r3, r2 = sc(tmp_path, "v3", "f1_studio_4plus"), sc(tmp_path, "v2", "f1_studio_4plus")
    b3, b2 = [w[2] for w in writes_to(r3, "POST", "/api/listings")], [w[2] for w in writes_to(r2, "POST", "/api/listings")]
    assert b2 and b2[0]["fields"]["bedrooms"] == 0 and b2[0]["fields"]["bathrooms"] == 4
    assert b3 == b2


@needs_node
def test_f1_v3_required_banner_mock14_and_bedroom_errors(tmp_path, warm):
    r = sc(tmp_path, "v3", "f1_required")
    e = r["afters"][-1]["errs"]
    assert e.get("bedrooms") == "Bắt buộc nhập" and e.get("bathrooms") == "Bắt buộc nhập", "stepper trống = lỗi như chip v2"
    assert e.get("price_vnd") == "Bắt buộc nhập"
    assert_v3_links(last(r), "F2")


# ==========================================================================
# 3. F3 /listings/:id/edit
# ==========================================================================
@needs_node
@pytest.mark.parametrize("impl", IMPLS)
def test_f3_edit_sends_changed_only_with_expected(tmp_path, warm, impl):
    r = sc(tmp_path, impl, "f3_save")
    assert r["buttons0"]["main"] == {"text": "Lưu thay đổi", "disabled": True}, "chưa đổi thì nút chính tắt"
    assert r["afters"][0]["buttons"]["main"]["disabled"] is False
    assert [w[2] for w in writes_to(r, "PUT", "/api/listing/L1")] == [
        {"fields": {"price_vnd": "18000000", "bedrooms": 3}, "expected": {"price_vnd": "17500000", "bedrooms": 2}}]
    assert "Đã cập nhật 2 mục" in text_of(last(r)) and r["buttons"]["main"]["text"] == "Xong"
    assert r["afters"][-1]["closing"][-1] is False and "success" in r["afters"][-1]["haptics"]


@needs_node
@pytest.mark.parametrize("impl", IMPLS)
def test_f3_conflict_banner_reload_and_400_field_error(tmp_path, warm, impl):
    c = sc(tmp_path, impl, "f3_conflict")
    assert "Căn đã được sửa ở nơi khác" in text_of(c["afters"][1]["html"]) and 'role="alert"' in c["afters"][1]["html"]
    assert "Tải lại" in text_of(c["afters"][1]["html"]) and len(gets(c, "/api/listing/L1")) == 2
    b = sc(tmp_path, impl, "f3_400")
    assert b["afters"][-1]["errs"] == {"price_vnd": "Giá chưa đúng, anh xem lại."}
    assert 'role="alert"' in last(b) and "error" in b["afters"][-1]["haptics"]
    q = sc(tmp_path, impl, "f3_required")
    assert [w[2] for w in writes(q)] == [w[2] for w in writes(sc(tmp_path, "v2", "f3_required"))], \
        "xóa trống ô bắt buộc ở form sửa: gửi y v2 (v2 không chặn ở máy khách)"


@needs_node
@pytest.mark.parametrize("impl", IMPLS)
def test_f3_saved_photo_delete_asks_then_deletes(tmp_path, warm, impl):
    r = sc(tmp_path, impl, "f3_photo_delete")
    assert r["afters"][0]["confirms"] == ["Xóa ảnh đã lưu này?"]
    assert [w[:2] for w in writes(r)] == [("DELETE", "/api/listing/L1/photo/ph2")]
    n = sc(tmp_path, impl, "f3_photo_last_no")
    assert n["afters"][0]["confirms"] == ["Xóa ảnh cuối? Căn sẽ thiếu ảnh và ẩn khỏi gửi khách."] and not writes(n)
    a = sc(tmp_path, impl, "f3_photo_add")
    ref = sc(tmp_path, "v2", "f3_photo_add")
    assert a["afters"][0]["buttons"]["main"]["disabled"] is False, "thêm ảnh mới = có thay đổi"
    assert [w[2] for w in writes_to(a, "PUT", "/api/listing/L1")] == [w[2] for w in writes_to(ref, "PUT", "/api/listing/L1")]
    assert writes_to(a, "PUT", "/api/listing/L1")[0][2]["fields"]["photo_add_urls"] == ["https://cdn.test/p1.jpg"]
    assert writes_to(a, "PUT", "/api/listing/L1")[0][2]["fields"]["price_vnd"] == "18000000"


@needs_node
@pytest.mark.parametrize("impl", IMPLS)
def test_f3_rawdesc_rewrite_add_back_use(tmp_path, warm, impl):
    r = sc(tmp_path, impl, "f3_rawdesc")
    assert "Viết lại từ tin gốc" in text_of(r["html"])
    assert preview_adds(r) == ["", "1"]
    t = text_of(r["afters"][0]["html"])
    assert "Dòng đã bỏ" in t and "Liên hệ 0905 xxx" in t
    assert [w[2] for w in writes_to(r, "PUT", "/api/listing/L1")] == [
        {"fields": {"description": "Mô tả mới\nLiên hệ"}, "expected": {"description": "Căn đẹp gần biển"}}]


@needs_node
@pytest.mark.parametrize("impl", IMPLS)
def test_f3_district_chips_and_missing_count(tmp_path, warm, impl):
    """Chip gợi ý quận hiện khi căn chưa có quận (bấm chip: v2 nghe click ủy quyền trên body, bộ chạy node không
    phát tới được -> phần bấm kiểm ở cổng ảnh / máy thật, không kiểm ở đây)."""
    r = sc(tmp_path, impl, "f3_district_pick")
    assert {n.attrs.get("data-district-pick") for n in tree(r["html"]).nodes} >= {"Sơn Trà", "Hải Châu"}
    assert not any(n.attrs.get("data-district-pick") for n in tree(sc(tmp_path, impl, "f3_open")["html"]).nodes), \
        "căn đã có quận thì không hiện chip"
    m = sc(tmp_path, impl, "f3_missing")
    assert "Thiếu 1 mục" in text_of(m["html"])


def test_f3_v3_description_confirm_kept_in_source():
    """'Khách chưa thấy mô tả này' + 'Cho khách thấy' (v2 bindPostDescriptionButton) phải còn trong v3.
    v2 chèn khối này bằng insertAdjacentHTML + querySelector ghép, bộ chạy node không dựng được nên chỉ kiểm nguồn;
    hành vi (POST description/confirm {text}, 409 -> 'Mô tả vừa đổi ở nơi khác') kiểm ở Telegram thật."""
    n1._need(MINE)
    src = _src()
    for s in ("Khách chưa thấy mô tả này", "Cho khách thấy", "Mô tả vừa đổi ở nơi khác", "confirmListingDescription",
              "previewPostDescription", "Viết lại từ tin gốc", "Dòng đã bỏ", "Thêm lại", "data-district-pick",
              "district_options", "Tải lại"):
        assert s in src, "v3 thiếu phần v2 của form sửa: " + s


@needs_node
@pytest.mark.parametrize("impl", IMPLS)
def test_f3_dirty_back_network_401_keyboard(tmp_path, warm, impl):
    d = sc(tmp_path, impl, "f3_dirty_back")
    assert d["afters"][0]["closing"][-1] is True and d["afters"][1]["confirms"] == [DISCARD]
    assert sc(tmp_path, impl, "f3_clean_back")["afters"][0]["confirms"] == []
    n = sc(tmp_path, impl, "f3_network_save")
    a = n["afters"][-2]
    assert "Chưa lưu được" in text_of(a["html"]) and a["buttons"]["main"]["disabled"] is False
    first, second = writes_to(n, "PUT", "/api/listing/L1")
    assert first[2] == second[2]
    s = sc(tmp_path, impl, "f3_401_save")["afters"][-1]
    assert re.search(r"mở lại", text_of(s["html"]), re.I) and s["buttons"] == {} and s["closing"][-1] is False
    k = sc(tmp_path, impl, "f3_kbd")
    assert k["afters"][-2]["bar"] == {"hidden": True} and k["afters"][-1]["bar"] == {"hidden": False}


@needs_node
@pytest.mark.parametrize("mode", ["delay", "network", "401", "404"])
@pytest.mark.parametrize("impl", IMPLS)
def test_f3_load_states(tmp_path, warm, impl, mode):
    r = sc(tmp_path, impl, "f3_404" if mode == "404" else "f3_load_" + mode)
    html = r["html"]
    assert r["buttons"] == {}, "chưa có form thì không có nút đáy"
    if mode == "delay":
        assert is_loading(html) and not has_retry(html)
    elif mode == "network":
        assert "Thử lại" in text_of(html) and 'role="alert"' in html and not is_loading(html)
    elif mode == "401":
        assert not has_retry(html) and re.search(r"mở lại", text_of(html), re.I)
    else:
        assert re.search(r"Không tìm thấy|không còn", text_of(html)) and not has_retry(html) and not writes(r)


# ---------- F3 chỉ v3: mẫu 15 ----------
@needs_node
def test_f3_v3_prefill_stepper_photos_no_cancel(tmp_path, warm):
    r = sc(tmp_path, "v3", "f3_open")
    html = r["html"]
    assert field(html, "price_vnd").attrs.get("value") == "17.500.000" and field(html, "area_m2").attrs.get("value") == "70"
    pressed = [b.attrs.get("data-v") for b in tree(html).nodes if b.tag == "button" and b.attrs.get("aria-pressed") == "true"]
    assert "apartment" in pressed and "full" in pressed and "no" in pressed
    for nm in ("bedrooms", "bathrooms"):
        st, _ = _stepper(html, nm)
        assert re.search(r"\b2\b", " ".join(x.text for x in st.walk())), nm + " điền sẵn 2 (mẫu 15)"
    ta = field(html, "description")
    assert ta is not None and "Căn đẹp gần biển" in ta.text
    imgs = [n for n in tree(html).nodes if n.tag == "img" and "cdn.test/a" in (n.attrs.get("src") or "")]
    assert imgs, "ảnh đã lưu hiện trong thẻ Ảnh"
    assert {n.attrs.get("data-photo-remove") for n in tree(html).nodes} >= {"0", "1"} and "Ảnh bìa" in text_of(html)
    assert "secondary" not in r["buttons0"] and "tertiary" not in r["buttons0"]
    assert_no_draft_or_cancel(r["buttons0"], html, "F3")
    assert_v3_links(html, "F3") and not FAB.search(html)
    for nm in ("management_fee", "ward", "unit_number", "floor_number", "balcony_direction", "landlord_phone", "private_note"):
        assert field(html, nm) is not None, "F3 thiếu ô v2 listingEditSections: " + nm
    for nm in ("electricity_unit", "water_unit", "lease_type", "view"):
        assert chip_group(html, nm) is not None, "F3 thiếu nhóm chip v2: " + nm


@needs_node
def test_f3_v3_dirty_line_only_when_dirty(tmp_path, warm):
    r = sc(tmp_path, "v3", "f3_dirty_back")
    assert DIRTY_LINE not in text_of(r["html"])
    assert DIRTY_LINE in text_of(r["afters"][0]["html"]), "form sửa thiếu dòng '%s' (mẫu 15)" % DIRTY_LINE
    s = sc(tmp_path, "v3", "f3_save")
    assert DIRTY_LINE in text_of(s["afters"][-2]["html"]), "đổi stepper cũng hiện dòng cảnh báo"


@needs_node
def test_f3_v3_stepper_from_prefill_to_bounds(tmp_path, warm):
    r = sc(tmp_path, "v3", "f3_save")
    st, b = _stepper(r["afters"][-2]["html"], "bedrooms")
    assert re.search(r"\b3\b", " ".join(x.text for x in st.walk())), "bấm + từ 2 hiện 3"
    assert "select" in r["afters"][-2]["haptics"]
