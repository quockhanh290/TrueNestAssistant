"""Phần phụ của renter_support (module renter_world): đọc chữ theo ngôn ngữ, dựng thế giới tới mốc đặt lịch. Chỉ DỰNG và GỌI, không kiểm."""
import datetime as dt
import json
import re

from scripts.e2e.renter_support import (RENTER_A, create_request_via_bot, mr_of, offers_by_broker,
                                         propose, rows, run_ticks, tick_until)

_VI_LETTERS = set("ăâđêôơưáàảãạắằẳẵặấầẩẫậéèẻẽẹếềểễệíìỉĩịóòỏõọốồổỗộớờởỡợúùủũụứừửữựýỳỷỹỵ")
_PLACES = ["Hải Châu", "Thanh Khê", "Sơn Trà", "Ngũ Hành Sơn", "Liên Chiểu", "Cẩm Lệ"]
VN = dt.timezone(dt.timedelta(hours=7))


def _no_places(value):
    for place in _PLACES:
        value = value.replace(place, " ")
    return value


def has_vi(value):
    return any(ch.lower() in _VI_LETTERS for ch in _no_places(value or ""))


def lang_ok(value, lang):
    """Chữ đúng ngôn ngữ: có chữ viết của ngôn ngữ đó và không lẫn chữ Việt (trừ địa danh)."""
    value = value or ""
    if lang == "vi":
        return has_vi(value)
    if has_vi(value):
        return False
    if lang == "ru":
        return bool(re.search(r"[Ѐ-ӿ]", value))
    if lang == "ko":
        return bool(re.search(r"[가-힯]", value))
    if lang == "zh":
        return bool(re.search(r"[一-鿿]", value))
    return bool(re.search(r"[A-Za-z]{3}", value)) and not re.search(r"[Ѐ-ӿ가-힯一-鿿]", value)


def draft_row(sim, tg):
    found = rows(sim, "SELECT * FROM renter_drafts WHERE renter_telegram_id=?", tg)
    if not found:
        return None
    found[0]["parsed"] = json.loads(found[0].get("parsed_fields") or "{}")
    return found[0]


def parsed_of(request):
    return json.loads(request["parsed_fields"] or "{}") if request else {}


def data_of(rb, tg, prefix, start=0):
    """callback_data của các nút (mọi tin gửi tới tg từ start) bắt đầu bằng prefix."""
    return [d for _l, d, _u in rb.buttons(tg, start) if d and d.startswith(prefix)]


def web_urls(rb, tg, start=0):
    return [u for _l, _d, u in rb.buttons(tg, start) if u]


def free_slots(w, rid, day, tg=RENTER_A, count=3):
    """Các ô giờ còn trống của ngày VN `day` (số ngày trong tháng) trong màn lịch."""
    status, page = w.renter("GET", f"/api/renter/schedule/{rid}", uid=tg)
    out = [s["slot_at"] for s in (page.get("slots") if isinstance(page, dict) else None) or []
           if s["state"] == "free" and dt.datetime.fromtimestamp(s["slot_at"], VN).day == day]
    return out[:count]


def lead_to_shortlist(sim, w, tg=RENTER_A, text=None, code="vi"):
    """Dựng tới lúc có đề xuất: yêu cầu qua bot, Linh (2 căn) + Tuấn (1 căn) đề xuất, qua 16 phút. Trả rid, mr, keys theo môi giới."""
    kwargs = {"text": text} if text else {}
    rid = create_request_via_bot(sim, tg, code=code, **kwargs)
    run_ticks(sim)
    mr = mr_of(sim, rid)
    for uid in (77000101, 77000102):
        propose(w, mr, uid, sim.homes[uid])
    tick_until(sim, 16 * 60)
    _st, _page, groups = offers_by_broker(w, rid, tg)
    return {"rid": rid, "mr": mr, "groups": groups}


def lead_to_booking(sim, w, tg=RENTER_A, day=27, confirm_broker=77000101):
    """Dựng tới lúc đã chốt giờ xem: shortlist 1 căn Linh + 1 căn Tuấn, gửi 3 giờ rảnh ngày `day`, Linh confirm giờ đầu."""
    built = lead_to_shortlist(sim, w, tg)
    rid = built["rid"]
    keys = [built["groups"]["Linh Trần"][0], built["groups"]["Tuấn Võ"][0]]
    w.renter("POST", f"/api/renter/offers/{rid}/shortlist", {"keys": keys}, uid=tg)
    slots = free_slots(w, rid, day, tg)
    w.renter("POST", f"/api/renter/schedule/{rid}", {"slots": slots, "channel": "phone", "contact": "0977888999"}, uid=tg)
    run_ticks(sim)
    status, body = w.broker("POST", f"/api/renter-viewing/{rid}/confirm", {"slot_at": slots[0]}, uid=confirm_broker)
    built.update({"slots": slots, "keys": keys, "confirm": (status, body)})
    return built
