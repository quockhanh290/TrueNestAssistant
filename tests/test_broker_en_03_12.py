"""BROKER-EN 03/12/2026 (Khanh): mini app moi gioi v3 co tieng Anh.

Quyet dinh: mac dinh tieng Viet; moi gioi chon English o Cai dat (khoa tn3.lang, CloudStorage nhu bo mau);
chu khoa bang cau tieng Viet goc; bang vi->en nguon duy nhat webapp/broker_text.py -> v3/i18n-en.js.

Cong: chon en thi cac man trong pham vi khong con ky tu tieng Viet o ca bon trang thai (dang tai, loi mang,
het phien, co du lieu/rong). Du lieu gia viet khong dau, nen chu Viet nao con lai la chu cua app.
Bang tieng Anh nap tu ban sinh trong tien trinh (broker_text.js_source), nen pha thu bang monkeypatch bang EN.
"""
import _layout  # noqa: F401
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

import pytest

import test_v3_n1 as n1

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from webapp import broker_text  # noqa: E402

VI = re.compile(r"[àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ"
                r"ÀÁẠẢÃÂẦẤẬẨẪĂẰẮẶẲẴÈÉẸẺẼÊỀẾỆỂỄÌÍỊỈĨÒÓỌỎÕÔỒỐỘỔỖƠỜỚỢỞỠÙÚỤỦŨƯỪỨỰỬỮỲÝỴỶỸĐ]")
# Ten ngon ngu viet bang chinh no (khong dich): duoc phep co dau.
NATIVE = {"Tiếng Việt"}
VN_PRICE = re.compile(r"\d(?:,\d+)?tr\b|\d\s?PN\b")   # gia "28tr", so phong ngu "2PN" (Khanh 08/12: 2 beds)
VISIBLE_ATTRS =("aria-label", "placeholder", "title", "alt")

# Man trong pham vi (Khanh duyet 03/12: man landing truoc). Them dan theo nhom.
SCREENS = ["/settings", "/", "/dashboard", "/listings", "/listings/1", "/listings/2", "/listings/3", "/dupupdate/tok1",
           "/clients", "/clients/c1", "/clients/c2", "/clients/c3", "/clients/c1/matches", "/clients/c2/matches", "/listings/1/clients", "/listings/3/clients",
           "/send/clients?ids=11,12", "/send/clients", "/send/review?ids=11,12&client=c1", "/send/review", "/listings/1/post", "/listings/2/post",
           "/canxem", "/canxem/cap/p1", "/canxem/hold/h1", "/canxem/hold/h2", "/canxem/photohold/ph1", "/canxem/stray/s1", "/canxem/stray/s2",
           "/canxem/dup/d1", "/canxem/draft/dr1", "/canxem/draft/dr2", "/canxem/draft/dr3"]   # nhóm 4 (Quản lý khách, căn hợp với khách, gửi căn, Cần xem, bài đăng) thêm 08/12   # nhom 2 (/ va /dashboard) them 08/12; docs/design/broker-en-plan-2026-12-03.md
MODES = ["delay", "network", "401", "data"]

# Du lieu gia khong dau.
# Du lieu day du (co can, kenh lien he, cau Zalo/WA) de moi dong phu deu hien ra: du lieu rong da de lot
# "Hien thi: Goi...", "Zalo chua lien ket...", nhan "Con trong", gia "28tr" (Khanh xem trang that 03/12).
LISTING = {"id": 1, "status": "submitted", "title": "2PN · Sunrise Tower", "bedroom_label": "2PN", "area_m2": 40,
           "ward": "An Hai", "price_vnd": 28000000, "photos": []}
def _trend(value, delta, series):
    return {"value": value, "delta": delta, "series": series}


_TRENDS = {k: {"listings": _trend(5, 2, [1, 2, 3, 3, 4, 5, 5]), "clients": _trend(3, -1, [2, 2, 3, 4, 3, 3, 3]),
               "viewings": _trend(2, 0, [0, 1, 1, 0, 2, 2, 2]),
               "fee": _trend(12000000, 4000000, [0, 0, 3000000, 0, 0, 5000000, 4000000])}
           for k in ("today", "7d", "30d")}
_FUNNEL = {"opens": 12, "contact_taps": 4, "bookings": 1, "by_channel": {"phone": 3, "zalo": 1},
           "hot_listings": [{"listing_id": 1, "title": "Sunrise Tower", "opens": 7, "photo": "",
                             "hint": {"kind": "photos", "count": 2}}],
           "clients": [{"client_id": "c1", "name": "Mai Tran", "opens": 2, "taps": 1, "last_open_at": 1796000000}]}
_ITEM = {"registered": True, "date": "2026-12-08", "first_name": "Alex"}
TODAY_MAIN = dict(_ITEM, today_items=[
    {"kind": "canxem", "label": "3 tin chờ anh xem", "sub": "Bot đang giữ, anh chọn cách xử lý", "target": "/canxem",
     "label_tpl": "{n} tin chờ __ADDRESS__ xem", "sub_tpl": "Bot đang giữ, __ADDRESS__ chọn cách xử lý", "args": {"n": 3}},
    {"kind": "pending_viewings", "label": "2 yêu cầu chờ chốt", "sub": "Khách đã gửi giờ xem, chờ anh xác nhận",
     "target": "/viewings?tab=pending", "label_tpl": "{n} yêu cầu chờ chốt",
     "sub_tpl": "Khách đã gửi giờ xem, chờ __ADDRESS__ xác nhận", "args": {"n": 2}},
    {"kind": "viewing", "label": "Mai Tran", "sub": "09:30 · Sunrise Tower · Đã qua giờ hẹn", "sub_base": "09:30 · Sunrise Tower",
     "state": "past", "target": "/viewings"},
    {"kind": "stale", "label": "Tin cần làm mới", "sub": "4 căn quá 14 ngày", "target": "/listings",
     "label_tpl": "Tin cần làm mới", "sub_tpl": "{n} căn quá {days} ngày", "args": {"n": 4, "days": 14}}],
    open_clients=[{"id": "c9", "name": "", "days_since_update": 3, "summary": "Studio <15tr", "match_count": 0}] +
                  [{"id": "c%d" % i, "name": "Mai Tran", "days_since_update": i - 1, "summary": "2PN hoặc 3PN Hai Chau khoảng 12,5tr",
                   "match_count": 2, "needs_callback": i == 2} for i in range(1, 5)],
    open_clients_total=5, counts={"listings": 4, "clients": 5, "viewings_pending": 2, "viewings_upcoming": 2},
    fee_due={"count": 2, "total_vnd": 1234000}, pilot={"on": True, "done": 3, "total": 15},
    viewings=[{"id": "v1", "client_id": "c1", "client_name": "Mai Tran", "time": "09:30", "listing_title": "Sunrise Tower", "status": "pending"},
              {"id": "v2", "client_id": "", "client_name": "", "time": "15:00", "listing_title": "", "status": "pending"}],
    followups=[{"id": "c1"}], listed_count=3, status_counts={"submitted": 3, "negotiating": 1, "deposited": 1, "rented": 2, "draft": 1, "expired": 1},
    month_summary={"total_commission_vnd": 5000000}, trends=_TRENDS,
    funnel={"7d": _FUNNEL, "today": _FUNNEL, "30d": _FUNNEL}, funnel_prev={"7d": {"opens": 8, "bookings": 0}})
ASCII_REPLIES = {
    "/api/today": TODAY_MAIN,
    "/api/terms": {"consent_state": "grace", "grace_until": 1796000000},
    "/api/profile": {"name": "Alex Tran", "first_name": "Alex", "tier": "free", "stats": {}, "is_admin": False,
                     "contacts": {"saved": True, "channels": {"telegram": {"show": True, "value": "alex_tran"},
                                                              "zalo": {"show": True, "value": "0900000101"},
                                                              "whatsapp": {"show": False, "value": ""}}},
                     "bridges": {"zalo": {"enabled": True, "linked": False}, "whatsapp": {"enabled": False}}},
    "/api/listings": {"listings": [LISTING], "items": [LISTING], "total": 1},
}

# --- Nhom 3 (08/12): Quan ly can, chi tiet can, tin trung. Nhan do may chu gui van la chu Viet (the that); chu nguoi dung go thi khong dau. ---
L_FULL = dict(LISTING, id=11, title="Nhà 3PN · Hoa Xuan", bedroom_label="3PN", bathrooms=2, area_m2=80, age_days=12,
              availability={"state": "dated", "label": "Từ 25/12", "ok": True, "date": "2026-12-25"},
              amenities=["Hồ bơi", "Wifi mạnh", "Chỗ đậu xe"], possible_duplicate={"label_vi": "Có thể trùng căn Nhà 3PN · Hoa Xuan", "old_id": 9,
              "old_title": "Nhà 3PN · Hoa Xuan", "action": "compare"}, street="Duong Lon", ward="Hoa Xuan")
L_SOON = dict(LISTING, id=12, title="Căn hộ · My An", bedroom_label="1PN", bathrooms=1, area_m2=40, age_days=0, soon=True, status="rented",
              availability={"state": "now", "label": "Trống ngay", "ok": True}, price_vnd=0, land_area_m2=100, floor_area_m2=60)
L_NOTITLE = dict(LISTING, id=13, title="", bedroom_label="", price_vnd=None, ward="", district="", status="uncertain", photos=[], attn=True)
L_MISSING = dict(LISTING, id=14, title="Căn chưa đủ thông tin", status="draft", draft_label="Bổ sung")
LISTINGS_ALL = [LISTING, L_FULL, L_SOON, L_NOTITLE, L_MISSING]
_QR = [{"field": "price_vnd", "label": "Giá thuê", "max": 10, "earned": 0}, {"field": "area_m2", "label": "Diện tích", "max": 5, "earned": 0},
       {"field": "floor_number", "label": "Tầng", "max": 1, "earned": 0}]
DETAIL = dict(L_FULL, id=1, price="13M", quality_score=72, quality_rows=_QR, bedrooms=3, property_type="house",
              labels={"furnishing": "Đầy đủ", "pet_policy": "Cho nuôi", "property_type": "Nhà", "electricity_unit": "đ/kWh", "water_unit": "Theo khối"},
              view_labels=["Biển", "Sông"], deposit_months=1, min_lease_months=6, balcony_direction="southwest", landlord_name="Binh Nguyen",
              landlord_phone="0900000001", phone="0900000002", phone_is_own=True, phone_own_label_vi="Số của anh", electricity_price=3500,
              water_price=15000, management_fee=200000, description="Mo ta ngan", description_view={"kind": "post", "text": "Bai dang", "confirmed": True},
              private_note="Ghi chu rieng", highlights=["Gan bien"], amenities_auto=["Hồ bơi"], house_floors=3, alley_label="Hẻm ô tô",
              market={"price": 13000000, "median": 12000000, "p25": 11000000, "p75": 14000000, "min": 9000000, "max": 18000000, "count": 8,
                      "vs_median_pct": 8.3, "label_vi": "cao hơn 8% so với trung vị căn cùng quận, số PN, loại nhà", "source_label_vi": "so với căn trên TrueNest"},
              activity={"sent_count": 3, "page_views": 10, "viewing_count": 1}, photo_count=2, post_langs=["vi", "en"],
              map_hint={"kind": "add_street", "field": "street", "points": 3, "text": "Thêm tên đường để có vị trí gần đúng và hoàn thiện mục này (3 điểm)."},
              missing_required=[], photos=[{"web_url": "https://example.test/a.jpg", "thumbnail": "https://example.test/a.jpg"}, {"web_url": "https://example.test/b.jpg"}])
DETAIL_SPARSE = dict(L_MISSING, id=2, quality_score=40, quality_rows=_QR, bedrooms=1, property_type="apartment", labels={}, view_labels=[], photo_count=0, photos=[{"web_url": "https://example.test/c.jpg"}],
                     photos_deep_link="https://t.me/x", missing_required=[{"field": "price_vnd", "label": "Giá thuê"}, {"field": "area_m2", "label": "Diện tích"}],
                     availability={"state": "unknown", "label": "Chưa rõ ngày trống", "ok": False}, market={"vs_median_pct": -12, "count": 1,
                     "label_vi": "thấp hơn 12% so với trung vị căn cùng quận, số PN, loại nhà"},
                     map_hint={"kind": "confirm_area", "text": "Vui lòng xác nhận khu vực để hiển thị vị trí gần đúng."}, description_view={"kind": "description", "text": "Mo ta", "confirmed": False})
DETAIL_UNAVAIL = dict(DETAIL, id=3, status="rented", availability={"state": "unavailable", "label": "Không còn trống", "ok": False}, price=None, price_vnd=None,
                      possible_duplicate=None, market={"vs_median_pct": 0, "label_vi": "ngang trung vị căn cùng quận, số PN, loại nhà", "count": 2},
                      pet_policy="small_only", labels={"furnishing": "Cơ bản", "pet_policy": "Chỉ thú nhỏ", "property_type": "Biệt thự"}, property_type="villa",
                      land_area_m2=100, floor_area_m2=60, map_hint=None, amenities_auto=[], deposit_months=3, min_lease_months=1)
_DUP_OLD = {"kind": "listing", "id": 9, "title": "Nhà 3PN · Hoa Xuan", "status_label": "Nháp", "date_label": "25/12", "photo_count": 1, "thumbs": [],
            "preview": {"change": [{"field": "price_vnd", "label": "Giá thuê", "old": 12000000, "new": 13000000},
                                   {"field": "furnishing", "label": "Nội thất", "old": "basic", "new": "none"},
                                   {"field": "deposit_months", "label": "Tiền cọc", "old": 1, "new": 2},
                                   {"field": "pet_policy", "label": "Chính sách thú cưng", "old": "allowed", "new": "ask"}],
                        "fill": [{"field": "available_from", "label": "Ngày trống", "value": "2026-12-25"}, {"field": "electricity_unit", "label": "Đơn vị giá điện", "value": "per_kwh"}],
                        "photos_new": 1, "photos_dup": 2}}
ASCII_REPLIES.update({
    "/api/listings": {"items": LISTINGS_ALL, "total": 5, "status_counts": {"submitted": 2, "rented": 1, "draft": 1},
                      "status_group_counts": {"active": 2, "rented": 1}, "chip_counts": {"soon": 1, "attn": 1}},
    "/api/listing/1": DETAIL, "/api/listing/2": DETAIL_SPARSE, "/api/listing/3": DETAIL_UNAVAIL,
    "/api/listing/1/clients": {"count": 2, "items": [{"name": "Mai Tran", "match_score": 80}, {"name": "", "match_score": None}]},
    "/api/listing/2/clients": {"count": 1, "items": [{"name": "Mai Tran", "match_score": 80}]},
    "/api/listing/3/clients": {"count": 0, "items": []},
    "/api/share-bookings": {"items": [{"listing_id": 1, "name": "Binh", "phone": "0900", "preferred_date": "2026-12-25", "created_at": 1796000000, "note": ""},
                                      {"listing_id": 1, "name": "", "phone": "", "created_at": 1796000000}]},
    "/api/send/listings": {"items": [{"id": 11}], "max_listings": 5, "stale_count": 2},
    "/api/broker-page": {"hidden_ids": []},
    "/api/canxem/dup/tok1": {"olds": [_DUP_OLD], "new": {"thumbs": []}},
})

# --- Nhóm 4 (08/12): Quản lý khách, chi tiết khách, căn hợp với khách, gửi căn, Cần xem, bài đăng. Nhãn máy chủ vẫn là chữ Việt (thật); chữ người dùng gõ không dấu. ---
_FUT = 4000000000   # 2096: lịch xem luôn ở tương lai
C_MAIN = {"id": "c1", "name": "Mai Tran", "phone": "0900000001", "status": "sent", "status_vi": "Đã gửi tin", "urgency": "urgent", "following": True,
          "next_viewing": _FUT, "req_summary": "2PN hoặc 3PN Hai Chau khoảng 12,5tr", "notes": "ghi chu"}
C_NEW = {"id": "c2", "name": "", "phone": "", "status": "new", "status_vi": "Mới", "following": True, "needs_requirements": True, "source": "share_booking",
         "source_listing_title": "Sunrise Tower"}
C_CANCEL = {"id": "c3", "name": "Binh", "phone": "0900000003", "status": "cancelled", "status_vi": "Đã hủy", "following": False, "req_summary": "Studio <15tr"}
_ST = [("pending_viewing", "Chờ chốt xem"), ("scheduled", "Đã chốt xem"), ("negotiating", "Đàm phán"), ("contracted", "Đã kí HĐ"), ("viewing", "Đang xem")]
C_ALL = [C_MAIN, C_NEW, C_CANCEL] + [{"id": "s%d" % i, "name": "Khach %d" % i, "status": k, "status_vi": v, "following": True, "req_summary": "3PN 15-20tr"} for i, (k, v) in enumerate(_ST)]
_VW = [{"scheduled_at": 1796000000, "listing_titles": ["Nhà 3PN · Hoa Xuan", "Căn hộ · My An"], "listing_ids": [1, 2], "status": "confirmed", "status_label": "Đã hẹn",
        "notes": "ghi chu", "feedback": {"1": "dep"}},
       {"scheduled_at": 1796100000, "listing_titles": [], "listing_ids": [], "status": "done", "status_label": "Đã xem", "feedback": {"_all": "tot"}},
       {"scheduled_at": 1796200000, "listing_titles": [], "listing_ids": [5, 6], "status": "pending", "status_label": "Chờ xác nhận"}]
CLIENT_FULL = dict(C_MAIN, budget_min=10000000, budget_max=15000000, bedrooms=2, bedroom_label="2PN hoặc 3PN", property_type="house", district="Hai Chau",
                   move_in_date="2026-12-25", move_in_text="25/12/2026", pets=True, lease_months=3, language="en", contacts=["zalo 090"], preferred_buildings=["Sunrise"],
                   excluded_buildings=["Moon"], wants_labels=["Tầng cao", "Từ tầng 5 trở lên", "Nhận khách nước ngoài", "Có xe điện", "Hồ bơi"],
                   viewings=_VW, sent_listings=[1, 2], viewed_listings=[1], xbroker={"open_request_id": None}, has_match=True, requirements_raw="can 2PN")
CLIENT_NEW = dict(C_NEW, viewings=[], sent_listings=[], viewed_listings=[], needs_requirements=True, move_in_text="(chưa rõ)", pets=False, budget_max=35000000, budget_approx=True,
                  property_type="room", lease_months=1, xbroker={"open_request_id": "x1"}, similar_listings=[{"id": 11, "title": "Nhà 3PN · Hoa Xuan", "property_type": "house", "bedrooms": 3, "price_vnd": 13000000, "photos": []}])
CLIENT_GONE = dict(C_CANCEL, closed=True, viewings=[], sent_listings=[], viewed_listings=[], budget_min=20000000, budget_max=0, property_type="studio", pets=None)
_ML = dict(LISTING, id=11, property_type="house", bedrooms=3, bathrooms=2, street="Duong Lon", ward="Hoa Xuan", building_name="", matched=True, match_score=88.4,
           warning_label="⚠️ Chưa xác nhận còn trống.", fit_note="Khớp: hồ bơi, view biển, nhận khách nước ngoài, cho xe điện, hợp thời hạn thuê",
           pet_note="Chủ nhà chỉ nhận thú cưng nhỏ", over_budget_note="Vượt ngân sách khoảng 1,5tr", floor_note="Tầng thấp, khách muốn tầng cao",
           softreq_line="Khách cần thêm: Hồ bơi — trả lời khi gửi căn.", stale=True, age_days=70, title_hint="đăng 24/12")
_ML2 = dict(_ML, id=12, matched=False, warning_label=None, fit_note=None, pet_note=None, over_budget_note=None, floor_note=None, stale=False, sent_label_vi="đã gửi ngày 25/12",
            bathrooms=1, price_vnd=0, softreq_line=None, bedrooms=1)
_ML3 = dict(_ML2, id=13, sent_label_vi=None, title_hint="đăng 24/12", bathrooms=None, property_type="", title="2PN · Sunrise Tower")
SEND_LISTINGS = {"items": [_ML, _ML2, _ML3], "max_listings": 5, "stale_count": 2, "client": {"id": "c1", "name": "Mai Tran", "budget_min": 10000000, "budget_max": 15000000,
                 "budget_approx": True, "bedrooms": 2, "accepted_bedrooms": [2, 3], "district": "Hai Chau", "ward": "An Hai", "property_type": "house",
                 "accepted_areas": [{"ward": "My An"}, "Son Tra"], "excluded_areas": [{"ward": "Hoa Hai"}]},
                 "empty_state": "ok", "suggested_ids": [11], "total": 1, "hidden_draft_count": 2, "hidden_stale_count": 1, "hidden_budget_floor_count": 3,
                 "reason": "Khách chưa có tiêu chí: hãy bổ sung khu, ngân sách hoặc số phòng.", "xbroker": {"open_request_id": None}}
_SR = {"title": "Khách cần thêm", "sub": "Căn này có đáp ứng không? Bỏ trống vẫn gửi được.", "choices": {"y": "Có", "n": "Không", "u": "Không chắc"},
       "keys": [{"key": "pool", "label": "Hồ bơi", "answer": None}]}
PREVIEW = {"lang": "vi", "text": "Chao anh", "text_limit": 1000, "client": {"name": "Mai Tran", "summary": "2PN hoặc 3PN Hai Chau khoảng 12,5tr"},
           "listings": [{"id": 11, "title": "Nha lon", "price": 13000000, "age_days": 12, "photo": ""}, {"id": 12, "title": "Nha B", "price": 0, "age_days": 0}],
           "templates": [{"key": "greet", "label": "Mẫu chào"}, {"key": "short", "label": "Mẫu ngắn"}, {"key": "viewing", "label": "Mẫu nhắc xem nhà"}],
           "reminder": "Chưa có địa chỉ công khai nên tin này chưa kèm liên kết chia sẻ.", "softreq": {"11": _SR}}
_T = "https://example.test/a.jpg"
_ITEM_BASE = {"received_at": 1796000000, "expires_at": None, "photo_count": 0, "thumb": "", "expiring_soon": False}
def _cx(**kw):
    d = dict(_ITEM_BASE); d.update(kw); return d
CX_ITEMS = [
    _cx(kind="cap", id="p1", group="cap", title="Nha A", sub="bỏ Nha B?", expires_at=_FUT, expiring_soon=True),
    _cx(kind="hold", id="h1", group="hold", title="Nhà 3PN · Hoa Xuan", sub="2 ảnh", photo_count=2, thumb=_T, expires_at=_FUT - 2000),
    _cx(kind="hold", id="h2", group="hold", title="", sub="chưa có ảnh"),
    _cx(kind="photohold", id="ph1", group="photohold", title="Ảnh chờ chữ mô tả", sub="3 ảnh", photo_count=3, expires_at=1),
    _cx(kind="stray", id="s1", group="straypick", title="Ảnh chờ chọn bài", sub="2 ảnh"),
    _cx(kind="stray", id="s2", group="strayattach", title="Ảnh cho Nhà 3PN · Hoa Xuan?", sub="2 ảnh", skipped_label="Để sau lúc 09:30"),
    _cx(kind="dup", id="d1", group="dup", title="Nha C", sub="giống Nhà 3PN · Hoa Xuan"),
    _cx(kind="draft", id="dr1", group="dup", title="Căn nháp", sub="giống Nha D"),
    _cx(kind="draft", id="dr2", group="draft", title="Căn nháp", sub="thiếu 3 mục", skipped_label="Để sau lúc 09:30"),
    _cx(kind="draft", id="dr3", group="draftold", title="Căn nháp", sub="chưa lưu"),
    _cx(kind="draft", id="dr4", group="draft", title="Căn nháp", sub="còn hỏi: giá, ảnh…"),
    _cx(kind="draft", id="dr5", group="draft", title="Căn nháp", sub="thiếu 1 mục")]
_ROWS = [{"key": "address", "label": "Địa chỉ", "new": "1 Duong", "old": "1 Duong", "group": "pin"},
         {"key": "price_vnd", "label": "Giá thuê", "new": 13000000, "old": 12000000, "differs": True, "group": "diff"},
         {"key": "deposit_months", "label": "Tiền cọc", "new": 1, "old": 2, "differs": True, "group": "diff"},
         {"key": "available_from", "label": "Ngày trống", "new": "2026-12-25", "old": None, "group": "same"},
         {"key": "furnishing", "label": "Nội thất", "new": "full", "old": "none", "group": "same"}]
def _old(i, st="draft"):
    return {"id": i, "kind": "listing", "title": "Nhà 3PN · Hoa Xuan", "status": st, "status_label": "Nháp" if st == "draft" else "Còn trống", "date_label": "25/12", "photo_count": 1,
            "thumbs": [_T], "rows": _ROWS, "same_count": 2, "raw_text": "ban cu", "fields": {"price_vnd": 12000000, "address": "1 Duong", "property_type": "house", "bedrooms": 3},
            "preview": {"change": [{"field": "price_vnd", "label": "Giá thuê", "old": 12000000, "new": 13000000}], "fill": [], "photos_new": 1, "photos_dup": 0}}
ASCII_REPLIES.update({
    "/api/clients": {"clients": C_ALL}, "/api/client/c1": CLIENT_FULL, "/api/client/c2": CLIENT_NEW, "/api/client/c3": CLIENT_GONE,
    "/api/send/listings": SEND_LISTINGS,
    "/api/send/clients": {"listings": [dict(LISTING, id=11, title="Nha lon"), dict(LISTING, id=12, title="Nha B")],
                          "clients": [{"id": "c1", "name": "Mai Tran", "req_summary": "2PN hoặc 3PN Hai Chau khoảng 12,5tr", "selectable": True},
                                      {"id": "c3", "name": "Binh", "req_summary": "", "selectable": False,
                                       "reason_vi": "Khách này đã hủy. Anh mở lại khách trước rồi mới đặt lịch, ghi giao dịch hay gửi căn nhé."}]},
    "/api/send/preview": PREVIEW,
    "/api/post/1": {"langs": ["vi"], "text": "Bai dang\nmot hai", "outdated": True, "can_use_as_description": True},
    "/api/post/2": {"langs": [], "text": ""},
    "/api/canxem": {"items": CX_ITEMS, "count": len(CX_ITEMS)},
    "/api/canxem/cap/p1": {"group": "cap", "expires_at": _FUT, "expiring_soon": True, "raw_text": "noi dung moi", "fields": {"price_vnd": 13000000, "furnishing": "full"},
                           "labels": {"price_vnd": "Giá thuê", "furnishing": "Nội thất"},
                           "question_vi": "Anh đang có 5 bài chờ ảnh rồi nên em chưa giữ thêm được bài này: Nha A.\nEm bỏ bài cũ nhất (Nha B) để giữ bài mới nhé?"},
    "/api/canxem/hold/h1": {"group": "hold", "raw_text": "bai dan", "photo_count": 2, "thumbs": [_T, _T], "fields": {"price_vnd": 13000000}, "labels": {"price_vnd": "Giá thuê"}, "expires_at": _FUT},
    "/api/canxem/hold/h2": {"group": "hold", "raw_text": "bai dan", "photo_count": 0, "thumbs": [], "fields": {}, "labels": {}},
    "/api/canxem/photohold/ph1": {"group": "photohold", "photo_count": 3, "thumbs": [_T], "expires_at": _FUT},
    "/api/canxem/stray/s1": {"group": "straypick", "title": "Ảnh cho Nhà 3PN · Hoa Xuan?", "thumbs": [_T], "suggest": {"target_kind": "listing", "target_id": "9", "gap_s": 125},
                             "targets": [{"target_kind": "listing", "target_id": "9", "label": "Nhà 3PN · Hoa Xuan"}, {"target_kind": "hold", "target_id": "h1", "label": ""}],
                             "timeline": [{"title": "", "block_kind": "photos", "photo_count": 2, "received_at": 1796000000, "source": "Zalo"},
                                          {"title": "", "block_kind": "post", "photo_count": 0, "received_at": 1796000000}]},
    "/api/canxem/stray/s2": {"group": "straypick", "title": "Ảnh chờ chọn bài", "thumbs": [], "no_suggest_reason": {"nearest_gap_s": 7260}, "targets": [], "timeline": []},
    "/api/canxem/dup/d1": {"group": "dup", "olds": [_old(9, "submitted"), _old(10)], "new": {"thumbs": [_T], "photo_count": 2, "date_label": "24/12", "raw_text": "ban moi"}, "old": {"id": 9, "kind": "listing"}},
    "/api/canxem/draft/dr1": {"group": "dup", "title": "Nha E", "old": {"id": 9, "kind": "listing", "status": "draft"}, "olds": [_old(9)], "new": {"thumbs": [], "photo_count": 0, "raw_text": "x"}},
    "/api/canxem/draft/dr2": {"group": "draft", "title": "Căn nháp", "thumbs": [_T], "missing": [{"field": "price_vnd", "label": "Giá thuê"}, {"field": "photos", "label": "Ảnh"}]},
    "/api/canxem/draft/dr3": {"group": "draft", "title": "Căn nháp", "thumbs": [], "missing": [], "published": False},
})


class _Text(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []

    def handle_starttag(self, tag, attrs):
        for k, v in attrs:
            if k in VISIBLE_ATTRS and v:
                self.parts.append(v)

    def handle_data(self, data):
        if data.strip():
            self.parts.append(data.strip())


def visible(html):
    p = _Text()
    p.feed(html or "")
    return p.parts


def _plain(t):
    """Don vi tien «đ» giu nguyen o tieng Anh (bang duyet: 3,500đ/kWh, đ/person/month); ten ngon ngu viet bang chinh no."""
    return re.sub(r"(?<=\d)đ|đ(?=/)", "", t).replace("Tiếng Việt", "")


def vietnamese_left(html):
    return sorted({t for t in visible(html) if VI.search(_plain(t)) and t not in NATIVE})


@pytest.fixture
def en_table(tmp_path):
    """Ban i18n-en.js sinh tu bang EN hien tai (sau monkeypatch neu co)."""
    def build():
        f = tmp_path / "i18n-en.js"
        f.write_text(broker_text.js_source(), encoding="utf-8")
        return str(f)
    return build


_OLD_Q = "query: () => ({}), path: () => a.path || '/'"
_NEW_Q = ("query: () => Object.fromEntries(new URLSearchParams(String(a.path || '').split('?')[1] || '')), "
          "path: () => String(a.path || '/').split('?')[0]")


@pytest.fixture(autouse=True)
def _driver_with_query(monkeypatch):
    """Bo lai driver chung: cho /send/clients?ids=.. doc duoc query (chi trong tep nay)."""
    assert n1.DRIVER.count(_OLD_Q) == 1
    monkeypatch.setattr(n1, "DRIVER", n1.DRIVER.replace(_OLD_Q, _NEW_Q))


def scripts(table):
    base = n1._v2(*n1.V2_BASE)
    i = [Path(x).name for x in base].index("ui2.js")
    return (base[:i] + ([table] if table else []) + base[i:] + n1._v3_scripts() +
            [str(n1.V3 / n) for n in ("pages-listings.js", "pages-dupupdate.js", "pages-post3.js", "pages-canxem.js", "pages-clients.js", "pages-matches.js")] +
            [str(n1.V2 / "pages-forms.js")])   # pages-forms v2: clientPill dung chung


def render(tmp_path, path, mode, table, prefs=None, clicks=None):
    return n1.run(tmp_path, scripts(table), path=path, mode=mode, replies=ASCII_REPLIES,
                  prefs=prefs if prefs is not None else {"tn3.lang": "en"}, clicks=clicks,
                  name="en_%s_%s" % (path, mode))


def test_generated_js_matches_python_table():
    disk = (ROOT / "webapp" / "static" / "v3" / "i18n-en.js").read_bytes().decode("utf-8")
    disk = disk.replace("\r\n", "\n")   # git co the doi sang CRLF luc checkout
    assert disk == broker_text.js_source(), "chay lai: python tools/gen_broker_i18n.py"


def test_every_english_text_keeps_the_same_placeholders():
    assert broker_text.EN, "bang EN rong"
    bad = [k for k, v in broker_text.EN.items()
           if broker_text.placeholders(k) != broker_text.placeholders(v) or not v.strip() or VI.search(v.replace("đ", ""))]
    assert not bad, bad[:10]


def test_index_loads_the_table_before_ui2_and_only_for_brokers():
    html = (ROOT / "webapp" / "static" / "v3" / "index.html").read_text(encoding="utf-8")
    srcs = re.findall(r'x-truenest-script" src="(/static/[^"]+)"', html)
    assert srcs.index("/static/v3/i18n-en.js") < srcs.index("/static/v2/ui2.js")
    assert "'i18n-en'" in re.search(r"var BROKER_ONLY = \[([^\]]*)\]", html).group(1)


@n1.needs_node
@pytest.mark.timeout(120)
@pytest.mark.parametrize("path", SCREENS)
@pytest.mark.parametrize("mode", MODES)
def test_english_screen_has_no_vietnamese(tmp_path, en_table, path, mode):
    res = render(tmp_path, path, mode, en_table())
    assert res["html"], "man khong ve gi"
    left = vietnamese_left(res["html"])
    assert not left, "%s [%s] con chu Viet: %s" % (path, mode, left[:15])
    # Gia kieu Viet "28tr"/"12,5tr" khong co dau nen VI khong bat: kiem rieng.
    vnd = sorted({t for t in visible(res["html"]) if VN_PRICE.search(t)})
    assert not vnd, "%s [%s] con gia kieu Viet: %s" % (path, mode, vnd[:10])


@n1.needs_node
@pytest.mark.timeout(60)
def test_default_stays_vietnamese_without_choice(tmp_path, en_table):
    res = render(tmp_path, "/settings", "data", en_table(), prefs={})
    assert vietnamese_left(res["html"]), "khong chon English thi phai giu tieng Viet"
    # Bo do gia kieu Viet phai bat duoc "28tr" o tieng Viet (khong thi kiem gia o man en khong the do).
    assert any(VN_PRICE.search(t) for t in visible(res["html"])), "khong thay gia 28tr o tieng Viet"
    assert "Còn trống" in visible(res["html"])
    assert any("2PN" in t for t in visible(res["html"])), "khong thay 2PN o tieng Viet"


@n1.needs_node
@pytest.mark.timeout(60)
def test_choice_without_table_stays_vietnamese(tmp_path):
    """Man khach thue khong nap bang: tn3.lang=en cung khong doi gi."""
    res = render(tmp_path, "/settings", "data", None)
    assert vietnamese_left(res["html"])


@n1.needs_node
@pytest.mark.timeout(60)
def test_settings_language_choice_saves_tn3_lang(tmp_path, en_table):
    res = render(tmp_path, "/settings", "data", en_table(), prefs={}, clicks=["en"])
    assert res["clicks"][0], "khong thay o chon English (data-lang=\"en\")"
    assert ["tn3.lang", "en"] in res["afters"][0]["prefSets"]
    assert "select" in res["afters"][0]["haptics"]


@n1.needs_node
@pytest.mark.timeout(60)
def test_mutation_bed_label_not_converted_turns_gate_red(tmp_path, en_table):
    """Pha thu tren ban sao ui2.js trong tmp (khong sua tep that): bed() khong doi PN -> man en lo "2PN"."""
    table = en_table()
    base = scripts(table)
    i = [Path(x).name for x in base].index("ui2.js")
    src = Path(base[i]).read_text(encoding="utf-8")
    needle = "return LANG === 'en' ? s.replace("
    assert needle in src
    bad = tmp_path / "mut" / "ui2.js"
    bad.parent.mkdir()
    bad.write_text(src.replace(needle, "return false ? s.replace("), encoding="utf-8")
    base[i] = str(bad)
    res = n1.run(tmp_path, base, path="/settings", mode="data", replies=ASCII_REPLIES,
                 prefs={"tn3.lang": "en"}, clicks=None, name="en_mut_bed")
    assert any(VN_PRICE.search(t) for t in visible(res["html"]))


@n1.needs_node
@pytest.mark.timeout(60)
def test_mutation_missing_entry_turns_gate_red(tmp_path, en_table, monkeypatch):
    """Pha thu: bo mot cau khoi bang -> man /settings phai lo chu Viet."""
    key = "Ngôn ngữ · Language"
    assert key in broker_text.EN
    monkeypatch.delitem(broker_text.EN, key)
    res = render(tmp_path, "/settings", "data", en_table())
    assert any("Ngôn ngữ" in t for t in vietnamese_left(res["html"]))


# --------------------------------------------------------------------------
# Nhom 2 (08/12): trang chinh "/" va "/dashboard"
# --------------------------------------------------------------------------
def _replies(**over):
    out = dict(ASCII_REPLIES)
    out.update(over)
    return out


def render_with(tmp_path, path, mode, table, replies, clicks=None, prefs=None):
    return n1.run(tmp_path, scripts(table), path=path, mode=mode, replies=replies,
                  prefs=prefs if prefs is not None else {"tn3.lang": "en"}, clicks=clicks,
                  name="en2_%s_%s_%d" % (path, mode, abs(hash(str(sorted(replies))))))


def _text(html):
    return " | ".join(visible(html))


@n1.needs_node
@pytest.mark.timeout(120)
def test_hub_english_content_is_translated_not_just_empty(tmp_path, en_table):
    t = _text(render(tmp_path, "/", "data", en_table())["html"])
    for want in ("Hi Alex", "to do today", "Tue, 8 Dec", "See all", "Fees to pay", "2 overdue",
                 "3 items waiting for your review", "Held by the bot. Choose what to do.", "2 requests to confirm",
                 "Clients sent viewing times. Confirm them.", "09:30 · Sunrise Tower · Past the set time",
                 "Open requests · 5", "See all 5", "2 beds or 3 beds Hai Chau ~12.5M", "Studio <15M", "{} matched".format(2),
                 "Trial", "3/15 done", "Manage", "Viewings", "Listings", "Clients", "Profile", "Free", "2 to confirm",
                 "Accept the terms by"):
        assert want in t, "%r khong co trong: %s" % (want, t[:1500])


@n1.needs_node
@pytest.mark.timeout(120)
def test_hub_vietnamese_unchanged_by_new_fields(tmp_path, en_table):
    t = _text(render(tmp_path, "/", "data", en_table(), prefs={})["html"])
    for want in ("Chào Alex", "3 tin chờ anh xem", "Bot đang giữ, anh chọn cách xử lý", "09:30 · Sunrise Tower · Đã qua giờ hẹn",
                 "Khách cần căn · 5", "Quản lý căn", "Quản lý khách", "2PN hoặc 3PN Hai Chau khoảng 12,5tr", "3/15 việc"):
        assert want in t, "%r khong co (tieng Viet): %s" % (want, t[:1500])


HUB_VARIANTS = {
    "xbroker_stale_missing": dict(TODAY_MAIN, today_items=[
        {"kind": "xbroker", "label": "2 yêu cầu đang tìm căn", "sub": "Phù hợp với căn trong danh mục cho thuê", "target": "/xbroker",
         "label_tpl": "{n} yêu cầu đang tìm căn", "sub_tpl": "Phù hợp với căn trong danh mục cho thuê", "args": {"n": 2}},
        {"kind": "missing_info", "label": "2 căn thiếu thông tin", "sub": "", "target": "/listings/1/edit?field=price",
         "label_tpl": "{n} căn thiếu thông tin", "args": {"n": 2}},
        {"kind": "viewing", "label": "Buổi xem", "sub": "10:00", "sub_base": "10:00", "state": "upcoming", "target": "/viewings",
         "label_tpl": "Buổi xem"}], open_clients=[], open_clients_total=0),
    "followups": dict(TODAY_MAIN, today_items=[
        {"kind": "followup", "label": "Khách cần theo dõi", "sub": "Khách không đến", "target": "/clients/z1",
         "label_tpl": "Khách cần theo dõi", "sub_tpl": "Khách không đến"},
        {"kind": "followup", "label": "Mai Tran", "sub": "2PN · <15 tr · Hai Chau", "target": "/clients/z2"},
        {"kind": "followup", "label": "Khách cần theo dõi", "sub": "5 ngày chưa cập nhật", "target": "/clients/z3",
         "label_tpl": "Khách cần theo dõi", "sub_tpl": "{n} ngày chưa cập nhật", "args": {"n": 5}}], open_clients=[], open_clients_total=0),
    "quiet": dict(TODAY_MAIN, today_items=[], open_clients=[], open_clients_total=0, fee_due=None, pilot=None),
    "no_listings": dict(TODAY_MAIN, today_items=[], open_clients=[], open_clients_total=0, counts={}),
    "no_name": dict(TODAY_MAIN, first_name=""),
}


@n1.needs_node
@pytest.mark.timeout(120)
@pytest.mark.parametrize("name", sorted(HUB_VARIANTS))
@pytest.mark.parametrize("path", ["/", "/dashboard"])
def test_english_hub_variants_have_no_vietnamese(tmp_path, en_table, name, path):
    prof = dict(ASCII_REPLIES["/api/profile"], first_name="" if name == "no_name" else "Alex", name="" if name == "no_name" else "Alex Tran",
                is_admin=True, tier="premium")
    res = render_with(tmp_path, path, "data", en_table(), _replies(**{"/api/today": HUB_VARIANTS[name], "/api/profile": prof,
                                                                       "/api/admin/khoreview": {"open_pairs": 3}}))
    assert res["html"]
    left = vietnamese_left(res["html"])
    assert not left, "%s [%s] con chu Viet: %s" % (path, name, left[:15])
    assert not [t for t in visible(res["html"]) if VN_PRICE.search(t)]
    t = _text(res["html"])
    if name == "followups" and path == "/":
        assert "No-show" in t and "2 beds · <15M · Hai Chau" in t and "5 days without an update" in t
    if name == "xbroker_stale_missing" and path == "/":
        assert "2 requests looking for a home" in t and "2 listings missing info" in t and "Viewing" in t
    if path == "/" and name != "no_name":
        assert "Review catalog pairs" in t


@n1.needs_node
@pytest.mark.timeout(120)
def test_dashboard_english_content_and_range_tabs(tmp_path, en_table):
    res = render_with(tmp_path, "/dashboard", "data", en_table(), _replies(), clicks=["30d"])
    t = _text(res["html"])
    for want in ("Time range", "Today", "7 days", "30 days", "Active listings", "Open requests", "Viewings", "Commission closed",
                 "new listings", "new clients", "vs previous 7 days", "Listing status", "In negotiation", "Rented", "Not posted / expired",
                 "Commission recorded", "up +2", "down −1", "unchanged"):
        assert want in t or want in res["html"], "%r khong co: %s" % (want, t[:1500])
    after = res["afters"][0]["html"]
    assert not vietnamese_left(after)
    assert "vs previous 30 days" in _text(after)


@n1.needs_node
@pytest.mark.timeout(120)
@pytest.mark.parametrize("case", ["no_trends", "empty", "locked", "no_fee"])
def test_english_dashboard_fallback_states(tmp_path, en_table, case):
    base = dict(TODAY_MAIN)
    if case == "no_trends":
        today = {k: v for k, v in base.items() if k != "trends"}
    elif case == "empty":
        today = dict(_ITEM, today_items=[], open_clients=[], counts={}, viewings=[], status_counts={}, listed_count=0)
    elif case == "no_fee":
        today = dict(base, trends={k: dict(v, fee=_trend(0, 0, [0] * 7)) for k, v in _TRENDS.items()})
    else:
        today = dict(_ITEM, dashboard_locked={"error": "tier_required", "error_vi": "Thống kê Dashboard cần gói Premium.",
                                              "required_tier": "premium"})
    res = render_with(tmp_path, "/dashboard", "data", en_table(), _replies(**{"/api/today": today}))
    assert res["html"]
    assert not vietnamese_left(res["html"]), vietnamese_left(res["html"])
    t = _text(res["html"])
    if case == "locked":
        assert "Premium plan required" in t and "Dashboard statistics need the Premium plan." in t and "See plans" in t
    if case == "empty":
        assert "No numbers yet" in t and "Numbers will show once you have listings or viewings." in t
    if case == "no_trends":
        assert "in your catalog" in t and "1 need follow-up" in t and "upcoming" in t and "this month" in t


@n1.needs_node
@pytest.mark.timeout(60)
def test_mutation_missing_group2_entry_shows_vietnamese(tmp_path, en_table, monkeypatch):
    """Pha thu nhom 2: bo mot cau nhom 2 khoi bang -> trang chinh phai lo chu Viet."""
    key = "Phí cần thanh toán"
    assert key in broker_text.EN
    monkeypatch.delitem(broker_text.EN, key)
    res = render(tmp_path, "/", "data", en_table())
    assert any("Phí cần thanh toán" in t for t in vietnamese_left(res["html"]))


# --------------------------------------------------------------------------
# Nhom 3 (08/12): Quan ly can, chi tiet can, tin trung
# --------------------------------------------------------------------------
@n1.needs_node
@pytest.mark.timeout(120)
def test_listings_group3_content_is_translated_and_singular_forms(tmp_path, en_table):
    t = _text(render(tmp_path, "/listings", "data", en_table())["html"])
    for want in ("Listings", "5 listings", "12d", "today", "3 beds", "2 baths", "1 bath", "Land 100 · Floor 60 m²",
                 "Possible duplicate of House 3 beds · Hoa Xuan", "Apartment · My An", "Listing missing info", "No price", "Filter: Pets allowed"):
        assert want in t, "%r khong co trong: %s" % (want, t[:1500])
    d = _text(render(tmp_path, "/listings/1", "data", en_table())["html"])
    for want in ("From 25 Dec", "1 month", "3 floors", "~" if False else "8% above the median", "Sent 3× · 10 page views", "Your number",
                 "wants to view 25 Dec", "Allowed", "Add the street name to show an approximate location and complete this item (3 points)."):
        assert want in d, "%r khong co trong: %s" % (want, d[:1500])
    u = _text(render(tmp_path, "/dupupdate/tok1", "data", en_table())["html"])
    for want in ("+1 NEW PHOTO", "2 duplicate photos skipped", "Different · 4/4", "Will be added · 3/3", "Old post from 25 Dec · 1 photo", "2 months", "Per kWh"):
        assert want in u, "%r khong co trong: %s" % (want, u[:1500])


@n1.needs_node
@pytest.mark.timeout(120)
def test_listings_vietnamese_unchanged_by_group3(tmp_path, en_table):
    t = _text(render(tmp_path, "/listings", "data", en_table(), prefs={})["html"])
    for want in ("5 căn", "12 ngày", "hôm nay", "3PN", "2WC", "1WC", "Đất 100 · Sàn 60 m²", "Có thể trùng căn Nhà 3PN · Hoa Xuan", "Từ 25/12"):
        assert want in t, "%r khong co trong: %s" % (want, t[:1500])
    d = _text(render(tmp_path, "/listings/1", "data", en_table(), prefs={})["html"])
    for want in ("Từ 25/12", "1 tháng", "3 tầng", "Số của anh", "muốn xem 2026-12-25"):
        assert want in d, "%r khong co trong: %s" % (want, d[:1500])


@n1.needs_node
@pytest.mark.timeout(60)
def test_mutation_missing_group3_entry_shows_vietnamese(tmp_path, en_table, monkeypatch):
    """Pha thu nhom 3: bo mot cau nhom 3 khoi bang -> Quan ly can phai lo chu Viet."""
    key = "Có thể trùng căn {name}"
    assert key in broker_text.EN
    monkeypatch.delitem(broker_text.EN, key)
    res = render(tmp_path, "/listings", "data", en_table())
    assert any("Có thể trùng căn" in t for t in vietnamese_left(res["html"]))


# --------------------------------------------------------------------------
# Nhom 4 (08/12): Quan ly khach, chi tiet khach, can hop voi khach, gui can, Can xem, bai dang
# --------------------------------------------------------------------------
G4_EXPECT = {
    "/clients": ("Clients", "Deals and commission", "Message templates", "Active searches", "following", "Urgent clients", "contact soon", "7 clients",
                 "1 with a viewing", "Record commission", "Add client", "2 beds or 3 beds Hai Chau ~12.5M", "Listings sent", "Awaiting viewing time",
                 "Viewing set", "Negotiating", "Contract signed", "Closed (cancelled / rented)", "Booked via share page · Sunrise Tower", "viewing "),
    "/clients/c1": ("Budget / month", "10M – 15M", "2 beds or 3 beds", "Townhouse", "25 Dec", "3 months", "Pets", "Yes",
                    "High floor · Floor 5 or higher · Foreigners welcome · Has an EV", "Post to agent network", "+1 more", "General feedback: tot",
                    "2 listings", "Other contacts", "Preferred buildings", "Excluded buildings", "Message templates", "Cancel client", "Call"),
    "/clients/c2": ("~35M", "Room", "(not set)", "1 month", "Agent network search · View offers", "Add requirements", "No phone number", "No viewings with this client yet."),
    "/clients/c3": ("This client is cancelled", "Tap Reopen client first", "≥ 20M", "Studio"),
    "/clients/c1/matches": ("10 – 15M/month", "Except Hoa Hai", "Match 88", "Pick the best 3", "All available listings (2)", "2 baths", "1 bath",
                            "About 1.5M over budget", "Matches: pool, sea view, foreigners welcome, EV allowed, fits lease length", "sent 25 Dec", "posted 24 Dec",
                            "2 incomplete listings (drafts or waiting for info) are hidden.", "1 listing older than 60 days without confirmation is hidden.",
                            "Client also wants: Pool — answer when you send.", "Low floor, client wants a high floor", "Landlord accepts small pets only",
                            "This client has no criteria yet.", "Post to agent network", "Tap the circles to pick several listings"),
    "/listings/1/clients": ("Matching clients", "2 clients", "Match 80"),
    "/send/clients?ids=11,12": ("Choose client", "Listings to send", "Send without choosing a client", "Cancelled clients (1)",
                                "This client is cancelled. Reopen them before booking a viewing, recording a deal or sending listings."),
    "/send/clients": ("No listings selected", "Choose listings before sending to a client.", "Open listings"),
    "/send/review?ids=11,12&client=c1": ("Review before sending", "2 listings for 1 client", "2 listings to send", "12d", "today", "Remove", "Greeting", "Short", "Viewing reminder",
                                         "Send to", "Copy", "Edit", "Template", "This listing has no public address yet"),
    "/listings/1/post": ("Photos in the post (0)", "Where to post", "Channel", "none yet", "The listing details changed", "Regenerate post", "Preview", "Edit post",
                         "Characters", "Lines", "Use as listing description", "Telegram group"),
    "/listings/2/post": ("No Tiếng Việt post yet", "Tap Create post and TrueNest will write it from the listing details."),
    "/canxem": ("To review", "12 items held by the bot", "Awaiting your answer", "Photos awaiting text", "Photos awaiting a post", "Extra photos for a saved listing",
                "Duplicate posts", "Draft listings", "Old drafts", "Cancel all", "Later · 09:30", "same as House 3 beds · Hoa Xuan", "drop Nha B?",
                "3 items missing", "1 item missing", "still asking: price, photos…", "Photos for House 3 beds · Hoa Xuan?", "Photos awaiting a description",
                "no photos yet", "kept until handled", "expiring soon", "not saved"),
    "/canxem/cap/p1": ("You already have 5 posts waiting for photos, so TrueNest can't hold this one yet: Nha A. Drop your oldest post (Nha B) to keep the new one?",
                       "This question waits for your answer for 10 minutes only.", "New post", "Furnishing"),
    "/canxem/hold/h1": ("Pasted post", "Photos on hold · 2", "2 photos waiting with this post."),
    "/canxem/hold/h2": ("No photos yet. Send photos to the bot to turn this into a listing.",),
    "/canxem/photohold/ph1": ("3 photos waiting for a description", "Paste the listing description here"),
    "/canxem/stray/s1": ("Suggested by the bot · 2 min after the post", "Post received", "Listing in your catalog", "Post awaiting photos", "Choose this post", "New post with photos only"),
    "/canxem/stray/s2": ("The nearest post is 2h 1min away.", "No listings or posts to attach to yet."),
    "/canxem/dup/d1": ("This post looks like one you already have", "The new post matches 2 old listings. Pick one to compare.", "Old listing to compare", "Different · 2",
                       "Same or missing · 2", "2 photos · 24 Dec", "1 photo · posted 25 Dec", "Original text of the new post", "View old post ›", "Choose fields to update ›"),
    "/canxem/draft/dr1": ("This draft looks like another draft",),
    "/canxem/draft/dr2": ("2 items still missing before saving.", "Listing photos · 1"),
    "/canxem/draft/dr3": ("All info is here. Open the form to confirm.",),
}


@n1.needs_node
@pytest.mark.timeout(120)
@pytest.mark.parametrize("path", sorted(G4_EXPECT))
def test_group4_english_content_is_translated(tmp_path, en_table, path):
    t = _text(render(tmp_path, path, "data", en_table())["html"])
    for want in G4_EXPECT[path]:
        assert want in t, "%r khong co trong %s: %s" % (want, path, t[:1800])


@n1.needs_node
@pytest.mark.timeout(120)
def test_group4_singular_forms(tmp_path, en_table):
    t = _text(render(tmp_path, "/send/review?ids=11&client=c1", "data", en_table())["html"])
    assert "1 listing for 1 client" in t and "1 listing to send" in t and "1 listings" not in t, t[:1200]
    d = _text(render(tmp_path, "/listings/1", "data", en_table())["html"])
    assert "Sent 3× · 10 page views · 1 viewing" in d and "1 viewings" not in d, d[:1200]


@n1.needs_node
@pytest.mark.timeout(120)
def test_group4_vietnamese_unchanged(tmp_path, en_table):
    want = {"/clients": ("Khách", "Quản lý khách", "7 khách", "1 có lịch xem", "Gấp", "Đã gửi tin", "hẹn xem", "Ghi hoa hồng", "Đã đóng (hủy / đã thuê)"),
            "/clients/c1": ("Ngân sách / tháng", "25/12/2026", "3 tháng", "Gọi", "Căn đã xem", "Đăng tìm liên môi giới", "Hủy khách"),
            "/clients/c1/matches": ("2WC", "Hợp 88", "đã gửi ngày 25/12", "Chọn 3 căn hợp nhất", "Vượt ngân sách khoảng 1,5tr", "Khớp: hồ bơi"),
            "/send/review?ids=11,12&client=c1": ("2 căn cho 1 khách", "2 căn sẽ gửi", "Hôm nay", "Mẫu chào", "Xem lại trước khi gửi"),
            "/canxem": ("12 mục bot đang giữ", "Hủy cả nhóm", "Để sau lúc 09:30", "giống Nha D", "thiếu 3 mục"),
            "/canxem/cap/p1": ("Anh đang có 5 bài chờ ảnh rồi", "Câu hỏi này chỉ chờ trả lời trong 10 phút.")}
    for path, items in want.items():
        t = _text(render(tmp_path, path, "data", en_table(), prefs={})["html"])
        for w in items:
            assert w in t, "%r khong co (tieng Viet) trong %s: %s" % (w, path, t[:1500])


@n1.needs_node
@pytest.mark.timeout(60)
def test_mutation_missing_group4_entry_shows_vietnamese(tmp_path, en_table, monkeypatch):
    """Pha thu nhom 4: bo mot cau nhom 4 khoi bang -> Quan ly khach phai lo chu Viet."""
    key = "Giao dịch và hoa hồng"
    assert key in broker_text.EN
    monkeypatch.delitem(broker_text.EN, key)
    res = render(tmp_path, "/clients", "data", en_table())
    assert any("Giao dịch" in t for t in vietnamese_left(res["html"]))
