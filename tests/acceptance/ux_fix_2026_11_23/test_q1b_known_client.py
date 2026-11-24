"""Q1-B, bản đổi của Khanh 24/11/2026 ("Khách quen hiện đủ số"). Spec: docs/specs/ux-fix-2026-11-23.md mục 1.6 và 7.

Luật: lịch đặt từ /s/ được coi là ĐÃ MỞ ngay lúc tạo (contact_released_at = created_at; tin đặt lịch hiện số đầy đủ
và nút theo kênh; mini app hiện số) khi gặp MỘT trong hai ca:
  (a) trang /s/ gắn sẵn khách của chính môi giới đó (share_pages.client_id);
  (b) số khách gõ, sau chuẩn hoá theo mục 8, khớp một khách có sẵn của CHÍNH môi giới đó (find_duplicate_clients).
Che số (test_q1_mask_phone.py) chỉ còn áp cho khách lạ đặt qua link chia sẻ chung. Tin nhắc Q5 theo cùng luật.
Thay test_existing_client_with_same_number_keeps_his_number (đã bị bản đổi này làm cũ).

Quy tắc R21: Codex không sửa tệp này; làm cho test xanh bằng cách đổi code sản phẩm.
"""
import pytest

from ux_harness import (BROKER, MASKED, PHONE, INTL, api, book, columns, deliver, flat, leaks, listing, q,
                        run_send_tick, to_broker, urls, world)
from ux_harness import queue_rows, prod_attr, confirm_in_bot
import db
import time

OTHER_BROKER = 7102
INTL_F = "+442079460958"        # so thu nuoc ngoai (E.164), khong phai nguoi that
INTL_F2 = "+442079460999"


@pytest.fixture
def h(monkeypatch, tmp_path):
    return world(monkeypatch, tmp_path)


def _first_send(h):
    deliver(h)
    sends = [m for m in to_broker(h) if m["kind"] == "send"]
    assert len(sends) == 1, [m["text"][:80] for m in sends]
    return sends[0], sends


def _released_at_creation(h, bid):
    assert "contact_released_at" in columns(h, "share_bookings")
    row = q(h, "SELECT contact_released_at, created_at FROM share_bookings WHERE id=?", bid)[0]
    return row["contact_released_at"] is not None and row["contact_released_at"] == row["created_at"]


def _assert_open_everywhere(h, bid, vid, token, sends, kept_phone=None):
    text = flat("\n".join(m["text"] or "" for m in sends))
    assert PHONE in text, f"khach quen: tin dat lich phai hien du so ngay: {text}"
    assert "https://zalo.me/" + PHONE in urls(sends), f"thieu nut kenh Zalo ngay luc dat: {urls(sends)}"
    assert _released_at_creation(h, bid), "contact_released_at phai bang created_at (mo ngay luc tao)"
    item = [i for i in api(h, "/api/share-bookings")["items"] if i["id"] == bid][0]
    assert item["phone"] == PHONE and item.get("phone_hidden") is False, item
    client = db.get_viewing(vid)["client_id"]
    clients = [c for c in api(h, "/api/clients")["clients"] if c["id"] == client]
    # Khanh 24/11: khach quen go so khac -> ho so GIU so cu (kept_phone); so go chi vao ghi chu. Khong co kept_phone thi so go = so ho so.
    assert clients and clients[0]['phone'] == (kept_phone or PHONE), clients


def _assert_masked_everywhere(h, bid, vid, sends):
    text = "\n".join(m["text"] or "" for m in sends)
    assert not leaks(text), f"khach la: so van phai bi che: {text}"
    assert MASKED in text, "khach la: thieu so che"
    assert not _released_at_creation(h, bid), "khach la: khong duoc mo luc tao"
    item = [i for i in api(h, "/api/share-bookings")["items"] if i["id"] == bid][0]
    assert item["phone"] == MASKED and item.get("phone_hidden") is True, item


# ---------------------------------------------------------------- (a) trang gắn sẵn khách của chính MG
def test_a_page_bound_to_the_brokers_client_opens_at_once(h):
    cid = db.create_client(BROKER, name="Lan quen", phone="0900000009", status="new")   # so khac so se go
    lid = listing("UXFIX Toa A")
    token = db.create_share_page(BROKER, [lid], client_id=cid)
    status, out, _t, _l = book(h, token=token, lid=lid, channel="zalo")
    assert status == 200 and out.get("ok"), out
    _msg, sends = _first_send(h)
    # Khanh 24/11: giu so cu trong ho so, so moi chi vao ghi chu (khong ghi de).
    _assert_open_everywhere(h, out["booking_id"], out["viewing_id"], token, sends, kept_phone="0900000009")
    note = q(h, "SELECT note FROM share_bookings WHERE id=?", out["booking_id"])[0]["note"] or ""
    assert PHONE in note.replace(" ", ""), f"ghi chu phai co so moi khach de lai: {note}"


# ---------------------------------------------------------------- (b) số gõ khớp khách có sẵn của chính MG
@pytest.mark.parametrize("saved", (PHONE, "0938 471 256", "+84938471256", "84-938-471-256"))
def test_b_typed_number_matches_the_brokers_own_client_opens_at_once(h, saved):
    cid = db.create_client(BROKER, name="Lan cu", phone=saved, status="new")
    status, out, token, _l = book(h, channel="zalo", name="Lan cu")
    assert status == 200 and out.get("ok"), out
    assert db.get_viewing(out["viewing_id"])["client_id"] == cid, "phai gan vao khach co so trung"
    _msg, sends = _first_send(h)
    _assert_open_everywhere(h, out["booking_id"], out["viewing_id"], token, sends)


# ---------------------------------------------------------------- khớp khách của MG KHÁC thì vẫn che
def test_number_of_another_brokers_client_stays_masked(h):
    h.broker(OTHER_BROKER)
    other = db.create_client(OTHER_BROKER, name="Khach cua MG khac", phone=PHONE, status="new")
    status, out, _t, _l = book(h, channel="zalo")
    assert status == 200 and out.get("ok"), out
    assert db.get_viewing(out["viewing_id"])["client_id"] != other, "khong duoc gan vao khach cua MG khac"
    _msg, sends = _first_send(h)
    _assert_masked_everywhere(h, out["booking_id"], out["viewing_id"], sends)


# ---------------------------------------------------------------- khách lạ vẫn che
def test_stranger_on_the_shared_link_stays_masked(h):
    db.create_client(BROKER, name="Nguoi khac", phone="0900000009", status="new")      # MG co khach, nhung khong trung
    status, out, _t, _l = book(h, channel="zalo")
    assert status == 200 and out.get("ok"), out
    _msg, sends = _first_send(h)
    _assert_masked_everywhere(h, out["booking_id"], out["viewing_id"], sends)


def test_stranger_masked_even_if_page_has_no_client_and_no_clients_at_all(h):
    status, out, _t, _l = book(h, channel="zalo")
    assert status == 200 and out.get("ok"), out
    _msg, sends = _first_send(h)
    _assert_masked_everywhere(h, out["booking_id"], out["viewing_id"], sends)


# ---------------------------------------------------------------- Khanh siết ca (b), 24/11 (rà 13 đường đi)
# "Khách quen" = hồ sơ có số ĐÃ MỞ: (1) môi giới tự nhập (phone_hidden=0, không sinh từ booking), hoặc
# (2) sinh từ booking nhưng lịch đã được xác nhận. Hồ sơ đã thuê / đã huỷ vẫn tính. Số nước ngoài khớp theo số, không theo tên.
def _two_listings_page(h):
    a, b = listing("UXFIX Toa A"), listing("UXFIX Toa B")
    return db.create_share_page(BROKER, [a, b]), a, b


def test_stranger_booking_twice_stays_masked_both_times(h):
    token, a, b = _two_listings_page(h)
    s1, o1, _t, _l = book(h, token=token, lid=a, channel="zalo")
    assert s1 == 200 and o1.get("ok"), o1
    deliver(h)
    s2, o2, _t, _l = book(h, token=token, lid=b, channel="zalo")
    assert s2 == 200 and o2.get("ok"), o2
    deliver(h)
    sends = [m for m in to_broker(h) if m["kind"] == "send"]
    assert len(sends) == 2, [m["text"][:60] for m in sends]
    assert not leaks([m["text"] for m in sends]), "khach la dat lan 2 khong duoc tu thanh khach quen"
    for bid in (o1["booking_id"], o2["booking_id"]):
        assert not _released_at_creation(h, bid), f"booking {bid} bi mo ma MG chua xac nhan"
    assert all(i["phone"] == MASKED for i in api(h, "/api/share-bookings")["items"])


def test_stranger_declined_then_books_again_stays_masked(h):
    token, a, b = _two_listings_page(h)
    s1, o1, _t, _l = book(h, token=token, lid=a, channel="zalo")
    assert s1 == 200 and o1.get("ok"), o1
    deliver(h)
    h.tap(BROKER, f"vw:dc:{o1['viewing_id']}")
    s2, o2, _t, _l = book(h, token=token, lid=b, channel="zalo")
    assert s2 == 200 and o2.get("ok"), o2
    assert not _released_at_creation(h, o2["booking_id"]), "bi tu choi roi dat lai khong duoc mo so"


def test_client_born_from_a_confirmed_booking_opens_on_return(h):
    token, a, b = _two_listings_page(h)
    s1, o1, _t, _l = book(h, token=token, lid=a, channel="zalo")
    assert s1 == 200 and o1.get("ok"), o1
    deliver(h)
    confirm_in_bot(h, o1["viewing_id"])
    since = len(h.outbox)
    s2, o2, _t, _l = book(h, token=token, lid=b, channel="zalo")
    assert s2 == 200 and o2.get("ok"), o2
    deliver(h)
    sends = [m for m in to_broker(h, since) if m["kind"] == "send"]
    assert len(sends) == 1, [m["text"][:60] for m in sends]
    _assert_open_everywhere(h, o2["booking_id"], o2["viewing_id"], token, sends)


@pytest.mark.parametrize("status", ("rented", "cancelled"))
def test_returning_client_with_rented_or_cancelled_profile_still_counts(h, status):
    cid = db.create_client(BROKER, name="Lan cu", phone=PHONE, status=status)
    s, out, token, _l = book(h, channel="zalo", name="Lan cu")
    assert s == 200 and out.get("ok"), out
    _msg, sends = _first_send(h)
    _assert_open_everywhere(h, out["booking_id"], out["viewing_id"], token, sends)


def test_foreign_number_matches_by_number_not_by_name(h):
    db.create_client(BROKER, name="Lan", phone=INTL_F, status="new")
    s, out, token, _l = book(h, channel="zalo", name="Lan", phone=INTL_F)
    assert s == 200 and out.get("ok"), out
    _msg, sends = _first_send(h)
    text = flat("\n".join(m["text"] or "" for m in sends))
    assert INTL_F.lstrip("+")[:9] in text, f"so nuoc ngoai khop so cua khach quen phai hien: {text}"
    assert _released_at_creation(h, out["booking_id"])


def test_foreign_number_with_same_name_but_other_number_stays_masked(h):
    db.create_client(BROKER, name="Lan", phone=INTL_F, status="new")
    s, out, _t, _l = book(h, channel="zalo", name="Lan", phone=INTL_F2)
    assert s == 200 and out.get("ok"), out
    _msg, sends = _first_send(h)
    text = flat("\n".join(m["text"] or "" for m in sends))
    assert INTL_F2.lstrip("+")[:9] not in text, "trung ten khong duoc mo so khi so nuoc ngoai khac"
    assert not _released_at_creation(h, out["booking_id"])
    assert db.get_viewing(out["viewing_id"])["client_id"] is not None


# ---------------------------------------------------------------- Q5 theo cùng luật
def test_q5_reminder_for_an_open_booking_shows_the_number_too(h):
    h.broker(BROKER)
    db.create_client(BROKER, name="Lan cu", phone=PHONE, status="new")
    status, out, _t, _l = book(h, channel="zalo", name="Lan cu")
    assert status == 200 and out.get("ok"), out
    deliver(h)
    since = len(h.outbox)
    h.move_clock(6 * 3600 + 600)
    prod_attr("db.share", "queue_share_booking_nudges")(time.time())
    h.move_clock(2)
    run_send_tick(h)
    got = [m for m in to_broker(h, since) if m["kind"] == "send"]
    assert len(got) == 1, [m["text"][:80] for m in got]
    assert PHONE in flat(got[0]["text"] or ""), f"tin nhac cua khach quen phai hien so: {got[0]['text']}"
