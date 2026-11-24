"""Q1-B huỷ lịch, lượt 2 (Khanh quyết 24/11/2026, 4 ý a–d theo đề xuất):

(a) Trang /s/ có nút "Huỷ lịch": khách nhận diện bằng MÃ ĐẶT LỊCH của UX-FIX2 (mã trong thân POST, không trên URL;
    sai/thiếu mã -> 404 như nhau). Route POST /s/<token>/booking-cancel, thân {code, lang}. Huỷ lịch đã xác nhận
    TRƯỚC giờ xem -> che lại số (mục 7.1) + môi giới nhận đúng 1 tin. Lịch chờ -> huỷ lịch chờ, số vốn che, không tin.
    Đúng giờ xem trở đi -> từ chối 409 "too_late". Gọi lại -> 200, không thêm tin. Trạng thái trang sau huỷ = cancelled.
(b) Yêu cầu bot khách HẾT HẠN hoặc khách ĐÓNG: môi giới đã xác nhận lịch GIỮ số (kể cả môi giới đã huỷ). Chỉ thu hồi
    khi khách tự huỷ / đóng TRƯỚC giờ xem của lịch đó (Khanh chốt M1 24/11). Đổi luật S12 (bỏ revoke_all).
M4 (Khanh chốt 24/11): từ đúng giờ xem trở đi không cho huỷ (409, can_cancel=false), môi giới giữ số.
M5 (Khanh chốt 24/11): khách quen bấm Huỷ -> môi giới vẫn thấy số, chỉ nhận tin "khách huỷ lịch xem lúc …",
    KHÔNG có câu "số đã ẩn".
(c) Đã duyệt (test ở test_q1b_cancel_retention.py): held=true sau khi môi giới huỷ; che, không xoá; khách quen giữ số.
(d) Chỉ báo môi giới khi số bị thu hồi: câu "Khách đã huỷ lịch, số khách đã được ẩn.", 5 ngôn ngữ, tiếng Anh chuẩn.

Spec: docs/specs/ux-fix-2026-11-23.md mục 7.2. Rule R21: người code không sửa, đổi tên, bỏ qua hay đánh xfail tệp này.

Hai thế giới thử, như test_q1b_cancel_retention.py:
- /s/: ux_harness + fix2_harness (trang công khai thật, bot môi giới thật, API môi giới thật, đồng hồ giả).
- Bot khách CB3: s5s12_harness (trang lịch khách thật, các job hết hạn thật).

[GUARD] = xanh sẵn hôm nay, canh giữ. Mọi test khác ĐỎ tới khi có code (AssertionError, không lỗi import).
Số điện thoại trong tệp là số thử của harness, không phải số người thật.
"""
import json
import pathlib
import re
import sys
import time

import pytest

_HERE = pathlib.Path(__file__).resolve().parent
for _p in (_HERE.parent / "s5s12", _HERE.parent / "ux_fix2_2026_11_24"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from ux_harness import (BROKER, HOUR, MASKED, PHONE, Web, api, confirm_in_bot, deliver, flat, leaks,  # noqa: E402
                        prod_attr, q, to_broker, world)
from fix2_harness import LANGS, SCRIPT, booked, page_scripts, status_of  # noqa: E402
from s5s12_harness import (CONTACT, L, NAMES, app, booked_at, cancel_visit, client_row, contacts_ok,  # noqa: E402,F401
                           end_closed, end_expired, holds_number, prod, row_of, rw)
from s9_harness import sent_texts  # noqa: E402
import db  # noqa: E402

CANCEL_PATH = "/s/{token}/booking-cancel"        # spec 7.2: POST, {code, lang} in the body, never in the URL
HOUR_S = 3600
CANCEL_KEYS = ("r_bk_cancel", "r_bk_cancel_confirm", "r_bk_cancel_too_late")


def _revoked_text():
    """renter.renter_text.BROKER_CANCEL_REVOKED_TEXT: {lang: câu}, câu môi giới nhận khi số bị thu hồi (ý d)."""
    words = prod_attr("renter.renter_text", "BROKER_CANCEL_REVOKED_TEXT")
    assert isinstance(words, dict), type(words)
    return words


def _says_hidden_vi(text):
    """Nghĩa của câu ý (d) bằng tiếng Việt: có 'huỷ/hủy' và có 'ẩn'."""
    low = str(text or "").lower()
    return _says_cancel_vi(low) and re.search(r"\bẩn\b", low) is not None     # \b: 'chuẩn' is not 'ẩn'


def _says_cancel_vi(text):
    low = str(text or "").lower()
    return "huỷ" in low or "hủy" in low


# ======================================================================== /s/ (ux_harness + fix2_harness)
@pytest.fixture
def h(monkeypatch, tmp_path):
    return world(monkeypatch, tmp_path)


def cancel(token, code, lang="vi", body=None, query=""):
    """POST /s/<token>/booking-cancel like the page does. Returns (http status, json body)."""
    payload = {"code": code, "lang": lang} if body is None else body
    with Web() as w:
        return w.call("POST", CANCEL_PATH.format(token=token) + query, payload)


def _with_code(h):
    b = booked(h)
    assert b["code"], "POST /s/<token>/book chưa trả booking_code (UX-FIX2 mục 1.3): nút Huỷ lịch cần mã này"
    deliver(h)
    return b


def _confirmed(h):
    b = _with_code(h)
    confirm_in_bot(h, b["viewing_id"])
    released = q(h, "SELECT contact_released_at FROM share_bookings WHERE id=?", b["booking_id"])[0]
    assert released["contact_released_at"], "control: Xác nhận opened the number"
    return b


def _released(h, b):
    return q(h, "SELECT contact_released_at FROM share_bookings WHERE id=?", b["booking_id"])[0]["contact_released_at"]


def _booking_item(h, b):
    items = [i for i in api(h, "/api/share-bookings")["items"] if i["id"] == b["booking_id"]]
    assert len(items) == 1, items
    return items[0]


def _broker_reads(h, b):
    client = db.get_viewing(b["viewing_id"])["client_id"]
    return ("/api/share-bookings", "/api/shares", "/api/clients", "/api/viewings?scope=all", "/api/today",
            f"/api/share/{b['token']}", f"/api/client/{client}")


def _sends_after(h, since):
    deliver(h)
    deliver(h)
    return [m for m in to_broker(h, since) if m.get("kind", "send") == "send"]


def _to_the_hour(h, b, before=0):
    """Move the fake clock to `before` seconds ahead of the confirmed viewing time."""
    at = float(db.get_viewing(b["viewing_id"])["scheduled_at"])
    h.move_clock(at - before - time.time())


def test_s_cancel_route_answers_404_alike_without_the_right_code(h):
    """(a) sai/thiếu mã -> cùng một 404, không đổi gì; mã trên URL không được tính; đối chứng: mã đúng -> 200."""
    b = _confirmed(h)
    other = booked(h)                                       # another page, another code
    bad = [
        cancel("khong-co-trang-nay", b["code"]),
        cancel(b["token"], None, body={"lang": "vi"}),
        cancel(b["token"], 12345),
        cancel(b["token"], "x" * 32),
        cancel(b["token"], other["code"] or "missing-other-code"),
        cancel(b["token"], str(b["booking_id"])),
        cancel(b["token"], str(b["viewing_id"])),
        cancel(b["token"], None, body={}, query=f"?code={b['code']}"),
    ]
    for status, out in bad:
        assert status == 404, (status, out)
    bodies = {json.dumps(out, sort_keys=True, ensure_ascii=False) for _s, out in bad}
    assert len(bodies) == 1, f"mọi 404 phải giống hệt nhau: {bodies}"
    assert db.get_viewing(b["viewing_id"])["status"] == "scheduled", "404 không được huỷ gì"
    assert _released(h, b), "404 không được che số"
    status, out = cancel(b["token"], b["code"])
    assert status == 200 and out.get("ok") and out.get("state") == "cancelled", (status, out)


def test_s_renter_cancels_confirmed_before_the_hour_masks_and_tells_the_broker_once(h):
    """(a)+(d) lịch đã xác nhận, khách bấm Huỷ trước giờ: lịch huỷ, số che lại mọi nơi, môi giới đúng 1 tin 'đã ẩn'."""
    b = _confirmed(h)
    h.move_clock(HOUR_S)                                     # still ~29 h before the viewing
    since = len(h.outbox)
    status, out = cancel(b["token"], b["code"])
    assert status == 200 and out.get("ok") and out.get("state") == "cancelled", (status, out)
    assert not leaks(out), "câu trả lời cho khách không được chứa số"
    assert db.get_viewing(b["viewing_id"])["status"] == "cancelled"
    assert _released(h, b) is None, "khách huỷ trước giờ: contact_released_at phải về NULL (mục 7.1 ý 3)"
    item = _booking_item(h, b)
    assert item["phone"] == MASKED and item.get("phone_hidden") is True, item
    for path in _broker_reads(h, b):
        body = api(h, path)
        assert not leaks(body), f"{path} còn lộ số: {flat(json.dumps(body, ensure_ascii=False))[:300]}"
    sends = _sends_after(h, since)
    told = [m for m in sends if _says_hidden_vi(m.get("text"))]
    assert len(told) == 1, f"môi giới phải nhận đúng 1 tin 'khách đã huỷ, số đã ẩn': {[m.get('text') for m in sends]}"
    assert _revoked_text()["vi"] in told[0]["text"], "tin dùng câu khoá BROKER_CANCEL_REVOKED_TEXT['vi']"
    assert not leaks(told[0]["text"]), "tin báo huỷ không được chứa số khách"


def test_s_cancel_a_minute_before_the_hour_still_takes_the_number(h):
    """(a) biên: còn 60 giây trước giờ xem vẫn là trước giờ -> thu hồi."""
    b = _confirmed(h)
    _to_the_hour(h, b, before=60)
    status, out = cancel(b["token"], b["code"])
    assert status == 200 and out.get("state") == "cancelled", (status, out)
    assert _released(h, b) is None


def test_s_cancel_twice_changes_nothing_more_and_sends_nothing_more(h):
    """(a) gọi lại lần hai: 200, vẫn cancelled, không thêm tin nào cho môi giới (idempotent)."""
    b = _confirmed(h)
    h.move_clock(HOUR_S)
    status, _out = cancel(b["token"], b["code"])
    assert status == 200, _out
    _sends_after(h, 0)
    since = len(h.outbox)
    status, out = cancel(b["token"], b["code"])
    assert status == 200 and out.get("ok") and out.get("state") == "cancelled", (status, out)
    assert _sends_after(h, since) == [], "lần huỷ thứ hai không được gửi thêm tin"
    assert _released(h, b) is None


def test_s_renter_cancels_a_pending_booking_quietly(h):
    """(a)+(d) lịch chưa xác nhận: huỷ lịch chờ, số vốn che, KHÔNG tin cho môi giới; nút giờ cũ trong bot bị từ chối."""
    b = _with_code(h)
    since = len(h.outbox)
    status, out = cancel(b["token"], b["code"])
    assert status == 200 and out.get("ok") and out.get("state") == "cancelled", (status, out)
    assert db.get_viewing(b["viewing_id"])["status"] == "cancelled"
    assert _released(h, b) is None
    for path in ("/api/share-bookings", "/api/clients", "/api/today"):
        assert not leaks(api(h, path)), path
    assert _sends_after(h, since) == [], "ý (d): số chưa từng mở -> không thu hồi gì -> không báo môi giới"
    h.tap(BROKER, f"vw:cfh:{HOUR}:{b['viewing_id']}")
    assert db.get_viewing(b["viewing_id"])["status"] == "cancelled", "khách đã huỷ: bấm giờ trên tin cũ không mở lại"
    assert _released(h, b) is None


def test_s_cancel_at_the_hour_or_later_is_refused(h):
    """(a)+(c) đúng giờ xem tính là sau giờ: 409 too_late, lịch giữ nguyên, số giữ mở, không tin."""
    b = _confirmed(h)
    _to_the_hour(h, b, before=0)
    since = len(h.outbox)
    status, out = cancel(b["token"], b["code"])
    assert status == 409 and isinstance(out, dict) and out.get("error") == "too_late", (status, out)
    assert out.get("message"), "câu từ chối theo ngôn ngữ (khoá r_bk_cancel_too_late)"
    assert db.get_viewing(b["viewing_id"])["status"] == "scheduled"
    assert _released(h, b), "sau giờ không thu hồi"
    assert _booking_item(h, b)["phone"] == PHONE, "M4: môi giới giữ số"
    st, body = status_of(b["token"], b["code"])
    assert st == 200 and body.get("can_cancel") is False, "M4: đúng giờ xem, trang không còn nút Huỷ"
    h.move_clock(30 * HOUR_S)
    status, out = cancel(b["token"], b["code"])
    assert status == 409 and out.get("error") == "too_late", (status, out)
    assert _sends_after(h, since) == []


def test_s_status_offers_cancel_only_while_it_can_and_says_cancelled_after(h):
    """(a) route trạng thái UX-FIX2 có thêm can_cancel; sau khi khách huỷ (kể cả lịch chờ) state = cancelled."""
    pend = _with_code(h)
    st, body = status_of(pend["token"], pend["code"])
    assert st == 200 and body.get("state") == "pending" and body.get("can_cancel") is True, (st, body)
    conf = _confirmed(h)
    st, body = status_of(conf["token"], conf["code"])
    assert st == 200 and body.get("state") == "confirmed" and body.get("can_cancel") is True, (st, body)
    assert cancel(pend["token"], pend["code"])[0] == 200
    st, body = status_of(pend["token"], pend["code"])
    assert body.get("state") == "cancelled", "khách huỷ lịch chờ: trạng thái cancelled, không phải declined"
    assert body.get("can_cancel") is False, body
    h.move_clock(31 * HOUR_S)                              # past the confirmed viewing
    st, body = status_of(conf["token"], conf["code"])
    assert body.get("state") == "confirmed" and body.get("can_cancel") is False, body


def test_s_cancel_keeps_a_number_the_broker_already_had(h):
    """(c) khách quen môi giới tự nhập từ trước: khách bấm Huỷ trước giờ, thẻ khách vẫn có số."""
    cid = db.create_client(BROKER, name="Lan quen", phone=PHONE, status="new")
    b = _confirmed(h)
    assert db.get_viewing(b["viewing_id"])["client_id"] == cid, "control: the booking joined the broker's own client"
    h.move_clock(HOUR_S)
    assert cancel(b["token"], b["code"])[0] == 200
    assert api(h, f"/api/client/{cid}")["phone"] == PHONE
    assert q(h, "SELECT phone_hidden FROM clients WHERE id=?", cid)[0]["phone_hidden"] == 0


def test_s_known_client_cancel_tells_the_time_but_not_hidden(h):
    """M5: khách quen bấm Huỷ trước giờ: môi giới vẫn thấy số (cả dòng lịch), nhận đúng 1 tin 'khách huỷ lịch xem lúc
    14:00 …', KHÔNG có câu 'số khách đã được ẩn' (đỏ nếu code gửi câu đã ẩn cho khách quen)."""
    cid = db.create_client(BROKER, name="Lan quen", phone=PHONE, status="new")
    b = _confirmed(h)
    assert db.get_viewing(b["viewing_id"])["client_id"] == cid, "control: the booking joined the broker's own client"
    h.move_clock(HOUR_S)
    since = len(h.outbox)
    status, out = cancel(b["token"], b["code"])
    assert status == 200 and out.get("state") == "cancelled", (status, out)
    assert _booking_item(h, b)["phone"] == PHONE, "khách quen: không thu hồi gì, dòng lịch vẫn hiện số"
    sends = _sends_after(h, since)
    told = [m for m in sends if _says_cancel_vi(m.get("text"))]
    assert len(told) == 1, f"môi giới phải nhận đúng 1 tin khách huỷ: {[m.get('text') for m in sends]}"
    assert f"{HOUR}:00" in told[0]["text"], f"tin phải nêu giờ xem đã huỷ: {told[0]['text']}"
    assert not _says_hidden_vi(told[0]["text"]), f"khách quen: không được nói số đã ẩn: {told[0]['text']}"
    assert _revoked_text()["vi"] not in told[0]["text"]


def test_s_page_has_the_cancel_button_and_asks_first(h):
    """(a) JS trang gọi booking-cancel (mã trong thân) và hỏi lại trước khi huỷ (câu khoá r_bk_cancel_confirm)."""
    import share_text
    b = booked(h)
    js = page_scripts(b["token"])
    assert "booking-cancel" in js, "JS trang /s/ chưa gọi route huỷ"
    assert not re.search(r"booking-cancel[^\n]{0,40}\?code=", js), "mã không được nằm trên URL"
    confirm_vi = share_text.TEXT["vi"].get("r_bk_cancel_confirm")
    assert confirm_vi, "khoá r_bk_cancel_confirm chưa có"
    with Web() as w:
        _st, html = w.page(b["token"])
    page = html + "\n" + js
    assert confirm_vi in page or json.dumps(confirm_vi)[1:-1] in page, "trang phải có câu hỏi lại trước khi huỷ"
    assert re.search(r"\bconfirm\s*\(|showConfirm|data-cancel-confirm", page), "phải có bước xác nhận phía trang"


def test_s_cancel_words_exist_in_five_languages():
    """(a) khoá câu phía khách: nút, câu hỏi lại, câu từ chối sau giờ; 5 ngôn ngữ, đúng hệ chữ, không ghim nguyên câu."""
    import share_text
    for key in CANCEL_KEYS:
        values = {}
        for lang in LANGS:
            value = share_text.TEXT.get(lang, {}).get(key)
            assert value and value.strip(), (lang, key)
            if lang in SCRIPT:
                assert SCRIPT[lang].search(value), (lang, key, value)
            values[lang] = value
        assert len(set(values.values())) == 5, (key, values)
    en = share_text.TEXT["en"]
    assert "cancel" in en["r_bk_cancel"].lower() and "cancel" in en["r_bk_cancel_confirm"].lower()
    vi = share_text.TEXT["vi"]["r_bk_cancel"].lower()
    assert "huỷ" in vi or "hủy" in vi


def test_broker_revoked_words_exist_in_five_languages():
    """(d) câu môi giới nhận khi số bị thu hồi: 5 ngôn ngữ, tiếng Anh chuẩn; theo nghĩa, không ghim nguyên câu."""
    words = _revoked_text()
    assert set(LANGS) <= set(words), sorted(words)
    for lang in LANGS:
        value = words[lang]
        assert value and value.strip() and not re.findall(r"\{\w+\}", value), (lang, value)
        if lang in SCRIPT:
            assert SCRIPT[lang].search(value), (lang, value)
    assert len({words[lang] for lang in LANGS}) == 5
    en = words["en"].lower()
    assert "cancel" in en and ("hidden" in en or "hid" in en), en
    assert _says_hidden_vi(words["vi"]), words["vi"]


# ======================================================================== bot khách CB3 (s5s12_harness)
def _broker_cancel(uid, vid):
    assert prod("listings.write_core").close_viewing(uid, vid, "cancelled")["ok"]


def _held(app, s):
    item = row_of(contacts_ok(app, s.rid), NAMES[L])
    assert isinstance(item.get("held"), bool), sorted(item)
    return item["held"]


def test_cb3_renter_cancel_before_the_hour_tells_the_broker_the_number_is_hidden(app, rw):
    """(d) CB3: khách huỷ trước giờ (số bị thu hồi) -> tin huỷ cho môi giới có câu 'số khách đã được ẩn'."""
    s = booked_at(app, rw)
    rw.at(0, 12)
    cancel_visit(app, s)
    assert not holds_number(client_row(rw, s.rid, L)), "control: S5 took the number"
    texts = sent_texts(rw.deliver(), L)
    told = [t for t in texts if _says_hidden_vi(t)]
    assert len(told) == 1, f"môi giới phải nhận đúng 1 tin có câu 'đã ẩn': {texts}"
    assert _revoked_text()["vi"] in told[0]
    assert CONTACT not in told[0]


def test_cb3_renter_cancel_after_the_hour_does_not_say_hidden(app, rw):
    """[GUARD] (d) khách huỷ sau giờ: số không bị thu hồi -> không có câu 'đã ẩn'."""
    s = booked_at(app, rw)
    rw.at(1, 12)
    cancel_visit(app, s)
    assert holds_number(client_row(rw, s.rid, L))
    assert not [t for t in sent_texts(rw.deliver(), L) if _says_hidden_vi(t)]


def test_s12_expiry_after_the_visit_keeps_the_number(app, rw):
    """(b) yêu cầu hết hạn sau khi đã xem: môi giới đã xác nhận GIỮ số (đổi S12 revoke_all)."""
    s = booked_at(app, rw)
    end_expired(rw, s.rid)
    rw.tick()
    rw.deliver()
    assert holds_number(client_row(rw, s.rid, L)), "hết hạn không phải khách tự huỷ/đóng: môi giới giữ số"


def test_s12_expiry_keeps_the_number_of_the_broker_who_cancelled(app, rw):
    """(b) môi giới đã huỷ (giữ số theo 7.1), sau đó yêu cầu hết hạn: vẫn giữ số."""
    s = booked_at(app, rw)
    rw.at(0, 12)
    _broker_cancel(L, s.viewing_id)
    end_expired(rw, s.rid)
    rw.tick()
    assert holds_number(client_row(rw, s.rid, L))


def test_s12_owner_sync_expiry_keeps_the_number(app, rw):
    """(b) job đồng bộ chủ yêu cầu đánh hết hạn: cũng là hết hạn, môi giới giữ số."""
    s = booked_at(app, rw)
    rw.at(9, 12)
    prod("db.renter_owner").sync_closed(now=rw.clock.t)
    assert rw.rr(s.rid)["status"] == "expired", "control"
    assert holds_number(client_row(rw, s.rid, L))


def test_s12_expiry_with_a_visit_still_ahead_keeps_the_number(app, rw):
    """(b) hết hạn khi lịch đã xác nhận còn phía trước: lịch bị huỷ theo hệ thống (không phải khách), môi giới giữ số."""
    s = booked_at(app, rw)
    rw.at(0, 12)
    assert rw.renter.expire_request(s.rid, now=rw.clock.t)
    rw.tick()
    assert holds_number(client_row(rw, s.rid, L))


def test_s12_expiry_renter_screen_says_the_broker_still_holds_the_number(app, rw):
    """(b)+(c) màn 'Ai có số của tôi' nói thật sau khi hết hạn: held = true cho môi giới đã xác nhận."""
    s = booked_at(app, rw)
    end_expired(rw, s.rid)
    rw.tick()
    assert _held(app, s) is True


def test_s12_expiry_still_clears_the_renters_own_copy(app, rw):
    """[GUARD] (b) hết hạn vẫn xoá số/kênh trong yêu cầu của khách (bản của khách, không phải thẻ môi giới)."""
    s = booked_at(app, rw)
    end_expired(rw, s.rid)
    assert rw.rr(s.rid)["phone"] is None and rw.rr(s.rid)["contact_channel"] is None


def test_s12_renter_closing_after_the_visit_keeps_the_number(app, rw):
    """M1: khách tự đóng yêu cầu SAU giờ xem: môi giới đã xác nhận GIỮ số, màn khách held = true."""
    s = booked_at(app, rw)
    rw.at(1, 16)                                          # the 09:00 visit of day 1 is behind us
    end_closed(rw, s.rid)
    rw.tick()
    assert holds_number(client_row(rw, s.rid, L)), "đóng sau giờ xem không phải huỷ trước giờ: môi giới giữ số"
    assert _held(app, s) is True


def test_s12_renter_closing_keeps_the_number_of_the_broker_who_cancelled(app, rw):
    """M1: môi giới đã huỷ (giữ số theo 7.1), sau đó khách đóng yêu cầu: khách không huỷ lịch nào -> vẫn giữ số."""
    s = booked_at(app, rw)
    rw.at(0, 12)
    _broker_cancel(L, s.viewing_id)
    rw.at(0, 13)
    end_closed(rw, s.rid)
    rw.tick()
    assert holds_number(client_row(rw, s.rid, L))


def test_s12_renter_closing_before_the_hour_takes_the_number(app, rw):
    """[GUARD] M1: khách đóng yêu cầu khi lịch đã xác nhận còn PHÍA TRƯỚC: lịch bị huỷ như khách huỷ trước giờ
    (origin renter, scheduled_at > lúc đóng) -> môi giới đó mất số, màn khách held = false."""
    s = booked_at(app, rw)
    rw.at(0, 12)                                          # the visit is tomorrow 09:00
    end_closed(rw, s.rid)
    rw.tick()
    assert rw.viewings(L)[0]["status"] == "cancelled", "control: closing cancelled the visit ahead"
    assert not holds_number(client_row(rw, s.rid, L))
    assert _held(app, s) is False
