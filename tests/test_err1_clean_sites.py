"""ERR1-CLEAN site guard (spec 3.1): every place the mini app shows an error
reads the sentence from the shared table, never the raw server code.

How it works: tests/err1_site_driver.py runs the real api2.js, ui2.js,
forms.js and page files in node with a hand-written DOM; only fetch, the DOM
and the Telegram platform object are fakes. Each case below mounts a page,
does what a broker would do (open the page, tap a button, fill a field, press
the bottom button) and the fake server answers with an error whose raw
message (error_vi / error / "HTTP nnn", what ApiError.message carries in
api2.js) differs from the sentence: no usable error_vi, an error_vi that
starts with a raw code or "HTTP nnn", or status 0 / 401 / 408 / 415 / 500.

Each test checks the exact ERROR_TEXT sentence (ui2.js line next to it in S)
in the place the site writes to, and that the raw message is nowhere on the
page or in the toast. No JS source text is read or matched.
"""
import time

import pytest

import err1_site_driver as drv

NOW = int(time.time())

# Sentences of ui2.js ERROR_TEXT (line numbers of webapp/static/v2/ui2.js).
S = {
    "network": "Không kết nối được máy chủ, anh/chị kiểm tra mạng rồi thử lại giúp em nhé.",   # ui2.js:149
    "timeout": "Máy chủ phản hồi hơi lâu, anh/chị thử lại giúp em nhé.",                       # ui2.js:150
    "tier_required": "Tính năng này cần nâng cấp gói, anh/chị xem các gói rồi thử lại nhé.",    # ui2.js:151
    "not_found": "Không tìm thấy dữ liệu, anh/chị kiểm tra lại rồi thử lại giúp em nhé.",      # ui2.js:153
    "duplicate_client": "Khách này có thể đã có hồ sơ, anh/chị mở hồ sơ hiện có hoặc chọn tạo mới nhé.",   # ui2.js:158
    "rate_limited": "Anh/chị thao tác hơi nhanh, chờ một chút rồi thử lại giúp em nhé.",       # ui2.js:161
    "trial_exhausted": "Lượt dùng thử đã hết, anh/chị xem các gói để tiếp tục nhé.",           # ui2.js:162
    "bad_tier": "Gói được chọn chưa hợp lệ, anh/chị chọn lại giúp em nhé.",                    # ui2.js:165
    "use_cancel": "Anh/chị dùng nút Hủy khách để xác nhận nhé.",                               # ui2.js:166
    "client_cancelled": "Khách đã hủy, anh/chị mở lại khách trước rồi thử lại nhé.",           # ui2.js:167
    "in_progress": "Lần gửi trước còn đang xử lý, anh/chị đợi vài giây rồi thử lại nhé.",      # ui2.js:169
    "bad_text": "Nội dung chưa hợp lệ, anh/chị kiểm tra lại rồi thử lại giúp em nhé.",         # ui2.js:171
    "no_slot": "Suất đề xuất đã hết, anh/chị chọn yêu cầu khác giúp em nhé.",                  # ui2.js:175
    "propose_cooldown": "Anh/chị đang bị hạn chế gửi đề xuất, anh/chị thử lại sau nhé.",       # ui2.js:176
    "too_many": "Anh/chị giảm số căn xuống rồi thử lại giúp em nhé.",                          # ui2.js:181
    "generation_failed": "Chưa tạo được bài đăng, anh/chị thử lại sau ít phút nhé.",           # ui2.js:184
    "limit_reached": "Anh/chị đã đạt giới hạn, xóa bớt mục cũ rồi thử lại nhé.",               # ui2.js:185
    "bill_pending": "Bill đang chờ admin duyệt, anh/chị đợi rồi thử lại nhé.",                 # ui2.js:187
    "not_admin": "Thao tác này chỉ dành cho quản trị viên.",                                   # ui2.js:193
    "client_profile_required": "Anh/chị tạo hồ sơ khách trước rồi thử lại nhé.",               # ui2.js:206
    "bad_transition": "Trạng thái không thể chuyển như yêu cầu, anh/chị tải lại rồi thử lại nhé.",   # ui2.js:210
    "not_epoch_seconds": "Thời gian chưa đúng, anh/chị chọn lại giúp em nhé.",                 # ui2.js:229
    "out_of_range": "Giá trị nằm ngoài khoảng cho phép, anh/chị kiểm tra lại nhé.",            # ui2.js:230
    "unsupported_media_type": "Anh/chị chọn ảnh JPEG, PNG hoặc WebP giúp em nhé.",             # ui2.js:234
    "server_error": "Máy chủ đang gặp trục trặc, anh/chị thử lại sau ít phút giúp em nhé.",    # ui2.js:237
    "key_reused": "Yêu cầu này đã được gửi trước đó, anh/chị tải lại danh sách để kiểm tra nhé.",   # ui2.js:238
    "too_long": "Nội dung hơi dài, anh/chị rút gọn giúp em nhé.",                              # ui2.js:257
    "expired": "Phiên đã hết hạn, anh/chị đóng ứng dụng rồi mở lại từ bot nhé.",              # ui2.js:263 (401)
}
# PRONOUN-2 (G2): the mini app addresses the broker with the "address" word of /api/profile;
# PROFILE below gives none, so every sentence uses the unchosen word "bạn" (owner 23/10).
S = {k: v.replace("Anh/chị", "Bạn").replace("anh/chị", "bạn") for k, v in S.items()}

ADMIN_SETTINGS = {"groups": [{"id": "money", "label_vi": "Tiền & gói", "items": [
    {"key": "PILOT_MODE", "type": "bool", "value": False, "default": False, "source": "default", "label_vi": "Chế độ dùng thử",
     "help_vi": "", "unit_vi": "", "money": True, "scale": 1}]}], "audit": [], "cache_seconds": 2}

PROFILE = {"name": "Kevin", "phone": "0905123456", "zalo": "", "facebook": "", "pronoun": "anh"}
LISTING = {"id": "L1", "title": "Căn 1PN Sơn Trà", "price_vnd": 8000000, "status": "submitted", "refresh_days": 20,
           "district": "Sơn Trà", "bedrooms": 1, "updated_at": NOW, "last_confirmed_at": NOW}
LISTINGS = [200, {"items": [LISTING], "total": 1}]
LISTING_DETAIL = {**LISTING, "phone": "0905123456", "photos": [], "photo_count": 0,
                  "missing_required": [], "quality_rows": [], "labels": {}, "post_langs": [],
                  "description": "Căn sáng và yên tĩnh."}
CLIENT = {"id": "c1", "name": "Chị Lan", "phone": "0905000111", "status": "new", "viewings": []}
DEAL = {"id": "d1", "can_edit": True, "commission_vnd": 5000000, "closed_at": NOW - 86400, "client_name": "Chị Lan",
        "listing_title": "Căn 1PN", "notes": ""}
TEMPLATE = {"key": "k1", "title": "Mẫu chào", "name": "Mẫu chào", "content": "Chào {client_name}", "filled": "Chào Lan",
            "builtin": False}
PROPOSE = {"request": {"summary": "Cần 1PN Sơn Trà", "open": True, "requirements": {}}, "listings": [LISTING],
           "has_slot": True, "slot_minutes_left": 30, "max_listings": 5, "already_submitted": []}

# Save the profile form: a real successful write, so the write counter of
# api2.js moves and loaders on pages opened before turn stale.
WRITE_ELSEWHERE = """
async function writeElsewhere() {
  h.mount('/profile/edit'); await h.settle();
  h.type('input[name="name"]', 'Kevin Do'); h.main(); await h.settle();
}
"""
PROFILE_SAVE = """
h.mount('/profile/edit'); await h.settle();
h.type('input[name="name"]', 'Kevin Do'); h.main(); await h.settle();
return h.text('[data-banner]');
"""
NOTE_SHEET = """
h.mount('/clients/c1'); await h.settle();
h.click('[data-act="note"]'); await h.settle();
h.type('#n-text', 'Khách hẹn xem thứ bảy'); h.click('[data-ok]'); await h.settle();
return h.text('.sheet [data-err]');
"""
TEMPLATE_SAVE = """
h.mount('/tools/templates/new'); await h.settle();
h.type('input[name="name"]', 'Mẫu chào'); h.type('textarea[name="content"]', 'Chào {client_name}');
h.main(); await h.settle();
"""


def profile_put(reply):
    return {"GET /api/profile": [200, PROFILE], "PUT /api/profile": reply}


CODES = {"property_type": {"apartment": {"vi": "Căn hộ"}}, "pet_policy": {"ask": {"vi": "Hỏi chủ"}}}
DUP_LISTING_OPEN = """
h.mount('/listings/new'); await h.settle();
const input = h.$('[data-photo-picker="photos"] input');
input.files = [new Blob(['x'], { type: 'image/jpeg' })];
input.onchange(); await h.settle();
h.type('input[name="price_vnd"]', '9400000'); h.type('input[name="deposit_months"]', '1');
h.type('input[name="min_lease_months"]', '6'); h.type('input[name="available_from"]', '2026-11-01');
h.type('input[name="primary_phone"]', '0905123456');
h.type('select[name="district"]', 'Sơn Trà');
for (const n of ['property_type', 'bedrooms', 'bathrooms', 'furnishing', 'pet_policy']) h.click('[data-chips="' + n + '"] button');
await h.settle();
h.main(); await h.settle();
"""
S["unknown"] = "Có lỗi, bạn thử lại giúp em nhé."   # ui2.js:265 UNKNOWN_ERROR


def case(cid, site, sentence, replies, script, raw, exact=None, prefix=""):
    """site: the call site the case reaches; sentence: key of S; raw: what the
    site would show if it printed the error's own message instead of the
    sentence. exact: the whole text of the place the error is shown; without
    it the place must contain prefix + sentence (title + sentence)."""
    return {"id": cid, "site": site, "sentence": sentence, "replies": replies, "script": script,
            "raw": raw, "exact": exact, "prefix": prefix}


CASES = [
    # ---------------- ui2.js ----------------
    case("ui2_367_quiet_reload_toast", "ui2.js:367", "server_error",
         {"GET /api/deals": [[200, {"closed": [], "negotiating": []}], [500, {"error": "zz_raw_deals"}]],
          "GET /api/profile": [200, PROFILE], "PUT /api/profile": [200, {"ok": True}]},
         WRITE_ELSEWHERE + """
h.mount('/deals'); await h.settle(); const deals = h.el;
await writeElsewhere();
// router.js:140 runs this when the broker goes back to a page after a write elsewhere
UI.reloadStale(deals); await h.settle();
return h.toast();""", "zz_raw_deals", exact=S["server_error"]),
    case("ui2_411_not_found_state", "ui2.js:411", "not_found",
         {"GET /api/deals": [404, {"error": "not_found"}]},
         "h.mount('/deals'); await h.settle(); return h.text('.msg');", "not_found",
         # UISTATES gate r1 (owner ruling 23/10, shared not-found state replaces the old 404
         # block; ui2.js notFoundState, hub kind since /deals names no list): still a sentence, never the raw code
         exact="Không tìm thấy mục này"
               "Mục này có thể đã bị xóa hoặc không thuộc tài khoản đang đăng nhập."
               "Về trang chính"),
    case("ui2_412_load_error_state", "ui2.js:412", "server_error",
         {"GET /api/deals": [500, {"error": "zz_raw_load"}]},
         "h.mount('/deals'); await h.settle(); return h.text('.msg');", "zz_raw_load",
         exact="Không tải được hoa hồng" + S["server_error"] + "Thử lại"),
    case("ui2_423_tier_prompt", "ui2.js:423", "tier_required",
         {"GET /api/deals": [403, {"error": "tier_required", "required_tier": "premium"}]},
         "h.mount('/deals'); await h.settle(); return h.text('.msg');", "tier_required",
         exact="Cần gói Premium" + S["tier_required"] + "Xem các gói"),
    case("ui2_711_block_error_tier", "ui2.js:711", "tier_required",
         {"GET /api/deals": [403, {"error": "tier_required", "required_tier": "pro"}]},
         "h.mount('/deals/d1'); await h.settle(); return h.text('[data-detail] .tn-note');", "tier_required",
         exact=S["tier_required"] + " Xem các gói ›"),
    case("ui2_713_block_error", "ui2.js:713", "server_error",
         {"GET /api/deals": [502, {"error": "zz_raw_block"}]},
         "h.mount('/deals/d1'); await h.settle(); return h.text('[data-detail] .tn-note');", "zz_raw_block",
         exact=S["server_error"] + "Thử lại"),

    # ---------------- forms.js (profile form unless noted) ----------------
    # a field error without a usable error_vi shows the reason sentence (forms.js serverText)
    case("forms_92_field_reason_sentence", "forms.js:92", "bad_text",
         profile_put([400, {"error": "bad_field", "field": "name", "reason": "bad_text"}]),
         PROFILE_SAVE.replace("return h.text('[data-banner]');", "return h.text('[data-err=\"name\"]');"),
         "bad_text", exact=S["bad_text"]),
    # field errors with no matching input: one banner ending in exactly one period
    case("forms_250_stray_field_one_period", "forms.js:250", "out_of_range",
         profile_put([400, {"error": "bad_field", "fields": [{"field": "zz_other", "reason": "out_of_range"},
                                                            {"field": "zz_more", "reason": "bad_text"}]}]),
         PROFILE_SAVE, "out_of_range",
         exact="Chưa lưu được" + S["out_of_range"][:-1] + "; " + S["bad_text"]),
    case("forms_292_network_keeps_input", "forms.js:292", "network",
         profile_put([0, ""]), PROFILE_SAVE, None,
         exact="Chưa lưu được" + S["network"] + " Những gì bạn đã nhập vẫn còn nguyên. Bấm Lưu hồ sơ để thử lại."),
    case("forms_293_rate_limited", "forms.js:293", "rate_limited",
         profile_put([429, {"error": "rate_limited"}]), PROFILE_SAVE, "rate_limited", prefix="Đang gửi hơi nhiều"),
    case("forms_294_tier", "forms.js:294", "tier_required",
         profile_put([403, {"error": "tier_required", "required_tier": "pro"}]), PROFILE_SAVE, "tier_required",
         prefix="Cần nâng cấp gói"),
    case("forms_295_use_cancel", "forms.js:295", "use_cancel",
         profile_put([400, {"error": "use_cancel"}]), PROFILE_SAVE, "use_cancel", prefix="Dùng nút Hủy khách"),
    case("forms_296_client_cancelled", "forms.js:296", "client_cancelled",
         profile_put([400, {"error": "client_cancelled"}]), PROFILE_SAVE, "client_cancelled", prefix="Khách đã hủy"),
    case("forms_297_trial_exhausted", "forms.js:297", "trial_exhausted",
         profile_put([402, {"error": "trial_exhausted"}]), PROFILE_SAVE, "trial_exhausted", prefix="Cần nâng cấp gói"),
    case("forms_298_key_reused", "forms.js:298", "key_reused",
         profile_put([422, {"error": "key_reused"}]), PROFILE_SAVE, "key_reused",
         prefix="Nội dung đã đổi sau lần gửi trước"),
    case("forms_299_in_progress", "forms.js:299", "in_progress",
         profile_put([409, {"error": "in_progress"}]), PROFILE_SAVE, "in_progress",
         prefix="Lần gửi trước còn đang xử lý"),
    case("forms_300_not_found", "forms.js:300", "not_found",
         profile_put([404, {"error": "not_found"}]), PROFILE_SAVE, "not_found", prefix="Không tìm thấy"),
    case("forms_307_other_error", "forms.js:307", "server_error",
         profile_put([500, {"error": "zz_raw_save"}]), PROFILE_SAVE, "zz_raw_save"),
    case("forms_336_client_picker_quiet_reload", "forms.js:336", "server_error",
         {"GET /api/clients": [[200, {"clients": [{"id": "c1", "name": "Chị Lan"}]}], [503, {"error": "zz_raw_clients"}]],
          "GET /api/profile": [200, PROFILE], "PUT /api/profile": [200, {"ok": True}]},
         WRITE_ELSEWHERE + """
const deal = h.mount('/deals/new'); await h.settle();
await writeElsewhere();
// the router shows the deal form again and calls its onShow
deal.onShow(); await h.settle();
return h.toast();""", "zz_raw_clients", exact=S["server_error"]),
    case("forms_345_client_picker_load_error", "forms.js:345", "server_error",
         {"GET /api/clients": [500, {"error": "zz_raw_picker"}]},
         "h.mount('/deals/new'); await h.settle(); return h.text('[data-picker]');", "zz_raw_picker",
         exact=S["server_error"] + "Thử lại"),
    case("forms_581_deal_needs_client_profile", "forms.js:581", "client_profile_required",
         {"GET /api/clients": [200, {"clients": []}],
          "POST /api/deals": [409, {"error": "client_profile_required", "candidates": []}]},
         """
h.mount('/deals/new'); await h.settle();
h.type('input[name="client_name"]', 'Chị Lan'); h.type('input[name="commission_amount"]', '5000000');
h.main(); await h.settle();
return h.text('[data-banner]');""", "client_profile_required", prefix="Chưa có hồ sơ khách này"),
    case("forms_591_create_client_from_deal_fails", "forms.js:591", "server_error",
         {"GET /api/clients": [200, {"clients": []}],
          "POST /api/deals": [409, {"error": "client_profile_required", "candidates": []}],
          "POST /api/clients": [500, {"error": "zz_raw_cm"}]},
         """
h.mount('/deals/new'); await h.settle();
h.type('input[name="client_name"]', 'Chị Lan'); h.type('input[name="commission_amount"]', '5000000');
h.main(); await h.settle();
h.click('[data-cm-create]'); await h.settle();
return h.text('[data-cm-err]');""", "zz_raw_cm", exact=S["server_error"]),

    # ---------------- pages-forms.js ----------------
    case("pforms_105_note_http_error_vi", "pages-forms.js:105", "server_error",
         {"GET /api/client/c1": [200, CLIENT],
          "POST /api/client/c1/notes": [500, {"error": "server_error", "error_vi": "HTTP 500 Internal Server Error"}]},
         NOTE_SHEET, "HTTP 500", exact=S["server_error"]),
    case("pforms_109_note_error", "pages-forms.js:109", "too_long",
         {"GET /api/client/c1": [200, CLIENT], "POST /api/client/c1/notes": [400, {"error": "too_long"}]},
         NOTE_SHEET, "too_long", exact=S["too_long"]),
    case("pforms_281_photo_upload_error", "pages-forms.js:281", "unsupported_media_type",
         {"POST /api/photos": [415, {"error": "zz_raw_photo"}]},
         """
h.mount('/listings/new'); await h.settle();
const input = h.$('[data-photo-picker="photos"] input');
input.files = [new Blob(['x'], { type: 'image/jpeg' })];
input.onchange(); await h.settle();
return h.text('[data-photo-picker="photos"]');""", "zz_raw_photo"),
    case("pforms_456_duplicate_client", "pages-forms.js:456", "duplicate_client",
         {"POST /api/clients": [409, {"error": "duplicate_client", "candidates": [{"id": "c9", "name": "Chị Lan"}]}]},
         """
h.mount('/clients/new'); await h.settle();
h.type('input[name="name"]', 'Chị Lan'); h.main(); await h.settle();
return h.text('[data-banner]');""", "duplicate_client", prefix="Có thể trùng khách"),

    case("pforms_425_duplicate_listing_banner", "pages-forms.js:425", "unknown",
         {"GET /api/listing-codes": [200, {"fields": CODES}], "POST /api/photos": [200, {"url": "/media/" + "a" * 32 + ".jpg"}],
          "POST /api/listings": [409, {"error": "duplicate_listing", "candidates": [{"id": "L9", "name": "2PN - OLDTOA"}]}]},
         DUP_LISTING_OPEN + """
return h.text('[data-banner] .tn-banner__t');""", "duplicate_listing", exact="Có thể trùng căn" + S["unknown"]),
    case("pforms_462_duplicate_listing_resend_network", "pages-forms.js:462", "network",
         {"GET /api/listing-codes": [200, {"fields": CODES}], "POST /api/photos": [200, {"url": "/media/" + "a" * 32 + ".jpg"}],
          "POST /api/listings": [[409, {"error": "duplicate_listing", "error_vi": "Căn này có vẻ giống một căn đã đăng.",
                                        "candidates": [{"id": "L9", "name": "2PN - OLDTOA"}]}], [0, ""]]},
         DUP_LISTING_OPEN + """
h.click('[data-dup-new]'); await h.settle();
return h.text('[data-banner] .tn-banner__t');""", "Failed to fetch",
         exact="Có thể trùng căn" + S["network"] + " Căn này có vẻ giống một căn đã đăng."),

    case("pforms_499_client_paste_error", "pages-forms.js:499", "server_error",
         {"POST /api/clients/parse": [500, {"error": "zz_raw_paste"}]},
         """
h.mount('/clients/new'); await h.settle();
h.type('[data-paste-text]', 'client needs 2 bedrooms');
h.click('[data-paste-read]'); await h.settle();
return h.text('[data-paste-message]');""", "zz_raw_paste", exact=S["server_error"] + " Bấm Đọc tin để thử lại."),
    # DESCBTN (7/11): "Viết lại từ tin gốc" on the listing edit form; a failed preview is a toast sentence.
    case("pforms_495_description_preview_error", "pages-forms.js:495", "server_error",
         {"GET /api/listing-codes": [200, {"fields": CODES}], "GET /api/profile": [200, PROFILE],
          "GET /api/listing/L1": [200, dict(LISTING_DETAIL, can_rewrite_description=True)],
          "GET /api/post/L1/description-preview": [500, {"error": "zz_raw_preview"}]},
         """
h.mount('/listings/L1/edit'); await h.settle();
h.click('[data-post-description]'); await h.settle();
return h.toast();""", "zz_raw_preview", exact=S["server_error"]),
    # SEC8: a failed preview that still carries dropped lines shows the sentence in the draft box, not the raw code.
    case("pforms_552_description_preview_error_with_dropped", "pages-forms.js:552", "server_error",
         {"GET /api/listing-codes": [200, {"fields": CODES}], "GET /api/profile": [200, PROFILE],
          "GET /api/listing/L1": [200, dict(LISTING_DETAIL, can_rewrite_description=True)],
          "GET /api/post/L1/description-preview": [500, {"error": "zz_raw_dropped",
                                                          "dropped": [{"index": 0, "text": "Dòng đã bỏ 1", "can_add": True}]}]},
         """
h.mount('/listings/L1/edit'); await h.settle();
h.click('[data-post-description]'); await h.settle();
return h.text('[data-desc-draft] > div');""", "zz_raw_dropped", exact=S["server_error"]),
    # COPYLINK (8/11): "Sao chép link" on the listing detail; a failed link request is a toast sentence.
    case("plistings_615_copy_link_error", "pages-listings.js:615", "server_error",
         {"GET /api/listing/L1": [200, LISTING_DETAIL], "GET /api/profile": [200, PROFILE],
          "GET /api/listing/L1/clients": [200, {"items": [], "count": 0}],
          "POST /api/listing/L1/link": [500, {"error": "zz_raw_link"}]},
         """
h.mount('/listings/L1'); await h.settle();
h.click('[data-copy-link]'); await h.settle();
return h.toast();""", "zz_raw_link", exact=S["server_error"]),

    # ---------------- pages-listings.js ----------------
    # MULTI gate r6: the card "Chia sẻ" button now starts the multi-pick (owner 19/10), so
    # the old one-tap share site moved to the choose-client page (no-client send) below.
    case("plistings_detail_load_error", "pages-listings.js:631", "server_error",
         {"GET /api/listing/L1": [500, {"error": "zz_raw_call"}], "GET /api/profile": [200, PROFILE]},
         "h.mount('/listings/L1'); await h.settle(); return h.text('.msg p');",
         "zz_raw_call", exact=S["server_error"]),
    case("plistings_63_status_sheet_error", "pages-listings.js:63", "bad_transition",
         {"GET /api/listing/L1": [200, LISTING_DETAIL], "GET /api/profile": [200, PROFILE],
          "GET /api/listing/L1/clients": [200, {"items": [], "count": 0}],
          "PUT /api/listing/L1/status": [400, {"error": "bad_transition"}]},
         """
h.mount('/listings/L1'); await h.settle();
h.click('[data-act="status"]'); await h.settle();
h.click('[data-do="status"][data-s="rented"]'); await h.settle();
return h.text('.sheet [data-err]');""", "bad_transition", exact=S["bad_transition"]),
    # UIFIX5 (10/11): "Sửa giá" sheet on the listing detail; a failed save shows the sentence under the field.
    case("plistings_price_sheet_error", "pages-listings.js:452", "server_error",
         {"GET /api/listing/L1": [200, LISTING_DETAIL], "GET /api/profile": [200, PROFILE],
          "GET /api/listing/L1/clients": [200, {"items": [], "count": 0}],
          "PUT /api/listing/L1": [500, {"error": "zz_raw_price"}]},
         """
h.mount('/listings/L1'); await h.settle();
h.click('[data-price-edit]'); await h.settle();
h.type('#price-in', '14tr'); h.click('[data-price-save]'); await h.settle();
return h.text('.sheet [data-err]');""", "zz_raw_price", exact=S["server_error"]),
    case("plistings_277_quiet_reload_toast", "pages-listings.js:277", "server_error",
         {"GET /api/listings": [LISTINGS, [500, {"error": "zz_raw_list"}]],
          "GET /api/profile": [200, PROFILE], "PUT /api/profile": [200, {"ok": True}]},
         WRITE_ELSEWHERE + """
h.mount('/listings'); await h.settle(); const pg = h.el;
await writeElsewhere();
// router.js:140 runs this when the broker goes back to the list after a write elsewhere
UI.reloadStale(pg); await h.settle();
return h.toast();""", "zz_raw_list", exact=S["server_error"]),
    case("plistings_287_load_more_error", "pages-listings.js:287", "server_error",
         {"GET /api/listings": [[200, {"items": [LISTING], "total": 2}], [503, {"error": "zz_raw_more"}]]},
         "h.mount('/listings'); await h.settle(); h.click('[data-more]'); await h.settle(); return h.toast();",
         "zz_raw_more", exact=S["server_error"]),
    # SENDSTATES2 (pages-listings.js loadSendable): the "Hiện cả căn cũ" switch reloads the sendable set;
    # OLDDEFAULT 10/11: the switch now shows from the server's stale_count, so the first reply carries it;
    # when that reload fails after a good first load the picker keeps the old set and only toasts.
    case("plistings_156_send_switch_reload_toast", "pages-listings.js:156", "server_error",
         {"GET /api/listings": LISTINGS,
          "GET /api/send/listings": [[200, {"items": [{"id": "L1"}], "max_listings": 5, "stale_count": 1}], [500, {"error": "zz_raw_sendsw"}]]},
         """
h.mount('/listings'); await h.settle();
h.click('[data-select-start]'); await h.settle();
h.click('[data-stale]'); await h.settle();
return h.toast();""", "zz_raw_sendsw", exact=S["server_error"]),

    # ---------------- pages-lists.js ----------------
    case("plists_196_reopen_client_error", "pages-lists.js:196", "server_error",
         {"GET /api/client/c1": [200, dict(CLIENT, status="cancelled", closed=True)],
          "POST /api/client/c1/reopen": [500, {"error": "zz_raw_reopen"}]},
         "h.mount('/clients/c1'); await h.settle(); h.main(); await h.settle(); return h.toast();",
         "zz_raw_reopen", exact=S["server_error"]),
    case("plists_209_cancel_client_error", "pages-lists.js:209", "client_cancelled",
         {"GET /api/client/c1": [200, CLIENT], "POST /api/client/c1/cancel": [409, {"error": "client_cancelled"}]},
         "h.mount('/clients/c1'); await h.settle(); h.click('[data-act=\"cancel\"]'); await h.settle(); return h.toast();",
         "client_cancelled", exact=S["client_cancelled"]),
    case("plists_234_viewing_confirm_timeout", "pages-lists.js:234", "timeout",
         {"GET /api/viewings": [200, {"viewings": [{"id": "v1", "client_id": "c1", "client_name": "Chị Lan",
                                                    "status": "pending", "scheduled_at": NOW + 3 * 86400,
                                                    "listing_ids": ["L1"], "listing_titles": ["Căn 1PN"]}],
                                      "awaiting_feedback": []}],
          "POST /api/viewing/v1/confirm": [408, {"error": "zz_raw_slow"}]},
         "h.mount('/viewings'); await h.settle(); h.click('[data-vw=\"confirm\"]'); await h.settle(); return h.toast();",
         "zz_raw_slow", exact=S["timeout"]),
    case("plists_502_deal_locked", "pages-lists.js:502", "bill_pending",
         {"GET /api/deals": [200, {"closed": [DEAL], "negotiating": []}], "PUT /api/deal/d1": [409, {"error": "bill_pending"}]},
         "h.mount('/deals/d1'); await h.settle(); h.type('[name=commission_amount]', '6000000'); h.main(); await h.settle(); return h.text('[data-detail]');",
         "bill_pending", exact=S["bill_pending"]),
    # reason before code: bad_field + reason not_epoch_seconds, error_vi starting with the raw field code
    case("plists_503_deal_reason_before_code", "pages-lists.js:503", "not_epoch_seconds",
         {"GET /api/deals": [200, {"closed": [DEAL], "negotiating": []}],
          "PUT /api/deal/d1": [400, {"error": "bad_field", "field": "closed_at", "reason": "not_epoch_seconds",
                                     "error_vi": "closed_at chưa hợp lệ"}]},
         "h.mount('/deals/d1'); await h.settle(); h.type('[name=commission_amount]', '6000000'); h.main(); await h.settle(); return h.toast();",
         "closed_at", exact=S["not_epoch_seconds"]),
    case("plists_555_cancel_share_error", "pages-lists.js:555", "server_error",
         {"GET /api/shares": [200, {"shares": [{"token": "t1", "title": "Căn cho Lan", "listing_count": 2, "view_count": 1,
                                                "booking_count": 0, "created_at": NOW}]}],
          "GET /api/share-bookings": [200, {"items": []}], "POST /api/share/t1/cancel": [500, {"error": "zz_raw_share"}]},
         "h.mount('/shares'); await h.settle(); h.click('[data-share=\"cancel\"]'); await h.settle(); return h.toast();",
         "zz_raw_share", exact=S["server_error"]),
    case("plists_631_xbroker_hold_error", "pages-lists.js:631", "trial_exhausted",
         {"GET /api/xbroker": [200, {"requests": [{"id": "r1", "summary": "Cần 1PN", "response_count": 0, "max_responders": 3}]}],
          "POST /api/xbroker/r1/hold": [402, {"error": "trial_exhausted"}]},
         "h.mount('/xbroker'); await h.settle(); h.click('[data-hold=\"r1\"]'); await h.settle(); return h.text('.tn-banner');",
         "trial_exhausted", exact="Chưa giữ được chỗ" + S["trial_exhausted"]),

    # ---------------- pages-more.js ----------------
    # MULTI gate r6: sending from "Căn hợp với khách" now goes through /send/review, so the
    # send error site is the review page submit (and the no-client send on /send/clients).
    case("pmore_112_no_client_send_error", "pages-more.js:112", "rate_limited",
         {"GET /api/send/clients": [200, {"clients": []}], "POST /api/share": [429, {"error": "rate_limited"}]},
         "h.mount('/send/clients', {ids: 'L1'}); await h.settle(); h.click('[data-client-none]'); await h.settle(); return h.toast();",
         "rate_limited", exact=S["rate_limited"]),
    case("pmore_135_review_send_error", "pages-more.js:135", "too_many",
         {"POST /api/send/preview": [200, {"text": "Chào chị Lan", "listings": [{"id": "L1", "title": "Căn 1PN"}], "templates": []}],
          "POST /api/share": [400, {"error": "too_many"}]},
         "h.mount('/send/review', {ids: 'L1', client: 'c1'}); await h.settle(); h.main(); await h.settle(); return h.toast();",
         "too_many", exact=S["too_many"]),
    case("pmore_284_generate_post_error", "pages-more.js:284", "generation_failed",
         {"GET /api/post/L1": [200, {"text": "", "langs": []}], "POST /api/post/L1/generate": [400, {"error": "generation_failed"}]},
         "h.mount('/listings/L1/post'); await h.settle(); h.main(); await h.settle(); return h.text('[data-body] .msg');",
         "generation_failed", exact="Chưa tạo được bài Tiếng Việt" + S["generation_failed"]),
    case("pmore_298_regenerate_error", "pages-more.js:298", "server_error",
         {"GET /api/post/L1": [200, {"text": "Cho thuê căn 1PN", "langs": ["vi"], "outdated": True}],
          "POST /api/post/L1/regenerate": [500, {"error": "zz_raw_regen"}]},
         "h.mount('/listings/L1/post'); await h.settle(); h.click('[data-regen]'); await h.settle(); return h.text('[data-body] .tn-banner');",
         "zz_raw_regen", exact=S["server_error"]),
    # DESCFROMPOST merge (gate round 3): "Dùng làm mô tả căn" preview and replace failures (pages-more.js useAsDescription toasts)
    case("pmore_316_use_desc_replace_error", "pages-more.js:316", "server_error",
         {"GET /api/post/L1": [200, {"text": "Cho thuê căn 1PN", "langs": ["vi"], "can_use_as_description": True}],
          "GET /api/post/L1/description-preview": [200, {"ok": True, "description": "Chủ nhà dễ thương"}],
          "POST /api/post/L1/use-as-description": [500, {"error": "zz_raw_use_desc"}]},
         "h.mount('/listings/L1/post'); await h.settle(); h.click('[data-use-desc]'); await h.settle(); return h.toast();",
         "zz_raw_use_desc", exact=S["server_error"]),
    case("pmore_319_use_desc_preview_error", "pages-more.js:319", "server_error",
         {"GET /api/post/L1": [200, {"text": "Cho thuê căn 1PN", "langs": ["vi"], "can_use_as_description": True}],
          "GET /api/post/L1/description-preview": [500, {"error": "zz_raw_desc_preview"}]},
         "h.mount('/listings/L1/post'); await h.settle(); h.click('[data-use-desc]'); await h.settle(); return h.toast();",
         "zz_raw_desc_preview", exact=S["server_error"]),
    case("pmore_322_save_post_error", "pages-more.js:322", "bad_text",
         {"GET /api/post/L1": [200, {"text": "Cho thuê căn 1PN", "langs": ["vi"]}],
          "PUT /api/post/L1": [400, {"error": "bad_field", "field": "text", "reason": "bad_text"}]},
         "h.mount('/listings/L1/post'); await h.settle(); h.main(); await h.settle(); h.click('.sheet [data-ok]'); await h.settle(); return h.text('.sheet [data-err]');",
         "bad_field", exact=S["bad_text"]),
    # ADMINCFG 07/11: test tier and pilot mode moved from /settings to the admin pages (pages-admin.js)
    case("padmin_test_tier_error", "pages-admin.js:openTestTier", "not_admin",
         {"GET /api/admin/settings": [200, ADMIN_SETTINGS], "GET /api/profile": [200, dict(PROFILE, is_admin=True, tier="free")],
          "PUT /api/admin/test-tier": [403, {"error": "not_admin"}]},
         "h.mount('/admin/money'); await h.settle(); h.click('[data-test-tier]'); await h.settle(); h.click('[data-tier=\"premium\"]'); await h.settle(); return h.toast();",
         "not_admin", exact=S["not_admin"]),
    case("padmin_pilot_mode_error", "pages-admin.js:openEditor", "server_error",
         {"GET /api/admin/settings": [200, ADMIN_SETTINGS], "GET /api/profile": [200, dict(PROFILE, is_admin=True, tier="free")],
          "PUT /api/admin/settings": [500, {"error": "zz_raw_pilot"}]},
         "h.mount('/admin/money'); await h.settle(); h.click('[data-akey=\"PILOT_MODE\"]'); await h.settle(); h.click('[data-bool=\"true\"]'); h.click('[data-save]'); await h.settle(); return h.text('.sheet [data-err]');",
         "zz_raw_pilot", exact=S["server_error"]),
    # /settings/post: a visibility switch that fails to save (pages-more.js setPostSettings error toast)
    case("pmore_425_post_setting_error", "pages-more.js:425", "server_error",
         {"GET /api/post-settings": [200, {"settings": {"location_level": "district", "show_deposit": True,
                                                        "show_costs": True, "show_terms": True, "show_phone": False}}],
          "PUT /api/post-settings": [500, {"error": "zz_raw_post_settings"}]},
         "h.mount('/settings/post'); await h.settle(); h.click('[data-post-key=\"show_phone\"]'); await h.settle(); return h.toast();",
         "zz_raw_post_settings", exact=S["server_error"]),
    case("pmore_469_notify_switch_expired", "pages-more.js:469", "expired",
         {"GET /api/notify/prefs": [200, {"prefs": [{"key": "notify_match", "label": "Khách khớp", "enabled": True}]}],
          "PUT /api/notify/prefs": [401, {"error": "unauthorized"}]},
         "h.mount('/profile/notifications'); await h.settle(); h.click('.switch'); await h.settle(); return h.text('[data-msg]');",
         "unauthorized", exact="Phiên đã hết hạn, bạn đóng ứng dụng rồi mở lại từ bot."),  # ui2.js:276 (K3: harness has no <meta name="tn-bot">, so no bot name)
    # /profile/upgrade: the upgrade request error (replaces the old source checks of u1e/u1b)
    case("pmore_489_upgrade_request_error", "pages-more.js:489", "bad_tier",
         {"GET /api/premium/status": [200, {"tier": "free", "plans": [{"tier": "free"},
                                                                       {"tier": "premium", "price_vnd": 149000, "benefits_vi": ["Gửi không giới hạn"]}]}],
          "POST /api/premium/request": [400, {"error": "bad_tier"}]},
         "h.mount('/profile/upgrade'); await h.settle(); h.click('[data-ask=\"premium\"]'); await h.settle(); return h.text('[data-asknote]');",
         "bad_tier", exact=S["bad_tier"]),
    case("pmore_587_trial_error", "pages-more.js:587", "server_error",
         {"GET /api/premium/status": [200, {"tier": "free", "trial_available": True,
                                             "plans": [{"tier": "free"}, {"tier": "premium"}] }],
          "POST /api/premium/trial": [500, {"error": "zz_raw_trial"}]},
         "h.mount('/profile/upgrade'); await h.settle(); h.click('[data-trial]'); await h.settle(); return h.toast();",
         "zz_raw_trial", exact=S["server_error"]),
    # /xbroker/:id: the propose refusal
    case("pmore_687_propose_refusal", "pages-more.js:687", "no_slot",
         {"GET /api/propose/r1": [200, PROPOSE], "POST /api/propose/r1": [409, {"error": "no_slot", "kind": "no_slot"}]},
         """
h.mount('/xbroker/r1'); await h.settle();
h.click('[data-pick="L1"]'); h.main(); await h.settle();
return [h.text('[data-err]'), h.text('[data-refusal]'), h.toast()].join(' | ');""",
         "no_slot", exact=" | ".join([S["no_slot"], "Chưa giữ chỗ" + S["no_slot"], S["no_slot"]])),
    # propose_cooldown means the broker is restricted
    case("pmore_650_propose_cooldown", "pages-more.js:650", "propose_cooldown",
         {"GET /api/propose/r1": [403, {"error": "propose_cooldown", "kind": "propose_cooldown"}]},
         "h.mount('/xbroker/r1'); await h.settle(); return h.text('.msg');",
         "propose_cooldown", exact="Tạm khoá đề xuất" + S["propose_cooldown"]),
    case("pmore_677_release_error", "pages-more.js:677", "server_error",
         {"GET /api/propose/r1": [200, dict(PROPOSE, can_release=True, listings=[])],
          "POST /api/propose/r1/release": [500, {"error": "zz_raw_release"}]},
         "h.mount('/xbroker/r1'); await h.settle(); h.click('[data-release]'); await h.settle(); return h.toast();",
         "zz_raw_release", exact=S["server_error"]),

    # ---------------- pages-tools.js ----------------
    case("ptools_165_tools_load_error", "pages-tools.js:165", "server_error",
         {"GET /api/templates": [500, {"error": "zz_raw_tools"}]},
         "h.mount('/tools'); await h.settle(); return h.text('.tn-note');", "zz_raw_tools",
         exact=S["server_error"] + "Thử lại"),
    case("ptools_377_template_limit", "pages-tools.js:377", "limit_reached",
         {"POST /api/templates": [409, {"error": "limit_reached"}]},
         TEMPLATE_SAVE + "return h.text('[data-banner]');", "limit_reached",
         exact="Đã đủ số mẫu riêng" + S["limit_reached"]),
    # the field falls back to the reason sentence
    case("ptools_386_template_field_reason", "pages-tools.js:386", "bad_text",
         {"POST /api/templates": [400, {"error": "bad_field", "field": "content", "reason": "bad_text"}]},
         TEMPLATE_SAVE + "return h.text('[data-err=\"content\"]');", "bad_field", exact=S["bad_text"]),
    case("ptools_522_delete_template_error", "pages-tools.js:522", "server_error",
         {"GET /api/templates": [200, {"items": [TEMPLATE], "context": {}}],
          "POST /api/template/k1/delete": [500, {"error": "zz_raw_delete"}]},
         "h.mount('/tools/templates/k1'); await h.settle(); h.click('[data-delete]'); await h.settle(); return h.toast();",
         "zz_raw_delete", exact=S["server_error"]),
]


@pytest.fixture(scope="module")
def results():
    return drv.run_cases([{"id": c["id"], "replies": c["replies"], "script": c["script"]} for c in CASES])


def test_every_case_has_a_unique_id_and_a_known_sentence():
    ids = [c["id"] for c in CASES]
    assert len(ids) >= 50 and len(ids) == len(set(ids))
    for c in CASES:
        assert c["sentence"] in S, c["id"]


@pytest.mark.parametrize("c", CASES, ids=[c["id"] for c in CASES])
def test_site_shows_the_sentence_not_the_raw_code(c, results):
    r = results[c["id"]]
    assert not r.get("error"), (c["site"], r.get("error"))
    where = r.get("where")
    assert isinstance(where, str) and where, (c["site"], "nothing shown where the error belongs", r.get("text"))
    sentence = S[c["sentence"]]
    if c["exact"] is not None:
        assert where == c["exact"], (c["site"], where)
    else:
        assert c["prefix"] + sentence in where, (c["site"], where)
    raw = c["raw"]
    if raw:
        page = (r.get("text") or "") + " " + (r.get("toast") or "")
        assert raw not in page, (c["site"], "raw message on the page", raw, page[:500])
